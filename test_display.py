"""Regression checks for the 3.0 upgrade, independent screen presets and field bounds."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import json
from flight import BASE,Profiles,valid_profile,layout
from bridge import validate

def check():
    with TemporaryDirectory() as root:
        old=deepcopy(BASE)
        for k in ('widgets','dim','motion','aux'):del old[k]
        old.update(theme='Drake',layouts=[[6,16,7] for i in range(8)])
        old['cfg']['stick']=37
        root=Path(root)
        (root/'profiles.json').write_text(json.dumps({'Ship':dict(prefs=old,air=[40.,50.])}))
        p=Profiles(root);p.switch('Ship')
        for k in old:assert p.prefs[k]==old[k]
        assert p.samples['air']==[40,50] and not p.prefs['dim']
        widgets=deepcopy(p.prefs['widgets']);widgets[0]=[29,28,27,26,25,24]
        a=[[18,0,7] for i in range(8)]
        b=[[19,20,18] for i in range(8)]
        p.save('Ship',dict(layouts=a,widgets=widgets,dim=True,motion=False))
        p.save('Ship',dict(aux=b))
        p=Profiles(root);p.switch('Ship')
        assert p.prefs['layouts']==a and p.prefs['aux']==b and p.prefs['widgets']==widgets
        assert p.prefs['dim'] and not p.prefs['motion']
        assert validate(a) and layout(b)
        a[0][0]=25
        p.save('Ship',dict(layouts=a))
        reloaded=Profiles(root);reloaded.switch('Ship')
        assert reloaded.prefs['layouts'][0][0]==25
        for bad in (26,-1,True,'1'):
            broken=deepcopy(a);broken[0][0]=bad
            assert not validate(broken) and not layout(broken)
        for bad in (30,-1,None,True,'1'):
            broken=deepcopy(widgets);broken[0][1]=bad
            assert not valid_profile(dict(p.prefs,widgets=broken))
        p.switch('Ship B')
        assert p.prefs['aux'] is None and p.prefs['widgets']==BASE['widgets']
    print('3.0 migration, two independent preset banks, widget validation and persistence PASS')
if __name__=='__main__':check()
