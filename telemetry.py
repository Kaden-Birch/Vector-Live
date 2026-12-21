"""Star Citizen protocol, connection and decoding. Independent of UI and devices."""
import threading, time
from collections import deque
from storage import ROOT, notify
from journey import Journey
from actions import ACTIONS
import grpc
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.json_format import MessageToDict

pool=descriptor_pool.DescriptorPool()
for desc in descriptor_pb2.FileDescriptorSet.FromString((ROOT/'telemetry.pb').read_bytes()).file:
    pool.Add(desc)
NS='sc.game.telemetry.v1.'
def msg(name):
    return message_factory.GetMessageClass(pool.FindMessageTypeByName(NS+name))
def rpc(name): return '/'+NS+'GameTelemetryService/'+name
def encode(m): return m.SerializeToString()
def plain(m):
    return MessageToDict(m,preserving_proto_field_name=True,use_integers_for_enums=True,
                         always_print_fields_with_no_presence=True)
def decode(frame,cache):
    actor=frame.actor
    a=actor.state
    c=a.tracked_contract
    if not a.HasField('tracked_contract') or cache.get('revision')!=c.revision:
        cache.clear()
    if c.HasField('details'):
        details=c.details
        cache.update(revision=c.revision,contract=dict(title=details.title,objective=details.current_objective.text,giver=details.giver_name,
                    ends=details.ends_at_unix_ms if details.HasField("ends_at_unix_ms") else None,
                    completed=details.objectives_completed,total=details.objectives_total))
    present=frame.vehicle.HasField('state')
    status={1:'ON FOOT',2:'EVA',3:'SEATED'}.get(a.locomotion,'PERSONAL' if actor.HasField('vitals') else 'NO VEHICLE')
    data=dict(seated=a.locomotion==3,seq=str(frame.header.sequence) if frame.HasField('header') else None,
        flying=frame.game.state==3 and not frame.game.menu_open and a.crew_role==1 and a.locomotion==3,
        hasFeedback=frame.HasField("force_feedback"),feedback=plain(frame.force_feedback),gunfire=frame.force_feedback.gunfire,shaker=frame.force_feedback.stick_shaker,status='LIVE' if present else status,
        vitals=plain(actor.vitals) if actor.HasField('vitals') else {},
        env=plain(actor.environment) if actor.HasField('environment') else {},
        location=[l.display_name for l in a.location.hierarchy if l.display_name],
        jurisdiction=a.location.jurisdiction.display_name,seat=a.seat_name,role=a.crew_role,
        safe=a.location.armistice_zone if a.HasField('location') else None,
        crime=a.crime_stat if actor.HasField('state') else None,
        contract=cache.get('contract',{}))
    if present:
        data['ship']=plain(frame.vehicle.state)
        from flight import range_for
        data['rangeHint']=range_for(data['ship'])
        if frame.HasField('weapons'): data['weapons']=plain(frame.weapons)
    return data
def feedback_channels(packet):
    # Default-valued protobuf messages alone are not evidence of a working feed.
    found=set()
    if packet.get('gunfire',0)>0:found.add('Recoil')
    if packet.get('shaker',0)>0:found.add('Shaker')
    for name in ('angular','linear'):
        axes=(packet.get('feedback') or {}).get(name) or {}
        if any(axis.get(k,0)>0 for axis in axes.values() if isinstance(axis,dict) for k in ('resistance','damping')):
            found.add(name.title())
    return found

