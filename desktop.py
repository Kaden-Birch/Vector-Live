"""Windows UI integration."""
from storage import DATA as ROOT, read, write
from journey import Journey
import app_version

def monitors(screens,root=ROOT):
    path=root/'monitors.json'
    names=[s.name() for s in screens]
    last=read(path).get('screens')
    prev=''
    if isinstance(last,list) and last and all(names.count(n)==1 for n in last):
        prev=','.join(str(names.index(n)+1) for n in last)
    text=input('Display number (or primary,secondary)'+(' ['+prev+']' if prev else '')+': ').strip() or prev
    if not all(v.strip().isdigit() for v in text.split(',')):raise SystemExit('Invalid display')
    ids=[int(v)-1 for v in text.split(',')]
    if len(ids)>2 or len(set(ids))!=len(ids) or not all(0<=i<len(names) for i in ids):raise SystemExit('Invalid display')
    try:write(path,{'screens':[names[i] for i in ids]})
    except OSError:print('Display selection not saved.')
    return ids

def tray(app,views,server):
    from PySide6.QtWidgets import QMenu,QSystemTrayIcon,QStyle
    if not QSystemTrayIcon.isSystemTrayAvailable():return
    icon=app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
    if not app.windowIcon().isNull():icon=app.windowIcon()
    t=QSystemTrayIcon(icon,app);t.setToolTip('Vector Live '+app_version.BUILD_ID)
    menu=QMenu()
    def show():
        for v in views:v.show()
    def hide():
        server.orion.request(dict(op='stop'))
        for v in views:v.hide()
    from host39 import chrome
    menu.addAction('Control Center',lambda:chrome(server.center))
    import os
    if hasattr(os,'startfile'):
        menu.addAction('Open data folder',lambda:os.startfile(str(ROOT)))
    t.activated.connect(lambda reason: chrome(server.center) if reason==QSystemTrayIcon.ActivationReason.DoubleClick else None)
    menu.addAction('Show flight deck',show)
    menu.addAction('Hide and stop vibration',hide)
    menu.addAction('Stop vibration',lambda:server.orion.request(dict(op='stop')))
    menu.addSeparator()
    menu.addAction('Exit Vector Live',app.quit)
    t.setContextMenu(menu);t.show()
    return t,menu

