"""Bounded, read-only Atlas tool calls. No access to a cockpit, network or commands."""
from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import Callable
import json


MAX_CALLS = 3
FRESH_SECONDS = .8


@dataclass(frozen=True)
class Parameter:
    name: str
    unit: str
    low: float
    high: float

    def schema(self):
        return dict(type='number', minimum=self.low, maximum=self.high, unit=self.unit)

    def accepts(self, value):
        return (type(value) in (int, float) and self.low <= value <= self.high
                and isfinite(value))


@dataclass(frozen=True)
class Call:
    name: str
    arguments: tuple = ()


@dataclass(frozen=True)
class Result:
    summary: str
    values: dict
    status: str = 'ok'


def unavailable(reason):
    return Result(reason, {}, 'unavailable')


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    handler: Callable
    aliases: tuple = ()
    parameters: tuple = ()
    kind: str = 'observed'
    units: str = ''
    needs_rate: bool = False
    needs_samples: bool = False
    provider: str = ''
    required: tuple = ()
    requests: int = 0

    def schema(self):
        args = dict(type='object', properties={p.name:p.schema() for p in self.parameters},
                    additionalProperties=False, required=list(self.required),
                    maxProperties=len(self.parameters) if self.provider else min(1,len(self.parameters)))
        return dict(description=self.description, kind=self.kind, units=self.units,
                    arguments=args, readOnly=True, maxAgeMs=None if self.provider else int(FRESH_SECONDS*1000),
                    local=not self.provider, provider=self.provider, externalRequests=self.requests)


class Registry:
    def __init__(self, *tools):
        entries, phrases = {}, {}
        for tool in tools:
            if tool.name in entries or not tool.name.isidentifier():
                raise ValueError('Invalid or duplicate tool')
            entries[tool.name] = tool
            for phrase in tool.aliases:
                if phrase in phrases:
                    raise ValueError('Duplicate tool phrase')
                phrases[phrase] = tool.name
        self.tools = MappingProxyType(entries)
        self.phrases = MappingProxyType(phrases)

    def catalog(self):
        return {name:tool.schema() for name,tool in self.tools.items()}

    def prompt(self):
        # Only advertise the query surface. No functions, aliases or sample data.
        entries = []
        for name, spec in self.catalog().items():
            line = f"{name} ({spec['kind']}, {spec['units']}): {spec['description']}"
            if spec['provider']:
                args=spec['arguments']
                fields=[key+('' if key in args['required'] else '?')+'='+
                        ('|'.join(item['enum']) if 'enum' in item else item.get('unit','text'))
                        for key,item in args['properties'].items()]
                line+=' '+spec['provider']+' args (? optional): '+', '.join(fields)
            elif spec['arguments']['properties']:
                line += ' Optional numeric argument: ' + ' OR '.join(
                    f"{k} {p['minimum']}..{p['maximum']} {p['unit']}"
                    for k,p in spec['arguments']['properties'].items())
            entries.append(line)
        return '\n'.join(entries)

    def parse(self, plan):
        if type(plan) is not dict or set(plan) != {'tools'}:
            raise ValueError('Expected only tools')
        requests = plan['tools']
        if type(requests) is not list or not 1 <= len(requests) <= MAX_CALLS:
            raise ValueError('Invalid tool count')
        calls = []
        for request in requests:
            if type(request) is str:
                name, args = request, {}
            elif type(request) is dict and set(request) == {'name','args'}:
                name, args = request['name'], request['args']
            else:
                raise ValueError('Invalid tool request')
            if type(name) is not str or name not in self.tools or any(c.name == name for c in calls):
                raise ValueError('Unknown or duplicate tool')
            params = {p.name:p for p in self.tools[name].parameters}
            tool=self.tools[name]
            if (type(args) is not dict or (not tool.provider and len(args)>1) or
                    not set(tool.required).issubset(args) or
                    any(k not in params or not params[k].accepts(v) for k,v in args.items())):
                raise ValueError('Invalid tool arguments')
            calls.append(Call(name, tuple(args.items())))
        return tuple(calls)

    def run(self, calls, ctx):
        # Revalidate stored references and the entire batch before any handler runs.
        calls = self.parse({'tools':[dict(name=c.name, args=dict(c.arguments)) for c in calls]})
        fresh = bool(ctx.packet) and 0 <= ctx.age < FRESH_SECONDS
        outputs = {}
        for call in calls:
            tool = self.tools[call.name]
            if tool.provider:raise ValueError('External tool needs a provider batch')
            args = dict(call.arguments)
            if fresh:
                result = tool.handler(ctx, **args)
            else:
                result = unavailable('No live ship data. Waiting for fresh telemetry.')
            outputs[call.name] = dict(source=ctx.source, ageMs=round(ctx.age*1000,1) if fresh else None,
                                      status=result.status, kind='hypothetical' if args and tool.kind=='estimate' else tool.kind,
                                      units=tool.units, inputs=args, values=result.values, summary=result.summary)
        # Never hand nonfinite numbers or unexpectedly large output to the planner.
        if len(json.dumps(outputs, allow_nan=False, ensure_ascii=False)) > 6000:
            raise ValueError('Tool results too large')
        return outputs
