"""Local estimates based only on consecutive flight frames. Times use a monotonic clock."""
from collections import deque
from statistics import median
from math import ceil
from flight import model_id,number

def pct(n):
    return round(n*100,4) if number(n,0,1) else None

def slope(rows,i):
    """Require recent movement in three intervals with consistent direction."""
    if len(rows)<7 or rows[-1][0]-rows[0][0]<1.3:return None
    if any(len(r)<=i or r[i] is None for r in rows):return None
    a=rows[0];b=rows[-1];rate=(b[i]-a[i])/(b[0]-a[0])
    if abs(rate)<.1:return None
    chunks=[rows[round((len(rows)-1)*k/3)] for k in range(4)]
    for u,v in zip(chunks,chunks[1:]):
        step=(v[i]-u[i])/(v[0]-u[0])
        if not .25<=step/rate<=2.1:return None
    for u,v in zip(rows,rows[1:]):
        if (v[i]-u[i])*rate<-.0001:return None
    if not any(r[i]!=b[i] for r in rows if b[0]-r[0]<=.43):return None
    return rate

def forecast(rows,i,value,active):
    rate=slope(rows,i) if active and value is not None else None
    out={'value':value,'rate':rate,'eta':None}
    if rate:
        seconds=((100-value) if rate>0 else value)/abs(rate)
        if 0<seconds<=180:out['eta']=seconds
    return out

