"""Display projections from validated results. The MFD cannot run arbitrary planner tools."""
from math import ceil

import atlas_core as core
import atlas_history as history

GROUPS={'systems_trend':('Systems',history.SYSTEMS), 'flight_trend':('Flight',history.FLIGHT),
        'vitals_trend':('Pilot',history.VITALS)}
FIELDS={'speed':('Speed','m/s'),'vertical':('Vertical speed','m/s'),'altitude':('Altitude','m'),
        'radar':('Radar height','m'),'shield':('Shields','%'),'hull':('Hull','%'),
        'hydrogen':('Hydrogen','%'),'quantumfuel':('Quantum fuel','%'),
        'health':('Health','%'),'oxygen':('Oxygen','%'),'heartBpm':('Heart rate','bpm')}
CALCULATORS={'braking':'speedMps','descent':'sinkMps'}
TOOLS=(*GROUPS,'event_history',*CALCULATORS)


def compact(points):
    # Keep both extremes per bucket in time order, including the end points.
    if len(points)<=50:return points
    result=[points[0]]
    step=ceil((len(points)-2)/24)
    for i in range(1,len(points)-1,step):
        bucket=points[i:min(i+step,len(points)-1)]
        lo=min(bucket,key=lambda p:p[1])
        hi=max(bucket,key=lambda p:p[1])
        result.extend(sorted((lo,hi),reverse=True) if lo!=hi else [lo])
    return result+[points[-1]]


def series(ctx,name,result,full=False):
    title,keys=GROUPS[name]
    now=history.readings(ctx)
    values=result['values']
    rows=history.points(ctx,values.get('requestedSeconds',60)) if values else []
    items=[]
    for key in keys:
        stats=values.get('metrics',{}).get(key)
        if not stats and now[key] is None:continue
        label,unit=FIELDS[key]
        points=[(round(ctx.now-t,3),round(row[key],3)) for t,row in rows] if stats else []
        items.append(dict(label=label,unit=unit,current=round(now[key],3),stats=stats,
                          points=points if full else compact(points)))
    return dict(kind='trend',title=title,seconds=values.get('observedSeconds',0),
                partial=result['status']!='ok',items=items)


def panel(ctx,name,result):
    if result['status']=='unavailable':return
    v=result['values']
    if name in GROUPS:return series(ctx,name,result)
    if name=='event_history':
        return dict(kind='timeline',title='Recorded events',**v)
    if name=='incident':
        items=[dict(label=FIELDS[k][0],**v[k]) for k in ('shield','hull','health') if k in v]
        return dict(kind='incident',title=v['event'],age=v['ageSeconds'],items=items)
    if name=='compare':
        return dict(kind='change',title='Net change',seconds=v['observedSeconds'],
                    items=[(FIELDS[k][0],value) for k,value in v['changePoints'].items()])
    if name in ('uex_prices','uex_routes'):
        return dict(kind='market',title='UEX trade estimates' if name=='uex_routes' else 'UEX quotes',
                    rows=v['rows'],units=result['units'])
    if name=='rsi_status':
        return dict(kind='status',title='RSI services',overall=v['overall'],items=v['systems'])


def answers(ctx,results):
    if not results:return
    panels=[p for name,result in results.items() if (p:=panel(ctx,name,result))]
    if panels:
        return dict(kind='panels',sections=panels,source='Replay' if ctx.source=='Replay' else 'Snapshot')


def validate(req):
    if set(req)!={'op','tool','args'} or req['op']!='instrument' or req['tool'] not in TOOLS:
        raise ValueError('Unknown display request')
    name,args=req['tool'],req['args']
    calls=core.validate(dict(tools=[dict(name=name,args=args)]))
    if name in CALCULATORS:
        if set(args)-{CALCULATORS[name]}:raise ValueError('Unknown input')
    elif args.get('windowSeconds') not in (30,60,120,300):
        raise ValueError('Unsupported interval')
    return calls


def inspect(ctx,calls):
    call,=calls
    name=call.name
    result=core.REGISTRY.run(calls,ctx)[name]
    view=dict(source=ctx.source,fresh=bool(ctx.packet),status=result['status'],summary=result['summary'])
    if not ctx.packet:return view
    view['phase']=history.phase(ctx)
    if name in GROUPS:
        view['chart']=series(ctx,name,result,full=True)
    if name in GROUPS or name=='event_history':
        view['timeline']=history.events(ctx,**dict(call.arguments)).values
        if name=='event_history':
            incident=history.incident(ctx,**dict(call.arguments))
            view['incident']=panel(ctx,'incident',vars(incident))
    else:
        view['values']=result['values']
        view['hypothetical']=bool(call.arguments)
    return view
