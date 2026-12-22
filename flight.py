"""Per-model profiles, scalar braking estimator and timed haptic envelopes."""
import storage
import json,math,re,statistics,copy,threading
from pathlib import Path
ROOT=storage.DATA
ZERO=(0,0,0)
# Stick %, throttles %, envelope length or continuous response time in ms, onset.
FX={'Angular':[0,0,90,0],'Linear':[0,0,90,0],'Liftoff':[42,68,950,0],'Skim':[36,28,115,3],'Load':[100,0,90,1.1],'Shaker':[80,0,60,0.05],'Accel':[0,55,950,1.5],
    'Brake':[82,92,100,1.5],'Boost':[58,80,380,0],'Buffet':[28,0,140,4],
    'Recoil':[58,0,110,0.03],'Impact':[44,48,240,0.1],'Collapse':[100,100,1600,0],
    'Damage':[86,84,450,0.1],'Gear':[35,38,210,0],'Touchdown':[75,70,360,0.5],
    'Spool':[26,36,850,0],'Entry':[72,88,2600,0],'Arrival':[66,78,2200,0],'Start':[0,48,850,0],'Stop':[0,36,650,0]}
FX.update(Travel=[20,24,85,0],Instability=[16,38,120,0],Recharge=[20,30,440,0],Critical=[40,45,80,0],Reentry=[48,38,130,0])
FX.update(VTOL=[28,46,680,0],Missile=[66,32,780,0],Idle=[0,0,300,0])
ADVISORY=dict(seconds=8,hull=25,shield=25,brake=6,switch=1,auto=True,speech=False)
def valid_advice(d):
    return (isinstance(d,dict) and d.keys()==ADVISORY.keys() and
        all(type(d[k])==int and low<=d[k]<=high for k,low,high in
            [('seconds',2,30),('hull',1,90),('shield',1,90),('brake',1,15),('switch',1,20)])
        and type(d['auto'])==type(d['speech'])==bool)
# Each motor channel has its own priority and attenuation envelope.
RANK={name:i for i,names in enumerate([
    'Idle Instability', 'Buffet Reentry Skim Travel Angular Linear',
    'Load Boost Accel Brake Gear VTOL Spool Liftoff Entry Arrival Start Stop Recharge',
    'Impact Recoil Missile Touchdown Shaker Critical', 'Damage Collapse'
]) for name in names.split()}
def mass_for(ship,feel):
    size=range_for(ship)
    auto=4 if size<=10 else 1 if size<=20 else 2 if size<=35 else 5 if size<=50 else 3 if size<=75 else 6
    return [1,.8,1,1.25,.65,1.12,1.45][feel or auto]
THEMES=['Auto', 'RSI', 'Drake', 'Anvil', 'Aegis', 'Origin', 'Crusader', 'ARGO', 'MISC', 'Mirai', 'CNOU', 'Tumbril', 'Greycat', 'Kruger', 'Esperia', 'Gatac', 'Aopoa', 'Banu']
DEFAULT=dict(master=100,duck=78,stick=100,left=100,right=100,space=True,spaceG=False,fullG=8,feel=0,curve=100,attack=0,sustain=0,decay=100,fx=FX)
WIDGETS=[[0,1,2,3,4,5],[6,7,8,9,10,11],[12,13,14,15,16,17]]
def valid_widgets(w):
    return isinstance(w,list) and len(w)==3 and all(isinstance(row,list) and len(row)==6 and
        all(type(k)==int and 0<=k<30 for k in row) for row in w)
def valid_studio(s):
    if s is None:return True
    if not isinstance(s,dict) or set(s)!={'widths','tablets','bars','order','delays','reserve','km','seconds'}:return False
    def ints(a,n,lo,hi):
        return isinstance(a,list) and len(a)==n and all(type(x)==int and lo<=x<=hi for x in a)
    return (ints(s['order'],4,1,4) and len(set(s['order']))==4 and ints(s['delays'],5,0,10000)
        and number(s['reserve'],0,95) and number(s['km'],0,1000000) and s['seconds'] in (5,10)
        and isinstance(s['tablets'],list) and len(s['tablets'])==2 and all(layout(t) for t in s['tablets'])
        and isinstance(s['bars'],list) and len(s['bars'])==4 and all(ints(b,4,0,11) for b in s['bars'])
        and isinstance(s['widths'],list) and len(s['widths'])==4 and all(isinstance(w,list) and len(w)==8 and
            all(ints(r,3,24,48) and sum(r)==100 for r in w) for w in s['widths']))
