"""Trusted, session-only Atlas views. The model cannot provide widgets or actions."""
import atlas_core as core

LISTS = {
    'preflight checklist': ('Preflight', ('Check fuel and power', 'Review shields and hull',
                                          'Verify clearance and departure path')),
    'approach checklist': ('Approach', ('Confirm landing clearance', 'Verify gear indication',
                                        'Check drift and descent rate')),
}
PHRASES = {prefix + name: name for name in LISTS
           for prefix in ('', 'show ', 'open ', 'show me the ', 'start ')}
GAUGES = {'reserves': 'Fuel reserves', 'integrity': 'Ship integrity', 'vitals': 'Pilot vitals'}
FIELDS = {'fuel': ('reserves',), 'vitals': ('vitals',), 'shields': ('integrity',),
          'status': ('integrity', 'reserves')}


def checklist(name):
    title, steps = LISTS[name]
    return dict(kind='checklist', title=title, steps=steps, checked=[False]*len(steps), version=0)


def change(widget, event):
    if (not widget or widget['kind'] != 'checklist'
            or set(event) != {'op', 'id', 'version', 'index', 'checked'}
            or event['op'] != 'checkItem' or type(event['version']) is not int
            or event['version'] != widget['version'] or type(event['index']) is not int
            or not 0 <= event['index'] < len(widget['steps']) or type(event['checked']) is not bool):
        raise ValueError('Invalid or superseded checklist change')
    flags = widget['checked'].copy()
    flags[event['index']] = event['checked']
    return dict(widget, checked=flags, version=widget['version']+1)


def snapshot(names, ctx):
    if not ctx.packet or not names:
        return None
    source = 'Replay' if ctx.source == 'Replay' else 'Snapshot'
    if all(name in GAUGES for name in names):
        items = [(key, round(value*100) if value is not None else None)
                 for name in names for key, value in getattr(ctx, name)]
        if any(value is not None for _, value in items):
            return dict(kind='gauges', title=GAUGES[names[0]] if len(names)==1 else 'Systems comparison',
                        source=source, items=items)
    if len(names) != 1:
        return None
    x = ctx.instruments
    if names[0] == 'braking':
        speed, rate = core.number(x.get('speed')), core.number(ctx.deceleration)
        if speed is not None and speed >= 0 and rate and rate > 0:
            return dict(kind='metrics', source=source, title='Braking estimate',
                        items=[('Time to stop', f'{speed/rate:.1f} s'),
                               ('Distance', f'{round(speed**2/(2*rate)):,} m')])
    if names[0] == 'descent' and ctx.landing.get('eta') and not ctx.landing['land']:
        a = ctx.landing
        return dict(kind='metrics', source=source, title='Descent estimate',
                    items=[('Radar height', f"{a['height']:.1f} m"),
                           ('Time to ground', f"{a['eta']:.1f} s")])
    if names[0] == 'transit':
        qt = ctx.ship.get('quantum_travel', {})
        eta = core.number(qt.get('eta_seconds'))
        distance = core.number(qt.get('remaining_distance_m'))
        if qt.get('state') == 4 and eta and eta > 0 and distance and distance > 0:
            return dict(kind='metrics', source=source, title='Quantum transit',
                        items=[('Remaining', f'{distance/1000:,.1f} km'), ('ETA', f'{round(eta)} s')])
    return None
