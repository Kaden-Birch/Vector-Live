// Local Control Center only. Keep device discovery off the everyday settings page.
const AtlasSettings=(()=>{
 'use strict'
 const sections={overview:5,audio:13,alerts:16,memory:17}
 const start=()=>sections[location.hash.split('!atlas-')[1]]
 const styles=['Professional','Military','Casual','Minimal']
 const modes=['Off','Display','Display and voice']
 const cp=body=>call('copilot',body)
 const set=(key,value)=>cp({op:'set',key,value})
 const pref=(key,value)=>call('combat',{key,value})
 const check=(key,label,on)=>'<label class=check><input type=checkbox id="'+key+'" '+(on?'checked':'')+'>'+label+'</label>'
 const speech=(c,o)=>c.speak&&o.style!=='Silent'
 const range=(key,label,value,min,max,unit='')=>'<label><span class=atlasRange>'+label+'<output id="'+key+'Out">'+value+unit+'</output></span><input type=range id="'+key+'" min="'+min+'" max="'+max+'" value="'+value+'"></label>'
 function wireRange(key,unit=''){
  const el=$('#'+key)
  el.oninput=()=>$('#'+key+'Out').textContent=el.value+unit
  el.onchange=()=>set(key,+el.value)
 }
 function overview(c,o){
  page.innerHTML=`<div class=atlasPanel>
   <article class=launch><div class=atlasRow><div><h2 id=atlasStatus></h2><span id=keyStatus></span></div>
    <button id=toggleAtlas></button></div><p id=keyNote role=status></p>
    <details id=credentials class=atlasDetail ${c.available?'':'open'}><summary>OpenAI API key</summary>
     <label>New key<input id=secret type=password maxlength=1024 autocomplete=new-password autocapitalize=off spellcheck=false placeholder="Paste API key"></label>
     <section><button id=saveKey class=primary>Save & enable</button><button id=sessionKey>Use this session</button></section>
     <p>Saved keys are encrypted for this Windows account. A session key leaves the saved key intact. Changing keys stops open mic and clears session plans and queued instructions.</p>
     <section><button id=storeKey>Save without enabling</button><button id=removeKey>Remove key</button></section>
     <p>OpenAI receives submitted audio, questions, recent conversation, saved notes and selected telemetry. Usage charges apply.</p>
    </details>
   </article>
   <div class=atlasBasics><article><div class=atlasRow><h2>Speech</h2>${check('speakAtlas','Speak aloud',speech(c,o))}</div>
    <div id=voiceControls>
     <div class=atlasChoice><label>Voice<select id=voice317><option>Windows speech</option><option>Lessac</option><option>Marin · OpenAI</option><option>Cedar · OpenAI</option></select></label><button id=say314>Test voice</button></div>
     ${range('volume','Volume',c.volume,0,100,'%')}
     <p id=voiceInfo317></p>
    </div><p id=captions>Answers appear on screen. Spoken alerts are muted.</p>
   </article>
   <article><h2>Conversation</h2><div>
    <label>Answer style${select('style',styles,o.style)}</label>
    <label>Proactive assistance${select('assistance',modes,o.assistance)}</label>
   </div><p>Assistance covers objectives, deadlines and monitors in Plan. Flight callouts are under Alerts.</p></article></div>
  </div>`
  const input=$('#secret'),note=$('#keyNote')
  let changing=false
  async function credential(action){
   if(changing)return
   if(action==='remove'&&!confirm('Remove the saved and active key and clear the plan and queue? This does not revoke the key at OpenAI.'))return
   if(action!=='remove'&&(d.copilot.jobs.length||d.copilot.plan?.count)&&!confirm('Changing keys clears the current plan and queue. Continue?'))return
   const value=action==='remove'?'':input.value.trim()
   input.value=''
   changing=true
   try{
    const r=await call('atlas-key',{action,value})
    if(r.ok&&input.isConnected)$('#credentials').open=action==='remove'
    const errors={busy:'Finish the current Atlas request first.',format:'Check your API key and try again.',storage:'Could not update Windows key storage. Try session use.',preference:'Key changed. Could not save the speech preference.'}
    note.textContent=r.ok?(action==='store'?'Key saved. OpenAI off.':action==='remove'?'Key cleared. Atlas disabled.':'OpenAI enabled. Key not yet verified by OpenAI.'):(errors[r.error]||'Unable to change key.')
   }finally{changing=false}
  }
  bind('storeKey',()=>credential('store'));bind('saveKey',()=>credential('save'));bind('sessionKey',()=>credential('session'));bind('removeKey',()=>credential('remove'))
  bind('toggleAtlas',async()=>{
   const enabled=d.copilot.atlasEnabled
   if(enabled&&!confirm('Disable Atlas and clear the session plan and pending requests?'))return
   await set('provider',enabled?'off':'openai')
   toast(enabled?'Atlas disabled':'Atlas enabled')
  })
  $('#speakAtlas').onchange=e=>set('speak',e.target.checked)
  $('#style').onchange=e=>pref('style',styles[+e.target.value])
  $('#assistance').onchange=e=>pref('assistance',modes[+e.target.value])
  wireRange('volume','%')
  $('#voice317').onchange=async e=>{
   const i=e.target.selectedIndex
   try{await set(i<2?'neural':'cloudVoice',i<2?i===1:i===2?'marin':'cedar');toast('Voice saved')}
   catch{toast('Voice unavailable. Check installation and restart Vector.')}
  }
  bind('say314',()=>cp({op:'speak'}))
 }
 function audio(c,o){
  audio314()
  page.insertAdjacentHTML('afterbegin',`<article class=atlasPanel><h2>Talk to Atlas</h2>
    <div class=atlasRow><div>Hold to talk · <b id=binding318></b><p id=pttStatus></p></div>
     <section><button id=key318>Change key</button><button id=hotas318>Bind HOTAS</button></section></div>
    <details class=atlasDetail><summary>Open mic and wake word</summary>
     ${check('wake318','Listen for “Atlas”',c.wake&&!c.wakeTest)}
     <p id=wakeState></p><button id=wakeTest318>Test wake word</button>
     <label>Wake confidence (%)<input id=confidence318 type=number min=50 max=99 value="${o.confidence}"></label>
     <p>Wake detection runs locally. Lower values can cause false activations. Turn off open mic before changing confidence.</p>
    </details></article>`)
  const keyButton=$('#key318')
  keyButton.onclick=()=>{
   keyButton.textContent='Press a key · Esc cancels'
   keyButton.focus()
   keyButton.onkeydown=async e=>{
    e.preventDefault()
    if(e.repeat)return
    if(e.key==='Escape')return keyButton.blur()
    if(!/^(Key[A-Z]|Digit[0-9]|F([1-9]|1[0-2]))$/.test(e.code))return toast('Choose A–Z, 0–9 or F1–F12')
    const label=e.code.replace(/^(Key|Digit)/,'')
    keyButton.blur()
    await pref('bind',{key:label.length>1?111+Number(label.slice(1)):label.charCodeAt(0),label})
    toast('Hold '+label+' to speak')
   }
   keyButton.onblur=()=>{keyButton.onkeydown=null;keyButton.textContent='Change key'}
  }
  bind('hotas318',()=>cp({op:'capture',on:!d.copilot.capture}))
  $('#wake318').onchange=async e=>{
   const on=e.target.checked
   if(on&&!confirm('Listen locally for “Atlas” now and on future launches? Audio after the beep is sent to OpenAI. False activations may capture nearby speech and incur charges.')){e.target.checked=false;return}
   await set('wake',on)
  }
  bind('wakeTest318',()=>cp({op:'wakeTest',on:!d.copilot.wakeTest}))
  number('confidence318',o.confidence,v=>pref('confidence',v))
 }
 function outputs(card,group,outputs){
  const c=d.copilot
  card.insertAdjacentHTML('afterend',`<article class=atlasPanel><h2>Playback</h2>
   ${range('rate','Voice speed',c.rate,-5,5)}
   <details><summary>Output devices and Windows voice</summary>
   ${group('neuralDevice','OpenAI and Lessac',outputs.neural)}
   ${group('speaker','Windows speech',outputs.windows)}
   ${c.names.length?'<label>Windows voice'+select('windows318',c.names,c.names[c.voice])+'</label>':''}
   <p>Urgent alerts use local audio. Windows speech can use a different device from OpenAI.</p></details></article>`)
  wireRange('rate')
  if($('#windows318'))$('#windows318').onchange=e=>set('voice',+e.target.value)
  for(const [key,names] of [['speaker',outputs.windows],['neuralDevice',outputs.neural]]){
   const node=$('#'+key)
   if(node.options.length>names.length+1)node.options[names.length+1].disabled=true
   node.onchange=()=>set(key,names[+node.value-1]||'')
  }
 }
 function number(id,initial,save){
  const el=$('#'+id)
  el.onchange=async()=>{
   if(!el.value||!el.checkValidity()){el.value=initial;return toast('Enter a value from '+el.min+' to '+el.max)}
   const value=el.valueAsNumber
   try{await save(value);initial=value}catch{el.value=initial;toast('Could not save that value')}
  }
 }
 function alerts(c,o){
  const groups={combat:'Combat',landing:'Landing',altitude:'Altitude',systems:'Systems'}
  const options={suitVoice:'Suit health, food and water',missionVoice:'Contract changes',adaptive:'Space out altitude calls during fast descents'}
  const tags={prediction:'Estimates',g:'High G',down:'Shields down',shield:'Shields low',hull:'Hull damage',fuel:'Fuel',oxygen:'Oxygen',qt:'Quantum arrival',missile:'Missile',eng:'Engines',land:'Touchdown','GEAR UP':'Gear up','SINK RATE':'Sink rate'}
  for(const h of [10,20,30,40,50,100,200,500])tags[h]=h+' m'
  const fields=[['g','High G',1,25],['shield','Shields (%)',1,100],['low','Fuel and oxygen (%)',1,100],['limit','Soft landing (m/s)',0,10]]
  page.innerHTML=`<div class=atlasPanel>
    <article><h2>Spoken callouts</h2><p id=alertStatus></p>
     <div class=atlasOptions>${Object.entries(groups).map(([k,v])=>check('group'+k,v,c.groups[k])).join('')}</div>
     <div class=atlasDetail>${Object.entries(options).map(([k,v])=>check('alert'+k,v,o[k])).join('')}</div>
     <p>Suit and contract calls require Systems. Altitude uses radar height during descent.</p>
    </article>
    <article><details><summary>Warning thresholds</summary><div class=grid>
     ${fields.map(([k,v,min,max])=>'<label>'+v+'<input type=number id="limit'+k+'" min="'+min+'" max="'+max+'" step="'+(k==='limit'?0.5:1)+'" value="'+(k==='limit'?(c.autoLimit?0:c.limit):o[k])+'"></label>').join('')}
     </div><p>Use 0 for an automatic landing limit based on ship size.</p></details>
     <details class=atlasDetail><summary>Individual callouts</summary><p>Clear a box to mute a call even when its category is on. Muting can also suppress matching advisories.</p>
      <div class=atlasOptions>${Object.entries(tags).map(([k,v],i)=>check('tag'+i,v,!o.muted.includes(k))).join('')}</div>
     </details></article></div>`
  for(const k of Object.keys(groups))$('#group'+k).onchange=e=>set(k,e.target.checked)
  for(const k of Object.keys(options))$('#alert'+k).onchange=e=>pref(k,e.target.checked)
  for(const [k] of fields)number('limit'+k,+$('#limit'+k).value,v=>k==='limit'?set(k,v):pref(k,v))
  const keys=Object.keys(tags)
  const boxes=keys.map((_,i)=>$('#tag'+i))
  for(const box of boxes)box.onchange=async()=>{
   boxes.forEach(el=>el.disabled=true)
   try{await pref('muted',d.combat.options.muted.filter(k=>!keys.includes(k)).concat(keys.filter((_,i)=>!boxes[i].checked)))}
   catch{box.checked=!box.checked;toast('Could not save callout')}
   finally{boxes.forEach(el=>el.disabled=false)}
  }
 }
 function memory(){
  page.innerHTML=`<div class=atlasPanel><article><div class=atlasRow><h2>Saved notes</h2><button id=notes318>Show notes</button></div>
   <p id=memoryStats></p><div id=noteList318 hidden></div>
   <details class=atlasDetail><summary>Clear Atlas memory</summary>
   <p>Removes notes, conversation, answer history, pins and the session plan for this profile. Queue entries and the API key are kept.</p>
   <button id=clear318>Clear memory…</button></details></article>
   <article><h2>Queued instructions</h2><div id=jobs318></div></article>
   <article><h2>Sharing</h2><p>Shared Atlas can expose your conversation and use the PC microphone. Manage access with the LAN display.</p><button id=lan318>LAN display settings</button></article><div id=share318 hidden></div></div>`
  const list=$('#noteList318')
  bind('notes318',async()=>{
   if(list.hidden)list.innerHTML=(await cp({op:'notes'})).map(n=>'<p>'+esc(n)+'</p>').join('')||'No saved notes.'
   else list.replaceChildren()
   list.hidden=!list.hidden
   if(list.isConnected)$('#notes318').textContent=list.hidden?'Show notes':'Hide notes'
  })
  bind('clear318',async()=>{
   if(!confirm('Erase notes, conversation, pins and the session plan? Queued instructions remain active.'))return
   await cp({op:'forget'})
   if(list.isConnected){memory();toast('Atlas memory cleared')}
  })
  bind('lan318',async()=>{
   const button=$('#lan318'),target=$('#share318')
   target.hidden=!target.hidden
   button.textContent=target.hidden?'LAN display settings':'Hide LAN settings'
   if(!target.hidden)await network('status',target)
  })
 }
 function sync(c,o){
  if($('#atlasStatus')){
   const k=c.credential,enabled=c.atlasEnabled
   $('#atlasStatus').textContent=enabled?'Atlas enabled':'Atlas off'
   $('#keyStatus').textContent=({none:'Add an OpenAI key to get started',unreadable:'Saved key unavailable',saved:'Key saved for this Windows account',session:'Session key active',environment:'Environment key active'})[k.source]
   $('#storeKey').disabled=$('#saveKey').disabled=!k.canSave
   $('#removeKey').hidden=!k.stored&&!c.available
   const toggle=$('#toggleAtlas')
   toggle.hidden=!c.available
   toggle.disabled=c.busy||c.recordingMic
   toggle.textContent=enabled?'Disable Atlas':'Enable Atlas'
   toggle.className=enabled?'':'primary'
   const on=speech(c,o)
   $('#voiceControls').hidden=!on
   $('#captions').hidden=on
   $('#speakAtlas').checked=on
   const choice=$('#voice317')
   choice.disabled=c.recordingMic||c.busy
   choice.options[1].textContent=c.neuralName||'Lessac'
   choice.options[1].disabled=!c.ready
   for(const option of [choice.options[2],choice.options[3]])option.disabled=!enabled
   if(document.activeElement!==choice)choice.selectedIndex=c.cloudVoice==='marin'?2:c.cloudVoice==='cedar'?3:c.ready&&c.neural?1:0
   $('#voiceInfo317').textContent=c.voiceNotice||(c.cloudVoice?'OpenAI speech and voice tests incur charges.':'Local speech. Cedar and Marin require enabled Atlas and incur charges.')
   $('#say314').disabled=c.busy||c.recordingMic||c.speaking||!!(c.cloudVoice&&!enabled)
   $('#assistance').disabled=!enabled
   $('#style').disabled=o.style==='Silent'
   $('#captions').textContent=o.style==='Silent'?'Captions only. Turn on Speak aloud to leave Silent mode.':'Answers appear on screen. Spoken alerts are muted.'
  }
  if($('#binding318')){
   $('#binding318').textContent=o.bind.label
   $('#pttStatus').textContent=c.ptt||'Hold the assigned key or button while speaking.'
   $('#key318').disabled=c.capture||c.busy||c.recordingMic
   $('#hotas318').disabled=c.busy||c.recordingMic
   $('#hotas318').textContent=c.capture?'Cancel capture':'Bind HOTAS'
   const testing=c.wakeTest>0,open=c.wake&&!testing
   $('#wake318').checked=open
   $('#wake318').disabled=!c.atlasEnabled||testing||c.busy||c.recordingMic||!!c.input.test
   $('#confidence318').disabled=testing||open
   $('#wakeTest318').disabled=!c.atlasEnabled||open||c.busy||c.recordingMic||!!c.input.test
   $('#wakeTest318').textContent=testing?'Stop test':'Test wake word'
   $('#wakeState').textContent=c.wakeError||c.input.error||(!c.atlasEnabled?'Enable Atlas first.':testing?'Say “Atlas” · '+c.wakeTest+' s':open?(c.awake?'Say “Atlas”, wait for the beep, then speak.':'Loading…'):c.wakeResult||'Push to talk only')
  }
  if($('#alertStatus'))$('#alertStatus').textContent=speech(c,o)?'Choose which groups can interrupt you.':'Turn on Speak aloud in Overview to hear callouts.'
  if($('#jobs318')){
   $('#memoryStats').textContent=c.notes+' saved · '+c.requests+' planner requests · '+c.tokens+' text tokens'
   $('#clear318').disabled=c.busy||c.recordingMic
   const node=$('#jobs318'),key=JSON.stringify(c.jobs)
   if(node.dataset.jobs===key)return
   node.dataset.jobs=key
   node.innerHTML=c.jobs.map(j=>'<div class=atlasRow><div>'+esc(j.message||j.task)+'<p>'+esc(j.label)+'</p></div><button>Cancel</button></div>').join('')||'<p>No queued instructions.</p>'
   node.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>cp({op:'remove',id:c.jobs[i].id}))
  }
 }
 function show(i){
  const c=d.copilot,o=d.combat.options
  if(i===5)overview(c,o)
  if(i===13)audio(c,o)
  if(i===16)alerts(c,o)
  if(i===17)memory()
 }
 function leave(){
  if(d.copilot.capture)cp({op:'capture',on:false})
  if(d.copilot.wakeTest)cp({op:'wakeTest',on:false})
  if(d.copilot.input.test)cp({op:'meter',on:false})
 }
 return {start,show,sync,leave,outputs}
})()
