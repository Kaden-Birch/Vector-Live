"""Read-only Atlas tools. No network, command dispatch or retained telemetry."""
from dataclasses import dataclass
from math import isfinite
from logbook import approach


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

    @classmethod
    def capture(cls, packet, now, advanced, valid, replay, limit, deceleration=0):
        age = now - min(packet.get('_sample_time', 0), advanced)
        fresh = valid and 0 <= age < .8
        return cls('Replay' if replay else 'Live', age, packet if fresh else {},
                   approach(packet, limit) if fresh and packet.get('ship') else {}, deceleration)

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


def braking(ctx):
    speed, rate = number(ctx.instruments.get('speed')), number(ctx.deceleration)
    if speed is None or speed < 0 or not rate or rate <= 0:
        return 'Insufficient braking data.'
    return f'At constant braking, about {speed/rate:.1f} seconds and {round(speed**2/(2*rate))} metres to stop.'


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


TOOLS = {
    'brief': (brief, ('brief me', 'what needs my attention', 'what s our situation',
                      'what is our situation', 'what should i do next', 'situation report')),
    'objective': (objective, ('current objective', 'what is my current objective',
                              'what s my objective', 'what is my objective', 'what is our objective', 'what s my mission', 'what is my mission')),
    'transit': (transit, ('where are we headed', 'when do we arrive', 'quantum eta', 'how long until arrival')),
    'descent': (descent, ('am i coming in too fast', 'how long until touchdown', 'check my descent')),
    'braking': (braking, ('how long until we stop', 'how long to stop', 'braking estimate')),
    'reserves': (lambda c: levels(c.reserves), ('fuel reserves', 'check my fuel')),
    'integrity': (lambda c: levels(c.integrity), ('ship integrity', 'check my shields')),
    'vitals': (lambda c: levels(c.vitals), ('life support report', 'how is my oxygen')),
}
PHRASES = {phrase: key for key, (_, aliases) in TOOLS.items() for phrase in aliases}
COMBINATIONS = {'fuel and shields', 'shields and fuel', 'fuel and hull', 'vitals and fuel',
                'objective and eta', 'fuel and shields and vitals'}
PARTS = dict(PHRASES, fuel='reserves', shields='integrity', hull='integrity',
             objective='objective', vitals='vitals', eta='transit')
PROMPT = (' For situational questions you may instead return ONLY {"tools":["brief"]}. '
          'Choose one to three distinct local reports from ' + ', '.join(TOOLS) +
          '. Brief prioritizes warnings then travel or tracked objective. Transit is quantum ETA. '
          'No parameters or other keys. Readings are filled in locally.')


def route(text):
    parts = text.split(' and ')
    if len(parts) == 1:
        return [PHRASES[text]] if text in PHRASES else None
    if len(parts) <= 3 and all(p in PARTS for p in parts):
        return list(dict.fromkeys(PARTS[p] for p in parts))


def validate(plan):
    names = plan['tools']
    if (set(plan) != {'tools'} or not isinstance(names, list) or not 1 <= len(names) <= 3
            or any(not isinstance(n, str) or n not in TOOLS for n in names)
            or len(set(names)) != len(names)):
        raise ValueError('Invalid Atlas report request')
    return tuple(names)


def render(names, ctx):
    if not ctx.packet:
        return 'No live ship data. Waiting for fresh telemetry.'
    reports = dict.fromkeys(TOOLS[name][0](ctx) for name in names)
    return ('Replay. ' if ctx.source == 'Replay' else '') + ' '.join(reports)
