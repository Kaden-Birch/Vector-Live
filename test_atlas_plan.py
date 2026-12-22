"""Offline session planning, monitor and approval boundaries."""
from unittest.mock import patch
from types import SimpleNamespace
import json

import atlas_activity
import atlas_history
import atlas_plan
import copilot
import link38
from test_atlas_dialogue import cockpit
from test_atlas_history import frame
from test_atlas_integration import mock_openai


def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError(args)


def task(label='Check supplies',minutes=0):
    return dict(kind='task',label=label,minutes=minutes)


def watch(field='shield',value=30):
    return dict(kind='level',field=field,direction='<=',value=value)


def checks():
    b=atlas_plan.Board()
    a=atlas_activity.Activity()
    h=atlas_history.History()
    options=dict(assistance='Display and voice')
    job=dict(title='Cargo',goal='Collect crates')
    def tick(t,level=.7,events=(),seat='pilot'):
        c=frame(t)
        c.packet['seat']=seat
        c.ship['shields']['level']=level
        h.observe(c,events)
        b.sample(h.capture(c),events,job,a,options)
    def edit(action,t=0,**kwargs):
        b.edit(dict(op='plan',version=b.version,action=action,**kwargs),t,True)
    tick(0)
    version=b.version
    job['end']=900
    tick(0.1)
    assert version==b.version
    edit('capture')
    job['goal']='Deliver crates'
    assert b.next_task()['label']=='Collect crates'
    edit('add',item=task(minutes=2))
    edit('first',id=2)
    assert b.next_task()['id']==2
    edit('edit',35,id=2,item=dict(kind='task',label='Check cargo manifest'))
    assert b.view(35,True)['items'][0]['remaining']==85
    tick(60)
    assert 'minute' in a.speak(60,options) and not a.speak(60,options)
    tick(120)
    assert b.summary(120)['due']==1 and 'Task due' in a.visible(120,options)['text']
    edit('later',120,id=2)
    assert b.view(120,True)['items'][0]['remaining']==600
    edit('done',id=2)
    assert b.next_task()['id']==1
    edit('reopen',id=2)
    edit('edit',id=2,item=task('Inspect holds'))
    assert 'Inspect holds' in b.answer(125)
    edit('remove',id=2)
    edit('add',item=watch())
    tick(150,None)
    assert b.items[-1]['state']=='Watching' and b.items[-1]['valueNow'] is None
    tick(151,.30)
    assert b.summary(151)['hits']==1 and a.speak(151,options)
    tick(180,.1)
    assert b.items[-1]['hit']==151
    edit('arm',id=3)
    edit('pause',id=3)
    tick(181,.2)
    assert b.items[-1]['state']=='Paused'
    edit('arm',id=3)
    tick(182,.1,seat='other')
    assert b.items[-1]['state']=='Paused' and 'valueNow' not in b.items[-1]
    edit('add',item=dict(kind='event',event='Quantum exit'))
    a.snooze=500
    tick(183,events=['Quantum exit'],seat='other')
    assert b.items[-1]['state']=='Triggered' and not a.visible(183,options)
    b.disconnect()
    assert b.next_task()['label']=='Collect crates'
    a.snooze=0
    tick(200)
    edit('add',item=watch('endurance',20))
    for i in range(1,42):tick(200+i/2)
    assert b.items[-1]['state']=='Triggered'
    assert 'refueling' in a.visible(221,options)['text']
    for bad in [task(' '),task('fuel',True),task('fuel',1441),dict(task(),command='gear up'),
                watch(value=-1),watch(value=True),watch('wallet'),watch(value=float('nan')),
                dict(kind='event',event='gear up')]:
        reject(atlas_plan.validate,bad)
    reject(b.propose,[task(),watch('bad')])
    assert not b.draft
    for _ in range(5):edit('add',item=watch())
    reject(b.propose,[watch()])


def cockpit_checks():
    cp=cockpit()
    def read():return cp.settings(dict(op='plan'))
    def edit(action,**changes):
        return cp.settings(dict(op='plan',action=action,version=read()['version'],**changes))
    assert read()['fresh']
    old=read()['version']
    with patch.object(copilot,'api') as api,patch.object(cp,'execute') as execute:
        edit('add',item=task('PRIVATE note'))
        reject(cp.settings,dict(op='plan',version=old,action='remove',id=1))
        reject(cp.settings,dict(op='plan'),True)
        assert 'PRIVATE' not in str(link38.copilot_view(SimpleNamespace(atlas=True),cp.snapshot()))
        api.assert_not_called()
        response={'choices':[{'message':{'content':json.dumps({'proposal':[task('Review route'),watch()]})}}]}
        with patch.object(copilot,'api',return_value=response) as planner:
            cp.answer('Monitor my shields at 30 percent',cp.identity())
            messages=json.loads(planner.call_args.args[1])['messages']
            assert 'proposal' in messages[0]['content'] and json.loads(messages[-1]['content'])['draftRequest']
            assert len(read()['draft'])==2 and len(read()['items'])==1 and not cp.mem.jobs
            edit('accept')
            assert len(read()['items'])==3 and not read()['draft']
            reject(cp.answer,'Ship report',cp.identity())
            reject(cp.answer,'Create a task',cp.identity(),False,None)
        with patch.object(copilot.atlas,'plan',return_value=({'command':'gear up'},1)):
            reject(cp.answer,'Monitor speed',cp.identity())
        with patch.object(copilot,'api',side_effect=mock_openai) as planner:
            cp.answer('What is my speed?',cp.identity())
            assert 'PRIVATE note' not in json.loads(planner.call_args.args[1])['messages'][-1]['content']
            cp.answer('What is next?',cp.identity())
            assert 'PRIVATE note' in cp.caption
        cp.valid=False
        reject(edit_watch,cp)
        cp.reset_atlas()
        assert not read()['items']
        cp.available=False
        reject(read)
        execute.assert_not_called()


def edit_watch(cp):
    cp.settings(dict(op='plan',action='add',version=cp.board.version,item=watch()))


if __name__=='__main__':
    checks()
    cockpit_checks()
    print('Atlas objectives, timed tasks, consent, watches, concurrency and privacy passed')
