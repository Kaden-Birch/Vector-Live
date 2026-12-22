"""Atlas assistant. Keep game telemetry local."""
import base64, ctypes, io, json, os, queue, re, subprocess, sys, threading, time, wave, uuid, urllib.request, urllib.error
from logbook import Monitor,Recorder
from flight import model_id
import atlas_context
import atlas_activity
import atlas_widgets
import atlas_core
import atlas_dialogue as dialogue
import atlas,speech27,microphone
CLOCK=time.monotonic
from actions import TARGETS
from storage import notify
ALIASES={
 'quantum mode':['select quantum mode','spool quantum'],'show quantum':['quantum display'],
 'gear down':['put the gear down','lower the landing gear','drop the landing gear','deploy landing gear','wheels down','lower gear'],
 'gear up':['put the gear up','raise the landing gear','raise gear','retract landing gear','wheels up'],
 'vtol on':['engage vtol','enable vtol','v tol on','vertical mode on'],
 'vtol off':['disable vtol','disengage vtol','v tol off','vertical mode off'],
 'lights on':['turn on the lights','turn the lights on','headlights on'],
 'lights off':['turn off the lights','turn the lights off','headlights off'],
 'doors open':['open the doors','open all doors'],'doors closed':['close all doors','close the doors'],
 'doors locked':['lock the doors','lock all doors'],'doors unlocked':['unlock the doors','unlock all doors'],
 'request landing':['request landing clearance','request clearance','call atc','contact air traffic control'],
 'ping':['send a ping','scan','ping radar'],
 'prepare for landing':['landing checklist','prepare to land','run landing checklist'],
 'status':['status report','ship status','how are we doing','report damage'],
 'fuel':['fuel report','how much fuel do we have','fuel status'],
 'shields':['shield status','how are the shields'],
 'gear status':['is the gear down','is the landing gear down'],
 'stopping distance':['how much room do i need to stop'],
 'altitude':['height above ground','radar altitude'],'show landing':['landing display','landing instruments'],
 'show shields':['show me my shields'],'show braking':['show braking computer'],
 'auto layout':['restore auto','restore automatic layout'],'confirm':['confirm action'],'cancel':['never mind','cancel action']}
PHRASES={s:k for k,items in ALIASES.items() for s in [k]+items}
def clean(s):return ' '.join(re.findall('[a-z0-9]+',s.lower()))
def read_state(ship,field):
    if field in ('gear','vtol'):return ship.get('flight',{}).get('state',{}).get(field)
    if field=='lights':return ship.get('lights_enabled')
    return ship.get('doors',{}).get('open_state' if field=='doors' else 'lock_state')
def fmt(v):return str(round(v*100))+' percent' if isinstance(v,(int,float)) else 'unavailable'

API_KEY=''
def api(path,body,content='application/json'):
    req=urllib.request.Request('https://api.openai.com/v1/'+path,data=body,headers={'Content-Type':content,'Authorization':'Bearer '+API_KEY})
    with urllib.request.urlopen(req,timeout=12) as r:return json.load(r)
def transcribe(wav):
    boundary='v'+uuid.uuid4().hex
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\ngpt-transcribe\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="voice.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode()+wav+f'\r\n--{boundary}--\r\n'.encode()
    return api('audio/transcriptions',body,'multipart/form-data; boundary='+boundary)['text']
# Recognition and intent matching share the same read-only vocabulary.
REPORTS = {
    'report':'status', 'ship report':'status', 'what changed':'trend',
    'any advice':'advice', 'landing advice':'landing', 'what is queued':'queue',
    'list queue':'queue', 'queue':'queue', 'how fast are we going':'speed',
    'what is my speed':'speed', 'what s my speed':'speed', 'how fast are we moving':'speed',
    'how fast am i going':'speed', 'what s our speed':'speed', 'what is our speed':'speed',
    'quantum status':'quantum', 'power status':'systems', 'where are we':'location',
    'where am i':'location', 'damage report':'hull', 'how is the hull':'hull',
    'how much fuel is left':'fuel', 'how much fuel do i have':'fuel',
    'how much fuel do i have left':'fuel', 'how are our shields':'shield',
    'how much fuel do we have left':'fuel', 'how are my shields':'shield',
    'where are we going':'navigation',
    'how long will our fuel last':'endurance', 'how long will my fuel last':'endurance',
    'what s my altitude':'altitude', 'what is my altitude':'altitude',
    'what is our altitude':'altitude', 'how high above the ground are we':'radar',
    'vertical speed':'vertical',
    'what s our vertical speed':'vertical', 'how much quantum fuel is left':'quantumfuel',
    'how much hydrogen is left':'hydrogen', 'any warnings':'hazards',
}

def local_engine():
    # Windows PowerShell 5.1 hosts the installed offline English recognizer.
    ps="""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$words=[Console]::In.ReadLine() | ConvertFrom-Json
$rec=[System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Where-Object {$_.Culture.Name -like 'en-*'} | Select-Object -First 1
if (-not $rec) {throw 'Missing English speech recognizer'}
$engine=[System.Speech.Recognition.SpeechRecognitionEngine]::new($rec)
$builder=[System.Speech.Recognition.GrammarBuilder]::new()
$builder.Culture=$rec.Culture
$choices=[System.Speech.Recognition.Choices]::new()
$choices.Add([string[]]$words)
$builder.Append($choices)
$engine.LoadGrammar([System.Speech.Recognition.Grammar]::new($builder))
while ($null -ne ($clip=[Console]::In.ReadLine())) {
$ms=[IO.MemoryStream]::new([Convert]::FromBase64String($clip))
$engine.SetInputToWaveStream($ms)
$r=$engine.Recognize()
$engine.SetInputToNull()
$ms.Dispose()
if ($r -and $r.Confidence -ge 0.68) {[Console]::WriteLine($r.Text)}
else {[Console]::WriteLine('')}
[Console]::Out.Flush()
$clip=$null
}
$engine.Dispose()
"""
    cmd=['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(ps.encode('utf-16le')).decode()]
    return subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))


