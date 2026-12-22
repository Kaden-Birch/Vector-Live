"""Deterministic Realtime wire, priority, interruption and failure tests. No network or audio."""
from contextlib import nullcontext
from unittest.mock import Mock,patch
import base64
import json
import queue
import threading
import time

import atlas_voice as av
import copilot
from test_atlas_dialogue import cockpit
from test_atlas_response import wait_idle


class Socket:
    def __init__(self):
        self.incoming=queue.Queue()
        self.sent=[]
        self.closed=threading.Event()
        self.configured=threading.Event()
        self.requested=threading.Event()

    def __enter__(self):return self

    def __exit__(self,*exc):self.closed.set()

    def send(self,text):
        event=json.loads(text)
        self.sent.append(event)
        if event['type']=='session.update':self.configured.set()
        if event['type']=='response.create':self.requested.set()

    def recv(self,timeout):
        try:return json.dumps(self.incoming.get(timeout=timeout))
        except queue.Empty:raise TimeoutError() from None

    def delta(self,blocks=1):
        self.incoming.put(dict(type='response.output_audio.delta',
                               delta=base64.b64encode(bytes(av.BLOCK*blocks)).decode()))


def setup():
    cp=cockpit()
    cp.voice.enabled=True
    cp.voice.muted=False
    cp.voice.stop=threading.Event()
    cp.voice.speed=0
    cp.voice.volume=80
    cp.prefs.data['style']='Professional'
    with patch.object(cp.prefs,'put') as save:
        cp.settings(dict(op='set',key='cloudVoice',value='cedar'))
        assert save.call_args.kwargs['voice']['cloudVoice']=='cedar'
    cp.voice.reset_mock()
    return cp


def ask(cp):
    cp.settings(dict(op='ask',text='PRIVATE QUESTION'))
    wait_idle(cp)


def streaming():
    cp=setup()
    socket=Socket()
    device=Mock()
    audible=threading.Event()
    device.write.side_effect=lambda b:audible.set()
    def plan(*args):
        assert socket.configured.wait(1)
        assert len(socket.sent)==1
        return dict(reply='Speed 140 m/s.'),1
    with patch.object(av,'connect',return_value=socket),patch.object(av,'output',return_value=nullcontext(device)),patch.object(copilot.atlas,'plan',plan):
        ask(cp)
        assert socket.requested.wait(1)
        assert socket.sent[0]['session']['audio']['output']['voice']=='cedar'
        assert 'Replay.' not in str(socket.sent)
        assert 'PRIVATE' not in str(socket.sent) and 'meters per second' in str(socket.sent)
        assert 'm/s' in cp.caption and cp.snapshot()['speaking']
        socket.delta(3)
        assert audible.wait(1) and not socket.closed.is_set()
        socket.incoming.put(dict(type='response.done',response=dict(status='completed')))
        assert socket.closed.wait(1)
        assert device.write.call_count==3
        assert all(len(call.args[0])==av.BLOCK for call in device.write.call_args_list)
        t=cp.timing.values
        assert t['voiceConnectedMs']<=t['dispatchMs']<=t['voiceRequestedMs']<=t['voiceFirstDeltaMs']<=t['voicePcmMs']
        cp.voice.say.assert_not_called()


def interrupt(mode):
    cp=setup()
    socket=Socket()
    device=Mock()
    started=threading.Event()
    release=threading.Event()
    def block(buf):
        started.set()
        assert release.wait(2)
    device.write.side_effect=block
    with patch.object(av,'connect',return_value=socket),patch.object(av,'output',return_value=nullcontext(device)),patch.object(copilot.atlas,'plan',return_value=(dict(reply='First reply.'),1)):
        ask(cp)
        socket.delta(8)
        assert started.wait(1)
        try:
            if mode=='stop':cp.settings(dict(op='ask',text='Stop response'))
            if mode=='alert':cp.reply('Missile warning.',-1)
            if mode=='mic':
                cp.input=Mock(until=0,buf=b'')
                cp.mic(True)
                assert cp.clip
            if mode=='mute':
                with patch.object(cp.prefs,'put'):cp.settings(dict(op='set',key='speak',value=False))
            assert not cp.reader.speaking
        finally:release.set()
        assert socket.closed.wait(1)
        assert socket.sent[-1]['type']=='response.cancel'
        assert device.write.call_count==1 and device.abort.called
        if mode=='alert':cp.voice.say.assert_called_once_with('Missile warning.',-1)
        else:cp.voice.say.assert_not_called()


