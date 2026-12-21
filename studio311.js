'use strict'
const bars311=['Shield','Hull','H₂','QT','Speed','G','AGL','Decoy','Noise','Ammo','Altitude','O₂']
const metrics311=['Speed','Vertical speed','G load','Radar altitude','Boost','Heading','Shield','Hull','Hydrogen','Quantum fuel','Est. stop','Time to stop','Gear','VTOL','Air density','Altitude','Contact time','Brake margin','Acceleration','Endurance','Shield rate','Shield ETA','Decoys','Noise','Heart rate','Blood oxygen','Health','Gravity','QT distance','QT time']
const displays311=['Primary','Secondary','Tablet 1','Tablet 2']
const stockB311=[[17,18,10],[6,18,17],[6,19,17],[6,14,16],[16,6,19],[17,6,14],[14,9,7],[14,9,7]]
const repeat311=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
function normalize312(profile){
 for(const layouts of [profile.layouts,profile.aux,...profile.studio.tablets])
  for(const row of layouts)for(let i=0;i<3;i++)if(row[i]===15)row[i]=22
 return profile
}
function setup311(p,o){
 return structuredClone({layouts:p.layouts||defaults,aux:p.aux||stockB311,widgets:p.widgets,studio:p.studio||{
  widths:repeat311(4,()=>repeat311(8,()=>[33,34,33])),tablets:[defaults,defaults].map(v=>structuredClone(v)),bars:repeat311(4,()=>o.bar.map(k=>Math.max(0,bars311.indexOf(k)))),
  order:[3,2,4,1],delays:[650,650,0,0,0],reserve:15,km:0,seconds:5
 }})
}
function validate311(a){
 const check=(arr,n,max)=>Array.isArray(arr)&&arr.length===n&&arr.every(i=>Number.isInteger(i)&&i>=0&&i<=max)
 const rows=(v,n,fn)=>Array.isArray(v)&&v.length===n&&v.every(fn)
 const layout=v=>rows(v,8,r=>check(r,3,24)),s=a.studio
 return Object.keys(a).sort().join()==='aux,layouts,studio,widgets'&&layout(a.layouts)&&layout(a.aux)&&rows(a.widgets,3,r=>check(r,6,29))&&
 Object.keys(s).sort().join()==='bars,delays,km,order,reserve,seconds,tablets,widths'&&rows(s.tablets,2,layout)&&rows(s.bars,4,b=>check(b,4,11))&&rows(s.widths,4,w=>rows(w,8,r=>check(r,3,48)&&Math.min(...r)>=24&&r.reduce((t,v)=>t+v,0)===100))&&check(s.order,4,4)&&[...s.order].sort().join()==='1,2,3,4'&&check(s.delays,5,10000)&&[5,10].includes(s.seconds)&&Number.isFinite(s.km)&&s.km>=0&&s.km<=1e6&&Number.isFinite(s.reserve)&&s.reserve>=0&&s.reserve<=95
}
function studio311(p,o){
 let a=normalize312(setup311(p,o)),screen=0,mode=0,board=0,rev=0,drag=null,dirty=false
 window.unsaved311=()=>dirty
 const startingId=id
 const layout=()=>[a.layouts,a.aux,...a.studio.tablets][screen]
 const changed=()=>{rev++;dirty=true;$('#status311').textContent='Unsaved preview'}
 page.innerHTML=`<article class=studio311><div class=row><h2>Dashboard studio</h2><span id=status311>Saved layout</span><button id=commit class=primary>Apply & save</button></div>
 <div class=three><label>Display${select('which39',displays311,displays311[0])}</label><label>Context${select('context',contexts,contexts[0])}</label><label>Quick layout${select('stock311',['Choose…','Standard','Approach','Range & braking','Flight trends'],'Choose…')}</label></div>
 <div id=preview311><iframe inert tabindex="-1" title="Dashboard preview"></iframe></div>
 <div class=row><small id=source311></small><span id=deck311></span></div>
 <div id=slots class=three></div><div class=row><p>Drag tiles to swap. Adjust a width to redistribute the other panels.</p><button id=reset>Reset context</button></div>
 <h2>Status bar</h2><div id=bars311 class=four311></div></article>
 <article><div class=row><h2>Custom instruments</h2>${select('board311',title.slice(18,21),title[18])}</div><p>Add Custom A, B or C to a display above. Each board is shared by this ship’s layouts.</p><div class=three id=widgets311></div></article>
 <article><h2>Context switching</h2><p>Drag to set priority, highest first. Delays are in milliseconds. Landed and vehicle detection take precedence. ${p.auto?'':'Automatic switching is off in Ship profile.'}</p><div id=rules311></div></article>
 <article><h2>Forecast settings</h2><div class=three id=plan311></div><p>Set a one-way distance or leave it at zero. Start leg on Stop profile or Fuel range measures distance by speed and time.</p></article>
 <article><h2>Dashboard profile</h2><section><button id=export311>Export JSON</button><button id=import311>Import JSON</button><input hidden id=file311 type=file accept=".json"></section><p>Includes all four displays, widget boards, forecasts and switching rules. Import previews changes until you save.</p></article>`
 const fr=$('#preview311 iframe')
 window.studioPreview311=()=>{
  if(!fr.isConnected||!d)return
  let frame=structuredClone(d)
  frame.profile={...frame.profile,rev:'draft'+rev,prefs:{...frame.profile.prefs,...a,auto:true}}
  if(!frame.ship){
   frame.ship={name:'Layout preview',type:1,flight:{instruments:{},state:{}},power:{}}
   frame.journey=null;frame.seated=false;frame.status='PREVIEW'
  }
  $('#source311').textContent=d.ship?'Live readings · forced preview context':'Layout only · awaiting vehicle data'
  return {screen,mode,frame}
 }
 fr.src='/#'+key+(replay?'!replay':'')+'!preview'
 function sortable(el,list,labels,items,group,extra){
  el.innerHTML=list.map((v,i)=>'<div draggable=true class=slot><small>⠿　'+labels[i]+'</small>'+select(group+i,items,items[v])+(extra?.(i)||'')+'</div>').join('')
  Array.from(el.children).forEach((node,i)=>{
   node.ondragstart=e=>{drag={group,i};e.dataTransfer.setData('text/plain',group+i)}
   node.ondragover=e=>e.preventDefault()
   node.ondrop=e=>{e.preventDefault();if(drag?.group===group){[list[i],list[drag.i]]=[list[drag.i],list[i]];drag=null;changed();draw()}}
   node.querySelector('select').onchange=e=>{
    const v=+e.target.value
    if(group==='prio'){const j=list.indexOf(v);if(j<0){draw();return}list[j]=list[i]}
    list[i]=v;changed();draw()
   }
  })
 }
 function draw(){
  const s=a.studio,w=s.widths[screen][mode]
  sortable($('#slots'),layout()[mode],['Left','Center','Right'],title,'s',i=>'<label>Width <output>'+w[i]+'%</output><input type=range min=24 max=48 value="'+w[i]+'"></label>')
  const sliders=all('#slots input')
  sliders.forEach((input,i)=>input.oninput=()=>{
   const j=(i+1)%3,k=(i+2)%3
   w[i]=+input.value
   w[j]=Math.max(24,Math.min(48,76-w[i],Math.max(52-w[i],Math.round((100-w[i])*w[j]/(w[j]+w[k])))))
   w[k]=100-w[i]-w[j]
   sliders.forEach((el,n)=>{el.value=w[n];el.previousElementSibling.textContent=w[n]+'%'})
   changed()
  })
  all('#slots select option[value="15"]').forEach(el=>el.remove())
  sortable($('#bars311'),s.bars[screen],['01','02','03','04'],bars311,'bar')
  if(!d.channels?.includes('Recoil')||!d.combat.rows.some(r=>r.capacity))all('#bars311 select option[value="9"]').forEach(el=>{el.hidden=true;el.textContent='Auto'})
  sortable($('#widgets311'),a.widgets[board],['01','02','03','04','05','06'],metrics311,'tile')
  sortable($('#rules311'),s.order,['1 · First','2','3','4'],contexts.slice(0,5),'prio',i=>delay(s.order[i]))
  all('#rules311 select').forEach(el=>el.options[0].disabled=true)
  $('#rules311').insertAdjacentHTML('beforeend','<div class=slot><small>Fallback</small><h3>Space</h3>'+delay(0)+'</div>')
  all('[data-delay]').forEach(el=>el.oninput=()=>{s.delays[el.dataset.delay]=el.valueAsNumber;changed()})
  $('#plan311').innerHTML='<label>Route length · km<input type=number id=km311 min=0 max=1000000 step=any value="'+s.km+'"></label><label>Hydrogen reserve · %<input id=res311 type=number min=0 max=95 value="'+s.reserve+'"></label><label>Trend horizon'+select('time311',['5 seconds','10 seconds'],s.seconds+' seconds')+'</label>'
  $('#km311').oninput=e=>{s.km=e.target.valueAsNumber;changed()}
  $('#res311').oninput=e=>{s.reserve=e.target.valueAsNumber;changed()}
  $('#time311').onchange=e=>{s.seconds=+e.target.value?10:5;changed()}
  const url=launch39.url
  $('#deck311').innerHTML=url?'<a target=_blank rel=noopener href="'+esc(url)+['','#aux','#tablet1','#tablet2'][screen]+'">Open saved deck ↗</a>':'Browser deck offline'
 }
 function delay(i){return '<label>Delay · ms<input type=number min=0 max=10000 data-delay="'+i+'" value="'+a.studio.delays[i]+'"></label>'}
 $('#which39').onchange=e=>{screen=+e.target.value;rev++;draw()}
 $('#context').onchange=e=>{mode=+e.target.value;rev++;draw()}
 $('#board311').onchange=e=>{board=+e.target.value;draw()}
 $('#stock311').onchange=e=>{let v=+e.target.value;if(!v)return;layout()[mode]=[null,defaults[mode],[16,21,2],[23,22,16],[24,1,16]][v].slice();e.target.value='0';changed();draw()}
 bind('reset',()=>{layout()[mode]=(screen===1?stockB311:defaults)[mode].slice();a.studio.widths[screen][mode]=[33,34,33];changed();draw()})
 bind('commit',async()=>{
  if(!validate311(a))return toast('Check forecast fields and delays (0–10,000 ms)')
  if(startingId!==d.profile.id)return toast('Ship changed. Reopen Dashboard.')
  const sent=rev
  await call('profile',{id:startingId,delta:a})
  if(sent===rev&&fr.isConnected){dirty=false;$('#status311').textContent='Saved to '+startingId}
  toast('Dashboard applied')
 })
 bind('export311',()=>{
  if(!validate311(a))return toast('Review invalid fields first')
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify({vector:311,profile:a},null,2)],{type:'application/json'}))
  link.download='Vector-dashboard.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500)
 })
 bind('import311',()=>$('#file311').click())
 $('#file311').onchange=async e=>{
  try{
   const file=e.target.files[0];if(!file||file.size>64000)throw Error()
   const obj=JSON.parse(await file.text())
   if(obj.vector!==311||!validate311(obj.profile))throw Error()
   if(!fr.isConnected)return
   a=normalize312(obj.profile);changed();draw();toast('Imported for preview')
  }catch{toast('Invalid Vector dashboard file')}
  e.target.value=''
 }
 draw()
}
function capabilities311(){
 const ship=d.ship||{},x=ship.flight?.instruments||{},f=d.motors.prediction?.flight||{},fresh=d.linkAge<350
 const raw=(name,val,label)=>[name,Number.isFinite(val)?'Reported':'Unavailable',n(val,label)]
 const rows=[
 raw('Speed',x.speed,' m/s'),raw('Vertical speed',x.vertical_speed_indicator,' m/s'),raw('Radar AGL',x.radar_altitude,' m'),raw('Altitude MSL',x.altitude,' m'),raw('Heading',x.heading,'°'),raw('G load',x.g_meter?.current,' g'),
 ['Shield faces',ship.shields?.faces?.length?'Reported':'Unavailable',ship.shields?.faces?.length||'—'],
 ['Flight path angle',x.speed>1&&Math.abs(x.vertical_speed_indicator)<=x.speed?'Estimated':'Unavailable','Velocity angle only. No pitch or bank telemetry.'],
 ['Terrain closure',f.closure!=null?'Estimated':'Unavailable',n(f.closure,' m/s')],
 ['Braking',f.brake?(f.manual?'Manual':'Learned'):'Unavailable',n(f.brake,' m/s²')+' · '+(f.samples||0)+' runs'],
 ['Vertical recovery',f.vertical?'Learned':'Unavailable',n(f.vertical,' m/s²')],
 ['Hydrogen burn',f.burn?(f.recent?'Estimated':'Learned'):'Unavailable',n(f.burn,'%/min',3)],
 ['Guns',d.channels?.includes('Recoil')?'Reported':'Unavailable',d.channels?.includes('Recoil')?'Force feedback frame · '+n(d.gunfire,'',2):'No firing frame'],
 ['Ammunition',d.channels?.includes('Recoil')&&d.combat.rows.some(r=>r.capacity)?'Estimated':'Unavailable','Estimated from capacity and fire events'],
 ['Destination distance',d.profile.prefs.studio?.km?'Manual':'Unavailable','Entered distance'],

 ['Ship controls',d.controls&&d.allowed?.length?'Enabled':'Unavailable',(d.allowed?.length||0)+' available actions']
 ]
 if(!fresh||!rows.some(r=>r[1]!=='Unavailable')){$('#caps311').innerHTML='<tr><td colspan=3>Waiting for live signals…</td></tr>';return}
 $('#caps311').innerHTML=rows.filter(r=>r[1]!=='Unavailable').map(([name,state,value])=>'<tr><td>'+name+'</td><td class="'+(!fresh||state==='Unavailable'?'dim311':state==='Reported'?'live311':'est311')+'">'+(fresh?state:'No link')+'</td><td>'+esc(fresh?value:'—')+'</td></tr>').join('')
}
async function fleet311(){
 page.innerHTML='<article><div class=row><h2>Learned performance</h2>'+select('zone311',['Atmosphere','Space'],'Atmosphere')+'<button id=refresh311>Refresh</button></div><div style="overflow:auto"><table><thead><tr>'+['Model','Accel m/s²','Brake m/s²','Vertical m/s²','H₂ %/min','Observed slowdown m/s²','Landing /100'].map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody id=fleet311></tbody></table></div><p>Medians from each environment. Lower hydrogen burn means longer endurance at comparable speeds. Observed slowdown combines steady, near-level SCM flight samples across environments. Landing scores average the last 50 rated landings. A dash means there are no usable samples.</p></article>'
 const el=$('#fleet311')
 async function refresh(){
  const rows=await call('comparison')
  if(!el.isConnected)return
  const zone=+$('#zone311').value?'vac':'air'
  el.innerHTML=rows.map(r=>'<tr>'+[esc(r.name),n(r[zone].accel),n(r[zone].brake),n(r[zone].vertical),n(r[zone].burn,'',3),n(r.slowdown),n(r.score)+' ('+r.landings+')'].map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')||'<tr><td colspan=7>No ship history yet. Fly with learning enabled.</td></tr>'
 }
 bind('refresh311',refresh);$('#zone311').onchange=refresh;await refresh()
}