class LocalRecognizer:
    """Prepare the fixed Windows grammar during capture. No microphone access here."""
    def __init__(self):
        self.proc=None
        self.lock=threading.Lock()
        self.closed=False

    def prepare(self):
        with self.lock:
            if self.closed or self.proc and self.proc.poll() is None:return
            self.reset()
            try:
                self.proc=local_engine()
                words=sorted(set(PHRASES)|dialogue.WORDS|atlas_context.WORDS|atlas_activity.WORDS|set(atlas_widgets.PHRASES)|set(atlas_core.PHRASES)|atlas_core.COMBINATIONS|set(REPORTS)|set(atlas.FIELDS)|{'departure plan','cancel all'})
                self.proc.stdin.write(json.dumps(words).encode()+b'\n')
                self.proc.stdin.flush()
            except OSError:
                self.reset()

    def reset(self):
        proc,self.proc=self.proc,None
        if proc is not None:
            if proc.poll() is None:proc.kill()
            proc.wait()
            try:proc.stdin.close()
            except OSError:pass
            proc.stdout.close()

    def close(self):
        self.closed=True
        proc=self.proc
        if proc and proc.poll() is None:proc.kill()
        with self.lock:self.reset()

    def recognize(self,wav):
        self.prepare()
        with self.lock:
            proc=self.proc
            if proc:
                timeout=threading.Timer(12,proc.kill)
                timeout.daemon=True
                timeout.start()
                try:
                    proc.stdin.write(base64.b64encode(wav)+b'\n')
                    proc.stdin.flush()
                    result=proc.stdout.readline()
                    if result:return result.decode('ascii','ignore').strip()
                except OSError:pass
                finally:timeout.cancel()
                self.reset()
        raise RuntimeError('Windows speech unavailable. Check the English recognizer or type a request.')

class Voice:
    def __init__(self):
        self.stop=threading.Event()
        self.q=queue.Queue();self.names=[];self.voice=0;self.volume=75;self.speed=0;self.enabled=True;self.error='';self.muted=False
        self.refresh_outputs=False;self.outputs=[];self.speaker='';self.neuralDevice=''
        self.cutoff=0
        self.talking=False;self.neural=speech27.Neural(self)
        if sys.platform=='win32':threading.Thread(target=self.run,daemon=True).start()
        else:self.error='Windows speech unavailable • captions only'
    def interrupt(self):
        self.cutoff=CLOCK()
        if self.neural.priority>=0:self.neural.cancel()
    def say(self,phrase,priority=2):
        if self.enabled and not self.muted and self.neural.say(phrase,priority):return
        if self.enabled and not self.error and not self.muted:self.q.put((priority,CLOCK(),phrase))
    def run(self):
        try:
            import pythoncom,win32com.client
            pythoncom.CoInitialize()
            engine=win32com.client.Dispatch('SAPI.SpVoice')
            voices=engine.GetVoices()
            self.names=[voices.Item(i).GetDescription() for i in range(voices.Count)]
            original=engine.AudioOutput
            devices=engine.GetAudioOutputs()
            self.outputs=[devices.Item(i).GetDescription() for i in range(devices.Count)]
            output=''
            busy=10;spoken_at=0
            acknowledging=False
            while not self.stop.is_set():
                if self.refresh_outputs:
                    self.refresh_outputs=False
                    try:
                        fresh=engine.GetAudioOutputs()
                        self.outputs=[fresh.Item(i).GetDescription() for i in range(fresh.Count)]
                        devices=fresh;output=None
                    except Exception:pass
                if self.muted or not self.enabled or busy>=0 and spoken_at<self.cutoff:
                    if busy!=10:engine.Speak('',3);busy=10
                if busy!=10 and engine.WaitUntilDone(0):busy=10
                self.talking=busy!=10
                try:priority,ts,text=self.q.get(timeout=.03)
                except queue.Empty:continue
                if self.muted or not self.enabled or CLOCK()-ts>2.5 or priority>busy or priority>=0 and ts<self.cutoff:continue
                if output!=self.speaker:
                    engine.AudioOutput=devices.Item(self.outputs.index(self.speaker)) if self.speaker in self.outputs else original
                    output=self.speaker
                if self.names:engine.Voice=voices.Item(min(len(self.names)-1,self.voice))
                engine.Volume=self.volume;engine.Rate=self.speed
                flags=1 if acknowledging and busy!=10 and priority==0 else 3
                engine.Speak(speech27.spoken(text),flags|16);busy=priority
                spoken_at=ts;acknowledging=text==speech27.ACK
            engine.Speak('',3)
        except Exception:self.error='SAPI speech unavailable. Check installed Windows voices.'

