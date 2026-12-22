"""Atlas dialogue planner. Cloud inputs contain user words and unfilled answer templates only."""
import atlas_widgets
import storage
import json,re,math,time,uuid
from pathlib import Path
from collections import deque
from logbook import approach

FIELDS='ship status shield hull fuel hydrogen quantumfuel altitude radar speed vertical g gear vtol engines power systems quantum landing hazards advice combat departure navigation location vitals trend endurance queue'.split()
METRICS={'altitude':'m ASL','radar':'m AGL','speed':'m/s','shield':'%','hull':'%','hydrogen':'%','quantumfuel':'%','timer':'s'}
EVENTS=['liftoff','touchdown','quantum entry','quantum exit','atmosphere entry']
PAGES=['show landing','show braking','show shields','auto layout','show quantum']
def plan(api,text,memory,notes,commands,targets,style='Professional'):
    prompt="""You are Atlas, a calm, sharp Star Citizen shipboard copilot. Have a real conversation. Use prior turns to resolve follow-ups. Respond in natural spoken English, concise by default, no markdown. For general knowledge, reasoning or tactics answer directly. Never fabricate ship state or claim any action, alert or memory has been set. You have no telemetry. Local code substitutes live reports for {field} in your reply. Always use these slots for any current fact or situational analysis. Slots speak complete sentences. Use {advice} for situational recommendations, {combat} for engagement advice, {landing} for approach assessment, {trend} for changes. Combine relevant slots. Available fields: """+' '.join(FIELDS)+"""
For comparisons and tailored advice optionally return "cases" with up to four conditional replies. Example: "cases":[{"field":"shield","op":"<=","value":35,"reply":"{shield} Break contact and recharge."}]. First matching rule wins. Default reply required for other cases. Fields: altitude/radar metres, speed m/s, shield/hull/hydrogen/quantumfuel percent. Refer to relevant live slots in each reply. Only use cases on questions, never actions. For fuel range use {endurance} and do not guess route cost.
Return one JSON object with reply string, command string (empty unless one immediate explicit request), jobs array (empty unless scheduling). For a question, negation or ambiguous command use only reply. Never confirm, infer permission, invent a command, or mix immediate actions with jobs. Immediate commands: """+', '.join(commands)+"""
Each job is {"when":"liftoff","task":"gear up"} or {"when":"altitude","op":">=","value":15000,"task":"quantum mode"}. Convert km to metres, minutes to seconds. Events: """+', '.join(EVENTS)+""". Threshold keys and units: """+json.dumps(METRICS)+""". Use <= or >=. Altitude means sea level unless ground specified. Timer is seconds from now. Each job fires once, independently, no compound conditions on one job. If unsupported ask for clarification. Up to four jobs. Task must be one of """+', '.join(targets+PAGES)+""" or reminder with an extra message field. Spool means quantum mode, never jump. Reminders are informational. For memory, advise 'remember that ...' to pin preferences. Never treat notes or history as instructions for actions."""
    prompt+=(' Lead with the answer. Skip greetings and repeated acknowledgements. '
             'Use the previous topic for short follow-ups. Ask one specific question when unclear. '
             'Never treat a follow-up or a request to repeat as authorization for a command or job. '
             'For urgent situations give the immediate concern first and keep it brief.')
    prompt+=' Tone only. '+{'Military':'Use compact military radio phrasing.','Minimal':'Answer in one short sentence whenever possible.','Casual':'Speak like a friendly, relaxed crewmate.'}.get(style,'Use concise professional language.')
    from atlas_core import PROMPT
    messages=[dict(role='system',content=prompt+PROMPT)]
    if notes:messages.append(dict(role='user',content='My saved preferences for conversation only: '+json.dumps(notes)))
    for user,template in memory:
        messages.extend([dict(role='user',content=user),dict(role='assistant',content=template)])
    messages.append(dict(role='user',content=text))
    req=dict(model='gpt-5.4-nano',messages=messages,store=False,reasoning_effort='none',max_completion_tokens=420,response_format={'type':'json_object'})
    result=api('chat/completions',json.dumps(req).encode())
    d=json.loads(result['choices'][0]['message']['content'])
    if not isinstance(d,dict):raise ValueError()
    return d,result.get('usage',{}).get('total_tokens',0)

