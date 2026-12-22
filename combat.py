"""Local cadence reconstruction. Gunfire is a single sampled envelope."""
import storage
import json,re,threading,math
from collections import deque
from pathlib import Path
ROOT=storage.DATA
DB=json.loads((storage.ROOT/'weapons.json').read_text())
def norm(s):
    return re.sub('[^a-z0-9]','',re.sub(r'\b(laser|ballistic|energy)\b','',s.lower()))
index={}
for w in DB.values():
    name=w['name']
    index.setdefault(norm(name),[]).append(w)
def match(name):
    entries=index.get(norm(name),[])
    if len({(v['rpm'],v['capacity']) for v in entries})==1:return entries[0]
    return {}
BAR=['Shield','Hull','H₂','QT','Speed','G','AGL','Decoy','Noise','Ammo','Altitude','O₂']
STYLES=['Professional','Military','Casual','Minimal','Silent']
class Prefs:
    def __init__(self,replay):
        self.path=ROOT/('replay-options.json' if replay else 'options.json')
        self.lock=threading.RLock()
        self.data=dict(ripple=True,static=True,emergency=True,fade=True,reduced=False,night=False,oled=False,
                       assistance='Off',missionVoice=False,suitVoice=False,wallet=True,adaptive=True,confidence=80,bar=BAR[:4],warning=25,damage=True,style=STYLES[0],muted=[],g=8,shield=25,low=15,
                       bind=dict(key=120,label='F9'),custom={},voice={},sync='Hybrid',fallback=450)
        try:
            d=storage.load(self.path)
            if isinstance(d,dict):
                for k,v in d.items():
                    if k in self.data and type(v)==type(self.data[k]):self.data[k]=v
        except (OSError,ValueError):pass
    def put(self,**kw):
        with self.lock:
            new={**self.data,**kw}
            storage.write(self.path,new)
            self.data=new
    def edit(self,k,v):
        if k=='bar' and isinstance(v,list) and len(v)==4 and all(x in BAR for x in v):pass
        elif k=='confidence' and type(v)==int and 50<=v<=99:pass
        elif k=='assistance' and v in ('Off','Display','Display and voice'):pass
        elif k=='style' and v in STYLES:pass
        elif k in ('damage','ripple','static','emergency','fade','reduced','night','oled','missionVoice','suitVoice','wallet','adaptive') and type(v)==bool:pass
        elif k=='sync' and v in ('Hybrid','Edges'):pass
        elif k=='muted' and isinstance(v,list) and len(v)<=32 and all(type(x)==str and len(x)<24 for x in v):pass
        elif k in ('g','warning','shield','low','fallback') and type(v)==int and 1<=v<=dict(g=25,fallback=3000).get(k,100):pass
        elif k=='bind' and isinstance(v,dict) and type(v.get('key'))==int and 8<=v['key']<=254 and isinstance(v.get('label'),str):
            v=dict(key=v['key'],label=v['label'][:18])
        else:raise ValueError()
        self.put(**{k:v})
