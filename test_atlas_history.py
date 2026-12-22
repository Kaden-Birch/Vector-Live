"""Simulate a continuous session and verify the planner only sees bounded evidence."""
import json
from unittest.mock import patch

import atlas_core as core
import atlas_history as history
import copilot
from test_atlas_dialogue import cockpit


def frame(t):
    p=dict(_sample_time=t,status='LIVE',seat='PRIVATE seat',wallet='PRIVATE wallet',
           contract=dict(objective='PRIVATE task'),location=['PRIVATE port'],
           vitals=dict(heart_rate=80,health=dict(current=85,max=100),oxygen=dict(current=92,max=100)),
           ship=dict(name='PRIVATE ship',health=.98,shields=dict(level=.8),
                     flight=dict(instruments=dict(speed=2*t,altitude=900-t,radar_altitude=100,
                         vertical_speed_indicator=-1,hydrogen_fuel=.9-t/1000,quantum_fuel=.5),
                         state=dict(is_landed=False))))
    return core.Situation.capture(p,t,t,True,True,2)


def run(ctx,name,seconds=60):
    calls=core.validate(dict(tools=[dict(name=name,args=dict(windowSeconds=seconds))]))
    return core.REGISTRY.run(calls,ctx)[name]


def simulation():
    h=history.History()
    for tick in range(721):
        ctx=frame(tick/2)
        h.observe(ctx,['PRIVATE event','Missile warning'] if tick%4==0 else [])
    ctx=h.capture(ctx)
    assert len(ctx.samples)==301 and len(ctx.events)==96
    assert ctx.history_start==60
    data=core.snapshot(ctx)
    assert 'PRIVATE' not in json.dumps(data)
    info=data['situation']
    assert info['phase']=='Descending' and info['historySeconds']==300
    assert info['netPercentagePoints']['hydrogen']==-1 and info['changeSeconds']==10
    assert len(info['latestEvents'])==3
    assert run(ctx,'event_history',300)['values']['truncated']
    assert len(run(ctx,'event_history',300)['values']['events'])==10
    assert run(ctx,'incident')['status']=='unavailable'
    output=run(ctx,'flight_trend',300)
    assert output['status']=='ok' and output['values']['samples']==301
    speed=output['values']['metrics']['speed']
    assert speed==dict(start=120,end=720,low=120,high=720,net=600,netPerSecond=2,direction='rising')
    fuel=run(ctx,'systems_trend',120)['values']['metrics']['hydrogen']
    assert fuel['net']==-12 and fuel['netPerSecond']==-.1
    assert run(ctx,'vitals_trend')['values']['metrics']['oxygen']['direction']=='steady'
    assert run(ctx,'compare')['values']['changePoints']['hydrogen']==-6
    batch=core.validate(dict(tools=['systems_trend','event_history','flight_trend']))
    assert 'PRIVATE' not in json.dumps(core.REGISTRY.run(batch,ctx))
    ctx.samples[-3][1]['hydrogen']=None
    ctx.samples[-2][1]['shield']=12
    partial=run(ctx,'systems_trend')
    assert partial['status']=='partial'
    assert 'hydrogen' not in partial['values']['metrics']
    assert partial['values']['metrics']['shield']['direction']=='mixed'
    assert partial['values']['metrics']['shield']['low']==12
    # An old packet, a gap or a different seat cannot inherit previous readings.
    stale=core.Situation.capture(ctx.packet,361,360,True,True,2)
    assert not h.capture(stale).samples and 'situation' not in core.snapshot(stale)
    switched=frame(360.1)
    switched.packet['seat']='gunner'
    assert not h.capture(switched).events
    h.observe(switched,['Hit'])
    assert len(h.samples)==1 and not h.events
    h.observe(frame(361),[])
    h.observe(frame(361.5),['Hit'])
    h.observe(frame(363),['Hull damage'])
    assert not h.events and len(h.samples)==1
    assert run(h.capture(frame(363)),'flight_trend')['status']=='unavailable'


def transient():
    h=history.History()
    first=frame(0)
    first.ship['power']=dict(engines=True,shield_generators=True)
    h.observe(first,[])
    impact=frame(.05)
    impact.ship['shields']['level']=.32
    impact.ship['power']=dict(engines=False)
    h.observe(impact,['Hit','Hull damage','PRIVATE'])
    after=frame(.1)
    h.observe(after,[])
    assert len(h.samples)==1
    after=h.capture(after)
    report=run(after,'incident')['values']
    assert report['shield']==dict(before=80,atEvent=32)
    assert report['frameGapMs']==50 and report['ageSeconds']==.05
    assert report['hull']['atEvent']==98
    recent=run(after,'event_history')['values']['events']
    assert [e['event'] for e in recent]==['Engines off','Hull damage','Hit']
    assert 'reportedPower' not in core.snapshot(after)['situation']
    for i in range(1,19):
        ctx=frame(i/2)
        del ctx.packet['ship']
        ctx.packet['status']='EVA'
        ctx.packet['vitals']['oxygen']['current']=90-i
        h.observe(ctx,[])
    ctx=h.capture(ctx)
    assert core.snapshot(ctx)['situation']['phase']=='EVA'
    # The first sample inside the five-second window is 4.5 seconds old.
    report=run(ctx,'vitals_trend',5)
    assert report['status']=='partial' and report['values']['observedSeconds']==4.5
    assert report['values']['metrics']['oxygen']['net']==-9
    assert run(ctx,'systems_trend')['status']=='unavailable'
    assert run(ctx,'incident')['status']=='unavailable'


def integration():
    cp=cockpit()
    cp.history.clear()
    with patch.object(cp.rec,'sample'),patch.object(cp.monitor,'sample',return_value=({}, {}, ['Hit'], [])):
        for seq in (110,111):
            p=cp.client.packet.copy()
            p.update(seq=str(seq),wallet='PRIVATE wallet')
            cp.client.publish(p,(None,set(cp.client.actions)))
            cp.lastFrame=None
            cp.step()
    turns=[]
    def respond(endpoint,body):
        turn=json.loads(json.loads(body)['messages'][-1]['content'])
        assert 'PRIVATE' not in str(turn) and 'previous' not in str(turn)
        turns.append(turn)
        if 'toolResults' in turn:
            assert turn['toolResults']['incident']['values']['event']=='Hit'
            plan=dict(reply='Impact reported.')
        else:
            assert turn['telemetry']['situation']['latestEvents'][0]['event']=='Hit'
            plan=dict(tools=[dict(name='incident',args=dict(windowSeconds=120))])
        return dict(choices=[dict(message=dict(content=json.dumps(plan)))])
    with patch.object(copilot,'api',side_effect=respond),patch.object(cp,'command') as action:
        cp.answer('What happened to my ship?',cp.identity())
        assert len(turns)==2 and 'Impact reported' in cp.caption
        assert cp.topic.calls[0].arguments==(('windowSeconds',120),)
        action.assert_not_called()
    cp.reset_atlas()
    assert not cp.history.samples and not cp.history.events
    cp.history.observe(frame(1),[])
    cp.forget()
    assert not cp.history.samples and not cp.history.events


if __name__=='__main__':
    simulation()
    transient()
    integration()
    print('Rolling context, trends, coverage, incident frames, privacy and resets passed')
