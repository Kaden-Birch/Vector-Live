const Suit353=(()=>{
 const finite=Number.isFinite
 const value=(n,u='',d=0)=>finite(n)?n.toFixed(d)+u:'—'
 const gauge=g=>{let r=ratio(g);return r==null?null:100*r}
 const percent=n=>value(n,'%')
 const clock=n=>finite(n)?duration32(n):'—'
 const cash=n=>n==null?'—':BigInt(n).toLocaleString('en-US')
 const row=(label,detail)=>'<div class="sRow353"><small>'+label+'</small><b>'+esc(detail)+'</b></div>'
 const field=(name,val,color='')=>'<div><small>'+name+'</small><b class="'+color+'">'+esc(val)+'</b></div>'
 const set=(id,html)=>update($('#'+id),html)
 const ink=(n,k=15)=>n!=null&&n<=k?'sCrit':n!=null&&n<30?'sWarn':''
 const rail=(n,color='',seg=false)=>'<div class="sMeter '+(seg?'seg':'')+'"><div class="'+color+'" style="width:'+Math.max(0,Math.min(100,n||0))+'%"></div></div>'
 const age=sec=>sec<60?sec+' s ago':clock(sec)+' ago'
 const heading=(symbol,name,link,topic)=>'<div class="sTop"><span>'+symbol+name+'</span>'+btn(link+'　›',"Suit353.show('"+topic+"')")+'</div>'
 const figure=()=>{
  const half='<path d="M0 11L10 12 16 19 16 31 11 40 8 41 8 46 19 49 25 47 39 51 45 68 43 79 47 94 46 99 52 111 55 130 59 136 58 150 54 156 48 155 46 145 42 148 41 140 43 134 36 123 34 111 31 103 31 94 25 81 22 99 20 111 25 130 28 144 25 176 23 193 25 205 21 235 20 254 25 264 25 270 7 270 7 255 5 229 7 207 5 196 4 168 0 150" fill="#163d39"/><path d="M0 20L13 21 12 29 6 33 0 32M0 38H8L10 34M0 44L9 43 13 49 0 54M0 61L21 54 29 65 23 84 6 91 0 90M27 50L27 57 34 64 43 65M26 80L35 75 44 74M33 99L45 96M36 111L47 104M44 132L54 128M0 98L18 94 17 104 0 106M0 114L20 111 25 122 10 126 0 125M0 133L11 140 23 134M7 152L13 143 25 144 21 178 9 183ZM6 194L11 188 22 189 21 202 12 206 7 202ZM9 214L22 210 17 243 12 247ZM7 255L20 254M8 264H24" fill="none"/>'
  return '<svg class="sFigure" viewBox="-98 0 196 280"><g fill="none" stroke="currentColor" stroke-width=".75" stroke-linejoin="round"><circle cy="93" r="75" opacity=".27" stroke-dasharray="2 4"/><path d="M-88 27V11H-72 M72 11H88V27 M-88 252V268H-72 M72 268H88V252 M-86 84H-48 M49 84H86 M-84 193H-34 M34 193H84" opacity=".65"/>'+half+'<g transform="scale(-1 1)">'+half+'</g><path d="M-18 72H-8L-5 68 0 80 4 62 8 72H18" stroke-width="2"/></g></svg>'
 }
 const orbit='<svg width="222" height="135" viewBox="0 0 222 135"><g fill="none" stroke="#67c9b4"><circle cx="155" cy="80" r="53" fill="#194342"/><ellipse cx="155" cy="80" rx="27" ry="53" transform="rotate(32 155 80)"/><ellipse cx="155" cy="80" rx="53" ry="18" transform="rotate(32 155 80)"/><ellipse cx="155" cy="80" rx="106" ry="31" transform="rotate(-28 155 80)"/><circle cx="155" cy="80" r="70" stroke-dasharray="2 5"/><circle cx="120" cy="65" r="4" fill="#aeffed"/></g></svg>'
 const beat='<svg id="sBeat" viewBox="0 0 90 40"><path d="M0 22H15L23 15 30 23H38L44 4 50 36 57 17 64 22H90" fill="none" stroke="currentColor" stroke-width="3"/></svg>'
 function chart(trace,index,color){
  const series=trace.map(r=>r[index]).filter(finite)
  if(series.length<2)return '<div style="padding-top:17px;color:#93b9b8;font-size:18px">Waiting for readings</div>'
  const mid=series.at(-1),hi=Math.max(...series,mid+1),lo=Math.min(...series,mid-1)
  let points='',move=true
  trace.forEach((a,i)=>{
   if(!finite(a[index])){move=true;return}
   points+=(move?'M':'L')+(2+i*522/(trace.length-1)).toFixed(1)+' '+(63-55*(a[index]-lo)/(hi-lo)).toFixed(1)
   move=false
  })
  return '<svg viewBox="0 0 528 72" preserveAspectRatio="none"><path d="M2 10H526M2 36H526M2 62H526M132 0V72M264 0V72M396 0V72" stroke="#285052" stroke-dasharray="3 5"/><path d="'+points+'" stroke="'+color+'" stroke-width="2.5" fill="none"/></svg>'
 }
 function init(){
  $('#personal').innerHTML=`<div id="sHead"><div class="sBrand">${glyph31(9,33)}<div id="sTitle"></div></div><div id="sNotice"></div>
  ${btn(glyph31(23)+'Atlas','assistant()')+btn('Director','openDirector()','directorBtn')+btn(glyph31(21)+'Settings','settings()')+btn(glyph31(22),'full()')}</div>
  <div id="sGrid">
  <div class="sTile">${heading(glyph31(0),'Medical','Trends','medical')}<div class="sHealth">${figure()}<div><small>Health</small><div id="sHP"></div><div class="sPulse"><div id="sBPM"></div>${beat}</div><div class="sPair" id="sCore"></div></div></div><div class="sTrend" id="sTrend"></div></div>
  <div class="sTile">${heading(glyph31(14),'Field operations','Details','mission')}<div id="sPos"></div><div class="sRow353" id="sLegal"></div><div id="sMission"></div><button id="sWallet" onclick="Suit353.show('wallet')"></button></div>
  <div class="sTile">${heading(glyph31(11),'Life support','Exposure','survival')}<div class="sRow353" id="sAir"></div><div id="sResources"></div><div id="sEnv"></div></div></div>
  <div id="sFoot"><div class="sStatus" id="sSummary"></div>${btn('Session',"Suit353.show('session')")+btn('Suit alerts',"Suit353.show('alerts')")+btn('Hide wallet','Suit353.wallet()','sPrivacy')}</div>`
 }
 let dismissed='',recovery='',active=''
 function render(){
  if(!$('#sGrid'))init()
  const j=model.journey||{},s=j.suit||{},v=model.vitals||{},env=model.env||{},q=model.contract||{},loc=model.location||[],g=s.trends||{}
  const hp=gauge(v.health),o=gauge(v.oxygen),food=gauge(v.hunger),water=gauge(v.thirst),temp=v.body_temperature?.current
  const time=q.ends==null?null:(q.ends-Date.now())/1000
  const eva=model.status==='EVA',thermal=finite(temp)&&(temp<35||temp>39)
  if(!s.life)dismissed=''
  recovery=s.life?s.life+'-'+s.down+'-'+s.deaths:''
  const condition=s.life&&recovery!==dismissed?s.life:s.damage?'Damage':thermal?'Temperature':eva?'EVA':''
  const notice=condition==='Death'?'DEATH RECORDED':condition==='Incapacitated'?'INCAPACITATED  ·  '+clock(s.since):s.damage?'DAMAGE DETECTED':thermal?'CORE TEMPERATURE ALERT':o!=null&&o<20?'LOW BLOOD OXYGEN':eva?'EVA  /  EXPOSURE':model.status==='SEATED'?'SEATED  /  NO VEHICLE FRAME':model.ship?'MANUAL VIEW  /  VEHICLE CONNECTED':!model.vitals?.health?'NO VITALS  /  '+model.status:env.breathable_atmosphere===false?'UNBREATHABLE AIR':model.safe==null?'':model.safe?'ARMISTICE ZONE':'OUTSIDE ARMISTICE'
  set('sTitle','<small>'+(replay?'Replay':model.seq!=null?'Live':'Vector')+(manual353?' · Manual':' · Auto')+'</small>'+(eva?'EVA':'ON FOOT'))
  const hot=condition&&condition!=='EVA'||o!=null&&o<20
  set('sNotice','<span class="'+(hot?'sCrit':env.breathable_atmosphere===false?'sWarn':'')+'">'+esc(notice)+'</span>')
  $('#personal').classList.toggle('urgent353',!!hot)
  $('#personal').classList.toggle('eva353',eva)
  set('sHP','<div class="sHp '+ink(hp,25)+'">'+percent(hp)+'</div>'+rail(hp,ink(hp,25),true))
  $('#personal .sFigure').classList.toggle('sCrit',hp!=null&&hp<=25||!!s.damage)
  set('sBPM','<b>'+value(v.heart_rate)+'</b><small>BPM</small>')
  $('#sBeat').classList.toggle('animate',!reduced32()&&v.heart_rate>0)
  $('#sBeat').style.setProperty('--beat',(60/Math.max(30,v.heart_rate||60))+'s')
  set('sCore',field('Core temp',value(temp,' °C',1),thermal?'sCrit':'')+field('Intoxication',['None','Mild','High','Overdose'][v.intoxication_level]||'—',v.intoxication_level>=2?'sWarn':''))
  const trace=s.trace||[],drops=g.health
  set('sTrend','<div class="sRow353"><small>Health history</small><small>'+(drops?value(-drops.rate,' pp/s',2):Math.max(0,trace.length-1)+' s')+'</small></div>'+chart(trace,0,'#71f0c7'))
  set('sPos',orbit+'<small>'+esc(loc.slice(0,-1).join('  /  ')||'Location')+'</small><b>'+esc(loc.at(-1)||'Unknown location')+'</b><span>'+esc(model.jurisdiction||'Jurisdiction unknown')+'</span>')
  set('sLegal',(!['ARMISTICE ZONE','OUTSIDE ARMISTICE'].includes(notice)&&model.safe!=null?'<span>'+(model.safe?'Inside armistice':'Outside armistice')+'</span>':'')+'<span class="'+(model.crime?'sWarn':'')+'">CrimeStat　'+value(model.crime)+'</span><span>Session　'+clock(j.seconds)+'</span>')
  set('sMission','<div class="sRow353"><small>Tracked contract</small><b class="'+(time!=null&&time<120?'sWarn':'')+'">'+(time==null?'':time<=0?'Time elapsed':clock(Math.ceil(time)))+'</b></div><strong>'+esc(q.title||'No tracked contract')+'</strong><div class="sObj">'+esc(q.objective||(q.title?'No visible objective':'Track a contract in-game to display its objective here.'))+'</div>'+rail(q.total?100*q.completed/q.total:0)+'<div class="sRow353"><span>'+esc((q.giver||'').slice(0,38))+'</span><span>'+(q.total?q.completed+' / '+q.total+' complete':'')+'</span></div>')
  $('#sWallet').hidden=!opt().wallet||j.balance==null
  set('sWallet',opt().wallet?field('Balance · UEC',cash(j.balance))+field('Session net',net(j.net))+field('UEC / h',hour(j)):field('Wallet','Balance hidden')+'<small>Details　›</small>')
  const air=env.breathable_atmosphere
  set('sAir','<strong class="'+(air===false?'sWarn':'')+'">'+glyph31(11,28)+(air==null?'Air unknown':air?'Breathable air':'Not breathable')+'</strong><small>Atmosphere</small>')
  const metric=(label,n,t,hint)=>'<div class="sGauge"><div class="sRow353"><small>'+label+'</small><span>'+(t?.seconds!=null?'~ '+clock(t.seconds)+' to zero':hint)+'</span><b class="'+ink(n)+'">'+percent(n)+'</b></div>'+rail(n,ink(n),true)+'</div>'
  set('sResources',metric('Blood oxygen',o,null,trend(g.oxygen))+metric('Nutrition',food,g.food,'')+metric('Hydration',water,g.water,''))
  set('sEnv',field('External temp',value(env.external_temperature,' °C',1))+field('Radiation rate',value(env.ambient_radiation_rate,'',3),env.ambient_radiation_rate>0?'sWarn':'')+field('Gravity',value(v.gravity,' g',2))+field('Pressure',value(v.pressure,' atm',2)))
  set('sSummary','ON FOOT　'+clock(s.walk)+'　　 EVA　'+clock(s.eva)+'　　 DOWNED　'+value(s.down)+'　　 DEATHS　'+value(s.deaths))
  if($('#personal .sPrivacy'))$('#personal .sPrivacy').textContent=opt().wallet?'Hide wallet':'Show wallet'
  if(!s.life&&modal.open&&$('#detail353')?.dataset.panel==='incident')modal.close()
  if(active!==condition){active=condition;if(['Death','Incapacitated'].includes(active)&&!modal.open)show('incident')}
  if($('#detail353')&&modal.open)detail($('#detail353').dataset.panel)
 }
 const trend=t=>t?value(-t.rate,' pp/s',2):''
 function net(n){return n==null?'—':(BigInt(n)>0n?'+':'')+cash(n)}
 function hour(j){return j.net!=null&&j.walletSeconds>=60?net(BigInt(j.net)*3600n/BigInt(j.walletSeconds)):'—'}
 function wallet(){save28('wallet',!opt().wallet)}
 function show(id){
  const title={mission:'Mission & location',wallet:'Wallet',medical:'Medical trends',survival:'Exposure & reserves',session:'Session history',incident:'Medical event',alerts:'Suit alerts',loadout:'Manual loadout'}
  pop('SUIT  /  '+title[id],'<div class="sDetail353" id="detail353" data-panel="'+id+'"></div><div class="modes" id="actions353"></div>')
  detail(id)
 }
 function detail(id){
  const j=model.journey||{},s=j.suit||{},q=model.contract||{},tr=s.trends||{},v=model.vitals||{},opt353=opt()
  let body='',actions=''
  const ttl=q.ends==null?'—':clock(Math.ceil((q.ends-Date.now())/1000))
  if(id==='mission')body=row('Location',(model.location||[]).join(' / ')||'Unknown')+row('Jurisdiction',model.jurisdiction)+row('Contract',q.title)+row('Giver',q.giver)+row('Current objective',q.objective)+row('Completed',q.total?q.completed+' / '+q.total:'—')+row('Time remaining',ttl)
  if(id==='medical'||id==='survival'){
   const med=id==='medical'
   body=(med?row('Estimated health loss',trend(tr.health)||'—')+row('Health depletion estimate',clock(tr.health?.seconds))+row('Blood oxygen trend',trend(tr.oxygen)||'—'):row('Nutrition estimate',clock(tr.food?.seconds))+row('Hydration estimate',clock(tr.water?.seconds))+row('Exposure index',value(s.exposure,'',3)))+
    (med?['Health %','Blood oxygen %']:['Nutrition %','Hydration %']).map((name,i)=>'<small>'+name+'</small>'+chart(s.trace||[],i+(med?0:2),'#71f0c7')).join('')+
    '<small>Core temperature · °C</small>'+chart(s.trace||[],4,'#ffcf89')+'<p>Charts show recent readings with independent scales. Estimates assume sustained decline. Gaps and refills reset the trend. '+(med?'Oxygen is blood saturation. No suit tank reading is available.':'Exposure sums the reported radiation rate over time on foot and in EVA. The game does not supply a dose unit.')+'</p>'
  }
  if(id==='wallet'){
   body=opt353.wallet?row('Current UEC',cash(j.balance))+row('Change while shown',net(j.net))+row('Tracking time',clock(j.walletSeconds))+row('Net change per hour',hour(j)):'<p>Wallet hidden.</p>'
   body+='<p>Net change includes spending. Hourly rate appears after a minute. Hiding the wallet resets this comparison.</p>'
   actions=btn(opt353.wallet?'Hide wallet':'Show wallet','Suit353.wallet()')
  }
  if(id==='session'||id==='incident'){
   body=(s.events?.length?'':'<p>No medical events this session.</p>')+(s.events||[]).map(([sec,event])=>row(event,age(sec))).join('')
   if(id==='incident')actions=btn('Acknowledge','Suit353.ack()')
  }
  if(id==='alerts'){
   body=row('Health','25%')+row('Nutrition and hydration','15%')+row('Blood oxygen',value(opt353.low,'%'))+'<p>Suit alerts add Atlas callouts for health, nutrition and hydration. Oxygen and mission alerts use their own switches. Speech and Systems must be enabled.</p>'
   actions=btn('Suit alerts · '+(opt353.suitVoice?'On':'Off'),"save28('suitVoice',!opt().suitVoice)")+btn('Individual alerts','alerts28()')+btn('Voice setup','voicePanel()')
  }
  if(id==='loadout'){
   body=fields.map((k,i)=>row(k,supply[i])).join('')+row('Free SCU',supply[2]!=null&&supply[3]!=null?+(supply[3]-supply[2]).toFixed(8):'—')+'<p>Session only. FPS ammunition and bag capacity require manual entry.</p>'
   actions=btn('Edit loadout','tracker()')
  }
  set('detail353',body);set('actions353',actions)
 }
 return {render,show,detail,wallet,ack(){dismissed=recovery;modal.close();draw()}}
})()
