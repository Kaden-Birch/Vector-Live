from tempfile import TemporaryDirectory
from pathlib import Path
from copy import deepcopy
from handling import History
from flight import Profiles, BASE, valid_studio
import json
def test():
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        old=deepcopy(BASE)
        del old['studio']
        old['theme']='Drake'
        (root/'profiles.json').write_text(json.dumps({'Ship':{'prefs':old,'air':[20,24]}}))
        p=Profiles(root)
        p.switch('Ship')
        assert p.prefs['theme']=='Drake'
        s=dict(bars=[[2,3,4,1]]*4,order=[3,2,4,1],widths=[[[24,28,48]]*8]*4,
               tablets=[[[21,22,24]]*8]*2,delays=[0,650,0,0,300],km=400,seconds=5,reserve=15)
        assert valid_studio(s)
        for bad in [dict(widths=[[[40,40,40]]*8]*4),dict(delays=[0,-1,0,0,0]),dict(order=[2,2,3,4]),dict(reserve=101),dict(km=float('nan')),dict(bars=[[0,9,10,12]]*4)]:
            assert not valid_studio({**s,**bad})
        p.save('Ship',dict(studio=s))
        p.touchdown('Ship',93);p.touchdown('Ship',97)
        p.record('air','burn',.35)
        h=History(True)
        h.db['Anvil / Ship']=dict(enabled=True,pitch=[['route',10]]*3,slow=[])
        p=Profiles(root);p.switch('Ship')
        assert p.prefs['studio']==s
        r=p.comparison(h)[0]
        assert r['score']==95 and r['pitch']==10 and r['air']['burn']==.35 and r['air']['brake']==22
if __name__=='__main__':test()
