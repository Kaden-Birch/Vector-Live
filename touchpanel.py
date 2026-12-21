"""Window-local Windows touchscreen routing for Vector's Qt window.

Handles PT_TOUCH before default Windows mouse promotion. Only Vector's own
window and its own UI-thread children are subclassed. No input hooks, cursor positioning, or device changes.
"""
import ctypes as c
import time
from ctypes import wintypes as w

UPDATE, DOWN, UP = 0x245, 0x246, 0x247
ENTER, LEAVE, ACTIVATE, LOST = 0x249, 0x24a, 0x24b, 0x24c
POINTER_MESSAGES = (UPDATE, DOWN, UP, ENTER, LEAVE, ACTIVATE, LOST)
PT_TOUCH = 2
CANCELED = 0x8000
NO_ACTIVATE = 3
MOUSE_ACTIVATE = 0x21
CANCEL_MODE = 0x1f
NC_DESTROY = 0x82
QUERY_GESTURES = 0x2cc

def signed_pair(value):
    return c.c_int16(value & 65535).value, c.c_int16((value >> 16) & 65535).value

class Contacts:
    """Single-finger controls. Never switch to another finger mid-gesture."""
    def __init__(self, deliver):
        self.deliver = deliver
        self.contacts = set()
        self.primary = None
        self.taps = 0
        self.moves = 0

    def cancel(self):
        active = self.primary is not None
        self.contacts.clear()
        self.primary = None
        if active:
            self.deliver('cancel', 0, 0)

    def route(self, msg, pid, flags, pos):
        if msg == ACTIVATE:
            return NO_ACTIVATE
        if msg == LOST or flags & CANCELED:
            self.contacts.discard(pid)
            if pid == self.primary:
                self.primary = None
                self.deliver('cancel', 0, 0)
        elif msg == DOWN:
            first = not self.contacts
            self.contacts.add(pid)
            if first:
                self.primary = pid
                self.taps += 1
                self.deliver('press', *pos)
        elif msg == UPDATE and pid == self.primary:
            self.moves += 1
            self.deliver('move', *pos)
        elif msg == UP:
            self.contacts.discard(pid)
            if pid == self.primary:
                self.primary = None
                self.deliver('release', *pos)
        return 0

class LocalTouch:
    """Qt's in-process touch sequence, never a desktop mouse event."""
    def __init__(self, window):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import QPoint
        self.window = window
        self.device = QTest.createTouchDevice()
        self.events = QTest.touchEvent
        self.point = QPoint

    def __call__(self, action, x, y):
        if action == 'cancel':
            # Disarm any Chromium tap recognizer before ending a lost contact.
            self('move', -2048, -2048)
            self('release', -2048, -2048)
            return
        scale = self.window.devicePixelRatio()
        point = self.point(round(x / scale), round(y / scale))
        sequence = self.events(self.window, self.device, False)
        getattr(sequence, action)(0, point, self.window)
        sequence.commit(False)  # do not run another Windows event loop in WndProc

def api(dll,name,out,*args):
    fn=getattr(dll,name)
    fn.argtypes=args
    fn.restype=out
    return fn

def touch_mouse(extra):
    # Windows tablet signature, including the touch bit. Ignore pen and real mouse.
    return (extra & 0xffffff80)==0xff515780

