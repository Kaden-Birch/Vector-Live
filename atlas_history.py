"""Bounded cockpit evidence. Only numeric readings and fixed event labels survive a frame."""
from collections import deque
from dataclasses import replace
from math import isfinite

from atlas_registry import FRESH_SECONDS, Parameter, Result, Tool, unavailable

HORIZON=300
FLIGHT=('speed','vertical','altitude','radar')
SYSTEMS=('shield','hull','hydrogen','quantumfuel')
VITALS=('health','oxygen','heartBpm')
POWER={'engines':'Engines','shield_generators':'Shield generators','life_support':'Life support'}
IMPACTS=('Hit','Hull damage','Shields down')
EVENTS=(*IMPACTS,'Missile warning','Liftoff','Quantum entry','Quantum exit',
        'Touchdown / Unrated','Touchdown / Soft','Touchdown / Firm','Touchdown / Hard',
        'GEAR UP','SINK RATE','Objective updated','Tracked contract changed',
        'Objective updated. Check the tracker.','Under five minutes left on the tracked contract.',
        'Quantum fuel low. Check reserves before the next jump.')


def number(value):
    if type(value) in (int,float) and -1e12<value<1e12 and isfinite(value):return value


def identity(packet):
    ship=packet.get('ship',{})
    # A private, process-local comparison only. No ship or seat names in the ring.
    return hash((packet.get('seat'),packet.get('role'),packet.get('status'),bool(ship),
                 ship.get('class_name'),ship.get('name')))


def readings(ctx):
    values={key:100*value if value is not None else None
            for key,(_,value) in zip(SYSTEMS+VITALS[:2],ctx.integrity+ctx.reserves+ctx.vitals)}
    x=ctx.instruments
    bpm=number(ctx.packet.get('vitals',{}).get('heart_rate'))
    values.update(speed=number(x.get('speed')),vertical=number(ctx.landing.get('vs')),
                  altitude=number(x.get('altitude')),radar=number(ctx.landing.get('height')),
                  heartBpm=bpm if bpm and bpm>0 else None)
    return values


def power(ctx):
    states=ctx.ship.get('power',{})
    return {name:states[key] for key,name in POWER.items() if type(states.get(key)) is bool}


def phase(ctx):
    if not ctx.ship:
        status=ctx.packet.get('status')
        return status if status in ('ON FOOT','EVA','SEATED') else 'Unknown'
    drive=ctx.ship.get('quantum_travel',{}).get('state')
    if drive==4:return 'Quantum travel'
    if drive==3:return 'Quantum alignment'
    landed=ctx.ship.get('flight',{}).get('state',{}).get('is_landed')
    if landed is True:return 'Landed'
    if landed is False:
        vs=number(ctx.landing.get('vs'))
        if vs is not None and abs(vs)>.3:return 'Climbing' if vs>0 else 'Descending'
        return 'In flight'
    return 'Vehicle'


class History:
    def __init__(self):
        self.samples=deque(maxlen=HORIZON+1)
        self.events=deque(maxlen=96)
        self.clear()

    def clear(self):
        self.samples.clear()
        self.events.clear()
        self.owner=self.last=self.previous=self.started=self.dropped=None

    def matches(self,packet,now):
        return (self.last is not None and 0<=now-self.last<FRESH_SECONDS
                and self.owner==identity(packet))

    def observe(self,ctx,labels):
        now=ctx.now
        if not self.matches(ctx.packet,now):
            self.clear()
            self.owner=identity(ctx.packet)
            self.started=now
        self.last=now
        while self.samples and now-self.samples[0][0]>HORIZON:self.samples.popleft()
        while self.events and now-self.events[0][0]>HORIZON:self.events.popleft()
        current=readings(ctx)
        if not self.samples or now-self.samples[-1][0]>=1:
            self.samples.append((now,current))
        states=power(ctx)
        if self.previous:
            then,prior,old_power=self.previous
            transitions=[label for label in labels if label in EVENTS]
            for name,on in states.items():
                if name in old_power and on!=old_power[name]:
                    transitions.append(name+(' on' if on else ' off'))
            for label in dict.fromkeys(transitions):
                if len(self.events)==self.events.maxlen:self.dropped=self.events[0][0]
                detail={}
                if label in IMPACTS:
                    detail['frameGapMs']=round((now-then)*1000,1)
                    for key in ('shield','hull','health'):
                        a,b=prior[key],current[key]
                        if a is not None and b is not None:
                            detail[key]=dict(before=round(a,2),atEvent=round(b,2))
                self.events.append((now,label,detail))
        self.previous=(now,current,states)

    def capture(self,ctx):
        if not ctx.packet or not self.matches(ctx.packet,ctx.now):return ctx
        return replace(ctx,samples=tuple(self.samples),events=tuple(self.events),
                       history_start=max(self.started,ctx.now-HORIZON),events_dropped=self.dropped)


def points(ctx,seconds):
    """Latest contiguous suffix plus this frame, without double counting it."""
    rows=[]
    for stamp,row in reversed(ctx.samples):
        if not 0<=ctx.now-stamp<=seconds:break
        gap=(rows[-1][0] if rows else ctx.now)-stamp
        if gap>2 or gap<0 or (rows and gap==0):break
        rows.append((stamp,row))
    if len(rows)<2 or ctx.now-rows[-1][0]<4:return []
    rows.reverse()
    if rows[-1][0]==ctx.now:rows.pop()
    return rows+[(ctx.now,readings(ctx))]


