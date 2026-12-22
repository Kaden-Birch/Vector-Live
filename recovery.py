"""Installed-profile transitions, called while the desktop launcher owns its mutex."""
from contextlib import closing
import hashlib
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import tempfile
import uuid

import app_version as version
import storage

VOLATILE = {'desktop.running', 'Updates'}
LEGACY = ('3.15.0','3.14.0','3.13.0')


def regular(path):
    attrs = path.lstat()
    if (getattr(attrs, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(attrs.st_mode) or stat.S_ISREG(attrs.st_mode))):
        raise ValueError('Unsupported profile entry')


def inventory(root):
    """No links, junctions, absolute paths or symlink traversal in a restore."""
    result = {}
    def walk(folder):
        regular(folder)
        for p in folder.iterdir():
            if folder == root and p.name in VOLATILE:
                continue
            regular(p)
            if p.is_dir():
                walk(p)
            else:
                with p.open('rb') as stream:
                    result[p.relative_to(root).as_posix()] = hashlib.file_digest(stream,'sha256').hexdigest()
    walk(root)
    return result


def copy_checked(source, dest, expected):
    if inventory(source) != expected:
        raise ValueError('Profile integrity check failed')
    def ignore(folder, names):
        return VOLATILE if Path(folder) == source else set()
    shutil.copytree(source,dest,ignore=ignore,symlinks=True)
    if inventory(dest) != expected:
        raise ValueError('Profile copy changed')


def validate_profile(data):
    for name in (*storage.BACKUP_FILES,'launch.json','atlas-notes.json','atlas-pins.json'):
        path = data/name
        expected = list if name in ('layouts.json','atlas-notes.json','atlas-pins.json') else dict
        if path.exists() and not isinstance(storage.load(path),expected):
            raise ValueError('Invalid settings')
    for name in ('flights.sqlite','replay-log.sqlite'):
        path = data/name
        if path.is_file():
            with closing(storage.open_recorder(path)) as db:
                if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                    raise ValueError('Invalid recording database')


class RunEntries:
    def __init__(self):
        import winreg
        self.reg = winreg

    def get(self, name):
        from integration314 import RUN
        try:
            with self.reg.OpenKey(self.reg.HKEY_CURRENT_USER,RUN) as key:
                return self.reg.QueryValueEx(key,name)[0]
        except FileNotFoundError:
            return None

    def set(self,name,value):
        from integration314 import RUN
        with self.reg.CreateKey(self.reg.HKEY_CURRENT_USER,RUN) as key:
            if value is None:
                self.reg.DeleteValue(key,name)
            else:
                self.reg.SetValueEx(key,name,0,self.reg.REG_SZ,value)


def move_startup(entries, programs, old, new):
    """Move only an exact Vector command, preserving unrelated or customized entries."""
    if not old or not new or old == new:
        return
    src,dst = version.startup_entry(old),version.startup_entry(new)
    exe = programs/new/'VectorLive.exe'
    if not exe.is_file():
        return
    previous = entries.get(src)
    for flag in ('--tray','--game'):
        if previous != f'"{programs/old/"VectorLive.exe"}" {flag}':
            continue
        command = f'"{exe}" {flag}'
        if entries.get(dst) not in (None,command):
            return
        entries.set(dst,command)
        if entries.get(dst) != command:
            raise OSError('Failed to verify sign-in entry')
        if entries.get(src) == previous:
            entries.set(src,None)
        return


