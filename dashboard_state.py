"""Shared dashboard read model for desktop and LAN."""
import time
import hologram
LOGOS=frozenset(['RSI.svg', 'Drake.svg', 'Anvil.svg', 'Aegis.svg', 'Origin.svg', 'Crusader.svg', 'ARGO.svg', 'MISC.svg', 'Mirai.svg', 'CNOU.svg', 'Tumbril.svg', 'Greycat.svg', 'Kruger.webp', 'Esperia.svg', 'Gatac.svg', 'Aopoa.svg', 'Banu.svg'])
def state39(server,editing=False,remote=False):
    if not remote:server.orion.seen=time.monotonic()
    packet=server.client.snapshot(stamp=True)
    sample_time=packet.pop('_sample_time',0.)
    guard=getattr(server,'panel_guard',None)
    if guard:
        if not remote:
            packet['panelStats']=[dict(taps=g.router.taps,promoted=g.promoted,focus=g.focus,error=g.error) for g in list(getattr(server,'panel_guards',[guard]))]
        packet['touchPanel']=dict(taps=guard.router.taps,moves=guard.router.moves,error=guard.error,promoted=guard.promoted,focus=guard.focus)
    packet['motion']=server.cockpit.motion.view()
    ship=packet.get('ship') or {}
    packet['motion']['file']=hologram.filename(ship)
    try:
        p=hologram.resolve(ship)
        packet['motion']['version']=str(p.stat().st_mtime_ns) if p else ''
    except OSError:packet['motion']['version']=''
    packet['copilot']=server.cockpit.snapshot(heartbeat=not remote)
    packet['motors']=server.orion.status()
    forecasts=packet['motors']['prediction']
    if forecasts and (not packet.get('flying') or forecasts['model']!=(ship.get('class_name') or ship.get('name') or 'Default') or forecasts['seat']!=packet.get('seat')):
        packet['motors']['prediction']={}
    with server.orion.lock:packet['combat']=server.orion.combat.view()
    client=server.client
    with client.lock:
        if client.session and not packet.get('status','').startswith('STALE'):
            packet['journey']=client.journey.view(packet['combat']['options'].get('wallet',True))
            packet['linkAge']=round(max(0,time.monotonic()-client.last)*1000)
    if not remote and not editing and server.orion.profiles.prefs.get('learning',True):
        server.history.observe(packet,sample_time)
    if hasattr(server,'launcher'):packet['director39']=server.launcher.config.get('director',{})
    packet['nativeEdit']=not remote and not editing and hasattr(server,'editQueue')
    packet['profile']=server.orion.profiles.snapshot()
    return packet

