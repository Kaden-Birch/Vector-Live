"""Exercise the two real HTTP handlers with a synthetic pilot and input spy."""
import json, threading, time
from http.client import HTTPConnection
from types import SimpleNamespace
from unittest.mock import Mock
from bridge import Handler, ThreadingHTTPServer
from link38 import Remote
from guide_feed import sample
from queue import Queue

def check():
    ship=dict(type=1,class_name="Test",flight=dict(instruments=dict(altitude=250,radar_altitude=110,heading=83,speed=0,vertical_speed_indicator=0)),master_mode=dict(mode=2))
    client=SimpleNamespace(packet=dict(flying=True,seq=9,ship=ship),lock=threading.Lock(),last=time.monotonic(),trigger=Mock())
    assert sample(client)['pilot']
    client.last-=1
    assert not sample(client)['pilot']
    client.last=time.monotonic()
    ship['quantum_travel']={'state':3}
    assert not sample(client)['pilot']
    del ship['quantum_travel']
    for handler in (Handler, Remote):
        with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
            server.host='127.0.0.1:'+str(server.server_port)
            server.key='deck'
            server.client=client
            server.root=server
            server.control=True
            server.done=threading.Event()
            server.editQueue=Queue()
            threading.Thread(target=server.serve_forever,daemon=True).start()
            def send(path,payload=None):
                conn=HTTPConnection(server.host,timeout=3)
                headers={'Origin':'http://'+server.host,'X-Vector':'deck','X-Vector-Deck':'1','Content-Type':'application/json'}
                conn.request('POST' if payload else 'GET',path,json.dumps(payload) if payload else None,headers)
                res=conn.getresponse()
                body=res.read()
                conn.close()
                return res.status,body
            try:
                client.last=time.monotonic()
                status,data=send('/sample')
                assert status==200 and json.loads(data)['hdg']==83 and json.loads(data)['pilot']
                for path in ['/tools33.js','/route352.js']:
                    assert send(path)[0] in (403,404)
                for op in ['press','binding','run','cruise','sweep','mixedStart','plan']:
                    assert send('/tools33',dict(op=op,kind='ROUTE'))[0] in (403,404)
                assert send('/number33',dict(field='cp_km',value=15))[0]>=400
                assert server.editQueue.empty()
                if handler is Handler:
                    assert send('/number33',dict(field='km',value=400))[0]==200
                    assert server.editQueue.get_nowait()==('km','400')
                client.trigger.assert_not_called()
            finally:
                server.shutdown()
    print('Director samples, local number editor, retired endpoints and no game output passed')

if __name__=='__main__':check()
