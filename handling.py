"""Local, bounded flight-response observations. No positions, pilot IDs or raw flight log."""
import storage
from pathlib import Path
import json,statistics,math,threading
class Abort(ValueError):pass

def instruments(p):
    s=p.get('ship') or {};f=s.get('flight',{});x=f.get('instruments',{});st=f.get('state',{})
    flags=f.get('settings',{});m=s.get('master_mode',{})
    if not p.get('flying') or s.get('type')!=1 or type(st.get('is_landed'))!=bool:raise Abort('Pilot and contact state required')
    if st.get('gear') not in (1,2,3,4):raise Abort('Gear state missing')
    if s.get('power',{}).get('engines') is not True:raise Abort('Check engines')
    if flags.get('ifcs_coupled',{}).get('active') is not True:raise Abort('Enable coupled flight')
    if flags.get('ifcs_gravity_compensation',{}).get('active') is not True:raise Abort('Enable gravity compensation')
    if flags.get('ifcs_cruise_mode',{}).get('active') is not False:raise Abort('Turn off built-in cruise')
    if s.get('quantum_travel',{}).get('state') in (3,4):raise Abort('Quantum active')
    if any(s.get('annunciators',{}).get(k,0)>=3 for k in ('prox','misl','hit')):raise Abort('Proximity / combat alert')
    return dict(gear=st['gear'],landed=st['is_landed'],speed=x.get('speed'),msl=x.get('altitude'),agl=x.get('radar_altitude'),vs=x.get('vertical_speed_indicator'),
                heading=x.get('heading'),mode=m.get('mode'),ready=m.get('spooled',False))

def ship_id(p):
    ship=p.get('ship') or {}
    model=str(ship.get('class_name') or '').strip()
    make=str(ship.get('manufacturer') or model.partition('_')[0]).strip()
    return (make+' / '+model) if model and model.lower() not in ('unknown','default') else ''

def robust(rows):
    if len(rows)<3:return None
    values=[r[1] for r in rows]
    mid=statistics.median(values)
    ok=[x for x in values if abs(x-mid)<=.35*mid]
    if len(ok)<max(3,len(rows)*.6):return None
    return round(statistics.median(ok),2)

class History:
    def __init__(self,replay=False,path=None):
        self.path=path or storage.DATA/('ship-handling.json')
        self.lock=threading.RLock();self.replay=replay;self.issue=''
        self.db={};self.last=None;self.window=None;self.blocked=False;self.quiet=0
        if not replay and self.path.exists():
            try:
                raw=storage.load(self.path)
                for k,x in raw.items():
                    if type(x['enabled'])!=bool:raise ValueError()
                    for metric in ('slow','pitch'):
                        if not isinstance(x[metric],list):raise ValueError()
                        for source,v in x[metric]:
                            if source not in ('manual','route') or type(v) not in (float,int) or not 0<v<=200:raise ValueError()
                self.db=raw
            except (OSError,ValueError,KeyError,TypeError,AttributeError):self.issue='History unreadable · learning paused'
    def save(self):
        try:
            storage.write(self.path,self.db)
        except OSError:self.issue='Save failed · learning paused'
    def record(self,key):
        return self.db.get(key,dict(enabled=True,slow=[],pitch=[]))
    def command(self,key,op):
        with self.lock:
            if not key or self.replay or self.issue:return
            r=self.record(key)
            if op=='forget':r=dict(enabled=r['enabled'],slow=[],pitch=[])
            elif op=='learning':r['enabled']=not r['enabled']
            else:return
            self.db[key]=r;self.last=self.window=None;self.save()
    def view(self,key):
        with self.lock:
            r=self.record(key)
            return dict(model=key,enabled=bool(key and r['enabled'] and not self.replay and not self.issue),
                        issue=self.issue,**{k:dict(n=len(r[k]),manual=sum(z[0]=='manual' for z in r[k]),value=robust(r[k])) for k in ('slow','pitch')})
    def observe(self,p,t):
        with self.lock:
            try:self.sample(p,t)
            except (Abort,TypeError,ValueError,KeyError,ZeroDivisionError):
                self.last=self.window=None
    def sample(self,p,t):
        key=ship_id(p)
        if self.replay or self.issue or not key or not self.record(key)['enabled']:raise Abort()
        if self.last and t<=self.last[0]:return
        s=instruments(p);v=s['speed'];vs=s['vs'];hd=s['heading']
        if (s['landed'] or s['gear']!=1 or s['mode']!=2 or not s['ready'] or
            not (s['agl']>100 and 35<v<500 and abs(vs)<v*.7 and 0<=hd<=360)):raise Abort()
        source='manual'
        a=math.degrees(math.asin(vs/v));ident=(key,source,p.get('seat'))
        prev=self.last;self.last=(t,v,a,hd,ident)
        if not prev or ident!=prev[4] or not 0<t-prev[0]<=.3 or abs((hd-prev[3]+180)%360-180)>1:
            self.window=None;self.blocked=False;return
        dt=t-prev[0];slow=(prev[1]-v)/dt;rate=(a-prev[2])/dt
        mode=None
        if 3<=slow<=110 and abs(a)<5 and abs(rate)<3:mode='slow'
        if not mode:
            self.window=None;self.quiet+=dt
            if self.quiet>.7:self.blocked=False
            return
        self.quiet=0
        if self.blocked:return
        if not self.window or self.window[0]!=mode:self.window=(mode,prev)
        _,(start,speed,angle,heading,_)=self.window
        if abs((hd-heading+180)%360-180)>3:self.window=None;return
        duration=t-start
        if duration<.65:return
        val=(speed-v)/duration
        self.window=None;self.blocked=True
        if val<1:return
        r=self.record(key);r[mode]=(r[mode]+[[source,round(val,3)]])[-32:]
        self.db[key]=r;self.save()
