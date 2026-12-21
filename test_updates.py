"""No network, actual installation, Windows trust modification or real profiles."""
from contextlib import ExitStack
from http.client import HTTPConnection
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import bridge
import storage
import updater as u
from update_manifest import canonical, details, key_id, timestamp


class UpdatesTest(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.root = self.root/'Data'
        self.root.mkdir()
        self.stack.enter_context(patch.object(storage,'DATA',self.root))
        self.stack.enter_context(patch.object(storage,'INSTALLED',True))
        self.stack.enter_context(patch.object(u.app_version,'BUILD_ID','3.15.0'))
        self.host = SimpleNamespace(game=SimpleNamespace(running=False),replay=False,request=Mock())
        self.key = Ed25519PrivateKey.generate()
        pub = self.key.public_key()
        self.pins = dict(stable={key_id(pub):pub.public_bytes_raw().hex()},beta={},publisher_sha256=['0'*64])
        self.stack.enter_context(patch.object(u,'trust',return_value=self.pins))
        self.fetch = self.stack.enter_context(patch.object(u,'fetch',side_effect=self.receive))
        self.publisher = self.stack.enter_context(patch.object(u,'publisher'))
        self.idle = self.stack.enter_context(patch.object(u,'idle',return_value=True))
        self.payload = b'local fixture'
        self.data = details(len(self.payload),hashlib.sha256(self.payload).hexdigest(),
                            '<img src=x>', '3.16.0','stable',0,5,timestamp(),pub,False)
        self.sig = None
        self.manager = u.Updates(self.host)

    def receive(self,url,limit,dest=None,progress=None):
        if url==u.LIST:
            return json.dumps([dict(tag_name=self.data['tag'],draft=False,prerelease=False),
                               dict(tag_name='v8.0.0-beta.1',draft=False,prerelease=True),
                               dict(tag_name='v9.0.0',draft=True,prerelease=False)]).encode()
        raw = canonical(self.data)
        self.assertTrue(url.startswith(u.ASSETS+self.data['tag']+'/'))
        if url.endswith('/manifest.json'):return raw
        if url.endswith('/manifest.sig'):return self.sig or self.key.sign(raw)
        self.assertTrue(url.endswith('/'+self.data['artifact']))
        dest.write_bytes(self.payload)
        progress(len(self.payload))

    def run_op(self,op,**options):
        self.manager.request(dict(op=op,tag=self.data['tag'],**options))
        self.manager.worker.join(5)
        self.assertFalse(self.manager.busy)
        return self.manager.status()

    def test_check_download_install(self):
        state = self.run_op('check')
        self.assertEqual(state['notes'],'<img src=x>')
        self.assertEqual(self.fetch.call_count,3)
        self.assertTrue(self.run_op('download')['ready'])
        with self.assertRaises(ValueError):self.run_op('install')
        self.assertTrue(self.run_op('install',confirm=True)['launching'])
        self.host.request.assert_called_once_with({'op':'exit'})
        self.assertEqual(self.publisher.call_count,2)

    def test_game_and_unknown_status(self):
        self.run_op('check')
        self.run_op('download')
        for running in (None,True):
            self.host.game.running = running
            with self.assertRaises(ValueError):self.run_op('install',confirm=True)
        self.host.game.running = False
        self.idle.return_value = False
        with self.assertRaises(ValueError):self.run_op('install',confirm=True)
        self.host.request.assert_not_called()

    def test_changed_after_download(self):
        self.run_op('check')
        self.run_op('download')
        (self.manager.folder/self.data['artifact']).write_bytes(b'changed')
        self.run_op('install',confirm=True)
        self.host.request.assert_not_called()

    def test_reject_partial_and_failed_publisher(self):
        self.run_op('check')
        original = self.payload
        self.payload = b'part'
        self.assertFalse(self.run_op('download')['ready'])
        self.publisher.assert_not_called()
        self.payload = original
        self.publisher.side_effect = ValueError()
        self.assertFalse(self.run_op('download')['ready'])
        self.assertEqual(list(self.manager.folder.iterdir()),[])

    def test_no_network_if_disabled(self):
        for manager in (u.Updates(self.host,True),u.Updates(SimpleNamespace(replay=True))):
            with self.assertRaises(ValueError):manager.request({'op':'check'})
        with patch.object(storage,'INSTALLED',False):
            self.assertFalse(u.Updates(self.host).status()['enabled'])
        self.pins['stable'].clear()
        with self.assertRaises(ValueError):self.run_op('check')
        self.fetch.assert_not_called()

    def test_invalid_signature_and_offline(self):
        self.sig = bytes(64)
        self.assertIsNone(self.run_op('check')['tag'])
        self.fetch.side_effect = OSError('private error')
        status = self.run_op('check')
        self.assertNotIn('private error',status['message'])
        self.assertFalse(status['busy'])

    def test_persist_sequence_and_channel(self):
        self.run_op('check')
        self.manager = u.Updates(self.host)
        self.assertEqual(self.run_op('check')['tag'],'v3.16.0')
        for sequence in (4,5):
            self.data.update(sequence=sequence,notes='different')
            self.manager = u.Updates(self.host)
            self.assertIsNone(self.run_op('check')['tag'])
        self.manager.request(dict(op='settings',channel='beta',auto=True))
        state = u.Updates(self.host).status()
        self.assertEqual(state['channel'],'beta')
        self.assertTrue(state['auto'])
        self.assertFalse(state['enabled'])

    def test_discard_and_auto(self):
        self.manager.request(dict(op='settings',channel='stable',auto=True))
        self.manager.start()
        self.manager.worker.join(5)
        self.run_op('download')
        self.manager.request({'op':'discard'})
        self.assertEqual(list(self.manager.folder.iterdir()),[])
        self.assertIsNone(self.manager.item)
        fresh = u.Updates(self.host)
        fresh.start()
        self.assertIsNone(fresh.worker)

    @unittest.skipUnless(u.os.name=='nt','Windows handoff')
    def test_handoff_rechecks_without_executing(self):
        self.run_op('check')
        self.run_op('download')
        packet = self.manager.raw + bytes([10]) + self.manager.signature
        with patch.object(u.subprocess,'Popen') as launch:
            self.idle.return_value = False
            with self.assertRaises(ValueError):
                u.finish(packet)
            launch.assert_not_called()
            self.idle.return_value = True
            u.finish(packet)
            launch.assert_called_once_with([str(self.manager.folder/self.data['artifact'])],
                                          cwd=self.manager.folder)
            (self.manager.folder/self.data['artifact']).write_bytes(b'part')
            with self.assertRaises(ValueError):
                u.finish(packet)
            launch.assert_called_once()

    def test_busy_and_downgrade(self):
        self.manager.busy = True
        with self.assertRaises(ValueError):
            self.manager.request(dict(op='check'))
        self.manager.busy = False
        with patch.object(u.app_version,'BUILD_ID','3.17.0'):
            self.assertIsNone(self.run_op('check')['tag'])
            with self.assertRaises(ValueError):
                self.run_op('download')

    def test_beta_opt_in(self):
        self.pins['beta'] = self.pins['stable']
        self.manager.request(dict(op='settings',channel='beta',auto=False))
        self.data.update(channel='beta',beta=2,tag='v3.16.0-beta.2',
                         artifact='VectorLiveSetup-3.16.0-beta.2-x64.exe')
        with patch.object(u,'latest',return_value=self.data['tag']):
            self.assertEqual(self.run_op('check')['tag'], self.data['tag'])
        self.assertTrue(self.run_op('download')['ready'])
        self.manager.request(dict(op='settings',channel='stable',auto=False))
        self.assertFalse(self.manager.ready)
        self.assertEqual(list(self.manager.folder.iterdir()),[])

    def test_recovery_requires_confirmation_and_idle(self):
        self.manager.rollback = '3.14.0'
        with self.assertRaises(ValueError):
            self.manager.request({'op':'restore'})
        self.idle.return_value = False
        self.assertTrue(self.manager.status()['restorePaused'])
        with self.assertRaises(ValueError):
            self.manager.request({'op':'restore','confirm':True})
        self.host.request.assert_not_called()
        self.idle.return_value = True
        self.manager.request({'op':'restore','confirm':True})
        self.host.request.assert_called_once_with({'op':'exit'})
        self.assertFalse(self.manager.launch)
        self.assertTrue(self.manager.restore)

    def test_installed_cache_ownership(self):
        self.run_op('check')
        self.run_op('download')
        path = self.manager.folder/self.data['artifact']
        with patch.object(u.app_version,'BUILD_ID','3.16.0'):
            path.write_bytes(b'not our installer')
            u.Updates(self.host).start()
            self.assertTrue(path.exists())
            path.write_bytes(self.payload)
            u.Updates(self.host).start()
            self.assertFalse(path.exists())

    def test_cleanup_refuses_redirected_cache(self):
        self.run_op('check')
        self.run_op('download')
        path = self.manager.folder/self.data['artifact']
        import recovery
        check = recovery.regular
        def redirected(entry):
            if entry == self.root:
                raise ValueError('Redirected profile')
            check(entry)
        with patch.object(u.app_version,'BUILD_ID','3.16.0'), patch.object(recovery,'regular',redirected):
            u.Updates(self.host).start()
            self.assertEqual(path.read_bytes(), self.payload)

    def test_beta_version_order(self):
        with patch.object(u.app_version,'BUILD_ID','3.16.0-beta.2'):
            self.assertTrue(u.newer(dict(tag='v3.16.0-beta.3')))
            self.assertTrue(u.newer(dict(tag='v3.16.0')))
            self.assertFalse(u.newer(dict(tag='v3.16.0-beta.1')))
        with patch.object(u.app_version,'BUILD_ID','3.16.0'):
            self.assertFalse(u.newer(dict(tag='v3.16.0-beta.8')))

    def test_local_api(self):
        server = bridge.serve(bridge.Client('',False),True)
        server.updates = u.Updates(SimpleNamespace(replay=True))
        try:
            def request(**override):
                headers = {'Origin':'http://'+server.host,'X-Vector':server.key,
                           'X-Editor':'1','Content-Type':'application/json'}
                headers.update(override)
                c = HTTPConnection(server.host,timeout=3)
                try:
                    c.request('POST','/updates','{"op":"status"}',headers)
                    r = c.getresponse()
                    r.read()
                    return r.status
                finally:c.close()
            self.assertEqual(request(),200)
            for change in [{'Origin':'http://invalid'},{'X-Vector':'wrong'},{'X-Editor':'0'}]:
                self.assertEqual(request(**change),403)
        finally:bridge.shutdown(server)


if __name__=='__main__':
    unittest.main()
