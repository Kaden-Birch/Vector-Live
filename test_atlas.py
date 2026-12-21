"""No network, voice, or hardware needed."""
import json,time,tempfile
from pathlib import Path
from unittest.mock import patch
import copilot,atlas
from bridge import Client,decode
from replay import Replay

def run(root):
    sim=Replay();sim.phase=5
    p=decode(sim.frame(),{})
    s=p['ship'];s['name']='PRIVATE SHIP';p['location']=['SECRET PORT']
    st=s['flight']['state'];x=s['flight']['instruments']
    client=Client('SECRET PASSPHRASE',True)
    def send():
        client.publish(p,(None,set(client.actions)))
        cp.step();cp.snapshot()
    def ask(text):
        cp.answer(text,cp.identity())
        return cp.caption
    def response(d):
        return {'choices':[{'message':{'content':json.dumps(d)}}],'usage':{'total_tokens':123}}
    with patch.object(copilot,'Voice'),patch.object(copilot.threading.Thread,'start'),patch.object(copilot,'api') as api,patch.object(client,'trigger',return_value='Accepted') as trigger:
        cp=copilot.Cockpit(client,None,True);cp.mem.path=root/'notes.json';cp.mem.notes=[];send()
        assert not cp.wake.proc and cp.clip is None
        cp.provider='openai'
        cp.available=False
        ask('Give me advice on this situation')
        assert not api.called
        cp.available=True  # Mock provider is configured for the remaining API tests.
        assert 'PRIVATE SHIP' in ask('ship report')
        ask('Remember that I prefer short replies')
        assert cp.mem.path.is_file()
        assert 'PRIVATE SHIP' in ask('status')
        assert not api.called
        api.return_value=response({'reply':'{location} {status}'})
        assert 'SECRET PORT' in ask('Tell me our location and current ship condition')
        api.return_value=response({'reply':'{shield} No need to disengage yet.','cases':[{'field':'shield','value':30,'op':'<=','reply':'{shield} Fall back.'}]})
        s['shields']['level']=.19;send()
        assert '19 percent. Fall back' in ask('What if my shields are below thirty?')
        payload=api.call_args.args[1]
        assert b'PRIVATE SHIP' not in payload and b'SECRET' not in payload and b'94 percent' not in payload
        assert b'short replies' in payload and b'our location' in payload
        assert cp.mem.tokens==246
        api.return_value=response({'command':'confirm'})
        try:ask('go ahead')
        except ValueError:pass
        else:raise AssertionError('AI confirmation')
        api.return_value=response({'jobs':[{'when':'liftoff','task':'gear up'},{'when':'altitude','value':15000,'op':'>=','task':'quantum mode'}]})
        ask('gear after takeoff, quantum at fifteen kilometres')
        assert len(cp.mem.jobs)==2
        n=api.call_count;t=time.monotonic()+4
        st['is_landed']=False
        cp.watch_jobs(p,t);cp.watch_jobs(p,t+2);assert not cp.pending
        cp.seen=t+3.1;cp.watch_jobs(p,t+3.1);assert cp.pending[0]=='gear up' and not trigger.called
        cp.answer('confirm',cp.identity(),True);assert not trigger.called
        ask('confirm');assert trigger.call_count==1
        st['gear']=1;send()
        cp.seen=t+7;x["altitude"]=14999;cp.watch_jobs(p,t+6);assert not cp.pending
        x['altitude']=15000;cp.watch_jobs(p,t+7);assert cp.pending[0]=='quantum mode'
        ask('cancel');assert trigger.call_count==1 and api.call_count==n
        ask('departure plan');assert cp.mem.jobs
        client.last-=2;cp.step()
        assert not cp.mem.jobs and not cp.pending
        cp.forget();assert not cp.mem.path.exists() and not cp.mem.context
        j=atlas.check_job(dict(when='radar',op='<=',value=200,task='reminder',message='Look down'),p,[],1)
        x['radar_altitude']=0;assert not atlas.due(j,p,3)
        x['radar_altitude']=80;assert atlas.due(j,p,4)
        with patch.object(cp.worker,'join'):cp.close()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:run(Path(d))
    print('Atlas memory, context privacy, local advice, conditional queue and confirmation PASS')
