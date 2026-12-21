from orion import *
from types import SimpleNamespace
from unittest.mock import patch
from bridge import msg,decode
def sample(speed,air=True,g=1):
    frame=msg('TelemetryStreamResponse')()
    frame.actor.state.crew_role=1
    frame.actor.state.locomotion=3
    frame.game.state=3
    s=frame.vehicle.state
    s.type=1
    s.flight.state.is_landed=False
    x=s.flight.instruments
    x.atmospheric_density=.01 if air else 0.
    x.speed=speed
    x.g_meter.current=g
    return decode(frame,{})
def test():
    from tempfile import TemporaryDirectory
    from flight import Profiles,DEFAULT
    with TemporaryDirectory() as folder:
        profiles=Profiles(Path(folder))
        profiles.switch('A')
        f=Effects()
        c=profiles.prefs['cfg']
        def step(packet,t):
            f.sample(packet,t,profiles)
            return f.render(t,c)
        def steady(air,g):
            f.__init__()
            for i in range(40):out=step(sample(12,air,g),1+i*.05)
            return out
        assert 0<steady(True,2)[0]<steady(True,5)[0]<steady(True,8)[0]==255
        assert steady(False,8)==ZERO
        c['spaceG']=True
        assert steady(False,8)==(255,0,0)
        c['spaceG']=False
        p=sample(12,False,1)
        p['ship']['flight']['instruments']['boost']={'engaged':True}
        assert min(step(p,3.1))>0
        c['space']=False
        assert step(p,3.15)==ZERO
        c['space']=True
        p=sample(30,False,1)
        p['ship']['shields']={'level':.80}
        step(p,4)
        p['ship']['shields']['level']=0
        assert step(p,4.05)==(255,255,255)
        for i in range(1,41):
            out=step(p,4.05+i*.05)
            if i==16:assert 0<out[0]<150
            if i>=33:assert out==ZERO
        for attempt in (10,14):
            for i in range(31):
                out=step(sample(130-i*3,False,1),attempt+i*.05)
            assert min(out)>0
            step(sample(40,False,1),attempt+1.55)
        assert profiles.samples=={'vac':[60.,60.],'air':[]}
        profiles.save('A',{'theme':'Drake','brightness':67})
        profiles.switch('B')
        assert profiles.prefs['theme']=='Auto' and not profiles.samples['vac']
        profiles=Profiles(Path(folder))
        profiles.switch('A')
        assert profiles.prefs['brightness']==67 and profiles.snapshot()['stats']['vac']['rate']==60
        p=sample(100,True,8)
        p['seq']='7'
        assert step(p,20)[0]>0
        assert step(p,20.4)==ZERO
        p['seq']='8'
        p['ship']['quantum_travel']={'state':4}
        assert step(p,21)==ZERO
        for kind in (2,3):
            p=sample(99,True,7);p['ship']['type']=kind
            assert step(p,22)==ZERO
        p=sample(100,True,7);p['flying']=False
        assert step(p,23)==ZERO
        from flight import range_for
        assert [range_for({'name':n}) for n in ('Fury','Gladius','Unknown','Constellation','C2','Polaris')]==[10,20,35,50,75,100]
        p=sample(50,True,1)
        x=p['ship']['flight']['instruments']
        st=p['ship']['flight']['state']
        x['radar_altitude']=5
        st['is_landed']=True
        assert step(p,30)==ZERO
        st['is_landed']=False
        assert min(step(p,30.05))>0 and 'Liftoff' in f.active
        for i in range(1,30):out=step(p,30.05+.05*i)
        assert min(out)>0 and 'Skim' in f.active
        x['radar_altitude']=40
        assert step(p,31.55)==ZERO
        x['vertical_speed_indicator']=-5
        step(p,31.60)
        st['is_landed']=True
        assert min(step(p,31.65))>0 and 'Touchdown' in f.active
        assert step(p,32.5)==ZERO
        f=Effects()
        q=sample(30,False)
        q['ship']['quantum_travel']={'state':3}
        step(q,40)
        q['ship']['quantum_travel']['state']=4
        assert min(step(q,40.1))>0 and 'Entry' in f.active
        for i in range(1,81):
            out=step(q,40.1+.05*i)
            if i==40:assert min(out)>0
            if i>=53:assert out==ZERO
        q['ship']['quantum_travel']['state']=5
        assert min(step(q,44.2))>0 and 'Arrival' in f.active
        for i in range(1,55):
            if i==6:q['ship']['quantum_travel']['state']=2
            out=step(q,44.2+.05*i)
            if i==36:assert min(out)>0
            if i>=45:assert out==ZERO
        f=Effects()
        q['ship']['quantum_travel']['state']=4
        assert step(q,50)==ZERO
        q['ship']['quantum_travel']['state']=3
        step(q,51)
        q['ship']['quantum_travel']['state']=2
        step(q,51.05)
        assert 'Entry' not in f.active and 'Arrival' not in f.active
    assert report(0,89)==bytes.fromhex('02 07 be 00 00 03 49 00 59 00 00 00 00 00')
    assert report(1,77)[1:3]==bytes([1,191])
    assert report(2,77)[1:3]==bytes([2,191])
    print('Flight response / channel mapping PASS')
class Fake:
    writes=[]
    def open_path(self,path):self.path=path
    def write(self,data):
        self.writes.append((self.path,data))
        return 14
    def close(self):pass
devices=[dict(product_id=i,vendor_id=VID,path=i) for i in [STICK,THROTTLE,1234]]
def hardware():
    with patch('hid.enumerate',return_value=devices),patch('hid.device',Fake):
        client=SimpleNamespace(last=time.monotonic(),packet=sample(100,True,7),lock=threading.Lock())
        o=Orion(client);o.profiles.prefs["cfg"]=__import__("copy").deepcopy(__import__("flight").DEFAULT)
        try:
            o.request({'op':'scan'})
            assert not Fake.writes
            o.request({'op':'enable','stick':True,'throttle':True})
            time.sleep(.08)
            assert Fake.writes[-3][1][8]>0
            client.packet={};client.last=time.monotonic()
            time.sleep(.07)
            assert not any(v[8] for _,v in Fake.writes[-3:])
            for i in range(3):
                o.request({'op':'test','i':i})
                time.sleep(.07)
                assert [n for n,(_,v) in enumerate(Fake.writes[-3:]) if v[8]]==[i]
            time.sleep(.47)
            assert not any(v[8] for _,v in Fake.writes[-3:])
            o.seen=0
            time.sleep(.07)
            assert not o.hw
            assert all(k!=1234 for k,v in Fake.writes)
        finally:o.shutdown()
    print('USB mocks, timeout and shutdown PASS')
if __name__=='__main__':test();hardware()
