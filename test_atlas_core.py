"""Isolated local intelligence checks, no devices or paid calls."""
import threading
import json
from types import SimpleNamespace
from test_atlas_integration import mock_openai
from unittest.mock import patch

import atlas_core as core
import copilot
from replay import Replay
from telemetry import Client, decode


def check():
    x = dict(radar_altitude=25, vertical_speed_indicator=-5, speed=100,
             hydrogen_fuel=.18, quantum_fuel=.5)
    s = dict(flight=dict(instruments=x, state=dict(gear=1)), annunciators=dict(misl=3),
             shields=dict(level=.15), health=.9)
    p = dict(ship=s, _sample_time=10, contract=dict(objective='Scan the relay'))

    def ask(name, advanced=10, rate=5):
        return core.render([name], core.Situation.capture(p, 10.1, advanced, True, False, 2, rate))

    assert ask('brief').startswith('Missile warning. Gear up.')
    assert '5.0 seconds' in ask('descent') and 'exceeds' in ask('descent')
    assert '1000 metres' in ask('braking') and '20.0 seconds' in ask('braking')
    assert 'Insufficient' in ask('braking', rate=0)
    assert 'No live' in ask('objective', advanced=9)
    x['radar_altitude'] = 0
    assert 'need radar' in ask('descent')
    s['annunciators'].clear()
    assert '15 percent' in ask('brief') and '18 percent' in ask('brief')
    s['shields'].clear()
    x.clear()
    assert 'Scan the relay' in ask('brief')
    s['quantum_travel'] = dict(state=4, destination=dict(display_name='Relay'), eta_seconds=42)
    assert '42 seconds' in ask('brief')
    del p['ship']
    p['vitals'] = dict(oxygen=dict(current=4, max=40))
    assert 'Oxygen 10 percent' in ask('brief')
    p['_sample_time'] = 9
    assert 'No live' in ask('brief')
    assert core.route('fuel and gear up') is None
    assert all(core.route(text) for text in core.COMBINATIONS)
    assert not set(core.PHRASES).intersection(copilot.PHRASES)
    for names in ([], 'brief', ['gear up'], [{}], ['brief']*2, list(core.TOOLS)):
        try:
            core.validate(dict(tools=names))
        except ValueError:
            continue
        raise AssertionError(names)


def integration():
    client = Client('fixture', True)
    packet = decode(Replay().frame(), {})
    packet['ship']['flight']['instruments']['speed'] = 100
    packet['contract'] = dict(objective='PRIVATE OBJECTIVE')
    client.publish(packet, (None, set(client.actions)))
    with patch.object(copilot, 'Voice'), patch.object(threading.Thread, 'start'), patch('atlas_key.AtlasKey'):
        cp = copilot.Cockpit(client, None, True)
    cp.voice.neural.playing = cp.voice.talking = False
    cp.provider, cp.available = 'openai', True
    cp.snapshot()
    cp.step()
    with patch.object(copilot,'api',side_effect=mock_openai) as api, patch.object(cp, 'command') as command:
        cp.answer('Atlas, what is my current objective?', cp.identity())
        assert 'Replay.' in cp.caption and 'PRIVATE OBJECTIVE' in cp.caption
        cp.answer('fuel and shields', cp.identity())
        assert 'Hydrogen' in cp.caption and 'Shields' in cp.caption
        cp.answer('how long until we stop', cp.identity())
        assert 'Insufficient' in cp.caption
        assert api.call_count==3

        def respond(endpoint, body):
            turn=json.loads(json.loads(body)['messages'][-1]['content'])
            if 'toolResults' in turn:
                assert 'NEW OBJECTIVE' in turn['toolResults']['objective']['summary']
                return {'choices':[{'message':{'content':'{"reply":"Head to NEW OBJECTIVE."}'}}]}
            assert 'PRIVATE OBJECTIVE' not in str(turn)
            client.publish(dict(packet, contract=dict(objective='NEW OBJECTIVE')), (None, set(client.actions)))
            return {'choices':[{'message':{'content':'{"tools":["objective"]}'}}]}

        api.side_effect = respond
        cp.answer('Give me the task from the tracker', cp.identity())
        assert 'NEW OBJECTIVE' in cp.caption
        assert cp.caption=='Replay. Head to NEW OBJECTIVE.' and api.call_count==5
        with patch.object(copilot.atlas, 'plan', return_value=({'tools':['brief'], 'command':'gear up'}, 0)):
            try:
                cp.answer('mixed query', cp.identity())
            except ValueError:
                pass
            else:
                raise AssertionError('mixed plan accepted')
        command.assert_not_called()