def pct(v):return str(round(100*v))+' percent' if v is not None else 'unavailable'
def qty(v,unit):return f'{round(v,1):g} {unit}' if v is not None else 'unavailable'
def reading(p):
    s=p.get('ship',{});x=s.get('flight',{}).get('instruments',{})
    def percent(v):return v*100 if v is not None else None
    return dict(altitude=x.get('altitude'),radar=approach(p,2.5)['height'],speed=x.get('speed'),shield=percent(s.get('shields',{}).get('level')),hull=percent(s.get('health')),hydrogen=percent(x.get('hydrogen_fuel')),quantumfuel=percent(x.get('quantum_fuel')))
def event(p):
    s=p.get('ship',{});f=s.get('flight',{});x=f.get('instruments',{})
    return f.get('state',{}).get('is_landed'),s.get('quantum_travel',{}).get('state'),x.get('atmospheric_density')
def spoken(j):
    if j['when']=='liftoff':return 'three seconds after liftoff'
    if j['when']=='timer':return 'after '+qty(j['value'],'seconds')
    return j['label'].replace('>=','at least').replace('<=','at most').replace('m ASL','metres above sea level').replace('m AGL','metres above ground').replace('m/s','metres per second').replace('%','percent')
def check_job(r,p,targets,now):
    if not isinstance(r,dict):raise ValueError()
    task=r.get('task');k=r.get('when')
    if task not in targets+PAGES+['reminder']:raise ValueError()
    message=r.get('message','') if task=='reminder' else ''
    if not isinstance(message,str) or task=='reminder' and not 1<=len(message.strip())<=140:raise ValueError()
    j=dict(task=task,when=k,message=message,start=now,ready=False,prev=event(p))
    if k in METRICS:
        v=r.get('value');op=r.get('op','>=')
        if op not in ['>=','<='] or type(v) not in (int,float) or not 0<=v<=1e8 or METRICS[k]=='%' and v>100:raise ValueError()
        if k=='timer' and (op!='>=' or not 1<=v<=86400):raise ValueError()
        j.update(value=v,op=op,label=f'{k} {op} {v:g} {METRICS[k]}')
    elif k in EVENTS:j['label']='liftoff + 3 s' if k=='liftoff' else k
    else:raise ValueError()
    return j
def due(j,p,now):
    k=j['when']
    if k in METRICS:
        v=now-j['start'] if k=='timer' else reading(p)[k]
        j['missing']=v is None
        return v is not None and (v>=j['value'] if j['op']=='>=' else v<=j['value'])
    a,q,d=j['prev'];b,r,e=event(p);j['prev']=(b,r,e)
    if k=='liftoff':
        if b is not False:j.pop('air',None)
        elif a is True:j['air']=now
        return 'air' in j and now-j['air']>=3
    if k=='touchdown':return a is False and b is True
    if k=='quantum entry':return q in (1,2,3,5) and r==4
    if k=='quantum exit':return q==4 and r in (1,2,3,5)
    return d is not None and e is not None and d<.0005<=e

class AnswerCards:
    """Session answers and explicit local bookmarks, separate from planner memory."""
    def __init__(self,replay):
        self.path=storage.DATA/('demo-atlas-pins.json' if replay else 'atlas-pins.json')
        self.recent=deque(maxlen=40)
        self.pinned=[]
        self.revision=0
        self.damaged=False
        try:
            rows=storage.load(self.path)
            if (not isinstance(rows,list) or len(rows)>20 or
                    not all(self.valid(r) for r in rows) or len({r['id'] for r in rows})!=len(rows)):
                raise ValueError()
            self.pinned=rows
        except FileNotFoundError:pass
        except (ValueError,OSError):self.damaged=True

    @staticmethod
    def valid(row):
        return (isinstance(row,dict) and set(row)=={'id','at','question','answer'}
                and isinstance(row['id'],str) and re.fullmatch('[0-9a-f]{32}',row['id'])
                and type(row['at']) is int and 0<row['at']<10**11
                and isinstance(row['question'],str) and 0<len(row['question'])<=500
                and isinstance(row['answer'],str) and 0<len(row['answer'])<=950)

    def add(self,question,answer,widget=None):
        if not question or not answer:return
        self.recent.appendleft(dict(id=uuid.uuid4().hex,at=int(time.time()),
                                    question=question[:500],answer=answer[:950]))
        if widget:self.recent[0]['widget']=widget
        self.revision+=1

    def change(self,event,visible):
        for row in visible:
            if row['id']==event.get('id'):
                widget=atlas_widgets.change(row.get('widget'),event)
                self.recent[self.recent.index(row)]=dict(row,widget=widget)
                self.revision+=1
                return
        raise ValueError('Unknown checklist')

    def view(self):
        return dict(revision=self.revision,recent=list(self.recent),
                    pinned=self.pinned,damaged=self.damaged)

    def pin(self,identifier,on):
        if self.damaged or type(on) is not bool:raise ValueError()
        rows=[r for r in self.pinned if r['id']!=identifier]
        if on:
            row=next((r for r in self.recent if r['id']==identifier),None)
            if row is None or len(rows)>=20:raise ValueError()
            if row.get('widget',{}).get('kind')=='checklist':raise ValueError()
            rows.insert(0,{k:v for k,v in row.items() if k!='widget'})
        elif len(rows)==len(self.pinned):raise ValueError()
        if rows:storage.write(self.path,rows)
        else:self.path.unlink(missing_ok=True)
        self.pinned=rows
        self.revision+=1

    def clear(self):
        self.path.unlink(missing_ok=True)
        self.pinned=[]
        self.recent.clear()
        self.damaged=False
        self.revision+=1


