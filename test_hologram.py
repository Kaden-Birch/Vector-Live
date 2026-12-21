"""No real controller, game or network connection required."""
import tempfile,time
from unittest.mock import Mock,patch
from pathlib import Path
import hologram
from hologram import Motion,filename,resolve
from bridge import decode
from replay import Replay

with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    with patch.object(hologram,'ROOT',root):
        (root/'models').mkdir()
        ship={'class_name':'RSI_Example_123'}
        assert filename(ship)=='RSI_Example_123.glb'
        assert resolve(ship) is None
        assert '/' not in filename(dict(class_name='../escape'))
        asset=root/'models'/filename(ship)
        asset.write_bytes(b'abc')
        assert resolve(ship)==asset
    m=Motion(False,root)
    p=Mock()
    j=Mock()
    p.joys=[j]
    j.get_guid.return_value='stick'
    j.get_numaxes.return_value=2
    j.get_name.return_value='Test Stick'
    j.get_axis.side_effect=[.07,.77]
    m.scan=time.monotonic()+60
    m.poll(p,time.monotonic())
    data=m.view()
    assert data['available']['stick-0-1'][1]==.77
    m.save({**m.cfg,'axes':dict(roll=dict(id='stick-0-0',center=.05,invert=False,dead=6),pitch=dict(id='stick-0-1',center=0,invert=True,dead=6))})
    assert m.view()['live']['roll']==0
    assert -.8<m.view()['live']['pitch']<-.7
    assert Motion(False,root).cfg==m.cfg and not Motion(True,root).cfg['axes']
    p.pump.side_effect=OSError()
    m.poll(p,time.monotonic())
    assert m.view()['live']=={}
    for d in [dict(style='bad'),dict(motion=200),dict(axes={'pitch':{'id':'test'}})]:
        try:m.save({**m.cfg,**d})
        except ValueError:pass
        else:raise AssertionError(d)
    r=Replay()
    for i,n in enumerate([4,2,1]):
        r.phase=21+i
        assert len(decode(r.frame(),{})['ship']['shields']['faces'])==n
print('Model selection, axis calibration, dead zone, disconnect, persistence, validation and shield layouts PASS')
