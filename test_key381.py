"""Exercise Atlas key lifecycle without touching Windows credentials or OpenAI."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,Mock
import os,atlas_key,copilot,combat
from bridge import Client
from setup_vector import backup

def check(root):
    first='dummy-credential-alpha'
    second='dummy-credential-bravo'
    store=atlas_key.AtlasKey()
    store.path=root/'atlas.dpapi'
    store.crypto=Mock()
    store.crypto.CryptProtectData.side_effect=lambda b,*args:b[::-1]
    store.crypto.CryptUnprotectData.side_effect=lambda b,*args:('',b[::-1])
    with patch.dict(os.environ,{'OPENAI_API_KEY':''}),patch.object(combat,'ROOT',root),patch.object(atlas_key,'AtlasKey',return_value=store),patch.object(copilot.threading.Thread,'start'),patch.object(copilot,'Voice'),patch.object(copilot,'api') as api:
        c=copilot.Cockpit(Client('fixture',False),None,False)
        assert c.configure_key('save','bad')['error']=='format'
        assert c.configure_key('store',first)['ok']
        assert c.available and c.provider=='off'
        with patch.dict(os.environ,{'VECTOR_AI':'1'}):
            c=copilot.Cockpit(Client('fixture',False),None,False)
            assert c.available and c.provider=='off'
        assert c.configure_key('save',first)['ok']
        assert c.available and c.provider=='openai' and store.load()==first
        assert c.cloud_voice=='cedar'
        c.settings(dict(op='set',key='neural',value=False))
        c=copilot.Cockpit(Client('fixture',False),None,False)
        assert not c.cloud_voice
        assert first not in str(c.snapshot()) and first not in backup(root).read_text()
        assert c.configure_key('session',second)['ok'] and copilot.API_KEY==second
        assert store.load()==first
        assert c.configure_key('save',second)['ok'] and store.load()==second
        c=copilot.Cockpit(Client('fixture',False),None,False)
        assert c.provider=='openai' and copilot.API_KEY==second
        c.busy=True
        assert c.configure_key('remove',None)['error']=='busy'
        c.busy=False
        c.mem.jobs.append({'id':1})
        c.pending=('gear up',)
        c.mem.context.append(('status','Prior report'))
        assert c.configure_key('remove',None)['ok']
        assert not c.enabled and not c.mem.jobs and not c.pending and not c.mem.context
        assert not c.snapshot()['atlasEnabled']
        try:c.settings(dict(op='set',key='provider',value='openai'))
        except ValueError:pass
        else:raise AssertionError('Enabled without a key')
        assert not store.path.exists() and not c.available and not copilot.API_KEY and c.provider=='off'
        api.assert_not_called()
if __name__=='__main__':
    with TemporaryDirectory() as folder:check(Path(folder))
    print('Atlas key lifecycle passed')
