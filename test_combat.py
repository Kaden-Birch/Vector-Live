"""Deterministic telemetry and joystick fixtures. No device access."""
import tempfile
from pathlib import Path
from unittest.mock import Mock
import combat
from flight import DEFAULT
from hotas import PTT

def burst(names,seconds=3,sync='Hybrid'):
    m=combat.Combat(prefs)
    prefs.data['sync']=sync
    p=dict(flying=True,gunfire=.9,ship=dict(class_name='TEST'),weapons=dict(weapons=[dict(name=n,is_powered=True,contained_in_preset=True,ready_to_fire=True) for n in names]))
    peaks=[]
    for j in range(seconds*100):
        t=1+j/100
        if not j%5:
            p['seq']=j;m.sample(p,t,DEFAULT)
        if not j%2:
            if m.tick(t,DEFAULT)>.5:peaks.append(t)
    assert m.tick(t+.4,DEFAULT)==0
    return m
with tempfile.TemporaryDirectory() as root:
    combat.ROOT=Path(root)
    prefs=combat.Prefs(True)
    slow='M6A Cannon';fast='CF-337 Panther Laser Repeater'
    a=burst([slow]);assert a.count==5,a.count
    b=burst([fast]);assert b.count==38,b.count
    c=burst([slow,fast]);assert [r['used'] for r in c.view()['rows']]==[5,38]
    assert burst([fast],sync='Edges').count==1
    assert burst([fast,fast]).count==38
    d=burst(['10-Series Greatsword Cannon'])
    assert d.view()['rows'][0]['capacity']==492 and d.count==13
    d.request({'key':'reset'});assert d.view()['rows'][0]['used']==0
    d.request(dict(key='gun',name=d.rows[0]['name'],index=0,value=[300,900,75]))
    prefs.edit('muted',['g']);assert combat.Prefs(True).data['muted']==['g']
    assert not combat.Prefs(False).data['muted']
    p=PTT();p.joys=[Mock()];p.joys[0].get_name.return_value='Orion'
    key=('TEST',0,49)
    p.buttons=Mock(side_effect=[{key:v} for v in [False,True,True,False,True,False]])
    p.until=10
    assert [p.read(prefs,t) for t in range(6)]==[False,False,False,False,True,False]
    assert combat.Prefs(True).data['bind']['joy']==list(key)
    print('3 seconds: 5 cannon pulses, 38 repeater pulses. Mixed, edge, stale, ammo, profile and HOTAS B50 tests passed.')
from logbook import Monitor
from replay import Replay
from bridge import decode
from flight import Profiles, Effects
with tempfile.TemporaryDirectory() as root:
    replay=Replay();replay.phase=18
    pkt=decode(replay.frame(),{})
    e=Effects();profiles=Profiles(Path(root),True)
    profiles.prefs['cfg']['fx']['Angular'][0]=100
    e.sample(pkt,10,profiles)
    assert e.render(10.1,profiles.prefs['cfg'])[0]>0 and 'Angular' in e.active
    m=Monitor();m.options={'muted':['g']}
    g=pkt['ship']['flight']['instruments']['g_meter']
    g['current']=0;m.sample(pkt,2,2)
    g['current']=9;assert not m.sample(pkt,2.1,2)[3]
    m.options={'g':5};g['current']=1;m.sample(pkt,2.2,2)
    g['current']=6;assert m.sample(pkt,2.3,2)[3][0][2]=='High G.'
    print('Angular feedback and individual alarm mute / threshold PASS')
