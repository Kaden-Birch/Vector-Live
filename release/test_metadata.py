"""Offline signing checks. Ephemeral keys and fake bytes only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import manage
from metadata import canonical, identity, sign, verify


class Releases(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.key = Ed25519PrivateKey.generate()
        self.keys = {'stable':manage.pin(self.key),'beta':{}}
        self.exe = self.root/identity('3.16.0','stable',0)[1]
        self.exe.write_bytes(b'fixture')
        self.manifest = self.root/'manifest.json'
        self.sig = self.root/'manifest.sig'
        self.fields = sign(self.root,self.key,version='3.16.0',channel='stable',beta=0,
                           sequence=7,issued=1000,notes='Test notes',rehearsal=False)

    def check(self, **options):
        return verify(self.root,self.keys,'stable',now=options.pop('now',1001),**options)

    def test_verified(self):
        self.assertEqual(self.check(floor=6),self.fields)

    def test_reject_tampered_installer(self):
        for content in (b'changed',b'part',b''):
            self.exe.write_bytes(content)
            with self.assertRaises(ValueError):
                self.check()

    def test_reject_edited_manifest(self):
        for field,value in [('notes','changed'),('sequence',10),('artifact','other.exe')]:
            self.manifest.write_bytes(canonical(dict(self.fields,**{field:value})))
            with self.assertRaises(InvalidSignature):
                self.check()

    def test_wrong_signature(self):
        self.sig.write_bytes(bytes(64))
        with self.assertRaises(InvalidSignature):
            self.check()

    def test_unsupported_signed_fields(self):
        for field,value in [('channel','beta'),('repository','other'),('platform','linux'),
                            ('purpose','rehearsal'),('artifact','../other.exe'),('schema',2),
                            ('download','https://example.invalid'),('tag','v9.0.0')]:
            raw = canonical(dict(self.fields,**{field:value}))
            self.manifest.write_bytes(raw)
            self.sig.write_bytes(self.key.sign(raw))
            with self.assertRaises(ValueError):
                self.check()

    def test_expired_future_and_rollback(self):
        for options in (dict(now=self.fields['expires']),dict(now=1),dict(floor=7),dict(floor=8)):
            with self.assertRaises(ValueError):
                self.check(**options)

    def test_unpinned_and_cross_channel(self):
        with self.assertRaises(ValueError):
            verify(self.root,self.keys,'beta',now=1001)
        self.keys['stable'] = manage.pin(Ed25519PrivateKey.generate())
        with self.assertRaises(ValueError):
            self.check()

    def test_beta_rehearsal(self):
        folder = self.root/'beta'
        folder.mkdir()
        tag,name = identity('3.16.0','beta',2)
        self.assertEqual(tag,'v3.16.0-beta.2')
        (folder/name).write_bytes(b'beta')
        sign(folder,self.key,version='3.16.0',channel='beta',beta=2,sequence=1,
             issued=1000,notes='Beta',rehearsal=True)
        pins = {'beta':manage.pin(self.key)}
        verify(folder,pins,'beta',now=1001,rehearsal=True)
        with self.assertRaises(ValueError):
            verify(folder,pins,'beta',now=1001)

    def test_identity(self):
        for args in [('3.16.0','stable',1),('3.16.0','beta',0),('3.16.0','unknown',1),
                     ('../1','beta',1),('3.016.0','stable',0),('3.16.65536','stable',0)]:
            with self.assertRaises(ValueError):
                identity(*args)

    def test_signing_disabled_without_pins(self):
        with patch.object(manage,'trust',return_value={'publisher_sha256':[]}), \
             patch.object(manage.subprocess,'run') as run:
            from types import SimpleNamespace
            with self.assertRaises(ValueError):
                manage.windows(SimpleNamespace(publisher='0'*64),self.exe,True)
            run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