def ai_first():
    from test_atlas_dialogue import cockpit
    from test_atlas_response import wait_idle
    cp=cockpit()
    packet=cp.client.packet
    packet['ship'].update(name='CUSTOM NAME',class_name='Drake_Cutlass',shields={'level':.61})
    packet.update(wallet='PRIVATE BALANCE',location=['PRIVATE PORT'],auth='SECRET KEY')
    cp.flight_data=SimpleNamespace(braking_rate=lambda:5)
    def result(**d):
        return {'choices':[{'message':{'content':json.dumps(d)}}],'usage':{'total_tokens':10}}
    def turn(call):
        body=json.loads(call.args[1])
        assert body['store'] is False
        assert not any(k in str(body) for k in ('CUSTOM NAME','PRIVATE BALANCE','PRIVATE PORT','SECRET KEY'))
        return json.loads(body['messages'][-1]['content'])
    def reject(fn,*args):
        try:fn(*args)
        except ValueError:return
        raise AssertionError('Expected request rejection')
    with patch.object(copilot,'api') as api, patch.object(cp.client,'trigger') as trigger:
        cp.available=False
        for op in ('ask','mic','command','activity','display','cards','wakeTest'):
            reject(cp.settings,dict(op=op,on=True,text='fuel'))
        reject(cp.shared_cards,dict(op='cards'))
        cp.answer('fuel',cp.identity())
        cp.mic(True)
        assert not cp.clip and not cp.snapshot()['atlasEnabled']
        cp.reply('Missile warning.',-1)
        cp.voice.say.assert_called_with('Missile warning.',-1)
        api.assert_not_called()
        cp.available=True
        api.return_value=result(reply='I read 61 percent on shields.')
        cp.answer('shields',cp.identity())
        assert cp.caption.endswith('I read 61 percent on shields.')
        snapshot=turn(api.call_args)['telemetry']
        assert snapshot['percent']['Shields']==61 and snapshot['speedMps']==115
        assert snapshot['shipClass']=='Drake_Cutlass' and snapshot['source']=='Replay'
        api.side_effect=[result(tools=['braking','integrity']),result(reply='Allow 23 seconds to stop.')]
        cp.answer('How long would braking take here?',cp.identity())
        assert cp.caption.endswith('Allow 23 seconds to stop.')
        details=turn(api.call_args)['toolResults']
        assert '23.0 seconds' in details['braking']['summary'] and '61 percent' in details['integrity']['summary']
        assert cp.mem.requests==3 and cp.mem.tokens==30
        for invalid in (result(tools=['brief']),result(command='gear up'),result(jobs=[])):
            api.side_effect=[result(tools=['braking']),invalid]
            reject(cp.answer,'more detail',cp.identity())
        api.side_effect=[result(tools=['execute'])]
        reject(cp.answer,'more detail',cp.identity())
        cp.valid=False
        api.side_effect=[result(reply='I need fresh data.')]
        cp.answer('speed',cp.identity())
        assert turn(api.call_args)['telemetry']==dict(source='Replay',fresh=False)
        api.side_effect=TimeoutError()
        cp.settings(dict(op='ask',text='fuel'))
        wait_idle(cp)
        assert 'Request failed' in cp.caption
        assert not cp.mem.jobs and not cp.pending
        trigger.assert_not_called()


if __name__ == '__main__':
    check()
    integration()
    ai_first()
    print('Atlas situation, report selection, privacy and freshness passed')
