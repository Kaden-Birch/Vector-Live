from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from combat import Prefs
from desktop import Journey
from replay import Replay

def test_suit():
    with TemporaryDirectory() as tmp,patch('combat.ROOT',Path(tmp)):
        prefs=Prefs(False)
        assert prefs.data['wallet'] and not prefs.data['suitVoice']
        prefs.edit('wallet',False)
        assert not Prefs(False).data['wallet']
    r=Replay();r.phase=7
    f=r.frame();d=Journey()
    f.actor.environment.ambient_radiation_rate=.5
    for i in range(61):
        f.actor.vitals.thirst.current=80-i
        f.header.sequence=i
        d.sample(f,i)
        if i==0:
            assert d.view(True)['net']=='0'
            f.actor.state.uec_balance+=500
    v=d.view(True)
    assert v['net']=='500' and v['walletSeconds']==60
    assert 'balance' not in d.view(False) and d.view(True)['net']=='0'
    s=v['suit']
    assert s['walk']==60 and s['exposure']==30 and s['trends']['water']['seconds']==20
    f.actor.vitals.thirst.current=97
    f.actor.vitals.health.current=20
    d.sample(f,61)
    s=d.view(True)['suit']
    assert s['damage'] and not s['trends']['water']
    for i,event in enumerate([6,2,5],62):
        f.events.ClearField('events')
        f.events.events.add(type=event)
        f.header.sequence=i
        d.sample(f,i);d.sample(f,i)
    s=d.view(True)['suit']
    assert not s['life'] and s['down']==s['deaths']==1
    r.phase=10
    d.sample(r.frame(),65);d.sample(r.frame(),66)
    assert d.view(True)['suit']['eva']==1
    d.sample(r.frame(),76)
    assert d.view(True)['suit']['deaths']==0

if __name__=='__main__':
    test_suit()
    print('Suit and wallet PASS')
