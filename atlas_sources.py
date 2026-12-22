"""Read-only provider transport. Only application-defined feeds can reach the network."""
from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from http.client import HTTPException
import json
import math
import re
import threading
import time
import urllib.error
import urllib.request

from atlas_registry import Result, Tool, unavailable
from app_version import VERSION


@dataclass(frozen=True)
class Provider:
    name: str
    base: str
    community: bool = True
    per_minute: int = 30


@dataclass(frozen=True)
class Feed:
    provider: Provider
    path: str
    ttl: int
    limit: int = 2_500_000

    def url(self, keys):
        # Only identifiers resolved from public catalogs can vary, never free text.
        for key in keys:
            if type(key) is int and 0 < key < 2**31:
                continue
            if type(key) is not str or not re.fullmatch('[a-fA-F0-9]{8}(-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}',key):
                raise ValueError('Bad public identifier')
        if self.path.count('{}') != len(keys):
            raise ValueError('Missing feed parameter')
        return self.provider.base + self.path.format(*keys)


@dataclass(frozen=True)
class Text:
    name: str
    choices: tuple = ()

    def accepts(self,value):
        return (type(value) is str and value == value.strip() and 1 <= len(value) <= 80
                and value.isprintable() and any(c.isalnum() for c in value)
                and (not self.choices or value in self.choices))

    def schema(self):
        return dict(type='string',minLength=1,maxLength=80,**({'enum':self.choices} if self.choices else {}))


def external(provider, name, description, handler, params=(), required=(), units='reference', requests=1):
    return Tool(name,description,handler,parameters=params,kind='external',units=units,
                provider=provider.name,required=required,requests=requests)


def clean(value, limit=70):
    return ' '.join(value.split())[:limit] if isinstance(value,str) else ''


def numeric(value):
    return value if type(value) in (float,int) and abs(value)<1e15 and math.isfinite(value) else None


def stamp(epoch):
    if numeric(epoch) is not None and 0 < epoch < 10**10:
        return datetime.fromtimestamp(epoch,timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')


class Offline(Exception):
    pass


def key(value):
    return ''.join(c for c in clean(value,200).casefold() if c.isalnum())


def matches(rows,query,*fields):
    """Prefer exact labels and codes. Never silently pick an ambiguous substring."""
    needle=key(query)
    if not needle:return []
    exact,partial=[],[]
    for row in rows:
        choices=[key(row.get(k)) for k in fields]
        if needle in choices:exact.append(row)
        elif any(needle in choice for choice in choices):partial.append(row)
    return exact or partial


def found(rows,summary='Reference data only.',limit=4):
    if not rows:return unavailable('No matching records reported.')
    return Result(summary,dict(matches=len(rows),rows=rows[:limit]))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def read_json(url,limit,timeout):
    request=urllib.request.Request(url,headers={'User-Agent':'VectorLive/'+VERSION,'Accept':'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(request,timeout=timeout) as response:
        if response.status!=200:raise Offline()
        data=response.read(limit+1)
        if len(data)>limit:raise Offline()
        return json.loads(data), len(data)


class Store:
    """One bounded memory cache per cockpit. No account, telemetry or dialogue input."""
    def __init__(self, fetch=read_json, clock=time.time):
        self.fetch,self.clock=fetch,clock
        self.lock=threading.Lock()
        self.cache=OrderedDict()
        self.attempts={}
        self.blocked={}

    def get(self,feed,keys,batch):
        url=feed.url(keys)
        now=self.clock()
        source=feed.provider
        with self.lock:
            cached=self.cache.get(url)
            if cached and 0<=now-cached[0]<feed.ttl:
                self.cache.move_to_end(url)
                return cached[1],cached[0],True
            calls=self.attempts.setdefault(source,deque())
            while calls and calls[0]<=now-60:calls.popleft()
            if len(calls)>=source.per_minute or self.blocked.get(source,0)>now:
                raise Offline('Provider cooling down')
            if batch.remaining<=0:raise Offline('Lookup budget reached')
            batch.remaining-=1
            calls.append(now)
        try:
            data,size=self.fetch(url,feed.limit,batch.timeout())
        except urllib.error.HTTPError as exc:
            if exc.code==429:
                with self.lock:self.blocked[source]=now+60
            raise Offline('Provider HTTP '+str(exc.code)) from None
        except (OSError, ValueError, RecursionError, OverflowError, HTTPException):
            raise Offline('Source did not return usable data') from None
        if not isinstance(data,(dict,list)) or (isinstance(data,dict) and
                ('http_code' in data and data.get('http_code')!=200 or data.get('status')=='error')):
            raise Offline('Unexpected source response')
        fetched=self.clock()
        with self.lock:
            self.cache[url]=(fetched,data,size)
            while len(self.cache)>24 or sum(entry[2] for entry in self.cache.values())>24_000_000:
                self.cache.popitem(last=False)
        return data,fetched,False


class Batch:
    def __init__(self,store,active,areas=None):
        self.areas=areas
        self.store,self.active=store,active
        self.deadline=time.monotonic()+14
        self.remaining=10
        self.sources=[]

    def timeout(self):
        left=self.deadline-time.monotonic()
        if left<=0 or not self.active():raise Offline('Lookup stopped')
        return min(6,left)

    def read(self,feed,*keys):
        self.timeout()
        data,at,hit=self.store.get(feed,keys,self)
        self.timeout()
        self.sources.append(dict(name=feed.provider.name,community=feed.provider.community,
                                 feed=feed.path.split('?')[0],retrievedUtc=stamp(at),cacheHit=hit,ttlSeconds=feed.ttl))
        return data

    def execute(self,tool,call):
        self.sources=[]
        try:
            result=tool.handler(self,**dict(call.arguments))
            if not isinstance(result,Result):raise ValueError()
            if len(json.dumps(result.values,ensure_ascii=False,allow_nan=False))>3500:
                result=unavailable('Narrow the lookup.')
        except Offline as exc:
            result=unavailable(str(exc) or 'Source unavailable')
        except (TypeError,KeyError,AttributeError,ValueError,IndexError,OverflowError):
            result=unavailable('Unsupported provider response')
        return dict(source=tool.provider,kind='external',status=result.status,units=tool.units,
                    sources=self.sources,summary=result.summary,values=result.values)


def citation(results):
    labels=[]
    for report in results.values():
        if report['kind']!='external':continue
        if report['status']!='ok':
            labels.append(report['source']+' unavailable')
            continue
        for src in report['sources']:
            label=src['name']+' fetched '+src['retrievedUtc'].replace('T',' ').replace('Z',' UTC')
            if src['cacheHit']:label+=' (cached)'
            if label not in labels:labels.append(label)
    return ' · '.join(labels)
