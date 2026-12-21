"""Offline checks for migration, isolation, privacy and shutdown."""
import json
import socket
import sqlite3
import threading
import time
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import storage
from runtime_events import Events
from bridge import serve, shutdown, Client
from replay import Replay, start

def rejects(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError('Unexpected success')

def settings(root):
    p = root / 'options.json'
    storage.write(p, {'distance': 400})
    with patch.object(Path, 'replace', side_effect=OSError):
        rejects(OSError, storage.write, p, {'distance': 1})
    rejects(ValueError, storage.write, p, {'distance': float('nan')})
    assert storage.read(p) == {'distance': 400} and not list(root.glob('*.tmp'))

def migrations(root):
    p = root / 'flights.sqlite'
    db = sqlite3.connect(p)
    db.executescript("""
        CREATE TABLE flights(id INTEGER PRIMARY KEY AUTOINCREMENT,start INTEGER,name TEXT);
        CREATE TABLE samples(f INTEGER,t REAL,payload TEXT);
        INSERT INTO flights VALUES (1,42,'Asgard');
        INSERT INTO samples VALUES (1,1.5,'{}');
    """)
    db.close()
    for _ in range(2):
        db = storage.open_recorder(p)
        assert db.execute('PRAGMA user_version').fetchone()==(2,)
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        assert db.execute('SELECT name,t,payload FROM flights JOIN samples ON id=f').fetchall()==[('Asgard',1.5,'{}')]
        db.close()
    db = sqlite3.connect(p)
    db.execute('PRAGMA user_version=100')
    db.close()
    rejects(sqlite3.DatabaseError, storage.open_recorder, p)
    db = sqlite3.connect(p)
    assert db.execute('PRAGMA user_version').fetchone()==(100,)
    db.close()
    p = root / 'broken.sqlite'
    db = sqlite3.connect(p)
    db.execute('CREATE TABLE samples(other TEXT)')
    db.close()
    rejects(sqlite3.DatabaseError, storage.open_recorder, p)
    db = sqlite3.connect(p)
    assert db.execute('PRAGMA user_version').fetchone()==(0,)
    assert db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()==[('samples',)]
    db.close()

def events(root):
    bus = Events(root)
    seen = []
    def bad(item):
        raise RuntimeError('private-example')
    bus.subscribe(bad)
    bus.subscribe(seen.append)
    rejects(ValueError, bus.emit, 'Atlas', 'private-example')
    bus.emit('Atlas','Fault')
    bus.emit('Atlas','Fault')
    bus.emit('Atlas','Recovered')
    bus.close()
    assert [item.state for item in seen]==['Fault','Recovered']
    assert bus.snapshot()['failures']==2 and not bus.worker.is_alive()
    log = (root/'Logs/vector.log').read_text()
    assert 'private-example' not in log and 'Atlas Recovered' in log

def get(host, key):
    c = HTTPConnection(host,timeout=3)
    try:
        c.request('GET','/health',headers={'X-Vector':key,'X-Vector-Deck':'1'})
        r = c.getresponse()
        return r.status,r.read()
    finally:
        c.close()

def integration(root):
    mock,addr = start(Replay())
    client = Client('fixture',True,addr)
    try:
        with patch.object(storage,'DATA',root):
            srv = serve(client,True)
            try:
                svc = srv.services
                svc.start_telemetry()
                rejects(RuntimeError, svc.start_telemetry)
                deadline = time.monotonic()+5
                while not client.session and time.monotonic()<deadline:
                    time.sleep(.05)
                assert get(srv.host,'')[0] != 200
                status,body = get(srv.host,srv.key)
                assert status==200 and json.loads(body)['services']['Game telemetry']=='Connected'
                assert b'fixture' not in body and srv.key.encode() not in body
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1',0))
                    port = sock.getsockname()[1]
                srv.link.action(dict(op='start',ip='127.0.0.1',port=port))
                assert get(srv.link.s.host,srv.key)[0]!=200
            finally:
                shutdown(srv)
                srv.services.close()
            for t in (svc.telemetry,svc.events.worker,srv.cockpit.worker,srv.orion.worker):
                assert not t.is_alive()
    finally:
        mock.stop(0).wait(2)
    client = Client('fixture',True,addr)
    thread = threading.Thread(target=client.run,daemon=True)
    thread.start()
    time.sleep(.15)
    client.close()
    thread.join(2)
    assert not thread.is_alive()

if __name__=='__main__':
    with TemporaryDirectory() as d:
        for check in (settings,migrations,events,integration):
            check(Path(d))
            print(check.__name__,'OK')
