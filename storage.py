"""Configuration and flight database infrastructure shared by desktop and services."""
import json
import os
import sqlite3
import tempfile
from pathlib import Path
from threading import RLock

ROOT = Path(__file__).resolve().parent
INSTALLED = os.name == 'nt' and (ROOT/'runtime/python312._pth').is_file()
DATA = Path(os.environ['LOCALAPPDATA'])/'Vector Live'/'Data' if INSTALLED else ROOT
BACKUP_FILES = ('profiles.json','options.json','motion.json','microphone.json',
                'monitors.json','grips.json','layouts.json','haptics.json','ship-handling.json')
_lock = RLock()
_events = None

def set_events(events):
    global _events
    with _lock:
        _events = events

def notify(component, state):
    bus = _events
    if bus is not None:
        bus.emit(component, state)

def load(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf8'))
    except FileNotFoundError:
        raise
    except (ValueError, OSError):
        notify('Settings', 'Fault')
        raise

def read(path):
    try:
        data = load(path)
        if isinstance(data,dict):
            return data
        notify('Settings', 'Rejected')
    except (OSError,ValueError):
        pass
    return {}

def write(path, value):
    # Use a unique temporary on the destination volume, so a failed replace
    # never truncates the previous settings and concurrent saves cannot collide.
    path = Path(path)
    tmp = None
    with _lock:
        try:
            payload = json.dumps(value, allow_nan=False, ensure_ascii=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.'+path.name+'-',
                                             suffix='.tmp', mode='w', encoding='utf8',
                                             delete=False) as out:
                tmp = Path(out.name)
                out.write(payload)
                out.flush()
                os.fsync(out.fileno())
            tmp.replace(path)
        except (OSError, TypeError, ValueError):
            notify('Settings', 'Fault')
            raise
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        notify('Settings', 'Updated')

def _flight_v1(db):
    db.execute('CREATE TABLE IF NOT EXISTS flights(id INTEGER PRIMARY KEY AUTOINCREMENT, start INTEGER, name TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS samples(f INTEGER, t REAL, payload TEXT)')
    db.execute('CREATE INDEX IF NOT EXISTS lookup ON samples(f,t)')
    db.execute('SELECT id, start, name FROM flights LIMIT 0')
    db.execute('SELECT f, t, payload FROM samples LIMIT 0')

def _flight_v2(db):
    db.execute('CREATE INDEX IF NOT EXISTS flight_by_model ON flights(name, start DESC)')

FLIGHT_MIGRATIONS = (_flight_v1, _flight_v2)

def open_recorder(path):
    db = sqlite3.connect(path, timeout=1, check_same_thread=False, isolation_level=None)
    try:
        db.execute('BEGIN IMMEDIATE')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if not 0 <= version <= len(FLIGHT_MIGRATIONS):
            raise sqlite3.DatabaseError('Unsupported flight log version')
        for index, upgrade in enumerate(FLIGHT_MIGRATIONS[version:], version+1):
            upgrade(db)
            db.execute(f'PRAGMA user_version={index}')
        db.commit()
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('PRAGMA synchronous=NORMAL')
        if version < len(FLIGHT_MIGRATIONS):
            notify('Database','Migrated')
        return db
    except BaseException:
        db.rollback()
        db.close()
        notify('Database','Fault')
        raise
