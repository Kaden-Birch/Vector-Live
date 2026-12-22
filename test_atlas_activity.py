"""Local objective, alert priority, privacy and event lifetime checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from test_atlas_integration import mock_openai
from unittest.mock import patch
import atlas_activity as activity
import combat
import copilot
import storage
from test_atlas_dialogue import cockpit


def transitions():
    a=activity.Activity()
    options={'assistance':'Display and voice','low':15}
    job=dict(title='Salvage',objective='Scan',completed=1,total=3,ends=1301000)
    x=dict(quantum_fuel=.6)
    packet=dict(flying=True,ship=dict(flight=dict(instruments=x)),contract=job)
    def tick(t,events=(),seat='seat'):
        a.sample(packet,seat,events,{},t,1000+t,options)
    tick(0)
    assert not a.history and a.job['progress']=='1 of 3'
    tick(2)
    assert 'five minutes' in a.speak(2,options)
    assert not a.speak(3,options)
    x['quantum_fuel']=.14
    tick(4)
    assert 'fuel low' in a.speak(4,options)
    tick(5)
    assert not a.speak(5,options) and len(a.history)==2
    x['quantum_fuel']=.5
    tick(6)
    assert not a.visible(6,options)
    x['quantum_fuel']=.14
    tick(7)
    assert not a.visible(7,options)
    job['objective']='Return'
    tick(30)
    assert a.visible(30,options) and a.job['goal']=='Return'
    assert not a.speak(39,options)
    tick(43)
    assert not a.visible(43,options)
    a.disconnect()
    tick(44)
    assert not a.notice
    job['objective']='Dock'
    tick(100,['Missile warning'])
    assert not a.notice
    options['missionVoice']=True
    job['objective']='Unload'
    tick(110)
    assert not a.notice
    options['missionVoice']=False
    options['assistance']='Off'
    job['objective']='Deliver'
    tick(130)
    assert not a.notice
    options['assistance']='Display'
    job['objective']='Leave'
    tick(140)
    assert a.visible(140,options) and not a.speak(140,options)
    tick(141,seat='other')
    assert not a.notice
    x['quantum_fuel']=.7
    tick(150)
    options['muted']=['fuel']
    x['quantum_fuel']=.01
    tick(151)
    assert not a.notice
    tick(152,['Quantum exit'])
    assert a.visible(152,options)['text'].startswith('Out of quantum')
    for i in range(50):tick(155+i,['Hit'])
    assert len(a.history)==32
    assert a.view(220,[],False)['job'] is None


def voice_gate():
    cp=cockpit()
    cp.prefs.data.update(assistance='Display and voice',style='Professional')
    cp.voice.enabled=True
    cp.stamp=0
    cp.voice.say.reset_mock()
    cp.activity.disconnect()
    def frame(value):
        p=cp.client.packet.copy()
        p.update(flying=True,seq=str(int(p.get('seq') or 0)+1))
        p['ship']['flight']['instruments']['quantum_fuel']=value
        cp.client.publish(p,(None,set(cp.client.actions)))
        cp.lastFrame=None  # Synthetic frames can share a Windows clock tick.
        cp.step()
    with patch.object(cp.monitor,'sample',return_value=({}, {}, [], [])),patch.object(cp.rec,'sample'):
        frame(.65)
        cp.busy=True
        frame(.10)
        assert cp.snapshot()['advisory'] and not cp.voice.say.called
        cp.busy=False
        cp.pending=('gear up',copilot.CLOCK()+5,cp.identity(),False)
        frame(.10)
        assert not cp.voice.say.called
        cp.pending=None
        frame(.10)
        frame(.09)
        cp.voice.say.assert_called_once()
        assert 'Quantum fuel low' in cp.voice.say.call_args.args[0]
        cp.settings(dict(op='activity',action='pause'))
        assert not cp.snapshot()['advisory']


def integration():
    cp=cockpit()
    assert cp.prefs.data['assistance']=='Off'
    cp.mem.notes=['Local note']
    assert cp.settings(dict(op='notes'))==['Local note']
    try:cp.settings(dict(op='notes'),remote=True)
    except ValueError:pass
    else:raise AssertionError('Remote notes access')
    cp.mem.notes=[]
    cp.prefs.edit('style','Silent')
    cp.settings(dict(op='set',key='speak',value=True))
    assert cp.voice.enabled and combat.Prefs(True).data['style']=='Professional'
    cp.settings(dict(op='set',key='speak',value=False))
    assert not cp.voice.enabled and not combat.Prefs(True).data['voice']['speak']
    cp.settings(dict(op='set',key='speak',value=True))
    def ask(text):
        cp.answer(text,cp.identity())
        return cp.caption
    def view(**kwargs):
        return cp.settings(dict(op='activity',**kwargs))
    with patch.object(copilot,'api',side_effect=mock_openai) as api,patch.object(cp,'execute') as execute:
        ask('Open preflight checklist')
        assert 'Check fuel' in ask("What's next?")
        track=view()['step']
        for i in range(3):
            cp.settings(dict(op='checkItem',id=track['id'],version=i,index=i,checked=True))
        assert view()['step'] is None
        assert 'completed' in ask('Catch me up')
        ask('Approach checklist')
        assert view(action='release',id=track['id'])['step']
        assert not view(action='release',id=view()['step']['id'])['step']
        assert view(action='pause')['paused']==600
        assert not view(action='resume')['paused']
        cp.valid=False
        assert 'fresh telemetry' in ask('Next step')
        cp.forget()
        assert not view()['events']
        assert api.called
        execute.assert_not_called()
    cp.prefs.edit('assistance','Display')
    assert combat.Prefs(True).data['assistance']=='Display'
    try:cp.prefs.edit('assistance','invalid')
    except ValueError:pass
    else:raise AssertionError('invalid setting accepted')


if __name__=='__main__':
    transitions()
    with TemporaryDirectory() as path, patch.object(storage,'DATA',Path(path)), patch.object(combat,'ROOT',Path(path)):
        integration()
        voice_gate()
    print('Atlas activity, priorities, active checklist and settings passed')
