"""Windows integration policies run with simulated OS services and synthetic devices."""
import sys,time,json,threading
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch,MagicMock
import storage
import integration314 as win
from bridge import Client,serve,shutdown
from host39 import Host

from test_orion import Fake,devices,sample
from orion import Orion,STICK,THROTTLE
from http.client import HTTPConnection
import socket

def monitor():
    def display(serial):
        return NS(serialNumber=lambda:serial,model=lambda:'model',manufacturer=lambda:'make')
    ids=win.screen_ids({'A':display('111'),'B':display('222'),'C':display('')})
    assert ids['A'] and ids['B'] and not ids['C']
    assert win.resolve(['A','B'],[ids['A'],ids['B']],{'Y':ids['A'],'X':ids['B']})==['Y','X']
    assert not win.resolve(['A'],[ids['A']],{'A':ids['B']})
    assert win.resolve(['C'],[''],ids)==['C']
    assert not win.resolve(['A','B'],[],{'A':''})
    g=win.GameState()
    assert g.observe(True,0) is None and g.observe(True,1)=='launch'
    assert not g.observe(False,2) and not g.observe(None,13) and g.running
    assert not g.observe(False,14) and not g.observe(True,20)
    assert not g.observe(False,21) and g.observe(False,29)=='stop'
    assert not g.observe(False,38)
    assert not g.observe(True,40) and g.observe(True,42)=='launch'

def startup():
    reg=MagicMock()
    with patch.object(storage,'INSTALLED',True),patch.dict(sys.modules,winreg=reg):
        win.set_startup('game')
        value=reg.SetValueEx.call_args.args[-1]
        assert value.startswith('"') and value.endswith('VectorLive.exe" --game')
        reg.QueryValueEx.return_value=(value,1)
        assert win.startup_mode()=='game'
        win.set_startup('off')
        reg.DeleteValue.assert_called_once()
        try:win.set_startup('invalid')
        except ValueError:pass
        else:raise AssertionError()
    c=Client('',False)
    perf=win.Performance()
    c.session=True;c.last=time.monotonic()
    c.frames.extend(c.last-(39-i)*.05 for i in range(40))
    assert perf.snapshot(c)['hz']==20
    c.configure('',False)
    assert perf.snapshot(c)['hz']==0

def motors():
    with patch('hid.enumerate',return_value=devices),patch('hid.device',Fake):
        client=NS(last=time.monotonic(),packet=sample(100,True,7),lock=threading.Lock())
        o=Orion(client)
        try:
            with o.lock:
                opts=dict(stick=True,throttle=True)
                o.request(dict(op='remember',auto=True,**opts))
                o.request(dict(op='enable',**opts))
                assert not o.paused
                before=o.hw.copy()
                o.request(dict(op='scan'))
                assert o.hw==before and STICK in o.hw and THROTTLE in o.hw
                o.close('Disconnected')
                o.retryAt=0
                o.tick(time.monotonic())
                assert STICK in o.hw and THROTTLE in o.hw
                o.request(dict(op='stop'))
                o.retryAt=0
                o.tick(time.monotonic())
                assert not o.hw and o.paused
        finally:o.shutdown()

def status(host,key):
    conn=HTTPConnection(host,timeout=3)
    try:
        conn.request('GET','/support-report',headers={'X-Vector':key,'X-Vector-Deck':'1'})
        r=conn.getresponse()
        return r.status,r.read()
    finally:conn.close()

def reports(root):
    h=Host(True,root)
    h.save(web=False)
    s=serve(Client('private-token',False),True)
    try:
        h.attach(s)
        h.screens=[dict(name='private-monitor')]
        s.cockpit.caption='private-caption'
        s.cockpit.input.choice=['host','private-mic',1]
        code,body=status(s.host,s.key)
        assert code==200 and b'private' not in body and s.key.encode() not in body
        assert json.loads(body)['devices']['displays']==1
        assert status(s.host,'')[0]!=200
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        s.link.action(dict(op='start',ip='127.0.0.1',port=port))
        assert status(s.link.s.host,s.key)[0]!=200
    finally:shutdown(s)

if __name__=='__main__':
    monitor();startup();motors()
    with TemporaryDirectory() as directory:reports(Path(directory))
    print('Display identity, game detection, startup, telemetry timing, USB retry and private export passed')
