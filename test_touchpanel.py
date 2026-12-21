"""Exercise the message router without installing a Windows callback."""
from touchpanel import (WindowGuard,Contacts,UPDATE,DOWN,UP,ENTER,LEAVE,
                        LOST,ACTIVATE,CANCELED,MOUSE_ACTIVATE,NO_ACTIVATE)
from ctypes import cast,POINTER
from ctypes.wintypes import UINT,POINT

def run():
    events=[]
    guard=WindowGuard.__new__(WindowGuard)
    guard.router=Contacts(lambda *args:events.append(args))
    guard.error='';guard.touch_ids=set()
    guard.forward=lambda *args:99
    def device(pid,out):
        if pid==8:return 0
        cast(out,POINTER(UINT))[0]=2 if pid<7 else 4
        return 1
    def convert(hwnd,xy):
        p=cast(xy,POINTER(POINT)).contents
        p.x+=1920;p.y-=1440
        return 1
    guard.pointer_type=device;guard.to_client=convert
    def send(msg,pid=2,flags=0):
        return guard.dispatch(1,msg,pid|(flags<<16),((-1900)&65535)|(1480<<16),293,0)
    assert send(ACTIVATE)==send(MOUSE_ACTIVATE)==NO_ACTIVATE
    for msg in (ENTER,DOWN,UPDATE,UP,LEAVE):assert send(msg)==0
    assert events==[(k,20,40) for k in ('press','move','release')]
    events.clear()
    for pid in [7,8]:
        for msg in (ENTER,DOWN,UPDATE,UP,LEAVE):assert send(msg,pid)==99
    assert send(0x201)==99 and not events
    send(DOWN);send(DOWN,3);send(UPDATE,3);send(UP,3);send(LOST);send(UP)
    assert events==[('press',20,40),('cancel',0,0)]
    events.clear()
    send(DOWN);send(UP,2,CANCELED)
    assert events==[('press',20,40),('cancel',0,0)]
    assert not guard.error and guard.router.taps==3 and guard.router.moves==1
    print('Window message routing, signed monitor offsets, cancellation, second finger and physical mouse bypass PASS')
if __name__=='__main__':run()
