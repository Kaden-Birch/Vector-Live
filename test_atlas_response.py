"""Atlas latency, cancellation, local routing and voice integrity without devices or cloud."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
from test_atlas_integration import mock_openai
from unittest.mock import patch

import copilot
import speech27
import install_voice
from bridge import Client,decode
from replay import Replay


def wait_idle(cp):
    deadline=time.monotonic()+3
    while cp.busy and time.monotonic()<deadline:
        time.sleep(.002)
    assert not cp.busy and cp.stage==''


def check():
    replay=Replay()
    replay.phase=4
    client=Client('fixture',True)
    packet=decode(replay.frame(),{})
    packet['ship']['flight']['instruments']['speed']=135
    client.publish(packet,(None,set(client.actions)))
    with patch.object(copilot,'Voice'),patch.object(threading.Thread,'start'),patch('atlas_key.AtlasKey'):
        cp=copilot.Cockpit(client,None,True)
    cp.voice.neural.playing=cp.voice.talking=False
    cp.provider='openai'
    cp.available=True
    cp.snapshot()
    cp.step()
    cp.voice.say.reset_mock()
    with patch.object(copilot,'api',side_effect=mock_openai) as api:
        cp.settings(dict(op='ask',text='Atlas, how fast am I going?'))
        wait_idle(cp)
        assert '135 metres' in cp.caption
        assert cp.last_ms is not None and not cp.acknowledged
        first=cp.timing
        assert set(cp.snapshot()['responseTiming'])=={'workerQueuedMs','dispatchMs'}
        cp.settings(dict(op='ask',text="Atlas, what's my fuel situation?"))
        wait_idle(cp)
        assert 'Hydrogen' in cp.caption and 'Quantum fuel' in cp.caption
        first.output(False,True)
        assert 'answerPcmMs' not in cp.snapshot()['responseTiming']
        with patch.object(copilot,'transcribe',return_value='atlas quantum destination'):
            cp.begin_request(bytes(6400),'openai',cp.identity())
            wait_idle(cp)
            timing=cp.snapshot()['responseTiming']
            assert 0<=timing['workerQueuedMs']<=timing['recognizedMs']<=timing['dispatchMs']
            assert cp.topic.names==('transit',)
        assert api.call_count==3
        cp.valid=False
        cp.settings(dict(op='ask',text='How fast am I going?'))
        wait_idle(cp)
        assert 'No live ship data' in cp.caption
        assert api.call_count==4

    # Stop between blocks, including only the active mic stream's last samples.
    from types import SimpleNamespace
    stream=SimpleNamespace(buf=bytearray(b'\x80\x00'*30),close=lambda:None)
    cp.clip=(stream,[b'\x80\x00'*1600],'openai',cp.identity())
    with patch.object(cp,'begin_request') as begin:
        cp.mic(False)
        assert len(begin.call_args.args[0])==3260
        assert set(begin.call_args.kwargs['timing'].values)=={'captureMs','micOpenMs'}
    started=threading.Event()
    finish=threading.Event()
    def delayed_audio(wav):
        started.set()
        assert finish.wait(3)
        return 'fuel status'
    cp.voice.say.reset_mock()
    with patch.object(copilot,'transcribe',delayed_audio), patch.object(copilot,'api',side_effect=mock_openai):
        cp.begin_request(bytes(6400),'openai',cp.identity())
        try:
            assert started.wait(2)
            with cp.lock:
                cp.progress(cp.started+2.99)
                cp.voice.say.assert_not_called()
                cp.progress(cp.started+3.01)
                cp.voice.say.assert_called_once_with(speech27.ACK,2,cp.timing)
        finally:finish.set()
        wait_idle(cp)
    for mode in ['normal','silent','stale','alert','failure']:
        gate=threading.Event()
        entered=threading.Event()
        def plan(*args):
            entered.set()
            assert gate.wait(3)
            if mode in ('stale','failure'):raise TimeoutError()
            return {'reply':'Here is the answer.'},8
        cp.prefs.data['style']='Silent' if mode=='silent' else 'Professional'
        cp.voice.say.reset_mock()
        before=cp.counter
        with patch.object(copilot.atlas,'plan',plan):
            state=cp.settings(dict(op='ask',text='Explain a long calculation'))
            try:
                assert state['busy'] and state['stage']=='Thinking' and entered.wait(2)
                with cp.lock:
                    cp.progress(cp.started+2.99)
                    cp.voice.say.assert_not_called()
                    if mode=='stale':cp.generation+=1
                    if mode=='alert':cp.reply('Missile warning.',-1)
                    cp.progress(cp.started+3.01)
                    cp.progress(cp.started+4)
                    if mode in ('normal','failure'):
                        cp.voice.say.assert_called_once_with(speech27.ACK,2,cp.timing)
                        assert cp.snapshot()['stage']=='Working'
                        cp.progress(cp.started+6.1)
                        cp.progress(cp.started+7)
                        assert cp.voice.say.call_count==2
                        assert cp.voice.say.call_args.args[0]=='Running the numbers.'
                    else:
                        assert not any(c.args[0]==speech27.ACK for c in cp.voice.say.call_args_list)
                    assert cp.counter==before+(mode=='alert')
            finally:gate.set()
            wait_idle(cp)
            if mode=='stale':assert cp.counter==before
            elif mode=='failure':assert 'Request failed' in cp.caption
            else:assert cp.caption.endswith('Here is the answer.')
            if mode=='silent':cp.voice.say.assert_not_called()
            assert all(speech27.ACK not in turn for turn in cp.mem.chat)
    with patch.object(cp.worker,'join'):cp.close()


def voice():
    assert speech27.spoken('VTOL at 81%, 43 m/s.')=='V T O L at 81 percent, 43 meters per second.'
    assert speech27.spoken('2 km/h')=='2 kilometers per hour'
    assert speech27.spoken('RSI F-7C, ArcCorp, microTech, 1 km, 21 m')=='R S I F 7 C, Arc Corp, Micro Tech, 1 kilometer, 21 meters'
    with patch.object(copilot,'api',return_value={'text':'Atlas'}) as api:
        assert copilot.transcribe(b'wav-fixture')=='Atlas'
        _,body,content=api.call_args.args
        assert speech27.TERMS.encode() in body and b'name="prompt"' in body
        assert body.endswith(b'wav-fixture\r\n--'+content.split('boundary=')[1].encode()+b'--\r\n')
    # Verify the second sentence is being prepared during the first. A
    # cancelled turn must never emit that sentence or start a third one.
    prepared=threading.Event()
    stopped=threading.Event()
    def sentences():
        yield b'first'
        prepared.set()
        yield b'second'
        raise AssertionError('Read too far ahead')
    with speech27.ThreadPoolExecutor(max_workers=1) as pool:
        stream=speech27.buffered(sentences(),pool,lambda:not stopped.is_set())
        assert next(stream)==b'first' and prepared.wait(2)
        stopped.set()
        assert list(stream)==[]
    timing=speech27.TurnTiming(time.perf_counter())
    timing.output(True,True)
    timing.output(False,False)
    assert set(timing.values)=={'ackPcmMs','answerSapiSubmitMs'}
    with TemporaryDirectory() as d:
        model=Path(d)/'en_US-lessac-high.onnx'
        config=model.with_suffix('.onnx.json')
        config.write_bytes(b'original')
        def download(cmd,check):
            out=Path(cmd[-2])
            (out/config.name).write_bytes(b'new')
            (out/model.name).write_bytes(b'invalid')
        import hashlib
        with patch.object(install_voice.subprocess,'run',download),patch.dict(
                install_voice.DIGESTS,{'.json':hashlib.sha256(b'new').hexdigest()}):
            try:install_voice.install(model)
            except ValueError:pass
            else:raise AssertionError('Invalid model accepted')
            assert config.read_bytes()==b'original' and not model.exists()


if __name__=='__main__':
    check()
    voice()
    print('Atlas local replies, acknowledgement timing, error isolation and voice integrity passed')
