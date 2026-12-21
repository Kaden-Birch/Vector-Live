"""Desktop launcher. Only the loopback Control Center can configure this host."""
import json,os,queue,signal,subprocess,sys,threading,webbrowser,shutil
from pathlib import Path
import desktop,storage,time
import integration314 as win
background=False
recovering=False
ROOT=storage.DATA

def chrome(url):
    paths=[shutil.which('chrome'),shutil.which('google-chrome')]
    if sys.platform=='win32':
        for k in ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA'):
            if os.getenv(k):paths.append(Path(os.environ[k])/'Google/Chrome/Application/chrome.exe')
    for path in paths:
        if path and Path(path).is_file():
            try:subprocess.Popen([str(path),'--new-window',url]);return
            except OSError:pass
    webbrowser.open(url)

def secret(path,value=None):
    import win32crypt
    if value is None:return win32crypt.CryptUnprotectData(path.read_bytes(),None,None,None,1)[1].decode('ascii')
    tmp=path.with_suffix('.tmp')
    tmp.write_bytes(win32crypt.CryptProtectData(value.encode('ascii'),'Vector Live telemetry',None,None,None,1))
    tmp.replace(path)

class Host:
    def __init__(self,replay=False,root=ROOT):
        self.replay=replay;self.root=root;self.lock=threading.RLock()
        self.path=root/('replay-launch.json' if replay else 'launch.json')
        self.secretfile=root/'telemetry.dpapi'
        self.config=storage.read(self.path)
        if not replay and 'setup315' not in self.config:
            self.config['setup315']='done' if self.path.exists() or self.secretfile.exists() or (root/'profiles.json').exists() else 'new'
        self.screens=[];self.running=[];self.q=queue.Queue();self.note='';self.netError=''
        self.names=self.config.get('screens') or storage.read(root/'monitors.json').get('screens',[])
        self.screenIds={}
        self.game=win.GameState()
        self.startMode=win.startup_mode()
        self.phrase=''
        if not replay and self.secretfile.exists():
            try:self.phrase=secret(self.secretfile)
            except Exception:self.note='Saved game secret unavailable. Replace it in Connection.'
    def save(self,**delta):
        c={**self.config,**delta}
        storage.write(self.path,c);self.config=c
    def attach(self,server):
        self.s=server;server.launcher=self
        if recovering:
            self.note='Previous session interrupted. Relaunch displays manually. LAN, open mic and motor auto-connect paused this session.'
            return
        if self.config.get('web',True):
            try:self.network(dict(op='start',ip=self.config.get('ip','127.0.0.1'),port=self.config.get('port',8380),controls=self.config.get('remote',True),atlas=self.config.get('atlas',True)))
            except (OSError,ValueError):self.netError='Saved address or port unavailable. Choose a new address in LAN display.'
    def network(self,r):
        with self.lock:
            if r['op']=='start':
                r=dict(r)
                if r.get('ip')!='127.0.0.1' and r.get('controls') is not True:r['atlas']=False
            v=self.s.link.action(r)
            if r['op']=='start':
                self.save(web=True,ip=r['ip'],port=int(r['port']),remote=r.get('controls') is True,atlas=r.get('atlas') is True)
                self.netError=''
            if r['op']=='stop':self.save(web=False);self.netError=''
            return {**v,'ip':self.config.get('ip','127.0.0.1'),'port':self.config.get('port',8380),'remote':self.config.get('remote',True),'atlas':self.config.get('atlas',True),'notice':self.netError}
    def request(self,r):
        with self.lock:
            op=r.get('op')
            if op=='setup':
                state=r.get('state')
                if self.replay or state not in ('done','later','new'):raise ValueError()
                self.save(setup315=state)
            if op=='identify':self.q.put(('identify',[]))
            if op=='desktop':
                if self.replay:raise ValueError()
                mode=r.get('mode')
                auto,stop,quiet=(r.get(k) for k in ('auto','stop','quiet'))
                if mode not in win.MODES or any(type(x)!=bool for x in (auto,stop,quiet)):raise ValueError()
                if auto and not self.names:raise ValueError()
                previous=self.startMode
                try:
                    if mode!=previous:win.set_startup(mode)
                    self.save(autoGame=auto,closeGame=stop,quiet=quiet)
                except OSError:
                    if mode!=previous:win.set_startup(previous)
                    raise ValueError() from None
                self.startMode=mode
            if op=='startup':
                if type(r.get('enabled')) is not bool:raise ValueError()
                if r['enabled'] and not self.names:raise ValueError()
                self.save(restoreDisplays=r['enabled'])
            if op=='director':
                plan=r.get('plan')
                if not isinstance(plan,dict) or set(plan)!={'km','cruise','final','up','down','braking'}:raise ValueError()
                limits=dict(km=(1,5000),cruise=(100,100000),final=(20,50000),up=(1,60),down=(1,60),braking=(1,200))
                for k,v in plan.items():
                    lo,hi=limits[k]
                    if type(v) not in (int,float) or not lo<=v<=hi:raise ValueError()
                if plan['cruise']<=plan['final']:raise ValueError()
                self.save(director=plan)
            if op=='connection':
                if self.replay:raise ValueError()
                value=r.get('value','')
                if not isinstance(value,str) or len(value)>128 or not value.isascii() or not value.isprintable():raise ValueError()
                if r.get('clear') is True:
                    self.secretfile.unlink(missing_ok=True);self.phrase=''
                elif value:
                    try:secret(self.secretfile,value)
                    except Exception:raise ValueError('Storage unavailable') from None
                    self.phrase=value
                self.save(commands=r.get('commands') is True)
                self.s.client.configure(self.phrase,self.config['commands'])
                self.note=''
            if op in ('launch','stop','exit','restart'):
                names=r.get('screens',[])
                if op=='launch':
                    if not isinstance(names,list) or not 1<=len(names)<=2 or not all(isinstance(n,str) and n in [a['name'] for a in self.screens] for n in names) or len(set(names))!=len(names):raise ValueError()
                    self.save(screens=names,screenIds=[self.screenIds.get(n,'') for n in names]);self.names=names
                self.q.put((op,names))
            return dict(setup=self.config.get("setup315","done"),installed=storage.INSTALLED,startMode=self.startMode,game=self.game.running,
                        autoGame=self.config.get('autoGame') is True,closeGame=self.config.get('closeGame') is True,
                        quiet=self.config.get('quiet') is True,recovery=recovering,restoreDisplays=self.config.get('restoreDisplays') is True,director=self.config.get('director',{}),screens=self.screens,selected=win.resolve(self.names,self.config.get('screenIds'),self.screenIds) if self.screenIds else self.names,running=self.running,notice=self.note,stored=self.secretfile.exists(),commands=self.s.client.controls,replay=self.replay,url='http://'+self.s.link.s.host+'/' if self.s.link.s else '',network=self.netError)
