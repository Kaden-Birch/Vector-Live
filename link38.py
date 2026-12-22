"""Optional LAN dashboard. No forwarding to desktop endpoints."""
from storage import notify
import ipaddress, json, socket, threading, time
from pathlib import Path
from local_art import panel,logo
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
def addresses():
    try:ips=socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:ips=[]
    found=[]
    for ip in sorted(set(ips)):
        if not any(ipaddress.ip_address(ip) in ipaddress.ip_network(n) for n in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')):continue
        try:
            with socket.socket() as probe:probe.bind((ip,0))
            found.append(ip)
        except OSError:pass
    return found+['127.0.0.1']
def snapshot(s):
    from dashboard_state import state39
    root=s.root
    if s.atlas:root.cockpit.seen=time.monotonic()
    if s.control and not getattr(getattr(root,'launcher',None),'running',None):
        root.orion.seen=time.monotonic()
    d=state39(root,remote=True)
    d['remote']=True
    d['controls']=bool(s.control and d.get('controls') and d.get('flying') and d.get('linkAge',9999)<350)
    d['allowed']=[i for i in d.get('allowed',[]) if i<9] if d['controls'] else []
    d.pop('touchPanel',None)
    d['motion']['available']={}
    d['motion']['cfg']={k:v for k,v in d['motion']['cfg'].items() if k!='axes'}
    d['combat']['options']={k:v for k,v in d['combat']['options'].items() if k not in ('voice','bind','custom')}
    d['combat']['options']['bind']={'label':'PC'}
    d['copilot']=copilot_view(s,d['copilot'])
    d['remoteAtlas']=s.atlas
    d['remoteControl']=s.control
    return d

def copilot_view(s,c):
    keys=('landing','pending','busy','provider','counter','recordingMic','caption','recent','screen','wake','awake','clips','requests','tokens','recording','limit','autoLimit')
    a={k:c.get(k) for k in keys}
    a.update(speaking=bool(s.atlas and c.get('speaking')),stage=c.get('stage','') if s.atlas else '',chat=c['chat'] if s.atlas else [],jobs=c['jobs'] if s.atlas else [],notes=0)
    a['atlasEnabled']=bool(s.atlas and c.get('atlasEnabled'))
    if s.atlas:a['sharedRevision']=c.get('cardRevision',0)
    if not a['atlasEnabled']:a.update(chat=[],jobs=[],pending='',caption='',recent=False,screen='',provider='off')
    return a

def frame(s):
    return json.dumps(snapshot(s),separators=(',',':'),allow_nan=False).encode()+b'\n'

def shared_frame(s):
    # Coalesce near-simultaneous browser reads, never commands or local state.
    with s.frame_lock:
        now=time.perf_counter()
        if s.cached is None or now-s.built>=.020:
            s.cached=frame(s)
            s.built=now
        return s.cached

class Remote(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(4)
        self.request.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
        super().setup()
    def log_message(self,*a):pass
    def reply(self,data,mime='application/json',code=200):
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self'; style-src 'self' 'unsafe-inline'; frame-src 'self'; frame-ancestors 'self'; base-uri 'none'; object-src 'none'; form-action 'none'")
        if data is not None:self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        if data:self.wfile.write(data)
    def valid(self):
        return not self.server.done.is_set() and self.headers.get('Host')==self.server.host
    def auth(self):
        return self.valid() and self.headers.get('X-Vector-Deck')=='1'
    def do_GET(self):
        if not self.valid():return self.send_error(403)
        from dashboard_state import LOGOS
        import hologram
        root=self.server.root
        if self.path=='/':
            data=panel().replace('<html lang=en>','<html lang=en data-deck="'+('replay' if hasattr(root,'fixture') else 'live')+'">')
            return self.reply(data.encode(),'text/html')
        if self.path in ('/holo.js','/director.html','/director.js','/forecast311.js','/atlas317.js','/atlas_scope.js','/atlas_plan.js','/suit353.js','/suit353.css','/instruments38.js'):
            return self.reply((ROOT/self.path[1:]).read_bytes(),'text/html' if self.path.endswith('.html') else 'text/css' if self.path.endswith('.css') else 'application/javascript')
        if self.path.startswith('/logos/') and self.path[7:] in LOGOS:
            asset=logo(self.path[7:])
            if not asset:return self.send_error(404)
            return self.reply(asset,'image/svg+xml' if self.path.endswith('.svg') else 'image/webp')
        if self.path=='/sample' and self.headers.get('X-Vector')=='deck':
            from guide_feed import sample
            return self.reply(json.dumps(sample(root.client)).encode())
        if self.path=='/model' and self.headers.get('X-Vector')=='deck':
            ship=root.client.snapshot().get('ship') or {}
            if self.headers.get('X-Model')!=hologram.filename(ship):return self.send_error(409)
            path=hologram.resolve(ship)
            if path:return self.reply(path.read_bytes(),'model/gltf-binary')
            return self.send_error(404)
        if self.path!='/live' or not self.auth():return self.send_error(403)
        s=self.server
        if not s.slots.acquire(False):return self.send_error(503)
        try:
            self.reply(None,'application/x-ndjson')
            start=time.perf_counter()
            while self.auth():
                self.wfile.write(shared_frame(s))
                start+=.05
                remaining=start-time.perf_counter()
                if remaining<-.05:start=time.perf_counter()
                if s.done.wait(max(0,remaining)):break
        except (OSError,ValueError):pass
        finally:s.slots.release()
    def do_POST(self):
        s=self.server
        if not self.valid() or self.headers.get('Origin')!='http://'+s.host or self.headers.get_content_type()!='application/json':return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=6000:raise ValueError()
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:raise ValueError()
            req=json.loads(self.rfile.read(n))
            if not isinstance(req,dict):raise ValueError()
            if self.auth() and self.path=='/copilot' and s.atlas:
                if req.get('op') in ('cards','checkItem'):
                    return self.reply(json.dumps(s.root.cockpit.shared_cards(req)).encode())
                if req.get('op') not in ('command','ask','remove','mic'):return self.send_error(403)
                return self.reply(json.dumps(copilot_view(s,s.root.cockpit.settings(req,remote=True))).encode())
            if self.path!='/tap' or not self.auth() or not s.control:return self.send_error(403)
            i=req['index'];c=s.root.client;d=c.snapshot(True)
            if not c.controls or type(i)!=int or i not in range(9) or not d.get('flying') or time.monotonic()-d.get('_sample_time',0)>.35 or req.get('seat')!=d.get('seat'):return self.send_error(409)
            return self.reply(json.dumps(c.trigger(i,req['ship'])).encode())
        except (KeyError,TypeError,ValueError):self.send_error(400)
class Host(ThreadingHTTPServer):
    def handle_error(self,request,address):
        import sys
        if not isinstance(sys.exc_info()[1],OSError):notify('Browser','Fault')
class Link:
    def __init__(self,root):
        self.root=root;self.s=None;self.lock=threading.Lock()
    def close(self):
        if self.s:
            self.s.done.set();self.s.shutdown();self.s.server_close();self.s=None
            notify('Browser','Stopped')
    def action(self,r):
        with self.lock:
            op=r.get('op')
            if op=='stop':self.close()
            if op=='start':
                ip=r['ip'];port=int(r['port'])
                if ip not in addresses() or not 1024<=port<=65535 or self.s:raise ValueError()
                s=Host((ip,port),Remote)
                s.frame_lock=threading.Lock();s.cached=None;s.built=0
                s.host=ip+':'+str(port);s.root=self.root
                s.control=r.get('controls') is True
                s.atlas=r.get('atlas') is True and (s.control or ip=='127.0.0.1')
                s.done=threading.Event();s.slots=threading.BoundedSemaphore(12)
                self.s=s
                threading.Thread(target=s.serve_forever,args=(.1,),daemon=True).start()
                notify('Browser','Started')
            s=self.s
            return dict(ips=addresses(),enabled=self.root.client.controls,host=s.host if s else '',controls=s.control if s else False)