def failure(partial):
    cp=setup()
    socket=Socket()
    device=Mock()
    with patch.object(av,'connect',return_value=socket),patch.object(av,'output',return_value=nullcontext(device)),patch.object(copilot.atlas,'plan',return_value=(dict(reply='Answer.'),1)):
        ask(cp)
        if partial:socket.delta()
        socket.incoming.put(dict(type='error',message='SECRET'))
        assert socket.closed.wait(1)
        end=time.monotonic()+1
        while cp.reader.speaking and time.monotonic()<end:time.sleep(.002)
        assert cp.reader.error and 'SECRET' not in cp.reader.error
        if partial:cp.voice.say.assert_not_called()
        else:cp.voice.say.assert_called_once_with('Answer.',0,cp.timing)


def limits():
    cp=setup()
    with patch.object(av,'connect') as connect,patch.object(copilot.atlas,'plan',return_value=(dict(reply='Answer.'),1)):
        cp.prefs.data['style']='Silent'
        ask(cp)
        cp.prefs.data['style']='Professional'
        cp.settings(dict(op='ask',text='stop response'))
        cp.reply('Altitude.',-1)
        for v,remote in [('marin',True),('unknown',False)]:
            try:cp.settings(dict(op='set',key='cloudVoice',value=v),remote)
            except ValueError:continue
            raise AssertionError('Unexpected voice setting')
        cp.available=False
        cp.settings(dict(op='speak'))
        connect.assert_not_called()


def refinement():
    for old in ({},{'cloudVoice':'','speaker':'device'}):
        assert av.selection(old,True)=='cedar'
        assert av.selection(old,False)==''
    for old in ({'neural':False},{'neural':True},{'voiceSelected':True,'cloudVoice':''}):
        assert av.selection(old,True)==''
    assert av.selection({'cloudVoice':'marin','neural':False},True)=='marin'
    assert av.narration('Replay. Replay: Shields at 94 percent.',True)=='Shields at 94 percent.'
    assert av.narration('Replay the recording.',True)=='Replay the recording.'
    cp=setup()
    ws=Socket()
    device=Mock()
    with patch.object(av,'connect',return_value=ws) as connect,patch.object(av,'output',return_value=nullcontext(device)):
        cp.announce(av.ACK,progress=True)
        assert ws.requested.wait(1)
        ws.delta()
        ws.incoming.put(dict(type='response.done',response=dict(status='completed')))
        assert ws.closed.wait(1)
        assert len(cp.cues.cache)==1
        cp.announce(av.ACK,progress=True)
        deadline=time.monotonic()+2
        while cp.cues.speaking and time.monotonic()<deadline:time.sleep(.002)
        assert device.write.call_count==2 and connect.call_count==1
        cp.voice.neural.ready=False
        connect.side_effect=TimeoutError
        cp.announce('Task due. Review your plan.')
        deadline=time.monotonic()+2
        while cp.cues.speaking and time.monotonic()<deadline:time.sleep(.002)
        assert 'Windows speech' in cp.snapshot()['voiceNotice']
        assert len(cp.cues.cache)==1
        cp.voice.say.assert_called_once_with('Task due. Review your plan.',0,None)


if __name__=='__main__':
    with patch.object(copilot,'API_KEY','fixture'):
        refinement()
        streaming()
        for mode in ('stop','mic','alert','mute'):interrupt(mode)
        failure(False)
        failure(True)
        limits()
    print('Streaming voice, overlap, fallback, priority and interruption passed')
