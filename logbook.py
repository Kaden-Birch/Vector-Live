"""Local aircraft data recorder, approach calculations and priority advisories."""
import storage
import json,math,sqlite3,threading,time
from pathlib import Path
from collections import deque

ROOT=storage.DATA
def num(x):
    return x if type(x) in (float,int) and math.isfinite(x) else None

def approach(p,limit):
    s=p.get('ship',{});f=s.get('flight',{});x=f.get('instruments',{});st=f.get('state',{})
    v=num(x.get('speed'));vs=num(x.get('vertical_speed_indicator'));h=num(x.get('radar_altitude'))
    land=st.get('is_landed') is True
    if h is not None and (h<0 or h==0 and not land):h=None
    eta=h/-vs if h and vs is not None and vs<-.2 else None
    drift=math.sqrt(max(0,v*v-vs*vs)) if vs is not None and v is not None and v>=abs(vs)-.15 else None
    gear=st.get('gear')
    status='LANDED' if land else 'NO RANGE' if h is None else 'NO V/S' if vs is None else 'CLIMB' if vs>.3 else 'HOLD' if vs>=-.3 else 'HARD' if -vs>limit*2 else 'FIRM' if -vs>limit else 'SOFT'
    warn='' if land or h is None else 'GEAR UP' if gear==1 and eta is not None and eta<9 and h<120 else 'SINK RATE' if eta is not None and eta<10 and h<150 and -vs>limit*2 else ''
    score=None
    if not land and h is not None and h<150 and vs is not None and drift is not None and gear in (1,2,3,4):
        target=max(.1,limit)*min(3,1+max(0,h-8)/60)
        score=round(100/(1+max(0,-vs/target-1)**2+.25*(drift/target)**2+(0 if gear==3 else 1)))
    return dict(score=score,height=h,vs=vs,eta=eta,drift=drift,land=land,gear=gear,status=status,warning=warn,limit=limit)

def percent(g):
    if g and g.get('max',0)>0:return g['current']/g['max']

