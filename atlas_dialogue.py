"""Short-lived conversational references. Store only validated report names."""
from dataclasses import dataclass
import re
import atlas_core

def conversational(text):
    # Only the report router uses this. Never soften a game command into a match.
    text = text.removesuffix(' please')
    for prefix in ('please ', 'could you ', 'can you ', 'would you '):
        text = text.removeprefix(prefix)
    return text


STOP = {'stop talking', 'stop speaking', 'quiet please', 'stop response'}
REPEAT = {'say that again', 'repeat the report', 'give me an update', 'repeat that', 'and now', 'check again', 'how about now'}
WHY = {'why', 'how do you know', 'how did you calculate that', 'explain that'}
TOPICS = {
    'fuel':'reserves', 'our fuel':'reserves', 'fuel reserves':'reserves',
    'shields':'integrity', 'the shields':'integrity', 'hull':'integrity',
    'my oxygen':'vitals', 'oxygen':'vitals', 'vitals':'vitals',
    'our destination':'transit', 'arrival':'transit', 'eta':'transit',
    'the mission':'objective', 'my objective':'objective', 'our objective':'objective',
    'braking':'braking', 'our descent':'descent', 'touchdown':'descent',
}
FOLLOW = {prefix+key: value for prefix in ('and ', 'what about ', 'how about ')
          for key, value in TOPICS.items()}
FIELDS = {'speed':'speed', 'altitude':'altitude', 'radar altitude':'radar',
          'vertical speed':'vertical', 'location':'location', 'gear':'gear',
          'hydrogen':'hydrogen', 'quantum fuel':'quantumfuel'}
FIELD_FOLLOW = {prefix+key: value for prefix in ('and ', 'what about ', 'how about ')
                for key, value in FIELDS.items()}
WORDS = STOP | REPEAT | WHY | FOLLOW.keys() | FIELD_FOLLOW.keys()
EXPLANATIONS = {
    'descent':'I divide radar height by descent speed, assuming a steady descent over level ground.',
    'braking':'I divide speed by the braking rate for time, then multiply by half the speed for distance.',
    'transit':'The destination and estimated arrival come from quantum drive telemetry.',
    'objective':'I use the current objective in your game tracker.',
    'integrity':'I read shield level and hull health from the ship.',
    'reserves':'I read hydrogen and quantum fuel separately from the ship.',
    'vitals':'I compare the reported health and oxygen readings with their maximums.',
    'brief':'I check immediate warnings first, then low vitals, damage and fuel before travel and objectives.',
    'endurance':'I divide remaining hydrogen by the observed burn rate over at least 15 seconds. Refuelling or a stalled burn invalidates the estimate.',
    'recovery':'I divide the missing shield percentage by the recent overall recharge rate. Further damage or a pause invalidates the estimate.',
    'compare':'I subtract the oldest comparable readings in the requested window from the latest ones, in percentage points.',
    'shields':'I read reported shield faces. They cannot establish an exact hull impact point.',
}


@dataclass(frozen=True)
class Topic:
    names: tuple
    identity: tuple
    stamp: float
    field: str = ""
    calls: tuple = ()

    def active(self, identity, now):
        return self.identity == identity and 0 <= now-self.stamp < 45


def place_context(text):
    # Select context only. The model still interprets the question and writes the answer.
    return bool(re.search(r"\b(?:nearest|closest|nearby|near me|close to|location|where am i|where are we|my position|our position|around me|use (?:my |our |the )?telemetry)\b",text))


def market_origin_followup(text):
    if re.search(r"\b(?:buy|sell|sells|instead|switch|trade|route|shields|fuel|health|fire|damage)\b",text):
        return False
    return bool(re.search(r"\b(?:nearest one|closest one|i (?:am|m) (?:very )?(?:close to|near|at)|(?:use|have) (?:my |our |the )?(?:location|position|telemetry))\b",text))


def explain(names):
    return ' '.join(EXPLANATIONS.get(name) or atlas_core.TOOLS[name].description+'.' for name in names)


def delivery(text, style, urgent=False):
    """Adapt paired gauges for speech only. Preserve warnings, unknowns and estimates."""
    if urgent or style == 'Minimal':
        return text
    if style == 'Casual':
        text = text.replace('At constant braking, about ', "If we keep braking at that rate, it's about ")
        text = text.replace('At this rate, about ', "At this rate, we've got about ")
    elif style == 'Military':
        text = text.replace('At constant braking, about ', 'Constant braking estimate. ')
        text = text.replace('At this rate, about ', 'Current descent estimate. ')
    def pair(match):
        a, x, b, y = match.groups()
        if style == 'Military':
            return f'{a}, {x} percent. {b}, {y} percent.'
        if style == 'Casual':
            return f"We've got {x} percent {a.lower()} and {y} percent {b.lower()}."
        return f'{a} at {x} percent, {b.lower()} at {y} percent.'
    return re.sub(r'\b(Shields|Hydrogen|Health) (\d+) percent\. (Hull|Quantum fuel|Oxygen) (\d+) percent\.', pair, text)


def urgent(ctx):
    indicators = ctx.ship.get('annunciators', {})
    return bool(ctx.landing.get('warning') or any(
        (atlas_core.number(indicators.get(key)) or 0) >= 3 for key in ('misl','prox','hit')))
