"""UEX public v2 feeds. Resolve all pilot-supplied filters on this computer."""
from math import floor
from heapq import nlargest

from atlas_registry import Parameter, Result, unavailable
from atlas_sources import Provider, Feed, Text, clean, numeric, stamp, external, found, matches, Offline, key

UEX=Provider('UEX','https://api.uexcorp.uk/2.0/')
MARKET=Feed(UEX,'commodities_prices_all',180,6_000_000)
HISTORY=Feed(UEX,'commodities_prices_history?id_terminal={}&id_commodity={}',600,5_000_000)
VERSIONS=Feed(UEX,'game_versions',900)
SHIPS=Feed(UEX,'vehicles',3600,6_000_000)
TERMINALS=Feed(UEX,'terminals',1800,6_000_000)
GOODS=Feed(UEX,'commodities',1800)
YIELDS=Feed(UEX,'refineries_yields',1800)
ITEMS=Feed(UEX,'items_prices_all',900,16_000_000)
PURCHASE=Feed(UEX,'vehicles_purchases_prices_all',900)
RENT=Feed(UEX,'vehicles_rentals_prices_all',900)


def data(batch,feed,*ids):
    response=batch.read(feed,*ids)
    if response.get('status')!='ok':raise Offline('UEX unavailable')
    return response['data']


def rows(batch,feed,*ids):
    items=data(batch,feed,*ids)
    if not isinstance(items,list):raise ValueError()
    return [r for r in items if isinstance(r,dict) and r.get('is_available_live')!=0]


def versions(batch):
    current=data(batch,VERSIONS)
    live=clean(current.get('live'))
    return Result('UEX version reference.',dict(live=live,ptu=clean(current.get('ptu')))) if live else unavailable('LIVE version unknown.')


def age(batch,row,field='date_modified'):
    epoch=numeric(row.get(field))
    delta=batch.store.clock()-epoch if stamp(epoch) else -1
    return dict(updatedUtc=stamp(epoch),patch=clean(row.get('game_version')) or None,
                age='unknown' if delta<0 else 'over 24h' if delta>=86400 else 'within 24h')


def select(row,*fields):
    return {k:clean(row[k]) if isinstance(row[k],str) else numeric(row[k])
            for k in fields if row.get(k) is not None}


def commodities(batch,commodity):
    records=matches(rows(batch,GOODS),commodity,'name','code')
    return found([dict(**select(r,'name','code','kind','is_illegal','is_refinable','is_mineral','is_volatile_qt'),
                       **age(batch,r)) for r in records])


def ships(batch,ship):
    return matches(rows(batch,SHIPS),ship,'name','name_full','slug')


def vehicles(batch,ship):
    return found([dict(**select(r,'name','name_full','scu','crew','container_sizes','pad_type'),**age(batch,r))
                  for r in ships(batch,ship)])


def terminals(batch,location):
    records=matches(rows(batch,TERMINALS),location,'name','fullname','nickname','displayname',
                    'star_system_name','planet_name','city_name','space_station_name','outpost_name')
    return found([dict(**select(r,'name','fullname','star_system_name','planet_name','city_name',
                  'is_refinery','is_refuel','is_repair','has_freight_elevator','max_container_size'),
                  **age(batch,r)) for r in records])


def refineries(batch,commodity,location=None):
    records=matches(rows(batch,YIELDS),commodity,'commodity_name')
    if location:records=matches(records,location,'terminal_name','space_station_name')
    records.sort(key=lambda r:numeric(r.get('value')) or 0,reverse=True)
    return found([dict(**select(r,'terminal_name','commodity_name','value'),**age(batch,r))
                  for r in records if numeric(r.get('value')) is not None],'Reported refinery yield modifiers.')