BASE=dict(studio=None,widgets=WIDGETS,aux=None,dim=False,motion=True,advisory=ADVISORY,sequence=True,chime=True,theme='Auto',brightness=100,auto=True,manual=0,range=0,learning=True,layouts=None,cfg=DEFAULT)
def number(v,a,b):return type(v) in (int,float) and a<=v<=b
def valid(c):
    return (isinstance(c,dict) and c.keys()==DEFAULT.keys() and all(number(c[k],0,100) for k in ('stick','left','right','master','duck'))
        and type(c['feel'])==int and c['feel'] in range(7) and number(c['curve'],50,200) and number(c['attack'],0,40)
        and number(c['sustain'],0,40) and number(c['decay'],50,200)
        and type(c['space']) is bool and type(c['spaceG']) is bool and number(c['fullG'],2,20)
        and isinstance(c['fx'],dict) and c['fx'].keys()==FX.keys() and all(isinstance(v,list) and len(v)==4 and
        number(v[0],0,100) and number(v[1],0,100) and number(v[2],20,3000) and number(v[3],0,100) for v in c['fx'].values())
        and c['fx']['Load'][3]<c['fullG'])
def layout(l):
    return isinstance(l,list) and len(l)==8 and all(isinstance(r,list) and len(r)==3 and all(type(i)==int and 0<=i<26 for i in r) for r in l)
def valid_profile(p):
    return (isinstance(p,dict) and p.keys()==BASE.keys() and valid_studio(p['studio']) and valid_widgets(p['widgets'])
        and (p['aux'] is None or layout(p['aux'])) and type(p['dim'])==type(p['motion'])==bool
        and valid_advice(p['advisory']) and p['theme'] in THEMES and type(p['sequence']) is bool and type(p['chime']) is bool and number(p['brightness'],30,100)
        and type(p['auto']) is bool and type(p['learning']) is bool and number(p['manual'],0,300) and (p['range']==0 or number(p['range'],10,100))
        and (p['layouts'] is None or layout(p['layouts'])) and valid(p['cfg']))
def read(path):
    try:return storage.load(path)
    except (OSError,ValueError):return None
def clip(v):return min(1.,max(0.,v))
def model_id(p):
    s=p.get('ship') or {}
    return s.get('class_name') or s.get('name') or 'Default'
def range_for(ship):
    # Feel presets, not vehicle dimensions. Use tokens to avoid accidental substring matches.
    words=set(re.findall('[a-z0-9]+',(ship.get('class_name','')+' '+ship.get('name','')).lower()))
    for metres,group in [(100,'idris javelin polaris 890 reclaimer hullc'),
                         (75,'hercules c2 a2 m2 carrack hammerhead caterpillar starfarer perseus'),
                         (50,'constellation andromeda phoenix aquila taurus corsair 600i redeemer starlancer'),
                         (35,'cutlass spirit freelancer zeus vulture prowler'),
                         (20,'gladius arrow sabre hornet avenger mustang aurora titan scorpius buccaneer'),
                         (10,'merlin archimedes fury razor m50 pisces snub')]:
        if words.intersection(group.split()):return metres
    return 35
def profile_base(root):
    base=copy.deepcopy(BASE)
    l=read(root/'layouts.json')
    if layout(l) and all(n<21 for r in l for n in r):base['layouts']=l
    c=read(root/'haptics.json')
    if isinstance(c,dict):
        for k in ['stick','left','right']:
            if number(c.get(k),0,100):base['cfg'][k]=c[k]
        if c.get('space') is False:base['cfg']['space']=False
        if c.get('shaker') is False:base['cfg']['fx']['Shaker'][0]=0
    return base

