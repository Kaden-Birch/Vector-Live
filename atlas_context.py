"""Short-lived local card references. Never store input text, answers or command plans."""
from collections import deque
import re

import atlas_dialogue as dialogue

READ = {'read this', 'read this card', 'what am i looking at', 'what does this say'}
EXPLAIN = {'explain this', 'explain this card', 'what does this mean'}
LOWEST = {'which is lowest', 'which one is lowest', 'which is the lowest', 'what is lowest'}
CHANGE = {'what changed since then', 'compare this to now', 'what changed since this report'}
UPDATE = {'refresh this', 'refresh this card', 'update this report'}
RETURN = {'where were we', 'where was i', 'what was i doing', 'resume', 'pick up where we left off',
          'resume checklist', 'resume my checklist', 'resume the checklist', 'go back to my checklist',
          'previous report', 'go back to the previous report', 'resume report'}
WORDS = READ | EXPLAIN | LOWEST | CHANGE | UPDATE | RETURN
MISSING = 'Open a recent Atlas card so I know which one you mean.'
LIFETIME = 600


def checklist(widget):
    for name, done in zip(widget['steps'], widget['checked']):
        if not done:
            return widget['title']+' checklist. Next, '+name+'.'
    return widget['title']+' checklist complete.'


def describe(row, phrase, topic):
    widget = row.get('widget') or {}
    if phrase in LOWEST:
        if widget.get('kind') != 'gauges':
            return 'Open a gauge comparison first.'
        available = [(k,v) for k,v in widget['items'] if v is not None]
        if len(available) < 2:
            return 'I need at least two reported percentages to compare.'
        low = min(v for _,v in available)
        labels = ' and '.join(k for k,v in available if v == low)
        return f'Lowest on this snapshot, {labels} at {low} percent.'
    if widget.get('kind') == 'checklist':
        return checklist(widget)
    if phrase in EXPLAIN:
        if topic and topic.names:
            return dialogue.explain(topic.names)
        if widget.get('kind') == 'gauges':
            return 'These percentages were captured when the report was requested. Ask for a refresh to check them now.'
    return 'On this snapshot. '+row['answer']


def compare(row, ctx):
    w = row.get('widget') or {}
    if w.get('kind') != 'gauges':
        return 'Open a gauge comparison first.'
    if not ctx.packet:
        return 'Waiting for fresh telemetry to compare.'
    readings = dict(ctx.integrity + ctx.reserves + ctx.vitals)
    changes, missing = [], []
    for key, old in w['items']:
        value = readings.get(key)
        if old is None or value is None:
            missing.append(key)
            continue
        delta = round(value*100)-old
        if delta:
            changes.append(f"{key} {'up' if delta>0 else 'down'} {abs(delta)} percentage point"+('s' if abs(delta)!=1 else ''))
    if not changes and len(missing)==len(w['items']):
        return 'No matching gauge readings are available.'
    result = ', '.join(changes) or 'No change on comparable gauges'
    if missing:
        result += '. Cannot compare '+', '.join(missing)
    return ('Replay. ' if ctx.source=='Replay' else '')+result+'.'


class Workspace:
    def __init__(self):
        self.turns = deque(maxlen=12)
        self.displays = {}
        self.jump = None
        self.scope = None

    def bind(self, identity):
        # Generation also advances for ordinary speech interruption. A telemetry
        # break clears this workspace separately, even for the same ship.
        scope = identity[:-1]
        if self.scope != scope:
            self.turns.clear()
            self.displays.clear()
            self.jump = None
            self.scope = scope

    def remember(self, row, topic, now):
        if topic or row.get('widget',{}).get('kind')=='checklist':
            self.turns.appendleft((row['id'], topic, now))

    def active(self, rows, now):
        index = {r['id']:r for r in rows}
        return [(index[key],topic) for key,topic,t in self.turns
                if key in index and 0 <= now-t < LIFETIME]

    def resume(self, phrase, focus, rows, now, current):
        active = self.active(rows, now)
        if 'report' not in phrase:
            for row, topic in active:
                if row['id']==focus and not all(row['widget']['checked']):
                    return row, topic
        if 'checklist' not in phrase:
            for row, topic in active:
                if topic and ('previous' not in phrase or row['id']!=current):
                    return row, topic
        return None, None

    def display(self, token, key, now):
        if not isinstance(token,str) or not re.fullmatch('[a-f0-9]{16}',token):
            raise ValueError()
        self.displays = {k:v for k,v in self.displays.items() if now-v[1]<5 and k!=token}
        if key:
            if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{32}',key):
                raise ValueError()
            if len(self.displays)>=12:
                self.displays.pop(next(iter(self.displays)))
            self.displays[token]=(key,now)

    def hardware(self, now):
        recent = [(k,key) for k,(key,t) in self.displays.items() if now-t<5]
        if len({key for _,key in recent})==1:
            return recent[0]
        return ('','')

    def navigate(self, token, row, now, comparison=None):
        # No untargeted command should change every local display.
        if token:
            self.jump = (now,dict(target=token,card=row['id'],serial=now,comparison=comparison))

    def destination(self, now):
        if self.jump and now-self.jump[0]<4:
            return self.jump[1]
