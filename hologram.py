"""Local-only model inventory and joystick axes. No HID writes."""
import storage
import json, re, math, threading, time
from pathlib import Path
ROOT=storage.DATA
ROLES=('roll','pitch','yaw')
def filename(ship):
    stem=re.sub(r'[^A-Za-z0-9_-]','_',ship.get('class_name') or ship.get('name') or '')[:110]
    return stem+'.glb' if stem else ''
def resolve(ship):
    name=filename(ship)
    p=ROOT/'models'/name
    return p if name and p.is_file() and not p.is_symlink() and p.stat().st_size<=32000000 else None

class Motion:
    def __init__(self,replay,root=ROOT):
        self.path=root/('replay-motion.json' if replay else 'motion.json')
        self.lock=threading.RLock()
        self.scan=0;self.axes={};self.note=''
        self.cfg=dict(style='Hologram',motion=100,axes={},turns={},shields=True)
        try:self.save(storage.load(self.path),False)
        except (ValueError,OSError,TypeError,KeyError,AttributeError):pass
    def save(self,d,write=True):
        if not isinstance(d,dict) or d.keys()!=self.cfg.keys():raise ValueError()
        if d['style'] not in ('Hologram','Tactical','Wireframe','Classic') or d['motion'] not in (0,50,100,150) or type(d['shields'])!=bool:raise ValueError()
        if not isinstance(d['turns'],dict) or not all(type(k)==str and len(k)<=120 and v in (0,90,180,270) for k,v in d['turns'].items()):raise ValueError()
        if not isinstance(d['axes'],dict):raise ValueError()
        for role,a in d['axes'].items():
            if role not in ROLES or not isinstance(a,dict) or set(a)!=set(('id','center','invert','dead')):raise ValueError()
            if not isinstance(a['id'],str) or len(a['id'])>120 or type(a['invert'])!=bool or a['dead'] not in (3,6,10,15):raise ValueError()
            if type(a['center']) not in (int,float) or not -.5<=a['center']<=.5:raise ValueError()
        with self.lock:
            if write:
                storage.write(self.path,d)
            self.cfg=d
    def poll(self,ptt,now):
        if not self.cfg['axes'] and now>=self.scan:
            self.axes={};return
        try:
            ptt.pump()
            axes={}
            for i,j in enumerate(ptt.joys):
                for k in range(j.get_numaxes()):
                    v=j.get_axis(k)
                    if math.isfinite(v):
                        axes[f'{j.get_guid()}-{i}-{k}']=[f'{i+1} · {j.get_name()[:30]} / A{k+1}',round(v,4)]
            self.axes=axes
            self.note='' if axes else 'No axes detected. Connect before launching.'
        except Exception:
            self.axes={};self.note='Joystick unavailable. Reconnect and restart.'
    def view(self):
        with self.lock:
            a=self.axes;d=self.cfg;live={}
            for role,b in d['axes'].items():
                if b['id'] not in a:continue
                v=a[b['id']][1]-b['center']
                dz=b['dead']/100
                live[role]=math.copysign(min(1,max(0,abs(v)-dz)/(1-dz)),v)*(-1 if b['invert'] else 1)
            return dict(cfg=d,live=live,available=a if self.scan>time.monotonic() else {},note=self.note)