def run(server,host,url):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtCore import Qt,QUrl,QTimer
    isolated=sys.platform=='win32'
    if isolated and not QApplication.instance():QApplication.setAttribute(Qt.ApplicationAttribute.AA_SynthesizeMouseForUnhandledTouchEvents,False)
    app=QApplication.instance() or QApplication(['Vector','-platform','windows:nomousefromtouch'] if isolated else ['Vector'])
    app.setQuitOnLastWindowClosed(False)
    from PySide6.QtGui import QIcon
    app.setWindowIcon(QIcon(str(storage.ROOT/'vector.ico')))
    from desktop_boot import reopen_requested
    views=[];guards=[];labels=[];server.panel_guards=guards
    next_poll=0
    reconnect=False
    retry_after=0
    def crashed(view):
        nonlocal retry_after
        if view not in views:return
        now=time.monotonic()
        storage.notify('Browser','Fault')
        if now>=retry_after:
            retry_after=now+60
            host.note='Display interrupted. Reopening dashboards.'
            host.q.put(('restore',list(host.running)))
        else:
            host.note='Repeated display crash. Launch manually.'
            host.q.put(('stop',[]))
    def identify(screens):
        from PySide6.QtWidgets import QLabel
        for label in labels:label.close()
        labels.clear()
        for i,s in enumerate(screens.values()):
            label=QLabel(str(i+1))
            label.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.WindowDoesNotAcceptFocus|Qt.WindowType.WindowTransparentForInput)
            label.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            label.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            label.setStyleSheet('background:#091f2c;color:#68ebd5;border:2px solid #68ebd5;font:bold 68px Arial')
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            rect=s.geometry()
            label.setScreen(s)
            label.setGeometry(rect.x()+32,rect.y()+32,130,110)
            labels.append(label)
            label.show()
        def clear(group):
            for label in group:
                if label in labels:labels.remove(label);label.close()
        group=labels[:]
        QTimer.singleShot(3000,lambda:clear(group))
    def close():
        for guard in guards:guard.detach()
        guards.clear();server.panel_guard=None
        if hasattr(server,'editQueue'):del server.editQueue
        for view in views:view.close();view.deleteLater()
        views.clear();host.running=[]
    def tick():
        nonlocal next_poll,reconnect
        if reopen_requested():chrome(server.center)
        screens={s.name() or 'Display '+str(i+1):s for i,s in enumerate(app.screens())}
        host.screens=[dict(name=k,width=s.geometry().width(),height=s.geometry().height(),scale=s.devicePixelRatio(),primary=s==app.primaryScreen()) for k,s in screens.items()]
        host.screenIds=win.screen_ids(screens)
        saved=win.resolve(host.names,host.config.get('screenIds'),host.screenIds)
        if host.running and (any(k not in screens for k in host.running) or (host.q.empty() and host.running!=saved)):
            close();host.note='Display disconnected. Waiting for saved displays.'
            reconnect=not recovering and bool(host.config.get('restoreDisplays') or host.config.get('autoGame'))
        if reconnect and saved and host.q.empty() and (not host.config.get('autoGame') or host.game.running):
            reconnect=False
            host.q.put(('launch',saved))
        now=time.monotonic()
        if isolated and not host.replay and now>=next_poll and host.q.empty():
            next_poll=now+1
            event=host.game.observe(win.game_running(),now)
            if not recovering and host.q.empty():
                if event=='launch' and host.config.get('autoGame') and not host.running:
                    if saved:host.q.put(('launch',saved))
                    else:reconnect=True;host.note='Waiting for saved displays. Choose screens manually if they have changed.'
                if event=='stop' and host.config.get('closeGame'):
                    reconnect=False
                    if host.running:host.q.put(('stop',[]))
        if not host.q.empty():
            op,names=host.q.get()
            if op=='setup':
                state=r.get('state')
                if self.replay or state not in ('done','later','new'):raise ValueError()
                self.save(setup315=state)
            if op=='identify':identify(screens);return
            if op in ('launch','stop'):reconnect=False
            if op=='stop' and host.note.startswith('Waiting for saved'):host.note=''
            if op=='restore':
                if not names or names!=host.running:return
                op='launch' 
            close()
            if op in ('exit','restart'):host.restart=op=='restart';app.quit();return
            if op=='launch':
                try:
                    for i,name in enumerate(names):
                        screen=screens[name]
                        view=QWebEngineView();views.append(view)
                        view.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowDoesNotAcceptFocus)
                        view.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
                        view.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents)
                        view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
                        view.setScreen(screen);view.setGeometry(screen.geometry());view.show()
                        if isolated:
                            from touchpanel import WindowGuard
                            g=WindowGuard(view);guards.append(g)
                            if not i:server.panel_guard=g
                        if not i:
                            import keyboard33
                            keyboard33.install(server,view)
                        view.renderProcessTerminated.connect(lambda *args,v=view:crashed(v))
                        view.setUrl(QUrl(url+('!aux' if i else '')))
                    host.running=names;host.note=''
                except Exception as e:
                    close();host.note='Display launch failed · '+type(e).__name__
        for guard in guards:
            try:guard.refresh()
            except Exception:guard.error='Touch refresh failed'
    signal.signal(signal.SIGINT,lambda *_:app.quit())
    tick();timer=QTimer();timer.timeout.connect(tick);timer.start(180)
    if not recovering and host.config.get('restoreDisplays') is True and not host.config.get('autoGame'):
        saved=win.resolve(host.names,host.config.get('screenIds'),host.screenIds)
        if saved:host.q.put(('launch',saved))
        else:reconnect=True;host.note='Waiting for saved displays. Choose screens manually if they have changed.'
    tray=desktop.tray(app,views,server)
    if not tray or recovering or host.config.get('setup315')=='new' or not (background or host.config.get('quiet') and not host.replay):chrome(server.center)
    if storage.INSTALLED and not host.replay:
        # Commit only after the service host and desktop event loop are running.
        def ready():
            try:
                import recovery
                recovery.profiles().commit()
                host.startMode=win.startup_mode()
            except (OSError, ValueError):
                host.note='Profile upgrade pending. Check recovery before continuing.'
        QTimer.singleShot(15000,ready)
    try:app.exec()
    finally:close()


def retire_launchers(root=ROOT):
    # Only archive the unchanged launchers shipped with 3.9.1.
    import hashlib
    for name,expected in {'Replay.cmd': 'a97fc2803a940f5d15554990e353bbe246c1b784877358c99ecc146e3e0518d7', 'Start-AI.cmd': '6df94809c6f823831de734c4122e5b5142e344a0ecdfa7b299051e1bb3d84672'}.items():
        src=root/name
        try:
            if not src.is_file() or src.is_symlink() or src.stat().st_size>4096:continue
            if hashlib.sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=expected:continue
            target=root/'Backups'/(name+'.txt')
            if target.exists():continue
            target.parent.mkdir(exist_ok=True)
            src.rename(target)
        except OSError:pass
