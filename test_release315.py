"""New-profile defaults, guided setup, multi-client caching and package boundaries."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import threading
import json
from http.client import HTTPConnection
import host39,storage,link38,local_art
from bridge import Client,serve,shutdown

def setup(root):
    h=host39.Host(False,root)
    h.save(web=False,commands=False)
    assert h.config['setup315']=='new'
    server=serve(Client('',False),True)
    h.attach(server)
    try:
        def send(state,token=server.key):
            c=HTTPConnection(server.host,timeout=2)
            try:
                headers={'Origin':'http://'+server.host,'X-Vector':token,'Content-Type':'application/json'}
                c.request('POST','/launcher',json.dumps(dict(op='setup',state=state)),headers)
                r=c.getresponse()
                r.read()
                return r.status
            finally:c.close()
        assert send('done','wrong')==403
        assert send('bad')==400
        assert send('later')==200 and host39.Host(False,root).config['setup315']=='later'
        assert send('done')==200
        saved=storage.read(h.path)
        assert saved==dict(commands=False,web=False,setup315='done')
        assert host39.Host(False,root).config==saved
        assert not h.q.qsize() and not server.client.controls
        storage.write(h.path,dict(screens=['B'],commands=True))
        old=host39.Host(False,root)
        assert old.config['setup315']=='done' and old.names==['B'] and old.config['commands']
    finally:shutdown(server)

def caching():
    def instance():return SimpleNamespace(frame_lock=threading.Lock(),cached=None,built=0)
    a,b=instance(),instance()
    with patch.object(link38,'frame',side_effect=[b'1',b'2',b'3']),patch.object(link38.time,'perf_counter',side_effect=[0,.001,.006,.05]):
        assert link38.shared_frame(a)==link38.shared_frame(a)==b'1'
        assert link38.shared_frame(b)==b'2' and link38.shared_frame(a)==b'3'

def assets(root):
    local_art.logo.cache_clear()
    with patch.object(storage,'DATA',root),patch.object(storage,'ROOT',root),patch.object(storage,'INSTALLED',False):
        (root/'logos').mkdir()
        (root/'logos/RSI.svg').write_text('<svg/>')
        assert local_art.logo('RSI.svg') is None
        assert local_art.logo('../launch.json') is None
    local_art.logo.cache_clear()

if __name__=='__main__':
    with TemporaryDirectory() as d:
        setup(Path(d));assets(Path(d))
    caching()
    files=set(Path('release-files.txt').read_text().splitlines())
    assert {'setup315.js','local_art.py','BEFORE-INSTALL.txt','RELEASE-REVIEW.md','TROUBLESHOOTING.md','DEPENDENCIES.md'}<=files
    assert not any(f.startswith('logos/') or f.endswith(('.dpapi','.sqlite','.log','.tmp')) for f in files)
    print('First-run setup, permissions, upgrade defaults, frame reuse and packaging passed')
