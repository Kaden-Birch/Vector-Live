"""Atlas latency, cancellation, local routing and voice integrity without devices or cloud."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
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
    with patch.object(copilot,'api') as api:
        cp.settings(dict(op='ask',text='Atlas, how fast am I going?'))
        wait_idle(cp)
        assert '135 metres' in cp.caption
        assert cp.last_ms is not None and not cp.acknowledged
        api.assert_not_called()
        cp.valid=False
        cp.settings(dict(op='ask',text='How fast am I going?'))
        wait_idle(cp)
        assert 'No live ship data' in cp.caption
        api.assert_not_called()

    # Stop between blocks, including only the active mic stream's last samples.
    from types import SimpleNamespace
    stream=SimpleNamespace(buf=bytearray(b'\x80\x00'*30),close=lambda:None)
    cp.clip=(stream,[b'\x80\x00'*1600],'windows',cp.identity())
    with patch.object(cp,'begin_request') as begin:
        cp.mic(False)
        assert len(begin.call_args.args[0])==3260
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
                    cp.progress(cp.started+.34)
                    cp.voice.say.assert_not_called()
                    if mode=='stale':cp.generation+=1
                    if mode=='alert':cp.reply('Missile warning.',-1)
                    cp.progress(cp.started+.4)
                    cp.progress(cp.started+1)
                    if mode in ('normal','failure'):
                        cp.voice.say.assert_called_once_with(speech27.ACK,2)
                        assert cp.snapshot()['stage']=='Working'
                    else:
                        assert not any(c.args[0]==speech27.ACK for c in cp.voice.say.call_args_list)
                    assert cp.counter==before+(mode=='alert')
            finally:gate.set()
            wait_idle(cp)
            if mode=='stale':assert cp.counter==before
            elif mode=='failure':assert 'Request failed' in cp.caption
            else:assert cp.caption=='Here is the answer.'
            if mode=='silent':cp.voice.say.assert_not_called()
            assert all(speech27.ACK not in turn for turn in cp.mem.chat)
    with patch.object(cp.worker,'join'):cp.close()


def voice():
    assert speech27.spoken('VTOL at 81%, 43 m/s.')=='V T O L at 81 percent, 43 meters per second.'
    assert speech27.spoken('2 km/h')=='2 kilometers per hour'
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
