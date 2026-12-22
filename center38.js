'use strict'
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],key=location.hash.slice(1).split('!')[0],page=$('#page'),replay=location.hash.includes('!replay')
const esc=s=>String(s??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const menu=['Launch','Dashboard','Ship profile','Haptics','Flight analysis','Atlas','Hardware','Telemetry','LAN display','System','Connection','Capabilities','Fleet comparison']
const title=['Space','Atmosphere','Landing','Quantum','Alerts','Landed','Vehicle status','Controls','Systems','Pilot','Weapons','Environment','Drive','Hover','Mission','Braking','Flight computer','Defence','Custom A','Custom B','Custom C','Approach','Stop profile','Fuel range','Trends','Atlas']
const contexts=['Space','Atmosphere','Landing','Quantum','Combat','Landed','Ground','Grav-lev'],defaults=[[6,16,7],[16,1,7],[16,2,7],[14,3,8],[6,17,10],[8,5,7],[11,12,7],[6,13,11]]
let launch39={},lastHost39=0
let d,tab=-1,id,stamp=0,timer,trace=[],metric='vehicle.state.flight.instruments.speed',raw={},history=[],session=''
const select=(id,items,current)=>'<select id="'+id+'">'+items.map((t,i)=>'<option value="'+i+'" '+(t===current?'selected':'')+'>'+esc(t)+'</option>').join('')+'</select>'
const buttons=(...items)=>'<section>'+items.map(t=>'<button data-edit="'+esc(t)+'">'+esc(t)+'　↗</button>').join('')+'</section>'
const stat=(k,v)=>'<div><small>'+k+'</small><dd>'+esc(v)+'</dd></div>',n=(x,u='',a=1)=>Number.isFinite(x)?x.toFixed(a)+u:'—'
function toast(t){$('#notice').textContent=t;clearTimeout(timer);timer=setTimeout(()=>$('#notice').textContent='',3200)}
async function call(route,data){
 const r=await fetch('/'+route,{headers:{'X-Vector':key,'X-Editor':'1','Content-Type':'application/json'},...(data?{method:'POST',body:JSON.stringify(data)}:{})})
 if(!r.ok)throw Error('Request failed · '+r.status)
 return r.json()
}
window.onunhandledrejection=e=>toast(e.reason.message)
function editor(name){
 $('#caption').textContent=name
 const f=document.createElement('iframe')
 f.title=name
 f.onload=()=>{let tries=0;const tm=setInterval(()=>{if(!f.isConnected||++tries>50){clearInterval(tm);return}if(f.contentWindow.editor38?.(name))clearInterval(tm)},150)}
 f.src='/#'+key+(replay?'!replay':'')+'!editing'
 $('#embed').replaceChildren(f);$('dialog').showModal()
}
$('#close').onclick=()=>$('dialog').close()
$('dialog').onclose=()=>$('#embed').replaceChildren()
page.onclick=e=>{if(e.target.dataset.edit)editor(e.target.dataset.edit)}
const sections312=[['Launch',replay?[0,10,8]:[0,10,8,14]],['Dashboard',[1,2]],['Flight',[4,12]],['Haptics',[3]],['Atlas',[5]],['Hardware',[6,13]],['Telemetry',[11,7]],['System',[9,15]]]
const labels312={0:'Displays',1:'Studio',4:'Planning & history',7:'Raw fields',10:'Game connection',11:'Active signals',6:'Devices',13:'Atlas audio',14:'Setup guide',9:'Overview',15:'Updates'}
$('nav').innerHTML=sections312.map(([s])=>'<button>'+s+'</button>').join('')
all('nav button').forEach((b,i)=>b.onclick=()=>go(sections312[i][1][0]))
function graph(rows,color='#6ceac9',fixed=false){
 const data=rows.filter(Number.isFinite)
 if(data.length<2)return '<p>Waiting for samples…</p>'
 let lo=fixed?0:Math.min(...data),hi=fixed?1:Math.max(...data),pen=false,line=''
 rows.forEach((v,i)=>{if(!Number.isFinite(v)){pen=false;return}line+=(pen?' L':' M')+(i*560/(rows.length-1)).toFixed(1)+' '+(hi===lo?64:122-116*(v-lo)/(hi-lo)).toFixed(1);pen=true})
 return '<svg viewBox="0 0 560 130"><path stroke="#274657" d="M0 6H560M0 64H560M0 122H560M140 6V122M280 6V122M420 6V122"/><path fill="none" stroke="'+color+'" stroke-width="2.5" d="'+line+'"/></svg><small>Min '+n(lo,'',2)+'　 /　 Max '+n(hi,'',2)+'</small>'
}
function bind(k,f){$('#'+k).onclick=f}
function save(delta){if(id!==d.profile.id)return toast('Ship changed. Reopen this page.');return call('profile',{id,delta}).then(()=>toast('Saved to '+id))}
function go(i){
 if(!d)return
 if(tab===1&&window.unsaved311?.()&&!confirm('Discard unapplied changes to this dashboard?'))return
 window.unsaved311=null;window.studioPreview311=null
 tab=i;id=d.profile.id;const p=d.profile.prefs,o=d.combat.options
 const group=sections312.findIndex(([,ids])=>ids.includes(i)),[heading,ids]=sections312[group]
 $('h1').textContent=heading;all('nav button').forEach((b,j)=>b.classList.toggle('active',group===j))
 $('#sub312').innerHTML=ids.length===1?'':ids.map(j=>'<button class="'+(i===j?'active':'')+'">'+(labels312[j]||menu[j])+'</button>').join('')
 all('#sub312 button').forEach((b,j)=>b.onclick=()=>go(ids[j]));scrollTo(0,0)
 page.innerHTML=''

 if(i===0){
  launcherPanel()
  if(!replay&&launch39.setup==='later')page.insertAdjacentHTML('afterbegin','<section><button id=resume315>Resume setup</button><small>Configure displays, USB grips and audio</small></section>')
  if($('#resume315'))bind('resume315',()=>go(14))
  $('#launchDeck').insertAdjacentHTML('afterend','<button id=identify314>Identify displays</button>')
  bind('identify314',()=>call('launcher',{op:'identify'}))
  if(!replay)desktop314()
  page.insertAdjacentHTML('beforeend','<article><h2>Data source</h2><button id=restart311>Switch to '+(replay?'live game':'offline replay')+'</button><p>Restarts Vector and opens a new Control Center. Close this tab after switching.</p></article>')
  bind('restart311',async()=>{if(confirm('Restart Vector and close the current displays?'))await call('launcher',{op:'restart'})})
 }
 if(i===15)showUpdates(page,call)
 if(i===14)guide315()
 if(i===10)connection()
 if(i===1)studio311(p,o)
 if(i===11)page.innerHTML='<article><h2>Signal sources</h2><p>Reported fields come from the game frame and can include default zeroes. Estimates and learned values are calculated by Vector.</p><table><thead><tr><th>Reading</th><th>Source</th><th>Value or limitation</th></tr></thead><tbody id=caps311></tbody></table></article>'
 if(i===12)fleet311()
 if(i===2){
  const themes=['Auto','RSI','Drake','Anvil','Aegis','Origin','Crusader','ARGO','MISC','Mirai','CNOU','Tumbril','Greycat','Kruger','Esperia','Gatac','Aopoa','Banu']
  page.innerHTML='<article><h2>'+esc(id)+'</h2><p>Settings follow the current vehicle. Default is used outside a vehicle.</p><label>Manufacturer theme'+select('theme',themes,p.theme)+'</label><label>Brightness (%)<input id=brightness type=number min=30 max=100 value="'+p.brightness+'"></label><label>Automatic context switching'+select('auto',['On','Off'],p.auto?'On':'Off')+'</label><button class=primary id=save>Save profile</button>'+buttons('Display','3D model','Effects','Braking & profile','Limits','Detection')+'</article>'
  bind('save',()=>save({theme:themes[+$('#theme').value],auto:!+$('#auto').value,brightness:+$('#brightness').value}))
 }
 if(i===3)haptics(p)
 if(i===4){
  flight()
  const values=launch39.director||{}
  const fields=[['km','Range (km)',400],['cruise','Cruise AGL (m)',10000],['final','Arrival AGL (m)',1000],['up','Climb (°)',30],['down','Descent (°)',30],['braking','Braking (m/s²)',25]]
  page.insertAdjacentHTML('afterbegin','<article><h2>Flight Director defaults</h2><div class=three>'+fields.map(([k,label,value])=>'<label>'+label+'<input type=number step=any id=fd_'+k+' value="'+(values[k]??value)+'"></label>').join('')+'</div><section><button id=saveFD>Save defaults</button></section><p>Open Director on the dashboard for manual guidance. New defaults apply when no route is active.</p></article>')
  bind('saveFD',async()=>{
    const plan=Object.fromEntries(fields.map(([k])=>[k,$('#fd_'+k).valueAsNumber]))
    try{launch39=await call('launcher',{op:'director',plan});toast('Flight Director defaults saved')}catch{toast('Check the values and angles')}
  })
 }
 if(i===5){
  const assistance=['Off','Display','Display and voice']
  const styles=['Professional','Military','Casual','Minimal','Silent']
  page.innerHTML='<article><h2>Atlas copilot</h2><label>Conversation style'+select('style',styles,o.style)+'</label><label>Proactive assistance'+select('assistance',assistance,o.assistance)+'</label><p>Optional MFD alerts for objectives, deadlines and pilot monitors. Manage these under Atlas → Plan on your local display. Existing alarms stay independent.</p><div id=atlas class=three></div>'+buttons('Voice','Suit alerts','Memory & queue')+'</article>'
  page.insertAdjacentHTML('afterbegin',`<article><h2>OpenAI access</h2><b id=keyStatus></b>
  <label>OpenAI API key<input id=secret type=password maxlength=1024 autocomplete=new-password autocapitalize=off spellcheck=false placeholder="Paste a new API key"></label>
  <section><button id=storeKey class=primary>Save key</button><button id=saveKey>Save & enable OpenAI</button><button id=sessionKey>Enable this session</button><button id=removeKey>Remove key</button></section>
  <p id=keyNote role=status></p>
  <p>Atlas requires a key. Save key keeps Atlas off until you enable it. Saving encrypts the key for this Windows account. Session use leaves any saved key unchanged. Removal clears both. Saving or switching keys stops open mic.</p>
  <p>OpenAI usage may incur charges. Atlas sends submitted audio, questions, recent dialogue, saved notes and selected game readings to OpenAI. It may request additional local reports. Push to talk is the default. If you enable open mic in Voice, listening resumes on future launches.</p>
  <section><button id=cloud>Enable Atlas</button><button id=micoff>Disable Atlas</button><b id=ai311></b></section></article>`)
  const input=$('#secret'),note=$('#keyNote')
  let changing=false
  async function credential(action){
   if(changing)return
   if(action==='remove'&&!confirm('Remove the saved and active Atlas key? This does not revoke the key at OpenAI.'))return
   const value=action==='remove'?'':input.value.trim()
   input.value=''
   changing=true
   try{
    const r=await call('atlas-key',{action,value})
    const errors={busy:'Finish the current Atlas request first.',format:'Check your API key and try again.',storage:'Could not update Windows key storage. Try session use.',preference:'Key changed. Could not save the speech preference.'}
    note.textContent=r.ok?(action==='store'?'Key saved. OpenAI off.':action==='remove'?'Key cleared. Atlas disabled.':'OpenAI enabled. Key not yet verified by OpenAI.'):(errors[r.error]||'Unable to change key.')
   }finally{changing=false}
  }
  bind('storeKey',()=>credential('store'));bind('saveKey',()=>credential('save'));bind('sessionKey',()=>credential('session'));bind('removeKey',()=>credential('remove'))
  for(const [button,value] of [['cloud','openai'],['micoff','off']])bind(button,async()=>{await call('copilot',{op:'set',key:'provider',value});note.textContent='Atlas setting updated.'})
  $('#assistance').onchange=async()=>{await call('combat',{key:'assistance',value:assistance[+$('#assistance').value]});toast('Atlas assistance saved')}
  $('#style').onchange=async()=>{await call('combat',{key:'style',value:styles[+$('#style').value]});toast('Atlas preference saved')}
 }
 if(i===13)audio314()
 if(i===6)page.innerHTML='<article><h2>Touch input</h2><div id=devices class=three></div>'+buttons('Touch report')+'</article><article><h2>Device status</h2><div id=connected class=grid></div><section><button id=goMotors>Haptics</button><button id=goVoice>Atlas audio</button></section></article>'
 if(i===6){bind('goMotors',()=>go(3));bind('goVoice',()=>go(13))}

 if(i===7){
  page.innerHTML='<article><input id=filter placeholder="Filter telemetry fields" style="width:100%"><h2 id=metric></h2><div id=graph></div><p>Choose a numeric row to graph its recent readings.</p><table></table></article>'
  trace=[];$('#filter').oninput=rows
 }
 if(i===8)network()
 if(i===9){
  page.innerHTML='<article><h2>Configuration</h2><p>Back up the live settings on this PC. To restore settings, close Vector and run Vector Configuration from Start or Configuration.cmd in the portable folder. This backup excludes credentials and recordings.</p><button id=backup>Export backup</button><p id=saved></p></article><article><h2>Vector Live　__VECTOR_VERSION__</h2><p>Private preview · Exit from the tray before installing another version. See TROUBLESHOOTING.md in the program folder.</p></article>'
  page.insertAdjacentHTML('afterbegin','<article><h2>Service status</h2><div class=three id=runtime312></div><details id=details312><summary>Recent service events</summary><p id=logInfo312></p><table><tbody id=events312></tbody></table></details></article>')
  page.insertAdjacentHTML('afterbegin','<article><h2>Host performance</h2><div id=perf314 class=four311></div><p>CPU and memory cover the host process only. Frame rate measures incoming game data over three seconds.</p><button id=export314>Download diagnostic report</button><p>Service events, timing and device status only. No credentials, device names, game data or conversation text.</p></article>')
  bind('export314',support314)
  pollServices312()
  page.insertAdjacentHTML('beforeend','<button id=quit39>Exit Vector Live</button>');bind('quit39',async()=>{if(confirm('Stop Vector and all displays?'))await call('launcher',{op:'exit'})})
  bind('backup',async()=>{$('#saved').textContent='Saved to Backups / '+await call('center',{op:'backup'})})
 }
 update()
}
function haptics(p){
 const c=structuredClone(p.cfg),seen=d.channels||[],keys=Object.keys(c.fx).filter(k=>!['Angular','Linear','Recoil','Shaker'].includes(k)||seen.includes(k)).sort()
 page.innerHTML='<div class=grid><article><h2>Response curve</h2><div id=curve></div><div id=sliders></div></article><article><h2>Live output</h2><div id=meters></div><p id=active></p><div id=motorGraph></div><p>Bars show the computed mix. Sent values show the commanded motor levels. Some throttle grips share a motor channel.</p></article></div><article><h2>Individual effects</h2>'+select('fx',keys,'Load')+'<div class=three id=gains></div><button class=primary id=save>Save ship tuning</button>'+(seen.includes('Recoil')?buttons('Weapons'):'')+'</article>'
 grips39()
 function slider(el,obj,k,label,min,max,step=1){
  const l=document.createElement('label')
  l.innerHTML='<span>'+label+'　<output>'+obj[k]+'</output></span><input type=range min="'+min+'" max="'+max+'" value="'+obj[k]+'">'
  l.lastChild.step=step;l.lastChild.value=obj[k];l.lastChild.oninput=()=>{obj[k]=+l.lastChild.value;l.querySelector('output').textContent=obj[k];draw()}
  el.append(l)
 }
 function draw(){$('#curve').innerHTML=graph(Array.from({length:101},(_,i)=>(i/100)**(c.curve/100)*c.master/100),'#76f4d0',true)+'<p>Input strength → output before channel gains</p>'}
 for(const a of [['curve','Response exponent × 100',50,200],['master','Master %',0,100],['attack','Attack %',0,40],['sustain','Sustain %',0,40],['decay','Decay exponent × 100',50,200]])slider($('#sliders'),c,...a)
 const feels=['Auto','Light fighter','Heavy fighter','Industrial','Snub','Freighter','Capital']
 $('#meters').parentNode.insertAdjacentHTML('beforeend','<details><summary>Motor limits & tests</summary><div id=limits312></div><p>Tests use saved limits up to 35%.</p><section id=tests312></section></details>')
 ;['Stick','Left throttle','Right throttle'].forEach((name,i)=>{
  slider($('#limits312'),c,['stick','left','right'][i],name+' %',0,100)
  const b=document.createElement('button');b.textContent='Test '+name;b.onclick=()=>call('motors',{op:'test',i});$('#tests312').append(b)
 })
 slider($('#sliders'),c,'duck','Ducking %',0,100)
 $('#sliders').insertAdjacentHTML('beforeend','<label>Airframe'+select('feel',feels,feels[c.feel])+'</label><section><label class=check><input type=checkbox id=space>Space effects</label><label class=check><input type=checkbox id=spaceG>G in space</label></section>')
 $('#feel').onchange=e=>c.feel=+e.target.value
 for(let k of ['space','spaceG']){$('#'+k).checked=c[k];$('#'+k).onchange=e=>{c[k]=e.target.checked;$('#spaceG').disabled=!c.space}}
 $('#spaceG').disabled=!c.space
 function gains(){
  const k=keys[+$('#fx').value],el=$('#gains'),v=c.fx[k]
  el.replaceChildren()
  ;['Stick %','Throttle %','Duration / response (ms)'].forEach((t,i)=>slider(el,v,i,t,i===2?20:0,i===2?3000:100))
  const range={Load:['g',10],Accel:['g',10],Brake:['g',10],Shaker:['',1],Buffet:['kPa',50],Recoil:['',1],Impact:['%',20],Damage:['%',20],Touchdown:['m/s',10],Skim:['m/s',40]}[k]
  if(range)slider(el,v,3,'Onset '+range[0],0,range[1],range[1]===1?.01:.1)
  if(k==='Load')slider(el,c,'fullG','Full strength (g)',2,20,.1)
 }
 $('#fx').onchange=gains;gains();draw();bind('save',()=>c.fullG<=c.fx.Load[3]?toast('Full G must exceed onset'):save({cfg:c}))
 if(replay){const b=document.createElement('button');b.textContent='Test saved effect';b.onclick=()=>{if(confirm('Activate real motors at saved intensity, up to 100%?'))call('motors',{op:'preview',id,effect:keys[+$('#fx').value]})};$('#save').after(b)}
}
function launcherPanel(target=page){
 const h=launch39,list=h.screens||[],names=list.map(s=>s.name)
 const choices=list.map((s,i)=>(i+1)+' · '+s.name+'　'+Math.round(s.width*s.scale)+' × '+Math.round(s.height*s.scale)+(s.primary?' · Primary':''))
 const first=choices[names.indexOf(h.selected?.[0])]||choices[0]
 target.insertAdjacentHTML('afterbegin',`<article class=launch><small>Windows　/　Isolated touch</small><h2>Flight deck</h2>
 <div class=grid><label>Primary dashboard${select('monitor',choices,first)}</label><label>Second dashboard${select('secondary',['Off',...choices],choices[names.indexOf(h.selected?.[1])]||'Off')}</label></div>
 <section><button class=primary id=launchDeck ${list.length?'':'disabled'}>Launch dashboard　→</button><button id=stopDeck>Stop dashboard</button><button id=restoreDisplays aria-pressed="${!!h.restoreDisplays}">Reopen displays · ${h.restoreDisplays?"On":"Off"}</button><b id=hoststate></b></section>
 <section>${!h.stored&&!replay?'<button id=connectPage>Set telemetry secret</button>':''}
 ${h.url?'<a target=_blank rel=noopener href="'+esc(h.url)+'">Open browser deck ↗</a>':''}
 ${replay?'<button data-edit="Replay scene">Replay scene</button>':''}</section></article>`)
 if($('#connectPage'))bind('connectPage',()=>go(10))
 bind('launchDeck',async()=>{
  const a=+$('#monitor').value,b=+$('#secondary').value-1
  if(a===b)return toast('Choose two different screens')
  launch39=await call('launcher',{op:'launch',screens:b<0?[names[a]]:[names[a],names[b]]});lastHost39=0;toast('Opening flight deck')
 })
 bind('restoreDisplays',async()=>{
  const enabled=!launch39.restoreDisplays
  try{
   launch39=await call('launcher',{op:'startup',enabled})
   $('#restoreDisplays').textContent='Reopen displays · '+(enabled?'On':'Off')
   $('#restoreDisplays').setAttribute('aria-pressed',String(enabled))
   toast(enabled?'Last launched displays will reopen with Vector':'Manual display launch restored')
  }catch{toast('Launch your dashboard once to save the displays')}
 })
 bind('stopDeck',async()=>{await call('launcher',{op:'stop'});lastHost39=0})
}
function connection(){
 const h=launch39
 if(h.replay){page.innerHTML='<article>Replay uses simulated telemetry. Select Live under Launch to reconnect to the game.</article>';return}
 page.innerHTML=`<article><h2>Star Citizen telemetry</h2><small>Local game service　/　127.0.0.1 · 2942</small>
 <p id=connectionNote>${h.stored?'A secret is saved for this Windows user. Leave blank to keep it.':'Enter the telemetry passphrase configured in Star Citizen.'}</p>
 <label>Game telemetry secret<input type=password maxlength=128 id=gameSecret autocomplete=new-password placeholder="Telemetry passphrase"></label>
 <label class=check><input type=checkbox id=shipCommands ${h.commands?'checked':''}> Allow supported ship commands</label>
 <section><button class=primary id=reconnect>Save and reconnect</button><button id=clearSecret>Forget secret</button><button id=backLaunch>Go to launch</button></section>
 <p>Windows encrypts the saved passphrase for this account. Reconnecting interrupts live telemetry.</p></article>`
 async function change(clear){
  if(clear&&!confirm('Clear your saved telemetry passphrase and disconnect?'))return
  let value=$('#gameSecret').value
  if(!clear&&!value&&!launch39.stored)return toast('Enter the game telemetry passphrase')
  $('#gameSecret').value=''
  try{launch39=await call('launcher',{op:'connection',value,clear,commands:!clear&&$('#shipCommands').checked});connection();toast(clear?'Disconnected':'Saved · reconnecting')}
  catch{toast('Unable to save. Check the passphrase and Windows credential storage.')}
 }
 bind('reconnect',()=>change(false));bind('clearSecret',()=>change(true));bind('backLaunch',()=>go(0))
}
function grips39(target=page){
 const m=d.motors,r=m.remembered||{}
 target.insertAdjacentHTML('afterbegin',`<article><h2>Winwing vibration</h2><section>
 <label class=check><input type=checkbox id=stick39 ${r.stick??m.stick?'checked':''}> Stick</label>
 <label class=check><input type=checkbox id=throttle39 ${r.throttle??m.throttle?'checked':''}> Throttle</label>
 <label class=check><input type=checkbox id=auto39 ${r.auto??true?'checked':''}> Auto-connect</label>
 <button class=primary id=enable39>Apply and remember</button><button id=stop39>Disable vibration</button><button id=scan39>Scan USB</button><b id=gripnote></b></section></article>`)
 async function set(on){
  const stick=on&&$('#stick39').checked,throttle=on&&$('#throttle39').checked
  await call('motors',{op:'remember',stick,throttle,auto:!!(stick||throttle)&&$('#auto39').checked})
  await call('motors',{op:stick||throttle?'enable':'stop',stick,throttle})
  if(!on)$('#stick39').checked=$('#throttle39').checked=false
  toast(stick||throttle?'Selection saved':'Vibration disabled')
 }
 bind('scan39',()=>call('motors',{op:'scan'}))
 bind('enable39',()=>set(true));bind('stop39',()=>set(false))
}
async function network(op='status'){
 const v=await call('center',{op,...(op==='start'?{ip:$('#ip').selectedOptions[0]?.textContent,port:+$('#port').value,controls:$('#commands').checked,atlas:$('#shareAtlas').checked}:{})})
 if(tab!==8)return
 lastHost39=0
 page.innerHTML=`<article><h2>Browser flight deck</h2>
 <p>Use 127.0.0.1 for another tab on this PC. For an iPad, stop the current listener and select the PC address on your private network. Your selection restarts with Vector. Use #aux, #tablet1 or #tablet2 after the trailing slash for independent presets.</p>
 <p class=warn>There is no login. Anyone who can reach this port can view telemetry and use enabled controls. Shared Atlas includes the PC microphone, chat, queue and billable requests. Use a trusted network only.</p>
 ${v.host?'<a target=_blank id=address rel=noopener href="http://'+v.host+'/">http://'+v.host+'/</a><p>'+(v.controls?'Control access':'Read only')+' · Atlas '+(v.atlas?'on':'off')+' · 20 Hz target</p><button id=stop>Stop and change settings</button>':
 '<b>'+esc(v.notice)+'</b><label>Listen on'+select('ip',v.ips,v.ip)+'</label><label>TCP port<input type=number id=port value="'+v.port+'" min=1024 max=65535></label><label class=check><input type=checkbox id=commands '+(v.remote?'checked':'')+'> Allow manual ship controls</label><label class=check><input type=checkbox id=shareAtlas '+(v.atlas?'checked':'')+'> Allow Atlas (requires controls on LAN)</label><button id=start class=primary>Start sharing</button>'}</article>`
 if(!v.host){
  const access=()=>{
   const same=$('#ip').selectedOptions[0]?.textContent===v.ip
   $('#commands').checked=same&&v.remote
   $('#shareAtlas').checked=same&&v.atlas
  }
  $('#ip').onchange=access;access()
  $('#commands').onchange=()=>{if(!$('#commands').checked)$('#shareAtlas').checked=false}
  $('#shareAtlas').onchange=()=>{if($('#shareAtlas').checked)$('#commands').checked=true}
 }
 if(v.host)bind('stop',()=>network('stop'));else bind('start',()=>{
  const target=$('#ip').selectedOptions[0]?.textContent
  if(target!=='127.0.0.1'&&!confirm('Share the live dashboard at '+target+' without a password? Anyone who can reach this address can view it'+($('#commands').checked?' and use enabled controls':'')+($('#shareAtlas').checked?', including Atlas and potentially paid requests':'')+'.'))return
  network('start').catch(()=>toast('Cannot start. Check IP and available port.'))
 })
}
function flight(){
 page.innerHTML='<article><h2>Flight history</h2><section><button id=record></button><button id=list>Refresh list</button><button data-edit="Flight logs">Manage recordings</button></section><div id=flights></div><div id=plots></div></article>'
 bind('record',async()=>{await call('log',{op:'record',enable:!d.copilot.recording});toast('Recorder setting changed')})
 bind('list',listFlights);listFlights()
}
async function listFlights(){
 const flights=await call('log',{op:'list'})
 if(tab!==4)return
 $('#flights').innerHTML=flights.length?select('flight',flights.map(s=>s.name+' · '+new Date(s.start*1000).toLocaleString())):'<p>No recordings yet. Start recording while piloting.</p>'
 if(!flights.length)return
 async function plot(){
  const id=flights[+$('#flight').value].id
  const a=await call('log',{op:'review',id})
  if(tab!==4||!$('#flight')||id!==flights[+$('#flight').value]?.id)return
  $('#plots').innerHTML='<p>'+n(a.duration,' seconds')+' · '+a.stats.landings.map(l=>esc(l.grade)+' '+n(l.rate,' m/s')+' · '+n(l.score,'/100',0)).join(' / ')+'</p><label>Review window ends at <output></output><input id=window type=range min="0" max="'+a.duration+'" value="'+a.duration+'" step="1"></label><div class=grid id=charts></div>'
  function paint(r){
   if(tab!==4||!$('#window')||!$('#flight')||id!==flights[+$('#flight').value]?.id)return
   $('#plots output').textContent=n(r.end,' s')
   const pts=r.points
   let X=0,Y=0,path=[],prev
   for(let p of pts){
    if(!p.qt&&[p.speed,p.vs,p.heading].every(Number.isFinite)){
     if(prev&&p.t-prev.t<1){
      const len=Math.sqrt(Math.max(0,p.speed**2-p.vs**2))*(p.t-prev.t),theta=p.heading*Math.PI/180
      X+=len*Math.sin(theta);Y-=len*Math.cos(theta)
     }
     path.push([X,Y,!!prev&&p.t-prev.t<1]);prev=p
    }else prev=null
   }
   const xs=path.map(p=>p[0]),ys=path.map(p=>p[1]),cx=(Math.min(...xs)+Math.max(...xs))/2,cy=(Math.min(...ys)+Math.max(...ys))/2,k=210/Math.max(1,Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys))
   $('#charts').innerHTML='<div><h2>Estimated ground track · N ↑</h2>'+(path.length<2?'<p>No heading data</p>':'<svg viewBox="0 0 450 240"><path stroke="#24455c" d="M225 0V240M0 120H450"/><path stroke="#72ecd0" stroke-width="3" fill="none" d="'+path.map(([x,y,l])=>(l?'L':'M')+(225+(x-cx)*k)+' '+(120+(y-cy)*k)).join('')+'"/><circle cx="'+(225+(X-cx)*k)+'" cy="'+(120+(Y-cy)*k)+'" r="5" fill="#ffc675"/></svg><small>Up to 60 s · assumes forward flight</small>')+'</div>'+[['speed','Speed · m/s'],['alt','MSL · m'],['radar','Radar · m'],['vs','Vertical · m/s'],['g','Load · g']].map(([key,t])=>'<div><h2>'+t+'</h2>'+graph(pts.map(z=>z[key]))+'</div>').join('')
  }
  paint(a);$('#window').onchange=async e=>paint(await call('log',{op:'review',id,end:+e.target.value}))
 }
 $('#flight').onchange=plot;plot()
}
function rows(){
 if(!$('#filter'))return
 const q=$('#filter').value.toLowerCase()
 $('table').innerHTML=Object.entries(raw).filter(([k])=>k.toLowerCase().includes(q)).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+esc(v)+'</td></tr>').join('')
}
function flatten(obj,prefix=''){
 for(const [k,v] of Object.entries(obj)){
  const name=prefix+k
  if(k==='force_feedback'&&!d.channels?.length)continue
  if(v&&typeof v==='object')flatten(v,name+'.');else raw[name]=v
 }
}
function update(){
 if(tab===14)updateGuide315()
 if(tab===11&&$('#caps311'))capabilities311()
 const m=d.motors,c=d.copilot,f=m.prediction?.flight||{},a=c.landing||{},t=d.touchPanel||{}
 if(session!==d.profile.id){history=[];session=d.profile.id}
 history.push([f.speed,...m.output]);if(history.length>150)history.shift()
 $('#model').textContent=(replay?'Replay':'Vector Live')+'　/　'+d.profile.id
 $('#live').textContent=(d.profile.id!==id?'Ship changed · reopen page　':'')+d.status+'　'+n(d.linkAge,' ms',0)
 if($('#game314'))$('#game314').textContent=launch39.game==null?'Waiting for detection':launch39.game?'Running':'Closed'
 if($('#db314')){
  const mic=c.input
  $('#db314').value=mic.active?mic.db:-90
  $('#micInfo314').textContent=mic.error||(mic.active?mic.name+' · '+mic.db+' dBFS · Peak '+mic.peak+' dBFS · '+mic.rate+' Hz':'Selected input · '+mic.name+' · Channel '+mic.channel)
  $('#meter314').textContent=mic.test?'Stop test · '+mic.test+' s':c.wake?'Open mic active':'Test for 15 s'
  $('#meter314').disabled=!!(c.wake||c.recordingMic||c.busy)
 }
 if($('#voice317')){
  const choice=$('#voice317')
  choice.disabled=!!(c.recordingMic||c.busy)
  choice.options[1].textContent=c.neuralName||'Local neural voice'
  choice.options[1].disabled=!c.ready
  for(const option of [choice.options[2],choice.options[3]])option.disabled=!c.atlasEnabled
  choice.selectedIndex=c.cloudVoice==='marin'?2:c.cloudVoice==='cedar'?3:c.ready&&c.neural?1:0
  $('#voiceInfo317').textContent=c.cloudVoice?(c.voiceNotice||(!c.atlasEnabled?'Enable Atlas to use this voice.':'Answers, progress, reminders and advisories use this voice. Urgent warnings stay local.')):c.ready?'Local speech · Adjust rate and volume in Voice settings.':'Install-Voice.cmd adds a local neural voice.'

 }
 if($('#hoststate')){
  $('#hoststate').textContent=launch39.notice||launch39.network||(launch39.running?.length?'Running on '+launch39.running.join(' + '):'Native display stopped')
  $('#stopDeck').disabled=!launch39.running?.length
 }
 all('#tests312 button').forEach((b,i)=>b.disabled=!(i?m.throttle:m.stick))
 if($('#gripnote'))$('#gripnote').textContent=m.note


 if($('#meters'))$('#meters').innerHTML=m.output.map((v,i)=>'<small>'+['Stick','Throttle L','Throttle R'][i]+'　'+n(v/2.55,'%',0)+'　 /　 Sent '+n(m.sent[i]/2.55,'%',0)+'</small><div class=bar><div style="width:'+v/2.55+'%"></div></div>').join('')
 if($('#active')){$('#active').textContent=(m.active.join(' · ')||'Idle')+' '+(m.face||'');$('#motorGraph').innerHTML=graph(history.map(r=>Math.max(...r.slice(1))/255),'#ffc579',true)}
 if($('#keyStatus')){
  const k=c.credential
  $('#keyStatus').textContent=({none:'No API key loaded',unreadable:'Cannot open saved key. Replace or remove it.',saved:'Saved for this Windows account',session:'Session key active',environment:'Loaded from OPENAI_API_KEY'})[k.source]
  $('#storeKey').disabled=$('#saveKey').disabled=!k.canSave
  $('#removeKey').disabled=!k.stored&&!c.available
  $('#ai311').textContent=c.available&&c.provider==='openai'?'OpenAI enabled':'OpenAI off'
  $('#cloud').disabled=!c.available||c.provider==='openai'
  $('#micoff').disabled=c.provider==='off'
 }
 if($('#assistance'))$('#assistance').disabled=!c.atlasEnabled
 if($('#atlas'))$('#atlas').innerHTML=stat('Atlas',c.atlasEnabled?'Enabled':'Disabled')+stat('Saved notes',c.notes)+stat('Queued tasks',c.jobs.length)
 if($('#devices')){
  $('#devices').innerHTML=t.taps!=null?stat('Native touches',t.taps)+stat('Mouse copies filtered',t.promoted)+stat('Focus',t.focus):'<p>Launch the native dashboard to see touch activity.</p>'
  if(d.panelStats?.length)$('#devices').innerHTML=d.panelStats.map((v,i)=>stat('Display '+(i+1)+' · touches',v.taps)+stat('Mouse copies filtered',v.promoted)+stat('Focus',v.error||v.focus)).join('')
  $('#connected').innerHTML=stat('Winwing stick',m.stick?'Connected':'Off')+stat('Throttle',m.throttle?'Connected':'Off')+stat('Reconnect',m.paused?'Paused':m.remembered?.auto?'Automatic':'Manual')+stat('Microphone',c.input?.name||'System default')
 }

 if($('#record'))$('#record').textContent=c.recording?'Stop recording':'Start recording'


}
function desktop314(){
 const h=launch39
 const options=['Manual start','Start in tray','Wait for Star Citizen']
 const modes=['off','tray','game']
 const check=(id,title,on)=>'<label class=check><input type=checkbox id="'+id+'" '+(on?'checked':'')+'>'+title+'</label>'
 page.insertAdjacentHTML('beforeend','<article><h2>Windows startup</h2><div class=grid><label>At sign-in'+select('login314',options,options[modes.indexOf(h.startMode)])+'</label><div><small>Star Citizen</small><dd id=game314></dd></div></div>'+
 check('quiet314','Keep Control Center in the tray when opening Vector',h.quiet)+
 check('gameOpen314','Open saved displays when Star Citizen starts',h.autoGame)+
 check('gameClose314','Close displays after Star Citizen exits',h.closeGame)+
 '<p id=loginInfo314></p><button id=save314 class=primary>Save startup settings</button></article>')
 $('#restoreDisplays').disabled=!!h.autoGame
 const login=$('#login314')
 login.disabled=!h.installed
 login.onchange=()=>{
  $('#loginInfo314').textContent=(h.installed?['Launch Vector from Start.','Vector starts in the tray at your next sign-in.','At next sign-in a tray icon waits for StarCitizen.exe before starting Vector.'][+login.value]:'Windows sign-in is available in the installed version.')+' Game-based opening overrides Reopen displays. Closing the game leaves Vector in the tray.'
 }
 login.onchange()
 bind('save314',async()=>{
  const auto=$('#gameOpen314').checked
  if(auto&&!launch39.selected?.length)return toast('Launch your dashboard once to save the screens.')
  try{
   launch39=await call('launcher',{op:'desktop',mode:modes[+login.value],auto,stop:$('#gameClose314').checked,quiet:$('#quiet314').checked})
   $('#restoreDisplays').disabled=auto
   toast('Startup settings saved. Sign-in changes apply at your next login.')
  }catch{toast('Could not save startup preferences. Check your Windows permissions.')}
 })
}
async function audio314(target=page){
 target.innerHTML='<article id=audio314><h2>Atlas audio</h2><p>Checking audio devices…</p></article>'
 const card=$('#audio314')
 const cp=body=>call('copilot',body)
 try{
  const [inputs,outputs]=await Promise.all([cp({op:'inputs'}),cp({op:'outputs'})])
  if(!card.isConnected)return
  const list=inputs.items
  const selected=list.findIndex(x=>JSON.stringify(x.choice)===JSON.stringify(inputs.choice))
  const missing=inputs.choice!=null&&selected<0
  const micNames=['Windows default',...list.map(x=>x.name+' · '+x.host)]
  if(missing)micNames.push('Missing · '+(inputs.choice[1]||'Saved microphone'))
  card.innerHTML='<h2>Microphone</h2><div class=grid><label>Input device'+select('mic314',micNames,missing?micNames.at(-1):micNames[selected+1])+'</label><label>Channel<select id=channel314></select></label></div>'+
   '<section><button class=primary id=applyMic314>Save input</button><button id=meter314>Test for 15 s</button><button id=rescan314>Refresh devices</button></section>'+
   '<meter id=db314 min="-90" max="0" low="-50" high="-3" optimum="-15" value="-90" style="width:100%;height:22px"></meter><p id=micInfo314></p><p>The meter stays local. Saving an input turns off open mic. Re-enable it under Atlas → Voice.</p>'
  const mic=$('#mic314'),channel=$('#channel314')
  function channels(saved){
   const count=list[+mic.value-1]?.channels||1
   channel.replaceChildren(...Array.from({length:count},(_,i)=>new Option(String(i+1),String(i+1),false,i+1===saved)))
   $('#applyMic314').disabled=+mic.value>list.length
  }
  channels(inputs.channel);mic.onchange=()=>channels(1)
  bind('applyMic314',async()=>{
   await cp({op:'input',choice:list[+mic.value-1]?.choice||null,channel:+channel.value})
   toast('Microphone saved. Open mic is off.')
  })
  bind('meter314',async()=>{const m=await cp({op:'meter',on:!d.copilot.input.test});if(m.error)toast(m.error)})
  bind('rescan314',()=>audio314(target))
  const group=(key,title,items)=>{
   const names=['Windows default',...items]
   if(outputs[key]&&!items.includes(outputs[key]))names.push('Missing · '+outputs[key])
   return '<label>'+title+select(key,names,names[outputs[key]&&!items.includes(outputs[key])?names.length-1:items.indexOf(outputs[key])+1])+'</label>'
  }
  card.insertAdjacentHTML('afterend','<article><h2>Voice output</h2><label>Active voice<select id=voice317 disabled><option>Windows speech</option><option>Local neural voice</option><option>Marin · OpenAI</option><option>Cedar · OpenAI (default)</option></select></label><p>Cedar is the default for enabled Atlas. OpenAI speech sends spoken text and incurs charges, including voice tests. Choose Windows or Lessac for local output.</p><p id=voiceInfo317></p><div class=grid>'+group('speaker','Windows speech',outputs.windows)+group('neuralDevice','Neural / OpenAI',outputs.neural)+'</div><section><button id=say314>Test current voice</button><button data-edit="Voice">Voice settings ↗</button></section><p>Output changes save immediately. Test uses the active voice and speech settings.</p></article>')
  for(const [key,names] of [['speaker',outputs.windows],['neuralDevice',outputs.neural]]){
   const node=$('#'+key)
   if(node.options.length>names.length+1)node.options[names.length+1].disabled=true
   node.onchange=async()=>{await cp({op:'set',key,value:names[+node.value-1]||''});toast('Voice output saved')}
  }
  $('#voice317').onchange=async e=>{
   const index=e.target.selectedIndex
   try{await cp({op:'set',key:index<2?'neural':'cloudVoice',value:index<2?index===1:index===2?'marin':'cedar'});toast('Voice saved')}
   catch{toast('Voice unavailable. Check installation and restart Vector.')}
  }
  bind('say314',async()=>{if(!d.copilot.speak||d.combat.options.style==='Silent')return toast('Enable speech and choose a non-silent style in Atlas.');await cp({op:'speak'})})
 }catch{if(card.isConnected)card.innerHTML='<p>Could not read audio devices. Check your audio drivers.</p><button id=rescan314>Retry</button>';if(card.isConnected)bind('rescan314',()=>audio314(target))}
}
async function support314(){
 const info=await call('support-report')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(info,null,2)],{type:'application/json'}))
 a.download='Vector-__VECTOR_VERSION__-diagnostics.json'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}

