from bridge import Client, feedback_channels
def test_channels():
    c=Client('fixture',True)
    frame={'ship':{'class_name':'A'},'seat':'Pilot','feedback':{'linear':{'x':{'damping':0}}}}
    assert not feedback_channels(frame)
    session=(None,set())
    c.publish(dict(frame,gunfire=.5,shaker=.2,feedback={'angular':{'x':{'resistance':.1}}}),session)
    c.publish(frame,session)
    assert c.snapshot()['channels']==['Angular','Recoil','Shaker']
    c.publish(dict(frame,seat='Turret'),session)
    assert not c.snapshot()['channels']
    c.publish(dict(frame,gunfire=1),session)
    c.publish(dict(frame,ship={'class_name':'B'}),session)
    assert not c.snapshot()['channels']
    c.publish(dict(frame,gunfire=1),session)
    c.publish({})
    assert not c.snapshot()['channels']
if __name__=='__main__':
    test_channels()
