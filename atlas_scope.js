// Atlas display only. No planner requests, action dispatch or model-provided markup.
const AtlasScope=(()=>{
 'use strict'
 const tabs={systems_trend:'Systems',flight_trend:'Flight',vitals_trend:'Pilot',event_history:'Events',braking:'Braking',descent:'Descent'}
 const cache=new WeakMap()
 const num=(v,d=2)=>Number.isFinite(v)?v.toLocaleString('en-US',{maximumFractionDigits:d}):'—'
 const signed=v=>(v>0?'+':'')+num(v)
 const unit=item=>item.unit==='%'?'pp':item.unit
 function graph(item,events=[],compact=false){
  const points=item.points
  if(points.length<2)return '<div class="sEmpty318">Waiting for continuous readings</div>'
  const span=points[0][0],h=compact?56:150
  const {low,high}=item.stats
  const pad=Math.max((high-low)*.12,.05)
  const x=t=>+(600*(1-t/span)).toFixed(2)
  const y=v=>+(h-(v-low+pad)/(high-low+2*pad)*h).toFixed(2)
  const line=points.map(([t,v])=>x(t)+','+y(v)).join(' ')
  const marks=events.filter(e=>e.ageSeconds<=span).map(e=>{
   const pos=x(e.ageSeconds)
   return '<path d="M'+pos+' 0V'+h+'" stroke="var(--amb,#f7bb61)" stroke-dasharray="4 4"><title>'+esc(e.event)+'</title></path>'
  }).join('')
  return '<svg class="sPlot318" role="img" aria-label="'+esc(item.label)+' · '+num(low)+' to '+num(high)+' '+esc(item.unit)+'" viewBox="0 0 600 '+h+'" preserveAspectRatio="none">'+
    '<path d="M0 1H600M0 '+h/2+'H600M0 '+(h-1)+'H600M150 0V'+h+'M300 0V'+h+'M450 0V'+h+'" stroke="var(--rim31)" fill="none"/>'+
    '<polygon points="0,'+h+' '+line+' 600,'+h+'" fill="currentColor" opacity=".12"/>'+marks+
    '<polyline points="'+line+'" fill="none" stroke="currentColor" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'+
    (compact?'':'<line id="cursor318" x1="600" x2="600" y2="'+h+'" stroke="white" stroke-width="2"/>')+'</svg>'
 }
 function head(title,detail){
  return '<div class="sHead318">'+esc(title)+'<small>'+esc(detail)+'</small></div>'
 }
 function tiles(chart,buttons=false,selected=''){
  return '<div class="sTiles318">'+chart.items.map((item,i)=>{
   const active=item.label===selected
   const delta=item.stats?signed(item.stats.net)+' '+unit(item):buttons?'Current':''
   return (buttons?'<button aria-pressed="'+active+'" onclick="AtlasScope.pick('+i+')">':'<div>')+
    '<small>'+esc(item.label)+'</small><strong>'+num(item.current)+' <em>'+esc(item.unit)+'</em></strong>'+
    '<span>'+esc(delta)+'</span>'+(!buttons&&item.stats?graph(item,[],true):'')+(buttons?'</button>':'</div>')
  }).join('')+'</div>'
 }
 function timeline(p){
  if(!p?.events)return '<div class="sEmpty318">Waiting for event history</div>'
  return head('Recorded events',num(p.observedSeconds,1)+' s observed'+(p.truncated?' · newest only':''))+
   (p.events.map(e=>'<div class="sEvent318"><time>−'+num(e.ageSeconds,1)+' s</time><span>'+esc(e.event)+'</span></div>').join('')||'<div class="sEmpty318">No recorded transitions in this interval</div>')
 }
 function bar(label,detail,percent){
  return '<div class="sBar318"><div>'+esc(label)+'<strong>'+esc(detail)+'</strong></div><progress max="100" value="'+Math.max(0,Math.min(100,percent))+'"></progress></div>'
 }
 function section(p,source){
  if(p.kind==='trend')return head(p.title,source+' · '+num(p.seconds,1)+' s'+(p.partial?' · partial':''))+tiles(p)
  if(p.kind==='timeline')return head(source,'Historical')+timeline(p)
  if(p.kind==='incident')return head(p.title,'−'+num(p.age,1)+' s · before → event')+
   (p.items.map(i=>bar(i.label,num(i.before)+' → '+num(i.atEvent)+'%',i.atEvent)).join('')||'No adjacent gauges')
  if(p.kind==='change')return head(p.title,num(p.seconds,1)+' s · percentage points')+
   p.items.map(([label,v])=>'<div class="sDelta318"><span>'+esc(label)+'</span><div><i style="left:'+(50+Math.min(0,v)/2)+'%;width:'+Math.abs(v)/2+'%"></i></div><strong>'+signed(v)+'</strong></div>').join('')
  if(p.kind==='market'){
   const peak=Math.max(1,...p.rows.map(r=>r.grossProfit??r.unitPrice))
   return head(p.title,'Community · verify at terminal')+p.rows.map(r=>{
    if(r.grossProfit!=null)return bar(r.commodity+' · '+num(r.scu)+' SCU',num(r.grossProfit)+' aUEC gross',100*r.grossProfit/peak)+
      '<small>'+esc(r.origin)+' → '+esc(r.destination)+' · Cost '+num(r.investment)+' · '+esc(r.buyReport.age)+' / '+esc(r.sellReport.age)+'</small>'
    return bar(r.terminal,num(r.unitPrice)+' '+p.units,100*r.unitPrice/peak)+'<small>'+esc(r.name)+' · '+esc(r.side)+' · '+num(r.reportedScu)+' SCU · '+esc(r.age)+'</small>'
   }).join('')
  }
  if(p.kind==='status')return head(p.title,p.overall)+p.items.map(r=>head(r.name,r.status)).join('')
  return ''
 }
 function render(widget){
  if(!cache.has(widget))cache.set(widget,'<div class="aWidget317 sDisplay318">'+widget.sections.map(p=>section(p,widget.source)).join('')+'</div>')
  return cache.get(widget)
 }
 let activeNode=null,tool='systems_trend',seconds=60,field='',paused=false,override=null,last=null,ticket=0,timer
 const calculator=()=>tool==='braking'||tool==='descent'
 const visible=node=>modal.open&&node===$('#scope318')&&cp.atlasEnabled&&!remote39&&!preview311
 function open(name='systems_trend'){
  if(!Object.hasOwn(tabs,name)||remote39||preview311||!cp.atlasEnabled)return
  tool=name;field='';paused=false;override=null;last=null
  pop('ATLAS　/　INSTRUMENTS','<div id="scope318" class="sDisplay318"></div>')
  activeNode=$('#scope318')
  layout()
 }
 function sync(){
  if(activeNode&&!visible(activeNode)){
   ++ticket
   clearTimeout(timer)
   activeNode=null;last=null
  }
 }
 function layout(){
  const el=$('#scope318')
  if(!el||!visible(el))return
  const brake=tool==='braking'
  el.innerHTML='<div class="sTabs318">'+Object.entries(tabs).map(([k,label])=>btn(label,"AtlasScope.open('"+k+"')",k===tool?'on':'')).join('')+'</div>'+
   '<div class="sControl318">'+(calculator()?
    '<label for="input318">'+(brake?'Speed':'Sink rate')+' · m/s</label><input id="input318" type="number" inputmode="decimal" step="any" min="'+(brake?0:.21)+'" max="'+(brake?10000:1000)+'" placeholder="Current">'+
    btn('Calculate','AtlasScope.apply()','on')+btn('Reset','AtlasScope.reset()'):
    [30,60,120,300].map(n=>btn(n<60?'30 s':n/60+' min','AtlasScope.range('+n+')',seconds===n?'on':'')).join('')+
    '<button id="hold318" disabled onclick="AtlasScope.hold()">Hold</button>')+
    '<small id="source318">Reading…</small></div><div id="plot318"></div>'
  const input=$('#input318')
  if(input)input.onkeydown=e=>{if(e.key==='Enter')apply()}
  poll()
 }
 function apply(){
  const input=$('#input318')
  if(!input||!calculator())return
  if(!input.value||!input.checkValidity())return say('Enter '+input.min+' to '+input.max+' m/s')
  override=input.valueAsNumber
  poll()
 }
 function hold(){
  paused=!paused
  if(paused){++ticket;clearTimeout(timer);paint()}
  else poll()
 }
 function range(value){
  if(![30,60,120,300].includes(value))return
  seconds=value;paused=false;last=null;layout()
 }
 function pick(index){
  field=last.chart.items[index].label
  paint()
 }
 async function poll(){
  clearTimeout(timer)
  const node=$('#scope318'),id=++ticket
  if(!node||!visible(node)||paused)return
  if(document.hidden){timer=setTimeout(poll,1000);return}
  const args=calculator()?(override===null?{}:{[tool==='braking'?'speedMps':'sinkMps']:override}):{windowSeconds:seconds}
  try{
   const data=await request25('copilot',{op:'instrument',tool,args})
   if(id!==ticket||!visible(node))return
   last=data
  }catch{
   if(id!==ticket||!visible(node))return
   last={fresh:false,summary:'Connection lost. Retrying…'}
  }
  paint()
  if(id===ticket&&!paused)timer=setTimeout(poll,1000)
 }
 function selected(){
  const all=last?.chart?.items||[]
  return all.find(i=>i.label===field)||all.find(i=>i.stats)||all[0]
 }
 function inspect(index){
  const item=selected()
  if(!item?.points.length)return
  const age=item.points[0][0]-index/1000
  const point=item.points.reduce((a,b)=>Math.abs(b[0]-age)<Math.abs(a[0]-age)?b:a)
  const pos=600*(1-point[0]/item.points[0][0])
  $('#scrub318').setAttribute('aria-valuetext',num(point[0],1)+' seconds ago, '+num(point[1])+' '+item.unit)
  const line=$('#cursor318')
  line.setAttribute('x1',pos);line.setAttribute('x2',pos)
  $('#value318').textContent=(point[0]?'−'+num(point[0],1)+' s':'Latest')+' · '+num(point[1])+' '+item.unit
  if(!paused){
   paused=true;++ticket;clearTimeout(timer)
   $('#hold318').textContent='Resume'
   $('#source318').textContent=last.source+' · Held snapshot'
  }
 }
 function calculation(){
  const v=last.values
  if(!v||last.status==='unavailable')return ''
  const brake=tool==='braking'
  const rows=brake?[['Speed',v.speedMps,'m/s'],['Deceleration',v.decelerationMps2,'m/s²'],['Stop time',v.stopSeconds,'s'],['Distance',v.stopM,'m']]:
   [['Radar height',v.heightM,'m'],['Sink rate',v.sinkMps,'m/s'],['Landing limit',v.limitMps,'m/s'],['Time to ground',v.groundSeconds,'s']]
  return head(last.hypothetical?'What if · '+tabs[tool]:tabs[tool],'Estimate only')+
    tiles({items:rows.map(([label,current,unit])=>({label,current,unit}))})+
    (v.exceedsLimit?'<div class="amb">Above landing limit</div>':'')
 }
 function paint(){
  const panel=$('#plot318')
  if(!panel)return
  const holdButton=$('#hold318')
  if(holdButton){holdButton.disabled=!last?.fresh;holdButton.textContent=paused?'Resume':'Hold'}
  $('#source318').textContent=last?.fresh?last.source+' · '+(paused?'Held snapshot':last.phase):'No current feed'
  if(!last?.fresh){panel.textContent=last?.summary||'Waiting for telemetry';return}
  let html=''
  if(calculator()){
   html=calculation()+'<p>'+esc(last.summary)+'</p><small>Local calculation · No ship control or obstacle check</small>'
  }else if(tool==='event_history'){
   html='<div class="sEvents318"><div>'+timeline(last.timeline)+'</div><div>'+(last.incident?section(last.incident,last.source):'No retained impact in this interval')+'</div></div>'
  }else{
   const chart=last.chart,item=selected()
   html=tiles(chart,true,item?.label)
   if(!item?.stats)html+='<div class="sEmpty318">'+esc(last.status==='unavailable'?last.summary:'Waiting for continuous readings')+'</div>'
   else{
    const m=item.stats
    html+=head(item.label+' · '+m.direction,num(chart.seconds,1)+' s observed'+(chart.partial?' · partial':''))+
      '<div class="sFrame318">'+graph(item,last.timeline.events)+'<input id="scrub318" type="range" min="0" max="'+Math.round(item.points[0][0]*1000)+'" value="'+Math.round(item.points[0][0]*1000)+'" step="1" aria-label="Inspect sample"></div>'+
      '<div class="sAxis318"><span>−'+num(chart.seconds,1)+' s</span><span>−'+num(chart.seconds/2,1)+' s</span><span>Latest</span></div>'+
      '<div class="sRead318"><span>Low '+num(m.low)+' · High '+num(m.high)+'</span><strong id="value318">Latest · '+num(item.current)+' '+esc(item.unit)+'</strong><span>'+(m.netPerSecond>0?'+':'')+num(m.netPerSecond,4)+' '+esc(unit(item))+'/s</span></div>'
   }
   const recent=last.timeline.events||[]
   html+='<div class="sFoot318">'+(recent.length?'<span class="marker318">┆</span>'+esc(recent.slice(0,2).map(e=>'−'+num(e.ageSeconds,1)+' s　'+e.event).join('　 /　 ')):'Drag the plot to hold a sample · Select Events for the timeline')+'</div>'
  }
  const scroll=panel.querySelector('.sEvents318>div')?.scrollTop
  panel.innerHTML=html
  if(scroll&&panel.querySelector('.sEvents318>div'))panel.querySelector('.sEvents318>div').scrollTop=scroll
  const scrub=$('#scrub318')
  if(scrub){
   scrub.oninput=()=>inspect(+scrub.value)
   scrub.onkeydown=e=>{
    if(!['ArrowRight','ArrowLeft'].includes(e.key))return
    e.preventDefault()
    const points=selected().points
    const age=points[0][0]-scrub.valueAsNumber/1000
    const point=e.key==='ArrowRight'?points.find(p=>p[0]<age-.001):points.findLast(p=>p[0]>age+.001)
    if(point){scrub.value=Math.round((points[0][0]-point[0])*1000);inspect(+scrub.value)}
   }
  }
 }
 return {open,render,sync,pick,hold,range,apply,reset:()=>open(tool)}
})()
