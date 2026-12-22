"""Run from source. Offline synthetic fixtures only. Optional cached o200k_base for token estimates."""
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
from unittest.mock import patch
from dataclasses import replace


def isolated():
    root = Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as folder:
        dst = Path(folder)
        for name in (root/'release-files.txt').read_text().splitlines():
            path = dst/name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root/name, path)
        shutil.copyfile(__file__, dst/'accept.py')
        env = dict(os.environ, LOCALAPPDATA=folder, APPDATA=folder)
        env.pop('OPENAI_API_KEY', None)
        subprocess.run([sys.executable, '-B', 'accept.py', '--fixture'], cwd=dst, env=env, check=True)


def run():
    import atlas_core as core
    import copilot
    import test_atlas_sources as sources
    import test_atlas_voice as voice
    from contextlib import nullcontext
    from unittest.mock import Mock
    from test_atlas_history import frame
    from test_atlas_dialogue import cockpit
    from test_atlas_response import wait_idle

    ctx = frame(50)
    def tool(name, context, **args):
        calls = core.validate(dict(tools=[dict(name=name, args=args)]))
        return core.REGISTRY.run(calls, context)[name]

    checks = 0
    for speed in (0, 1, 19, 100, 313, 800):
        for rate in (1, 2.5, 5, 11):
            result = tool('braking', replace(ctx, deceleration=rate), speedMps=speed)['values']
            assert abs(result['stopM'] - speed**2/(2*rate)) <= .0051
            assert abs(result['stopSeconds'] - speed/rate) <= .0051
            checks += 1
    for height in (2, 19, 100, 1250):
        for sink in (.5, 2, 7, 12):
            result = tool('descent', replace(ctx, landing=dict(ctx.landing, height=height, land=False)), sinkMps=sink)
            assert abs(result['values']['groundSeconds'] - height/sink) <= .0051
            checks += 1
    stale = core.Situation.capture(ctx.packet, 51, 50, True, False, 2)
    local = [k for k,v in core.REGISTRY.catalog().items() if v['local']]
    for name in local:
        result = tool(name, stale)
        assert result['status']=='unavailable' and not result['values'], name
    print('reference cases', checks, 'stale refusals', len(local))

    rows = {}
    requests = []
    def provider(endpoint, body):
        assert endpoint=='chat/completions'
        req = json.loads(body)
        assert req['model']=='gpt-5.4-nano'
        turn = json.loads(req['messages'][-1]['content'])
        if turn.get('draftRequest'):
            answer = dict(proposal=[dict(kind='task', label='Check cargo')])
        elif turn['request']=='Find a cargo run' and 'toolResults' not in turn:
            answer = dict(tools=[dict(name='uex_routes',args=dict(cargoScu=7))])
        elif 'uex_routes' in turn.get('toolResults',{}):
            assert turn['toolResults']['uex_routes']['values']['rows'][0]['scu']==7
            answer = dict(reply='UEX estimates seven SCU.')
        elif 'toolResults' in turn:
            assert turn['toolResults']['flight']['values']['speedMps']==115
            answer = dict(reply='Speed is 115 metres per second.')
        elif turn['request']=='Inspect flight data':
            answer = dict(tools=['flight'])
        else:
            assert '115 metres' in turn['report']
            answer = dict(reply=turn['report'])
        content = json.dumps(answer)
        requests.append(([m['content'] for m in req['messages']], content))
        return dict(choices=[dict(message=dict(content=content))])

    def summarize(name, times):
        p95 = sorted(times)[math.ceil(len(times)*.95)-1]
        print(f'{name} n={len(times)} median={statistics.median(times):.2f} p95={p95:.2f} max={max(times):.2f} ms')

    def submit(cp, text):
        cp.settings(dict(op='ask',text=text,display='b'*16))
        deadline = time.perf_counter()+3
        while cp.busy:
            assert time.perf_counter()<deadline
            time.sleep(.0005)

    with patch.object(copilot,'api',provider):
        for name, text, calls in [('direct','How fast am I going?',1),('tool','Inspect flight data',2),
                                  ('market','Find a cargo run',2), ('draft','Create a task to check cargo',1)]:
            times = []
            for _ in range(40):
                cp = cockpit()
                cp.sources = sources.src.Store(lambda url,*args:(sources.fixture()[url],100),lambda:sources.NOW)
                requests.clear()
                start = time.perf_counter()
                submit(cp,text)
                times.append(1000*(time.perf_counter()-start))
                assert len(requests)==calls and not cp.mem.jobs and not cp.pending
                if name=='draft':
                    assert len(cp.board.draft)==1 and not cp.board.items
                elif name=='market':
                    assert 'UEX fetched' in cp.caption
                else:
                    assert '115 metres' in cp.caption
                rows.setdefault(name, list(requests))
            summarize(name,times)
        cp = cockpit()
        requests.clear()
        for n in range(8):
            submit(cp,'How fast am I going?')
        assert len(requests)==8
        rows['repeat8'] = requests[-1:]
        times = []
        for _ in range(100):
            start = time.perf_counter()
            view = cp.settings(dict(op='plan'))
            cp.settings(dict(op='plan',version=view['version'],action='add',item=dict(kind='task',label='Refuel')))
            times.append(1000*(time.perf_counter()-start))
            cp.settings(dict(op='plan',version=cp.board.version,action='remove',id=cp.board.items[0]['id']))
        assert len(requests)==8
        summarize('local read + add', times)

    stages = {key:[] for key in ('micOpenMs','recognizedMs','dispatchMs','voicePcmMs')}
    for _ in range(30):
        cp = voice.setup()
        ws = voice.Socket()
        device = Mock()
        with (patch.object(cp.input,'open'), patch.object(cp.input,'close'),
              patch.object(copilot,'transcribe',return_value='How fast am I going?'),
              patch.object(copilot,'api',provider), patch.object(voice.av,'connect',return_value=ws),
              patch.object(voice.av,'output',return_value=nullcontext(device))):
            cp.mic(True)
            assert cp.clip
            cp.clip[1].extend([bytes([128,0])*1600]*2)
            cp.mic(False)
            assert ws.requested.wait(2)
            ws.delta(3)
            ws.incoming.put(dict(type='response.done',response=dict(status='completed')))
            assert ws.closed.wait(2)
            wait_idle(cp)
            assert device.write.called and '115 metres' in cp.caption
            for key in stages:
                stages[key].append(cp.timing.values[key])
    for name, samples in stages.items():
        summarize(name, samples)

    # Run real worker and 55 ms cockpit loop until acknowledgement is queued.
    times = []
    for _ in range(12):
        cp = cockpit()
        cp.groups = dict.fromkeys(cp.groups,False)  # Suppress unrelated replay callouts.
        gate = threading.Event()
        def delay(*args):
            assert gate.wait(6)
            return provider(*args)
        cp.voice.say.reset_mock()
        with patch.object(copilot,'api',delay):
            worker = threading.Thread(target=cp.loop)
            worker.start()
            try:
                start = time.perf_counter()
                cp.settings(dict(op='ask',text='How fast am I going?'))
                while not cp.voice.say.called:
                    assert time.perf_counter()-start<5
                    # The three-second delay outlasts freshness of a frozen replay packet.
                    cp.client.publish(dict(cp.client.packet,seq=str(time.monotonic_ns())),(None,set(cp.client.actions)))
                    cp.snapshot()
                    time.sleep(.01)
                times.append(1000*(time.perf_counter()-start))
                assert copilot.CLOCK()-cp.started>=3 and cp.voice.say.call_args.args[0]==copilot.speech27.ACK, (times[-1],cp.voice.say.call_args)
            finally:
                gate.set()
                wait_idle(cp)
                cp.stop.set()
                worker.join(2)
    summarize('ack queued',times)
    if os.environ.get('ATLAS_COUNT_TOKENS')=='1':
        import tiktoken
        # No network fallback when the vocabulary has not been cached.
        with patch('tiktoken.load.read_file',side_effect=AssertionError('Cache o200k_base first')):
            enc = tiktoken.get_encoding('o200k_base')
        for name, calls in rows.items():
            counts = [(sum(len(enc.encode_ordinary(t)) for t in messages),len(enc.encode_ordinary(answer)))
                      for messages,answer in calls]
            print(name, 'content tokens (input, mock output)',counts)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    if sys.argv[1:]==['--fixture'] and Path(__file__).name=='accept.py':
        run()
    else:
        isolated()
