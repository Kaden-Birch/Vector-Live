"""Read-only Atlas tools. No network, command dispatch or retained telemetry."""
from dataclasses import dataclass
from math import isfinite
from logbook import approach
import atlas_uex, atlas_reference, atlas_history
from atlas_registry import FRESH_SECONDS, Parameter, Registry, Result, Tool, unavailable


def number(value):
    return value if type(value) in (float, int) and isfinite(value) else None


def label(value):
    return ' '.join(value.split())[:120] if isinstance(value, str) else ''


def fraction(value):
    if number(value) is not None and 0 <= value <= 1:
        return value


def gauge(g):
    current, maximum = number(g.get('current')), number(g.get('max'))
    if current is not None and maximum and maximum > 0:
        return fraction(current / maximum)


def levels(items):
    return ' '.join(f'{name} {round(value*100)} percent.' if value is not None
                    else f'{name} unavailable.' for name, value in items)


@dataclass(frozen=True)
class Situation:
    source: str
    age: float
    packet: dict
    landing: dict
    deceleration: float = 0
    now: float = 0
    samples: tuple = ()
    events: tuple = ()
    history_start: float | None = None
    events_dropped: float | None = None

    @classmethod
    def capture(cls, packet, now, advanced, valid, replay, limit, deceleration=0, samples=()):
        age = now - min(packet.get('_sample_time', 0), advanced)
        fresh = valid and 0 <= age < FRESH_SECONDS
        return cls('Replay' if replay else 'Live', age, packet if fresh else {},
                   approach(packet, limit) if fresh and packet.get('ship') else {}, deceleration, now, tuple(samples) if fresh else ())

    @property
    def ship(self):
        return self.packet.get('ship', {})

    @property
    def instruments(self):
        return self.ship.get('flight', {}).get('instruments', {})

    @property
    def reserves(self):
        return [('Hydrogen', fraction(self.instruments.get('hydrogen_fuel'))),
                ('Quantum fuel', fraction(self.instruments.get('quantum_fuel')))]

    @property
    def integrity(self):
        return [('Shields', fraction(self.ship.get('shields', {}).get('level'))),
                ('Hull', fraction(self.ship.get('health')))]

    @property
    def vitals(self):
        data = self.packet.get('vitals', {})
        return [(key.title(), gauge(data.get(key, {}))) for key in ('health', 'oxygen')]


def objective(ctx):
    tracker = ctx.packet.get('contract', {})
    task = label(tracker.get('objective'))
    title = label(tracker.get('title'))
    if task:
        return 'Tracked objective. ' + task.rstrip('.') + '.'
    return (title + '. ' if title else '') + 'No current objective reported.'


def transit(ctx):
    drive = ctx.ship.get('quantum_travel', {})
    state = drive.get('state')
    if state not in (3, 4):
        return 'No active quantum leg reported.'
    name = label(drive.get('destination', {}).get('display_name'))
    lead = 'Aligning' if state == 3 else 'In transit'
    eta = number(drive.get('eta_seconds'))
    info = lead + (' to ' + name if name else ', destination unknown') + '.'
    if state == 4:
        info += f' Estimated arrival in {round(eta)} seconds.' if eta and eta > 0 else ' ETA unavailable.'
    return info


def descent(ctx):
    a = ctx.landing
    if a.get('land'):
        return 'Already landed.'
    if a.get('height') is None or a.get('vs') is None:
        return 'I need radar altitude and vertical speed to assess descent.'
    if not a['eta']:
        return 'No sustained descent indicated.'
    warning = 'Gear up. ' if a['warning'] == 'GEAR UP' else ''
    if -a['vs'] > a['limit']:
        warning += 'Descent exceeds the landing limit. '
    return warning + f"At this rate, about {a['eta']:.1f} seconds to ground level."


