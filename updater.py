"""Local Control Center updates. Never accept a URL, path or public key from a client."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
import urllib.request as http

import app_version
import integration314
import storage
from update_manifest import authenticated, check_file, identity, require, timestamp

REPO = 'Kaden-Birch/Vector-Live'
DESKTOP_MUTEX = r'Local\VectorLiveDesktop313'
LIST = 'https://api.github.com/repos/'+REPO+'/releases?per_page=100'
ASSETS = 'https://github.com/'+REPO+'/releases/download/'


class Redirects(http.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        if u.scheme != 'https' or u.netloc not in (
                'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
            raise ValueError('Unexpected release host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url, limit, dest=None, progress=None):
    req = http.Request(url,headers={'User-Agent':'Vector-Live-Updater','Accept-Encoding':'identity'})
    with http.build_opener(Redirects()).open(req,timeout=20) as response:
        require(response.status==200,'Unexpected response')
        if dest is None:
            raw = response.read(limit+1)
            require(len(raw)<=limit,'Oversized response')
            return raw
        require(shutil.disk_usage(dest.parent).free > limit+64*1024**2,'Insufficient space')
        count = 0
        with dest.open('xb') as out:
            while block := response.read(256*1024):
                count += len(block)
                require(count<=limit,'Oversized installer')
                out.write(block)
                progress(count)
        require(count==limit,'Incomplete download')


def latest(channel, *, github=False):
    rows = json.loads(fetch(LIST, 8*1024*1024))
    require(isinstance(rows,list),'Invalid release listing')
    choices = []
    for row in rows:
        if row.get('draft') is not False or row.get('prerelease') is not (channel=='beta'):
            continue
        match = re.fullmatch(r'v(\d{1,5}\.\d{1,5}\.\d{1,5})(?:-beta\.([1-9]\d{0,5}))?',row['tag_name'])
        if match and bool(match[2])==(channel=='beta'):
            beta = int(match[2] or 0)
            tag,name = identity(match[1],channel,beta)
            if github:
                asset = next((a for a in row.get('assets',[]) if a.get('name')==name
                              and a.get('state')=='uploaded'),None)
                if not asset:continue
                digest = asset.get('digest') or ''
                size = asset.get('size')
                require(tag==row['tag_name'] and re.fullmatch('sha256:[0-9a-f]{64}',digest)
                        and type(size) is int and 0<size<=2**31,'Invalid GitHub asset')
                item = dict(tag=tag,artifact=name,size=size,sha256=digest[7:],
                            notes=(row.get('body') or '')[:16384])
            else:
                item = tag
            choices.append((app_version.rank(tag[1:]),item))
    return max(choices,key=lambda choice:choice[0])[1] if choices else None


def publisher(path, data, pins):
    # Use the OS trust policy, timestamp and pinned leaf certificate. No downloaded scripts.
    command = r"""
    $ErrorActionPreference='Stop'
    $s=Get-AuthenticodeSignature -LiteralPath $env:VECTOR_CHECK_FILE
    if ($s.Status -ne 'Valid' -or !$s.TimeStamperCertificate) {exit 1}
    $sha=[Security.Cryptography.SHA256]::Create()
    [BitConverter]::ToString($sha.ComputeHash($s.SignerCertificate.RawData)).Replace('-','').ToLowerInvariant()
    (Get-Item -LiteralPath $env:VECTOR_CHECK_FILE).VersionInfo.FileVersion
    """
    exe = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([exe,'-NoProfile','-NonInteractive','-Command',command],
                            env=dict(os.environ,VECTOR_CHECK_FILE=str(path)),capture_output=True,
                            text=True,timeout=60,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    fingerprint, version = result.stdout.strip().splitlines()
    require(fingerprint in pins['publisher_sha256'] and version==data['version'],'Publisher mismatch')


def newer(data):
    return app_version.rank(data['tag'][1:]) > app_version.rank(app_version.BUILD_ID)


def approved(raw, signature, pins, cfg):
    channel = cfg.get('channel','stable')
    data = authenticated(raw,signature,pins,channel)
    seq, previous = cfg.get(channel,[0,''])
    digest = hashlib.sha256(raw).hexdigest()
    require(data['sequence']>seq or (data['sequence']==seq and previous==digest),'Stale release')
    return data,digest


def read_config():
    path = storage.DATA/'updates.json'
    return storage.load(path) if path.exists() else {}


def trust():
    return storage.load(storage.ROOT/'release/trust.json')


def idle():
    return integration314.game_running() is False


class Updates:
    def __init__(self, host, recovery=False):
        self.host = host
        self.lock = threading.RLock()
        self.closed = threading.Event()
        self.folder = storage.DATA/'Updates'
        self.busy = self.ready = self.launch = self.restore = False
        self.rollback = None
        if storage.INSTALLED and not host.replay:
            try:
                from recovery import profiles
                manager = profiles()
                if manager.read().get('point'):
                    old = manager.previous()
                    if not old or (manager.programs/old/'VectorLive.exe').is_file():
                        self.rollback = old or 'previous profile'
            except (OSError,ValueError,KeyError):
                pass
        self.item = self.worker = None
        self.message = 'Check for a new release.'
        self.received = 0
        self.block = ''
        self.pins,self.cfg = {},{}
        if host.replay:
            self.block = 'Updates are unavailable in replay. Switch to the live game to manage updates.'
        elif not storage.INSTALLED:
            self.block = 'Portable copy. Back up this folder and upgrade manually from a fresh source archive.'
        elif recovery:
            self.block = 'Recovery mode. Exit normally and restart before updating.'
        else:
            try:
                self.pins,self.cfg = trust(),read_config()
                require(isinstance(self.cfg,dict) and self.channel in ('stable','beta'),'Settings')
                require(isinstance(self.cfg.get('checked',0),int),'Time')
                require(isinstance(self.pins,dict),'Trust')
            except Exception:
                self.pins,self.cfg = {},{}
                self.block = 'Update settings unavailable. Check the installation and profile.'

    @property
    def channel(self):
        return self.cfg.get('channel','stable')

    @property
    def github(self):
        # Explicit distribution policy, never a fallback for failed signatures.
        return self.pins.get('distribution')=='github'

    @property
    def automatic(self):
        return self.cfg.get('auto',self.github) is True

    def enabled(self):
        return bool(not self.block and (self.github or
                    self.pins.get(self.channel) and self.pins.get('publisher_sha256')))

    def cleanup_installed(self):
        # Only remove bytes we previously recorded as an updater download.
        cached = self.cfg.get('download')
        if not isinstance(cached,dict) or cached.get('build') != app_version.BUILD_ID:
            return
        path = self.folder/('VectorLiveSetup-'+app_version.BUILD_ID+'-x64.exe')
        try:
            from update_manifest import digest
            if path.exists():
                # Windows expands 8.3 aliases (e.g. RUNNER~1) during resolve().
                # Check the entries themselves for links and junctions instead.
                from recovery import regular
                try:
                    for entry in (*reversed(path.parents), path):
                        regular(entry)
                except ValueError:
                    return
                if digest(path)!=cached.get('sha256'):
                    return
                path.unlink()
            self.save(download=None)
        except OSError:
            pass  # Setup can still hold the file open. Retry on the next launch.

    def start(self):
        if not self.block:
            self.cleanup_installed()
        if self.enabled() and self.github:
            if self.automatic:self.request({'op':'check'})
            threading.Thread(target=self.monitor,daemon=True,name='Vector release monitor').start()
        elif self.enabled() and self.automatic and timestamp()-self.cfg.get('checked',0)>=86400:
            self.request({'op':'check'})

    def monitor(self):
        while not self.closed.wait(6*3600):
            with self.lock:
                if self.automatic and not (self.closed.is_set() or self.busy or self.launch or self.restore):
                    self.request({'op':'check'})

    def save(self, **changes):
        cfg = {**self.cfg,**changes}
        storage.write(storage.DATA/'updates.json',cfg)
        self.cfg = cfg

    def status(self):
        item = self.item or {}
        blocked = bool((self.ready or self.rollback) and (self.host.game.running is not False or not idle()))
        paused = self.ready and blocked
        return dict(version=app_version.BUILD_ID,channel=self.channel,auto=self.automatic,github=self.github,
                    checked=self.cfg.get('checked'),busy=self.busy,enabled=self.enabled(),ready=self.ready,
                    paused=paused,configurable=not self.block and (self.github or bool(self.pins.get('publisher_sha256'))),
                    message=self.block or (self.message if self.enabled() else
                        'This preview has no trusted release configured for this channel.'),
                    tag=item.get('tag'),notes=item.get('notes'),size=item.get('size'),received=self.received,
                    launching=self.launch or self.restore,rollback=self.rollback,restorePaused=blocked)

    def request(self, req):
        with self.lock:
            op = req.get('op')
            if op=='status':
                return self.status()
            require(not self.busy and not self.launch and not self.restore and not self.closed.is_set(),'Unavailable')
            if op=='restore':
                require(self.rollback and req.get('confirm') is True and
                        self.host.game.running is False and idle(),'Cannot restore')
                self.host.request({'op':'exit'})
                self.restore = True
                self.message = 'Closing Vector to restore the previous profile.'
                return self.status()
            require(not self.block,'Unavailable')
            if op=='settings':
                require(self.github or self.pins.get('publisher_sha256'),'Unavailable')
                require(req.get('channel') in ('stable','beta') and type(req.get('auto')) is bool,'Settings')
                changed = self.channel!=req['channel']
                if changed:
                    self.reset()
                self.save(channel=req['channel'],auto=req['auto'],checked=0 if changed else self.cfg.get('checked',0))
                return self.status()
            require(self.enabled(),'No trust')
            if op=='show':
                require(self.github and self.ready and self.item and req.get('tag')==self.item['tag'],'State')
                os.startfile(str(self.folder),'explore')
                return self.status()
            if op=='discard':
                self.reset()
                return self.status()
            require(op in ('check','download','install'),'Operation')
            if op!='check':
                require(self.item and req.get('tag')==self.item['tag'] and self.ready==(op=='install'),'State')
            if op=='install':
                require(not self.github,'Manual installation only')
                require(req.get('confirm') is True and self.host.game.running is False and idle(),'Game active')
            self.busy = True
            self.message = {'check':'Checking GitHub Releases…','download':'Downloading and verifying…',
                            'install':'Verifying before shutdown…'}[op]
            self.worker = threading.Thread(target=self.run,args=(op,),daemon=True,name='Vector updates')
            self.worker.start()
            return self.status()

    def reset(self):
        if self.item and self.ready:
            path = self.folder/self.item['artifact']
            if path.exists():
                try:check_file(path,self.item)
                except ValueError:pass
                else:path.unlink()
        self.item = None
        self.ready = False
        self.received = 0
        self.message = 'Check for a new release.'

    def progress(self,count):
        if self.closed.is_set():
            raise InterruptedError()
        self.received = count

    def check(self):
        if self.github:
            data = latest(self.channel,github=True)
            with self.lock:
                if self.closed.is_set():return
                self.save(checked=timestamp())
                if self.item and self.item!=data:
                    self.item=None
                    self.received=0
                    self.ready=False
                if not data or not newer(data):return 'No newer installer on this channel.'
                self.item=data
                self.ready=False
                path=self.folder/data['artifact']
                if path.exists():
                    try:check_file(path,data)
                    except ValueError:pass
                    else:
                        self.ready=True
                        return 'Installer downloaded. Open the folder to run setup.'
                return 'A new installer is available.'
        tag = latest(self.channel)
        data = None
        changes = {}
        if tag:
            base = ASSETS+tag+'/'
            raw = fetch(base+'manifest.json',131072)
            sig = fetch(base+'manifest.sig',64)
            data,token = approved(raw,sig,self.pins,self.cfg)
            require(data['tag']==tag,'Tag mismatch')
            changes[self.channel] = [data['sequence'],token]
        with self.lock:
            if self.closed.is_set():
                return
            self.save(checked=timestamp(),**changes)
            if self.item and (not data or data!=self.item):
                self.reset()
            if data and newer(data):
                self.item,self.raw,self.signature = data,raw,sig
                return 'Verified download ready.' if self.ready else 'A signed update is available.'
            return 'No newer release found on this channel.'

    def download(self):
        data = self.item
        self.folder.mkdir(exist_ok=True)
        self.received = 0
        with tempfile.TemporaryDirectory(dir=self.folder) as tmp:
            path = Path(tmp)/data['artifact']
            fetch(ASSETS+data['tag']+'/'+path.name,data['size'],path,self.progress)
            check_file(path,data)
            if not self.github:
                publisher(path,data,self.pins)
                approved(self.raw,self.signature,self.pins,self.cfg)
            with self.lock:
                if not self.closed.is_set():
                    self.save(download=dict(build=data['tag'][1:],sha256=data['sha256']))
                    path.replace(self.folder/path.name)
                    self.ready = True
        if self.github:return 'Installer downloaded. Open the folder to run setup.'
        return 'Verified download ready. Back up your profile before installing.'

    def install(self):
        data,_ = approved(self.raw,self.signature,self.pins,self.cfg)
        path = self.folder/data['artifact']
        check_file(path,data)
        publisher(path,data,self.pins)
        with self.lock:
            if self.closed.is_set() or self.host.game.running is not False or not idle():
                return 'Installation deferred. Confirm again after exiting the game.'
            self.host.request({'op':'exit'})
            self.launch = True
        return 'Closing Vector. Follow the installer prompts.'

    def run(self,op):
        try:
            message = getattr(self,op)()
            if (op=='check' and self.github and self.automatic and self.item
                    and not self.ready and not self.closed.is_set()):
                op='download'
                self.message='Downloading from GitHub Releases…'
                message=self.download()
        except Exception:
            message = {'check':'Check failed. Check your connection or try again later.',
                       'download':'Download or verification failed. Retry or discard this update.',
                       'install':'Verification failed. Discard this download and check again.'}[op]
        with self.lock:
            self.busy = False
            self.message = message

    def close(self):
        with self.lock:
            self.closed.set()
            launch = self.launch
            if self.restore:
                import host39
                host39.recover_requested = True
        if launch:
            # Only a confirmed install gets a handoff, after the desktop loop has exited.
            child = subprocess.Popen([sys.executable,'-B',str(storage.ROOT/'updater.py')],
                                     stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
            child.stdin.write(self.raw+b'\n'+self.signature)
            child.stdin.close()


def finish(packet):
    require(storage.INSTALLED,'Installed builds only')
    raw,sig = packet.split(b'\n',1)
    cfg,pins = read_config(),trust()
    data,token = approved(raw,sig,pins,cfg)
    require(cfg[data['channel']]==[data['sequence'],token] and newer(data),'No matching update')
    path = storage.DATA/'Updates'/data['artifact']
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenMutexW.restype = wintypes.HANDLE
    kernel.CreateFileW.restype = wintypes.HANDLE
    for _ in range(120):
        mutex = kernel.OpenMutexW(0x100000,False,DESKTOP_MUTEX)
        if not mutex:
            require(ctypes.get_last_error()==2,'Cannot confirm shutdown')
            break
        kernel.CloseHandle(wintypes.HANDLE(mutex))
        time.sleep(.25)
    else:
        raise TimeoutError()
    handle = kernel.CreateFileW(str(path),0x80000000,1,None,3,0,None)
    require(handle!=ctypes.c_void_p(-1).value,'Cannot lock installer')
    try:
        check_file(path,data)
        publisher(path,data,pins)
        require(idle(),'Cannot install during play')
        subprocess.Popen([str(path)],cwd=path.parent)
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


if __name__=='__main__':
    try:
        with os.fdopen(0,'rb',closefd=False) as pipe:
            finish(pipe.read(131138))
    except Exception:
        ctypes.windll.user32.MessageBoxW(None,'Update stopped. Reopen Vector and check again after exiting the game.',
                                        'Vector Live',0x10)
