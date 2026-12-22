"""Working references, interruption, data freshness and display isolation."""
import tempfile
from pathlib import Path
from test_atlas_integration import mock_openai
from unittest.mock import patch

import atlas_context as context
import combat
import copilot
import storage
from test_atlas_dialogue import cockpit
from test_atlas_response import wait_idle

TOKEN = '1234567890abcdef'


def check():
    cp = cockpit()
    ship = cp.client.packet['ship']
    x = ship['flight']['instruments']
    x.update(hydrogen_fuel=.52, quantum_fuel=.37)
    ship.update(health=.9, shields=dict(level=.77))
    def ask(text, key='', remote=False):
        cp.settings(dict(op='ask',text=text,display=TOKEN,card=key),remote=remote)
        wait_idle(cp)
        return cp.caption
    with patch.object(copilot,'api',side_effect=mock_openai) as api, patch.object(cp,'execute') as execute:
        ask('Preflight checklist')
        task = cp.cards.recent[0]['id']
        cp.settings(dict(op='checkItem',id=task,version=0,index=0,checked=True))
        ask('Fuel and shields')
        ref = cp.cards.recent[0]['id']
        ask('How fast am I going?')
        speed = cp.cards.recent[0]['id']
        x['hydrogen_fuel'] = .22
        assert 'Quantum fuel at 37' in ask('Which is lowest?', ref)
        assert '52 percent' in ask('Read this card', ref)
        with patch.object(cp.input,'open'),patch.object(cp.input,'close'),patch.object(
                copilot,'transcribe',return_value='Which is lowest?'):
            cp.mic(True)
            cp.settings(dict(op='display',display=TOKEN,card=speed))
            cp.clip[1].extend([bytes([100,0])*1600]*2)
            cp.mic(False)
            wait_idle(cp)
            assert 'Quantum fuel at 37' in cp.caption
        assert 'Hydrogen down 30 percentage points' in ask('What changed since then?', ref)
        assert 'Hydrogen' not in ask('Compare this to now', ref, True)
        assert 'Hydrogen' not in ask('Compare this to now', 'f'*32)
        assert 'Review shields' in ask('Where were we?', speed)
        assert cp.snapshot()['destination']['card']==task
        cp.busy=True
        cp.interrupt()
        assert 'Review shields' in ask('Resume my checklist')
        assert cp.cards.recent[2]['widget']['checked']==[True,False,False]
        ask('previous report', speed)
        assert cp.snapshot()['destination']['card']==ref
        assert '22 percent' in ask('Refresh this card', ref)
        assert cp.snapshot()['destination']['card']==cp.cards.recent[0]['id']!=ref
        assert '52 percent' in ask('Read this card', ref)
        assert any('down 30 percentage points' in str(turn) for turn in cp.mem.context)
        cp.valid=False
        assert 'fresh telemetry' in ask('Compare this to now', ref)
        cp.client.packet['seat']='Different'
        assert context.MISSING==ask('Read this card', ref)
        assert not cp.snapshot()['destination']
        cp.forget()
        assert not cp.workspace.turns
        assert api.called
        execute.assert_not_called()


def boundaries():
    memory = context.Workspace()
    memory.display(TOKEN,'a'*32,1)
    assert memory.hardware(2)==(TOKEN,'a'*32)
    memory.display('f'*16,'b'*32,2)
    assert memory.hardware(3)==('','')
    assert memory.hardware(8)==('','')
    for token,key in [('bad','a'*32),(TOKEN,{'command':'gear up'}),(TOKEN,'<script>')]:
        try:memory.display(token,key,0)
        except ValueError:continue
        raise AssertionError('Invalid card reference accepted')
    rows = [dict(id=str(i)) for i in range(20)]
    for row in rows:memory.remember(row,True,0)
    assert len(memory.active(rows,599))==12
    assert not memory.active(rows,600)


if __name__=='__main__':
    boundaries()
    with tempfile.TemporaryDirectory() as d, patch.object(storage,'DATA',Path(d)), patch.object(combat,'ROOT',Path(d)):
        check()
    print('Atlas visual references, working memory and safe resumption passed')