class Monitor:
    def __init__(self):
        self.reset()
        self.touch=None
        self.owner=''
    def reset(self):
        self.trail=deque(maxlen=101);self.mission=None;self.prev=None;self.cool={};self.history=deque(maxlen=6);self.last=None
    def sample(self,p,t,limit):
        s=p.get('ship',{});x=s.get('flight',{}).get('instruments',{})
        name=s.get('class_name') or s.get('name')
        if self.owner!=name or self.last is None or t-self.last>1:
            self.reset();self.owner=name;self.touch=None
        self.last=t
        app=approach(p,limit)
        vit=p.get('vitals',{})
        q=s.get('quantum_travel',{})
        a=s.get('annunciators',{})
        def alarm(k):return a.get(k,0)>=3
        cur=dict(h=app['height'],land=app['land'],shield=s.get('shields',{}).get('level'),hull=s.get('health'),
            fuel=x.get('hydrogen_fuel'),oxygen=percent(vit.get('oxygen')),g=abs(x.get('g_meter',{}).get('current',0)),
            qt=q.get('state'),eta=q.get('eta_seconds'),eng=s.get('power',{}).get('engines'),warnings=[k for k in a if alarm(k)])
        cur.update(food=percent(vit.get('hunger')),water=percent(vit.get('thirst')),health=percent(vit.get('health')))
        old=self.prev;self.prev=cur
        events=[];alerts=[]
        opt=getattr(self,'options',{})
        def add(priority,group,phrase,tag,delay=8):
            if tag in opt.get('muted',[]):return
            if self.cool.get(tag,0)<=t:
                alerts.append((priority,group,phrase));self.cool[tag]=t+delay
        job=p.get('contract') or {}
        deadline=job.get('ends')
        remain=(deadline/1000-time.time()) if deadline else None
        mission=(job.get('title'),job.get('completed'),job.get('objective'),remain)
        if self.mission and opt.get('missionVoice') and job and self.mission[0]:
            if self.mission[0]!=mission[0]:
                add(2,'systems','Tracked contract changed.','job',10)
            elif remain is not None and self.mission[3] is not None and 0<remain<=60<self.mission[3]:
                add(1,'systems','One minute remaining on the tracked contract.','timeout',30)
            elif mission[1:3]!=self.mission[1:3]:
                add(2,'systems','Contract objective updated.','objective',10)
        self.mission=mission
        if old:
            if opt.get('suitVoice') and not s and p.get('status') in ('EVA','ON FOOT'):
                for key,phrase,limit_pct in [('health','Health critical.',.25),('water','Hydration low.',.15),('food','Nutrition low.',.15)]:
                    if old.get(key)!=None and cur[key]!=None and old[key]>limit_pct>=cur[key]:
                        add(1,'systems',phrase,key,60)
            if not old['land'] and cur['land']:
                impact=max((max(0,-v) for stamp,v in self.history if t-stamp<.45),default=None)
                self.touch=dict(score=None if impact is None else round(100/(1+.25*(impact/max(.1,limit))**2)),rate=impact,grade='Unrated' if impact is None else 'Soft' if impact<=limit else 'Firm' if impact<=2*limit else 'Hard')
                events.append('Touchdown / '+self.touch['grade'])
                add(2,'landing','Touchdown. '+self.touch['grade']+' landing.','land',3)
            if old['land'] and not cur['land']:
                events.append('Liftoff');self.touch=None;self.history.clear()
            if cur['eng'] and old['eng'] is False:add(3,'systems','Engines online.','eng')
            for k in ('shield','hull','fuel','oxygen'):
                new=cur[k];before=old[k]
                if new is None or before is None:continue
                if k=='shield' and before>0 and new==0:
                    events.append('Shields down');add(0,'combat','Shields down.','down')
                elif k=='shield' and before>opt.get('shield',25)/100>=new:add(1,'combat','Shields critical.','shield')
                if k=='hull' and new<before-.0001:
                    add(0,'combat','Hull critical.' if new<=.25 else 'Hull damage.','hull')
                    if t>=self.cool.get('hd',0):events.append('Hull damage');self.cool['hd']=t+1
                if k in ('fuel','oxygen') and before>opt.get("low",15)/100>=new:add(1,'systems','Hydrogen low.' if k=='fuel' else 'Oxygen critical.',k,45)
            if cur['qt']!=old['qt']:
                if cur['qt']==4:events.append('Quantum entry')
                elif old['qt']==4:events.append('Quantum exit')
            if cur['qt']==4 and cur['eta'] is not None and 0<cur['eta']<=10 and (old['qt']!=4 or old['eta'] is None or old['eta']>10):add(2,'systems','Quantum arrival imminent.','qt')
            if alarm('misl') and 'misl' not in old['warnings']:
                events.append('Missile warning');add(0,'combat','Missile warning.','missile',4)
            if alarm('hit') and 'hit' not in old['warnings']:events.append('Hit')
            if cur['g']>=opt.get('g',8)>old['g']:add(1,'systems','High G.','g')
            if app['warning']:add(0,'landing',app['warning'].lower()+'.',app['warning'],3)
            if old['h'] and cur['h'] and cur['h']<old['h'] and not cur['land'] and cur['qt']!=4 and (app['gear'] in (2,3) or app['eta'] is not None and app['eta']<20):
                steps=(10,20,30,40,50,100,200,500)
                if opt.get('adaptive',True):
                    sink=max(0,-(app['vs'] or 0))
                    # Leave time for a spoken number before the next one.
                    gap=max(1.,sink*1.25)
                    chosen=[10]
                    for level in steps[1:]:
                        if level-chosen[-1]>=gap:chosen.append(level)
                    steps=chosen
                for h in steps:
                    if cur['h']<=h<old['h']:
                        add(2,'altitude',str(h)+'.',str(h),12);break
        if not cur['land'] and app['vs'] is not None:self.history.append((t,app['vs']))
        app['touch']=self.touch
        if not self.trail or t-self.trail[-1][0]>=.195:self.trail.append((t,app['vs']))
        app['trail']=[[round(t-stamp,2),v] for stamp,v in self.trail if t-stamp<=20]
        h=app['height']
        app['target']=None if h is None or app['land'] else limit*min(3,1+max(0,h-8)/60)
        return app,cur,events,sorted(alerts)

