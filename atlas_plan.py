"""Pilot-owned session plan. No command dispatch, external calls or disk storage."""
from math import ceil
import re
import uuid

import atlas_core
import atlas_history

FIELDS={
    'hydrogen':('Hydrogen','%',100,'fuel'), 'quantumfuel':('Quantum fuel','%',100,'fuel'),
    'endurance':('Estimated H2 time','min',1440,'fuel'),
    'shield':('Shields','%',100,'shield'), 'hull':('Hull','%',100,'hull'),
    'oxygen':('Oxygen','%',100,'oxygen'), 'health':('Health','%',100,'health'),
    'speed':('Speed','m/s',10000,'speed'), 'radar':('Radar height','m',100000,'altitude'),
    'altitude':('Altitude','m ASL',1000000,'altitude'),
}
EVENTS=('Quantum entry','Quantum exit','Liftoff','Touchdown','Hit','Shields down','Objective updated')
QUERIES={'my plan','my tasks','what are my tasks','my monitors','what are you monitoring',
         'review my plan','what is on my list','what s on my list'}
DRAFT=re.compile(r'^(?:please )?(?:monitor|watch|track my|(?:add|set|create|make|start) (?:a |an |new |a new )?(?:task|monitor|watch|objective|plan)|plan my)\b')


def validate(spec):
    if type(spec) is not dict:raise ValueError()
    kind=spec.get('kind')
    if kind=='task' and set(spec) in ({'kind','label'},{'kind','label','minutes'}):
        label=spec['label']
        minutes=spec.get('minutes',0)
        if (type(label) is not str or not label.strip() or not label.isprintable() or len(label)>120
                or type(minutes) is not int or not 0<=minutes<=1440):raise ValueError()
        return dict(kind=kind,label=label.strip(),minutes=minutes)
    if kind=='event' and set(spec)=={'kind','event'} and spec['event'] in EVENTS:
        return dict(spec,label=spec['event'])
    if kind=='level' and set(spec)=={'kind','field','direction','value'}:
        field,direction,v=spec['field'],spec['direction'],spec['value']
        if type(field) is not str or field not in FIELDS or direction not in ('<=','>='):raise ValueError()
        name,unit,maximum,_=FIELDS[field]
        if type(v) not in (float,int) or not 0<=v<=maximum:raise ValueError()
        return dict(spec,label=f'{name} {direction} {v:g} {unit}')
    raise ValueError('Invalid plan item')