class Profiles:
    def __init__(self,root=ROOT,replay=False):
        self.lock=threading.RLock()
        self.path=root/('replay-profiles.json' if replay else 'profiles.json')
        self.base=profile_base(root)
        self.db=read(self.path) or {}
        if not isinstance(self.db,dict):self.db={}
        self.id='Default'
        self.rev=0
        self.error=''
        self.switch('Default')
        self.base=copy.deepcopy(self.prefs)
    def switch(self,key):
        with self.lock:
            self.id=key
            row=self.db.get(key,{})
            p=row.get('prefs')
            if isinstance(p,dict) and isinstance(p.get('cfg'),dict) and isinstance(p['cfg'].get('fx'),dict):
                old=p['cfg']
                p={'studio':None,'widgets':WIDGETS,'aux':None,'dim':False,'motion':True,'advisory':ADVISORY,'sequence':True,'chime':True,**p,'cfg':{**DEFAULT,**old,'fx':{**FX,**old['fx']}}}
            self.prefs=copy.deepcopy(p if valid_profile(p) else self.base)
            self.measured={z:{metric:[n for n in row.get('measured',{}).get(z,{}).get(metric,[]) if number(n,.00001,400)][-9:]
                for metric in ('accel','vertical','burn')} for z in ('air','vac')}
            self.samples={k:[n for n in row.get(k,[]) if number(n,1,400)][-9:] for k in ('air','vac')}
            self.rev+=1
    def commit(self):
        self.db[self.id]=dict(scores=self.db.get(self.id,{}).get('scores',[]),prefs=self.prefs,measured=self.measured,**self.samples)
        try:
            storage.write(self.path,self.db)
            self.error=''
        except OSError:
            self.error='Storage unavailable'
            raise
    def touchdown(self,key,score):
        with self.lock:
            if key!=self.id or key=='Default' or not self.prefs['learning'] or not number(score,0,100):return
            r=self.db.setdefault(key,{})
            r['scores']=(r.get('scores',[])+[score])[-50:]
            try:self.commit()
            except OSError:pass
    def comparison(self,history):
        with self.lock:rows=copy.deepcopy(self.db)
        with history.lock:models=list(history.db)
        result=[]
        for key in sorted((set(rows)|{m.split(' / ')[-1] for m in models})-{'Default'}):
            r=rows.get(key,{})
            def median(a):
                data=[v for v in a if number(v,0,400)]
                return statistics.median(data) if data else None
            scores=[v for v in r.get('scores',[]) if number(v,0,100)]
            h=next((m for m in models if m.endswith(' / '+key)),None)
            row=dict(name=key,landings=len(scores),score=statistics.mean(scores) if scores else None,
                     pitch=history.view(h)['pitch']['value'] if h else None,
                     slowdown=history.view(h)['slow']['value'] if h else None)
            for z in ('air','vac'):
                values=r.get('measured',{}).get(z,{})
                row[z]=dict(brake=median(r.get(z,[])),**{k:median(values.get(k,[])) for k in ('accel','vertical','burn')})
            result.append(row)
        return result
    def save(self,key,delta):
        with self.lock:
            if self.id!=key or not isinstance(delta,dict):raise ValueError()
            p={**self.prefs,**delta}
            if not valid_profile(p):raise ValueError()
            self.prefs=p
            if key=='Default':self.base=copy.deepcopy(p)
            self.rev+=1
            self.commit()
    def forget(self,key):
        with self.lock:
            if key!=self.id:raise ValueError()
            self.samples={'air':[],'vac':[]}
            for zone in self.measured.values():
                for values in zone.values():values.clear()
            self.rev+=1
            self.commit()
    def record(self,zone,metric,value):
        with self.lock:
            if not self.prefs['learning'] or self.id=='Default' or not number(value,.00001,400):return
            values=self.measured[zone][metric]
            self.measured[zone][metric]=(values+[round(value,5)])[-9:]
            try:self.commit()
            except OSError:pass
    def learn(self,zone,value):
        with self.lock:
            if not self.prefs['learning'] or self.id=='Default' or not number(value,1,400):return
            self.samples[zone]=(self.samples[zone]+[round(value,2)])[-9:]
            try:self.commit()
            except OSError:pass
    def snapshot(self):
        with self.lock:
            return dict(id=self.id,prefs=self.prefs,rev=self.rev,error=self.error,
                stats={k:dict(count=len(v),rate=statistics.median(v) if v else None) for k,v in self.samples.items()})

