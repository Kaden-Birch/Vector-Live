"""Public game reference feeds. No browser scraping or account endpoints."""
from atlas_registry import Result, unavailable
from atlas_sources import Provider, Feed, Text, external, clean, matches, numeric, found
import atlas_uex

RSI=Provider('RSI Status','https://status.robertsspaceindustries.com/',community=False)
WIKI=Provider('Star Citizen Wiki','https://api.star-citizen.wiki/api/')
SCT=Provider('SC Trade Tools','https://sc-trade.tools/api/')
STATUS=Feed(RSI,'index.json',60)
VEHICLE=Feed(WIKI,'vehicles/{}',3600)
PATCHES=Feed(WIKI,'comm-links?filter%5Btitle%5D=Patch%20Notes&sort=-id',1800)
BOXES=Feed(SCT,'ships',3600)
PLACES=Feed(SCT,'locations',3600)


def status(batch):
    report=batch.read(STATUS)
    overall=clean(report.get('summaryStatus'))
    if not overall:return unavailable('Missing system status.')
    systems=[dict(name=clean(r.get('name')),status=clean(r.get('status')))
             for r in report.get('systems',[])[:12]]
    return Result('Official global service status. Individual shards may differ.',dict(overall=overall,systems=systems))


def boxes(batch,ship):
    return found([dict(ship=clean(r['name']),maxBoxScu=numeric(r['maxBoxSizeInScu']))
                  for r in matches(batch.read(BOXES),ship,'name') if numeric(r.get('maxBoxSizeInScu')) is not None],
                 'Largest single cargo box. Total cargo capacity is separate.')


def places(batch,location):
    return found([dict(name=clean(r['name']),type=clean(r['type']))
                  for r in matches(batch.read(PLACES),location,'name')])


def specs(batch,ship):
    candidates=atlas_uex.ships(batch,ship)
    if len(candidates)!=1:return unavailable('Specify one ship model and variant from the UEX catalog.')
    uid=candidates[0].get('uuid')
    if not uid:return unavailable('No public vehicle identifier.')
    rec=batch.read(VEHICLE,uid)['data']
    if rec.get('uuid',uid)!=uid or not clean(rec.get('name')):return unavailable('Unconfirmed vehicle match.')
    speed,crew=rec.get('speed') or {},rec.get('crew') or {}
    return Result('Vehicle reference via api.star-citizen.wiki and UEX. Loadout may differ.',
                  dict(name=clean(rec['name']),patch=clean(rec.get('version')),
                       cargoScu=numeric(rec.get('cargo_capacity')),oreScu=numeric(rec.get('ore_capacity')),
                       minCrew=numeric(crew.get('min')),maxCrew=numeric(crew.get('max')),
                       scmMps=numeric(speed.get('scm')),maxMps=numeric(speed.get('max'))))


def patches(batch):
    entries=batch.read(PATCHES)['data']
    return found([dict(title=clean(r['title'],150),id=numeric(r.get('id'))) for r in entries
                  if 'patch notes' in clean(r.get('title'),150).lower()],
                 'RSI Comm-Link headlines indexed by api.star-citizen.wiki. No patch contents or LIVE confirmation.')


TOOLS=(
    external(RSI,'rsi_status','official server and service health',status),
    external(SCT,'sct_boxes','maximum single cargo box',boxes,(Text('ship'),),('ship',),'SCU'),
    external(SCT,'sct_locations','location types',places,(Text('location'),),('location',)),
    external(WIKI,'wiki_vehicle','vehicle specifications via UEX identifier',specs,(Text('ship'),),('ship',),'SCU, crew, m/s',2),
    external(WIKI,'wiki_patches','recent patch note headlines only',patches),
)