def brief(ctx):
    alerts = []
    indicators = ctx.ship.get('annunciators', {})
    for key, name in [('misl', 'Missile'), ('prox', 'Proximity'), ('hit', 'Impact')]:
        if (number(indicators.get(key)) or 0) >= 3:
            alerts.append(name + ' warning.')
    if ctx.landing.get('warning'):
        alerts.append(descent(ctx))
    for item, threshold in zip(ctx.vitals + ctx.integrity + ctx.reserves, (.3, .2, .25, .5, .2, .15)):
        if item[1] is not None and item[1] < threshold:
            alerts.append(levels([item]))
    if alerts:
        return ' '.join(alerts[:2])
    if ctx.ship.get('quantum_travel', {}).get('state') in (3, 4):
        return transit(ctx)
    if ctx.packet.get('contract', {}).get('objective'):
        return objective(ctx)
    return levels(ctx.integrity if ctx.ship else ctx.vitals)


def gauges(ctx, name):
    items = getattr(ctx, name)
    values = {key:round(value*100, 2) for key,value in items if value is not None}
    if not values:
        return unavailable('No current ' + name + ' readings.')
    return Result(levels(items), values, 'ok' if len(values)==len(items) else 'partial')


def positions(ctx):
    parts = ctx.packet.get('location')
    parts = [label(v) for v in parts[:5] if label(v)] if isinstance(parts, list) else []
    return Result(', '.join(parts), dict(areas=parts)) if parts else unavailable('Location unavailable.')


def ship_status(ctx):
    info = snapshot(ctx)
    values = {k:info[k] for k in ('shipClass','gear','landed') if info.get(k) is not None}
    for k,v in ctx.integrity:
        if v is not None:values[k] = round(v*100,2)
    if not values:return unavailable('No current ship readings.')
    return Result((values.get('shipClass') or 'Ship')+'. '+levels(ctx.integrity), values)


def flight(ctx):
    info = snapshot(ctx)
    values = {k:info[k] for k in ('speedMps','altitudeM','radarM','verticalMps') if info.get(k) is not None}
    if not values:return unavailable('Flight readings unavailable.')
    return Result('Current flight instruments.', values)


def systems(ctx):
    power = ctx.ship.get('power', {})
    values = {k:power[k] for k in ('engines','powerplants','shield_generators','weapons','coolers',
                                   'shield_emitters','sensors','life_support','gravity_generators')
              if type(power.get(k)) is bool}
    vtol = ctx.ship.get('flight', {}).get('state', {}).get('vtol')
    if type(vtol) is int and 1 <= vtol <= 4:
        values['vtol'] = ('off','deploying','on','retracting')[vtol-1]
    return Result('Reported power and VTOL states.',values) if values else unavailable('Systems unavailable.')


def environment(ctx):
    env = ctx.packet.get('env', {})
    vitals = ctx.packet.get('vitals', {})
    values = {}
    for name,value in (('externalC',env.get('external_temperature')),
                       ('bodyC',vitals.get('body_temperature',{}).get('current')),
                       ('heartBpm',vitals.get('heart_rate'))):
        if number(value) is not None and (value>0 or name=='externalC' and value!=0):
            values[name] = value
    for name in ('hunger','thirst'):
        level = gauge(vitals.get(name,{}))
        if level is not None:values[name+'Percent'] = round(100*level,2)
    if values and type(env.get('breathable_atmosphere')) is bool and env.get('external_temperature'):
        values['reportedBreathable'] = env['breathable_atmosphere']
    if not values:return unavailable('No reliable suit or environment data.')
    return Result('Reported suit and environment readings. Do not infer suit removal is safe.',values)


def warnings(ctx):
    flags = ctx.ship.get('annunciators', {})
    names = snapshot(ctx).get('reportedWarnings', [])
    if ctx.landing.get('warning'):names.append(ctx.landing['warning'])
    known = any(number(flags.get(k)) is not None for k in WARNING_NAMES)
    if not names and not known:return unavailable('Warning coverage unavailable.')
    return Result('Reported warnings only. Clearance unknown.', dict(active=names))


