'use strict'
const rad=Math.PI/180, lim=(x,l,h)=>Math.max(l,Math.min(h,x)), wrap=x=>((x%360)+540)%360-180
function check(s){
 if(!s||!s.pilot)return 'Pilot telemetry required'
 if(![s.msl,s.agl,s.hdg,s.vs,s.v,s.t].every(Number.isFinite)||s.agl<0||s.v<0||s.hdg<0||s.hdg>360||Math.abs(s.vs)>s.v+3||s.mode<1||s.mode>2||!s.mode)return 'Check altitude, radar, speed and master mode'
 if(!s.agl&&s.v>3)return 'Radar unavailable or contact'
 return ''
}
class Guide{
 constructor(p,s){
  if(check(s))throw Error(check(s))
  if(s.v>2)throw Error('Stop below 2 m/s to capture heading')
  for(const [key,min,max] of [['km',1,5000],['cruise',100,100000],['final',20,50000],['up',1,60],['down',1,60],['braking',1,200]]){
    if(!Number.isFinite(p[key])||p[key]<min||p[key]>max)throw Error('Check '+key+' range')
  }
  if(p.cruise<=p.final||p.cruise<s.agl)throw Error('Cruise must exceed arrival and reach departure height')
  this.p=p;this.s=s;this.heading=s.hdg;this.h0=s.msl;this.distance=p.km*1000
  this.g0=this.g=s.msl-s.agl;this.c0=this.g+p.cruise;this.up=Math.tan(p.up*rad);this.down=Math.tan(p.down*rad)
  if((this.c0-s.msl)/this.up+(p.cruise-p.final)/this.down>this.distance)throw Error('Route too short for these angles')
  this.x=this.y=this.time=this.path=this.trend=this.dir=this.age=0;this.phase='CLIMB';this.history=[[0,0,s.msl,this.g]]
  this.last={x:0,y:0,vs:0};this.speed=0;this.cd=0;this.goal=p.up;this.update(s,0)
 }
 step(s){
  const err=check(s);if(err)throw Error(err)
  if(s.id!==this.s.id)throw Error('Ship or seat changed')
  let dt=s.t-this.s.t
  if(dt===0)return
  if(dt<0||dt>.8)throw Error('Telemetry gap')
  if(Math.abs(s.msl-this.s.msl)>Math.max(40,(s.v+50)*dt))throw Error('Altitude discontinuity')
  this.update(s,dt)
 }
 update(s,dt){
  let p=this.p, u=Math.sqrt(Math.max(0,s.v*s.v-s.vs*s.vs)),a=wrap(s.hdg-this.heading)*rad
  let vx=u*Math.cos(a),vy=u*Math.sin(a)
  this.x+=(this.last.x+vx)*dt/2;this.y+=(this.last.y+vy)*dt/2
  this.last={x:vx,y:vy};this.s=s;this.time+=dt;this.speed=u
  this.path=s.v>4?Math.atan2(s.vs,u)/rad:null
  this.rem=this.distance-this.x
  this.stop=Math.max(0,vx)**2/(2*p.braking)+Math.max(0,vx)*1.2
  // Adapt to persistent elevation changes. Ignore short peaks, slow the descent over valleys.
  let raw=s.msl-s.agl, delta=raw-this.g, dir=Math.abs(delta)>12?Math.sign(delta):0
  if(dir!==this.dir){this.age=0;this.dir=dir}
  this.age+=dt
  let near=lim(1-this.rem/Math.max(2500,(p.cruise-p.final)/this.down),0,1)
  if(dir&&this.age>(dir>0?4:8)*(1-.8*near)){
    let tau=(dir>0?24:42)*(1-.92*near)
    this.g+=lim(delta*(1-Math.exp(-dt/tau)),-(18+32*near)*dt,(35+55*near)*dt)
  }
  this.cruise=this.g+p.cruise
  this.end=this.g+p.final
  this.turn=Math.atan2(-this.y,Math.max(150,this.rem))/rad
  this.correction=wrap(this.heading+this.turn-s.hdg)
  this.bearing=(this.heading+this.turn+360)%360
  let buffer=Math.max(100,this.stop),leg=Math.max(0,s.msl-this.end)/this.down
  this.tod=this.rem-leg-buffer
  if(this.phase==='CLIMB'&&s.msl>=this.cruise-35)this.phase='CRUISE'
  if(this.phase==='CRUISE'&&this.tod<=Math.max(500,6*u)&&s.mode===1)this.phase='SLOW'
  if(this.tod<=0&&['CLIMB','CRUISE','SLOW'].includes(this.phase))this.phase='DESCENT'
  if(this.rem<=Math.max(15,this.stop)&&this.phase!=='ARRIVAL')this.phase='BRAKE'
  if(this.phase==='BRAKE'&&u<3&&Math.abs(this.rem)<=30)this.phase='ARRIVAL'
  let approach=['DESCENT','BRAKE','ARRIVAL'].includes(this.phase)
  this.target=approach?this.end:this.cruise
  let angle=lim(Math.atan2((this.target-s.msl)/6,Math.max(20,u))/rad,-p.down,p.up)
  if(approach&&this.rem>buffer+100)angle=lim(Math.atan2(this.end-s.msl,this.rem-buffer)/rad,-p.down,p.up)
  if(this.phase==='CRUISE'||this.phase==='SLOW')angle=lim(angle,-7,7)
  this.goal+=lim(angle-this.goal,-6*dt,6*dt)
  let floor=Math.min(150,p.final*.5), closing=dt?(this.prevAGL-s.agl)/dt:0
  this.prevAGL=s.agl
  this.warning=s.agl<floor||s.agl-4*Math.max(0,closing)<floor
  if(this.phase==='CLIMB'&&(s.v<2||s.vs>1)&&closing<=0)this.warning=false
  let phase=this.phase
  if(this.warning)this.goal=Math.max(this.goal,Math.min(p.up,10))
  this.cue=this.warning?'LOW CLEARANCE  /  CLIMB':this.rem< -30?'PASSED RANGE':phase==='BRAKE'?(u<3?'STOPPED SHORT':'BRAKE NOW'):phase==='ARRIVAL'?'CHECK POSITION':phase==='CRUISE'&&s.mode===2?'ENGAGE NAV':phase!=='CRUISE'&&s.mode===1?'ENGAGE SCM':phase==='CLIMB'?'CLIMB TO CRUISE':phase==='DESCENT'?'FOLLOW DESCENT':phase==='SLOW'?'REDUCE SPEED':'HOLD ALTITUDE'
  if(this.time>=this.cd){this.history.push([this.x,this.y,s.msl,raw]);this.cd=this.time+.5}
  if(this.history.length>2000)this.history=this.history.filter((_,i)=>!(i%2))
 }
}
if(typeof module!=='undefined')module.exports={Guide,wrap,check}
