"""Regression tests for telemetry, grading, directional feedback and remote access."""
from test_orion import sample
from flight import Effects,Profiles
from logbook import Monitor
from prediction import Computer
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from http.client import HTTPConnection
from unittest.mock import Mock
import threading,time,json,socket
from link38 import Link

def check(root):
    p=sample(100);s=p['ship'];s.update(class_name='A',shields={'level':1,'faces':[1]*4})
    x=s['flight']['instruments'];x['vertical_speed_indicator']=0
    profile=Profiles(root);profile.switch('A')
    profile.measured['air']['vertical']=[10,10]
    fx=Effects();cpu=Computer()
    for i in range(22):
        p['seq']=i;t=1+i*.05
        x['radar_altitude']=80-i*1.25
        fx.sample(p,t,profile);cpu.sample(p,t,profile,fx)
    v=cpu.view(t)['flight']
    assert abs(v['closure']-25)<.1 and v['terrainWarn'] and v['sinkLimit']>0
    assert v['contact'] is None and cpu.view(t+1)=={}
    s['shields'].update(level=.91,faces=[1,1,.64,1])
    p['seq']+=1;fx.sample(p,t+.05,profile)
    out=fx.render(t+.05,profile.prefs['cfg'])
    assert out[1]>out[2] and fx.lastFace=='Left'
    mon=Monitor();s['flight']['state']['gear']=3
    x.update(speed=1,vertical_speed_indicator=-1,radar_altitude=1)
    assert mon.sample(p,1,2)[0]['score']==100
    s['flight']['state']['is_landed']=True
    assert mon.sample(p,1.05,2)[0]['touch']['score']==94
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    client=NS(controls=True,lock=threading.Lock(),session=None,snapshot=lambda stamp:dict(p,_sample_time=time.monotonic(),controls=True,allowed=[0,1,9]),trigger=Mock(return_value='Accepted'))
    root=NS(client=client,orion=NS(lock=threading.Lock(),computer=NS(view=lambda t:{})))
    import dashboard_state
    root.cockpit=NS()
    def simulated(server,remote):
        assert remote
        return dict(p,controls=True,linkAge=1,allowed=[0,1,9],motion=dict(cfg={}),combat=dict(options={}),copilot={})
    from unittest.mock import patch
    stub=patch.object(dashboard_state,'state39',simulated);stub.start()
    link=Link(root)
    def post(i,origin):
        c=HTTPConnection('127.0.0.1',port,timeout=2)
        c.request('POST','/tap',json.dumps(dict(index=i,seat=p['seat'],ship='A')),{'Origin':origin,'Content-Type':'application/json','X-Vector-Deck':'1'})
        r=c.getresponse();r.read();c.close();return r.status
    for allow in [False,True]:
        v=link.action(dict(op='start',ip='127.0.0.1',port=port,controls=allow))
        try:
            origin='http://'+v['host']
            assert post(0,'http://other')==403
            assert post(9,origin)!=200
            assert post(0,origin)==(200 if allow else 403)
            c=HTTPConnection('127.0.0.1',port,timeout=2)
            c.request('GET','/live',headers={'X-Vector-Deck':'1'})
            r=c.getresponse();assert r.status==200
            a=json.loads(r.readline());start=time.monotonic()
            assert a['allowed']==([0,1] if allow else [])
            for _ in range(40):assert r.readline()
            print('Delivery',round(40/(time.monotonic()-start),2),'Hz')
            r.close();c.close()
            client.snapshot=lambda stamp:dict(p,_sample_time=time.monotonic()-2)
            assert post(0,origin)!=200
            client.snapshot=lambda stamp:dict(p,_sample_time=time.monotonic(),controls=True,allowed=[0,1,9])
        finally:link.close()
    stub.stop()
    client.trigger.assert_called_once_with(0,'A')

if __name__=='__main__':
    with TemporaryDirectory() as tmp:check(Path(tmp))
    print('Vector 3.8 tests passed')
