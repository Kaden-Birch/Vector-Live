"""Regression checks for 3.2. Run with Python in the release directory."""
import json,time,threading
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from replay import Replay
from logbook import Monitor,Recorder
from desktop import Journey,monitors
from bridge import decode
from setup_vector import backup,restore,install
from orion import Orion,STICK,THROTTLE
from test_orion import Fake,devices,sample

def check(root):
    r=Replay();r.phase=4
    f=r.frame();d=Journey()
    f.actor.state.uec_balance=9007199254740993
    d.sample(f,1)
    assert 'balance' not in d.view(False) and d.view(True)['net']=='0'
    f.actor.state.uec_balance+=202
    d.sample(f,3);assert d.view(True)['net']=='202'
    d.sample(f,20);assert d.view(True)['net']=='0'
    cache={};p=decode(f,cache)
    assert p['contract']['ends'] and 'uec_balance' not in str(p) and '900719925474' not in str(p)
    f.actor.state.tracked_contract.ClearField('details')
    assert decode(f,cache)['contract']==p['contract']
    f.actor.state.ClearField('tracked_contract')
    assert not decode(f,cache)['contract']
    m=Monitor();m.options={'missionVoice':True,'adaptive':True}
    rec=Recorder(root)
    assert not rec.request(dict(op='fleet'))
    rec.request(dict(op='record',enable=True))
    s=p['ship'];x=s['flight']['instruments'];st=s['flight']['state']
    st['is_landed']=False;s['health']=1
    x.update(speed=70,radar_altitude=140,vertical_speed_indicator=-2)
    for i in range(670):
        t=10+i*.1
        if i==10:p['contract']['completed']=2
        if i==70:s['health']=.75
        if i==75:s['health']=.85
        if i==80:s['health']=.80
        if i==600:st['is_landed']=True
        a,c,e,b=m.sample(p,t,2.5)
        if i==10:assert any('objective updated' in cue[2] for cue in b)
        rec.sample(t,p,a,c,e)
    assert 75<len(a['trail'])<=101 and a['touch']['grade']=='Soft'
    rec.request(dict(op='record',enable=False))
    stat=rec.request(dict(op='fleet'))[0]
    assert abs(stat['damage']-.3)<.00001 and stat['best']==stat['worst']==2 and stat['sessions']==1
    data=rec.request(dict(op='chunk',id=1,start=60))
    assert data and data[0]['t']>=60 and 'balance' not in str(data)
    rec.db.close()
    names=[SimpleNamespace(name=lambda:'left'),SimpleNamespace(name=lambda:'right')]
    with patch('builtins.input',side_effect=['1,2','']):
        assert monitors(names,root)==[0,1] and monitors(names[::-1],root)==[1,0]
    (root/'grips.json').write_text('{"auto":true,"stick":true}')
    (root/'telemetry.dpapi').write_bytes(b'EXCLUDED')
    # Backup and the automatic pre-restore copy can share a Windows clock tick.
    with patch('setup_vector.datetime') as clock:
        clock.datetime.now.return_value.strftime.return_value='Vector-20261222-035736-379788'
        path=backup(root)
        original=path.read_bytes()
        assert b'EXCLUDED' not in original
        (root/'grips.json').write_text('{"auto":false,"stick":false}')
        before=restore(root,path)
        third=backup(root)
        assert path.read_bytes()==original
        assert sorted((root/'Backups').glob('Vector-*.json'),reverse=True)==[third,before,path]
        assert json.loads(before.read_text())['settings']['grips.json']['stick'] is False
        assert json.loads(third.read_text())['settings']['grips.json']['stick'] is True
    assert not json.loads((root/'grips.json').read_text())['auto']
    (root/'release-files.txt').write_text('Start.cmd')
    (root/'Start.cmd').write_text('test')
    install(root,root/'installed')
    assert not (root/'installed'/'telemetry.dpapi').exists()
    with patch('hid.enumerate',return_value=devices),patch('hid.device',Fake):
        client=SimpleNamespace(last=time.monotonic(),packet=sample(120,True,4),lock=threading.Lock())
        o=Orion(client)
        try:
            o.savedPath=root/'grips.json'
            o.request(dict(op='remember',auto=True,stick=True,throttle=False))
            o.seen=time.monotonic();time.sleep(.14)
            assert STICK in o.hw and THROTTLE not in o.hw
            o.request(dict(op='stop'));o.retryAt=0;time.sleep(.1)
            assert not o.hw
        finally:o.shutdown()
if __name__=='__main__':
    with TemporaryDirectory() as temp:check(Path(temp))
    print('Mission, privacy, recorder, multi-display, backups, installer copy and grip startup PASS')