class Board:
    def __init__(self):
        self.items=[]
        self.draft=[]
        self.job=None
        self.owner=None
        self.serial=0
        self.changed()

    def changed(self):
        # An old display must not edit a different plan after Forget or restart.
        self.version=uuid.uuid4().hex

    def check_capacity(self,items):
        if len(self.items)+len(items)>16:raise ValueError('Plan full')
        if sum(i['kind']!='task' for i in self.items+items)>8:raise ValueError('Monitor limit')

    def propose(self,items):
        if self.draft or type(items) is not list or not 1<=len(items)<=4:raise ValueError()
        checked=[validate(i) for i in items]
        self.check_capacity(checked)
        self.draft=checked
        self.changed()

    def add(self,items,now):
        self.check_capacity(items)
        for spec in items:
            self.serial+=1
            item=dict(spec,id=self.serial,state='Open' if spec['kind']=='task' else 'Watching')
            if spec.get('minutes'):item['due']=now+spec['minutes']*60
            self.items.append(item)

    def edit(self,req,now,fresh):
        base={'op','action','version'}
        if not base<=set(req) or req['version']!=self.version:raise ValueError('Refresh plan')
        action=req['action']
        keys=set(req)-base
        if action=='add' and keys=={'item'}:
            item=validate(req['item'])
            if item['kind']!='task' and not fresh:raise ValueError()
            self.add([item],now)
        elif action=='capture' and not keys and fresh and self.job and self.job['goal']:
            self.add([dict(validate(dict(kind='task',label=self.job['goal'])),origin='Tracker')],now)
        elif action in ('accept','discard') and not keys and self.draft:
            if action=='accept':
                if not fresh and any(i['kind']!='task' for i in self.draft):raise ValueError()
                self.add(self.draft,now)
            self.draft=[]
        elif action=='edit' and keys=={'id','item'} and type(req['id']) is int:
            spec=validate(req['item'])
            row=next((i for i in self.items if i['id']==req['id']),None)
            if not row or row['state']!='Open' or spec['kind']!='task':raise ValueError()
            if 'minutes' not in req['item']:
                row['label']=spec['label']
                row.pop('origin',None)
            else:
                row.clear()
                row.update(spec,id=req['id'],state='Open')
                if spec['minutes']:row['due']=now+60*spec['minutes']
        elif keys=={'id'} and type(req['id']) is int:
            row=next((i for i in self.items if i['id']==req['id']),None)
            if not row:raise ValueError()
            task=row['kind']=='task'
            if action=='remove':self.items.remove(row)
            elif task and action=='first' and row['state']=='Open':
                self.items.remove(row)
                self.items.insert(0,row)
            elif task and action=='done' and row['state']=='Open':
                row['state']='Done'
            elif task and action=='reopen' and row['state']=='Done':
                row['state']='Open'
                row.pop('due',None)
                row.pop('notice',None)
                row['minutes']=0
            elif task and action=='later' and row['state']=='Open':
                row.update(due=max(now,row.get('due',now))+600,minutes=10)
                row.pop('notice',None)
            elif not task and action=='pause' and row['state']=='Watching':
                row['state']='Paused'
            elif not task and action=='arm' and fresh and row['state'] in ('Paused','Triggered'):
                row['state']='Watching'
                row.pop('valueNow',None)
                row.pop('hit',None)
            else:raise ValueError()
        else:raise ValueError()
        self.changed()

    def disconnect(self):
        changed=bool(self.draft or self.job)
        self.owner=self.job=None
        self.draft=[]
        for i in self.items:
            if i['state']=='Watching':
                i['state']='Paused'
                i.pop('valueNow',None)
                changed=True
        if changed:self.changed()

    def next_task(self):
        return next((i for i in self.items if i['state']=='Open'),None)

    def summary(self,now):
        task=self.next_task()
        due=sum(i['state']=='Open' and i.get('due',float('inf'))<=now for i in self.items)
        return dict(next=task['label'] if task else '',due=due,
                    hits=sum(i['state']=='Triggered' for i in self.items),
                    count=len(self.items),draft=len(self.draft))

    def view(self,now,fresh):
        items=[]
        for i in self.items:
            row={k:i[k] for k in ('id','kind','label','state','origin','valueNow','field') if k in i}
            if not fresh and i['state']!='Triggered':row.pop('valueNow',None)
            if i['state']=='Open' and 'due' in i:row['remaining']=max(0,ceil(i['due']-now))
            if 'hit' in i:row['age']=max(0,int(now-i['hit']))
            items.append(row)
        return dict(version=self.version,items=items,draft=list(self.draft),summary=self.summary(now),
                    objective=self.job if fresh else None,fresh=fresh,
                    fields=FIELDS,events=EVENTS)

    def answer(self,now,monitors=False):
        lines=[]
        for i in self.view(now,False)['items']:
            if monitors and i['kind']=='task':continue
            due=i.get('remaining')
            timing='' if due is None else ' due now' if not due else f' in {due} seconds'
            lines.append(f"{i['state']} {i['label']}{timing}.")
        return ' '.join(lines) or ('No monitors.' if monitors else 'Your session plan is empty.')

    def sample(self,ctx,events,job,activity,options):
        now=ctx.now
        owner=atlas_history.identity(ctx.packet)
        if self.owner is not None and owner!=self.owner:
            self.disconnect()
            if activity.notice and activity.notice['key']=='plan':activity.notice=None
        continuous=self.owner==owner
        self.owner=owner
        signals=set(events) if continuous else set()
        if any(e.startswith('Touchdown /') for e in signals):signals.add('Touchdown')
        # A moving deadline is not an objective transition or a conflicting edit.
        if bool(self.job)!=bool(job) or job and any(self.job.get(k)!=job.get(k) for k in ('title','goal','progress')):
            if self.job and job:signals.add('Objective updated')
            self.changed()
        self.job=dict(job) if job else None
        if not self.items:return
        values=atlas_history.readings(ctx)
        if any(i.get('field')=='endurance' and i['state']=='Watching' for i in self.items):
            estimate=atlas_core.extrapolate(ctx,'hydrogen',15,60)
            if estimate.status=='ok':values['endurance']=estimate.values['remainingSeconds']/60
        for row in self.items:
            if row['state']=='Open' and 'due' in row:
                left=row['due']-now
                notice='due' if left<=0 else 'soon' if left<=60 and row['minutes']>1 else None
                if notice and row.get('notice')!=notice:
                    row['notice']=notice
                    activity.plan_notice(now,row['id'],'Task due. Review your plan.' if notice=='due'
                                         else 'A task is due in one minute. Review your plan.','timeout',options)
            if row['state']!='Watching':continue
            if row['kind']=='level':
                field=row['field']
                value=values.get(field)
                row['valueNow']=round(value,2) if value is not None else None
                if value is None:continue
                if not (value<=row['value'] if row['direction']=='<=' else value>=row['value']):continue
                name,unit,_,tag=FIELDS[field]
                text=f'{name} at {value:.1f} {unit}. Monitor reached.'
                if row['direction']=='<=' and field in ('hydrogen','quantumfuel','endurance'):
                    text=f'{name} at {value:.1f} {unit}. Check refueling options.'
                elif row['direction']=='<=' and field=='oxygen':
                    text=f'Oxygen at {value:.1f} percent. Check life support.'
            else:
                if row['event'] not in signals:continue
                tag={'Hit':'hit','Shields down':'down','Objective updated':'objective',
                     'Touchdown':'land','Liftoff':'land'}.get(row['event'],'qt')
                text=row['label']+'. Monitor reached.'
                if row['event']=='Quantum exit' and job and job['goal']:
                    text='Quantum exit. Check the next tracked objective.'
            row.update(state='Triggered',hit=now)
            self.changed()
            activity.plan_notice(now,row['id'],text,tag,options)