def shields(ctx):
    faces = ctx.ship.get('shields', {}).get('faces')
    if not isinstance(faces, (list,tuple)):return unavailable('Shield sectors unavailable.')
    labels = {1:('bubble',),2:('front','rear'),4:('front','rear','left','right')}.get(len(faces))
    if not labels:return unavailable('Unsupported shield layout.')
    values = {k:round(v*100,2) for k,v in zip(labels,faces) if fraction(v) is not None}
    if not values:return unavailable('Shield sectors unavailable.')
    return Result('Shield readings do not establish incoming fire direction or hull impact position.',
                  values, 'ok' if len(values)==len(labels) else 'partial')


def tracked(ctx):
    tracker = ctx.packet.get('contract', {})
    values = {k:label(tracker[k]) for k in ('title','objective') if label(tracker.get(k))}
    done,total = tracker.get('completed'),tracker.get('total')
    if type(done) is int and type(total) is int and 0 <= done <= total and total>0:
        values.update(completed=done,total=total)
    return Result(objective(ctx), values) if values else unavailable(objective(ctx))


def quantum(ctx):
    drive = ctx.ship.get('quantum_travel', {})
    if drive.get('state') not in (3,4):return unavailable(transit(ctx))
    values = dict(state='aligning' if drive['state']==3 else 'in transit')
    destination = label(drive.get('destination', {}).get('display_name'))
    if destination:values['destination'] = destination
    if drive['state']==4:
        for key,target in (('eta_seconds','etaSeconds'),('remaining_distance_m','remainingM')):
            value = number(drive.get(key))
            if value is not None and value>0:values[target] = value
    return Result(transit(ctx), values)


def stopping(ctx, speedMps=None, speedFactor=None):
    speed, rate = number(ctx.instruments.get('speed')), number(ctx.deceleration)
    if speedMps is not None:speed = speedMps
    if speed is None or speed < 0 or not rate or rate <= 0 or not ctx.ship:
        return unavailable('Insufficient braking data.')
    if speedFactor is not None:speed *= speedFactor
    seconds = speed/rate
    distance = speed*seconds/2
    if not isfinite(distance) or not isfinite(seconds):return unavailable('Invalid braking inputs.')
    values = dict(speedMps=speed, decelerationMps2=rate, stopSeconds=round(seconds,2), stopM=round(distance,2))
    return Result(f'At constant braking, about {seconds:.1f} seconds and {round(distance)} metres to stop.', values)


def ground(ctx, sinkMps=None):
    a = ctx.landing
    if a.get('land') or a.get('height') is None:return unavailable(descent(ctx))
    if sinkMps is None and not a.get('eta'):return unavailable(descent(ctx))
    sink = sinkMps if sinkMps is not None else -a['vs']
    seconds = a['height']/sink
    if not isfinite(seconds):return unavailable('Invalid descent inputs.')
    values = dict(heightM=a['height'], sinkMps=sink, groundSeconds=round(seconds,2),
                  limitMps=a['limit'], exceedsLimit=sink>a['limit'])
    summary = descent(ctx) if sinkMps is None else f'At the proposed sink rate, about {seconds:.1f} seconds to ground level.'
    return Result(summary+' Assumes constant descent over level terrain.', values)


def window(ctx, seconds, minimum):
    # Only consecutive samples from this seat, ending near the current frame.
    rows = []
    for t,reading in reversed(ctx.samples):
        if not 0 <= ctx.now-t <= seconds:break
        if rows and not 0 < rows[-1][0]-t <= 2:break
        if not rows and ctx.now-t>2:break
        rows.append((t,reading))
    if len(rows)<2 or ctx.now-rows[-1][0]<minimum:return []
    rows.reverse()
    return rows


def series(ctx, rows, key):
    # Samples already store percentages. Current gauges are fractions.
    values = [number(row.get(key)) for _,row in rows]
    current = dict(zip(('shield','hull','hydrogen','quantumfuel'),
                       (v for _,v in ctx.integrity+ctx.reserves)))[key]
    if current is None or any(v is None or not 0<=v<=100 for v in values):return []
    return values+[current*100]


