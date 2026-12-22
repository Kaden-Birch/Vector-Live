// Local session plan. All edits are versioned and validated by the cockpit.
const AtlasPlan=(()=>{
 'use strict'
 let data=null,tab='tasks',ticket=0,timer,busy=false,editing=null
 const allowed=()=>!remote39&&!preview311&&cp.atlasEnabled&&modal.open&&$('#plan318')
 const time=n=>n<60?n+'s':Math.floor(n/60)+'m '+n%60+'s'
 const action=(label,key,id)=>btn(label,"AtlasPlan.edit('"+key+"',"+id+")")
 const option=(name,v)=>'<option value="'+esc(v)+'">'+esc(name)+'</option>'
 function row(i,first,fresh,fields){
  const task=i.kind==='task',done=i.state==='Done',hit=i.state==='Triggered'
  const due=i.remaining===0
  let detail=task?(done?'Completed':i.id===first?'Next task':'Open'):i.state
  if(i.origin)detail+=' · Saved objective'
  if(i.remaining!=null)detail+=due?' · Due now':' · '+time(i.remaining)+' left'
  if(hit)detail+=' · '+time(i.age)+' ago'
  if(i.field&&(hit||i.state==='Watching'))detail+=' · '+(i.valueNow==null?'No reading':i.valueNow+' '+fields[i.field][1])
  let buttons=''
  if(task){
   if(done)buttons+=action('Reopen','reopen',i.id)
   else buttons+=action('Done','done',i.id)+(first!==i.id?action('Next','first',i.id):'')+
       action('Edit','rename',i.id)+action('+10 min','later',i.id)
  }else if(i.state==='Watching')buttons+=action('Pause','pause',i.id)
  else if(fresh)buttons+=action(hit?'Rearm':'Resume','arm',i.id)
  return '<div class="pRow318 '+(done?'pDone318':hit||due?'pDue318':i.id===first?'pFirst318':'')+'"><div><small>'+
   esc(detail)+'</small><div>'+esc(i.label)+'</div></div><div>'+buttons+action('Remove','remove',i.id)+'</div></div>'
 }
 function open(){
  if(remote39||preview311||!cp.atlasEnabled)return
  data=null;tab='tasks';editing=null;busy=false
  pop('ATLAS　/　SESSION PLAN','<div id="plan318"><div id="pStatus318"></div><div id="pNav318"></div><div id="pForm318"></div>'+
   '<div id="pRows318" class="scroll">Loading…</div><div id="pFoot318"></div></div>')
  poll()
 }
 function select(name){
  tab=name;editing=null
  $('#pForm318').innerHTML=''
  $('#pRows318').scrollTop=0
  paint()
 }
 function form(){
  const el=$('#pForm318')
  if(el.children.length)return
  if(tab==='tasks'){
   el.innerHTML='<input id="pLabel318" aria-label="Task" maxlength="120" placeholder="New personal task"><input type="number" min="1" max="1440" id="pTime318" aria-label="Minutes from now" placeholder="Min (optional)">'+
    btn(editing?'Save':'Add task','AtlasPlan.add()','on')+(editing?btn('Cancel',"AtlasPlan.select('tasks')"):'')
   if(editing){
    const item=data.items.find(i=>i.id===editing)
    $('#pLabel318').value=item.label
    const input=$('#pTime318')
    if(item.remaining!=null)input.value=Math.max(1,Math.ceil(item.remaining/60))
    input.oninput=()=>input.dataset.changed='yes'
   }
   el.onkeydown=e=>{if(e.key==='Enter'&&e.target.tagName==='INPUT')add()}
  }else{
   el.onkeydown=null
   el.innerHTML='<select id="pSignal318" aria-label="Reading or event">'+Object.entries(data.fields).map(([key,[label,unit]])=>option(label+' · '+unit,key)).join('')+
    data.events.map(e=>option(e,e)).join('')+'</select><select id="pDir318" aria-label="Threshold direction"><option value="&lt;=">At or below</option><option value="&gt;=">At or above</option></select>'+
    '<input type="number" min="0" step="any" id="pValue318" aria-label="Threshold" placeholder="Value">'+btn('Monitor','AtlasPlan.add()','on')
   const signal=$('#pSignal318')
   signal.onchange=()=>{
    const field=data.fields[signal.value],input=$('#pValue318')
    input.hidden=$('#pDir318').hidden=!field
    input.value=''
    if(field)input.max=field[2]
   }
   signal.onchange()
  }
 }
 function paint(){
  if(!allowed()||!data)return
  const job=data.objective,tasks=data.items.filter(i=>i.kind==='task'),watches=data.items.filter(i=>i.kind!=='task')
  const first=tasks.find(i=>i.state==='Open')?.id
  const pending=data.draft.length>0
  const remaining=job?.end?Math.ceil(job.end-Date.now()/1000):null
  const deadline=remaining==null?'':remaining>0?' · '+time(remaining)+' left':' · Deadline passed'
  const draft=pending?'<div class="pDraft318"><div><small>Draft · waiting for approval</small>'+
    data.draft.map(i=>'<div>'+esc(i.label)+(i.minutes?' · '+i.minutes+' min':'')+'</div>').join('')+'</div><div>'+
    btn('Accept',"AtlasPlan.edit('accept')",'on')+btn('Discard',"AtlasPlan.edit('discard')")+'</div></div>':''
  update($('#pStatus318'),draft+'<div class="pTracker318"><div><small>'+(data.replay?'Replay · ':'')+'Contract'+(job?.progress?' · '+esc(job.progress):'')+deadline+'</small><div>'+
   (job?esc([job.title,job.goal].filter(Boolean).join(' · ')):data.fresh?'No tracked contract':'Waiting for telemetry')+'</div></div>'+
   (job?.goal?btn('Save as task',"AtlasPlan.edit('capture')"):'')+'</div>')
  update($('#pNav318'),btn('Tasks · '+tasks.filter(i=>i.state==='Done').length+' / '+tasks.length,"AtlasPlan.select('tasks')",tab==='tasks'?'on':'')+
    btn('Monitors · '+watches.length,"AtlasPlan.select('monitors')",tab==='monitors'?'on':'')+
    '<small>'+(tab==='tasks'?'Minutes from now · session only':'One shot · tests current readings immediately')+'</small>')
  form()
  const items=tab==='tasks'?[...tasks.filter(i=>i.state==='Open'),...tasks.filter(i=>i.state==='Done')]:watches
  update($('#pRows318'),items.map(i=>row(i,first,data.fresh,data.fields)).join('')||
   '<p>'+(tab==='tasks'?'Add a task, save a tracked objective or ask Atlas to draft a plan.':'Choose a reading or an event. Monitors never operate the ship.')+'</p>')
  update($('#pFoot318'),'<small>Assistance · '+esc(data.mode)+(data.mode==='Off'?' · Enable in Control Center → Atlas':data.paused?' · Paused '+time(data.paused):'')+'</small>'+
    (data.mode==='Off'?'':btn(data.paused?'Resume alerts':'Pause alerts 10m','AtlasPlan.pause()'))+btn('Activity','Atlas317.activity()'))
 }
 async function poll(change=null){
  const root=allowed()
  if(!root||busy)return
  clearTimeout(timer)
  const id=++ticket
  busy=!!change
  try{
   const next=await request25('copilot',change?{op:'plan',version:data.version,...change}:{op:'plan'})
   if(id!==ticket||allowed()!==root)return
   const initial=!data
   const conflict=!change&&editing&&data?.version!==next.version
   if(conflict)say('Plan changed. Reopen the task to edit it.')
   data=next
   if(initial&&!data.draft.length&&(data.summary.hits||data.items.length&&data.items.every(i=>i.kind!=='task')))tab='monitors'
   if(change||conflict||editing&&!data.items.some(i=>i.id===editing&&i.state==='Open')){
    editing=null;$('#pForm318').innerHTML=''
   }
   paint()
  }catch{
   if(id===ticket&&allowed()===root){
    if(change)say('Plan changed or limit reached. Check telemetry and try again.')
    else{
     $('#pStatus318').textContent='Connection lost. Retrying…'
     $('#pStatus318')._last=null
     $('#pRows318').textContent=''
     $('#pRows318')._last=null
    }
   }
  }finally{
   if(id===ticket){
    busy=false
    if(allowed()===root)timer=setTimeout(()=>poll(),change?150:1000)
   }
  }
 }
 function edit(action,id){
  if(!data||busy)return
  if(action==='rename'){editing=id;$('#pForm318').innerHTML='';form();$('#pLabel318').focus();return}
  if(action==='remove'&&!confirm('Remove this plan item?'))return
  poll(id===undefined?{action}:{action,id})
 }
 function add(){
  if(!data||busy)return
  let item
  if(tab==='tasks'){
   const label=$('#pLabel318').value.trim(),input=$('#pTime318')
   if(!label||!input.checkValidity())return say('Enter a task and optionally 1–1440 whole minutes.')
   item={kind:'task',label,minutes:input.value?input.valueAsNumber:0}
   if(editing&&!input.dataset.changed)delete item.minutes
  }else{
   if(!data.fresh)return say('Wait for fresh telemetry to start monitoring.')
   const field=$('#pSignal318').value,input=$('#pValue318')
   if(!data.fields[field])item={kind:'event',event:field}
   else{
    if(!input.value||!input.checkValidity())return say('Enter 0 to '+input.max+' '+data.fields[field][1])
    item={kind:'level',field,direction:$('#pDir318').value,value:input.valueAsNumber}
   }
  }
  poll(editing?{action:'edit',id:editing,item}:{action:'add',item})
 }
 async function pause(){
  try{await request25('copilot',{op:'activity',action:data.paused?'resume':'pause'});poll()}
  catch{say('Unable to update assistance.')}
 }
 return {open,select,edit,add,pause,row}
})()
