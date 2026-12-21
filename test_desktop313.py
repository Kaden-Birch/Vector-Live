from pathlib import Path
import sqlite3,tempfile
from types import SimpleNamespace
import storage
from desktop_boot import import_previous
from host39 import Host

def check(root):
    old=root/'old'
    old.mkdir()
    new=root/'profile'/'Data'
    for name in ['Start.cmd','telemetry.pb','telemetry.dpapi','junk.exe','user.py']:
        (old/name).write_bytes(b'fixture')
    storage.write(old/'launch.json',dict(screens=['screen2'],web=False))
    storage.write(old/'options.json',dict(wallet=True))
    storage.write(old/'atlas-notes.json',['abc'])
    (old/'models').mkdir()
    (old/'models'/'vehicle.glb').write_bytes(b'glb')
    (old/'profiles.json').write_text('bad json')
    try:import_previous(old,new)
    except ValueError:pass
    else:assert False
    assert not new.exists()
    (old/'profiles.json').unlink()
    db=storage.open_recorder(old/'flights.sqlite')
    db.execute("INSERT INTO flights VALUES(3,45,'Asgard')")
    import_previous(old,new)
    db.close()
    assert (new/'telemetry.dpapi').read_bytes()==b'fixture'
    assert (new/'models/vehicle.glb').read_bytes()==b'glb'
    assert storage.load(new/'atlas-notes.json')==['abc']
    assert not (new/'junk.exe').exists() and not (new/'user.py').exists()
    db=storage.open_recorder(new/'flights.sqlite')
    assert db.execute('SELECT name FROM flights').fetchone()==('Asgard',)
    db.close()
    (new/'telemetry.dpapi').unlink()
    host=Host(False,new)
    host.attach(SimpleNamespace(client=SimpleNamespace(controls=False),link=SimpleNamespace(s=None)))
    assert not host.request({'op':'status'})['restoreDisplays']
    host.request({'op':'startup','enabled':True})
    assert storage.read(new/'launch.json')['restoreDisplays']
    assert 'restoreDisplays' not in storage.read(old/'launch.json')
    try:import_previous(old,new)
    except ValueError:pass
    else:assert False

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:check(Path(d))
    print('Profile separation, import, SQLite WAL, display startup and overwrite protection passed')