def compare(ctx, windowSeconds=60):
    rows = window(ctx,windowSeconds,4)
    if not rows:return unavailable('Insufficient consecutive gauge samples.')
    changes = {}
    for key in ('shield','hull','hydrogen','quantumfuel'):
        values = series(ctx,rows,key)
        if values:changes[key] = round(values[-1]-values[0],2)
    if not changes:return unavailable('No comparable readings.')
    return Result('Net change over the observed interval, not proof of damage or cause.',
                  dict(observedSeconds=round(ctx.now-rows[0][0],1),changePoints=changes))


def extrapolate(ctx, key, minimum, seconds):
    rows = window(ctx,seconds,minimum)
    values = series(ctx,rows,key) if rows else []
    fuel = key=='hydrogen'
    if not values:return unavailable('Insufficient continuous samples.')
    elapsed = ctx.now-rows[0][0]
    change = values[0]-values[-1] if fuel else values[-1]-values[0]
    if change <= .1 or values[-1]==values[-3] or any((b>a if fuel else b<a) for a,b in zip(values,values[1:])):
        return unavailable('No consistent burn.' if fuel else 'No consistent shield recovery.')
    rate = change/elapsed
    remaining = values[-1] if fuel else 100-values[-1]
    return Result('Assumes the recent rate continues. Conditions may change.',
                  dict(observedSeconds=round(elapsed,1),pointsPerSecond=round(rate,5),
                       remainingSeconds=round(remaining/rate,1),currentPercent=round(values[-1],2)))


ALIASES = {
    'brief': ('brief me', 'what needs my attention', 'what s our situation',
                      'what is our situation', 'what should i do next', 'situation report'),
    'objective': ('current objective', 'what is my current objective',
                              'what s my objective', 'what is my objective', 'what is our objective', 'what s my mission', 'what is my mission'),
    'transit': ('where are we headed', 'when do we arrive', 'quantum eta', 'how long until arrival',
                          'quantum destination', 'quantum travel report', 'how long until we drop out of quantum'),
    'descent': ('am i coming in too fast', 'how long until touchdown', 'check my descent'),
    'braking': ('how long until we stop', 'how long to stop', 'braking estimate'),
    'reserves': ('fuel reserves', 'check my fuel', 'what s my fuel situation',
                                               'what is my fuel situation', 'quantum and hydrogen fuel',
                                               'quantum fuel report','hydrogen fuel report'),
    'integrity': ('ship integrity', 'check my shields'),
    'vitals': ('life support report', 'how is my oxygen'),
    'flight': ('flight instruments','flight report'),
    'shields': ('shield sectors','shield faces','check shield sectors'),
    'compare': ('compare readings','what changed','trend'),
    'recovery': ('shield recovery','how long until shields are full'),
    'endurance': ('endurance','hydrogen endurance','how long will our fuel last','how long will my fuel last'),
    'environment': ('suit environment','environment report'),
    'warnings': ('any warnings','active warnings'),
    'systems': ('power status','systems report'),
    'location': ('where are we','where am i','location'),
}


def tool(name, description, handler, units, **kwargs):
    return Tool(name, description, handler, ALIASES.get(name,()), units=units, **kwargs)