def at_location(batch,records,location):
    # UEX price rows often identify only a trade desk. Resolve broader places
    # through public terminal IDs when the desk label alone is insufficient.
    desks=matches(records,location,'terminal_name','terminal_code')
    if desks:return desks
    locations=matches(rows(batch,TERMINALS),location,'name','fullname','nickname','displayname',
                      'star_system_name','planet_name','moon_name','city_name','space_station_name','outpost_name')
    ids={r['id'] for r in locations if r.get('id')}
    return [r for r in records if r.get('id_terminal') in ids]


def quotes(batch,feed,field,name,side,location):
    records=matches(rows(batch,feed),name,field,field.replace('_name','_code'))
    if location:records=at_location(batch,records,location)
    nearby=feed==MARKET and not location and batch.areas is not None
    desks={}
    if nearby and records:
        try:
            desks={r['id']:r for r in rows(batch,TERMINALS) if r.get('id')}
        except Offline:
            pass  # Keep global prices when the directory is down.
    areas={key(v) for v in batch.areas() if key(v)} if nearby else set()
    price='price_'+side
    stock='scu_'+side
    offers=[]
    systems={}
    unknown=0
    for r in records:
        unit=numeric(r.get(price))
        if not unit or unit<=0:continue
        offer=dict(name=clean(r[field]),terminal=clean(r['terminal_name']),unitPrice=unit,side=side,**age(batch,r))
        if feed==MARKET:
            offer.update(reportedScu=numeric(r.get(stock)),containers=clean(r.get('container_sizes')))
        if nearby:
            desk=desks.get(r.get('id_terminal'),{})
            system=clean(desk.get('star_system_name'))
            if system:
                systems[system]=systems.get(system,0)+1
                offer['system']=system
            else:unknown+=1
            for part in ('planet','moon','city','space_station','outpost'):
                value=clean(desk.get(part+'_name'))
                if value:offer[part]=value
            for rank,field_name in enumerate(('outpost_name','space_station_name','city_name',
                                               'moon_name','planet_name','star_system_name')):
                if key(desk.get(field_name)) in areas:
                    offer.update(sharedArea=clean(desk[field_name]),areaRank=(0,0,0,1,2,3)[rank])
                    break
        offers.append(offer)
    offers.sort(key=lambda r:(r.get('reportedScu')==0,r.get('areaRank',4),r['age']!='within 24h',
                              -r['unitPrice'] if side=='sell' else r['unitPrice']))
    for offer in offers:offer.pop('areaRank',None)
    if nearby and offers:
        return Result('Shared area only. No distance ranking. Supply and demand unconfirmed.',
                      dict(matches=len(offers),rows=offers[:4],systemCounts=systems,unknownSystem=unknown))
    return found(offers,'Player perspective. Community reports, availability unconfirmed.')


def prices(batch,commodity,side,location=None):
    return quotes(batch,MARKET,'commodity_name',commodity,side,location)


def equipment(batch,item,side,location=None):
    return quotes(batch,ITEMS,'item_name',item,side,location)


def dealers(batch,ship,side,location=None):
    return quotes(batch,RENT if side=='rent' else PURCHASE,'vehicle_name',ship,side,location)


def history(batch,commodity,location):
    records=matches(rows(batch,MARKET),commodity,'commodity_name','commodity_code')
    records=at_location(batch,records,location)
    if not records:return unavailable('No matching market.')
    ids={(r['id_terminal'],r['id_commodity']) for r in records}
    if len(ids)!=1:return unavailable('Specify one terminal and commodity.')
    samples=rows(batch,HISTORY,*ids.pop())
    samples.sort(key=lambda r:numeric(r.get('date_added')) or 0,reverse=True)
    return found([dict(terminal=clean(records[0]['terminal_name']),commodity=clean(records[0]['commodity_name']),
                       **select(r,'price_buy','price_sell'),**age(batch,r,'date_added')) for r in samples[:5]],
                 'Latest historical entries by date added. Zero means no quote.',5)


def positive(row,k):
    return max(0,numeric(row.get(k)) or 0)


