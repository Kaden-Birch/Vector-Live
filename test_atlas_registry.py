"""Exercise every Atlas tool and both planner rounds with local fixtures only."""
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
import json

import atlas_core as core
import atlas_registry as registry
import copilot
from test_atlas_dialogue import cockpit


def reject(plan):
    try:core.validate(plan)
    except ValueError:return
    raise AssertionError(plan)


def checks():
    catalog = {k:v for k,v in core.REGISTRY.catalog().items() if v['local']}
    assert len(catalog)==23
    for name,spec in catalog.items():
        assert spec['readOnly'] and spec['externalRequests']==0 and spec['maxAgeMs']==800
        assert spec['units'] and not spec['arguments']['additionalProperties']
        assert name+' (' in core.REGISTRY.prompt()
        for key,limits in spec['arguments']['properties'].items():
            for bad in (None, False, '1', [], {}, float('nan'), float('inf'), 10**500,
                        limits['minimum']-1, limits['maximum']+1):
                reject({'tools':[dict(name=name,args={key:bad})]})
    for entry in ({'name':'braking','args':{'speedMps':5,'speedFactor':.5}},
                  {'name':'flight','args':{'fields':['wallet']}},
                  {'name':'flight','args':{},'command':'confirm'}, 'gear up', 'execute', 'uex'):
        reject(dict(tools=['brief',entry]))
    reject(dict(tools=['braking',dict(name='braking',args={})]))
    reject(dict(tools=['flight'],jobs=[]))
    x=dict(speed=100,altitude=150,vertical_speed_indicator=-5,radar_altitude=150,hydrogen_fuel=.6,quantum_fuel=.4)
    s=dict(class_name='Ship class',name='PRIVATE NAME',flight=dict(instruments=x,state=dict(gear=1)),
           shields=dict(level=.7,faces=[1,.25,.9,.65]),health=.8,annunciators=dict(misl=3),
           power=dict(shield_generators=True,private='PRIVATE POWER'),
           quantum_travel=dict(state=4,eta_seconds=30,destination=dict(display_name='Station')))
    p=dict(ship=s,_sample_time=20,wallet='PRIVATE MONEY',location=['Stanton','microTech'],
           contract=dict(objective='Collect crates',giver='PRIVATE CONTACT'),
           vitals=dict(heart_rate=84,health=dict(current=90,max=100),oxygen=dict(current=5,max=10)))
    rows=[(t,dict(hydrogen=80-t,shield=50+t,hull=80,quantumfuel=40,speed=100,altitude=150,radar=150,vertical=-5,health=90,oxygen=50,heartBpm=84)) for t in range(21)]
    ctx=core.Situation.capture(p,20,20,True,True,2,5,rows)
    ctx=replace(ctx,history_start=0,events=((19,'Hit',{}),))
    def run(name,context=ctx,**args):
        calls=core.validate(dict(tools=[dict(name=name,args=args)]))
        return core.REGISTRY.run(calls,context)[name]
    stale=core.Situation.capture(p,20,19,True,False,2,5,rows)
    for name in catalog:
        result=run(name)
        assert result['status']==('partial' if name in ('event_history','flight_trend','systems_trend','vitals_trend') else 'ok') and result['source']=='Replay', (name,result)
        assert 'PRIVATE' not in json.dumps(result)
        missing=run(name,stale)
        assert missing['status']=='unavailable' and not missing['values'] and missing['ageMs'] is None
        run(name,replace(ctx,packet={'status':'ON FOOT'},landing={},samples=()))
    assert run('braking')['values']['stopM']==1000
    assert run('braking',speedFactor=.5)['values']['stopM']==250
    assert run('braking',speedMps=0)['values']['stopSeconds']==0
    assert run('braking',replace(ctx,deceleration=0),speedMps=50)['status']=='unavailable'
    assert run('descent',sinkMps=2)['values']['groundSeconds']==75
    assert run('descent',sinkMps=2)['kind']=='hypothetical'
    assert run('descent',replace(ctx,landing=dict(land=True)))['status']=='unavailable'
    assert run('shields')['values']['rear']==25
    for faces,expected in (([.5],{'bubble':50}),([1,0],{'front':100,'rear':0}),([0,1,1],{})):
        s['shields']['faces']=faces
        assert run('shields')['values']==expected
    assert run('compare',windowSeconds=10)['values']['changePoints']['hydrogen']==-10
    assert run('endurance')['values']['remainingSeconds']==60
    assert run('recovery')['values']['remainingSeconds']==30
    assert run('recovery',replace(ctx,samples=rows[:-4]))['status']=='unavailable'
    gap=replace(ctx,samples=rows[:8]+rows[-3:])
    assert all(run(n,gap)['status']=='unavailable' for n in ('endurance','recovery','compare'))
    rows[18][1].update(hydrogen=99,shield=97)
    assert run('endurance')['status']==run('recovery')['status']=='unavailable'


def planner():
    cp=cockpit()
    cp.flight_data=SimpleNamespace(braking_rate=lambda:5)
    x=cp.client.packet['ship']['flight']['instruments']
    x['speed']=100
    def reply(endpoint,body):
        assert endpoint=='chat/completions'
        messages=json.loads(body)['messages']
        assert 'speedFactor' in messages[0]['content']
        turn=json.loads(messages[-1]['content'])
        results=turn.get('toolResults') or turn.get('reports')
        if results:
            calc=results['braking']
            assert calc['kind']=='hypothetical' and calc['inputs']=={'speedFactor':.5}
            result={'reply':f"Hypothetically {calc['values']['stopM']} metres."}
        else:result={'tools':[dict(name='braking',args={'speedFactor':.5})]}
        return {'choices':[dict(message=dict(content=json.dumps(result)))]}
    with patch.object(copilot,'api',side_effect=reply) as api, patch.object(cp,'command') as command:
        cp.answer('What if I cut my speed in half before braking?',cp.identity())
        assert '250.0 metres' in cp.caption and api.call_count==2
        card=cp.cards.recent[0]
        assert 'What if' in card['widget']['title'] and x['speed']==100
        x['speed']=80
        cp.answer('check again',cp.identity())
        assert '160.0 metres' in cp.caption and api.call_count==3
        cp.answer('Refresh this card',cp.identity(),view=('a'*16,card['id']))
        assert '160.0 metres' in cp.caption and api.call_count==4
        def cancelled(*args):
            cp.generation+=1
            return reply(*args)
        api.side_effect=cancelled
        cp.answer('Inspect stopping conditions',cp.identity())
        assert api.call_count==5 and '160.0 metres' in cp.caption
        command.assert_not_called()


if __name__=='__main__':
    checks()
    planner()
    print('Atlas registry, units, privacy, fresh calculations, hypothetical refresh and cancellation passed')
