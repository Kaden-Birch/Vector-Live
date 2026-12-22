"""Loopback HTTP transport and Windows launch entry point."""
import argparse, hmac, json, secrets, sqlite3, threading, time, webbrowser
from pathlib import Path
from local_art import panel,logo
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hologram
import storage
import app_version
from storage import ROOT
from telemetry import Client, decode, msg, feedback_channels, plain, ACTIONS
from dashboard_state import LOGOS, state39
from services import Services
PREFS=storage.DATA/'layouts.json'
def validate(layouts):
    if not isinstance(layouts,list) or len(layouts)!=8: return False
    return all(isinstance(row,list) and len(row)==3 and all(type(i)==int and 0<=i<26 for i in row) for row in layouts)
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(6)
        super().setup()
    def log_message(self,*args):pass
    def reply(self,data,mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-src 'self'; frame-ancestors 'self'; base-uri 'none'; object-src 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        try:self.wfile.write(data)
        except OSError:pass
    def ok(self):
        return self.headers.get('Host')==self.server.host and hmac.compare_digest(self.headers.get('X-Vector','').encode(),self.server.key.encode())
    def do_GET(self):
        if self.path in ('/center','/center38.js','/atlas_settings.js','/updates.js','/setup315.js','/studio311.js','/instruments38.js') and self.headers.get('Host')==self.server.host:
            if self.path=='/center':return self.reply(app_version.render(ROOT/'center38.html'),'text/html')
            return self.reply(app_version.render(ROOT/self.path[1:]),'application/javascript')
        if self.path=='/' and self.headers.get('Host')==self.server.host:
            return self.reply(panel().encode(),'text/html')
        if self.path=='/suit353.css' and self.headers.get('Host')==self.server.host:
            return self.reply((ROOT/'suit353.css').read_bytes(),'text/css')
        if self.path in ('/suit353.js','/director.html','/director.js','/forecast311.js','/atlas317.js','/atlas_scope.js','/atlas_plan.js') and self.headers.get('Host')==self.server.host:
            return self.reply((ROOT/self.path[1:]).read_bytes(),'text/html' if self.path.endswith('.html') else 'application/javascript')
        if self.path=='/comparison' and self.ok():
            return self.reply(json.dumps(self.server.orion.profiles.comparison(self.server.history)).encode())
        if self.path=='/sample' and self.ok():
            from guide_feed import sample
            return self.reply(json.dumps(sample(self.server.client)).encode())
        if self.path=='/holo.js' and self.headers.get('Host')==self.server.host:
            return self.reply((ROOT/'holo.js').read_bytes(),'application/javascript')
        if self.path=='/model' and self.ok():
            ship=self.server.client.snapshot().get('ship') or {}
            if self.headers.get('X-Model')!=hologram.filename(ship):return self.send_error(409)
            try:
                path=hologram.resolve(ship)
                if path:return self.reply(path.read_bytes(),'model/gltf-binary')
            except OSError:pass
            return self.send_error(404)
        if self.path.startswith('/logos/') and self.headers.get('Host')==self.server.host:
            name=self.path[7:]
            asset=logo(name)
            if asset:
                return self.reply(asset,'image/svg+xml' if name.endswith('.svg') else 'image/webp')
            return self.send_error(404)
        if self.path=='/layouts' and self.ok():
            try: layout=storage.load(PREFS)
            except FileNotFoundError: layout=None
            except (OSError,ValueError):return self.send_error(500)
            return self.reply(json.dumps(layout if validate(layout) else None).encode())
        if self.path=='/support-report' and self.ok() and hasattr(self.server,'launcher'):
            from integration314 import report
            return self.reply(json.dumps(report(self.server),indent=2).encode())
        if self.path=='/health' and self.ok():
            return self.reply(json.dumps(self.server.services.health()).encode())
        if self.path=='/diagnostics' and self.ok():
            raw=self.server.client.raw
            if not raw or time.monotonic()-self.server.client.last>1:return self.reply(b'{}')
            readings=plain(raw)
            for field in ('uec_balance','player_name'):
                readings.get('actor',{}).get('state',{}).pop(field,None)
            return self.reply(json.dumps(readings).encode())
        if self.path=='/state' and self.ok():
            editing=self.headers.get('X-Editor')=='1'
            packet=state39(self.server,editing)
            return self.reply(json.dumps(packet).encode())
        self.send_error(403)
    def do_POST(self):
        if self.path not in ('/updates','/launcher','/atlas-key','/center','/number33','/motion','/combat','/tap','/copilot','/log','/layouts','/scene','/motors','/profile') or not self.ok() or self.headers.get('Origin')!='http://'+self.server.host:
            return self.send_error(403)
        try:
            length=int(self.headers['Content-Length'])
            if not 1<=length<=12000:raise ValueError()
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:raise ValueError()
            req=json.loads(self.rfile.read(length))
            if self.path=='/updates':
                if (not isinstance(req,dict) or self.headers.get_content_type()!='application/json'
                        or self.headers.get('X-Editor')!='1' or not hasattr(self.server,'updates')):
                    return self.send_error(403)
                try:return self.reply(json.dumps(self.server.updates.request(req)).encode())
                except OSError:return self.send_error(503)
            if self.path=='/launcher':
                if not isinstance(req,dict) or not hasattr(self.server,'launcher'):raise ValueError()
                try:return self.reply(json.dumps(self.server.launcher.request(req)).encode())
                except OSError:return self.send_error(503)
            if self.path=='/atlas-key':
                if not isinstance(req,dict) or self.headers.get_content_type()!='application/json':raise ValueError()
                try:
                    result=self.server.cockpit.configure_key(req.get('action'),req.get('value'))
                except Exception:
                    # Do not echo request material in HTTP responses or tracebacks.
                    return self.reply(b'{"error":"storage"}')
                return self.reply(json.dumps(result).encode())
            if self.path=='/center':
                if not isinstance(req,dict):raise ValueError()
                try:
                    if req.get('op')=='backup':
                        import setup_vector
                        result=setup_vector.backup(storage.DATA).name
                    elif req.get('op')=='open':
                        section=req.get('atlas')
                        if section is not None and section not in ('overview','audio','alerts','memory'):raise ValueError()
                        result=webbrowser.open(self.server.center+('!atlas-'+section if section else ''))
                    else:result=self.server.launcher.network(req) if hasattr(self.server,"launcher") else self.server.link.action(req)
                    return self.reply(json.dumps(result).encode())
                except (ImportError,OSError):return self.send_error(503)
            if self.path=='/number33':
                if not isinstance(req,dict) or req.get('field') not in ('km','up','down','final','cruise','braking') or not hasattr(self.server,'editQueue'):raise ValueError()
                if self.server.editQueue.empty():self.server.editQueue.put_nowait((req['field'],str(req['value'])[:24]))
                return self.reply(b'true')
            if self.path in ('/copilot','/log'):
                if not isinstance(req,dict):raise ValueError()
                cp=self.server.cockpit
                try:return self.reply(json.dumps(cp.settings(req) if self.path=='/copilot' else cp.rec.request(req)).encode())
                except (OSError,sqlite3.Error):return self.send_error(500)
            if self.path=='/motion':
                motion=self.server.cockpit.motion
                if req=='scan':motion.scan=time.monotonic()+65
                else:
                    try:motion.save(req)
                    except OSError:return self.send_error(500)
                return self.reply(json.dumps(motion.view()).encode())
            if self.path=='/combat':
                o=self.server.orion
                try:
                    with o.lock:result=o.combat.request(req)
                    return self.reply(json.dumps(result).encode())
                except OSError:return self.send_error(500)
            if self.path=='/profile':
                profiles=self.server.orion.profiles
                try:
                    if req.get('clear') is True:profiles.forget(req['id'])
                    else:profiles.save(req['id'],req['delta'])
                except OSError:return self.send_error(500)
                return self.reply(b'true')
            if self.path=='/motors':
                if not isinstance(req,dict):return self.send_error(400)
                try:return self.reply(json.dumps(self.server.orion.request(req)).encode())
                except OSError:return self.send_error(500)
            if self.path=='/scene':
                fixture=getattr(self.server,'fixture',None)
                if fixture is None or type(req)!=int or not -1<=req<=27:return self.send_error(400)
                fixture.toggles=[False]*9
                fixture.phase=None if req==-1 else req
                fixture.begin=time.monotonic()
                return self.reply(b'true')
            if self.path=='/layouts':
                if not validate(req):return self.send_error(400)
                with self.server.layout_lock:
                    try:storage.write(PREFS,req)
                    except OSError:return self.send_error(500)
                return self.reply(b'true')
            result=self.server.client.trigger(req['index'],req['ship'])
        except (ValueError,KeyError,TypeError,IndexError,OverflowError):return self.send_error(400)
        self.reply(json.dumps(result).encode())

class LocalServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        storage.notify('Host','Fault')

def serve(client,replay=False):
    server=LocalServer(('127.0.0.1',0),Handler)
    server.host='127.0.0.1:'+str(server.server_port)
    server.layout_lock=threading.Lock()
    server.key=secrets.token_urlsafe(24)
    server.center='http://'+server.host+'/center#'+server.key+('!replay' if replay else '')
    try:
        server.services=Services(server,client,replay)
        threading.Thread(target=server.serve_forever,daemon=True,name='Control Center').start()
    except BaseException:
        if hasattr(server,'services'):server.services.close()
        server.server_close()
        raise
    return server

def shutdown(server):
    server.shutdown()
    server.server_close()
    server.services.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--native',action='store_true')
    p.add_argument('--standard-touch',action='store_true')
    p.add_argument('--replay',action='store_true')
    args=p.parse_args()
    import host39
    host39.retire_launchers()
    launcher=host39.Host(args.replay)
    if args.replay:
        from replay import Replay,start
        fixture=Replay()
        mock,addr=start(fixture)
        client=Client('fixture',True,addr)
    else:
        print('Unofficial Vector Live | Read README.txt and CIG-LICENSE.txt first.')
        print('Local recorder off by default. Use only the game telemetry passphrase.')
        client=Client(launcher.phrase,launcher.config.get('commands') is True)
    server=serve(client,args.replay)
    if host39.recovering:
        server.orion.request(dict(op='stop'))
        server.cockpit.resume_wake=False
    server.services.start_telemetry()
    if args.replay:server.fixture=fixture
    url='http://'+server.host+'/#'+server.key+('!replay' if args.replay else '')
    print('Control Center (private, PC only):',server.center)
    print('Keep this console open. Ctrl+C to quit.')
    try:
        launcher.attach(server)
        from updater import Updates
        server.updates=Updates(launcher,host39.recovering)
        server.updates.start()
        host39.run(server,launcher,url)
        server.updates.close()
    except KeyboardInterrupt:pass
    finally:
        shutdown(server)
        if args.replay:mock.stop(0).wait(2)
    if getattr(launcher,'restart',False):raise SystemExit(33)
