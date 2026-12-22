"""Isolated local intelligence checks, no devices or paid calls."""
import threading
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
    with patch.object(copilot, 'api') as api, patch.object(cp, 'command') as command:
        cp.answer('Atlas, what is my current objective?', cp.identity())
        assert 'Replay.' in cp.caption and 'PRIVATE OBJECTIVE' in cp.caption
        cp.answer('fuel and shields', cp.identity())
        assert 'Hydrogen' in cp.caption and 'Shields' in cp.caption
        cp.answer('how long until we stop', cp.identity())
        assert 'Insufficient' in cp.caption
        api.assert_not_called()

        def respond(endpoint, body):
            assert b'PRIVATE OBJECTIVE' not in body
            client.publish(dict(packet, contract=dict(objective='NEW OBJECTIVE')), (None, set(client.actions)))
            return {'choices':[{'message':{'content':'{"tools":["objective"]}'}}]}

        api.side_effect = respond
        cp.answer('Give me the task from the tracker', cp.identity())
        assert 'NEW OBJECTIVE' in cp.caption
        assert 'NEW OBJECTIVE' not in str(cp.mem.context)
        with patch.object(copilot.atlas, 'plan', return_value=({'tools':['brief'], 'command':'gear up'}, 0)):
            try:
                cp.answer('mixed query', cp.identity())
            except ValueError:
                pass
            else:
                raise AssertionError('mixed plan accepted')
        command.assert_not_called()


if __name__ == '__main__':
    check()
    integration()
    print('Atlas situation, report selection, privacy and freshness passed')