class Combat:
    def __init__(self,prefs):
        self.opts=prefs;self.trace=deque(maxlen=120);self.rows=[];self.ident=None
        self.fresh=-10;self.signal=0;self.start=-10;self.width=.05;self.kick=0;self.seq=None
        self.axis=[0,0];self.spent={};self.count=0
    def request(self,r):
        k=r['key'];v=r.get('value')
        if k=='trace':
            name='replay-gunfire.csv' if self.opts.path.name.startswith('replay') else 'gunfire.csv'
            (ROOT/name).write_text('sample,gunfire,estimated_pulse\n'+''.join(f'{i},{g},{p}\n' for i,(g,p) in enumerate(self.trace)))
            return name
        if k=='catalog':return DB
        if k=='reset':self.spent.clear();self.count=0
        elif k=='gun':
            name=self.rows[r['index']]['name']
            if name!=r['name']:raise ValueError()
            d=self.opts.data['custom'].copy()
            if v is None:d.pop(name,None)
            elif isinstance(v,str) and v in DB:
                spec=DB[v]
                d[name]={**spec,'strength':95 if 'Cannon' in spec['kind'] else 60 if 'Gatling' in spec['kind'] else 75}
            elif type(v)==list and len(v)==3 and all(type(i)==int for i in v) and 1<=v[0]<=3000 and 0<=v[1]<=1000000 and 0<=v[2]<=100:
                d[name]=dict(d.get(name,{}),rpm=v[0],capacity=v[1],strength=v[2])
            else:raise ValueError()
            self.opts.put(custom=d)
        else:self.opts.edit(k,v)
        return True
    def sample(self,p,t,c):
        seq=p.get('seq')
        if seq is not None and self.seq==seq:return
        self.seq=seq
        f=p.get('feedback',{})
        self.axis=[max([0]+[min(1,max(0,a.get(k,0))) for a in f.get(axis,{}).values() for k in ('resistance','damping')]) for axis in ('angular','linear')]
        s=p.get('ship') or {};w=p.get('weapons') or {};guns=w.get('weapons',[])
        ident=(s.get('class_name'),s.get('name'),p.get('seat'),tuple(a.get('name','') for a in guns))
        if ident!=self.ident:
            self.ident=ident;self.rows=[];self.spent.clear();self.count=0;self.trace.clear();self.start=-10;self.signal=0
        settings=self.opts.data
        rows=[]
        for i,a in enumerate(guns):
            n=a.get('name','') or 'Unknown'
            base=match(n);custom=settings['custom'].get(n,{})
            strength=95 if 'Cannon' in base.get('kind','') else 60 if 'Gatling' in base.get('kind','') else 75
            r={**base,'strength':strength,**custom,'name':n,'id':i,'source':'Custom' if custom else 'DB' if base else 'Fallback'}
            r.setdefault('rpm',settings['fallback'])
            r.update(active=bool(a.get('contained_in_preset')),powered=bool(a.get('is_powered')),ready=bool(a.get('ready_to_fire')))
            rows.append(r)
        self.rows=rows
        preset=any(r['active'] for r in rows)
        chosen=[r for r in rows if r['powered'] and (r['active'] or not preset)]
        self.chosen=chosen or ([] if rows else [dict(id=-1,rpm=settings['fallback'],strength=75)])
        g=p.get('gunfire',0)
        if not p.get('flying') or not self.chosen or not math.isfinite(g) or g<c['fx']['Recoil'][3]:g=0
        if t-self.fresh>.35:self.signal=0;self.start=-10
        self.edge=g>0 and (not self.signal or g-self.signal>.32)
        self.signal=min(1,max(g,0));self.fresh=t
        self.trace.append([round(self.signal,3),0])
    def tick(self,t,c):
        if t-self.fresh>=.35:self.signal=0;self.start=-10;self.edge=False
        if self.signal:
            settings=self.opts.data
            hit=0;period=60
            for r in self.chosen:
                i=r['id'];dt=60/r['rpm']
                n,due=self.spent.get(i,(0,-10))
                if (self.edge and t>=due-.28*dt) or (settings['sync']=='Hybrid' and t>=due-1e-6):
                    self.spent[i]=(n+1,(t if self.edge or t-due>.04 else due)+dt)
                    hit=max(hit,r['strength']/100);period=min(period,dt)
            self.edge=False
            if hit:
                self.count+=1;self.start=t
                if self.trace:self.trace[-1][1]+=1
                self.width=min(c['fx']['Recoil'][2]/1000,period*.58)
                self.kick=hit*(.65+.35*self.signal)
        u=(t-self.start)/self.width
        return self.kick*(1-u)**(c['decay']/100) if 0<=u<1 else 0
    def view(self):
        return dict(rows=[dict(r,used=self.spent.get(r['id'],(0,))[0]) for r in self.rows],signal=self.signal,trace=list(self.trace),count=self.count,axis=self.axis,options=self.opts.data)