class Profiles:
    def __init__(self, data, programs, build, entries):
        version.rank(build)
        self.data,self.programs,self.build,self.entries = data,programs,build,entries
        self.root = data.parent/'Recovery'
        self.state = self.root/'state.json'

    def read(self):
        if self.root.exists():
            regular(self.root)
        if not self.state.exists():
            return {}
        regular(self.state)
        state = storage.load(self.state)
        if state.get('schema') != 1:
            raise ValueError('Unknown recovery state')
        for name in ('active','trial','source'):
            if state.get(name):
                version.rank(state[name])
        for name in ('point','restore'):
            if state.get(name) and not re.fullmatch('[0-9a-f]{32}',state[name]):
                raise ValueError('Invalid recovery reference')
        return state

    def save(self, **state):
        self.root.mkdir(exist_ok=True)
        regular(self.root)
        storage.write(self.state,dict(state,schema=1))

    def snapshot(self, previous):
        self.root.mkdir(exist_ok=True)
        regular(self.root)
        point = uuid.uuid4().hex
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            stage = Path(tmp)/'snapshot'
            stage.mkdir()
            files = inventory(self.data)
            copy_checked(self.data,stage/'Data',files)
            storage.write(stage/'index.json',dict(previous=previous,files=files))
            stage.rename(self.root/point)
        return point

    def begin(self, existed):
        state = self.read()
        if state.get('trial') or state.get('restore'):
            raise RuntimeError('Resolve interrupted upgrade before starting')
        old = state.get('active')
        if old == self.build:
            return False
        if old and version.rank(old)>version.rank(self.build):
            raise RuntimeError('Recover the previous profile before opening an older build')
        if not existed:
            self.save(active=self.build)
            return False
        if not old:
            old = next((v for v in LEGACY if version.rank(v)<version.rank(self.build)
                        and (self.programs/v/'VectorLive.exe').is_file()),None)
        point = self.snapshot(old)
        self.save(active=old,trial=self.build,point=point)
        validate_profile(self.data)
        # Show the migrated preference from the first frame. Pending recovery
        # moves it back if initialization fails before the health checkpoint.
        move_startup(self.entries,self.programs,old,self.build)
        return True

    def commit(self):
        state = self.read()
        if state.get('trial') == self.build and not state.get('restore'):
            self.save(active=self.build,point=state['point'])

    def previous(self):
        state = self.read()
        if not state.get('point'):
            return None
        folder = self.root/state['point']
        regular(folder)
        regular(folder/'index.json')
        previous = storage.load(folder/'index.json')['previous']
        if previous is not None:
            version.rank(previous)
        return previous

    def restore(self):
        state = self.read()
        if state.get('restore'):
            return self.resume()
        if not state.get('point'):
            raise ValueError('No restore point')
        previous = self.previous()
        if previous:
            version.rank(previous)
            if not state.get('trial') and not (self.programs/previous/'VectorLive.exe').is_file():
                raise FileNotFoundError('Previous installation unavailable')
        point = self.root/state['point']
        work = uuid.uuid4().hex
        folder = self.root/work
        folder.mkdir()
        candidate = folder/'ready'
        copy_checked(point/'Data',candidate,storage.load(point/'index.json')['files'])
        # Do not roll back accepted release counters or revive a revoked credential.
        # The account-level Atlas key stays outside Data throughout.
        for name in ('updates.json','telemetry.dpapi'):
            current = self.data/name
            if current.exists():
                regular(current)
                shutil.copyfile(current,candidate/name)
            elif name=='telemetry.dpapi':
                (candidate/name).unlink(missing_ok=True)
        storage.write(folder/'verified.json',inventory(candidate))
        self.save(active=previous,source=state.get('trial') or state.get('active'),
                  point=state['point'],restore=work)
        return self.resume()

    def resume(self):
        """Resume either side of the two directory renames without overwriting data."""
        state = self.read()
        folder = self.root/state['restore']
        regular(folder)
        candidate,retained = folder/'ready',folder/'retained'
        if candidate.exists():
            regular(candidate)
            regular(folder/'verified.json')
            if inventory(candidate) != storage.load(folder/'verified.json'):
                raise ValueError('Recovery staging changed')
            if self.data.exists():
                if retained.exists():
                    raise RuntimeError('Unexpected profile during recovery')
                regular(self.data)
                self.data.rename(retained)
            if not retained.exists():
                raise RuntimeError('Missing retained profile')
            candidate.rename(self.data)
        regular(self.data)
        regular(retained)
        if not self.data.is_dir() or not retained.is_dir():
            raise RuntimeError('Incomplete restore')
        previous = state['active']
        move_startup(self.entries,self.programs,state.get('source'),previous)
        # Older installed launchers also understand this interrupted-session flag.
        (self.data/'desktop.running').write_text('restored','ascii')
        self.save(active=previous)
        return previous


def profiles():
    if not storage.INSTALLED:
        raise RuntimeError('Installed builds only')
    return Profiles(storage.DATA,storage.ROOT.parent,version.BUILD_ID,RunEntries())
