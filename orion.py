"""Local, opt-in WinWing Orion 2 vibration output. No joystick input changes.
Report format and supported IDs based on Apch132/MSFS-Orion-Vibration-Bridge
(lib/vibration-core.js and lib/bridge/create-bridge.js). See ORION-LICENSE.txt.
"""
import storage
import json, math, threading, time
from pathlib import Path
from contextlib import suppress

VID=0x4098
STICK,THROTTLE=0xBEA8,0xBD64
MOTORS=((STICK,7,0xbe),(THROTTLE,1,0xbf),(THROTTLE,2,0xbf))
from flight import Profiles, Effects, ZERO, valid
def report(i,value):
    _,a,b=MOTORS[i]
    return bytes([2,a,b,0,0,3,0x49,0,max(0,min(255,round(value))),0,0,0,0,0])

class Orion:
    def __init__(self,client,replay=False):
        self.sent38=ZERO
        self.client=client
        self.replay=replay
        self.lock=threading.RLock()
        self.savedPath=storage.DATA/('replay-grips.json' if replay else 'grips.json')
        self.remembered=storage.read(self.savedPath)
        self.retryAt=0;self.paused=False
        self.quit=threading.Event()
        from combat import Combat,Prefs
        self.combat=Combat(Prefs(replay))
        from prediction import Computer
        self.computer=Computer()
        self.profiles=Profiles(replay=replay)
        self.output=ZERO
        self.sampleTime=0
        self.tuneRev=-1
        self.demo=None
        self.hw={}
        self.effects=Effects()
        self.note='Off • scan to check USB IDs'
        self.pulse=None
        self.seen=0
        self.worker=threading.Thread(target=self.run,daemon=True)
        self.worker.start()
    @property
    def cfg(self):return self.profiles.prefs['cfg']
    def status(self):
        with self.lock:return self._snapshot()
    def _snapshot(self):
        return dict(sent=self.sent38,face=self.effects.lastFace if 'Impact' in self.effects.active else '',remembered=self.remembered,paused=self.paused,note=self.note,stick=STICK in self.hw,throttle=THROTTLE in self.hw,cfg=self.cfg,
            prediction=self.computer.view(time.monotonic()),leaders=self.effects.leaders,dips=self.effects.dips,mass=self.effects.mass,output=self.output,active=self.effects.active,air=self.effects.zone,
            pressure=round(self.effects.q,2),acceleration=round(self.effects.a,2),fresh=self.effects.valid and time.monotonic()-self.effects.fresh<.35)
    def request(self,r):
        with self.lock:
            op=r.get('op')
            if op=='remember':
                selection={k:r.get(k) is True for k in ('stick','throttle','auto')}
                if selection['auto'] and not (selection['stick'] or selection['throttle']):raise ValueError()
                storage.write(self.savedPath,selection);self.remembered=selection
                if selection['auto'] and ((not selection['stick'] and STICK in self.hw) or (not selection['throttle'] and THROTTLE in self.hw)):
                    self.close('Changing devices')
                self.paused=False;self.retryAt=0
            elif op=='stop':
                self.paused=True;self.close('Off • auto start paused')
            elif op in ('scan','enable'):
                if op=='enable' and not r.get('_retry'):
                    self.paused=not (self.remembered.get('auto') is True and
                                     all(bool(r.get(k))==bool(self.remembered.get(k)) for k in ('stick','throttle')))
                    self.retryAt=time.monotonic()+8
                    self.close('Off')
                try:
                    import hid
                    found=hid.enumerate(VID,0)
                    ids=sorted(set(d['product_id'] for d in found))
                    self.note='Detected: '+(', '.join(f'{x:04X}' for x in ids) or 'no 4098 devices')
                    if op=='enable':
                        for pid,k in [(STICK,'stick'),(THROTTLE,'throttle')]:
                            if pid in self.hw or r.get(k) is not True:continue
                            rows=[d for d in found if d['vendor_id']==VID and d['product_id']==pid]
                            if not rows:continue
                            if len(rows)>1:
                                rows=[d for d in rows if d.get('usage_page')==1 and d.get('usage') in (4,5,8)]
                            if len(rows)!=1:continue
                            dev=hid.device()
                            dev.open_path(rows[0]['path'])
                            self.hw[pid]=dev
                        if self.hw:
                            if not r.get('_retry'):self.write(ZERO)
                            self.seen=time.monotonic()
                            storage.notify('Haptics','Connected')
                            self.note='Test only • replay' if self.replay else 'Enabled • live effects'
                        else:self.note+=' • no unique supported device selected'
                except ImportError:self.note='Missing hidapi • repair the installation'
                except Exception:
                    if op=='scan':self.note='USB scan failed'
                    else:self.close('USB open failed • check other vibration software')
            elif op=='save':
                cfg=r.get('cfg')
                if not valid(cfg):raise ValueError()
                self.profiles.save(r.get('id'),{'cfg':cfg})
            elif op=='preview':
                if not self.replay or not self.hw or r.get('id')!=self.profiles.id:raise ValueError()
                name=r.get('effect','Collapse')
                if name not in self.cfg['fx']:raise ValueError()
                self.demo=time.monotonic(),name
                self.pulse=None
            elif op=='test':
                i=r.get('i')
                if type(i)!=int or i not in range(3) or MOTORS[i][0] not in self.hw:raise ValueError()
                self.demo=None;self.pulse=i,time.monotonic()
            elif op!='status':raise ValueError()
            return self._snapshot()
    def write(self,out):
        self.sent38=tuple(v if MOTORS[i][0] in self.hw else 0 for i,v in enumerate(out))
        for i,(pid,_,_) in enumerate(MOTORS):
            if pid in self.hw:
                if self.hw[pid].write(report(i,out[i]))<14:raise OSError()
    def close(self,note):
        self.sent38=ZERO
        for i,(pid,_,_) in enumerate(MOTORS):
            if pid in self.hw:
                with suppress(Exception):self.hw[pid].write(report(i,0))
        for dev in self.hw.values():
            with suppress(Exception):dev.close()
        if self.hw:storage.notify('Haptics','Disconnected')
        self.hw.clear()
        self.demo=None
        self.pulse=None
        self.note=note
    def tick(self,now):
        with self.client.lock:
            sample=self.client.last
            packet=self.client.packet
        from flight import model_id
        key=model_id(packet)
        if key!=self.profiles.id:
            self.profiles.switch(key)
            self.computer.__init__()
        if self.tuneRev!=self.profiles.rev:
            self.effects=Effects();self.tuneRev=self.profiles.rev;self.demo=None
        if sample!=self.sampleTime:
            self.sampleTime=sample
            self.effects.sample(packet,sample,self.profiles)
            self.computer.sample(packet,sample,self.profiles,self.effects)
            self.combat.sample(packet,sample,self.cfg)
        if not getattr(self.effects,'fire',False):self.combat.signal=0;self.combat.start=-10
        self.effects.kick=self.combat.tick(now,self.cfg)
        self.output=self.effects.render(now,self.cfg)
        if (not self.replay and not self.paused and self.remembered.get('auto') is True and
            self.seen and now-self.seen<1 and now>=self.retryAt and
            ((self.remembered.get('stick') is True and STICK not in self.hw) or
             (self.remembered.get('throttle') is True and THROTTLE not in self.hw))):
            self.retryAt=now+8
            self.request(dict(op='enable',_retry=True,stick=self.remembered.get('stick'),throttle=self.remembered.get('throttle')))
        if not self.hw:return
        if now-self.seen>2:
            self.close('Stopped • display disconnected')
            return
        if self.demo is not None:
            start,name=self.demo
            continuous=name in ('Idle','Angular','Linear','Load','Shaker','Skim','Brake','Buffet','Instability','Critical','Reentry','Travel','Boost','Accel')
            demo=Effects()
            demo.mass=self.effects.mass
            seconds=1.5 if continuous else self.cfg['fx'][name][2]/1000*(1 if name=='Collapse' else demo.mass)
            if now-start<seconds:
                demo.valid=True;demo.fresh=now
                if continuous:demo.cont[name]=demo.sm[name]=min(1,(now-start)*3)
                else:demo.events[name]=(start,1)
                self.write(demo.render(now,self.cfg))
                return
            self.demo=None
        if self.pulse and now-self.pulse[1]<.4:
            i=self.pulse[0]
            values=[0,0,0]
            values[i]=round(2.55*min(35,self.cfg[('stick','left','right')[i]]*self.cfg['master']/100))
            self.write(values)
            return
        self.pulse=None
        self.write(ZERO if self.replay else self.output)
    def run(self):
        while not self.quit.wait(.02):
            with self.lock:
                try:self.tick(time.monotonic())
                except Exception as e:
                    storage.notify('Haptics','Fault')
                    self.close('Output stopped • '+type(e).__name__)
    def shutdown(self):
        self.quit.set()
        with self.lock:self.close('Off')
        self.worker.join(timeout=1)