def routes(batch,commodity=None,origin=None,destination=None,cargoScu=None,budget=None):
    # Join a single price snapshot so the two legs and their timestamps are auditable.
    market=rows(batch,MARKET)
    if commodity:market=matches(market,commodity,'commodity_name','commodity_code')
    buys=[r for r in market if positive(r,'price_buy') and positive(r,'scu_buy')]
    sells=[r for r in market if positive(r,'price_sell') and positive(r,'scu_sell')]
    if origin:buys=at_location(batch,buys,origin)
    if destination:sells=at_location(batch,sells,destination)
    destinations={}
    for r in sells:
        destinations.setdefault(r['id_commodity'],[]).append(r)
    if sum(len(destinations.get(r['id_commodity'],())) for r in buys)>250_000:
        return unavailable('Narrow the route search.')
    constrained=cargoScu is not None or budget is not None

    def options():
        for a in buys:
            cost=a['price_buy']
            capacity=min(a['scu_buy'],cargoScu if cargoScu is not None else a['scu_buy'])
            if budget is not None:capacity=min(capacity,budget/cost)
            for b in destinations.get(a['id_commodity'],()):
                if a['id_terminal']==b['id_terminal']:continue
                spread=b['price_sell']-cost
                load=floor(min(capacity,b['scu_sell']))
                if spread<=0 or load<1:continue
                left,right=age(batch,a),age(batch,b)
                if left['patch'] and right['patch'] and left['patch']!=right['patch']:continue
                recent=left['age']==right['age']=='within 24h'
                yield (recent,spread*load if constrained else spread),dict(
                    commodity=clean(a['commodity_name']),origin=clean(a['terminal_name']),
                    destination=clean(b['terminal_name']),buy=cost,sell=b['price_sell'],
                    buyReport=left,sellReport=right,scu=load,investment=round(load*cost,2),
                    grossProfit=round(load*spread,2),profitPerScu=round(spread,2))
    best=nlargest(3,options(),key=lambda pair:pair[0])
    ranking='gross profit' if constrained else 'profit per SCU'
    return found([r for _,r in best],'Local UEX estimate. Recent pairs first then '+ranking+
        '. Whole SCU limited by reported supply/demand and supplied constraints only. Verify stock, legality, ship fit and access. Excludes travel, fees and risk.')


C=Text('commodity')
L=Text('location')
S=Text('ship')
SIDE=Text('side',('buy','sell'))
PRICE='aUEC/SCU'
TOOLS=(
    external(UEX,'uex_versions','LIVE and PTU versions',versions),
    external(UEX,'uex_commodity','commodity properties and legality flags',commodities,(C,),('commodity',)),
    external(UEX,'uex_prices','player buy/sell prices and reported supply/demand',prices,(C,SIDE,L),('commodity','side'),PRICE,2),
    external(UEX,'uex_history','recent prices at one exact terminal',history,(C,L),('commodity','location'),PRICE,3),
    external(UEX,'uex_routes','estimate profitable commodity runs by terminal, capacity and capital',routes,
             (C,Text('origin'),Text('destination'),Parameter('cargoScu','SCU',1,100000),
              Parameter('budget','aUEC',1,1e12)),units='aUEC, SCU',requests=3),
    external(UEX,'uex_terminals','terminal services and freight limits',terminals,(L,),('location',)),
    external(UEX,'uex_refineries','refinery yield bonuses',refineries,(C,L),('commodity',),'%'),
    external(UEX,'uex_vehicles','cargo capacity and pads',vehicles,(S,),('ship',),'SCU'),
    external(UEX,'uex_dealers','ship purchase or rental quotes',dealers,(S,Text('side',('buy','rent')),L),
             ('ship','side'),'aUEC',2),
    external(UEX,'uex_items','equipment shop prices',equipment,(Text('item'),SIDE,L),('item','side'),'aUEC/item',2),
)