class Cockpit:
    def __init__(self,client,flight_data,replay):
        self.client=client;self.flight_data=flight_data;self.replay=replay
        self.rec=Recorder(replay=replay);self.monitor=Monitor();self.voice=Voice()
        self.groups={k:True for k in ['altitude','landing','combat','systems']}
        self.limit=2.5;self.autoLimit=True;self.provider='off';self.pending=None;self.caption='';self.heard=''
        self.generation=0;self.counter=0;self.screen='';self.stamp=0;self.lastSession=None;self.seen=0;self.lastFrame=None
        self.lock=threading.RLock();self.stop=threading.Event();self.startTime=0;self.clip=None;self.busy=False;self.app={}
        global API_KEY
        from atlas_key import AtlasKey
        self.atlas_key=AtlasKey()
        API_KEY=self.atlas_key.load()
        self.available=bool(API_KEY);self.key=False;self.valid=False
        self.input=microphone.Microphone();self.mem=atlas.Memory(replay);self.wake=speech27.Wake();self.autoCapture=False
        self.provider='windows'
        from hotas import PTT
        from combat import Prefs
        from hologram import Motion
        self.motion=Motion(replay)
        self.ptt=PTT()
        self.prefs=flight_data.preferences if flight_data else Prefs(replay)
        saved=self.prefs.data['voice']
        self.voice.speaker=saved.get('speaker','')
        self.voice.neuralDevice=saved.get('neuralDevice','')
        for k in self.groups:self.groups[k]=saved.get(k,True)
        for k,a in [('speak','enabled'),('volume','volume'),('rate','speed'),('voice','voice')]:
            if k in saved:setattr(self.voice,a,saved[k])
        if 'neural' in saved:self.voice.neural.enabled=saved['neural'] and self.voice.neural.enabled
        if self.available and saved.get('provider')=='openai':self.provider='openai'
        if saved.get('provider')=='off':self.provider='off'
        self.cards=atlas.AnswerCards(replay)
        self.local=LocalRecognizer()
        self.stage=''
        self.started=0
        self.workspace=atlas_context.Workspace()
        self.clip_view=None
        self.activity=atlas_activity.Activity()
        self.topic=None
        self.request_identity=None
        self.acknowledged=False
        self.last_ms=None
        self.retry_mic=0
        self.resume_wake=saved.get('wake') is True and self.provider==saved.get('provider',self.provider) and self.provider!='off'
        if saved.get('limit'):self.limit=saved['limit'];self.autoLimit=False
        self.worker=threading.Thread(target=self.loop,daemon=True);self.worker.start()
    def reply(self,s,priority=1,screen='',spoken=None):
        self.mem.chat.append((self.heard if priority==0 and self.heard else '',s))
        if priority==0:
            self.lastHeard=self.heard or getattr(self,"lastHeard","")
            self.heard=''
        self.counter+=1;self.caption=s;self.screen=screen;self.stamp=CLOCK()
        if self.prefs.data['style']=='Silent':return
        self.voice.say(spoken or s,priority)
    def report(self,text,spoken=None,widget=None):
        self.cards.add(self.heard,text,widget)
        if self.heard and text:
            self.workspace.bind(self.identity())
            self.workspace.remember(self.cards.recent[0],self.topic,CLOCK())
        self.reply(text,0,spoken=spoken)

    def configure_key(self,action,value):
        global API_KEY
        with self.lock:
            if self.stop.is_set() or self.busy or self.clip is not None:return dict(error='busy')
            if action not in ('save','store','session','remove'):return dict(error='action')
            if action!='remove' and not self.atlas_key.valid(value):return dict(error='format')
            self.resume_wake=False;self.retry_mic=0
            self.wake.close()
            self.input.close()
            self.wake.result=self.wake.error=''
            API_KEY=self.atlas_key.change('save' if action=='store' else action,value)
            self.available=bool(API_KEY)
            self.provider='openai' if self.available and action!='store' else 'windows'
            if action!='session':
                try:self.prefs.put(voice={**self.prefs.data['voice'],'provider':self.provider,'wake':False})
                except OSError:return dict(error='preference')
            return dict(ok=True)
    def activity_fresh(self,now):
        return self.valid and now-getattr(self,'fresh',0)<.8 and now-self.client.last<.8

    def snapshot(self,heartbeat=True):
        if heartbeat:self.seen=CLOCK()
        with self.lock:
            return dict(credential=self.atlas_key.status(),ptt=self.ptt.note,capture=bool(self.ptt.until),input=self.input.status(),landing=self.app,recording=self.rec.enabled,flight=self.rec.id,error=self.rec.error or self.wake.error or self.voice.neural.error or self.voice.error,
                speaking=bool(self.voice.talking or self.voice.neural.playing),
                destination=self.workspace.destination(CLOCK()),
                advisory=self.activity.visible(CLOCK(),self.prefs.data) if self.activity_fresh(CLOCK()) else None,
                cardRevision=self.cards.revision,chat=list(self.mem.chat),jobs=[dict(j) for j in self.mem.jobs],notes=len(self.mem.notes),tokens=self.mem.tokens,requests=self.mem.requests,clips=self.mem.clips,
                wake=bool(self.wake.proc),wakeTest=max(0,int(self.wake.until-CLOCK()+.99)),wakeResult=self.wake.result,wakeError=self.wake.error,awake=self.wake.ready,neural=self.voice.neural.enabled,ready=self.voice.neural.ready,
                neuralName="Lessac High" if speech27.MODEL==speech27.HIGH else "Lessac Medium",
                caption=self.caption,heard=self.heard or getattr(self,"lastHeard",""),counter=self.counter,screen=self.screen,recent=CLOCK()-self.stamp<4,
                pending=self.pending[0] if self.pending else '',groups=self.groups,provider=self.provider,
                limit=self.limit,autoLimit=self.autoLimit,voice=self.voice.voice,names=self.voice.names,volume=self.voice.volume,
                speak=self.voice.enabled,rate=self.voice.speed,available=self.available,recordingMic=self.clip is not None,busy=self.busy,stage=self.stage,lastResponseMs=self.last_ms)
    def shared_cards(self,r):
        # Only enrich answers already present in the shared chat. Never return pins.
        with self.lock:
            if self.stop.is_set():raise ValueError()
            chat=list(reversed(self.mem.chat))
            available=list(self.cards.recent)
            recent=[]
            for i,(q,a) in enumerate(chat):
                if not q:continue
                row=next((v for v in available if (v['question'],v['answer'])==(q,a)),None)
                if row:
                    available.remove(row)
                    recent.append(row)
                else:recent.append(dict(id='r'+str(self.counter-i),question=q,answer=a))
            if r.get('op')=='checkItem':
                self.cards.change(r,recent)
                self.activity.edited(self.cards.recent,CLOCK())
                return self.shared_cards({'op':'cards'})
            if r.get('op')!='cards':raise ValueError()
            return dict(revision=self.cards.revision,recent=recent,pinned=[])

    def settings(self,r,remote=False):
        with self.lock:
            if self.stop.is_set():raise ValueError()
            if r['op']=='display' and not remote:
                self.workspace.bind(self.identity())
                self.workspace.display(r.get('display'),r.get('card'),CLOCK())
                return True
            if r['op']=='activity':
                now=CLOCK()
                action=r.get('action')
                if action=='pause':
                    self.activity.snooze=now+600
                    self.activity.notice=None
                elif action=='resume':self.activity.snooze=0
                elif action=='dismiss':
                    if self.activity.notice and r.get('id')==self.activity.notice['id']:
                        self.activity.notice=None
                elif action=='release':
                    if self.activity.focus==r.get('id'):self.activity.focus=None
                elif action is not None:raise ValueError()
                return dict(self.activity.view(now,self.cards.recent,self.activity_fresh(now)),
                            mode=self.prefs.data.get('assistance','Off'),replay=self.replay)
            if r['op']=='checkItem':
                self.cards.change(r,self.cards.recent)
                self.activity.edited(self.cards.recent,CLOCK())
                return self.cards.view()
            if r['op']=='cards':return self.cards.view()
            if r['op']=='pinAnswer':
                self.cards.pin(r.get('id'),r.get('on'))
                return self.cards.view()
            if r['op']=='capture':
                if self.clip or self.busy:raise ValueError()
                self.ptt.until=CLOCK()+12 if r.get('on') else 0
                self.ptt.last=None;self.ptt.note='Press a HOTAS button' if self.ptt.until else ''
                return self.snapshot()
            if r['op']=='outputs':
                try:
                    import sounddevice as sd
                    outputs=list(speech27.speakers(sd))
                except Exception:outputs=[]
                self.voice.refresh_outputs=True
                return dict(windows=self.voice.outputs,neural=outputs,speaker=self.voice.speaker,neuralDevice=self.voice.neuralDevice)
            if r['op']=='inputs':return self.input.info()
            if r['op']=='meter':
                if self.busy or self.clip or self.wake.proc:raise ValueError()
                if r.get('on') is True:
                    try:
                        self.input.open();self.input.until=CLOCK()+15
                    except Exception:
                        if not self.input.error:self.input.error='Cannot open input. Check Windows audio permissions.'
                elif self.input.until:self.input.close()
                return self.input.status()
            if r['op']=='wakeTest':
                if self.busy or self.clip:raise ValueError()
                if r.get('on') is True:self.start_wake(True)
                elif self.wake.until:self.wake.close();self.input.close();self.wake.result=''
            elif r['op'] in ('input','level'):
                if self.busy or self.clip:raise ValueError()
                self.resume_wake=False;self.retry_mic=0
                self.wake.close();self.wake.error=self.wake.result='';self.input.close()
                if self.prefs.data['voice'].get('wake'):self.prefs.put(voice={**self.prefs.data['voice'],'wake':False})
                if r['op']=='input':
                    self.input.select(r['choice'],r['channel'])
                elif r.get('on') is True:
                    try:
                        self.input.open();self.input.until=CLOCK()+15
                    except Exception:
                        if not self.input.error:self.input.error='Cannot open input. Check Windows audio permissions.'
            elif r['op']=='set':
                k,v=r['key'],r['value']
                if k in ('provider','wake'):self.resume_wake=False;self.retry_mic=0
                if k=='provider' and v in ('off','windows','openai') and (v!='openai' or self.available):
                    if self.busy:raise ValueError()
                    if self.clip:self.mic(False,discard=True)
                    self.wake.close();self.input.close();self.wake.result=self.wake.error='';self.provider=v
                elif k=='wake' and self.provider!='off':
                    if self.clip:self.mic(False,discard=True)
                    if v is True:self.start_wake(False)
                    else:self.wake.close();self.input.close();self.wake.result=''
                elif k=='neural' and self.voice.neural.ready:
                    self.voice.neural.cancel();self.voice.neural.enabled=v is True
                elif k in ('speaker','neuralDevice') and isinstance(v,str) and len(v)<300:setattr(self.voice,k,v)
                elif k in self.groups and type(v)==bool:self.groups[k]=v
                elif k=='speak':self.voice.enabled=v is True
                elif k=='voice' and type(v)==int and 0<=v<len(self.voice.names):self.voice.voice=v
                elif k=='limit' and isinstance(v,(int,float)) and 0<=v<=10:self.autoLimit=v==0;self.limit=v or 2.5
                elif k=='volume' and type(v)==int and 0<=v<=100:self.voice.volume=v
                elif k=='rate' and type(v)==int and -5<=v<=5:self.voice.speed=v
                else:raise ValueError()
                if k in (*self.groups,'wake','speaker','neuralDevice','provider','speak','voice','limit','volume','rate','neural'):
                    self.prefs.put(voice={**self.prefs.data['voice'],**({'wake':False} if k=='provider' else {}),k:v})
            elif r['op']=='remove':self.remove_job(int(r['id']))
            elif r['op']=='forget' and not self.busy:self.forget()
            elif r['op']=='ask':
                if self.clip or not isinstance(r.get('text'),str):raise ValueError()
                if clean(r['text'][:500]).removeprefix('atlas ') in dialogue.STOP:
                    self.interrupt()
                    return self.snapshot()
                if self.busy:raise ValueError()
                self.begin_request(None,self.provider,self.identity(),False,r['text'][:500],self.request_view(r,remote))
            elif r['op']=='speak':self.reply("Atlas here. I'm ready when you are. Let's check your approach.",0)
            elif r['op']=='mic':self.mic(r['on'] is True,view=self.request_view(r,remote))
            elif r['op']=='command':
                if self.busy or self.clip:raise ValueError()
                if not isinstance(r.get('text'),str):raise ValueError()
                self.command(r['text'][:350],False)
                if r['text'] in ALIASES:self.mem.context.append((r['text'],'Request topic: '+r['text']))
            else:raise ValueError()
        return self.snapshot()
    def interrupt(self):
        self.voice.interrupt()
        if self.busy:
            self.generation+=1
            self.request_identity=None
            self.busy=False;self.stage='';self.heard=''
            self.pending=self.awaited=None
    def request_view(self,r,remote):
        if remote:return None
        if 'display' not in r:return ('','')
        token,key=r['display'],r.get('card','')
        self.workspace.bind(self.identity())
        self.workspace.display(token,key,CLOCK())
        return token,key

    def mic(self,on,auto=False,discard=False,view='hardware'):
        if on:
            if self.clip or (auto and self.busy) or self.provider=='off':return
            if self.input.until or self.wake.until:return
            try:
                self.input.open();parts=[];self.input.parts=parts
                if not auto:self.interrupt()
                self.clip_view=self.workspace.hardware(CLOCK()) if view=='hardware' else view
                self.autoCapture=auto;self.checked=self.loud=self.lastLoud=0
                self.voice.muted=True;self.voice.neural.cancel()
                self.clip=(self.input,parts,self.provider,self.identity());self.startTime=CLOCK()
                if self.provider=='windows':
                    threading.Thread(target=self.local.prepare,daemon=True).start()
            except Exception:
                self.voice.muted=False;self.reply(self.input.error or 'Microphone unavailable. Check Voice setup > Microphone.',0)
        elif self.clip:
            stream,parts,provider,identity=self.clip;self.clip=None
            captured=self.clip_view;self.clip_view=None
            stream.parts=None
            # A push-to-talk release can land between the 100 ms input blocks.
            # Keep the final syllable, but never append idle wake-listener audio.
            if not self.wake.proc:
                stream.close()
                tail=bytes(getattr(stream,'buf',b''))
                if tail and parts:parts.append(tail)
            self.voice.muted=False
            if discard or self.autoCapture and self.loud<2 or not provider or len(parts)<2 or CLOCK()-self.seen>2:return
            # Do not pay to transcribe a silent key press.
            if not any(max(map(abs,memoryview(block).cast('h')),default=0)>=80 for block in parts):
                self.reply('No voice detected.',1);return
            audio=b''.join(parts)
            self.begin_request(audio[6400:] if self.autoCapture else audio,provider,identity,self.autoCapture,view=captured)
    def identity(self):
        p=self.client.snapshot()
        return model_id(p),p.get('seat'),p.get('status'),p.get('role'),self.lastSession,self.generation
    def answer(self,text,identity,auto=False,view=('','')):
        text=text.strip()[:500]
        norm=clean(text).removeprefix('atlas ')
        with self.lock:
            if not self.current(identity):return
            self.heard=text
            if not norm:return self.reply('I missed that. Try again.',0)
            if norm in dialogue.STOP:
                self.voice.interrupt();self.heard=''
                return
            self.workspace.bind(identity)
            topic=self.topic
            self.topic=None
            active=topic and topic.active(identity,CLOCK())
            phrasing=dialogue.conversational(norm)
            field=dialogue.FIELD_FOLLOW.get(phrasing)
            follow=dialogue.FOLLOW.get(phrasing)
            reports=[follow] if follow else atlas_core.route(phrasing)
            refresh=False
            if phrasing in atlas_context.WORDS:
                self.pending=self.awaited=None
                now=CLOCK()
                if view is None:
                    return self.reply('Use the local Atlas display for card context.',0)
                token,key=view
                if phrasing in atlas_context.RETURN:
                    row,saved=self.workspace.resume(phrasing,self.activity.focus,self.cards.recent,now,key)
                    if not row:return self.reply('No matching recent task to resume.',0)
                    self.workspace.navigate(token,row,now)
                    if saved:
                        self.topic=dialogue.Topic(saved.names,identity,now,saved.field)
                        return self.reply('Returning to the earlier report. Ask me to refresh it for current readings.',0)
                    return self.reply(atlas_context.checklist(row['widget']),0)
                match=next(((r,t) for r,t in self.workspace.active(self.cards.recent,now) if r['id']==key),None)
                if not match:return self.reply(atlas_context.MISSING,0)
                row,saved=match
                if saved:self.topic=dialogue.Topic(saved.names,identity,now,saved.field)
                if phrasing in atlas_context.CHANGE:
                    packet=self.client.snapshot(stamp=True)
                    situation=atlas_core.Situation.capture(packet,CLOCK(),getattr(self,'fresh',0),self.valid,
                                                          self.replay,self.landing_limit(packet))
                    comparison=atlas_context.compare(row,situation)
                    self.workspace.navigate(token,row,now,comparison)
                    return self.reply(comparison,0)
                if phrasing not in atlas_context.UPDATE:
                    return self.reply(atlas_context.describe(row,phrasing,saved),0)
                if not saved:return self.reply('This is a manual checklist. Mark each step as you verify it.',0)
                refresh=True
                reports=list(saved.names)
                field=saved.field
            if phrasing in dialogue.REPEAT:
                self.pending=self.awaited=None
                if not active:return self.reply('Which report would you like me to check?',0)
                field=topic.field
                reports=list(topic.names)
            if phrasing in dialogue.WHY and active and topic.names:
                self.topic=topic
                self.pending=self.awaited=None
                return self.report(dialogue.explain(topic.names))
            intent=PHRASES.get(norm)
            if intent=='confirm' and auto:return self.reply('Confirm with push to talk or the screen.',0)
            if intent:
                self.command(text,intent=intent)
                self.mem.context.append((text,'Request topic: '+intent))
                return
            self.pending=None;self.awaited=None
            if phrasing in atlas_activity.WORDS:
                now=CLOCK()
                response=self.activity.answer(phrasing,now,self.cards.recent,self.activity_fresh(now))
                return self.report(('Replay. ' if self.replay else '')+response)
            if phrasing in atlas_widgets.PHRASES:
                widget=atlas_widgets.checklist(atlas_widgets.PHRASES[phrasing])
                self.report(widget['title']+' checklist open. Mark each item as you verify it.',widget=widget)
                self.activity.follow(self.cards.recent[0],CLOCK())
                return
            if norm in ('clear queue','cancel all pending instructions','cancel all commands','cancel all'):
                self.mem.jobs.clear();return self.reply('Queue cleared.',0)
            if norm.startswith('cancel ') and norm.split()[-1].isdigit():
                return self.remove_job(int(norm.split()[-1]))
            if norm in ('forget everything','clear memory'):
                if self.cards.pinned or self.cards.damaged:
                    return self.reply('Use Forget in the local Atlas window to confirm clearing saved answers.',0)
                self.forget();return
            if norm.startswith('remember that '):
                note=re.sub(r'^(?:atlas[, ]+)?remember that\s+','',text,flags=re.I)[:150]
                self.mem.save((self.mem.notes+[note])[-6:])
                return self.reply('Saved to my notes. '+note,0)
            if norm in ('what do you remember','read notes','my notes'):
                return self.reply('. '.join(self.mem.notes) or 'No saved preferences.',0)
            slot=field or REPORTS.get(phrasing)
            if slot is None and phrasing in atlas.FIELDS:slot=phrasing
            ctx=list(self.mem.context);notes=list(self.mem.notes)
            online=self.available and self.provider=='openai'
        used=0
        if reports:d={'tools':reports}
        elif slot:d={'reply':'{'+slot+'}'}
        elif norm in ('retract landing gear once we get off the ground and as soon as we get to 15km in altitude trigger quantum spool','retract landing gear once we get off the ground and as soon as we get to 15km in altitute trigger quantum spool','departure plan') or re.fullmatch(r'(?:retract|raise) (?:the )?(?:landing )?gear (?:after|on) (?:takeoff|liftoff) and (?:spool quantum|quantum mode) at 15 (?:km|kilometers|kilometres)',norm):
            d={'jobs':[dict(when='liftoff',task='gear up'),dict(when='altitude',op='>=',value=15000,task='quantum mode')]}
        elif online:
            self.mem.requests+=1
            d,used=atlas.plan(api,text,ctx,notes,[k for k in ALIASES if k not in ('confirm','cancel')],list(TARGETS),self.prefs.data['style'])
        else:d={'reply':'For open conversation, add your OpenAI key in Control Center under Atlas. Local commands remain available.'}
        with self.lock:
            self.mem.tokens+=used
            if not self.current(identity):return
            self.heard=text
            names=atlas_core.validate(d) if 'tools' in d else ()
            p=self.client.snapshot(stamp=True)
            now=CLOCK()
            fresh=self.valid and now-p['_sample_time']<.8 and now-self.fresh<.8
            if names:
                rate=self.flight_data.braking_rate() if fresh and 'braking' in names and self.flight_data else 0
                context=atlas_core.Situation.capture(p,now,getattr(self,'fresh',0),fresh,self.replay,self.landing_limit(p),rate)
                result=atlas_core.render(names,context)
                self.topic=dialogue.Topic(names,identity,CLOCK())
                speech=dialogue.delivery(result,self.prefs.data['style'],dialogue.urgent(context)) if 'objective' not in names and 'brief' not in names else result
                self.report(result,speech,atlas_widgets.snapshot(names,context))
                if refresh:self.workspace.navigate(token,self.cards.recent[0],CLOCK())
                self.mem.context.append((text[:350],'Local reports: '+', '.join(names)))
                return
            cmd=d.get('command') or '';jobs=d.get('jobs') or [];template=atlas.choose_reply(d,p if fresh else {})
            if not isinstance(template,str) or not isinstance(cmd,str) or cmd in ('confirm','cancel') or cmd and jobs or d.get('cases') and (cmd or jobs):raise ValueError()
            if jobs:
                if not fresh or not p.get('flying'):return self.reply('Take the pilot seat to queue instructions.',0)
                if not isinstance(jobs,list) or len(jobs)>4 or len(self.mem.jobs)+len(jobs)>10:raise ValueError()
                new=[atlas.check_job(j,p,list(TARGETS),CLOCK()) for j in jobs]
                for j in new:
                    self.mem.serial+=1;j['id']=self.mem.serial
                self.mem.jobs.extend(new)
                template='Queued. '+' '.join(atlas.spoken(j)+', '+(j['message'] or j['task'])+'.' for j in new)
                if any(j['task']=='quantum mode' for j in new):template+=' Mode selection only. Check spool on the drive.'
                if any(j['task'] in TARGETS for j in new):template+=' I will ask before any ship action.'
                self.reply(template,0)
            elif cmd:
                if cmd not in ALIASES:raise ValueError()
                self.command(text,intent=cmd);template='Request topic: '+cmd
            else:
                if not template.strip():raise ValueError()
                if slot:self.topic=dialogue.Topic((),identity,CLOCK(),slot)
                widget=None
                if fresh and slot in atlas_widgets.FIELDS:
                    ctx=atlas_core.Situation.capture(p,now,self.fresh,fresh,self.replay,self.landing_limit(p))
                    widget=atlas_widgets.snapshot(atlas_widgets.FIELDS[slot],ctx)
                self.report(self.mem.render(template[:850],p if fresh else {},self.app if fresh else {}),widget=widget)
            if refresh:self.workspace.navigate(token,self.cards.recent[0],CLOCK())
            self.mem.context.append((text[:350],('Conditional advice about '+','.join(r['field'] for r in d['cases'])) if d.get('cases') else template[:350]))
    def forget(self):
        self.topic=None
        self.cards.clear()
        self.workspace=atlas_context.Workspace()
        self.clip_view=None
        self.activity=atlas_activity.Activity()
        self.mem.save([]);self.mem.context.clear();self.mem.chat.clear();self.lastHeard='';self.heard=''
        self.reply('Conversation, pinned answers and saved preferences cleared.',0)
    def remove_job(self,i):
        n=len(self.mem.jobs)
        self.mem.jobs[:]=[j for j in self.mem.jobs if j['id']!=i]
        self.reply('Removed instruction '+str(i)+'.' if len(self.mem.jobs)<n else 'No matching instruction.',0)
    def watch_jobs(self,p,now):
        self.mem.sample(p,now)
        for j in self.mem.jobs:
            if not j['ready'] and atlas.due(j,p,now):j['ready']=now
        if self.pending or self.awaited or self.clip or self.busy or now-self.stamp<1.7 or now-self.seen>2:return
        for j in list(self.mem.jobs):
            if not j['ready']:continue
            self.mem.jobs.remove(j)
            task=j['task'];self.heard='Instruction '+str(j['id'])+' / '+j['label']
            lead=atlas.spoken(j).capitalize()+'.'
            if task=='reminder':self.reply(lead+' Reminder. '+j['message'],0)
            elif task in atlas.PAGES:self.reply('Display updated.',0,task.split()[-1])
            elif task in TARGETS:
                if now-j['ready']>25:return self.reply('Request expired. Check '+task+'.',0)
                if task=='gear up' and p['ship'].get('flight',{}).get('state',{}).get('is_landed') is not False:return self.reply('Gear retraction skipped. Check ground contact.',0)
                self.propose(task,p,lead)
            return
    def start_wake(self,test):
        self.wake.close();self.input.close();self.wake.result=self.wake.error=''
        try:
            self.wake.confidence=self.prefs.data['confidence']/100;self.input.open();self.input.wake=self.wake;self.wake.start(test)
        except Exception as exc:
            self.wake.close();self.input.close()
            self.wake.error=self.input.error or 'Mic unavailable: '+str(exc)[:100]
    def wake_step(self,now):
        self.wake.muted=bool(self.clip or self.busy or self.voice.talking or self.voice.neural.playing)
        if self.wake.until:
            if self.wake.hit.is_set() or now>=self.wake.until or now-self.seen>2:
                self.wake.result='Atlas detected locally. Enable Open mic to use it.' if self.wake.hit.is_set() else 'No wake word detected. Check input level and say Atlas alone.'
                self.wake.close();self.input.close()
            return
        if now-self.seen>2:
            if self.wake.proc:self.wake.close()
            return
        if self.wake.hit.is_set():
            self.wake.hit.clear()
            if not self.clip and not self.busy and not self.voice.talking and not self.voice.neural.playing and now-self.stamp>1:
                self.mic(True,True)
                if self.clip and sys.platform=='win32':
                    import winsound
                    threading.Thread(target=winsound.Beep,args=(840,85),daemon=True).start()
        if self.clip and self.autoCapture:
            parts=self.clip[1]
            while self.checked<len(parts):
                samples=memoryview(parts[self.checked]).cast('h')
                self.checked+=1
                if self.checked>2 and sum(abs(i) for i in samples)/len(samples)>190:self.loud+=1;self.lastLoud=self.checked
            if self.loud>=2 and self.checked-self.lastLoud>=6:self.mic(False)
            elif self.loud<2 and now-self.startTime>4:self.mic(False)
    def begin_request(self,audio,provider,identity,auto=False,text='',view=None):
        self.started=CLOCK()
        self.request_identity=identity
        self.request_counter=self.counter
        self.acknowledged=False
        self.busy=True
        self.stage='Transcribing' if audio is not None else 'Thinking'
        threading.Thread(target=self.process,args=(audio,provider,identity,auto,text,view),daemon=True).start()

    def landing_limit(self,p):
        if not self.autoLimit:return self.limit
        size=p.get('rangeHint',35)
        return 3 if size<=20 else 1.5 if size>=75 else 2.5

    def current(self,identity):
        return not self.stop.is_set() and CLOCK()-self.seen<=2 and identity==self.identity()

    def progress(self,now):
        # Called on the regular cockpit tick. Never add filler to chat or AI context.
        if not self.busy or self.acknowledged or self.request_identity is None or now-self.started<.35:return
        self.acknowledged=True
        if not self.current(self.request_identity) or self.counter!=self.request_counter:return
        self.stage='Working'
        if self.prefs.data['style']!='Silent' and not self.pending and not self.clip and not self.voice.talking and not self.voice.neural.playing:
            self.voice.say(speech27.ACK,2)

    def process(self,audio,provider,identity,auto=False,text='',view=None):
        failure=None
        try:
            if not self.current(identity):return
            if audio is not None:
                buf=io.BytesIO()
                with wave.open(buf,'wb') as w:
                    w.setparams((1,2,16000,0,'NONE',''));w.writeframes(audio)
                if provider=='openai' and self.provider=='openai' and self.available:
                    self.mem.clips+=1;text=transcribe(buf.getvalue())
                else:text=self.local.recognize(buf.getvalue())
                with self.lock:
                    if not self.current(identity):return
                    if not self.acknowledged:self.stage='Thinking'
            self.answer(text,identity,auto,view)
        except urllib.error.HTTPError as exc:failure='OpenAI request failed. HTTP '+str(exc.code)+'.'
        except RuntimeError:failure='Check the Windows English recognizer or type your request.' if self.stage=='Transcribing' or audio is not None and provider=='windows' else 'Request failed. Check your Atlas settings.'
        except (ValueError,TypeError,KeyError,IndexError,OverflowError):failure='I could not verify that request. Please rephrase it.'
        except Exception:failure='Request failed. Check your connection, storage or speech setup.'
        finally:
            with self.lock:
                if self.request_identity is identity:
                    if not self.current(identity):self.heard=''
                    self.last_ms=round(1000*(CLOCK()-self.started))
                    self.busy=False
                    self.stage=''
                    if failure and self.current(identity):self.reply(failure,0)
    def command(self,text,ai=False,intent=None,lead=''):
        self.topic=None
        self.heard=text[:500]
        intent=intent or PHRASES.get(clean(text),'unknown')
        p=self.client.snapshot(stamp=True);s=p.get('ship',{});f=s.get('flight',{});x=f.get('instruments',{})
        def tell(msg,screen=''):
            text=(lead+' '+msg).strip()
            if intent in ('status','fuel','shields','gear status','altitude','stopping distance'):
                name={'fuel':'reserves','shields':'integrity','stopping distance':'braking'}.get(intent)
                if name:self.topic=dialogue.Topic((name,),self.identity(),CLOCK())
                else:self.topic=dialogue.Topic((),self.identity(),CLOCK(),{'gear status':'gear','altitude':'radar','status':'status'}[intent])
                widget=None
                if intent in atlas_widgets.FIELDS and self.valid:
                    ctx=atlas_core.Situation.capture(p,CLOCK(),self.fresh,True,self.replay,self.landing_limit(p))
                    widget=atlas_widgets.snapshot(atlas_widgets.FIELDS[intent],ctx)
                self.report(text,dialogue.delivery(text,self.prefs.data['style']) if name else None,widget)
            else:self.reply(text,0,screen)
        pending=self.pending;self.pending=None
        if intent=='cancel':self.awaited=None;return tell('Cancelled.')
        if intent=='confirm':
            if not pending or pending[1]<CLOCK() or pending[2]!=self.identity():return tell('No current request.')
            self.checklist=pending[3]
            return self.execute(pending[0],p)
        self.awaited=None
        if intent=='unknown':return tell('Please repeat one command.')
        if not s or not self.valid or CLOCK()-self.client.last>.8:return tell('No current vehicle data.')
        if intent=='status':return tell(self.mem.render('{status}',p,self.app))
        if intent in TARGETS:
            return self.propose(intent,p,lead)
        if intent=='prepare for landing':
            st=f.get('state',{})
            action='gear down' if st.get('gear')==1 else 'vtol on' if st.get('gear')==3 and st.get('vtol')==1 else None
            if action:return self.propose(action,p,lead,'landing')
            return tell('Landing display. '+('Gear down.' if st.get('gear')==3 else 'Check landing gear.')+(' V T O L active.' if st.get('vtol')==3 else ''),'landing')
        if intent in ('show quantum','show landing','show braking','show shields','auto layout'):return tell('Display updated.',intent.split()[-1])
        if intent=='gear status':return tell('Gear '+{1:'up',2:'deploying',3:'down',4:'retracting'}.get(f.get('state',{}).get('gear'),'unknown')+'.')
        if intent=='fuel':return tell('Hydrogen '+fmt(x.get('hydrogen_fuel'))+'. Quantum fuel '+fmt(x.get('quantum_fuel'))+'.')
        if intent=='altitude':return tell('Radar altitude unavailable.' if self.app.get('height') is None else str(round(self.app['height']))+' metres.')
        if intent=='stopping distance':
            dec=self.flight_data.braking_rate() if self.flight_data else 0
            if not dec or x.get('speed') is None:return tell('Insufficient braking data.')
            return tell('Estimated stopping distance, '+str(round(x['speed']**2/(2*dec)))+' metres.')
        if intent in ('shields','status'):return tell('Shields '+fmt(s.get('shields',{}).get('level'))+'. Hull '+fmt(s.get('health'))+'.')
        tell('Command unavailable.')
    def propose(self,intent,p,lead='',screen=''):
        name,field,target=TARGETS[intent];s=p.get('ship',{})
        state=read_state(s,field) if field else None
        if intent=='gear up' and s.get('flight',{}).get('state',{}).get('is_landed') is not False and state!=target:
            return self.reply('Gear stays down until airborne. Use departure plan to queue it.',0,screen)
        if field and state==target:return self.reply('Already set. '+intent+'.',0,screen)
        if field and (state is None or field!='lights' and not state or field in ('gear','vtol') and state not in (1,3)):
            return self.reply('Check '+field+' status first.',0,screen)
        if not self.client.controls or not p.get('flying'):return self.reply('Read only. Check '+intent+'.',0,screen)
        if not self.client.supports(name):return self.reply(intent.capitalize()+' is unavailable. Check the ship controls.',0,screen)
        self.pending=(intent,CLOCK()+12,self.identity(),screen=='landing')
        self.reply((lead+' Confirm '+intent+'?').strip(),0,screen)
    def execute(self,intent,p):
        name,field,target=TARGETS[intent]
        if not self.valid or not p.get('flying') or CLOCK()-self.client.last>.8:return self.reply('No current pilot data.')
        if field and read_state(p['ship'],field)==target:return self.reply('Already set. '+intent+'.')
        if field and (read_state(p['ship'],field) is None or field in ('gear','vtol') and read_state(p['ship'],field) not in (1,3)):
            return self.reply('Check '+field+' status first.',0)
        if intent=='gear up' and p['ship'].get('flight',{}).get('state',{}).get('is_landed') is not False:return self.reply('Check ground contact before retracting gear.',0)
        result=self.client.trigger(self.client.actions.index(name),p['ship'].get('class_name'))
        if result!='Accepted':return self.reply(result,0)
        if not field:return self.reply('Quantum mode request accepted. Verify spool on the drive.' if intent=='quantum mode' else 'Request accepted.',0)
        self.reply('Command accepted.',0)
        self.awaited=(intent,self.identity(),CLOCK()+5,self.checklist)
    awaited=None
    checklist=False
    def loop(self):
        fault=False
        while not self.stop.wait(.055):
            try:
                with self.lock:self.step()
                if fault:notify('Atlas','Recovered');fault=False
            except Exception as e:
                self.pending=None;self.valid=False
                fault=True;notify('Atlas','Fault')
                self.caption='Copilot interrupted: '+type(e).__name__
    def step(self):
        now=CLOCK()
        self.progress(now)
        if (self.resume_wake and self.seen and now-self.seen<1 and now>=self.retry_mic
            and not self.clip and not self.input.until and not self.busy):
            self.resume_wake=False
            if not self.wake.proc and self.provider!='off':
                self.start_wake(False)
                if self.input.error and self.prefs.data['voice'].get('wake') is True:
                    self.resume_wake=True;self.retry_mic=now+10
        if self.input.stream is not None:
            if now-self.input.last>2:
                self.input.error='Audio stream stopped. Check the selected input.'
                if self.wake.proc and not self.wake.until and self.prefs.data['voice'].get('wake') is True:
                    self.resume_wake=True;self.retry_mic=now+10
                self.wake.close()
                if self.clip:self.mic(False,discard=True)
                self.input.close()
            elif self.input.until and (now>=self.input.until or now-self.seen>2):self.input.close()
            elif not self.input.until and not self.clip and not self.wake.proc:self.input.close()
        self.wake_step(now)
        if sys.platform=='win32' and now-self.seen<2:
            self.motion.poll(self.ptt,now)
            down=self.ptt.read(self.prefs,now) and self.provider!='off'
            if down!=self.key:self.key=down;self.mic(down)
        if self.pending and now>self.pending[1]:
            self.pending=None;self.reply('Request expired.',2)
        if self.clip and (now-self.startTime>20 or now-self.seen>2):self.mic(False)
        if now-self.seen>2:
            self.pending=None;self.mem.jobs.clear();self.key=False
        with self.client.lock:
            p=self.client.packet;stamp=self.client.last
        if stamp==self.lastFrame and now-getattr(self,'fresh',0)<.8:return
        if p.get('seq') is not None and getattr(self,'lastSeq',None)==p['seq'] and now-getattr(self,'fresh',0)<.8:return
        if now-stamp>.8 or stamp==self.lastFrame or (p.get('seq') is not None and getattr(self,'lastSeq',None)==p['seq']):
            if self.valid:
                self.generation+=1
                if self.mem.jobs:self.reply('Telemetry interrupted. Queue cleared.',0)
                self.mem.jobs.clear();self.mem.samples.clear()
                self.workspace=atlas_context.Workspace()
                self.topic=None
            self.activity.disconnect()
            self.valid=False;self.app={};self.pending=self.awaited=None;self.monitor.reset()
            with self.rec.lock:self.rec.finish()
            return
        self.lastFrame=stamp;self.lastSeq=p.get('seq');self.fresh=now
        if self.lastSession!=model_id(p) or not p.get('flying') and self.pending:
            self.generation+=1
            self.pending=self.awaited=None;self.lastSession=model_id(p)
        seat=(model_id(p),p.get('seat'),p.get('role'))
        if getattr(self,'oldSeat',None)!=seat:
            self.workspace=atlas_context.Workspace()
            self.topic=None
        if getattr(self,'oldSeat',None)!=seat or not p.get('ship'):
            if self.mem.jobs:self.reply('Seat changed. Queue cleared.',0)
            self.mem.jobs.clear();self.mem.samples.clear();self.pending=self.awaited=None;self.oldSeat=seat
        self.valid=True
        limit=self.landing_limit(p)
        self.monitor.options=self.prefs.data
        app,cur,events,alerts=self.monitor.sample(p,now,limit)
        if self.flight_data:
            if any(e.startswith('Touchdown /') for e in events):
                self.flight_data.touchdown(model_id(p),(app.get('touch') or {}).get('score'))
            cue=self.flight_data.take_warning(seat[:2],now)
            muted=self.prefs.data['muted']
            if (cue and p.get('flying') and 'prediction' not in muted
                    and not any(cue[2].startswith(name) and tag in muted
                                for name,tag in [('Hull','hull'),('Shields','shield')])):
                alerts.append((1,cue[1],cue[2]))
        self.app=app
        self.rec.sample(now,p,app,cur,events)
        self.activity.sample(p,seat,events,app,now,time.time(),self.prefs.data)
        if any(priority==0 for priority,_,_ in alerts):self.activity.quiet=now+6
        if self.awaited:
            intent,ident,expiry,check=self.awaited
            name,field,target=TARGETS[intent]
            if ident!=self.identity():self.awaited=None
            elif read_state(p.get('ship',{}),field)==target:
                self.awaited=None
                if check and intent=='gear down' and read_state(p['ship'],'vtol')==1:
                    self.propose('vtol on',p,'Gear down.')
                else:self.reply(intent.capitalize()+'.',0)
            elif now>expiry:self.awaited=None;self.reply('Check '+field+'. State unconfirmed.',0)
        if p.get('flying') and p.get('ship'):self.watch_jobs(p,now)
        if now-self.seen<2 and not self.clip and (p.get('flying') or not p.get('ship')):
            for priority,group,phrase in alerts:
                if self.groups[group] and (priority==0 or now-self.stamp>1 and not self.pending and not self.busy):
                    self.reply(phrase,-1 if priority==0 else priority);break
            if (not alerts and not self.pending and not self.awaited and not self.busy
                    and now-self.stamp>2 and self.groups['systems'] and self.prefs.data['style']!='Silent'
                    and self.voice.enabled and not self.voice.talking and not self.voice.neural.playing):
                phrase=self.activity.speak(now,self.prefs.data)
                if phrase:self.voice.say(phrase,2)
    lastFrame=None
    def close(self):
        self.stop.set()
        self.worker.join(timeout=2)
        self.local.close()
        with self.lock:
            self.wake.close();self.voice.neural.cancel()
            self.input.close()
            self.voice.enabled=False;self.voice.stop.set();self.pending=None
            with self.rec.lock:
                self.rec.enabled=False
                if self.rec.db:self.rec.db.close()
