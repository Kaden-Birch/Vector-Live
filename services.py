"""Composition and lifetime of one Vector instance. No UI framework dependency."""
import threading
import time
import storage
from integration314 import Performance
from runtime_events import Events
from handling import History
from orion import Orion
from copilot import Cockpit
from flight_data import FlightData
from link38 import Link

class Services:
    def __init__(self, host, client, replay=False):
        self.started = time.monotonic()
        self.perf = Performance()
        self.closed = False
        self.telemetry = None
        self.host = host
        self.cleanup = []
        self.events = Events(storage.DATA)
        storage.set_events(self.events)
        self.events.emit('Host','Started')
        try:
            host.client = client
            host.history = History(replay)
            host.orion = Orion(client,replay)
            self.cleanup.append(('Haptics', host.orion.shutdown))
            self.events.emit('Haptics','Ready')
            host.flight_data = FlightData(host.orion)
            host.cockpit = Cockpit(client,host.flight_data,replay)
            self.cleanup.append(('Atlas',host.cockpit.close))
            self.events.emit('Atlas','Ready')
            host.link = Link(host)
            self.cleanup.append(('Browser', host.link.close))
            self.events.emit('Host','Ready')
        except BaseException:
            self.events.emit('Host','Fault')
            self.close()
            raise

    def start_telemetry(self):
        if self.closed or self.telemetry is not None:
            raise RuntimeError('Invalid service lifecycle')
        self.telemetry = threading.Thread(target=self.host.client.run, name='Vector telemetry', daemon=True)
        self.events.emit('Telemetry','Started')
        self.telemetry.start()

    def health(self):
        host = self.host
        def worker(thread):
            return 'Running' if thread.is_alive() else 'Stopped'
        with host.client.lock:
            fresh = host.client.session and time.monotonic()-host.client.last < 2
        return dict(self.events.snapshot(), performance=self.perf.snapshot(host.client), uptime=int(time.monotonic()-self.started),
                    services={'Game telemetry': 'Connected' if fresh else 'Waiting',
                              'Atlas service':worker(host.cockpit.worker),
                              'Haptics service':worker(host.orion.worker),
                              'Browser deck':'Listening' if host.link.s else 'Off',
                              'Flight recorder': 'Storage error' if host.cockpit.rec.error else
                                'Recording' if host.cockpit.rec.enabled else 'Idle'})

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.telemetry:
            try:
                self.host.client.close()
            except Exception:
                self.events.emit('Telemetry','Fault')
        for component, stop in reversed(self.cleanup):
            try:
                stop()
                self.events.emit(component,'Stopped')
            except Exception:
                self.events.emit(component,'Fault')
        if self.telemetry:
            self.telemetry.join(timeout=4)
            self.events.emit('Telemetry','Fault' if self.telemetry.is_alive() else 'Stopped')
        self.events.emit('Host','Stopped')
        storage.set_events(None)
        self.events.close()
