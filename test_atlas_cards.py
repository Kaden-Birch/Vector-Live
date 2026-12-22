"""No game, cloud, profile, or recording access."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import atlas
import bridge
import copilot
import flight
import link38
import storage


class AnswerTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(storage,'DATA',Path(tmp.name)))
        self.cards=atlas.AnswerCards(False)

    def test_lifecycle(self):
        c=self.cards
        c.add('Why?','<script>untrusted</script>')
        key=c.recent[0]['id']
        self.assertFalse(c.path.exists())
        c.pin(key,True)
        for n in range(50):c.add('Status',str(n))
        self.assertEqual(len(c.recent),40)
        self.assertEqual(c.recent[0]['answer'],'49')
        live=atlas.AnswerCards(False)
        self.assertFalse(live.recent)
        self.assertEqual(live.pinned[0]['id'],key)
        self.assertEqual(live.pinned[0]['answer'],'<script>untrusted</script>')
        self.assertFalse(atlas.AnswerCards(True).pinned)
        live.pin(key,False)
        self.assertFalse(live.path.exists())

    def test_invalid_and_full(self):
        c=self.cards
        for n in range(20):
            c.add('Question',str(n))
            c.pin(c.recent[0]['id'],True)
        c.add('Question','21')
        for key in (c.recent[0]['id'],'../bad'):
            with self.assertRaises(ValueError):c.pin(key,True)
        self.assertEqual(len(c.pinned),20)
        with patch.object(storage,'write',side_effect=OSError()):
            with self.assertRaises(OSError):c.pin(c.pinned[0]['id'],False)
        self.assertEqual(len(c.pinned),20)
        c.path.write_text('[{"id":"bad"}]')
        broken=atlas.AnswerCards(False)
        self.assertTrue(broken.damaged)
        self.assertFalse(broken.pinned)
        self.assertTrue(c.path.exists())

    def test_controller(self):
        with (patch.object(threading.Thread,'start'), patch.object(copilot,'Voice'),
              patch('atlas_key.AtlasKey'),patch.object(copilot,'api') as api):
            client=bridge.Client('',True)
            cp=copilot.Cockpit(client,None,True)
            cp.provider,cp.available='openai',True
            cp.snapshot()
            cp.heard='How fast?'
            cp.reply('Terrain',-1)
            cp.report('Speed 137 meters per second.')
            cp.reply('High G.',1)
            result=cp.settings({'op':'cards'})
            self.assertEqual(len(result['recent']),1)
            row=result['recent'][0]
            self.assertEqual(row['question'],'How fast?')
            cp.settings(dict(op='pinAnswer',id=row['id'],on=True))
            self.assertEqual(cp.settings(dict(op='cards'))['pinned'],[row])
            cp.answer('forget everything',cp.identity())
            self.assertTrue(cp.cards.pinned)
            for shared in (True,False):
                state=link38.copilot_view(SimpleNamespace(atlas=shared),cp.snapshot())
                self.assertNotIn('pinned',state)
                self.assertNotIn('cardRevision',state)
                if not shared:self.assertNotIn('137 meters',json.dumps(state))
            cp.settings(dict(op='forget'))
            self.assertFalse(cp.cards.recent or cp.cards.pinned or cp.cards.path.exists())
            api.assert_not_called()
            with patch.object(cp.worker,'join'):cp.close()

    def test_layout(self):
        for check in (flight.layout,bridge.validate):
            self.assertTrue(check([[25,16,7]]*8))
            self.assertFalse(check([[26,16,7]]*8))


if __name__=='__main__':unittest.main()
