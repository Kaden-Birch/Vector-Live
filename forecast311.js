'use strict'
// All projections are display-only and never feed the control loop.
const Forecast311=(()=>{
 const ok=Number.isFinite
 function compute(f,km,reserve,returnKm=km){
  const p={},v=f.speed,h=f.agl,w=-f.vs,b=f.vertical
  if(f.qt||f.land||!ok(v)||v<0)return p
  if(ok(h)&&h>0&&ok(f.vs)&&w>.1&&v>=w){
   p.horizontal=Math.sqrt(v*v-w*w)
   p.contact=h/w;p.travel=p.contact*p.horizontal
   if(ok(b)&&b>0){
    p.arrest=w*w/(2*b);p.clear=h-p.arrest;p.recover=w/b
    p.latest=p.clear/w
   }
  }
  if(v>0&&ok(f.brake)&&f.brake>0){
   p.stop=v*v/(2*f.brake);p.stopTime=v/f.brake
   if(ok(km)&&km>=0){p.coast=km*1000-p.stop;p.wait=p.coast/v}
  }
  if(v>=1&&ok(f.burn)&&f.burn>0&&ok(f.fuel)){
   const k=v*.06/f.burn
   p.range=k*f.fuel;p.usable=k*Math.max(0,f.fuel-reserve)
   if(ok(km)&&km>=0){p.trip=km/k;p.back=p.trip+returnKm/k;p.left=f.fuel-p.back}
  }
  return p
 }
 let samples=[],owner='',lastSeq,leg=null
 function observe(){
  const t=performance.now()/1000,z=model.motors?.prediction?.flight
  const id=[shipID,model.seat,z?.zone,model.profile?.prefs?.studio?.km].join('|')
  if(owner!==id||!z||z.qt||z.land||model.linkAge>350||t-samples.at(-1)?.[0]>.45){
   samples=[];owner=id;leg=null;lastSeq=null
  }
  if(!z||z.qt||z.land||model.linkAge>350||model.seq!=null&&model.seq===lastSeq)return
  lastSeq=model.seq
  const prev=samples.at(-1)
  if(leg!==null&&prev&&ok(z.speed)&&ok(prev[1]))leg=Math.max(0,leg-(z.speed+prev[1])*(t-prev[0])/2000)
  samples.push([t,z.speed,z.agl,z.vs,x.g_meter?.current,z.accel])
  while(samples.length&&t-samples[0][0]>10)samples.shift()
 }
 function route(){
  return {km:leg??(profile?.prefs.studio?.km||null),back:profile?.prefs.studio?.km}
 }
 function toggleLeg(){leg=leg===null?(profile?.prefs.studio?.km||null):null;draw()}
 const print=(v,u='',places=0)=>ok(v)?v.toFixed(places)+u:'—'
 const dist=v=>Math.abs(v)>=1000?print(v/1000,' km',2):print(v,' m')
 function trend(i,horizon){
  const a=samples.at(-1),b=samples.find(r=>a[0]-r[0]<=1.5)
  if(!a||!b||a[0]-b[0]<.8||!ok(a[i])||!ok(b[i]))return null
  const v=a[i]+horizon*(a[i]-b[i])/(a[0]-b[0])
  return i<3?Math.max(0,v):v
 }
 function line(points,c,width=3){
  return '<polyline points="'+points.map(r=>r.map(x=>x.toFixed(1)).join(',')).join(' ')+'" fill="none" stroke="'+c+'" stroke-width="'+width+'" stroke-linejoin="round"/>'
 }
 const cell=(name,value,color='var(--w)')=>'<div><small>'+name+'</small><b style="color:'+color+'">'+value+'</b></div>'
 const box=(s,view='0 0 570 232')=>'<svg viewBox="'+view+'" width="100%" height="232">'+s+'</svg>'
 const label=(x,y,v,color=D,align='start')=>'<text x="'+x+'" y="'+y+'" fill="'+color+'" text-anchor="'+align+'" font-size="17">'+v+'</text>'
 const curve=fn=>Array.from({length:41},(_,i)=>fn(i/40))
 const red='#ff8675'
 function render(n){
  const f=model.motors?.prediction?.flight||{},cfg=profile?.prefs.studio
  const {km,back}=route(),reserve=cfg?.reserve??15,T=cfg?.seconds||5
  const p=compute(f,km,reserve,back||km),v=f.speed,h=f.agl,w=-f.vs
  const tracking=leg!=null?'TRACKING':'PLAN'
  let status='ESTIMATE',content='',plot='',note='',action=''
  if(!ok(v)||f.qt||f.land||model.linkAge>350)return row(title[n].toUpperCase(),'STANDBY')+'<p>Waiting for fresh flight readings outside quantum travel.</p>'
  if(n===24){
   return row('FLIGHT TRENDS','+'+T+' S')+'<div class="trend311">'+['Speed','Radar AGL','Vertical speed','G load','Acceleration'].map((name,j)=>{
    const i=j+1,u=[' m/s',' m',' m/s',' g',' m/s²'][j],a=samples.filter(r=>ok(r[i])),lo=Math.min(...a.map(r=>r[i])),hi=Math.max(...a.map(r=>r[i]))
    const chart=a.length>1?line(a.map(r=>[3+178*(1-(samples.at(-1)[0]-r[0])/10),hi===lo?30:54-48*(r[i]-lo)/(hi-lo)]),C):''
    return '<div><div><small>'+name+'</small><b>'+print(samples.at(-1)?.[i],u,1)+'</b></div><svg viewBox="0 0 184 60">'+chart+'</svg><em>→ '+print(trend(i,T),u,1)+'</em></div>'
   }).join('')+'</div><small>10 s history · linear trend from last 1.5 s</small>'
  }
  if(n===21){
   const safe=ok(p.clear)?p.clear<=0?red:p.latest<2?A:G:D
   status=!ok(p.contact)?'NO DESCENT':!ok(p.clear)?'NO RECOVERY MODEL':safe===red?'INSUFFICIENT HEIGHT':safe===A?'LOW MARGIN':'RECOVERABLE'
   if(ok(p.contact)){
    const X=t=>28+508*t/p.contact,Y=alt=>190-152*alt/h
    plot=box('<rect x="28" y="190" width="508" height="5" fill="'+D+'"/>'+label(28,24,dist(h)+' AGL')+label(535,220,dist(p.travel)+' ahead',W,'end')+
     line([[28,38],[536,190]],A)+
     (ok(p.clear)?[[0,p.latest-2,G],[p.latest-2,p.latest,A],[p.latest,p.contact,red]].map(([a,b,c])=>line([[X(Math.max(0,a)),184],[X(Math.max(0,b)),184]],c,5)).join('')+
     line(curve(u=>{const t=u*p.contact,z=Math.min(t,p.recover);return [X(t),Y(Math.max(0,h-w*z+f.vertical*z*z/2))]}),safe,4):'')+
     label(534,21,'NOW → CONTACT',D,'end'))
   }
   content=cell('Vertical',print(f.vs,' m/s',1))+cell('Contact',print(p.contact,' s',1))+cell('Travel',dist(p.travel))+cell('Arrest height',dist(p.arrest))+cell('Clearance',dist(p.clear),safe)+cell('Margin',print(p.latest,' s',1),safe)
   note=plot?'Straight line = current descent. Curve = immediate recovery. Flat ground and constant forward speed assumed. Zones show time left to brake.':'Descend with valid radar altitude and vertical speed to project touchdown.'
  }else if(n===22){
   status=ok(p.coast)?p.coast<=0?'BRAKE NOW':'COAST':tracking
   if(ok(p.stop)){
    const extent=Math.max(1,p.stop,km*1000||0),X=d=>28+500*d/extent
    plot=box(line([[28,186],[534,186]],D,2)+line(curve(u=>[X(p.stop*(2*u-u*u)),42+142*u]),C,4)+
     label(28,24,print(v,' m/s'))+label(528,24,'FULL BRAKING',D,'end')+
     line([[X(p.stop),48],[X(p.stop),188]],A,2)+label(Math.max(28,Math.min(X(p.stop),400)),215,'Stop '+dist(p.stop),A)+
     (km>0?line([[X(km*1000),35],[X(km*1000),187]],G,4):''))
   }
   content=cell('Speed',print(v,' m/s'))+cell('Stop',dist(p.stop))+cell('Stop time',print(p.stopTime,' s',1))+cell(tracking,print(km,' km',2),G)+cell('Coast left',dist(p.coast))+cell('Brake in',print(Math.max(0,p.wait),' s',1),p.wait<=0?red:C)
   note=plot?'Green = destination. Amber = stop if braking now. Assumes straight travel and immediate full braking.':'Needs a braking rate. Record two sustained stops or set a manual rate.'
  }else{
   status=f.recent?'RECENT BURN':f.burn?'LEARNED BURN':'LEARNING'
   plot=box(['Available','One way','Round trip'].map((name,i)=>{
    const a=[f.fuel,p.trip,p.back][i],y=30+70*i
    return label(22,y,name,W)+label(540,y,print(a,'%',2),D,'end')+line([[22,y+18],[540,y+18]],L,11)+(ok(a)?line([[22,y+18],[22+518*Math.min(1,a/100),y+18]],i&&a+reserve>f.fuel?A:C,11):'')
   }).join(''))
   content=cell('Total range',dist(p.range*1000))+cell('Usable',dist(p.usable*1000))+cell('Reserve',reserve+'%')+cell(tracking,print(km,' km',2))+cell('Burn',print(f.burn,'%/min',2))+cell('After return',print(p.left,'%',1),p.left<reserve?A:G)
   note='Hydrogen only. At current speed and burn. Return uses the full planned leg. Usable range excludes reserve.'
  }
  if(n!==21&&(cfg?.km>0))action=btn(leg===null?'Start leg':'Reset leg','Forecast311.toggleLeg()')
  return '<div class=f311>'+row(title[n].toUpperCase(),'<em>'+status+'</em>')+(plot||'<div style="height:232px;display:grid;place-items:center">Awaiting data</div>')+'<div class=c311>'+content+'</div><div class=note311>'+action+note+'</div></div>'
 }
 function hint(i){
  const horizon=profile?.prefs.studio?.seconds||5
  const next=trend(i,horizon),cur=samples.at(-1)?.[i]
  if(!ok(next)||!ok(cur))return ''
  return '<span style="color:var(--c);font-size:14px;letter-spacing:0"> '+(next-cur>.1?'↗':next-cur<-.1?'↘':'→')+' '+print(next,'',i>2?1:0)+'</span>'
 }
 return {compute,observe,render,toggleLeg,trend,hint}
})()
if(typeof module!=='undefined')module.exports=Forecast311