async function pollServices312(){
 const box=$('#runtime312')
 if(!box)return
 try{
  const h=await call('health')
  if(!box.isConnected)return
  const perf=h.performance
  $('#perf314').innerHTML=stat('CPU',n(perf.cpu,'%',2))+stat('Memory',n(perf.memory,' MiB'))+stat('Telemetry',n(perf.hz,' Hz'))+stat('Frame age',n(perf.age,' ms',0))
  box.innerHTML=Object.entries(h.services).map(([k,v])=>stat(esc(k),v)).join('')+stat('Uptime',Math.floor(h.uptime/3600)+'h '+Math.floor(h.uptime/60)%60+'m')
  $('#logInfo312').textContent=(h.logging?'Local log in Logs / vector.log':'Local log unavailable')+' · '+h.dropped+' dropped · '+h.failures+' event errors'
  $('#events312').innerHTML=h.events.map(e=>'<tr><td>'+new Date(e.time_s*1000).toLocaleTimeString()+'</td><td>'+esc(e.component)+'</td><td>'+esc(e.state)+'</td></tr>').join('')
 }catch{box.textContent='Service status unavailable. Retrying…'}
 if(box.isConnected)setTimeout(()=>{if(box.isConnected)pollServices312()},2000)
}
async function poll(){
 try{
  d=await call('state')
  if(Date.now()-lastHost39>750){
   const prev=JSON.stringify(launch39.screens)
   launch39=await call('launcher',{op:'status'});lastHost39=Date.now()
   if(prev!==JSON.stringify(launch39.screens)){
    if(tab===0)go(0)
    if(tab===14&&step315===1)guide315(1)
   }
  }
  if(tab<0)go(!replay&&launch39.setup==='new'&&!launch39.recovery?14:0);else update()
  if(tab===7){
   const o=await call('diagnostics')
   if(tab===7){
    raw={};flatten(o);trace.push(raw[metric]);if(trace.length>120)trace.shift()
    $('#metric').textContent=metric;$('#graph').innerHTML=graph(trace);if(!$('table').matches(':active'))rows()
    $('table').onclick=e=>{const k=e.target.closest('tr')?.firstChild.textContent;if(Number.isFinite(raw[k])){trace=[];metric=k}}
   }
  }
 }catch(e){$('#live').textContent='Offline · retrying';console.warn(e)}
 setTimeout(poll,document.hidden?750:tab===3?70:tab===13||tab===14&&step315===3?100:220)
}
poll()