class Recorder:
    def __init__(self,root=ROOT,replay=False):
        self.dbpath=root/('replay-log.sqlite' if replay else 'flights.sqlite')
        self.db=None;self.lock=threading.RLock()
        self.enabled=False;self.error='';self.id=None;self.prev=None;self.since=0;self.last=0
    def connect(self):
        if self.db is None:
            self.db=storage.open_recorder(self.dbpath)
        return self.db
    def finish(self):
        self.id=None;self.prev=None
    def sample(self,t,p,app,cur,events):
        with self.lock:
            s=p.get('ship',{});name=s.get('name') or s.get('class_name') or 'Unknown ship'
            if not self.enabled or not p.get('flying') or s.get('type')!=1:
                if self.id and (not s or t-self.last>2):self.finish()
                return
            try:
                db=self.connect()
                if not self.id or name!=self.name or t-self.last>2:
                    self.id=db.execute('INSERT INTO flights(start,name) VALUES(?,?)',(int(time.time()),name)).lastrowid
                    self.name=name;self.since=t;events=['Session start']+events
                if not events and t-self.last<.2 and self.prev==cur['warnings']:return
                self.prev=cur['warnings']
                x=s.get('flight',{}).get('instruments',{})
                point=dict(heading=num(x.get('heading')),speed=num(x.get('speed')),alt=num(x.get('altitude')),radar=app['height'],vs=app['vs'],g=num(x.get('g_meter',{}).get('current')),
                    h2=cur['fuel'],qf=x.get('quantum_fuel'),shield=cur['shield'],hull=cur['hull'],qt=cur['qt']==4,
                    landed=app['land'],power=s.get('power',{}),warnings=cur['warnings'],events=events,
                    touchdown=app['touch'] if any(e.startswith('Touchdown') for e in events) else None)
                db.execute('INSERT INTO samples VALUES(?,?,?)',(self.id,round(t-self.since,3),json.dumps(point,allow_nan=False)))
                self.last=t
            except (sqlite3.Error,ValueError):
                storage.notify('Recorder','Fault')
                self.enabled=False;self.finish();self.error='Recording stopped. Check storage.';storage.notify('Recorder','Fault')
    def request(self,r):
        if r.get('op')=='fleet':return self.fleet()
        with self.lock:
            op=r['op']
            if op=='record':
                self.enabled=r.get('enable') is True;self.error=''
                storage.notify('Recorder','Recording' if self.enabled else 'Idle')
                storage.notify('Recorder','Recording' if self.enabled else 'Idle')
                if not self.enabled:self.finish()
                return self.enabled
            if not self.dbpath.exists():return []
            db=self.connect()
            if op=='list':
                return [dict(id=i,start=d,name=n,duration=t) for i,d,n,t in db.execute('SELECT id,start,name,(SELECT max(t) FROM samples WHERE f=id) FROM flights ORDER BY id DESC LIMIT 100 OFFSET ?',(max(0,int(r.get('offset',0))),))]
            i=int(r['id'])
            if op=='delete':
                if i==self.id:raise ValueError()
                db.execute('DELETE FROM samples WHERE f=?',(i,))
                db.execute('DELETE FROM flights WHERE id=?',(i,))
                return True
            if op=='chunk':
                start=max(0,float(r.get('start',0)))
                return [dict(t=t,**json.loads(s)) for t,s in db.execute('SELECT t,payload FROM samples WHERE f=? AND t>=? AND t<? ORDER BY t',(i,start,start+60))]
            if op!='review':raise ValueError()
            duration=db.execute('SELECT max(t) FROM samples WHERE f=?',(i,)).fetchone()[0] or 0
            end=min(duration,max(0,float(r.get('end',duration))))
            data=list(db.execute('SELECT t,payload FROM samples WHERE f=? AND t>=? AND t<=? ORDER BY t',(i,max(0,end-60),end)))
        return dict(end=end,duration=duration,points=[dict(t=t,**json.loads(s)) for t,s in data],stats=self.stats(i))
    def stats(self,i):
        db=sqlite3.connect(self.dbpath,timeout=2)
        result=dict(damage=None,flight=0,qt=0,distance=0,failures=0,hits=0,landings=[],warnings={},peakG=None,peakSpeed=None)
        prev=None
        try:
            for t,s in db.execute('SELECT t,payload FROM samples WHERE f=? ORDER BY t',(i,)):
                a=json.loads(s)
                if prev:
                    dt=t-pt
                    if dt<=1 and a['hull'] is not None and prev['hull'] is not None:
                        result['damage']=(result['damage'] or 0)+max(0,prev['hull']-a['hull'])
                    if dt<=1 and not prev['landed']:
                        result['flight']+=dt
                        if prev['qt']:result['qt']+=dt
                        elif not a['qt'] and None not in (prev['speed'],a['speed']):result['distance']+=dt*(prev['speed']+a['speed'])/2000
                for k in a['warnings']:
                    if not prev or k not in prev['warnings']:result['warnings'][k]=result['warnings'].get(k,0)+1
                if a['touchdown']:result['landings'].append(a['touchdown'])
                for k in ('hull','shield'):
                    if a[k] is not None:result[k]=min(result.get(k,1),a[k])
                for k in ('h2','qf'):
                    if a[k] is not None:
                        if prev and dt<=1 and prev[k] is not None:result[k]=result.get(k,0)+max(0,prev[k]-a[k])
                if a['g'] is not None:result['peakG']=max(result['peakG'] or 0,abs(a['g']))
                if a['speed'] is not None:result['peakSpeed']=max(result['peakSpeed'] or 0,a['speed'])
                result['failures']+='Shields down' in a['events']
                result['hits']+='Hit' in a['events']
                prev=a;pt=t
        finally:db.close()
        return result
    def fleet(self):
        if not self.dbpath.exists():return []
        reader=sqlite3.connect(self.dbpath,timeout=2)
        try:rows=list(reader.execute('SELECT id,name,start FROM flights ORDER BY id DESC'))
        finally:reader.close()
        groups={}
        for i,name,stamp in rows:
            s=self.stats(i)
            group=groups.setdefault(name,dict(name=name,last=stamp,sessions=0,landings=0,best=None,worst=None))
            group['sessions']+=1;group['landings']+=len(s['landings'])
            for k in ('flight','qt','distance','failures','hits','h2','qf','damage'):
                if s.get(k) is not None:group[k]=group.get(k,0)+s[k]
            for k in ('peakG','peakSpeed'):
                if s[k] is not None:group[k]=max(s[k],group.get(k,0))
            for landing in s['landings']:
                rate=landing.get('rate')
                if rate is None:continue
                if group['best'] is None or rate<group['best']:group['best']=rate
                if group['worst'] is None or rate>group['worst']:group['worst']=rate
        return list(groups.values())
