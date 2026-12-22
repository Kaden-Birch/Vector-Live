"""Phase 4 conversational references and overlapping request regression."""
import threading
from test_atlas_integration import mock_openai
from unittest.mock import patch, Mock
import atlas_dialogue as dialogue
import copilot
from telemetry import Client, decode
from replay import Replay
from test_atlas_response import wait_idle


def cockpit():
    client = Client('fixture', True)
    packet = decode(Replay().frame(), {})
    packet['ship']['flight']['instruments']['speed'] = 115
    client.publish(packet, (None, set(client.actions)))
    with patch.object(copilot, 'Voice'), patch.object(threading.Thread, 'start'), patch('atlas_key.AtlasKey'):
        cp = copilot.Cockpit(client, None, True)
    cp.voice.neural.playing = cp.voice.talking = False
    cp.provider, cp.available = 'openai', True
    cp.snapshot()
    cp.step()
    return cp


def conversation():
    cp = cockpit()
    def ask(text):
        cp.answer(text, cp.identity())
        return cp.caption
    with patch.object(copilot,'api',side_effect=mock_openai) as api, patch.object(cp, 'execute') as execute:
        assert '115 metres' in ask('How fast am I going?')
        cp.client.packet['ship']['flight']['instruments']['speed'] = 125
        assert '125 metres' in ask('Can you check again please?')
        assert 'Oxygen' in ask('What about oxygen?')
        assert 'maximums' in ask('why?')
        assert '125 metres' in ask('and speed?')
        ask('How long until we stop?')
        assert 'braking rate' in ask('How did you calculate that?')
        assert not cp.topic.active(cp.identity(), cp.topic.stamp+45)
        cp.client.packet['seat'] = 'different seat'
        assert 'Which report' in ask('repeat that')
        ask('fuel')
        cp.valid = False
        assert 'No live' in ask('check again')
        ask('cancel')
        assert 'Which report' in ask('say that again')
        execute.assert_not_called()
        assert api.call_count==11
    text = 'Shields 14 percent. Hull 87 percent.'
    for style in ('Professional', 'Military', 'Casual', 'Minimal'):
        assert dialogue.delivery(text, style, True) == text
        speech = dialogue.delivery(text, style)
        assert '14 percent' in speech and '87 percent' in speech
    assert len({dialogue.delivery(text, style) for style in ('Military','Professional','Minimal','Casual')}) == 4


def interrupt():
    cp = cockpit()
    entered = [threading.Event(), threading.Event()]
    release = [threading.Event(), threading.Event()]
    threads = []
    def delayed(api, text, *args):
        i = int(text)
        threads.append(threading.current_thread())
        entered[i].set()
        assert release[i].wait(4)
        return ({'command':'gear up'} if not i else {'reply':'Second answer.'}), 1
    with patch.object(copilot.atlas, 'plan', delayed), patch.object(cp, 'command') as command:
        try:
            cp.settings(dict(op='ask', text='0'))
            assert entered[0].wait(2)
            cp.settings(dict(op='ask', text='stop response'))
            cp.voice.interrupt.assert_called_once()
            assert not cp.busy
            cp.settings(dict(op='ask', text='1'))
            assert entered[1].wait(2)
            release[0].set()
            threads[0].join(2)
            assert not threads[0].is_alive() and cp.busy and cp.heard == '1'
            command.assert_not_called()
            release[1].set()
            wait_idle(cp)
            assert cp.caption.endswith('Second answer.')
        finally:
            for event in release:
                event.set()
    cp.input = Mock(until=0, buf=b'')
    cp.wake.until = 0
    cp.busy = True
    old = cp.identity()
    cp.mic(True)
    assert cp.clip and not cp.busy and not cp.current(old)
    cp.mic(False, discard=True)


if __name__ == '__main__':
    conversation()
    interrupt()
    print('Atlas dialogue, session boundaries, adaptive delivery and interruptions passed')
