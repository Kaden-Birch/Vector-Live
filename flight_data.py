"""Narrow flight-data interface for Atlas. No motor or USB operations."""
class FlightData:
    def __init__(self, source):
        self._source = source
        self.preferences = source.combat.opts

    def braking_rate(self):
        with self._source.lock:
            profile = self._source.profiles.snapshot()
            rate = profile['stats'][self._source.effects.zone]
            return profile['prefs']['manual'] or (rate['rate'] if rate['count']>=2 else 0)

    def touchdown(self, model, score):
        self._source.profiles.touchdown(model, score)

    def take_warning(self, identity, now):
        with self._source.lock:
            computer = self._source.computer
            cue, computer.alert = computer.alert, None
            if cue and computer.identity==identity and 0<=now-cue[0]<.45:
                return cue
