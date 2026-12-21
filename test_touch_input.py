import unittest
from touchpanel import WindowGuard,Contacts,ACTIVATE,NO_ACTIVATE,touch_mouse

class Touch(unittest.TestCase):
    def test_messages(self):
        self.assertTrue(touch_mouse(0xff5157ab))
        self.assertFalse(touch_mouse(0xff515721))
        self.assertFalse(touch_mouse(0))
        events=[];g=WindowGuard.__new__(WindowGuard);g.router=Contacts(lambda *a:events.append(a))
        g.extra=lambda:0xff515780;g.promoted=0;g.fallback=False;g.hwnd=4;g.error=''
        g.forward=lambda *args:77
        def send(msg):return g.dispatch(4,msg,0,60<<16|45,0,0)
        self.assertEqual(send(ACTIVATE),NO_ACTIVATE)
        g.last_touch=1e20
        for m in (0x201,0x200,0x202):self.assertEqual(send(m),0)
        self.assertFalse(events)
        g.last_touch=-1
        for m in (0x201,0x200,0x202):self.assertEqual(send(m),0)
        self.assertEqual(events,[('press',45,60),('move',45,60),('release',45,60)])
        g.extra=lambda:0
        self.assertEqual(send(0x201),77)
        self.assertEqual(g.promoted,6)
        self.assertEqual(g.error,'')
if __name__=='__main__':unittest.main()