REGISTRY = Registry(
    *atlas_history.TOOLS, *atlas_uex.TOOLS, *atlas_reference.TOOLS,
    tool('brief', 'Highest priority warnings or situation summary',
         lambda c:Result(brief(c),{}), 'mixed', kind='summary'),
    tool('objective', 'Tracked objective and reported progress', tracked, 'counts'),
    tool('transit', 'Quantum destination, remaining distance and ETA', quantum, 'm, s'),
    tool('reserves', 'Hydrogen and quantum fuel', lambda c:gauges(c,'reserves'), '%'),
    tool('integrity', 'Overall shields and hull', lambda c:gauges(c,'integrity'), '%'),
    tool('vitals', 'Pilot health and oxygen', lambda c:gauges(c,'vitals'), '%'),
    tool('ship', 'Ship class, gear, landed state and integrity', ship_status, 'state, %'),
    tool('flight', 'Speed, sea level and radar altitude, vertical speed', flight, 'm/s, m'),
    tool('shields', 'Individual shield face levels', shields, '%'),
    tool('location', 'Reported location hierarchy', positions, 'labels'),
    tool('systems', 'Power and VTOL state', systems, 'state'),
    tool('environment', 'Suit, temperature, heart rate and environment', environment, '°C, bpm, %'),
    tool('warnings', 'Reported annunciators and landing warning', warnings, 'labels'),
    tool('braking', 'Constant braking stop time and distance. Override speed only for what-if questions.',
         stopping, 's, m, m/s²', kind='estimate', needs_rate=True,
         parameters=(Parameter('speedMps','m/s',0,10000), Parameter('speedFactor','times current speed',0,10))),
    tool('descent', 'Time to ground. Override positive downward speed only for what-if questions.',
         ground, 's, m, m/s', kind='estimate', parameters=(Parameter('sinkMps','m/s',.21,10000),)),
    tool('compare', 'Recent net changes in hull, shield and fuel levels, up to 60 seconds',
         compare, 'percentage points', kind='calculation', needs_samples=True,
         parameters=(Parameter('windowSeconds','s',5,60),)),
    tool('endurance', 'Hydrogen time to empty from at least 15 seconds of burn',
         lambda c:extrapolate(c,'hydrogen',15,60), 's, points/s', kind='estimate', needs_samples=True),
    tool('recovery', 'Total shield time to full from at least 4 seconds of recovery',
         lambda c:extrapolate(c,'shield',4,10), 's, points/s', kind='estimate', needs_samples=True),
)
TOOLS = REGISTRY.tools
PHRASES = REGISTRY.phrases
COMBINATIONS = {'fuel and shields', 'shields and fuel', 'fuel and hull', 'vitals and fuel',
                'objective and eta', 'fuel and shields and vitals'}
PARTS = dict(PHRASES, fuel='reserves', shields='integrity', hull='integrity',
             objective='objective', vitals='vitals', eta='transit')
def route(text):
    if text in PHRASES:return [PHRASES[text]]
    parts = text.split(' and ')
    if len(parts) == 1:
        return None
    if len(parts) <= 3 and all(p in PARTS for p in parts):
        return list(dict.fromkeys(PARTS[p] for p in parts))


def validate(plan):
    return REGISTRY.parse(plan)


def summarize(outputs, ctx):
    reports = dict.fromkeys(row['summary'] for row in outputs.values())
    return ('Replay. ' if ctx.source=='Replay' else '') + ' '.join(reports)


def render(names, ctx):
    return summarize(REGISTRY.run(validate(dict(tools=list(names))),ctx),ctx)


WARNING_NAMES = dict(misl='missile',hit='impact',prox='proximity',pwr='power',
                     shld='shields',thr='thrust',cool='cooling')


def snapshot(ctx):
    """Allowlist measured fields only. Never serialize a packet or player identifier."""
    data = dict(source=ctx.source, fresh=bool(ctx.packet))
    if not ctx.packet:
        return data
    data['ageMs'] = round(ctx.age*1000)
    data['situation'] = atlas_history.context(ctx)
    if ctx.ship:
        state = ctx.ship.get('flight', {}).get('state', {})
        data.update(shipClass=label(ctx.ship.get('class_name')) or None,
                    speedMps=number(ctx.instruments.get('speed')),
                    altitudeM=number(ctx.instruments.get('altitude')),
                    radarM=number(ctx.landing.get('height')),
                    verticalMps=number(ctx.landing.get('vs')),
                    gear={1:'up',2:'deploying',3:'down',4:'retracting'}.get(state.get('gear')),
                    landed=state.get('is_landed') if type(state.get('is_landed')) is bool else None)
        flags=ctx.ship.get('annunciators', {})
        data['reportedWarnings']=[name for key,name in WARNING_NAMES.items()
            if (number(flags.get(key)) or 0)>=3]
    data['percent']={key:round(100*value,2) if value is not None else None
                     for key,value in ctx.integrity+ctx.reserves+ctx.vitals}
    return data
