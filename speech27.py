import base64,threading,subprocess,time,queue,sys
from pathlib import Path
import storage
MODEL=storage.DATA/'voices'/'en_US-lessac-medium.onnx'
def speakers(sd):
    hosts=sd.query_hostapis()
    return {hosts[d['hostapi']]['name']+' / '+d['name']:i for i,d in enumerate(sd.query_devices()) if d['max_output_channels']>0}
class Neural:
    def __init__(self,voice):
        self.voice=voice;self.enabled=MODEL.is_file();self.ready=False;self.error=''
        self.queue=queue.Queue();self.token=0;self.priority=10;self.playing=False
        if self.enabled:threading.Thread(target=self.run,daemon=True).start()
    def cancel(self):
        self.token+=1;self.priority=10
    def say(self,text,priority):
        if not self.ready or not self.enabled:return False
        if priority<=self.priority:
            self.token+=1;self.priority=priority;self.queue.put((self.token,text))
        return True
    def run(self):
        try:
            import sounddevice as sd
            from piper_tts import PiperVoice,SynthesisConfig
            model=PiperVoice.load(MODEL)
            self.ready=True
            while True:
                token,text=self.queue.get()
                if self.token!=token:continue
                v=self.voice;self.playing=True
                cfg=SynthesisConfig(volume=v.volume/100,length_scale=1-v.speed*.05)
                device=speakers(sd).get(v.neuralDevice) if v.neuralDevice else None
                with sd.RawOutputStream(device=device,samplerate=model.config.sample_rate,channels=1,dtype='int16',latency='low') as stream:
                    for chunk in model.synthesize(text,syn_config=cfg):
                        buf=chunk.audio_int16_bytes
                        for i in range(0,len(buf),1536):
                            if token!=self.token or not self.enabled or v.muted or not v.enabled:break
                            stream.write(buf[i:i+1536])
                        else:continue
                        stream.abort();break
                self.playing=False
                if token==self.token:self.priority=10
        except Exception:
            self.error='Neural voice unavailable. Using system speech.'
            self.enabled=self.ready=self.playing=False

class Wake:
    """Local, single-word listener fed by the selected microphone at 16 kHz."""
    def __init__(self):
        self.proc=None;self.hit=threading.Event();self.error='';self.ready=False
        self.until=0;self.result='';self.muted=False
        self.lock=threading.RLock()
    def close(self):
        with self.lock:
            self.proc=None;self.ready=False;self.hit.clear();self.until=0
    def feed(self,block):
        if self.ready:
            try:self.blocks.put_nowait(bytes(len(block)) if self.muted else block)
            except queue.Full:pass
    def start(self,test=False):
        self.close();self.error='';self.result=''
        self.until=time.monotonic()+15 if test else 0
        self.blocks=q=queue.Queue(maxsize=18)
        def listen():
            worker=threading.current_thread()
            try:
                import vosk,json
                vosk.SetLogLevel(-1)
                path=Path(__file__).resolve().with_name('vosk-model-small-en-us-0.15')
                if not (path/'am'/'final.mdl').is_file():raise FileNotFoundError()
                model=vosk.Model(str(path))
                rec=vosk.KaldiRecognizer(model,16000,'["atlas", "[unk]"]')
                rec.SetWords(True)
                with self.lock:
                    if self.proc is not worker:return
                    self.ready=True
                while self.proc is worker:
                    try:b=q.get(timeout=.25)
                    except queue.Empty:continue
                    if not rec.AcceptWaveform(b):continue
                    data=json.loads(rec.Result());words=data.get('result',[])
                    if data.get('text','').strip()=='atlas' and len(words)==1 and words[0]['conf']>=getattr(self,'confidence',.80) and words[0]['end']-words[0]['start']>=.24:
                        with self.lock:
                            if self.proc is worker and not self.muted:self.hit.set()
            except Exception as e:
                with self.lock:
                    if self.proc is not worker:return
                    if isinstance(e,FileNotFoundError):self.error='Wake model missing. Repair the installation.'
                    elif isinstance(e,ImportError):self.error='Missing '+str(e.name or 'Vosk')+'. Repair the installation.'
                    else:self.error='Wake engine failed: '+str(e)[:125]
                    self.close()
        self.proc=threading.Thread(target=listen,daemon=True)
        self.proc.start()
