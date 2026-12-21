"""Synthetic flight and motor checks. No game, API key or hardware required."""
import json,copy
from pathlib import Path
from tempfile import TemporaryDirectory
from test_orion import sample
from flight import Profiles,Effects,FX,RANK,BASE,ZERO,valid_profile,mass_for
from prediction import Computer

def run(root):
    old=copy.deepcopy(BASE)
    old.pop('advisory')
    cfg=old['cfg'];cfg.update(stick=54,feel=3)
    for k in ('master','duck'):cfg.pop(k)
    for k in ('Missile','Idle','VTOL'):cfg['fx'].pop(k)
    old['layouts']=[[6,0,7] for _ in range(8)]
    (root/'profiles.json').write_text(json.dumps({'A':dict(prefs=old,air=[40,60])}))
    pr=Profiles(root);pr.switch('A')
    assert valid_profile(pr.prefs) and pr.prefs['cfg']['stick']==54 and pr.prefs['layouts']==old['layouts']
    assert pr.prefs['cfg']['master']==100 and pr.prefs['cfg']['feel']==3
    pr.prefs['advisory']['speech']=True
    fx=Effects();c=Computer()
    p=sample(100);s=p['ship'];s.update(class_name='A',health=.9,shields=dict(level=1,faces=[1,1]),power=dict(shield_generators=True,engines=True))
    x=s['flight']['instruments'];st=s['flight']['state']
    def tick(i):
        p['seq']=i;t=1+i/20
        fx.sample(p,t,pr);c.sample(p,t,pr,fx)
        return c.view(t)
    cues=[]
    for i in range(41):
        x.update(vertical_speed_indicator=-20,radar_altitude=100-i)
        s['shields'].update(level=1-i*.01,faces=[1,1-i*.02])
        r=tick(i)
        if c.alert:cues.append(c.alert[2])
    f=r['flight']
    assert f['contact']==3 and f['margin'] is None and f['distance']==100 and f['stop']==2
    assert r['combat'] and r['worst']=='Rear' and r['critical']['name']=='Rear'
    assert abs(r['critical']['eta']-.5)<.01 and any("Rear" in text for text in cues)
    assert abs(r['losses'][0][0]-40)<.01
    for i in range(41,55):r=tick(i)
    assert not r['critical'] and r['shield']['eta'] is None
    for i in range(55,104):
        s['shields']['level']=.60+(i-54)*.005
        r=tick(i)
        if c.alert:cues.append(c.alert[2])
    assert abs(r['shield']['rate']-10)<.1 and r['shield']['eta']>0
    s['power']['shield_generators']=False;s['shields']['level']=0
    r=tick(104);assert not r['combat'] and r['shield']['eta'] is None and round(r['losses'][0][0])==40
    assert not c.view(6.6)
    s['shields'].pop('faces')
    for i in range(130,1390):
        x.update(hydrogen_fuel=.9-(i-130)/20000,radar_altitude=1400-i,vertical_speed_indicator=-20)
        for start in (150,220):
            if start<=i<start+20:x['vertical_speed_indicator']+=i-start
        r=tick(i)
        if c.alert:cues.append(c.alert[2])
    f=r['flight']
    assert f['vertical']==20 and f['margin']==.05 and f['contact']==.55
    assert abs(f['burn']-6)<.01 and f['minutes']>13
    assert r['span']==60 and not r['faces'] and r['losses']==[[0,0]]*3
    pr.switch('B');assert not pr.measured['air']['vertical']
    pr.switch('A');assert len(pr.measured['air']['burn'])==2
    assert len(pr.measured['air']['vertical'])==2
    p['flying']=False;assert tick(1390)=={}
    pr.forget('A');assert not pr.measured['air']['burn']
    assert set(FX)==set(RANK) and len(set(mass_for({},i) for i in range(1,7)))==6
    cfg=pr.prefs['cfg']
    p['flying']=True;st.update(vtol=1,is_landed=True);x.update(speed=0,vertical_speed_indicator=0)
    tick(1400);assert fx.render(71,cfg)==ZERO
    cfg['fx']['Idle'][1]=40;tick(1401);assert fx.render(71.05,cfg)[1]>0
    st.update(vtol=2,is_landed=False);tick(1402);fx.render(71.1,cfg)
    assert 'VTOL' in fx.active and 'Idle' not in fx.active
    s['annunciators']=dict(misl=5);tick(1403);fx.render(71.15,cfg)
    assert fx.leaders==['Missile','Missile']
    fx.events['Collapse']=(71.16,1);cfg.update(master=50,left=30,right=0)
    assert fx.render(71.16,cfg)==(69,38,0) and min(fx.dips)>.77
    fx.events.clear();fx.cont.clear();fx.sm.clear()
    fx.render(71.26,cfg);fx.render(71.36,cfg);assert max(fx.dips)<.1
    assert fx.render(72,cfg)==ZERO
    for k in FX:
        fx.events={k:(71.15,1)};fx.render(71.18,cfg)
    cfg['master']=0;assert fx.render(71.18,cfg)==ZERO
if __name__=='__main__':
    with TemporaryDirectory() as tmp:run(Path(tmp))
    print('Forecast, migration, mixer and fail-safe checks passed.')