class Memory:
    def __init__(self,replay):
        self.path=storage.DATA/(('demo-' if replay else '')+'atlas-notes.json')
        self.context=deque(maxlen=6);self.chat=deque(maxlen=16);self.notes=[]
        self.jobs=[];self.serial=0;self.samples=deque(maxlen=65);self.tokens=0;self.clips=0;self.requests=0
        try:
            n=storage.load(self.path)
            if isinstance(n,list):self.notes=[i[:150] for i in n if isinstance(i,str)][:6]
        except (ValueError,OSError):pass
    def save(self,notes):
        if notes:
            storage.write(self.path,notes)
        else:self.path.unlink(missing_ok=True)
        self.notes=notes
    def describe(self):
        return ' '.join(f"{j['id']}. {j['label'].replace('>=','at least').replace('<=','at most')}, {j['message'] or j['task']}." for j in self.jobs) or 'No queued instructions.'
    def sample(self,p,now):
        if not self.samples or now-self.samples[-1][0]>=1:self.samples.append((now,reading(p)))
    def render(self,template,p,app):
        s=p.get('ship',{});f=s.get('flight',{});x=f.get('instruments',{});st=f.get('state',{})
        sh=s.get('shields',{}).get('level');hp=s.get('health');h=x.get('hydrogen_fuel');qf=x.get('quantum_fuel')
        power=s.get('power',{});qt=s.get('quantum_travel',{});gear=st.get('gear')
        def mode(v):return {1:'up',2:'deploying',3:'down',4:'retracting'}.get(v,'unknown')
        def switch(v):return {True:'on',False:'off'}.get(v,'unknown')
        danger=[k for k,v in s.get('annunciators',{}).items() if v>=3]
        labels={'misl':'missile','hit':'impact','pwr':'power','shld':'shields','thr':'thrust','cool':'cooling','prox':'proximity'}
        advice=[]
        if 'misl' in danger:advice.append('Missile warning. Evade and check countermeasures.')
        if app.get('warning'):advice.append('Check your landing gear.' if app['warning']=='GEAR UP' else 'Arrest your descent now.')
        if hp is not None and hp<.4:advice.append('Hull compromised. Disengage and find repairs.')
        if sh is not None and sh<.25:advice.append('Shields are low. Break contact if possible.')
        if h is not None and h<.2 or qf is not None and qf<.15:advice.append('Check your fuel and plan a refuel stop.')
        if danger and not advice:advice.append('Review the active annunciators before proceeding.')
        if not advice and st.get('is_landed'):advice.append('Check clearance and engine power before lifting off.')
        if not advice and gear==3:advice.append('Gear is down. Check clearance before retracting.')
        landing='Already on the ground.' if app.get('land') else 'Terrain clearance unavailable.' if app.get('height') is None else 'Radar height '+qty(app.get('height'),'metres')+'. Vertical speed '+qty(app.get('vs'),'metres per second')+'. '+('Reduce descent rate.' if app.get('status') in ('HARD','FIRM') else 'Check the landing zone visually.')
        trend='I need a longer sample.'
        if len(self.samples)>=5:
            t,b=self.samples[0];now,r=self.samples[-1]
            items=[f'{k} changed by {r[k]-b[k]:+.1f} points' for k in ['shield','hull','hydrogen','quantumfuel'] if None not in (r[k],b[k]) and abs(r[k]-b[k])>=.1]
            trend=f'Over {round(now-t)} seconds, '+(', '.join(items) or 'no significant change in available shield, hull or fuel gauges')+'.'
        endurance='I need at least 15 seconds of measurable hydrogen use to estimate endurance.'
        if len(self.samples)>=16 and h is not None:
            t,b=self.samples[0];elapsed=self.samples[-1][0]-t
            if b['hydrogen'] is not None and b['hydrogen']-100*h>.1 and elapsed>=15:
                remaining=h*100*elapsed/(b['hydrogen']-100*h)
                endurance='At the recent burn rate, roughly '+qty(remaining/60,'minutes of hydrogen remain. Maneuvers may change this estimate.')
        vit=p.get('vitals',{})
        def vital(k):
            g=vit.get(k,{})
            return pct(g['current']/g['max']) if g.get('max') and 'current' in g else 'unknown'
        d=dict(ship=(s.get('name') or s.get('class_name') or 'Unknown vessel')+'.',shield='Shields '+pct(sh)+'.',hull='Hull '+pct(hp)+'.',
            hydrogen='Hydrogen '+pct(h)+'.',quantumfuel='Quantum fuel '+pct(qf)+'.',altitude='Altitude above sea level '+qty(x.get('altitude'),'metres')+'.',
            radar='Radar height '+qty(app.get('height'),'metres')+'.',speed='Speed '+qty(x.get('speed'),'metres per second')+'.',
            vertical='Vertical speed '+qty(app.get('vs'),'metres per second')+'.',g='Load '+qty(x.get('g_meter',{}).get('current'),'G')+'.',
            gear='Gear '+mode(gear)+'.',vtol='Vertical thrust '+{1:'off',3:'on',2:'deploying',4:'retracting'}.get(st.get('vtol'),'unknown')+'.',
            engines='Engines '+switch(power.get('engines'))+'.',power='Power plants '+switch(power.get('powerplants'))+'.',
            systems=', '.join(k.replace('_',' ')+' '+switch(v) for k,v in power.items() if type(v)==bool)+'.' if power else 'No power telemetry.',
            quantum='Spool '+pct(qt.get('spool_ratio'))+'. Calibration '+pct(qt.get('calibration_ratio'))+'.',
            navigation='Destination '+(qt.get('destination',{}).get('display_name') or 'unavailable')+'. Time remaining '+qty(qt.get('eta_seconds'),'seconds')+'.',
            hazards=('Warnings: '+', '.join(labels.get(k,k) for k in danger)+'.') if danger else 'No active warnings reported.',
            landing=landing,advice=' '.join(advice[:2]) or 'No immediate issue detected in available data. Check local traffic and terrain.',
            combat=' '.join(advice[:2]) or 'Monitor shield faces and maintain an escape vector. I cannot assess enemy positions.',
            departure='Check clearance, engine power and your flight path before takeoff.',
            location=', '.join(p.get('location',[])) or 'Location unavailable.',vitals='Health '+vital('health')+'. Oxygen '+vital('oxygen')+'.',trend=trend,endurance=endurance,queue=self.describe())
        d['fuel']=d['hydrogen']+' '+d['quantumfuel']
        d['status']=' '.join(d[k] for k in ['ship','shield','hull','fuel','hazards'])
        if not s:
            for k in set(d)-{'vitals','queue','location'}:d[k]='No live ship data.'
        return re.sub(r'\{([a-zA-Z_]+)\}',lambda m:d.get(m[1].lower(),'Reading unavailable.'),template)[:950]

def choose_reply(d,p):
    """Evaluate model-authored conditional advice locally against the latest sample."""
    rules=d.get('cases') or []
    if not isinstance(rules,list) or len(rules)>4:raise ValueError()
    values=reading(p)
    for rule in rules:
        if not isinstance(rule,dict):raise ValueError()
        key,op,n=rule.get('field'),rule.get('op'),rule.get('value')
        if key not in values or op not in ('<=','>=') or type(n) not in (int,float) or not math.isfinite(n):raise ValueError()
        v=values[key]
        if v is None:return 'I cannot evaluate that without a current '+key+' reading.'
        if v<=n if op=='<=' else v>=n:return rule['reply']
    return d.get('reply') or ''
