'use strict'
const steps315=['Game link','Displays','Haptics','Audio','Review']
const help315=[
 'Start Star Citizen and enable telemetry in its settings. You can finish setup with the game closed.',
 'Identify your touchscreen, choose it as the primary dashboard and launch it. The second display is optional.',
 'Select only the Winwing grips you use. Scanning reads USB identifiers. Applying enables live effects.',
 'Choose a microphone and test its level locally. Voice controls are optional. No OpenAI key is required for setup.',
 'Check what is active. You can return to this guide under Launch at any time.'
]
let step315=0
function guide315(step=0){
 if(tab!==14)return
 step315=step
 const last=step===steps315.length-1
 page.innerHTML='<div id=guide315><div class=trail315>'+steps315.map((s,i)=>
  '<button data-step="'+i+'" '+(i===step?'aria-current="step"':'')+'><span>0'+(i+1)+'</span>'+s+'</button>').join('')+
  '</div><p id=hint315>'+help315[step]+'</p><div id=body315></div><section class=actions315>'+
  '<button id=later315>Exit setup</button><div></div><button id=prev315 '+(step?'':'disabled')+'>Back</button>'+
  '<button id=next315 class=primary>'+(last?'Finish setup':'Next　→')+'</button></section></div>'
 const body=$('#body315')
 async function leave(state){
  if(!replay)launch39=await call('launcher',{op:'setup',state})
  go(0);toast(state==='done'?'Setup complete':'Settings already applied are saved.')
 }
 function change(index){
  if($('#pass315')?.value&&!confirm('Leave without saving the entered passphrase?'))return
  if(d.copilot.input?.test)call('copilot',{op:'meter',on:false}).catch(()=>{})
  if(index<0||index>4)return leave(index<0?'later':'done')
  guide315(index)
 }
 all('.trail315 button').forEach(b=>b.onclick=()=>change(+b.dataset.step))
 bind('next315',()=>change(step+1))
 bind('prev315',()=>change(step-1))
 bind('later315',()=>change(-1))
 if(step===0){
  body.innerHTML='<article class=launch><small>VECTOR LIVE　 /　 DESKTOP SETUP</small><h2>Connect your game</h2><div class=three id=link315></div>'+
   (replay?'<p>You are in replay. Switch to live from Launch to configure the game connection.</p>':
   '<label>Telemetry passphrase<input id=pass315 type=password maxlength=128 autocomplete=new-password placeholder="'+(launch39.stored?'Saved on this PC · leave blank to keep':'Use the game telemetry secret only')+'"></label>'+
   '<section><button id=save315>Save and connect</button><b id=result315 role=status></b></section>')+
   '<p>Use the telemetry passphrase, never your RSI password. Windows protects the saved secret for this account. This step leaves ship command permissions unchanged.</p></article>'+
   '<article><h2>What stays on this PC</h2><p>Settings, learned ship performance and optional flight recordings stay in your profile. LAN sharing can expose game data and enabled controls to anyone who can reach the port. OpenAI features can send speech, requests and saved notes when enabled.</p><p>Each step saves only settings you apply. You can skip any step.</p></article>'
  if(!replay)bind('save315',async()=>{
   const input=$('#pass315'),status=$('#result315'),value=input.value
   if(!value&&!launch39.stored){status.textContent='Enter the passphrase or continue to Displays.';return}
   input.value=''
   try{
    launch39=await call('launcher',{op:'connection',value,clear:false,commands:!!launch39.commands})
    status.textContent='Saved. Check the live status above.'
   }catch{status.textContent='Could not save. Check the passphrase and Windows profile.'}
  })
 }
 if(step===1){
  launcherPanel(body)
  $('#connectPage')?.remove()
  $('#launchDeck').insertAdjacentHTML('beforebegin','<button id=identify315>Identify displays</button>')
  $('#restoreDisplays').disabled=!!launch39.autoGame
  bind('identify315',()=>call('launcher',{op:'identify'}))
  body.insertAdjacentHTML('beforeend','<article><h2>Touch check</h2><div class=three id=touch315></div><p>Tap an MFD page arrow while the game is active. Confirm that the page changes and the game keeps focus.</p></article>')
 }
 if(step===2){
  grips39(body)
  body.insertAdjacentHTML('beforeend','<article><h2>Motor check</h2><div id=motors315 class=three></div><section>'+['Stick','Left throttle','Right throttle'].map((s,i)=>'<button disabled data-pulse="'+i+'">Test '+s.toLowerCase()+'</button>').join('')+'</section><p>Each test sends one physical pulse. Some throttle grips vibrate together. Use Disable vibration above to stop output.</p></article>')
  all('[data-pulse]').forEach(b=>b.onclick=async()=>{
   b.disabled=true
   try{await call('motors',{op:'test',i:+b.dataset.pulse});toast('Pulse requested. Confirm it on the grip.')}
   catch{toast('Grip unavailable. Scan USB and apply the selection again.')}
  })
 }
 if(step===3)audio314(body)
 if(last){
  body.innerHTML='<article class=launch><h2>Your configuration</h2><div id=summary315 class=three></div></article><article><h2>Before your first flight</h2><p>Check that each display opens on the right monitor. The Flight Director provides guidance only. Open Launch → Displays for optional Windows startup and game detection.</p><p>For connection or hardware issues, open System and download the diagnostic report. It excludes secrets, dialogue and raw game frames.</p></article>'
 }
 updateGuide315()
 scrollTo(0,0)
}
function updateGuide315(){
 const h=launch39,m=d.motors,c=d.copilot
 const link=replay?'Simulated':d.linkAge!=null&&d.linkAge<2000?'Connected':d.status||'Waiting'
 if($('#link315'))$('#link315').innerHTML=stat('Telemetry',link)+stat('Secret',h.stored?'Saved':'Not saved')+stat('Ship commands',h.commands?'Allowed':'Off')
 if($('#touch315'))$('#touch315').innerHTML=d.panelStats?.length?d.panelStats.map((v,i)=>stat('Panel '+(i+1)+' touches',v.taps)+stat('Mouse copies filtered',v.promoted)+stat('Focus',v.error||v.focus)).join(''):'<p>Launch a native display to start the check.</p>'
 if($('#motors315')){
  $('#motors315').innerHTML=stat('Stick',m.stick?'Connected':'Off')+stat('Throttle',m.throttle?'Connected':'Off')+stat('Reconnect',m.paused?'Paused':m.remembered?.auto?'Automatic':'Manual')
  all('[data-pulse]').forEach(b=>b.disabled=!(+b.dataset.pulse?m.throttle:m.stick))
 }
 if($('#summary315')){
  const addr=h.url?new URL(h.url).hostname:''
  $('#summary315').innerHTML=stat('Game link',link)+stat('Active displays',h.running?.length||0)+stat('Ship commands',h.commands?'Allowed':'Off')+stat('Stick',m.stick?'Connected':'Off')+stat('Throttle',m.throttle?'Connected':'Off')+stat('Microphone',c.input?.name||'Windows default')+stat('Browser access',addr?addr==='127.0.0.1'?'This PC':'LAN enabled':'Off')+stat('Open mic',c.wake?'On':'Off')+stat('Recorder',c.recording?'Recording':'Off')
 }
}
