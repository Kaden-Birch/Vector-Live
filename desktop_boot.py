"""Windows desktop startup, single-instance activation and first-run migration."""
import ctypes
import os
from pathlib import Path
import runpy
import shutil
import sqlite3
import sys
import tempfile

import storage
import app_version

def import_previous(source,dest):
    """Stage the entire import next to a new profile, then rename once."""
    source=source.resolve()
    if dest.exists() or not (source/'Start.cmd').is_file() or not (source/'telemetry.pb').is_file():
        raise ValueError('Choose the previous Vector Live program folder')
    dest.parent.mkdir(exist_ok=True,parents=True)
    def regular(p):
        return p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(source)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        stage=Path(folder)/'Data'
        stage.mkdir()
        for name in (*storage.BACKUP_FILES,'launch.json','atlas-notes.json','atlas-pins.json','telemetry.dpapi'):
            p=source/name
            if not regular(p):continue
            if p.suffix=='.json':
                value=storage.load(p)
                if not isinstance(value,(dict,list)):raise ValueError('Invalid profile')
            shutil.copyfile(p,stage/name)
        for sub,patterns in [('models',('*.glb',)),('voices',('en_US-lessac-medium.onnx','en_US-lessac-medium.onnx.json',
                'en_US-lessac-high.onnx','en_US-lessac-high.onnx.json'))]:
            for pattern in patterns:
                for p in (source/sub).glob(pattern):
                    if regular(p):
                        (stage/sub).mkdir(exist_ok=True)
                        shutil.copyfile(p,stage/sub/p.name)
        old=source/'flights.sqlite'
        if regular(old):
            from contextlib import closing
            with closing(sqlite3.connect(old.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(stage/old.name)) as dst:
                src.backup(dst)
            with closing(storage.open_recorder(stage/old.name)) as db:
                if db.execute('PRAGMA quick_check').fetchone()!=('ok',):raise ValueError('Invalid recording')
        stage.rename(dest)

def first_run():
    if storage.DATA.exists():return
    from ctypes import wintypes as w
    user=ctypes.windll.user32
    shell=ctypes.windll.shell32
    class Browse(ctypes.Structure):
        _fields_=[('hwndOwner',w.HWND),('root',ctypes.c_void_p),('display',w.LPWSTR),
                  ('title',w.LPCWSTR),('flags',w.UINT),('callback',ctypes.c_void_p),
                  ('param',w.LPARAM),('image',ctypes.c_int)]
    shell.SHBrowseForFolderW.restype=ctypes.c_void_p
    while True:
        reply=user.MessageBoxW(None,'Import a previous portable Vector Live folder? Close the old app first.\n\nYes copies settings, game credentials, saved notes, models and recordings, including your existing LAN and microphone preferences. Choose the folder containing Start.cmd.\n\nNo starts a new profile. Cancel exits.','Vector Live • First launch',0x23)
        if reply==2:raise SystemExit(0)
        if reply==7:
            storage.DATA.mkdir(parents=True,exist_ok=True)
            break
        display=ctypes.create_unicode_buffer(260)
        info=Browse(None,None,ctypes.cast(display,w.LPWSTR),'Choose the old Vector Live folder containing Start.cmd',0x11,None,0,0)
        item=shell.SHBrowseForFolderW(ctypes.byref(info))
        if not item:continue
        path=ctypes.create_unicode_buffer(260)
        try:
            if not shell.SHGetPathFromIDListW(ctypes.c_void_p(item),path):continue
        finally:
            ctypes.windll.ole32.CoTaskMemFree(ctypes.c_void_p(item))
        try:
            import_previous(Path(path.value),storage.DATA)
            break
        except (OSError,ValueError,sqlite3.Error):
            user.MessageBoxW(None,'Import failed. Check the source folder, flight log and available space. Your old installation is unchanged.','Vector Live',0x10)

_event=None
def reopen_requested():
    global _event
    if not storage.INSTALLED:return False
    kernel=ctypes.windll.kernel32
    if _event is None:
        kernel.OpenEventW.restype=ctypes.c_void_p
        _event=kernel.OpenEventW(0x100000,False,'Local\\VectorLiveShow313') or 0
    return bool(_event and kernel.WaitForSingleObject(ctypes.c_void_p(_event),0)==0)

def wait_for_game():
    """Minimal login tray until the game or the user requests the full app."""
    from PySide6.QtWidgets import QApplication,QMenu,QSystemTrayIcon
    from PySide6.QtCore import Qt,QTimer,QEventLoop
    from PySide6.QtGui import QIcon
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from integration314 import game_running
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_SynthesizeMouseForUnhandledTouchEvents,False)
    app=QApplication(['Vector','-platform','windows:nomousefromtouch'])
    app.setQuitOnLastWindowClosed(False)
    if not QSystemTrayIcon.isSystemTrayAvailable():return app,False
    tray=QSystemTrayIcon(QIcon(str(storage.ROOT/'vector.ico')),app)
    tray.setToolTip('Vector Live • Waiting for Star Citizen')
    menu=QMenu()
    loop=QEventLoop()
    menu.addAction('Open Vector Live',lambda:loop.exit(1))
    menu.addAction('Exit Vector Live',lambda:loop.exit(2))
    tray.setContextMenu(menu)
    tray.activated.connect(lambda why:loop.exit(1) if why==QSystemTrayIcon.ActivationReason.DoubleClick else None)
    tray.show()
    def check():
        if reopen_requested():loop.exit(1)
        elif game_running():loop.exit(0)
    timer=QTimer()
    timer.timeout.connect(check)
    timer.start(1500)
    result=loop.exec()
    timer.stop()
    tray.hide()
    tray.deleteLater()
    if result==2:raise SystemExit(0)
    return app,result==0

