"""Offline MFD contracts, filtering and instrument access."""
from types import SimpleNamespace
from unittest.mock import patch
import json

import atlas_core as core
import atlas_history
import atlas_scope
import atlas_widgets
import copilot
from test_atlas_dialogue import cockpit
from test_atlas_history import frame
from test_atlas_integration import mock_openai


def checks():
    h=atlas_history.History()
    for i in range(601):
        ctx=frame(i/2)
        if i==170:ctx.ship['shields']['level']=0
        h.observe(ctx,['Hit'] if i==170 else [])
    ctx=h.capture(ctx)
    names=['systems_trend','event_history','incident']
    calls=core.validate(dict(tools=[dict(name=n,args=dict(windowSeconds=300)) for n in names]))
    reports=core.REGISTRY.run(calls,ctx)
    panels=atlas_widgets.snapshot(names,ctx,reports)
    assert panels['kind']=='panels'
    trend,timeline,incident=panels['sections']
    pts=trend['items'][0]['points']
    assert len(pts)<=50 and pts[0][0]==300 and pts[-1][0]==0 and min(v for _,v in pts)==0
    assert timeline['events'][0]['event']==incident['title']=='Hit'
    assert 'PRIVATE' not in json.dumps(panels,allow_nan=False)
    cp=cockpit()
    with patch.object(cp,'situation',return_value=ctx),patch.object(copilot,'api',side_effect=mock_openai):
        cp.answer('shield trend',cp.identity())
        card=cp.cards.recent[0]
        assert card['widget']['sections'][0]['kind']=='trend'
        assert 'widget' not in cp.shared_cards(dict(op='cards'))['recent'][0]
        cp.answer('check again',cp.identity())
        assert cp.cards.recent[0]['id']!=card['id']
    cp.flight_data=SimpleNamespace(braking_rate=lambda:5)
    def request(name='systems_trend',args=None):
        return dict(op='instrument',tool=name,args=dict(windowSeconds=300) if args is None else args)
    with patch.object(copilot,'api') as api,patch.object(cp,'command') as command:
        with patch.object(cp,'situation',return_value=ctx):
            view=cp.settings(request())
            assert len(view['chart']['items'][0]['points'])==301 and view['source']=='Replay'
            assert cp.settings(request('event_history'))['incident']['title']=='Hit'
            assert 'PRIVATE' not in json.dumps(view)
        speed=cp.client.packet['ship']['flight']['instruments']['speed']
        reply=cp.settings(request('braking',dict(speedMps=50)))
        assert reply['values']['stopM']==250 and reply['hypothetical']
        assert cp.client.packet['ship']['flight']['instruments']['speed']==speed
        for req in (request('uex_routes',{}),request('braking',dict(speedMps=True)),
                    request('braking',dict(speedFactor=2)),request('descent',dict(sinkMps=0)),
                    request('systems_trend',dict(windowSeconds=250)),dict(request(),command='gear up')):
            try:cp.settings(req)
            except ValueError:continue
            raise AssertionError(req)
        cp.valid=False
        stale=cp.settings(request())
        assert not stale['fresh'] and 'chart' not in stale
        cp.cards.add('Question','Answer',panels)
        cp.mem.chat.append(('Question','Answer'))
        assert 'widget' not in cp.shared_cards(dict(op='cards'))['recent'][0]
        for remote in (True,False):
            cp.available=remote
            try:cp.settings(request(),remote=remote)
            except ValueError:continue
            raise AssertionError('Access allowed')
        api.assert_not_called()
        command.assert_not_called()


if __name__=='__main__':
    checks()
    print('Atlas MFD instruments, snapshot downsampling and privacy passed')
