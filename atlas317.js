// Atlas answers are fetched only on change. The 20 Hz flight stream carries a revision.
const Atlas317=(()=>{
 'use strict'
 const icon=()=>'<svg aria-hidden="true" width="30" height="30" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 14v4m5-9v14m5-19v24m6-20v16m5-13v10m5-7v4"/></svg>'
 const empty=()=>({revision:-1,recent:[],pinned:[]})
 let data=empty(),selected='',filter='recent',loading=false,retry=0,error='',shared=null
 const pinned=id=>data.pinned.some(r=>r.id===id)
 // The dashboard reads this on each frame. Avoid merging the entire history.
 const findCard=id=>data.recent.find(r=>r.id===id)||data.pinned.find(r=>r.id===id)
 const current=()=>(selected&&findCard(selected))||data.recent[0]||data.pinned[0]
 const stamp=r=>r.at?new Date(r.at*1000).toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}):'Session'
 const available=()=>cp.atlasEnabled!==false&&(!remote39||model.remoteAtlas)
 const manual=r=>r.widget?.kind==='checklist'
 const expanded=new Set()
 function toggle(id){
  if(expanded.has(id))expanded.delete(id)
  else expanded.add(id)
  refresh()
 }
 function check(id,version,index,checked){
  if(loading)return say('Still syncing. Tap again in a moment.')
  load({op:'checkItem',id,version,index,checked})
 }
 function widget(r){
  const w=r.widget
  if(!w)return ''
  const id=r.id
  if(manual(r)){
   const done=w.checked.filter(Boolean).length
   return '<div class="aWidget317"><div class="aTitle317">'+esc(w.title)+'<span>Manual · '+done+' / '+w.steps.length+'</span></div>'+
    '<progress aria-label="Checklist progress" max="'+w.steps.length+'" value="'+done+'"></progress>'+
    w.steps.map((label,i)=>'<button class="aStep317" aria-pressed="'+w.checked[i]+'" onclick="Atlas317.check(\''+id+'\','+w.version+','+i+','+!w.checked[i]+')"><span aria-hidden="true">'+(w.checked[i]?'✓':i+1)+'</span>'+esc(label)+'</button>').join('')+'</div>'
  }
  if(w.kind==='panels')return AtlasScope.render(w)
  if(!['metrics','gauges'].includes(w.kind))return ''
  const gauge=w.kind==='gauges'
  return '<div class="aWidget317"><div class="aTitle317">'+esc(w.title)+'<span>'+esc(w.source)+'</span></div><div class="aPair317">'+
   w.items.map(([label,v])=>'<div><small>'+esc(label)+'</small><strong>'+esc(v)+(gauge&&v!=null?'%':'')+'</strong>'+
    (gauge&&v!=null?'<progress aria-label="'+esc(label)+'" value="'+v+'" max="100"></progress>':'')+'</div>').join('')+'</div></div>'
 }
 function body(r,inline=false){
  if(!r.widget)return '<b>'+esc(r.question)+'</b><div>'+esc(r.answer)+'</div>'
  if(manual(r))return widget(r)
  const detail=r.widget.kind==='panels'?!inline:r.widget.kind==='metrics'||expanded.has(r.id)
  if(comparison?.card===r.id&&modal.open&&$('#answer317')&&selected===r.id)
   return widget(r)+'<div class="aChange317"><small>COMPARED · '+esc(comparison.at)+'</small><div>'+esc(comparison.text)+'</div></div>'
  return '<span class="aQuestion317">'+esc(r.question)+'</span>'+widget(r)+(detail?'<div class="aNote317">'+esc(r.answer)+'</div>':'')
 }
 function shortcuts(){
  return btn('Preflight',"Atlas317.start('Preflight checklist')")+btn('Approach',"Atlas317.start('Approach checklist')")+btn('Compare',"Atlas317.start('Fuel and shields')")
 }
 function start(text){
  if(cp.busy||cp.recordingMic)return say('Finish the current request first')
  selected=''
  const previous=data.recent[0]?.id
  if(modal.open)modal.close()
  ask27(text)
  if(!document.querySelector('.body > .atlas317')){
   const end=performance.now()+3000
   const timer=setInterval(()=>{
    if(modal.open||!available()||performance.now()>end)return clearInterval(timer)
    const r=data.recent[0]
    if(r&&r.id!==previous&&r.question===text){
     clearInterval(timer)
     open(r.id)
    }
   },100)
  }
 }
 function refresh(){
  const detail=modal.open&&$('#answer317')
  if(detail&&selected&&current()?.id===selected)update(detail,body(current()))
  if(comparison&&!data.recent.some(r=>r.id===comparison.card))comparison=null
  for(const id of expanded)if(!findCard(id))expanded.delete(id)
  if(modal.open&&$('#results317'))results()
  document.querySelectorAll('.body > .atlas317').forEach(n=>mount(n.parentNode))
 }
 async function load(req){
  if(loading||!available()||preview311)return
  const counter=cp.counter
  loading=true
  try{
   const next=await request25('copilot',req)
   if(!available())return
   if(remote39)shared=counter
   if(remote39||next.revision>=data.revision)data=next
   error=''
   if(selected&&!findCard(selected)){
    selected=''
    if(modal.open&&$('#answer317'))modal.close()
   }
  }catch{
   if(req.op==='checkItem'){
    say('Checklist changed or unavailable. Refreshing…')
    data.revision=-1
    return
   }
   retry=performance.now()+3000
   error=req.op==='cards'?'Cannot load answers. Retrying…':'Could not save. Check your profile folder.'
   say(error)
  }finally{loading=false;refresh()}
 }
 const display=Array.from(crypto.getRandomValues(new Uint8Array(8)),n=>n.toString(16).padStart(2,'0')).join('')
 let lastCard='',lastPulse=0,jumped=null,comparison=null
 function context(){
  if(!local()||document.hidden)return {}
  const card=current()
  const visible=modal.open?($('#answer317')||($('#atlas27')&&($('#atlas27').dataset.card||document.querySelector('.body > .atlas317')))):document.querySelector('.body > .atlas317')
  const key=modal.open&&$('#atlas27')?.dataset.card||card?.id
  return {display,card:visible&&data.recent.some(r=>r.id===key)?key:''}
 }
 function follow(){
  if(!local())return
  const view=context()
  const key=view.card||'',now=performance.now()
  if(key!==lastCard||(key&&now-lastPulse>1800)){
   lastCard=key
   lastPulse=now
   request25('copilot',{op:'display',display,card:key}).catch(()=>{})
  }
  const dest=cp.destination
  if(!dest||dest.serial===jumped||document.hidden||cp.pending||cp.recordingMic)return
  if(dest.target!==display)return
  if(!data.recent.some(r=>r.id===dest.card))return
  jumped=dest.serial
  if(dest.comparison){
   comparison={card:dest.card,text:dest.comparison,at:new Date().toLocaleTimeString()}
   refresh()
   return
  }
  if(modal.open&&!$('#atlas27')&&!$('#answer317'))return
  open(dest.card)
 }
 function tools(r){
  if(!local()||!data.recent.some(item=>item.id===r.id)||!r.widget)return ''
  if(manual(r))return btn('Next step',"ask27('Read this card')")
  const compare=r.widget.kind==='gauges'?btn('Compare now',"ask27('Compare this to now')"):''
  const trend=r.widget.sections?.find(p=>p.kind==='trend')
  const chart=trend?btn('Live trends',"AtlasScope.open('"+({Flight:'flight_trend',Systems:'systems_trend',Pilot:'vitals_trend'}[trend.title]||'systems_trend')+"')"):''
  return chart+compare+btn('Refresh · AI',"ask27('Refresh this card')")
 }
 function sync(){
  AtlasScope.sync()
  if(cp.atlasEnabled===false&&!preview311){
   if(data.revision!==-1||data.recent.length||selected){
    data=empty();shared=null;selected='';expanded.clear()
   }
   if(modal.open&&($('#atlas27')||$('#results317')||$('#answer317')||$('#create317')||$('#activity317')||$('#scope318')||$('#plan318')))modal.close()
   return
  }
  follow()
  if(preview311)return
  if(remote39){
   // A shared deck can only see conversation already shared by the host.
   if(!available()){
    data=empty();shared=null;selected='';expanded.clear()
    if(modal.open&&($('#results317')||$('#atlas27')||$('#answer317')||$('#create317')))modal.close()
   }else if(Number.isInteger(cp.sharedRevision)){
    if((cp.sharedRevision!==data.revision||shared!==cp.counter)&&performance.now()>=retry)load({op:'cards'})
   }else if(shared!==cp.counter){
    shared=cp.counter
    data.recent=[...(cp.chat||[])].reverse().map(([question,answer],i)=>({id:'r'+(cp.counter-i),question,answer})).filter(r=>r.question)
    refresh()
   }
   return
  }
  if(Number.isInteger(cp.cardRevision)&&cp.cardRevision>data.revision&&performance.now()>=retry){
   load({op:'cards'})
  }
 }
 function pin(id){
  if(!pinned(id)&&data.pinned.length>=20)return say('Unpin an answer first. You have 20 pins.')
  load({op:'pinAnswer',id,on:!pinned(id)})
 }
 function pinButton(r){
  if(remote39||preview311||!r||manual(r)||data.damaged)return ''
  return btn(pinned(r.id)?'Unpin':'Pin answer',"Atlas317.pin('"+r.id+"')",pinned(r.id)?'on':'')
 }
 let activityRequest=0
 const local=()=>!remote39&&!preview311
 function activity(){
  if(!local())return
  pop('ATLAS　/　ACTIVITY','<div id="activity317" class="scroll"><section></section><div class="aLog317"></div></div><div id="pause317" class="modes"></div>')
  poll()
 }
 async function poll(action,id){
  if(!local())return
  const panel=$('#activity317'), ticket=++activityRequest
  if(!panel||!modal.open)return
  try{
   const a=await request25('copilot',{op:'activity',action,id})
   if(ticket!==activityRequest||panel!==$('#activity317')||!modal.open)return
   const j=a.job,s=a.step
   const remaining=j?.end?Math.ceil(j.end-Date.now()/1000):null
   const deadline=remaining==null?'':remaining<=0?' · Deadline passed':' · '+Math.floor(remaining/60)+'m '+remaining%60+'s left'
   const mode=a.replay?'REPLAY · ':''
   const tracker=j?'<small>'+mode+'TRACKED CONTRACT'+(j.progress?' · '+esc(j.progress):'')+deadline+'</small><h3>'+esc(j.title||'Untitled contract')+'</h3><div>'+esc(j.goal||'No current objective reported')+'</div>':
    '<small>'+mode+'TRACKED CONTRACT</small><div>'+(a.fresh?'No contract reported':'Waiting for fresh telemetry')+'</div>'
   const manual=s?'<article><small>MANUAL · '+s.done+' / '+s.total+'</small><h3>'+esc(s.title)+'</h3><div>'+esc(s.next)+'</div><div class="modes">'+btn('Open',"Atlas317.open('"+s.id+"')")+btn('Untrack',"Atlas317.poll('release','"+s.id+"')")+'</div></article>':''
   const hint=cp.advisory?'<div class="amb">'+esc(cp.advisory.text)+'</div>':''
   update(panel.querySelector('section'),'<article>'+tracker+'</article>'+manual+hint)
   const age=n=>n<60?n+'s':n<3600?Math.floor(n/60)+'m':Math.floor(n/3600)+'h'
   update(panel.querySelector('.aLog317'),'<small>SESSION EVENTS · NEWEST FIRST</small>'+a.events.map(e=>'<div><time>'+age(e.age)+' ago</time><span class="'+(e.level==='Warning'?'danger':e.level==='Advisory'?'amb':'')+'">'+esc(e.text)+'</span></div>').join('')+(a.events.length?'':'<p>No events yet.</p>'))
   update($('#pause317'),btn('Plan','AtlasPlan.open()')+'<small>Assistance · '+esc(a.mode)+'</small>'+
    (a.mode==='Off'?'':a.paused?btn('Resume · '+Math.ceil(a.paused/60)+'m',"Atlas317.poll('resume')"):btn('Pause 10 min',"Atlas317.poll('pause')"))+
    (cp.advisory?btn('Dismiss',"Atlas317.poll('dismiss',"+cp.advisory.id+")"):''))
  }catch{
   if(ticket===activityRequest&&panel===$('#activity317'))update(panel.querySelector('section'),'Activity unavailable. Retrying…')
  }
  if(ticket===activityRequest)setTimeout(()=>{if(modal.open&&panel===$('#activity317')&&ticket===activityRequest)poll()},1000)
 }
 function live(){
  const fresh=model.linkAge!=null&&model.linkAge<800&&!!model.ship
  if(fresh&&(alarms.length||critical32()||model.motors?.prediction?.flight?.terrainWarn)){
   const warning=model.motors?.prediction?.flight?.terrainWarn?'Terrain':alarms[0]||'Hull critical'
   return '<strong class="danger">▲ '+esc(warning)+'</strong>'+btn('Ship report',"ask27('Ship report')")
  }
  if(cp.pending)return '<b>Confirmation requested</b>'+btn('Review','assistant()','on')
  if(local()&&cp.advisory&&model.linkAge!=null&&model.linkAge<800)
   return '<b class="amb">'+esc(cp.advisory.text)+'</b>'+btn('Review',cp.advisory.plan?'AtlasPlan.open()':'Atlas317.activity()','on')
  if(local()&&cp.plan?.draft)return '<b>Plan draft · '+cp.plan.draft+' to review</b>'+btn('Review','AtlasPlan.open()','on')
  if(fresh&&qt.destination?.display_name&&[3,4].includes(qt.state)){
   const m=qt.remaining_distance_m,t=qt.eta_seconds
   const metrics=[Number.isFinite(m)&&m>0?Math.ceil(m/1000)+' km':'',Number.isFinite(t)&&t>0?Math.ceil(t)+' s':''].filter(Boolean)
   return '<b>'+esc(qt.destination.display_name)+'</b><span>'+esc(metrics.join(' · ')||(qt.state===4?'In transit':'Aligning'))+'</span>'
  }
  if(local()&&cp.plan?.next)return '<b>Next · '+esc(cp.plan.next)+'</b>'+btn('Plan','AtlasPlan.open()')
  return '<b>'+esc(fresh?(model.location?.at(-1)||ship.name||'Ship connected'):'No live ship data')+'</b><span>'+(remote39?'Shared session':data.pinned.length+' pinned')+'</span>'
 }
 function mount(node){
  if(cp.atlasEnabled===false&&!preview311&&(!remote39||model.remoteAtlas)){
   update(node,'<div class="aStart317"><small>ATLAS · OFF</small><strong>Set up Atlas</strong><div>'+esc(atlasSetup318())+'</div></div>')
   return
  }
  if(!available()){update(node,'');return}
  if(!node.querySelector('.atlas317')){
   update(node,'<div class="atlas317"><div class="aHead317"></div><div class="aLive317"></div><div class="aCard317"></div><div class="aTools317"></div></div>')
  }
  const set=(name,html)=>update(node.querySelector('.'+name+'317'),html)
  const state=cp.recordingMic?'Listening':cp.busy?cp.stage||'Thinking':cp.pending?'Review request':cp.voiceNotice?.includes('Windows speech')?'Windows fallback':cp.speaking?'Speaking':'Ready'
  set('aHead','<strong>'+icon()+(replay?' REPLAY':' ATLAS')+'</strong>'+(local()?'<div class="aNav318">'+btn('Trends','AtlasScope.open()')+btn('Tools',"AtlasScope.open('braking')")+btn('Activity','Atlas317.activity()')+btn('Plan'+(cp.plan?.draft?' ˖':cp.plan?.count?' '+cp.plan.count:''),'AtlasPlan.open()')+'</div>':'')+'<small>'+esc(state)+'</small>')
  const note=error||(data.damaged?'Pins unreadable. Check your profile.':'')
  const strip=node.querySelector('.aLive317')
  const status=live()
  const urgent=status.includes('class="danger"')
  set('aLive',note&&!urgent?'<b class="amb">'+esc(note)+'</b>':status)
  if(urgent&&!strip.urgent&&performance.now()>=(strip.nextPulse||0)&&!reduced32()&&profile?.prefs.motion){
   strip.nextPulse=performance.now()+15000
   strip.animate([{backgroundColor:'#e34c402e'}, {backgroundColor:'transparent'}],{duration:600})
  }
  strip.urgent=urgent
  const r=current()
  const card=r?'<div class="aMeta317"><small>'+(pinned(r.id)?'PINNED':'ANSWER')+' · '+esc(stamp(r))+'</small>'+(r.widget?.kind==='panels'?btn('Inspect',"Atlas317.open('"+r.id+"')"):'')+(r.widget?.kind==='gauges'?btn(expanded.has(r.id)?'Hide text':'Readout',"Atlas317.toggle('"+r.id+"')"):'')+pinButton(r)+'</div>'+
   '<div class="aText317">'+body(r,true)+'</div>':
   '<div class="aStart317"><small>QUICK REPORTS</small><strong>What do you need?</strong>'+
   '<div>'+shortcuts()+btn('Ship report',"ask27('Ship report')")+'</div></div>'
  set('aCard',card)
  set('aTools',btn('Ask Atlas','assistant()','on')+btn('Answers · '+data.recent.length,'Atlas317.library()')+
     (selected?btn('Latest','Atlas317.latest()'):!remote39?btn('Pins · '+data.pinned.length,"Atlas317.library('pinned')"):btn('Report',"ask27('Ship report')")))
 }
 function create(){
  pop('ATLAS　/　NEW CARD','<div id="create317" class="aStart317"><strong>Choose an Atlas report or checklist</strong><div>'+shortcuts()+(local()?btn('Trends','AtlasScope.open()')+btn('Tools',"AtlasScope.open('braking')"):'')+btn('Braking',"Atlas317.start('Braking estimate')")+'</div></div>')
 }
 function library(tab='recent'){
  if(!available())return
  filter=tab
  pop('ATLAS　/　ANSWERS','<div class="aLibrary317"><div class="aTabs317"></div>'+
   '<input id="search317" type="search" autocomplete="off" aria-label="Search Atlas answers" placeholder="Search questions and answers">'+
   '<div id="results317" class="scroll"></div></div>')
  $('#search317').oninput=()=>{results();$('#results317').scrollTop=0}
  sync();results()
 }
 function results(){
  const el=$('#results317')
  if(!el)return
  const q=$('#search317').value.trim().toLowerCase()
  update($('.aTabs317'),(remote39?['recent']:['recent','pinned']).map(k=>
    btn((k==='recent'?'Recent · ':'Pinned · ')+data[k].length,"Atlas317.tab('"+k+"')",filter===k?'on':'')).join('')+btn('New card','Atlas317.create()')+btn('Ask Atlas','assistant()'))
  const list=data[filter].filter(r=>(r.question+' '+r.answer).toLowerCase().includes(q))
  const scroll=el.scrollTop
  update(el,list.map(r=>'<div class="aItem317"><button onclick="Atlas317.open(\''+r.id+'\')"><small>'+
   (pinned(r.id)?'PINNED · ':'')+esc(stamp(r))+'</small><b>'+esc(r.question)+'</b><span>'+esc(r.answer)+'</span></button>'+
   pinButton(r)+'</div>').join('')||'<p>'+esc(q?'No matching answers.':filter==='pinned'?'Pin an answer to keep it on this PC after restarting Vector.':'Ask Atlas for a report to see it here.')+'</p>')
  el.scrollTop=scroll
 }
 function open(id){
  const r=findCard(id)
  if(!r)return
  selected=id
  comparison=null
  refresh()
  pop('ATLAS　/　'+esc(stamp(r)),'<div id="answer317" class="scroll">'+body(r)+'</div>'+
   '<div class="modes">'+btn('Answers',"Atlas317.library('"+filter+"')")+tools(r)+btn('Ask Atlas','assistant()')+btn('Done','modal.close()','on')+'</div>')
 }
 return {icon,sync,context,mount,pin,open,library,create,activity,poll,check,toggle,start,shortcuts,latest(){selected='';refresh()},
  tab(name){filter=name;results();$('#results317').scrollTop=0}}
})()
