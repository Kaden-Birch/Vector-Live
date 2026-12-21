function editor38(name){
 if(!profile||!model.copilot)return false
 editId=profile.id
 draft=copy(layouts);editing=mode<8?mode:0
 const handlers={'Replay scene':scenes,'Full layout':settings,'Suit alerts':()=>Suit353.show('alerts'),'Display':display31,'Diagnostics':diagnostics,'Flight logs':book,'Custom widgets':studio31,'Status bar':bar31,'3D model':setup29,'Effects':effects32,'Preferences':dashboard28,'Braking & profile':config,'Limits':limits30,'Detection':info,'Motor tests':()=>motors(),'Weapons':tuning28,'Grips':grip32,'Fleet':fleet32,'Voice':voicePanel,'Microphone':micSetup,'Push to talk':ptt28,'Memory & queue':assistant,'Alerts':alerts28,'Touch report':()=>pop('TOUCH INPUT',touchReport293()),'Link health':healthPanel32}
 handlers[name]()
 return true
}
function envelope38(){
 pop('FLIGHT　/　RECOVERY ENVELOPE','<div id="envelope38"></div>'+btn('Limits','limits30()'))
 refresh38()
}
function refresh38(){
 const v=model.motors?.prediction?.flight||{},el=$('#envelope38')
 if(!el||!modal.open)return
 update(el,cells30([['Terrain closure',unit(v.closure,'m/s',1)],['Time to contact',unit(v.terrainTime,'s',1)],['Ground travel',unit(v.groundRun,'m')],['Sink limit',unit(v.sinkLimit,'m/s',1)],['Vertical brake',unit(v.vertical,'m/s²',1)],['Current sink',unit(v.vs==null?null:Math.max(0,-v.vs),'m/s',1)],['Est. stop',unit(v.distance,'m')],['H₂ burn',unit(v.burn,'%/min',2)],['Endurance',unit(v.minutes,'min')]],'flight30')+'<p>Contact projects the recent radar trend. Sink limit uses learned vertical braking with one second of reaction time over level terrain. No obstacle scan.</p>')
}
function ladder38(climb){
 if(!Number.isFinite(climb))return ''
 const y=26+Math.max(-105,Math.min(105,climb*3))
 let r='<g transform="translate(-46 0)">'+path('M-142 '+y+'H142',C,2)
 for(let j=-80;j<=80;j+=10){
  let h=26+(climb-j)*3
  if(!j||h< -112||h>117||h>63&&h<107)continue
  r+=path('M-106 '+h+'h42M64 '+h+'h42',D,1.5)+txt(114,h+5,j+'°',14,D,'start')
 }
 return r+'</g>'
}