def metric(rows,key):
    values=[number(row.get(key)) for _,row in rows]
    if None in values:return
    if key in SYSTEMS+VITALS[:2] and not all(0<=v<=100 for v in values):return
    delta=values[-1]-values[0]
    elapsed=rows[-1][0]-rows[0][0]
    # Net rate and direction describe observations, not a linear forecast.
    changes=[b-a for a,b in zip(values,values[1:])]
    up,down=max(changes)>0,min(changes)<0
    direction='mixed' if up and down else 'rising' if up else 'falling' if down else 'steady'
    return dict(start=round(values[0],3),end=round(values[-1],3),low=round(min(values),3),
                high=round(max(values),3),net=round(delta,3),netPerSecond=round(delta/elapsed,5),
                direction=direction)


def trend(ctx,keys,seconds):
    rows=points(ctx,seconds)
    if not rows:return unavailable('Need at least four seconds of consecutive readings.')
    values={k:v for k in keys if (v:=metric(rows,k))}
    if not values:return unavailable('Missing readings in this interval.')
    elapsed=ctx.now-rows[0][0]
    partial=elapsed<seconds or len(values)!=len(keys)
    return Result('Sampled range and average net rate. Missing fields unknown. No forecast.',
                  dict(requestedSeconds=seconds,observedSeconds=round(elapsed,2),
                       samples=len(rows),metrics=values),'partial' if partial else 'ok')


def events(ctx,windowSeconds=60):
    if ctx.history_start is None:return unavailable('No event coverage yet.')
    start=max(ctx.history_start,ctx.now-windowSeconds)
    recent=[dict(ageSeconds=round(ctx.now-t,2),event=name)
            for t,name,_ in reversed(ctx.events) if start<=t<=ctx.now]
    limited=ctx.events_dropped is not None and ctx.events_dropped>=start
    truncated=limited or len(recent)>10
    return Result('Newest recorded transitions first. Missing events do not establish safety.',
                  dict(observedSeconds=round(ctx.now-start,2),retained=len(recent),
                       truncated=truncated,events=recent[:10]),
                  'partial' if truncated or ctx.now-start<windowSeconds else 'ok')


def incident(ctx,windowSeconds=60):
    for t,label,detail in reversed(ctx.events):
        if label in IMPACTS and 0<=ctx.now-t<=windowSeconds:
            return Result('Adjacent reported frames only. No cause, attacker or impact location established.',
                          dict(event=label,ageSeconds=round(ctx.now-t,2),**detail))
    return unavailable('No retained hit, hull loss or shield depletion in that interval.')


def context(ctx):
    info=dict(phase=phase(ctx))
    states=power(ctx)
    if states:info['reportedPower']=states
    if type(ctx.packet.get('flying')) is bool:info['pilotActive']=ctx.packet['flying']
    if ctx.packet.get('contract',{}).get('objective'):info['objectiveTracked']=True
    if ctx.landing.get('warning') in ('GEAR UP','SINK RATE'):
        info['landingWarning']=ctx.landing['warning']
    if ctx.history_start is None:return info
    info['historySeconds']=round(ctx.now-ctx.history_start,1)
    recent=[]
    for t,name,_ in reversed(ctx.events):
        if ctx.now-t>30 or len(recent)==3:break
        if t<=ctx.now:recent.append(dict(ageSeconds=round(ctx.now-t,2),event=name))
    if recent:info['latestEvents']=recent
    rows=points(ctx,10)
    if rows:
        changes={}
        for k in SYSTEMS+VITALS[:2]:
            item=metric(rows,k)
            if item and abs(item['net'])>=.1:changes[k]=item['net']
        if changes:
            info['netPercentagePoints']=changes
            info['changeSeconds']=round(ctx.now-rows[0][0],2)
    return info


def query(name,description,handler,units,aliases):
    return Tool(name,description,handler,aliases=aliases,units=units,needs_samples=True,
                kind='observed' if handler in (incident,events) else 'calculation',
                parameters=(Parameter('windowSeconds','s',5,HORIZON),))


TOOLS=(
    query('flight_trend','Speed, vertical speed, altitude and radar height history',
          lambda c,windowSeconds=60:trend(c,FLIGHT,windowSeconds),'m/s, m, net/s',('flight trend','speed trend')),
    query('systems_trend','Shield, hull, hydrogen and quantum fuel history',
          lambda c,windowSeconds=60:trend(c,SYSTEMS,windowSeconds),'%, points, points/s',('fuel trend','shield trend')),
    query('vitals_trend','Health, oxygen and heart rate history',
          lambda c,windowSeconds=60:trend(c,VITALS,windowSeconds),'%, points, bpm, net/s',('vitals trend','oxygen trend')),
    query('event_history','Recorded flight, combat, power, objective and warning transitions',events,'s',('event history',)),
    query('incident','Gauges immediately before and at the latest hit, hull loss or shields down',
          incident,'%, ms, s',('last hit report','damage report history')),
)
