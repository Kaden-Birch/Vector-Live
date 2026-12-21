"""Poll physical joystick buttons on the copilot worker only."""
import os,ctypes,sys
class PTT:
    def __init__(self):
        self.until=0;self.note='';self.joys=None;self.block=False;self.last=None
    def pump(self):
        if self.joys is None:
            os.environ['SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS']='1'
            os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
            import pygame as pg
            pg.display.init();pg.joystick.init()
            self.pg=pg
            self.joys=[pg.joystick.Joystick(i) for i in range(pg.joystick.get_count())]
        self.pg.event.pump();self.pg.event.clear()
    def buttons(self):
        self.pump()
        return {(j.get_guid(),i,k):bool(j.get_button(k)) for i,j in enumerate(self.joys) for k in range(j.get_numbuttons())}
    def read(self,prefs,now):
        b=prefs.data['bind']
        if self.until:
            if now>=self.until:
                self.until=0;self.note='Capture timed out';return False
            try:
                keys=self.buttons()
                if not keys:self.note='No HOTAS buttons found. Connect and restart.';self.until=0
                if self.last is not None:
                    for key,v in keys.items():
                        if v and self.last.get(key) is False:
                            g,i,k=key
                            prefs.put(bind=dict(joy=list(key),label=self.joys[i].get_name()[:32]+' · B'+str(k+1)))
                            self.note='Bound. Release before speaking.';self.until=0;self.block=True;break
                self.last=keys
            except Exception:self.note='Joystick unavailable. Restart with the HOTAS connected.';self.until=0
            return False
        if 'joy' in b:
            try:
                keys=self.buttons()
                if tuple(b['joy']) not in keys:raise ValueError()
                down=keys[tuple(b['joy'])]
            except Exception:self.note='HOTAS disconnected. Restart and rebind.';return False
        else:down=sys.platform=='win32' and bool(ctypes.windll.user32.GetAsyncKeyState(b['key'])&0x8000)
        if self.block:
            if not down:self.block=False;self.note=''
            return False
        return down
