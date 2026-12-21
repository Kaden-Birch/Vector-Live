"""Offline checks. No microphone, internet connection or motor outputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import copy,json
from unittest.mock import patch
from bridge import Client,decode
from replay import Replay
from flight import Effects,Profiles,DEFAULT,valid
import copilot,telemetry
from logbook import Recorder,Monitor,approach

def check(root):
    replay=Replay();replay.phase=4
    p=decode(replay.frame(),{})
    s=p['ship'];x=s['flight']['instruments'];st=s['flight']['state']
    x.update(radar_altitude=52,vertical_speed_indicator=-2,speed=2.5)
    m=Monitor();rec=Recorder(root)
    def frame(t):
        a,c,e,b=m.sample(p,t,2.5)
        rec.sample(t,p,a,c,e)
        return a,b
    a,b=frame(10)
    assert a['drift']==1.5 and a['eta']==26 and not rec.dbpath.exists()
    rec.request(dict(op='record',enable=True))
    frame(10.1)
    x['radar_altitude']=49
    assert any(v[2]=='50.' for v in frame(10.4)[1])
    st['is_landed']=True;x['radar_altitude']=0
    assert frame(10.5)[0]['touch']==dict(rate=2,grade='Soft',score=86)
    for i in range(1,80):frame(10.5+i)
    f=rec.request({'op':'list'})[0]
    q=rec.request(dict(op='review',id=f['id']))
    assert q['points'][0]['t']>=q['duration']-60 and q['stats']['landings'][0]['grade']=='Soft'
    assert rec.request(dict(op='review',id=f['id'],end=3))['points'][0]['t']==0
    rec.request(dict(op='record',enable=False));rec.request(dict(op='delete',id=f['id']))
    assert not rec.request(dict(op='list'))
    rec.db.close()
    st['is_landed']=False
    assert approach(p,2.5)['height'] is None
    h=Effects();profiles=Profiles(root)
    st['gear']=2;s['health']=.2;s['shields']['level']=.5
    x.update(speed=220,vertical_speed_indicator=-40,atmospheric_density=.9)
    h.sample(p,10,profiles)
    assert {'Reentry','Travel','Instability','Critical'}<=h.cont.keys()
    s['shields']['level']=1
    h.sample(p,10.1,profiles);assert 'Recharge' in h.events
    assert valid(DEFAULT)
    with patch.object(copilot,'api',return_value={'text':'gear down'}) as call:
        assert copilot.transcribe(b'example')=='gear down'
        assert b'example' in call.call_args.args[1] and b'TEST VEHICLE' not in call.call_args.args[1]
    client=Client('fixture',False)
    now=copilot.CLOCK()
    with (patch.object(telemetry,'time') as clock, patch.object(copilot,'CLOCK',lambda: now),
          patch.object(copilot,'Voice')):
        clock.monotonic.side_effect=lambda: now
        st['gear']=1;client.publish(p,(None,set(client.actions)))
        cp=copilot.Cockpit(client,None,True)
        cp.stop.set();cp.worker.join()
        cp.step()
        cp.command('put the gear down');assert cp.pending is None
        client.controls=True
        cp.command('prepare for landing');assert cp.pending[0]=='gear down'
        with patch.object(client,'trigger',return_value='Accepted') as trigger:
            cp.command('confirm');trigger.assert_called_once()
            assert cp.awaited and cp.awaited[0]=='gear down'
            now+=.05  # A distinct telemetry frame acknowledges the gear change.
            st['gear']=3;client.publish(p,(None,set(client.actions)))
            cp.step();assert cp.pending and cp.pending[0]=='vtol on'
            trigger.assert_called_once()
            cp.command('cancel');cp.command('confirm');trigger.assert_called_once()
        cp.close()
if __name__=='__main__':
    with TemporaryDirectory() as root:check(Path(root))
    print('Approach, recorder, adaptive cues, mocked speech API and command gating PASS')
