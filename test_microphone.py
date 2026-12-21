from unittest.mock import patch,Mock
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from pathlib import Path
import sys,struct
from microphone import Microphone
class Stream:
    def __init__(self,**kwargs):
        self.device=kwargs['device'];self.receive=kwargs['callback']
        assert kwargs['samplerate']==48000
        self.channels=kwargs['channels']
    def start(self):
        self.send()
    def send(self):
        block=struct.pack('<hh',0,8192)*2400
        for _ in range(4):self.receive(block,2400,None,None)
    def close(self):pass
def driver():
    rows=[dict(name=n,max_input_channels=i,hostapi=0,default_samplerate=48000) for n,i in [('Headset',1),('USB mixer',2),('Output',0)]]
    return SimpleNamespace(query_hostapis=lambda:[dict(name='Windows WASAPI')],query_devices=lambda:rows,RawInputStream=Stream,default=SimpleNamespace(device=[0,2]))
if __name__=='__main__':
    sd=driver()
    with patch.dict(sys.modules,sounddevice=sd),TemporaryDirectory() as d:
        p=Path(d)/'mic.json'
        m=Microphone(p);assert len(m.devices())==2
        m.select(m.devices()[1]['choice'],2)
        sd.query_devices().reverse()
        m=Microphone(p);m.open()
        assert m.db==-12 and m.channel==2
        w=m.wake=Mock();m.stream.send();assert w.feed.call_args.args[0]==struct.pack('<h',8192)*1600
        m.parts=[];m.stream.send();assert m.parts[0]==struct.pack('<h',8192)*1600 and not any(w.feed.call_args.args[0])
        m.close();sd.query_devices().pop(1)
        try:m.open()
        except ValueError:assert 'missing' in m.error
        else:raise AssertionError()
    print('Device selection, persistence, channel, resampling, wake / PTT routing and unplug PASS')
