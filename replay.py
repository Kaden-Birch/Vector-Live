"""Offline fixture. Uses the same gRPC methods on a random loopback port."""
from concurrent.futures import ThreadPoolExecutor
import time,math,grpc
from telemetry import msg,NS,ACTIONS,encode

class Replay:
    def __init__(self):
        self.begin=time.monotonic()
        self.phase=None
        self.toggles=[False]*9
        self.commands=[]
    def frame(self):
        t=time.monotonic()-self.begin
        phase=self.phase if self.phase is not None else int(t/10)%11
        scene=phase
        if phase>=11:phase=0
        frame=msg('TelemetryStreamResponse')()
        frame.game.state=3
        frame.actor.state.crew_role=1
        frame.actor.vitals.health.current=95
        frame.actor.vitals.health.max=100
        v=frame.actor.vitals
        v.oxygen.current=98;v.oxygen.max=100
        v.hunger.current=68;v.hunger.max=100
        v.thirst.current=43;v.thirst.max=100
        v.body_temperature.current=36.8
        v.heart_rate=86+int(5*math.sin(t))
        v.gravity=0 if phase==10 else .84
        v.pressure=0 if phase==10 else .95
        env=frame.actor.environment
        env.breathable_atmosphere=phase!=10
        env.external_temperature=-43 if phase==10 else 15.6
        a=frame.actor.state
        a.locomotion={7:1,10:2}.get(phase,3)
        for place in ['Stanton','microTech','New Babbage' if phase!=10 else 'Orbit']:
            a.location.hierarchy.add(display_name=place)
        a.location.jurisdiction.display_name='microTech'
        a.location.armistice_zone=phase==7
        a.tracked_contract.revision=1
        d=a.tracked_contract.details
        a.uec_balance=145000+int(t//20)*250
        d.ends_at_unix_ms=int((time.time()+max(0,90-t%120))*1000)
        d.giver_name='Station Logistics'
        d.title='Priority delivery'
        d.current_objective.text='Collect the package at the spaceport.'
        d.objectives_completed=1+int(t%120>15);d.objectives_total=3
        if d.objectives_completed==2:d.current_objective.text='Deliver the package to Port Tressler.'
        if phase in (7,10):return frame
        kind={8:2,9:3}.get(phase,1)
        if phase in (8,9):phase=3
        ship=frame.vehicle.state
        ship.name='REPLAY / TEST VEHICLE'
        ship.class_name='demo'+str(kind)
        ship.manufacturer='Roberts Space Industries'
        if scene==13:
            ship.manufacturer='Drake Interplanetary'
            ship.class_name='DEMO_DRAKE'
            ship.name='DRAKE / REPLAY'
        ship.type=kind
        if kind>1:ship.name=['','','TEST ROVER','TEST GRAVLEV'][kind]
        frame.weapons.weapons.add(name='Test repeater',ready_to_fire=True,is_powered=True)
        if scene in (18,19,20):
            phase=6
            del frame.weapons.weapons[:]
            frame.weapons.preset_name=['Cannon pair','Repeaters','Mixed battery'][scene-18]
            for n in [['M6A Cannon']*2,['CF-337 Panther Repeater']*4,['10-Series Greatsword Cannon']*2+['CF-337 Panther Repeater']*2][scene-18]:
                frame.weapons.weapons.add(name=n,ready_to_fire=True,is_powered=True,contained_in_preset=True)
            frame.force_feedback.gunfire=.95 if t%6<4 else 0
            frame.force_feedback.angular.x.resistance=.38
            frame.force_feedback.linear.y.damping=.19
            frame.weapons.countermeasures.add(type=2,amount=5)
        frame.weapons.countermeasures.add(type=1,amount=18)
        ship.health=.98
        ship.shields.level=.94
        ship.shields.faces.extend([1,.88,.92,.96])
        ship.power.engines=ship.power.powerplants=ship.power.weapons=ship.power.shield_generators=True
        ship.master_mode.mode=1 if phase in (0,1,2) else 2
        ship.lights_enabled=not self.toggles[2]
        ship.doors.open_state=1 if self.toggles[3] else 2
        ship.doors.lock_state=1 if self.toggles[4] else 2
        f=ship.flight
        f.state.gear=3 if (phase in (4,5))!=self.toggles[0] else 1
        f.state.vtol=3 if self.toggles[1] else 1
        f.state.is_landed=phase==5
        f.settings.ifcs_coupled.enabled=f.settings.ifcs_coupled.active=True
        f.settings.ifcs_speed_limiter.enabled=True
        f.settings.ifcs_speed_limiter.active=self.toggles[5]
        x=f.instruments
        x.heading=270
        x.hydrogen_fuel=.82
        x.quantum_fuel=.67
        x.g_meter.current=1.4
        x.boost.reserves=.86
        x.speed=[1124,230,5000,180,14,0,222][phase]
        if phase in (3,4,5):
            x.atmospheric_density=.012
            x.altitude=2400
            x.radar_altitude=75
            x.vertical_speed_indicator=0 if phase==5 else 5*math.sin(t)
        ship.annunciators.misl=5 if phase==6 else 1
        q=ship.quantum_travel
        q.state={1:3,2:4}.get(phase,2)
        if phase in (1,2):
            q.destination.display_name='Port Tressler'
            q.spool_ratio=q.calibration_ratio=min(1,t%8/7) if phase==1 else 1
        if phase==2:
            q.eta_seconds=8-t%8
            q.remaining_distance_m=q.eta_seconds*5e8
        if scene in (11,13):
            z=t%10
            x.speed=100+min(3,max(0,z-1))*60-min(3,max(0,z-5))*60
            x.boost.engaged=1<z<2
            x.g_meter.current=1+min(8,z)
        if scene==14:
            z=t%14
            ship.name='RSI Constellation / REPLAY'
            ship.class_name='DEMO_Constellation'
            f.state.gear=3
            f.state.is_landed=z<2 or z>=12
            x.atmospheric_density=.012
            x.altitude=250
            x.radar_altitude=max(0,min(24,(z-2)*8,(12-z)*6))
            x.vertical_speed_indicator=8 if 2<=z<5 else -6 if 8<z<12 else 0
            x.speed=max(0,min(50,(z-2)*14,(12-z)*14))
        if scene==12:
            z=t%6
            ship.shields.level=.94 if z<1 else .42 if z<2 else 0
            ship.shields.faces[:]=[ship.shields.level]*4
            if z>4:ship.health=.75
        if scene==27:
            z=t%24
            ship.class_name='VECTOR_DAMAGE';ship.name='VECTOR / DAMAGE'
            ship.health=[1,.74,.48,.21,.14,.86][int(z//4)]
            ship.shields.faces[:]=[1,max(0,1-z/8),.86,.75]
            ship.shields.level=sum(ship.shields.faces)/4
            ship.annunciators.hit=5 if 3<z<4 else 1
        if scene==3:
            x.g_meter.current=1+8*(.5-.5*math.cos(t))
        if scene==17:
            z=max(0,t-16)
            f.state.is_landed=z==0
            f.state.gear=1 if self.toggles[0] else 3
            x.altitude=1000+z*700;x.radar_altitude=z*700
            x.speed=x.vertical_speed_indicator=700 if z else 0
            x.atmospheric_density=.01
        if scene==16:
            z=t%21
            ship.manufacturer='Drake Interplanetary';ship.name='DRAKE / POWER TEST';ship.class_name='DEMO_DRAKE'
            st=ship.power
            st.powerplants=2<=z<15
            st.coolers=st.life_support=2.4<=z<15
            st.sensors=3<=z<15
            st.engines=3.6<=z<14
            st.weapons=st.shield_generators=4.2<=z<14
            f.state.gear=3;f.state.is_landed=True
            x.speed=x.vertical_speed_indicator=x.radar_altitude=0
            x.atmospheric_density=.8
        if scene==15:
            z=t%48;u=max(0,1-z/40)
            f.state.gear=1 if self.toggles[0] else 3
            f.state.is_landed=z>=40
            x.atmospheric_density=.9;x.altitude=2400+600*u*u
            x.radar_altitude=600*u*u;x.vertical_speed_indicator=-30*u
            x.speed=math.hypot(30*u,60*u*u)
        if kind>1:
            x.speed=18 if kind==2 else 33
            x.radar_altitude=0 if kind==2 else 2.6
        if scene in (21,22,23):
            ship.name=['KESTREL / TEST','HAULER / TEST','SCOUT / TEST'][scene-21]
            ship.class_name='DEMO_'+['KESTREL','HAULER','SCOUT'][scene-21]
            z=t%20
            x.heading=180+37*math.sin(z*1.25) if z<10 else 180
            x.vertical_speed_indicator=35*math.sin(z*1.9) if z<10 else 0
            x.speed=220+40*math.sin(z) if z<10 else 220
            x.boost.engaged=3<z<5
            f.state.vtol=3 if 11<z<14 else 1
            f.state.gear=3 if 11<z<14 else 1
            loss=max(0,min(1,(z-2)*2,(13-z)/5))
            levels=[[.98,.86,1-loss,.64],[1-loss,.85],[1-loss]][scene-21]
            del ship.shields.faces[:]
            ship.shields.faces.extend(levels)
            ship.shields.level=sum(levels)/len(levels)
        if scene in (24,25,26):
            ship.class_name={24:'VECTOR_TRAINER',25:'VECTOR_DEFENCE',26:'VECTOR_MIXER'}[scene]
            ship.name=ship.class_name.replace('_',' / ')
            ship.power.shield_emitters=True
            ship.master_mode.mode=2
            x.atmospheric_density=.035
            x.hydrogen_fuel=.88-.00042*(t%600)
            if scene==24:
                z=t%12
                x.speed=310+60*min(z,3)-60*max(0,min(3,z-6))
                x.vertical_speed_indicator=-40+20*min(1.5,max(0,z-6))-20*min(1.5,max(0,z-9))
                x.radar_altitude=1800-(t%36)*34
                x.g_meter.current=3.8 if z<3 else 1.1
            if scene==25:
                z=t%26
                x.g_meter.current=6
                x.speed=360
                x.boost.engaged=4<z<6
                ship.annunciators.misl=5 if 1<z<2 else 1
                ship.annunciators.hit=5 if 3<z<13 else 1
                loss=min(1,max(0,(z-2)/9,(0))) if z<14 else max(0,1-(z-14)/10)
                ship.shields.faces[:]=[1-.48*loss,1-loss,1-.24*loss,1-.36*loss]
                ship.shields.level=sum(ship.shields.faces)/4
                ship.health=.98-.14*min(1,max(0,(z-10)/3))
            if scene==26:
                z=t%24
                f.state.is_landed=z<4 or z>=21
                f.state.gear=3 if z<5 or z>17 else 1
                f.state.vtol=2 if 4<z<5 else 3 if 5<=z<9 else 4 if 9<=z<10 else 1
                x.speed=0 if f.state.is_landed else min((z-4)*58,350,(21-z)*58)
                x.g_meter.current=7 if 10<z<15 else .7
                x.boost.engaged=6<z<10
                x.vertical_speed_indicator=-38 if 15<z<20 else 0
                x.radar_altitude=0 if f.state.is_landed else min(220,(21-z)*38)
                ship.shields.level=1 if z<11 or z>18 else .6 if z<13 else 0
                ship.shields.faces[:]=[ship.shields.level]*4
                ship.health=1 if z<14 or z>21 else .39
                ship.annunciators.misl=5 if 10<z<11 else 1
        return frame
    def check(self,ctx):
        if dict(ctx.invocation_metadata()).get('authorization')!='Bearer fixture':
            ctx.abort(grpc.StatusCode.UNAUTHENTICATED,'')
    def stream(self,req,ctx):
        self.check(ctx)
        while ctx.is_active():
            yield self.frame()
            time.sleep(.05)
    def actions(self,req,ctx):
        self.check(ctx)
        r=msg('ListTriggerableActionsResponse')()
        for a in ACTIONS:r.actions.add(action_name=a)
        return r
    def press(self,req,ctx):
        self.check(ctx)
        j=ACTIONS.index(req.action_name)
        if req.action_name=='v_set_quantum_mode':self.phase=1
        elif j>=9:
            i=(j-9)//2
            self.toggles[i]=(j%2==1)!=[self.phase in (4,5,15,17),False,True,False,True][i]
        else:self.toggles[j]=not self.toggles[j]
        self.commands.append(j)
        return msg('TriggerGameActionResponse')(status=1)
def start(fixture=None):
    m=fixture or Replay()
    server=grpc.server(ThreadPoolExecutor(8))
    def route(name,func,stream=False):
        make=grpc.unary_stream_rpc_method_handler if stream else grpc.unary_unary_rpc_method_handler
        return make(func,request_deserializer=msg(name+'Request').FromString,response_serializer=encode)
    server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler(NS+'GameTelemetryService',{
        'TelemetryStream':route('TelemetryStream',m.stream,True),
        'TriggerGameAction':route('TriggerGameAction',m.press),
        'ListTriggerableActions':route('ListTriggerableActions',m.actions)}),))
    port=server.add_insecure_port('127.0.0.1:0')
    server.start()
    return server,'127.0.0.1:'+str(port)
