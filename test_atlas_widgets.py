"""On-demand display components, sharing boundaries and validated touch events."""
from test_atlas_integration import mock_openai
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

import atlas
import atlas_core
import atlas_widgets
import copilot
import storage
from test_atlas_dialogue import cockpit


def reject(fn, event):
    try:
        fn(event)
    except ValueError:
        return
    raise AssertionError(event)


def check():
    cp = cockpit()
    def ask(text):
        cp.answer(text, cp.identity())
        return cp.settings(dict(op='cards'))['recent'][0]
    with patch.object(copilot,'api',side_effect=mock_openai) as api, patch.object(cp, 'execute') as execute:
        p = cp.client.packet['ship']
        p['shields'] = dict(level=.7)
        p['health'] = .95
        p['flight']['instruments']['hydrogen_fuel'] = .125
        report = ask('Fuel and shields')
        widget = report['widget']
        assert widget['kind']=='gauges' and widget['source']=='Replay'
        assert ('Shields',70) in widget['items']
        assert ask('Ship report')['widget']['kind']=='gauges'
        assert ask('Fuel')['widget']['kind']=='gauges'
        cp.cards.pin(report['id'],True)
        assert 'widget' not in cp.cards.pinned[0]
        assert not atlas.AnswerCards(True).damaged
        row = ask('Open preflight checklist')
        event = dict(op='checkItem', id=row['id'], version=0, index=0, checked=True)
        for invalid in [dict(index=-1),dict(index=False),dict(index=3),dict(checked=1),
                        dict(id=report['id']),dict(command='gear up'),dict(version=False)]:
            reject(cp.settings,dict(event,**invalid))
        reject(cp.settings,dict(op='pinAnswer',id=row['id'],on=True))
        view=cp.shared_cards(event)
        assert view['pinned']==[] and view['recent'][0]['widget']['checked']==[True,False,False]
        reject(cp.settings,event)
        assert cp.settings(dict(op='cards'))['recent'][0]['widget']['version']==1
        cp.settings(dict(event,checked=False,version=1))
        assert not cp.shared_cards(dict(op='cards'))['recent'][0]['widget']['checked'][0]
        assert ask('Approach checklist')['id']!=row['id']
        cp.mem.chat.clear()
        assert not cp.shared_cards(dict(op='cards'))['recent']
        reject(cp.shared_cards,dict(event,version=2))
        cp.valid=False
        assert 'widget' not in ask('Fuel and shields')
        cp.cards.clear()
        reject(cp.settings,dict(event,version=2))
        assert api.called
        execute.assert_not_called()


def metrics():
    x=dict(speed=50, radar_altitude=80, vertical_speed_indicator=-4)
    p=dict(_sample_time=10,ship=dict(flight=dict(instruments=x),
           quantum_travel=dict(state=4,eta_seconds=42,remaining_distance_m=33500)))
    c=atlas_core.Situation.capture(p,10.1,10,True,False,2,5)
    for tool,value in [('braking','10.0 s'),('descent','20.0 s'),('transit','42 s')]:
        widget=atlas_widgets.snapshot([tool],c)
        assert widget['kind']=='metrics' and value in dict(widget['items']).values()
    assert atlas_widgets.snapshot(['reserves'],c) is None
    assert atlas_widgets.snapshot(['brief'],c) is None


if __name__=='__main__':
    with TemporaryDirectory() as folder, patch.object(storage,'DATA',Path(folder)):
        check()
        metrics()
    print('Dynamic Atlas cards, sharing scope and touch validation passed')
