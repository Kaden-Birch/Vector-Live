"""Small, bounded notification channel. Never enqueue telemetry, text or credentials."""
from collections import deque
from dataclasses import dataclass
from logging import Formatter, LogRecord, INFO
from logging.handlers import RotatingFileHandler
from queue import Empty, Full, Queue
from threading import Event, Lock, Thread
import time

COMPONENTS = ('Host','Telemetry','Haptics','Atlas','Recorder','Settings','Browser','Database')
STATES = ('Started','Ready','Waiting','Offline','Stopped','Fault','Recovered',
          'Connected','Disconnected','Updated','Migrated','Recording','Idle','Rejected')

@dataclass(frozen=True)
class Notice:
    time_s: float
    component: str
    state: str

class Events:
    def __init__(self, root):
        self.lock = Lock()
        self.pending = Queue(maxsize=256)
        self.closed = Event()
        self.recent = deque(maxlen=24)
        self.last = {}
        self.listeners = []
        self.dropped = self.failures = 0
        self.sink = None
        try:
            folder = root / 'Logs'
            folder.mkdir(exist_ok=True)
            self.sink = RotatingFileHandler(folder/'vector.log', maxBytes=512*1024,
                                            backupCount=3, encoding='utf8')
            self.sink.setFormatter(Formatter('%(asctime)s %(message)s'))
            self.sink.handleError = self._log_error
        except OSError:
            self.failures += 1
        self.worker = Thread(name='Vector events', target=self._run, daemon=True)
        self.worker.start()

    def _log_error(self, record):
        with self.lock:
            self.failures += 1

    def subscribe(self, fn):
        with self.lock:
            self.listeners.append(fn)
        def remove():
            with self.lock:
                if fn in self.listeners:
                    self.listeners.remove(fn)
        return remove

    def emit(self, component, state):
        if component not in COMPONENTS or state not in STATES:
            raise ValueError('Unknown service notification')
        with self.lock:
            if self.closed.is_set():
                return
            now = time.time()
            prev = self.last.get(component)
            if prev and prev.state == state and now-prev.time_s < 5:
                return
            item = Notice(now, component, state)
            self.last[component] = item
            self.recent.append(item)
            try:
                self.pending.put_nowait(item)
            except Full:
                self.dropped += 1

    def snapshot(self):
        with self.lock:
            return dict(events=[vars(n).copy() for n in reversed(self.recent)],
                        dropped=self.dropped, failures=self.failures, logging=self.sink is not None)

    def _run(self):
        try:
            while not self.closed.is_set() or not self.pending.empty():
                try:
                    item = self.pending.get(timeout=.1)
                except Empty:
                    continue
                try:
                    with self.lock:
                        targets = tuple(self.listeners)
                    if self.sink:
                        record = LogRecord('Vector', INFO, '', 0, '%s %s',
                                           (item.component, item.state), None)
                        record.created = item.time_s
                        self.sink.handle(record)
                    for fn in targets:
                        try:
                            fn(item)
                        except Exception:
                            with self.lock:
                                self.failures += 1
                finally:
                    self.pending.task_done()
        finally:
            if self.sink:
                self.sink.close()

    def close(self):
        with self.lock:
            self.closed.set()
        self.worker.join(timeout=2)