class Effects:
    def __init__(self):
        self.prev=None
        self.fresh=-1
        self.seq=None
        self.a=0.
        self.events={}
        self.cont={}
        self.sm={}
        self.segment=[]
        self.since=None
        self.lastDrop=-10
        self.armed=False
        self.zone='vac'
        self.active=[]
        self.q=0
        self.silent=False
        self.lastVS=[]
        self.valid=False
        self.side=0;self.lastFace="";self.mass=1;self.recharging=False
        self.lastRender=0.;self.dips=[0.,0.];self.attenuation=[[0.]*4 for _ in range(2)];self.leaders=['','']
    def sample(self,p,now,profiles):
        c=profiles.prefs['cfg']; fx=c['fx']
        ship=p.get('ship') or {}
        flight=ship.get('flight') or {}
        st=flight.get('state') or {}
        x=flight.get('instruments') or {}
        speed=x.get('speed')
        if not p.get('flying') or ship.get('type')!=1 or not number(speed,0,1e12) or 'is_landed' not in st:
            self.__init__()
            return
        seq=p.get('seq')
        if self.seq is not None and seq==self.seq:return
        if now-self.fresh>.35:self.__init__()
        dt=now-self.fresh
        self.fresh=now;self.seq=seq;self.valid=True
        self.mass=mass_for(ship,c['feel'])
        density=x.get('atmospheric_density',0)
        air=density>=(.0001 if self.zone=='air' else .0005)
        zone='air' if air else 'vac'
        self.q=max(0.,density)*speed**2/2000
        qt=ship.get('quantum_travel',{}).get('state',0)
        power=ship.get('power',{})

        shield=ship.get('shields',{}).get('level')
        boost=x.get('boost',{})
        landed=st['is_landed']
        curr=dict(faces=ship.get('shields',{}).get('faces',[]),vtol=st.get('vtol'),missile=ship.get('annunciators',{}).get('misl',0)>=3,v=speed,zone=zone,gear=st.get('gear'),land=landed,shield=shield,
            hull=ship.get('health'),eng=power.get('engines'),qt=qt,vs=x.get('vertical_speed_indicator'),
            mode=ship.get('master_mode',{}).get('mode'),gen=power.get('shield_generators'),
            boost=boost.get('engaged',False),hit=ship.get('annunciators',{}).get('hit',0)>=3)
        old=self.prev
        self.prev=curr;self.zone=zone
        self.cont={}
        def pulse(name,strength=1):self.events[name]=(now,clip(strength))
        def cut():
            self.a=0.;self.segment=[];self.since=None
            self.sm.clear();self.events.clear();self.cont.clear()
        self.fire=False
        self.silent=not air and not c['space']
        if qt==4:
            if not old or old['qt']!=4:
                cut()
                if old and old['qt'] in (1,2,3,5):pulse('Entry')
            return
        if old:
            if old['qt']==4:
                cut()
                if qt in (1,2,5):pulse('Arrival')
            if qt==3 and old['qt']!=3:
                cut();pulse('Spool')
        if qt in (3,5):
            self.events={k:v for k,v in self.events.items() if k in ('Arrival','Spool')}
            self.sm.clear();self.segment=[];self.a=0.;return
        if old and old['eng'] is not None and curr['eng'] is not None and old['eng']!=curr['eng']:
            pulse('Start' if curr['eng'] else 'Stop')
        if old and old['gear'] in (1,2,3,4) and curr['gear'] in (1,3) and old['gear']!=curr['gear']:pulse('Gear')
        if old and old['vtol'] in (1,2,3,4) and curr['vtol'] in (1,2,3,4) and curr['vtol']!=old['vtol']:
            if curr['vtol'] in (2,4) or old['vtol'] in (1,3):pulse('VTOL')
            elif old['vtol'] in (2,4):pulse('VTOL',.45)
        if landed:
            if curr['eng'] and fx['Idle'][0]+fx['Idle'][1]:self.cont['Idle']=.6
            if old and not old['land']:
                impact=max([0]+[-v for t,v in self.lastVS if now-t<.3])
                if impact>=fx['Touchdown'][3]:pulse('Touchdown',.22+impact/8)
            self.lastVS=[];self.sm={k:v for k,v in self.sm.items() if k in self.cont};self.a=0.;self.segment=[];self.since=None
            self.events={k:v for k,v in self.events.items() if k in ('Gear','VTOL','Touchdown','Start','Stop')}
            return
        if curr['missile'] and (not old or not old['missile']):pulse('Missile')
        self.sm.pop('Idle',None)
        if curr['gear'] in (2,4):self.cont['Travel']=1
        hull=curr['hull']
        if number(hull,0,.65) and curr['eng']:self.cont['Instability']=clip((.65-hull)/.55)**.82
        if number(hull,0,profiles.prefs['advisory']['hull']/100):self.cont['Critical']=1
        if number(shield,0,.89):self.recharging=True
        if self.recharging and number(shield,.999,1) and curr['gen'] and old and old['mode']==curr['mode']:
            self.recharging=False;pulse('Recharge')
        if air and number(curr['vs'],-5000,-30) and self.q>5:self.cont['Reentry']=clip((self.q-5)/25)
        if old and old['land']:
            pulse('Liftoff')
            self.events.pop('Touchdown',None)
            self.segment=[]
        vs=curr['vs']
        if number(vs,-5000,5000):
            self.lastVS=[(t,v) for t,v in self.lastVS if now-t<.3]+[(now,vs)]
        radar=x.get('radar_altitude')
        limit=profiles.prefs['range'] or range_for(ship)
        if number(radar,.001,limit):
            near=(1-radar/limit)**.8
            self.cont['Skim']=near*clip((speed-fx['Skim'][3])/45)**.65
        else:self.sm.pop('Skim',None)
        if old and old['zone']==zone and not old['land'] and old['qt'] not in (3,4,5) and .004<dt<.35:
            raw=(speed-old['v'])/dt
            if abs(raw)<400:
                self.a+=(raw-self.a)*(1-math.exp(-dt/.105))
                threshold=fx['Brake'][3]*9.80665
                if raw<=-max(3,threshold) and old['v']>=10 and not curr['boost']:
                    self.segment.append((dt,-raw))
                else:
                    duration=sum(d for d,_ in self.segment)
                    if duration>=.65:
                        loss=sum(d*v for d,v in self.segment)
                        if loss>=12:profiles.learn(zone,loss/duration)
                    self.segment=[]
            else:self.a=0.;self.segment=[]
        else:self.a=0.;self.segment=[]
        acc=self.a/9.80665
        if acc>fx['Accel'][3]:
            if self.since is None:self.since=now
            self.cont['Accel']=clip((acc-fx['Accel'][3])/4)*clip(1-(now-self.since)*1000/fx['Accel'][2])
        else:self.since=None
        self.cont['Brake']=clip((-acc-fx['Brake'][3])/5)
        if air or c['spaceG']:
            low=fx['Load'][3]
            self.cont['Load']=clip((abs(x.get('g_meter',{}).get('current',0))-low)/(c['fullG']-low))
        else:self.sm.pop('Load',None)
        if air:
            self.cont['Buffet']=clip((self.q-fx['Buffet'][3])/35)
            self.cont['Shaker']=p.get('shaker',0) if p.get('shaker',0)>=fx['Shaker'][3] else 0
        else:
            for k in ('Buffet','Shaker'):self.sm.pop(k,None)
        if curr['boost']:
            self.cont['Boost']=.52+.34*clip(boost.get('output',0))
            if not old or not old['boost']:pulse('Boost')
        self.fire=True
        for axis in ('Angular','Linear'):
            axes=p.get('feedback',{}).get(axis.lower(),{})
            self.cont[axis]=max([0]+[clip(a.get(k,0)) for a in axes.values() for k in ('resistance','damping')])
        if shield is not None and shield>.025:self.armed=True
        if old:
            if old['shield'] is not None and shield is not None and old['mode']==curr['mode'] and curr['gen'] is not False:
                lost=old['shield']-shield
                if self.armed and old['shield']>0 and shield<=0 and now-self.lastDrop>2:
                    pulse('Collapse');self.armed=False;self.lastDrop=now
                elif lost>0 and lost*100>=fx['Impact'][3]:
                    pulse('Impact',.35+lost*3)
                    self.side=0;self.lastFace=''
                    faces=curr['faces']
                    if len(faces)==len(old['faces']) and len(faces) in (2,4):
                        drops=[u-w for u,w in zip(old['faces'],faces)]
                        peak=max(drops)
                        if peak>.001 and sum(d>peak*.7 for d in drops)==1:
                            idx=drops.index(peak);self.lastFace=['Front','Rear','Left','Right'][idx]
                            self.side=[0,0,-1,1][idx]
                elif curr['hit'] and not old['hit'] and shield>0:self.side=0;self.lastFace='';pulse('Impact',.5)
            if old['hull'] is not None and curr['hull'] is not None:
                lost=old['hull']-curr['hull']
                if lost>0 and lost*100>=fx['Damage'][3]:pulse('Damage',.55+lost*4)
    def render(self,now,c):
        self.active=[];self.leaders=['','']
        if self.silent or now-self.fresh>=.35 or not self.valid:
            self.dips=[0.,0.];self.attenuation=[[0.]*4 for _ in range(2)]
            return ZERO
        dt=max(.001,min(.1,now-self.lastRender));self.lastRender=now
        values={}
        for name in set(self.cont)|set(self.sm):
            target=self.cont.get(name,0)
            if name in ('Accel','Boost'):v=target
            else:v=self.sm.get(name,0)+(target-self.sm.get(name,0))*(1-math.exp(-dt*1000/c['fx'][name][2]))
            if v>.002:self.sm[name]=v
            else:self.sm.pop(name,None)
            clock=now/self.mass
            if name=='Idle':v*=.72+.16*math.sin(clock*27)+.12*math.sin(clock*11)
            if name=='Instability':v*=.55+.3*math.sin(clock*23)+.15*math.cos(clock*47)
            if name=='Critical':v*=float(clock%1.35<.14 or .24<clock%1.35<.38)
            if name in ('Reentry','Travel'):v*=.75+.25*math.sin(clock*39)
            if name=='Skim':v*=.78+.16*math.sin(clock*46)+.06*math.sin(clock*73)
            if name=='Buffet':v*=.59+.19*math.sin(clock*57)+.12*math.sin(clock*89)+.1*math.cos(clock*13+math.sin(clock*9))
            values[name]=v
        for name,(t,level) in list(self.events.items()):
            u=(now-t)*1000/c['fx'][name][2]
            if name!='Collapse':u/=self.mass
            if u>=1:
                del self.events[name];continue
            attack=c['attack']/100;hold=c['sustain']/100
            envelope=min(1,u/attack) if attack else 1
            u=(max(0,u-attack-hold)/(1-attack-hold))**(c['decay']/100)
            amp=1-u
            if name=='Collapse':
                # Full punch, irregular decaying tremors, no sustained tail.
                amp=1 if u<.065 else (1-u)/.935*(.76+.15*math.sin(u*78)+.09*math.cos(u*149))
            elif name=='Entry':
                amp=(.45+.55*min(1,u*5))*min(1,(1-u)/.80)*(.9+.1*math.sin(u*72))
            elif name=='Arrival':
                amp=(1-u)**.86*(.86+.14*math.cos(u*57))
            elif name=='Liftoff':amp=(.5+.5*math.sin(min(1,u*4)*math.pi/2))*(1-u**1.6)
            elif name=='Start':amp=min(1,u/.8)**1.6*min(1,(1-u)*5)*(.89+.11*math.sin(u*82))
            elif name=='Spool':amp=math.sin(math.pi*u*.9)*(.76+.24*math.cos(24*u+56*u*u))
            elif name=='Missile':amp=max(0,1-(u*3%1)*1.8)
            elif name=='VTOL':amp=.26+.64*math.sin(math.pi*u)**2+.10*math.sin(u*36)
            elif name=='Gear':amp=max(0,1-u*3,1-abs(u-.58)*4)
            elif name=='Recoil':amp*=.75+.25*math.sin(now*90)
            values[name]=max(values.get(name,0),amp*level*envelope)
        values['Recoil']=max(values.get('Recoil',0),getattr(self,'kick',0))
        bands=[[0.]*5 for _ in range(2)]
        winners=[['']*5 for _ in range(2)]
        for name,v in values.items():
            v=clip(v)**(c['curve']/100)
            rank=RANK[name]
            for ch,gain in enumerate(c['fx'][name][:2]):
                power=v*gain
                if power>=1 and name not in self.active:self.active.append(name)
                if power>bands[ch][rank]:
                    bands[ch][rank]=power;winners[ch][rank]=name
        levels=[]
        for ch,band in enumerate(bands):
            rank=max((r for r,v in enumerate(band) if v>=1),default=0)
            self.leaders[ch]=winners[ch][rank] if band[rank]>=1 else ''
            # Compress background only on the routed channel. Restore over ~200ms.
            gains=self.attenuation[ch]
            for i in range(4):
                target=max((scale*clip(band[j]/20) for j,scale in enumerate((0,.25,.5,.85,1)) if j>i),default=0)
                gains[i]=max(target*c['duck']/100,gains[i]*math.exp(-dt/.080))
            self.dips[ch]=max(gains)
            levels.append(max(v*(1-g) for v,g in zip(band,gains+[0.])))
        side=self.side if self.leaders[1]=='Impact' else 0
        return tuple(round(255*clip(v*c[k]*c['master']/1000000)) for v,k in zip([levels[0],levels[1]*(.32 if side>0 else 1),levels[1]*(.32 if side<0 else 1)],('stick','left','right')))
