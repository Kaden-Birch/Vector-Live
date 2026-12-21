"""One selected input for local metering, Windows wake detection and Atlas clips."""
import storage
import json,time,math,warnings
from pathlib import Path
with warnings.catch_warnings():
    warnings.simplefilter('ignore',DeprecationWarning)
    import audioop

class Microphone:
    def __init__(self,path=storage.DATA/('microphone.json')):
        self.path=path
        self.stream=None;self.parts=None;self.wake=None;self.until=0
        self.last=0;self.db=-90;self.peak=-90;self.error='';self.rate=0
        self.choice=None;self.channel=1
        if path.exists():
            try:
                data=storage.load(path)
                self.choice=data['choice'];self.channel=int(data['channel'])
            except Exception:self.choice='invalid'
    def devices(self):
        import sounddevice as sd
        hosts=sd.query_hostapis();items=[];counts={}
        for i,d in enumerate(sd.query_devices()):
            if not d['max_input_channels']:continue
            host=hosts[d['hostapi']]['name']
            k=(host,d['name'])
            n=counts.get(k,0);counts[k]=n+1
            items.append(dict(index=i,choice=[host,d['name'],n],name=d['name']+(' #'+str(n+1) if n else ''),host=host,channels=d['max_input_channels'],rate=int(d['default_samplerate'])))
        return sorted(items,key=lambda d:('WASAPI' not in d['host'],d['host'],d['name']))
    def info(self):
        try:items=self.devices()
        except Exception:items=[];self.error='No audio driver. Check Windows audio settings.'
        return dict(items=items,choice=self.choice,channel=self.channel)
    def select(self,choice,channel):
        if choice is not None:
            row=next((d for d in self.devices() if d['choice']==choice),None)
            if not row or type(channel)!=int or not 1<=channel<=row['channels']:raise ValueError()
        else:channel=1
        storage.write(self.path,dict(choice=choice,channel=channel))
        self.choice=choice;self.channel=channel;self.error='';self.peak=-90
    def open(self):
        if self.stream is not None:return
        import sounddevice as sd
        self.error=''
        items=self.devices()
        dev=next((d for d in items if (d['choice']==self.choice if self.choice is not None else d['index']==sd.default.device[0])),None)
        if not dev or dev['channels']<self.channel:
            self.error='Selected input missing. Choose another mic or reconnect it and restart Vector.'
            raise ValueError()
        i=dev['index'];channel=self.channel
        for rate in dict.fromkeys([dev['rate'],16000,48000,44100]):
            if rate<8000:continue
            for count in dict.fromkeys([channel,min(dev['channels'],max(2,channel)),dev['channels']]):
                stream=None
                try:
                    self.rate=rate;self.count=count;self.state=None;self.buf=bytearray()
                    self.last=time.monotonic();self.db=self.peak=-90
                    stream=sd.RawInputStream(device=i,samplerate=rate,channels=count,dtype='int16',blocksize=rate//20,callback=self.receive)
                    stream.start();self.stream=stream;return
                except Exception:
                    if stream is not None:stream.close()
        self.error='Cannot open microphone. Check Windows desktop mic access, device format or exclusive mode.'
        raise RuntimeError(self.error)
    def receive(self,data,frames,timing,status):
        raw=bytes(data)
        if self.count>1:raw=memoryview(raw).cast('h')[self.channel-1::self.count].tobytes()
        if self.rate!=16000:raw,self.state=audioop.ratecv(raw,2,1,self.rate,16000,self.state)
        self.last=time.monotonic()
        self.db=max(-90,round(20*math.log10(max(1,audioop.max(raw,2))/32768)))
        self.peak=max(self.peak,self.db)
        self.buf.extend(raw)
        while len(self.buf)>=3200:
            block=bytes(self.buf[:3200]);del self.buf[:3200]
            parts=self.parts;wake=self.wake
            if parts is not None and len(parts)<210:parts.append(block)
            if wake is not None:wake.feed(block if parts is None else bytes(3200))
    def close(self):
        stream,self.stream=self.stream,None
        self.parts=self.wake=None;self.until=0;self.db=-90
        if stream is not None:
            try:stream.close()
            except Exception:pass
    def status(self):
        return dict(test=max(0,math.ceil(self.until-time.monotonic())),rate=self.rate,age=round(time.monotonic()-self.last,2) if self.stream else None,active=self.stream is not None,db=self.db,peak=self.peak,error=self.error,
            name=self.choice[1] if isinstance(self.choice,list) and len(self.choice)==3 else 'Windows default',channel=self.channel)
