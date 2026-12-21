"""Host lifecycle, credential handoff and network isolation with simulated storage."""
import json,socket,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch
from http.client import HTTPConnection
from host39 import Host
from link38 import Link
from bridge import Client

def check(root):
    h=Host(False,root)
    h.save(web=False)
    server=NS(client=Client('',False))
    server.link=Link(server)
    h.attach(server)
    h.screens=[dict(name='Left'),dict(name='Right')]
    assert not h.request(dict(op='status'))['running']
    h.request(dict(op='launch',screens=['Right','Left']))
    assert h.q.get_nowait()==('launch',['Right','Left'])
    for selection in ([],['Left','Left'],['Unknown']):
        try:h.request(dict(op='launch',screens=selection))
        except ValueError:continue
        raise AssertionError('Unexpected screen')
    token='test-only-passphrase'
    response=h.request(dict(op='connection',value=token,commands=True))
    assert token not in json.dumps(response)+h.path.read_text()
    assert server.client.controls and server.client.md
    h.request(dict(op='connection',value='',commands=False))
    assert not server.client.controls and server.client.md
    plan=dict(km=520,cruise=5000,final=100,up=25,down=30,braking=10)
    h.request(dict(op='director',plan=plan))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    try:
        h.network(dict(op='start',ip='127.0.0.1',port=port,controls=False,atlas=False))
        for path in ['/','/center','/launcher','/state','/atlas-key','/telemetry.dpapi','/launch.json']:
            c=HTTPConnection('127.0.0.1',port,timeout=2)
            c.request('GET',path,headers={'X-Vector-Deck':'1'})
            r=c.getresponse();data=r.read();c.close()
            assert token.encode() not in data
            if path=='/':assert b'data-deck="live"' in data and b'Flight deck' in data
            else:assert r.status in (403,404)
    finally:server.link.close()
    h=Host(False,root)
    assert h.names==['Right','Left'] and h.phrase==token and h.config['director']==plan
    try:
        h.attach(server)
        assert server.link.s.server_port==port and not server.link.s.atlas
        h.network(dict(op='stop'))
        h.request(dict(op='connection',clear=True))
        assert not server.client.md and not h.secretfile.exists()
        assert not Host(False,root).config['web']
    finally:server.link.close()
if __name__=='__main__':
    crypto=NS(CryptProtectData=lambda b,*_:b[::-1],CryptUnprotectData=lambda b,*_:(None,b[::-1]))
    with TemporaryDirectory() as folder,patch.dict(sys.modules,win32crypt=crypto):check(Path(folder))
    print('Host lifecycle passed')
