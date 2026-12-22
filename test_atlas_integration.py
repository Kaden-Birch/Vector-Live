"""Offline Atlas acceptance for source and staged Windows runtime, using a throwaway profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import json
import sqlite3
import statistics
import sys
import threading
import time


def mock_openai(endpoint, body):
    """Exercise the real request path with a deterministic, offline provider."""
    assert endpoint=='chat/completions'
    turn=json.loads(json.loads(body)['messages'][-1]['content'])
    assert 'telemetry' in turn
    answer=turn.get('report') or 'Mock response.'
    return {'choices':[{'message':{'content':json.dumps({'reply':answer})}}]}


def check(home, staged):
    # Establish the isolated profile before importing any desktop modules.
    os.environ['LOCALAPPDATA'] = str(home)
    os.environ['APPDATA'] = str(home/'Roaming')
    os.environ.pop('OPENAI_API_KEY', None)
    import storage
    data = home/'Vector Live'/'Data'
    if staged:
        assert storage.INSTALLED
        # Windows runners can use an 8.3 alias for the working directory.
        assert storage.ROOT.samefile(Path.cwd())
        assert storage.DATA == data
    else:
        assert not storage.INSTALLED
        storage.DATA = data
    import app_version
    import recovery
    import atlas
    import combat
    import copilot
    from telemetry import Client, decode
    from replay import Replay
    from contextlib import closing

    programs = home/'Programs'
    old = '3.16.0'
    build = app_version.BUILD_ID
    for v in (old, build):
        (programs/v).mkdir(parents=True)
        (programs/v/'VectorLive.exe').touch()
    data.mkdir(parents=True)
    # Exercise startup preference migration without touching the Windows Run key.
    class Entries(dict):
        def set(self, name, value):
            if value is None:
                self.pop(name)
            else:
                self[name] = value
    def startup(v):
        return {app_version.startup_entry(v): f'"{programs/v/"VectorLive.exe"}" --game'}
    entries = Entries(startup(old))
    manager = recovery.Profiles(data, programs, build, entries)
    assert not manager.begin(False) and manager.read()['active'] == build
    assert combat.Prefs(False).data['assistance'] == 'Off'
    assert not atlas.AnswerCards(False).pinned
    manager.save(active=old)
    storage.write(data/'options.json',dict(style='Minimal',voice=dict(provider='windows')))
    storage.write(data/'atlas-notes.json',['Fixture note'])
    with closing(sqlite3.connect(data/'flights.sqlite')) as db:
        db.execute('CREATE TABLE history(value INTEGER)')
        db.execute('INSERT INTO history VALUES(316)')
        db.commit()
    assert manager.begin(True) and entries == startup(build)
    assert atlas.Memory(False).notes == ['Fixture note']
    prefs = combat.Prefs(False)
    assert prefs.data['style']=='Minimal' and prefs.data['assistance']=='Off'
    prefs.edit('assistance','Display')

    client = Client('fixture',True)
    replay = Replay()
    replay.phase = 4
    packet = decode(replay.frame(),{})
    x = packet['ship']['flight']['instruments']
    x.update(speed=135,hydrogen_fuel=.8,quantum_fuel=.6)
    def frame(sequence):
        # Python 3.12 on Windows can reuse a monotonic timestamp for many
        # milliseconds. A reconnect needs a distinct sample, even on a fast VM.
        deadline = time.perf_counter()+1
        while time.monotonic() == cp.lastFrame:
            assert time.perf_counter() < deadline, 'Replay clock did not advance'
            time.sleep(.001)
        client.publish(dict(packet,seq=str(sequence)),(None,set(client.actions)))
        cp.snapshot()
        cp.step()
        assert cp.valid and cp.lastSeq == str(sequence), 'Fresh replay frame was not accepted'
    with patch.object(copilot,'Voice'), patch.object(threading.Thread,'start'), patch('atlas_key.AtlasKey'):
        cp = copilot.Cockpit(client,None,True)
    cp.voice.talking = cp.voice.neural.playing = False
    cp.provider,cp.available = 'openai',True
    frame(1)
    times = []
    def ask(text,key=''):
        started = time.perf_counter()
        cp.settings(dict(op='ask',text=text,display='a'*16,card=key))
        while cp.busy:
            assert time.perf_counter()-started < 3
            time.sleep(.0005)
        times.append((time.perf_counter()-started)*1000)
        return cp.caption

    with patch.object(copilot,'api',side_effect=mock_openai) as api, patch.object(client,'trigger') as trigger:
        ask('Preflight checklist')
        card = cp.cards.recent[0]['id']
        cp.settings(dict(op='checkItem',id=card,version=0,index=0,checked=True))
        ask('Fuel and shields')
        report = cp.cards.recent[0]['id']
        cp.settings(dict(op='pinAnswer',id=report,on=True))
        frame2 = dict(packet['ship']['flight']['instruments'],hydrogen_fuel=.55,quantum_fuel=.1)
        packet['ship']['flight']['instruments'] = frame2
        cp.prefs.data['assistance']='Display'
        frame(2)
        assert cp.snapshot()['advisory']
        assert 'down 25 percentage points' in ask('Compare this to now',report)
        assert 'Review shields' in ask('Resume checklist',report)
        assert cp.snapshot()['destination']['card']==card
        assert cp.settings(dict(op='activity'))['step']['done']==1
        for i in range(40):
            if i%10==0:
                frame(i+3)
            assert '135 metres' in ask('How fast are we going?')
        assert len(cp.cards.recent)==40 and len(cp.workspace.turns)<=12
        assert len(atlas.AnswerCards(True).pinned)==1 and not atlas.AnswerCards(False).pinned
        assert not cp.settings(dict(op='activity'))['step']
        cp.fresh = time.monotonic()-1
        cp.step()
        assert not cp.workspace.turns and not cp.snapshot()['advisory']
        assert 'No live' in ask('Fuel and shields')
        assert api.call_count==43  # fuel, compare, 40 speed questions, stale fuel
        frame(90)
        def registry_reply(endpoint,body):
            turn=json.loads(json.loads(body)['messages'][-1]['content'])
            if 'toolResults' in turn:
                assert turn['toolResults']['flight']['values']['speedMps']==135
                result={'reply':'Flight report verified.'}
            else:result={'tools':['flight']}
            return {'choices':[{'message':{'content':json.dumps(result)}}]}
        api.side_effect=registry_reply
        assert 'Flight report verified' in ask('Inspect flight data')
        assert api.call_count==45
        trigger.assert_not_called()
    samples = sorted(times[4:44])
    print(f'Mocked AI query to idle, 40 samples, median {statistics.median(samples):.2f} ms, p95 {samples[37]:.2f} ms')
    manager.commit()
    assert manager.previous()==old and manager.read()['active']==build
    assert manager.restore()==old and entries==startup(old)
    assert combat.Prefs(False).data['assistance']=='Off'
    assert atlas.Memory(False).notes==['Fixture note']
    assert any(manager.root.glob('*/retained/demo-atlas-pins.json'))
    with closing(sqlite3.connect(data/'flights.sqlite')) as db:
        assert db.execute('SELECT value FROM history').fetchall()==[(316,)]
    print('PASS clean profile, upgrade, Atlas replay, local rollback and retained data')


if __name__=='__main__':
    with TemporaryDirectory() as root:
        check(Path(root).resolve(), '--staged' in sys.argv)