class Computer:
    def __init__(self):
        self.last=None;self.identity=None;self.seq=None
        self.history=deque();self.trends=deque();self.losses=deque()
        self.fuel=deque();self.descent=deque()
        self.prev=None;self.combat=-1;self.histStart=None;self.result={}
        self.fuelStart=None;self.segments={'accel':[],'vertical':[]}
        self.alert=None;self.cool={};self.lastChange=-1
    def training(self,profiles,zone,k,rate,dt,minimum):
        seg=self.segments[k]
        if rate is not None and 1<=rate<=350:
            seg.append((dt,rate))
            if len(seg)>600:del seg[:100]
        else:
            elapsed=sum(d for d,v in seg);gain=sum(d*v for d,v in seg)
            if elapsed>=.65 and gain>=minimum:profiles.record(zone,k,gain/elapsed)
            seg.clear()
    def warn(self,t,k,group,text):
        if self.alert is None and t>=self.cool.get(k,0):
            self.alert=(t,group,text);self.cool[k]=t+14
    def sample(self,p,t,profiles,fx):
        s=p.get('ship') or {};flight=s.get('flight',{});x=flight.get('instruments',{});st=flight.get('state',{})
        if not fx.valid or t-fx.fresh>=.35 or not p.get('flying') or s.get('type')!=1:
            if self.last is not None:self.__init__()
            return
        key=(model_id(p),p.get('seat'))
        if self.identity==key and self.seq is not None and p.get('seq')==self.seq:return
        if self.identity!=key or self.last is not None and (t-self.last>.35 or t<=self.last):self.__init__()
        dt=t-self.last if self.last is not None else 0
        self.last=t;self.seq=p.get('seq');self.identity=key
        if self.alert and t-self.alert[0]>.45:self.alert=None
        zone=fx.zone;land=st.get('is_landed');qt=s.get('quantum_travel',{}).get('state') in (3,4,5)
        v=x['speed'];vs=x.get('vertical_speed_indicator');h=x.get('radar_altitude')
        if not number(vs,-5000,5000):vs=None
        if not number(h,.01,1e7):h=None
        flying=not land and not qt
        a=profiles.prefs['advisory']
        data=profiles.measured[zone];brakes=profiles.samples[zone]
        rate=profiles.prefs['manual'] or (median(brakes) if len(brakes)>=2 else None)
        def learned(k):
            values=data[k]
            return median(values) if len(values)>=2 else None
        old=self.prev
        if not flying or not old or old['zone']!=zone or not old['flying']:
            self.descent.clear();self.fuel.clear();self.fuelStart=None
            for seg in self.segments.values():seg.clear()
        elif .004<dt<.35:
            self.training(profiles,zone,'accel',(v-old['v'])/dt if v-old['v']>=3*dt else None,dt,12)
            self.training(profiles,zone,'vertical',(vs-old['vs'])/dt if vs is not None and old['vs'] is not None and old['vs']<-3 and vs<=0 else None,dt,6)
        fuel=pct(x.get('hydrogen_fuel'))
        if fuel is None or not flying or self.fuel and (fuel>self.fuel[-1][1]+.0005 or self.fuel[-1][1]-fuel>2):
            self.fuel.clear();self.fuelStart=None
        if flying and fuel is not None:
            if not self.fuel or t-self.fuel[-1][0]>=.45:self.fuel.append((t,fuel))
            while self.fuel and t-self.fuel[0][0]>90:self.fuel.popleft()
            if not self.fuelStart:self.fuelStart=(t,fuel)
            span=t-self.fuelStart[0];spent=self.fuelStart[1]-fuel
            if span>=30 and spent>=.025:
                profiles.record(zone,'burn',60*spent/span);self.fuelStart=(t,fuel)
        burn=None
        if self.fuel and t-self.fuel[0][0]>=20 and self.fuel[0][1]-fuel>=.025:
            burn=(self.fuel[0][1]-fuel)*60/(t-self.fuel[0][0])
        use=burn or (learned('burn') if flying else None)
        contact=margin=height=None
        if flying and h and vs is not None and vs<-.5 and -vs<=v+1:
            self.descent.append((t,h,-vs))
            while self.descent and t-self.descent[0][0]>1.25:self.descent.popleft()
            stamp,top,_=self.descent[0]
            if t-stamp>=.75:
                closing=(top-h)/(t-stamp)
                if abs(closing+vs)<max(1,-vs*.25) and closing>.3 and all(abs(sink+vs)<max(.6,-vs*.18) for _,_,sink in self.descent):
                    contact=h/-vs
                    if learned('vertical') and vs<-3:
                        height=vs**2/(2*learned('vertical'))
                        margin=(h-height)/-vs
        else:self.descent.clear()
        # Radar slope includes rising terrain, unlike vertical speed.
        if not hasattr(self,'radar'):self.radar=deque()
        if not flying or h is None or not old or not old['flying'] or dt>.25:self.radar.clear()
        closing=eta=runout=ceiling=None
        if flying and h is not None:
            self.radar.append((t,h))
            while self.radar and t-self.radar[0][0]>1:self.radar.popleft()
            if len(self.radar)>=5 and t-self.radar[0][0]>=.55:
                rates=[(z-h)/(t-u) for u,z in self.radar if t-u>=.25]
                m=median(rates)
                if .5<m<=v*3+5 and median(abs(q-m) for q in rates)<max(1,m*.35):
                    closing=m;eta=h/m
                    runout=(max(0,v*v-vs*vs)**.5)*eta if vs is not None and abs(vs)<=v else None
            if learned('vertical'):
                b=learned('vertical')
                ceiling=(b*b+2*b*h)**.5-b
        caution=eta is not None and eta<=a['brake'] and (h>5 or closing>3)
        if caution and a['speech']:self.warn(t,'ground38','landing','Terrain closing.')
        flightView=dict(closure=closing,terrainTime=eta,groundRun=runout,sinkLimit=ceiling,terrainWarn=caution,speed=v,zone=zone,land=land,qt=qt,brake=rate,manual=bool(profiles.prefs['manual']),samples=len(brakes),
            distance=v*v/(2*rate) if rate and flying else None,stop=v/rate if rate and flying else None,
            accel=fx.a if flying and old and old['flying'] and old['zone']==zone else None,typical=learned('accel'),pressure=fx.q if not qt else None,
            fuel=fuel,burn=use,recent=bool(burn),minutes=fuel/use if use and fuel is not None else None,
            contact=contact,margin=margin,vertical=learned('vertical'),height=height,vs=vs,agl=h)
        sh=s.get('shields') or {};power=s.get('power',{})
        shield=pct(sh.get('level'));hull=pct(s.get('health'))
        faces=[pct(z) for z in sh.get('faces',[])]
        names={1:['Bubble'],2:['Front','Rear'],4:['Front','Rear','Left','Right']}.get(len(faces),[])
        ready=power.get('shield_generators') is not False
        context=(s.get('master_mode',{}).get('mode'),ready,len(faces),qt)
        if self.histStart is None:self.histStart=t
        if not old or old['context']!=context or shield is None:
            self.trends.clear()
            if old and old['context']!=context:self.lastChange=t
        if old:
            def drop(u,w):return max(0,u-w) if None not in (u,w) else 0
            ds=dh=0;df=[0]*len(faces)
            if not qt and not old['qt']:
                dh=drop(old['hull'],hull)
                if ready and context==old['context']:
                    ds=drop(old['shield'],shield)
                    df=[drop(i,j) for i,j in zip(old['faces'],faces)]
            if ds or dh or any(df):self.losses.append((t,ds,dh,df))
        self.prev=dict(zone=zone,vs=vs,v=v,flying=flying,shield=shield,hull=hull,faces=faces,context=context,qt=qt)
        if not self.history or t-self.history[-1][0]>=.45:self.history.append((t,shield,hull))
        while self.history and t-self.history[0][0]>60:self.history.popleft()
        while self.losses and t-self.losses[0][0]>60:self.losses.popleft()
        self.trends.append((t,shield,*faces))
        while self.trends and t-self.trends[0][0]>2.25:self.trends.popleft()
        rows=list(self.trends);active=ready and not qt
        overall=forecast(rows,1,shield,active)
        parts=[dict(name=n,**forecast(rows,i+2,faces[i],active)) for i,n in enumerate(names)]
        losses=[[sum(z[k] for z in self.losses if t-z[0]<=w) for k in (1,2)] for w in (10,30,60)]
        recent=[z for z in self.losses if t-z[0]<=3 and z[0]>self.lastChange]
        for i,r in enumerate(parts):r['lost']=sum(z[3][i] for z in recent if len(z[3])==len(parts))
        worst=max(parts,key=lambda r:r['lost'],default=None)
        if not flying or not old or old['context']!=context:self.combat=-1
        if flying and (sum(z[1]+z[2] for z in recent)>=a['switch'] or worst and worst['lost']>=a['switch']):self.combat=t+4
        risk=[r for r in parts if (r['rate'] or 0)<0 and r['eta'] and r['eta']<=a['seconds']]
        if not risk and (overall['rate'] or 0)<0 and overall['eta'] and overall['eta']<=a['seconds']:risk=[dict(name='Overall',**overall)]
        soon=min(risk,key=lambda r:r['eta'],default=None)
        if a['speech'] and flying:
            if margin is not None and margin<=a['brake'] and margin>-3:
                self.warn(t,'braking','landing','Vertical braking margin exhausted.' if margin<=0 else f'Estimated braking margin {ceil(margin)} seconds.')
            if soon:self.warn(t,'loss','combat',f"{soon['name']} shield at {round(soon['value'])} percent. Estimated failure in {ceil(soon['eta'])} seconds.")
            if old and active and old['context']==context and shield is not None and old['shield'] is not None and shield<=a['shield']<old['shield']:
                self.warn(t,'low','combat','Shields below emergency threshold.')
            if old and hull is not None and old['hull'] is not None and hull<=a['hull']<old['hull']:
                self.warn(t,'hull','combat','Hull below emergency threshold.')
        self.result=dict(model=key[0],seat=key[1],flight=flightView,shield=overall,hull=hull,faces=parts,critical=soon,
            worst=worst['name'] if worst and worst['lost']>.01 else '',losses=losses,span=min(60,t-self.histStart),
            combat=t<self.combat and a['auto'] and flying,online=ready,
            history=[[round(t-at,2),u,w] for at,u,w in self.history])
    def view(self,t):
        return self.result if self.last is not None and t-self.last<.35 else {}