def recovery_notice(previous):
    target = ('Vector Live '+previous) if previous else 'the previous installation'
    ctypes.windll.user32.MessageBoxW(None,
        'The previous profile was restored. Open '+target+' from Start. '
        'The newer profile was retained under Vector Live\\Recovery.',
        'Vector Live recovery',0x40)


def before_start(manager, manual):
    state = manager.read()
    if state.get('restore'):
        recovery_notice(manager.resume())
        raise SystemExit(0)
    if state.get('trial'):
        recovery_notice(manager.restore())
        raise SystemExit(0)
    if manual:
        if not state.get('point'):
            ctypes.windll.user32.MessageBoxW(None,'No previous profile is available.','Vector Live',0x40)
        elif ctypes.windll.user32.MessageBoxW(None,
                'Restore the pre-upgrade profile? Close the game first. '
                'New recordings and changes will remain in a separate recovery folder.',
                'Vector Live recovery',0x134)==6:
            from integration314 import game_running
            if game_running() is not False:
                raise RuntimeError('Close the game before recovery')
            recovery_notice(manager.restore())
        raise SystemExit(0)


if __name__=='__main__':
    sys.stdout=sys.stderr=open(os.devnull,'w')
    try:
        import recovery
        if (storage.ROOT/'install.pending').exists():
            raise RuntimeError('Incomplete installer')
        manager = recovery.profiles()
        before_start(manager,'--recover' in sys.argv)
        existed = storage.DATA.exists()
        if not existed and manager.read().get('active'):
            raise RuntimeError('Missing profile')
        first_run()
        background='--tray' in sys.argv
        if '--game' in sys.argv:
            login_app,background=wait_for_game()
        manager.begin(existed)
        for sub in ('models','voices','Logs'):(storage.DATA/sub).mkdir(exist_ok=True)
        import host39
        marker=storage.DATA/'desktop.running'
        host39.recovering=marker.exists()
        host39.background=background and not host39.recovering
        marker.write_text(app_version.VERSION)
        sys.argv=[str(storage.ROOT/'bridge.py'),'--native']+(['--replay'] if '--replay' in sys.argv else [])
        try:
            runpy.run_module('bridge',run_name='__main__')
        except SystemExit as result:
            if result.code in (None,0,33):
                marker.unlink(missing_ok=True)
                manager.commit()
            raise
        marker.unlink(missing_ok=True)
        if getattr(host39,'recover_requested',False):
            from integration314 import game_running
            if game_running() is False:
                recovery_notice(manager.restore())
            else:
                manager.commit()
                ctypes.windll.user32.MessageBoxW(None,'Restore stopped. Close the game and try again.','Vector Live',0x30)
        else:
            manager.commit()
    except Exception as exc:
        import traceback
        stack=traceback.extract_tb(exc.__traceback__)
        location='\n'.join(f'{Path(f.filename).name}  {f.lineno}' for f in stack[-6:])
        message=f'Startup failed ({type(exc).__name__}).\n{location}\n\nA failed upgrade will attempt profile recovery on the next launch. Keep both installations and the Recovery folder.'
        ctypes.windll.user32.MessageBoxW(None,message,'Vector Live',0x10)
        raise SystemExit(42)
