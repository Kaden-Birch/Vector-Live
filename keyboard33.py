"""Local Flight Director number editor for the primary display."""
def install(server,view):
    from PySide6.QtWidgets import QDialog,QLineEdit,QLabel,QVBoxLayout,QGridLayout,QPushButton
    from PySide6.QtCore import QTimer,Qt
    import queue,json
    server.editQueue=queue.Queue(1)
    timer=QTimer(view)
    def poll():
        if getattr(view,'editor33',None):return
        try:k,value=server.editQueue.get_nowait()
        except queue.Empty:return
        titles={'km':'Range  /  km','up':'Climb  /  degrees','down':'Descent  /  degrees','cruise':'Cruise AGL  /  m','final':'Arrival AGL  /  m','braking':'Braking  /  m/s²'}
        dlg=QDialog(view);view.editor33=dlg
        dlg.setWindowTitle('Vector  /  Flight plan')
        dlg.setStyleSheet('QDialog{background:#091824} QLabel,QLineEdit,QPushButton{background:#102a3c;color:#ddffff;font-size:21px;padding:8px;border:1px solid #376379;border-radius:6px} QPushButton{min-width:74px;min-height:30px} QPushButton:pressed{background:#167275}')
        v=QVBoxLayout(dlg);v.addWidget(QLabel(titles[k]));edit=QLineEdit(value);v.addWidget(edit)
        grid=QGridLayout();v.addLayout(grid)
        def press(label):
            if label=='Cancel':dlg.reject()
            elif label=='Apply':dlg.accept()
            elif label=='Clear':edit.clear()
            elif label=='⌫':edit.backspace()
            else:edit.insert(label)
            edit.setFocus()
        for i,label in enumerate('7 8 9 4 5 6 1 2 3 . 0 ⌫ Clear Cancel Apply'.split()):
            b=QPushButton(label);b.setAutoDefault(False);b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.clicked.connect(lambda _,a=label:press(a));grid.addWidget(b,i//3,i%3)
        edit.returnPressed.connect(dlg.accept)
        def finish(code):
            if code:
                payload=json.dumps([k,edit.text()[:24]])
                view.page().runJavaScript('window.commit33?.(...'+payload+')')
            view.editor33=None;dlg.deleteLater()
        dlg.finished.connect(finish);dlg.adjustSize()
        dlg.move(view.geometry().center()-dlg.rect().center());dlg.show();dlg.raise_();dlg.activateWindow()
        edit.setFocus();edit.selectAll()
    timer.timeout.connect(poll);timer.start(40)
