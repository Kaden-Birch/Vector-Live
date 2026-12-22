"""Session-only flight activity. No recorder, planner, network or command access."""
from collections import deque
from atlas_core import label, fraction, number

MODES = ('Off', 'Display', 'Display and voice')
EVENTS = {'recent events', 'what did i miss', 'catch me up', 'what just happened'}
NEXT = {'what s next', 'what is next', 'next step', 'what is my next step', 'active objectives'}
WORDS = EVENTS | NEXT


def tracker(packet):
    job = packet.get('contract') or {}
    title, goal = label(job.get('title')), label(job.get('objective'))
    if not title and not goal:
        return None
    done, total = job.get('completed'), job.get('total')
    progress = ''
    if type(done) is int and type(total) is int and 0 <= done <= total and total > 0:
        progress = f'{done} of {total}'
    ends = number(job.get('ends'))
    return dict(title=title, goal=goal, progress=progress, end=ends/1000 if ends and ends > 0 else None)


class Activity:
    def __init__(self):
        self.history = deque(maxlen=32)
        self.serial = 0
        self.focus = None
        self.snooze = 0
        self.last = {}
        self.disconnect()

    def disconnect(self):
        self.seat = self.job = self.remaining = self.fuel = self.notice = None
        self.warning = ''
        self.quiet = self.cooldown = 0
        self.priority = 99

    def record(self, now, text, level='Info'):
        if self.history and self.history[0][1] == text and now-self.history[0][0] < 2:
            return
        self.history.appendleft((now, text, level))

    def follow(self, row, now):
        self.focus = row['id']
        self.record(now, row['widget']['title']+' checklist started')

    def step(self, rows):
        row = next((r for r in rows if r['id'] == self.focus), None)
        if not row:
            return None
        widget = row['widget']
        for i, checked in enumerate(widget['checked']):
            if not checked:
                return dict(id=row['id'], title=widget['title'], next=widget['steps'][i],
                            done=sum(widget['checked']), total=len(widget['steps']))

    def edited(self, rows, now):
        if self.focus and not self.step(rows):
            row = next((r for r in rows if r['id'] == self.focus), None)
            if row:
                self.record(now, row['widget']['title']+' checklist completed')
            self.focus = None

    def view(self, now, rows, fresh):
        return dict(fresh=fresh, job=self.job if fresh else None, step=self.step(rows),
                    paused=max(0, int(self.snooze-now+.99)),
                    events=[dict(age=max(0, int(now-t)), text=text, level=level)
                            for t,text,level in self.history])

    def answer(self, phrase, now, rows, fresh, since=None):
        if phrase in EVENTS:
            if not fresh:return 'Waiting for fresh telemetry to check recent activity.'
            recent = [row for row in self.history if since is not None and row[0]>=max(since,now-300)][:3]
            return ' '.join(f'{int(now-t)} seconds ago, {text}.' for t,text,_ in recent) or 'No session events yet.'
        step = self.step(rows)
        if step:
            return step['title']+' checklist. '+step['next']+'.'
        if not fresh:
            return 'Waiting for fresh telemetry to check the tracker.'
        if not self.job or not self.job['goal']:
            return 'No current objective reported.'
        return 'Tracked objective. '+self.job['goal']

    def sample(self, p, seat, events, app, now, wall, options):
        if self.seat != seat:
            self.disconnect()
            self.seat = seat
        candidates = []
        def advisory(key, text, priority, tag):
            self.record(now, text, 'Advisory')
            if tag not in options.get('muted',[]) and now >= self.last.get(key, 0):
                candidates.append((priority, key, text, tag))
        for event in events:
            urgent = event in ('Missile warning', 'Shields down', 'Hull damage', 'Hit')
            self.record(now, event, 'Warning' if urgent else 'Info')
            if urgent:
                self.quiet = now+6
        warning = app.get('warning','')
        if warning and warning != self.warning:
            self.record(now, warning, 'Warning')
        self.warning = warning
        missile = number(p.get('ship',{}).get('annunciators',{}).get('misl'))
        if warning or (missile or 0) >= 3:
            self.quiet = now+6

        job = tracker(p)
        remain = job['end']-wall if job and job['end'] else None
        if job and self.job:
            if job['title'] != self.job['title']:
                self.notice = None
                self.record(now, 'Tracked contract changed')
            elif job['goal'] != self.job['goal'] or job['progress'] != self.job['progress']:
                self.notice = None
                if job['goal'] and not options.get('missionVoice'):
                    advisory('objective', 'Objective updated. Check the tracker.', 2, 'objective')
                else:
                    self.record(now, 'Objective updated')
            if (job['end'] == self.job['end'] and job['title'] == self.job['title']
                    and remain is not None and self.remaining is not None and 60 < remain <= 300 < self.remaining):
                advisory('deadline', 'Under five minutes left on the tracked contract.', 1, 'timeout')
        if ('Quantum exit' in events and p.get('flying') and job and job['goal']
                and job == self.job and (remain is None or remain > 0)):
            advisory('arrival', 'Out of quantum. Review the tracked objective.', 3, 'qt')
        self.job, self.remaining = job, remain
        x = p.get('ship',{}).get('flight',{}).get('instruments',{})
        fuel = fraction(x.get('quantum_fuel'))
        low = options.get('low',15)/100
        if p.get('flying') and fuel is not None and self.fuel is not None and self.fuel > low >= fuel:
            advisory('quantum', 'Quantum fuel low. Check reserves before the next jump.', 0, 'fuel')
        self.fuel = fuel if p.get('flying') else None

        if self.notice:
            n = self.notice
            if (now >= n['until'] or n['tag'] in options.get('muted',[])
                    or (n['key']=='quantum' and (self.fuel is None or self.fuel > low))
                    or (n['key'] not in ('quantum','plan') and not job)
                    or (n['key']=='deadline' and (remain is None or not 60 < remain <= 300))):
                self.notice = None
        if options.get('assistance') not in MODES[1:] or now < self.snooze:
            self.notice = None
            return
        if not candidates or now < self.quiet:
            return
        priority, key, text, tag = min(candidates)
        if now < self.cooldown and priority >= self.priority:
            return
        self.publish(now,key,text,tag,priority)
        self.last[key] = now+60

    def plan_notice(self, now, item, text, tag, options):
        self.record(now,text,'Advisory')
        if (options.get('assistance') not in MODES[1:] or now<max(self.quiet,self.snooze,self.cooldown)
                or tag in options.get('muted',[])):return
        self.publish(now,'plan',text,tag,4)
        self.notice['item']=item

    def publish(self, now, key, text, tag, priority):
        self.serial += 1
        self.cooldown, self.priority = now+20, priority
        self.notice = dict(id=self.serial, key=key, tag=tag, text=text, until=now+12, spoken=False)

    def visible(self, now, options):
        n = self.notice
        if (n and self.quiet <= now < n['until'] and now >= self.snooze
                and options.get('assistance') in MODES[1:] and n['tag'] not in options.get('muted',[])):
            return dict(id=n['id'], text=n['text'],plan=n['key']=='plan')

    def speak(self, now, options):
        if (options.get('assistance') == MODES[2] and self.visible(now, options)
                and not self.notice['spoken'] and self.notice['until']-now > 4):
            self.notice['spoken'] = True
            return self.notice['text']
