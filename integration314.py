"""Desktop-only OS integration. No game handles, injected input or telemetry secrets."""
import ctypes as c
import os
import sys
import time
import threading
from ctypes import wintypes as w
import storage
import app_version

RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'
ENTRY = app_version.STARTUP
MODES = ('off','tray','game')

def game_running():
    if sys.platform!='win32':return None
    class Process(c.Structure):
        _fields_=[('size',w.DWORD),('usage',w.DWORD),('pid',w.DWORD),('heap',c.c_size_t),
                  ('module',w.DWORD),('threads',w.DWORD),('parent',w.DWORD),
                  ('priority',w.LONG),('flags',w.DWORD),('exe',w.WCHAR*260)]
    k=c.windll.kernel32
    k.CreateToolhelp32Snapshot.restype=w.HANDLE
    snap=k.CreateToolhelp32Snapshot(2,0)
    if snap in (None,c.c_void_p(-1).value):return None
    handle=w.HANDLE(snap)
    try:
        row=Process()
        row.size=c.sizeof(row)
        more=k.Process32FirstW(handle,c.byref(row))
        if not more:return None
        while more:
            if row.exe.casefold()=='starcitizen.exe':return True
            more=k.Process32NextW(handle,c.byref(row))
        return False if k.GetLastError()==18 else None
    finally:k.CloseHandle(handle)

class GameState:
    """Require consecutive observations and allow short game restarts."""
    def __init__(self):
        self.running=None
        self.candidate=None
        self.since=0
    def observe(self,seen,now):
        if seen is None or seen==self.running:
            self.candidate=None
            return
        if seen!=self.candidate:
            self.candidate=seen
            self.since=now
        if now-self.since < (8 if seen is False and self.running else 1):return
        previous=self.running
        self.running=seen
        self.candidate=None
        if seen:return 'launch'
        if previous:return 'stop'

def startup_command(mode):
    if mode not in MODES:raise ValueError()
    if mode=='off':return ''
    if not storage.INSTALLED:raise ValueError('Use the Windows installer')
    return '"'+str(storage.ROOT/'VectorLive.exe')+'" --'+mode

def startup_mode():
    if not storage.INSTALLED:return 'off'
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as key:
            value=winreg.QueryValueEx(key,ENTRY)[0]
        return next((m for m in MODES if value==startup_command(m)),'off')
    except OSError:return 'off'

def set_startup(mode):
    command=startup_command(mode)
    if not storage.INSTALLED:return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as key:
        if command:winreg.SetValueEx(key,ENTRY,0,winreg.REG_SZ,command)
        else:
            try:winreg.DeleteValue(key,ENTRY)
            except FileNotFoundError:pass

def memory_mb():
    if sys.platform!='win32':return None
    class Counters(c.Structure):
        _fields_=[('size',w.DWORD),('faults',w.DWORD),('peak',c.c_size_t),('working',c.c_size_t),('rest',c.c_size_t*6)]
    obj=Counters()
    obj.size=c.sizeof(obj)
    if c.windll.psapi.GetProcessMemoryInfo(w.HANDLE(-1),c.byref(obj),obj.size):
        return round(obj.working/1048576,1)

class Performance:
    def __init__(self):
        self.lock=threading.Lock()
        self.last=time.monotonic()
        self.cpu=time.process_time()
        self.pct=None
    def snapshot(self,client):
        with self.lock:
            now=time.monotonic()
            if now-self.last>=.5:
                cpu=time.process_time()
                self.pct=round(100*(cpu-self.cpu)/(now-self.last)/(os.cpu_count() or 1),2)
                self.last,self.cpu=now,cpu
            with client.lock:
                age=max(0,now-client.last) if client.session else None
                recent=[s for s in client.frames if now-s<=3]
            hz=0
            if len(recent)>1 and recent[-1]>recent[0] and age is not None and age<1:
                hz=round((len(recent)-1)/(recent[-1]-recent[0]),1)
            return dict(cpu=self.pct,memory=memory_mb(),hz=hz,age=None if age is None else round(age*1000))

def report(server):
    # Construct only from typed service counters. Do not serialize state or config.
    h=server.services.health()
    motor=server.orion.status()
    mic=server.cockpit.input.status()
    guard=getattr(server,'panel_guard',None)
    return dict(version=app_version.BUILD_ID,runtime='installed' if storage.INSTALLED else 'portable',
                os=sys.platform,replay=server.launcher.replay,
                services=h['services'],performance=h['performance'],uptime=h['uptime'],
                dropped=h['dropped'],failures=h['failures'],
                events=[dict(component=e['component'],state=e['state']) for e in h['events']],
                devices=dict(stick=bool(motor['stick']),throttle=bool(motor['throttle']),
                    micActive=bool(mic['active']),inputError=bool(mic['error']),
                    displays=len(server.launcher.screens),panels=len(server.launcher.running),
                    touchCount=guard.router.taps if guard else None,
                    filtered=guard.promoted if guard else None))

def screen_ids(screens):
    """Only trust a unique serial. Never send the serial to the browser."""
    from hashlib import sha256
    result={}
    for name,s in screens.items():
        serial=s.serialNumber().strip()
        result[name]=sha256(repr((s.manufacturer(),s.model(),serial)).encode()).hexdigest() if serial else ''
    return {key:value if list(result.values()).count(value)==1 else '' for key,value in result.items()}

def resolve(names,saved,current):
    if not isinstance(names,list) or not 1<=len(names)<=2:return []
    resolved=[]
    for i,name in enumerate(names):
        if not isinstance(name,str):return []
        identity=saved[i] if isinstance(saved,list) and len(saved)==len(names) else ''
        if identity:
            matches=[k for k,v in current.items() if identity==v]
            if len(matches)!=1:return []
            name=matches[0]
        if name not in current or name in resolved:return []
        resolved.append(name)
    return resolved
