"""Exercise real directory transitions with fake installations and an in-memory Run key."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import app_version
from desktop_boot import before_start
import recovery
import storage


class Entries(dict):
    def set(self,name,value):
        if value is None:
            del self[name]
        else:
            self[name] = value


class Migration(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.data = self.home/'Data'
        self.data.mkdir()
        self.programs = self.home/'Programs'
        self.old,self.new = '3.15.0','3.16.0-beta.1'
        for v in (self.old,self.new,'3.16.0'):
            (self.programs/v).mkdir(parents=True)
            (self.programs/v/'VectorLive.exe').touch()
        self.run = Entries(VectorLive315=self.command(self.old))
        self.manager = recovery.Profiles(self.data,self.programs,self.new,self.run)
        storage.write(self.data/'launch.json',dict(screens=['A'],web=True,setup315='done'))
        storage.write(self.data/'atlas-notes.json',['before'])
        storage.write(self.data/'updates.json',dict(stable=[4,'old']))
        (self.home/'atlas.dpapi').write_bytes(b'external')
        (self.data/'telemetry.dpapi').write_bytes(b'credential')
        for name in ('models/ship.glb','voices/test.onnx','Logs/log','Backups/old','Updates/test.exe'):
            p = self.data/name
            p.parent.mkdir()
            p.write_bytes(b'fixture')

    def command(self,v,mode='game'):
        return '"'+str(self.programs/v/'VectorLive.exe')+'" --'+mode

    def test_roundtrip(self):
        m=self.manager
        before=recovery.inventory(self.data)
        self.assertTrue(m.begin(True))
        self.assertEqual(before,recovery.inventory(self.data))
        self.assertEqual(m.previous(),self.old)
        self.assertIn('VectorLive-'+self.new,self.run)
        m.commit()
        self.assertEqual(self.run,{'VectorLive-'+self.new:self.command(self.new)})
        self.assertFalse(m.begin(True))
        storage.write(self.data/'atlas-notes.json',['after'])
        storage.write(self.data/'updates.json',dict(stable=[6,'new']))
        (self.data/'telemetry.dpapi').unlink()
        self.assertEqual(m.restore(),self.old)
        self.assertEqual(self.run,dict(VectorLive315=self.command(self.old)))
        self.assertEqual(storage.load(self.data/'atlas-notes.json'),['before'])
        self.assertEqual(storage.load(self.data/'updates.json')['stable'][0],6)
        self.assertFalse((self.data/'telemetry.dpapi').exists())
        self.assertEqual((self.home/'atlas.dpapi').read_bytes(),b'external')
        self.assertFalse((self.data/'Updates').exists())
        self.assertEqual(storage.load(next(m.root.glob('*/retained/atlas-notes.json'))),['after'])
        for sub in ('models','voices','Backups','Logs'):
            self.assertTrue(any((self.data/sub).iterdir()))

    def test_interrupted_start(self):
        self.manager.begin(True)
        (self.data/'desktop.running').touch()
        (self.data/'launch.json').write_text('incomplete')
        with patch('desktop_boot.recovery_notice') as notice,self.assertRaises(SystemExit):
            before_start(self.manager,False)
        notice.assert_called_once_with(self.old)
        self.assertTrue(storage.load(self.data/'launch.json')['web'])
        self.assertEqual((self.data/'desktop.running').read_text(),'restored')

    def test_interrupted_swap(self):
        m=self.manager
        m.begin(True)
        m.commit()
        rename=Path.rename
        def interrupted(path,dest):
            if path.name=='ready':
                raise PermissionError()
            return rename(path,dest)
        with patch.object(Path,'rename',interrupted),self.assertRaises(PermissionError):
            m.restore()
        self.assertFalse(self.data.exists())
        self.assertEqual(m.resume(),self.old)
        self.assertTrue((self.data/'launch.json').exists())
        self.assertEqual(len(list(m.root.glob('*/retained'))),1)

    def test_crash_after_swap(self):
        m=self.manager
        m.begin(True)
        m.commit()
        with patch('recovery.move_startup',side_effect=OSError()),self.assertRaises(OSError):
            m.restore()
        self.assertTrue(self.data.exists())
        self.assertEqual(m.resume(),self.old)
        self.assertEqual(len(list(m.root.glob('*/retained'))),1)

    def test_malformed_settings(self):
        storage.write(self.data/'layouts.json',{'bad':1})
        with self.assertRaises(ValueError):
            self.manager.begin(True)
        self.assertTrue(self.manager.read()['point'])
        self.assertEqual(storage.load(self.data/'layouts.json'),{'bad':1})

    def test_missing_old_executable_does_not_redirect_startup(self):
        self.manager.begin(True)
        self.manager.commit()
        (self.programs/self.old/'VectorLive.exe').unlink()
        with self.assertRaises(FileNotFoundError):
            self.manager.restore()
        self.assertEqual(self.manager.read()['active'],self.new)
        self.assertNotIn('VectorLive315',self.run)

    def test_tampering_stops_restore(self):
        m=self.manager
        m.begin(True)
        m.commit()
        (m.root/m.read()['point']/'Data/launch.json').write_text('{}')
        before=recovery.inventory(self.data)
        with self.assertRaises(ValueError):m.restore()
        self.assertEqual(before,recovery.inventory(self.data))

    def test_copy_error_preserves_profile(self):
        before=recovery.inventory(self.data)
        with patch('recovery.shutil.copytree',side_effect=OSError('full')),self.assertRaises(OSError):
            self.manager.begin(True)
        self.assertEqual(before,recovery.inventory(self.data))
        self.assertFalse(self.manager.state.exists())

    def test_db_migration_and_rollback(self):
        p=self.data/'flights.sqlite'
        db=sqlite3.connect(p)
        db.executescript('CREATE TABLE flights(id INTEGER PRIMARY KEY,start INTEGER,name TEXT);'
                         'CREATE TABLE samples(f INTEGER,t REAL,payload TEXT);'
                         "INSERT INTO flights VALUES(1,100,'ship');PRAGMA user_version=1;")
        db.close()
        self.manager.begin(True)
        db=sqlite3.connect(p)
        self.assertEqual(db.execute('PRAGMA user_version').fetchone(),(2,))
        db.execute("INSERT INTO flights VALUES(2,200,'ship2')")
        db.commit()
        db.close()
        self.manager.restore()
        db=sqlite3.connect(p)
        self.assertEqual(db.execute('PRAGMA user_version').fetchone(),(1,))
        self.assertEqual(db.execute('SELECT name FROM flights').fetchall(),[('ship',)])
        db.close()
        saved=sqlite3.connect(next(self.manager.root.glob('*/retained/flights.sqlite')))
        self.assertEqual(saved.execute('SELECT count(*) FROM flights').fetchone(),(2,))
        saved.close()

    def test_future_schema(self):
        db=sqlite3.connect(self.data/'flights.sqlite')
        db.execute('PRAGMA user_version=999')
        db.close()
        with self.assertRaises(sqlite3.DatabaseError):
            self.manager.begin(True)
        self.assertEqual(self.manager.read()['trial'],self.new)
        self.manager.restore()
        self.assertTrue((self.data/'flights.sqlite').exists())

    def test_custom_or_conflicting_entries(self):
        for commands in (dict(VectorLive315='custom'),dict(VectorLive315=self.command(self.old),
                         **{'VectorLive-'+self.new:'keep'}),{}):
            entries=Entries(commands)
            recovery.move_startup(entries,self.programs,self.old,self.new)
            self.assertEqual(commands,entries)

    def test_failed_signin_write(self):
        with patch.object(self.run,'set'),self.assertRaises(OSError):
            self.manager.begin(True)
        self.assertIn('VectorLive315',self.run)
        self.manager.restore()
        self.assertIn('VectorLive315',self.run)

    def test_beta_to_stable(self):
        self.run['VectorLive315']=self.command(self.old,'tray')
        self.manager.begin(True)
        self.manager.commit()
        stable=recovery.Profiles(self.data,self.programs,'3.16.0',self.run)
        stable.begin(True)
        stable.commit()
        self.assertEqual(self.run,{'VectorLive-3.16.0':self.command('3.16.0','tray')})
        with self.assertRaises(RuntimeError):self.manager.begin(True)
        self.assertEqual(stable.restore(),self.new)
        self.assertLess(app_version.rank(self.new),app_version.rank('3.16.0-beta.10'))

    def test_fresh_install(self):
        self.assertFalse(self.manager.begin(False))
        self.assertIsNone(self.manager.previous())
        self.assertEqual(self.manager.read()['active'],self.new)


if __name__=='__main__':
    unittest.main()