class WindowGuard:
    """Lifetime is tied to the one Qt top-level window and UI thread."""
    def __init__(self,view):
        user=c.WinDLL('user32',use_last_error=True)
        common=c.WinDLL('comctl32',use_last_error=True)
        ptr=c.c_size_t
        signed=c.c_ssize_t
        signature=(w.HWND,w.UINT,ptr,signed)
        callback=c.WINFUNCTYPE(signed,*signature,ptr,ptr)
        self.forward=api(common,'DefSubclassProc',signed,*signature)
        self.install=api(common,'SetWindowSubclass',w.BOOL,w.HWND,callback,ptr,ptr)
        self.remove=api(common,'RemoveWindowSubclass',w.BOOL,w.HWND,callback,ptr)
        self.pointer_type=api(user,'GetPointerType',w.BOOL,w.UINT,c.POINTER(w.UINT))
        self.to_client=api(user,'ScreenToClient',w.BOOL,w.HWND,c.POINTER(w.POINT))
        self.is_touch=api(user,'IsTouchWindow',w.BOOL,w.HWND,c.POINTER(w.ULONG))
        self.unregister=api(user,'UnregisterTouchWindow',w.BOOL,w.HWND)
        hwnd=int(view.winId())
        self.router=Contacts(LocalTouch(view.windowHandle()))
        self.callback=callback(self.dispatch)
        self.hwnd=hwnd
        self.error=''
        self.touch_ids=set()
        self.promoted=0;self.focus='Waiting for touch';self.last_touch=-10.;self.fallback=False
        self.windows=set();self.previous=None;self.deadline=0
        self.map_points=api(user,'MapWindowPoints',c.c_int,w.HWND,w.HWND,c.POINTER(w.POINT),w.UINT)
        self.extra=api(user,'GetMessageExtraInfo',signed)
        self.foreground=api(user,'GetForegroundWindow',w.HWND)
        self.get_style=api(user,'GetWindowLongW',w.LONG,w.HWND,c.c_int)
        self.set_style=api(user,'SetWindowLongW',w.LONG,w.HWND,c.c_int,w.LONG)
        self.thread=api(user,'GetWindowThreadProcessId',w.DWORD,w.HWND,c.c_void_p)
        self.owner=self.thread(hwnd,None)
        enum_type=c.WINFUNCTYPE(w.BOOL,w.HWND,signed)
        self.enum=api(user,'EnumChildWindows',w.BOOL,w.HWND,enum_type,signed)
        self.visit=enum_type(self.child)
        try:
            self.attach(hwnd)
            self.refresh()
        except Exception:
            self.detach();raise

    def attach(self,h):
        if h not in self.windows:
            if not self.install(h,self.callback,293,0):raise OSError('Windows refused the Vector touch handler.')
            self.windows.add(h)
        if self.is_touch(h,None) and not self.unregister(h):
            raise OSError('Could not switch the panel to Windows pointer input.')

    def child(self,h,_):
        try:
            if self.thread(h,None)==self.owner:self.attach(h)
        except Exception as exc:self.error=str(exc)[:120]
        return True

    def refresh(self):
        if not self.hwnd:return
        style=self.get_style(self.hwnd,-20)
        if not style&0x08000000:
            self.set_style(self.hwnd,-20,style|0x08000000)
            if not self.get_style(self.hwnd,-20)&0x08000000:
                self.error='WS_EX_NOACTIVATE not set'
        self.attach(self.hwnd)
        self.enum(self.hwnd,self.visit,0)
        if self.previous and time.monotonic()>=self.deadline:
            current=self.foreground()
            if current==self.hwnd:self.focus='Panel gained focus'
            elif current==self.previous:self.focus='Focus unchanged'
            else:self.focus='Focus changed'
            self.previous=None

    def begin(self):
        if not hasattr(self,'foreground'):return
        self.previous=self.foreground();self.deadline=time.monotonic()+.12
        self.focus='Checking focus'

    def detach(self):
        for h in list(self.windows):
            if self.remove(h,self.callback,293):self.windows.discard(h)
        self.hwnd=None

    def dispatch(self,hwnd,msg,wp,lp,subclass,ref):
        try:
            if msg==NC_DESTROY:
                self.remove(hwnd,self.callback,293);self.windows.discard(hwnd)
                if hwnd==self.hwnd:self.hwnd=None
            elif msg in (MOUSE_ACTIVATE,ACTIVATE):
                # WM_POINTERACTIVATE precedes DOWN. Its lParam is an HWND.
                return NO_ACTIVATE
            elif 0x200<=msg<=0x20e and hasattr(self,'extra') and touch_mouse(self.extra()):
                self.promoted+=1
                # Some systems deliver only compatibility mouse input.
                if msg in (0x201,0x203) and time.monotonic()-self.last_touch>.35:
                    self.begin()
                    self.fallback=True
                if self.fallback and msg in (0x200,0x201,0x202,0x203):
                    point=w.POINT(*signed_pair(lp))
                    if hwnd!=self.hwnd:
                        self.map_points(hwnd,self.hwnd,c.byref(point),1)
                    self.router.route({0x200:UPDATE,0x201:DOWN,0x202:UP,0x203:DOWN}[msg],-1,0,(point.x,point.y))
                    if msg==0x202:self.fallback=False
                return 0
            elif msg==QUERY_GESTURES:
                return 0x1 | 0x10000  # disable press-and-hold and flicks here
            elif msg==CANCEL_MODE:
                self.router.cancel()
                self.touch_ids.clear();self.fallback=False
            elif msg in POINTER_MESSAGES:
                pid=wp & 65535
                kind=w.UINT()
                known=self.pointer_type(pid,c.byref(kind))
                if (known and kind.value==PT_TOUCH) or (not known and pid in self.touch_ids):
                    if msg in (DOWN,UPDATE,UP):
                        self.last_touch=time.monotonic()
                        if msg==DOWN:self.begin()
                    if msg in (ENTER,DOWN):
                        self.touch_ids.add(pid)
                    if msg in (UP,LOST,LEAVE):
                        self.touch_ids.discard(pid)
                    position=w.POINT(*signed_pair(lp))
                    if msg in (DOWN,UPDATE,UP) and not self.to_client(getattr(self,"hwnd",hwnd),c.byref(position)):
                        self.router.cancel()
                        return 0
                    return self.router.route(msg,pid,(wp>>16)&65535,(position.x,position.y))
        except Exception as exc:
            if not self.error:
                self.error=str(exc)[:120] or type(exc).__name__
                print('Panel touch error:',self.error,flush=True)
            if msg in POINTER_MESSAGES:
                return NO_ACTIVATE if msg==ACTIVATE else 0
        return self.forward(hwnd,msg,wp,lp)
