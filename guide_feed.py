"""Read-only observations for manual Flight Director guidance."""
import time

def sample(c):
    with c.lock:p=c.packet;t=c.last
    s=p.get('ship') or {};x=s.get('flight',{}).get('instruments',{})
    return dict(t=t,pilot=bool(p.get('flying') and s.get('type')==1 and time.monotonic()-t<.55 and s.get('quantum_travel',{}).get('state') not in (3,4)),
        id=str((s.get('class_name'),p.get('seat'))),msl=x.get('altitude'),agl=x.get('radar_altitude'),
        hdg=x.get('heading'),vs=x.get('vertical_speed_indicator'),v=x.get('speed'),mode=s.get('master_mode',{}).get('mode'),seq=p.get('seq'))
