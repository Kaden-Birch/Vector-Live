"""Local player session. Only events and rolling, derived vitals leave this object."""
import math
from collections import deque

def fraction(g):
    if g.max>0 and math.isfinite(g.max) and math.isfinite(g.current):
        return round(min(100,max(0,100*g.current/g.max)),3)

def depletion(samples,col,minimum):
    # Use a contiguous falling trend. Discard earlier readings after eating,
    # healing or replenishing. Don't project a flat or stale last reading.
    if not samples or samples[-1][col] is None:return None
    end=samples[-1];a=end;changes=0
    for b in reversed(samples):
        if b[col] is None or b[col]<a[col] or end[0]-b[0]>120:break
        if b[col]>a[col]:
            if not changes and end[0]-a[0]>minimum:break
            changes+=1
        a=b
    elapsed=end[0]-a[0]
    if changes<2 or elapsed<minimum or a[col]-end[col]<.05:return None
    rate=(a[col]-end[col])/elapsed
    eta=end[col]/rate
    return dict(rate=round(rate,4),seconds=round(eta) if eta<86400 else None)

class Suit:
    def __init__(self):
        self.last=None;self.movement=0;self.walk=0.;self.eva=0.;self.life='';self.since=0
        self.deaths=0;self.down=0;self.events=deque(maxlen=8);self.data=deque(maxlen=125)
        self.damage=-1;self.hp=None;self.exposure=None;self.radiation=None;self.trends={};self.last_seq=None
    def sample(self,f,t):
        a=f.actor;loc=a.state.locomotion
        dt=t-self.last if self.last is not None else 0
        if 0<dt<=1:
            if self.movement==1:self.walk+=dt
            if self.movement==2:self.eva+=dt
            if self.radiation is not None and self.movement in (1,2):
                self.exposure=(self.exposure or 0)+self.radiation*dt
        if dt>1 or loc!=self.movement:
            self.data.clear();self.hp=None;self.trends={};self.damage=-1
        self.last=t;self.movement=loc
        self.radiation=None
        if a.HasField('environment') and math.isfinite(a.environment.ambient_radiation_rate):
            self.radiation=max(0,a.environment.ambient_radiation_rate)
        seq=f.header.sequence if f.HasField('header') else None
        if seq is None or self.last_seq!=seq:
            for e in f.events.events:
                label={1:'Spawn',2:'Death',5:'Respawn',6:'Incapacitated'}.get(e.type)
                if not label:continue
                if e.type==6:self.down+=1
                if e.type==2:self.deaths+=1
                self.life=label if e.type in (2,6) else ''
                self.since=t;self.events.appendleft((t,label))
                self.data.clear();self.trends={};self.hp=None;self.damage=-1
        self.last_seq=seq
        if not a.HasField('vitals') or loc not in (1,2):
            self.data.clear();self.hp=None;self.trends={}
            if loc==3:self.life=''
            return
        v=a.vitals;hp=fraction(v.health)
        if hp is not None and self.hp is not None:
            if hp<self.hp-.15:self.damage=t+7
            if self.life=='Incapacitated' and hp>self.hp+.5:self.life=''
        self.hp=hp
        if self.data and t-self.data[-1][0]<1:return
        temp=v.body_temperature.current if v.HasField('body_temperature') and math.isfinite(v.body_temperature.current) else None
        self.data.append((t,hp,fraction(v.oxygen),fraction(v.hunger),fraction(v.thirst),temp))
        self.trends={k:depletion(self.data,i,30 if i>=3 else 4) for i,k in enumerate(('health','oxygen','food','water'),1)}
    def view(self):
        t=self.last or 0
        return dict(walk=int(self.walk),eva=int(self.eva),life=self.life,since=int(t-self.since) if self.life else None,
                    damage=t<self.damage,deaths=self.deaths,down=self.down,events=[(int(t-s),label) for s,label in self.events],
                    exposure=None if self.exposure is None else round(self.exposure,4),
                    trends=self.trends,trace=[row[1:] for row in self.data])