class Client:
    actions=ACTIONS
    def supports(self,name):
        with self.lock:return bool(self.session and name in self.session[1])
    def __init__(self,phrase,controls,address='127.0.0.1:2942'):
        self.stop_event=threading.Event();self.epoch=0;self.stream=None;self.channels=set();self.channel_ship=None
        self.address=address
        self.md=(('authorization','Bearer '+phrase),) if phrase else ()
        self.controls=controls
        self.lock=threading.Lock()
        self.last=0
        self.packet={'status':'CONNECTING'}
        self.session=None
        self.raw=None
        self.frames=deque(maxlen=256);self.sent=0;self.journey=Journey()
    def configure(self,phrase,controls):
        with self.lock:
            self.controls=controls;self.epoch+=1;self.channels.clear()
            self.md=(('authorization','Bearer '+phrase),) if phrase else ()
            call=self.stream
            self.frames.clear();self.session=self.raw=None;self.last=0;self.journey=Journey()
            self.packet={'status':'CONNECTING' if phrase else 'SET GAME SECRET'}
        if call:call.cancel()
    def publish(self,payload,session=None,epoch=None):
        with self.lock:
            if epoch is not None and epoch!=self.epoch:return
            ship=payload.get('ship') or {}
            key=(ship.get('class_name') or ship.get('name'),payload.get('seat'))
            if not session or not ship or key!=self.channel_ship:
                self.channels.clear()
                self.channel_ship=key
            if bool(session)!=bool(self.session):
                notify('Telemetry','Connected' if session else 'Disconnected')
            if session and ship:self.channels.update(feedback_channels(payload))
            self.packet=payload
            self.last=time.monotonic()
            if session:self.frames.append(self.last)
            else:self.frames.clear()
            self.session=session
            if not session:self.raw=None
    def snapshot(self,stamp=False):
        with self.lock:
            if self.session and time.monotonic()-self.last>2: return {'status':'STALE • RETRYING'}
            result=self.packet.copy()
            result['channels']=sorted(self.channels)
            if stamp:result['_sample_time']=self.last
            if self.session and result.get('ship'):
                result['allowed']=[j for j,a in enumerate(ACTIONS) if a in self.session[1]]
                result['controls']=self.controls
            return result
    def trigger(self,n,ship):
        with self.lock:
            now=time.monotonic()
            current=self.packet.get('ship',{})
            if not self.session or now-self.last>2 or not current or current.get('class_name')!=ship:
                return 'No current ship'
            channel,allowed=self.session
            if not self.controls or type(n)!=int or not 0<=n<len(ACTIONS) or ACTIONS[n] not in allowed:
                return 'Unavailable'
            if now-self.sent<.35:return 'Wait before next command'
            self.sent=now
        try:
            call=channel.unary_unary(rpc('TriggerGameAction'),encode,msg('TriggerGameActionResponse').FromString)
            response=call(msg('TriggerGameActionRequest')(action_name=ACTIONS[n]),metadata=self.md,timeout=1.4)
            return {1:'Accepted',2:'Unknown action',3:'Inactive in this mode',4:'Rate limited',5:'Failed',6:'Hold unavailable',7:'Filtered'}.get(response.status,'No confirmation')
        except (grpc.RpcError,ValueError):return 'Unconfirmed • check ship'
    def close(self):
        self.stop_event.set()
        with self.lock:
            self.epoch+=1
            stream=self.stream
            self.session=self.stream=None
        if stream:
            stream.cancel()
    def run(self):
        while not self.stop_event.is_set():
            with self.lock:epoch=self.epoch;md=self.md
            if not md:
                self.publish({'status':'SET GAME SECRET'},epoch=epoch);self.stop_event.wait(.3);continue
            reason='STREAM CLOSED'
            try:
                with grpc.insecure_channel(self.address,options=[('grpc.enable_http_proxy',0),('grpc.enable_retries',0)]) as channel:
                    ready=grpc.channel_ready_future(channel)
                    deadline=time.monotonic()+3
                    while not ready.done() and time.monotonic()<deadline:
                        if self.stop_event.wait(.05) or epoch!=self.epoch:
                            ready.cancel()
                            break
                    if self.stop_event.is_set() or epoch!=self.epoch:continue
                    ready.result(timeout=0)
                    allowed=set()
                    if self.controls:
                        query=channel.unary_unary(rpc('ListTriggerableActions'),encode,msg('ListTriggerableActionsResponse').FromString)
                        try:
                            allowed={a.action_name for a in query(msg('ListTriggerableActionsRequest')(),metadata=md,timeout=2).actions}
                        except grpc.RpcError as error: print('Actions unavailable:',error.code().name)
                    stream=channel.unary_stream(rpc('TelemetryStream'),encode,msg('TelemetryStreamResponse').FromString)
                    call=stream(msg('TelemetryStreamRequest')(),metadata=md)
                    with self.lock:
                        if self.stop_event.is_set() or epoch!=self.epoch:call.cancel();continue
                        self.stream=call
                    active=[time.monotonic()]
                    def watch(c=call,stamp=active):
                        while c.is_active():
                            if time.monotonic()-stamp[0]>5:
                                c.cancel()
                                return
                            time.sleep(.5)
                    threading.Thread(target=watch,daemon=True).start()
                    prev=0; cache={}
                    for frame in call:
                        now=time.monotonic()
                        active[0]=now
                        if now-prev>=.018 or frame.events.events or frame.actor.state.tracked_contract.HasField('details'):
                            prev=now
                            with self.lock:
                                if epoch!=self.epoch:break
                                self.raw=frame;self.journey.sample(frame,now)
                            self.publish(decode(frame,cache),(channel,allowed),epoch)
            except grpc.FutureTimeoutError: reason='WAITING FOR GAME'
            except grpc.RpcError as err:
                reason={'UNAUTHENTICATED':'CHECK PASSPHRASE','PERMISSION_DENIED':'ACCESS DENIED','UNIMPLEMENTED':'API MISMATCH'}.get(err.code().name,err.code().name)
            except Exception:
                notify('Telemetry','Fault')
                reason='TELEMETRY ERROR'
            self.publish({'status':reason},epoch=epoch)
            self.stop_event.wait(2)

