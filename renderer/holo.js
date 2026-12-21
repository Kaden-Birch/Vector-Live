import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
const PI=Math.PI,rad=PI/180,clamp=(x,a=-1,b=1)=>Math.max(a,Math.min(b,x))
const ease=(x,y,t,rate)=>x+(y-x)*(1-Math.exp(-rate*t))
function solid(obj,g,m,x=0,y=0,z=0){
 const a=new T.Mesh(g,m);a.position.set(x,y,z);obj.add(a);return a
}
function group(parent,x=0,y=0,z=0){
 const a=new T.Group();a.position.set(x,y,z);parent.add(a);return a
}
// Cross sections of a tapered octagonal hull, listed from bow to stern.
function loft(obj,m,sections){
 let v=[],idx=[]
 sections.forEach(([z,w,h,y=0],i)=>{
  for(let [u,b] of [[-.6,1],[.6,1],[1,.35],[1,-.46],[.55,-1],[-.55,-1],[-1,-.46],[-1,.35]])v.push(u*w,b*h+y,z)
  if(i)for(let j=0;j<8;j++){
   let a=(i-1)*8+j,b=(i-1)*8+(j+1)%8
   idx.push(a,a+8,b,b,a+8,b+8)
  }
 })
 for(let i=1,k=v.length/3-8;i<7;i++)idx.push(0,i,i+1,k,k+i+1,k+i)
 let g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setIndex(idx);g.computeVertexNormals()
 return solid(obj,g,m)
}
function original(root,m,kind,anim){
 const big=kind===2,small=kind===0
 const box=(o,mat,x,y,z,w,h,d)=>solid(o,new T.BoxGeometry(w,h,d),mat,x,y,z)
 const core=group(root)
 loft(core,m.body,[[-3.48,.13,.07],[-2.72,.42,.2],[-1.4,.58,.36],[.24,.79,.46],[1.5,.71,.39],[2.58,.36,.16]])
 loft(core,m.glass,[[-2.58,.18,.04,.2],[-1.68,.36,.34,.35],[-1.15,.31,.28,.41],[-.58,.31,.06,.43]])
 loft(core,m.deck,[[-.64,.32,.11,.44],[.2,.38,.16,.45],[1.54,.25,.08,.37],[2.42,.09,.03,.22]])
 for(let j=0;j<8;j++)box(core,m.dark,0,.63-j*.014,.13+j*.132,.46-j*.023,.045,.078)
 for(let side of [-1,1]){
  const o=group(root);o.scale.x=side
  // Swept cropped delta wings with inset panels and tip booms.
  const wing=(mat,points,y,depth)=>{
   let shape=new T.Shape(points.map(([x,z])=>new T.Vector2(x,-z)))
   let a=solid(o,new T.ExtrudeGeometry(shape,{depth,bevelThickness:.027,bevelSize:.032,bevelSegments:1}),mat,0,y)
   a.rotation.x=-PI/2;return a
  }
  wing(m.body,[[.42,-1.78],[1.34,-.71],[3.31,small?.06:1.26],[3.43,2.02],[2.89,1.9],[2.06,1.47],[.48,2.04]],-.13,.2)
  wing(m.deck,[[1.41,-.39],[3.15,small?.18:1.26],[3.22,1.7],[1.38,.95]],.09,.028)
  wing(m.dark,[[1.64,.84],[2.81,1.43],[2.5,1.48],[1.65,1.22]],.1,.032)
  wing(m.accent,[[1.65,.07],[2.98,small?.55:1.19],[2.99,small?.63:1.28],[1.65,.16]],.15,.009)
  const pod=group(o,1.06,0,.1)
  loft(pod,m.deck,[[-1.97,.095,.08],[-1.1,.31,.26],[.37,.43,.44],[1.84,.36,.38],[2.19,.32,.29]])
  for(let j=0;j<4;j++)box(pod,m.dark,0,.34+j*.03,-.48+j*.15,.39,.074,.09)
  const fin=group(pod,.14,.26,1.1);fin.rotation.z=.45
  loft(fin,m.body,[[-.67,.06,.04,0],[.39,.085,.6,.43],[.97,.052,.5,.5],[.76,.045,.03,0]])
  box(fin,m.accent,0,1.05,.64,.105,.055,.52)
  const motor=group(pod,0,0,2.12);anim.motors.push(motor)
  for(let [r,z,d,mat] of [[.365,.1,.35,m.dark],[.34,.31,.14,m.deck],[.313,.4,.12,m.dark],[.255,.47,.05,m.jet],[.17,.5,.02,m.hot]]){
   solid(motor,new T.CylinderGeometry(r,r,d,12),mat,0,0,z).rotation.x=PI/2
  }
  for(let j=0;j<3;j++)box(o,m.accent,.55,.38,.04+j*.16,.085,.045,.09)
  let tip=group(o,3.21,0,small?.38:1.25)
  loft(tip,m.body,[[-.78,.044,.036],[-.15,.1,.13],[.7,.1,.09],[.89,.05,.03]])
  box(tip,m.accent,0,.13,0,.07,.035,.36)
  if(big){
   const cargo=group(o,1.99,.04,.22)
   for(let j=0;j<3;j++){
    const z=-1.64+j*1.41
    loft(cargo,m.body,[[z,.45,.42],[z+.1,.56,.5],[z+1.24,.56,.5],[z+1.32,.45,.42]])
    box(cargo,m.deck,0,.52,z+.63,.65,.07,.91)
    box(cargo,m.accent,0,.57,z+.26,.48,.025,.055)
   }
  }
  const leg=group(pod,0,-.2,.56);anim.legs.push(leg)
  box(leg,m.deck,0,-.4,0,.12,.8,.13);box(leg,m.dark,0,-.84,0,.32,.1,.49)
 }
 if(big)root.scale.set(.81,1,1.06)
 if(small)root.scale.set(.95,.88,.85)
}
// Only self-contained binary meshes are used. Never fetch resources from a model.
async function localGeometry(data){
 const v=new DataView(data)
 if(v.getUint32(0,true)!==0x46546c67||v.getUint32(4,true)!==2)throw Error()
 let n=v.getUint32(12,true),doc=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,n)))
 if(doc.buffers?.length!==1||doc.buffers[0].uri||doc.extensionsRequired?.length||!doc.meshes?.length)throw Error()
 if(doc.accessors.reduce((a,b)=>a+b.count,0)>4000000)throw Error()
 for(let k of ['images','textures','materials','animations','extensions','extensionsUsed','skins','cameras'])delete doc[k]
 for(let m of doc.meshes)for(let p of m.primitives){
  delete p.material;delete p.extensions;delete p.targets
  p.attributes={POSITION:p.attributes.POSITION,...(p.attributes.NORMAL!=null?{NORMAL:p.attributes.NORMAL}:{})}
 }
 for(let o of doc.nodes){delete o.skin;delete o.extensions;delete o.camera}
 let text=new TextEncoder().encode(JSON.stringify(doc)),sz=Math.ceil(text.length/4)*4
 let bytes=new Uint8Array(data.byteLength+sz-n),head=new DataView(bytes.buffer)
 bytes.set(new Uint8Array(data,0,20));head.setUint32(8,bytes.length,true);head.setUint32(12,sz,true)
 bytes.fill(32,20,20+sz);bytes.set(text,20);bytes.set(new Uint8Array(data,20+n),20+sz)
 let loader=new GLTFLoader(new T.LoadingManager().setURLModifier(()=>{throw Error()}))
 let asset=(await loader.parseAsync(bytes.buffer,'')).scene
 let b=new T.Box3().setFromObject(asset),d=b.getSize(new T.Vector3()).length()
 if(!(d>.00001&&isFinite(d)))throw Error()
 asset.position.sub(b.getCenter(new T.Vector3()))
 return asset
}
function shell(scene){
 let mat=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.FrontSide,blending:T.AdditiveBlending,
 uniforms:{v:{value:[1,1,1,1]},hit:{value:[0,0,0,0]},tint:{value:new T.Color()},clock:{value:0},mode:{value:4}},
 vertexShader:'varying vec3 pos;varying vec3 norm;void main(){pos=position;norm=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec3 pos;varying vec3 norm;uniform float v[4],hit[4],clock;uniform vec3 tint;uniform int mode;void main(){'+
 'int i=mode==1?0:((mode==2||abs(pos.z)>abs(pos.x))?(pos.z<0.?0:1):(pos.x<0.?2:3));float q=v[i];if(q<=0.) discard;float impulse=hit[i];'+
 'float rim=pow(1.-abs(normalize(norm).z),2.3);vec3 col=q<.3?vec3(1.,.07,.07):q<.6?vec3(1.,.52,.04):tint;'+
 'vec2 p=vec2(atan(pos.x,pos.z)*.95,asin(clamp(pos.y,-1.,1.)))*7.;vec2 s=vec2(1.,1.732);vec2 a=mod(p,s)-s*.5,b=mod(p+s*.5,s)-s*.5;vec2 c=abs(dot(a,a)<dot(b,b)?a:b);'+
 'float hex=smoothstep(.43,.49,max(c.x,dot(c,vec2(.5,.866))));float wave=impulse*pow(.5+.5*cos(19.*pos.y-impulse*14.),3.);'+
 'float light=(q>.001?1.:0.)*(.024+.55*rim+hex*(.052+.24*rim)) + wave*.34;gl_FragColor=vec4(col,light);}'})
 const a=solid(scene,new T.SphereGeometry(1,72,40),mat)
 a.scale.set(4.1,1.98,4.28);a.renderOrder=4
 return a
}
function disposeTree(root,keep=[]){
 let mats=new Set(),geo=new Set()
 root.traverse(o=>{if(o.geometry)geo.add(o.geometry);if(o.material)mats.add(o.material)})
 for(let g of geo)g.dispose()
 for(let m of mats)if(!keep.includes(m))m.dispose()
}
export function create(el){
 const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'})
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-5.7,5.7,3.9,-3.9,.1,60)
 camera.position.set(0,18*Math.sin(35*rad),18*Math.cos(35*rad));camera.lookAt(0,0,0)
 renderer.setSize(888,606,false);renderer.setClearColor(0,0)
 const canvas=renderer.domElement;el.appendChild(canvas)
 let rig=group(scene),body=group(rig),field=shell(rig)
 let light=new T.DirectionalLight(0xe8faff,2.5);light.position.set(-3,7,4);scene.add(light)
 let fill=new T.DirectionalLight(0x73cfff,2);fill.position.set(3,2,-4);scene.add(fill)
 scene.add(new T.HemisphereLight(0xe3f9ff,0x567598,1.32))
 let m={}
 for(let k of ['body','deck','dark','glass'])m[k]=new T.MeshStandardMaterial({flatShading:true,metalness:.26,roughness:.55,side:T.DoubleSide})
 for(let k of ['accent','jet','hot'])m[k]=new T.MeshBasicMaterial()
 m.line=new T.LineBasicMaterial({transparent:true,opacity:.48})
 let info,which='',style='',anim,rev=0,source='',frame,prev=[],hits=[0,0,0,0],stamp=0,loadedAt=0
 let down=null,dragX=0,dragY=0,turn=0,tilt=0,bank=0,gear=0,vtol=0
 const stage=el.parentNode
 stage.onpointerdown=e=>{down=[e.clientX,e.clientY,dragX,dragY];stage.setPointerCapture(e.pointerId)}
 stage.onpointermove=e=>{if(down){dragX=down[2]+(e.clientX-down[0])*.012;dragY=clamp(down[3]+(e.clientY-down[1])*.008,-.68,.68)}}
 stage.onlostpointercapture=()=>{down=null}
 function palette(){
  let tint=new T.Color(info.color),tactical=info.style==='Tactical',wire=info.style==='Wireframe'
  for(let [k,c,f] of [['body',0x7392ac,.33],['deck',0xb6ccdf,.58],['dark',0x102331,.09],['glass',0x246181,.17]]){
   m[k].wireframe=wire
   if(tactical)m[k].color.setHex(c)
   else m[k].color.copy(tint).multiplyScalar(f)
   m[k].emissive.copy(tint).multiplyScalar(tactical?.012:f*.13)
  }
  m.accent.color.copy(tint);m.line.color.copy(tint).lerp(new T.Color(0xffffff),.28)
  m.line.opacity=tactical?.16:wire?0:.57
  field.material.uniforms.tint.value.copy(tint)
 }
 function outline(){
  let meshes=[]
  body.traverse(o=>{if(o.isMesh)meshes.push(o)})
  let vertices=0
  for(let o of meshes){
   if((vertices+=o.geometry.attributes.position.count)>180000)break
   o.add(new T.LineSegments(new T.EdgesGeometry(o.geometry,24),m.line))
  }
 }
 function clear(){
  disposeTree(body,Object.values(m));body.clear();anim={legs:[],motors:[],pivots:[],struts:[]}
 }
 async function build(){
  let ticket=++rev
  clear();source='PROXY';prev=[];hits.fill(0);loadedAt=performance.now()
  turn=tilt=bank=dragX=dragY=gear=vtol=0;down=null
  original(body,m,info.kind,anim);outline()
  if(!info.version)return
  source='LOADING'
  try{
   const r=await fetch('/model',{headers:{'X-Vector':info.key,'X-Model':info.file}})
   if(!r.ok)throw Error()
   let asset=await localGeometry(await r.arrayBuffer())
   if(ticket!==rev){disposeTree(asset);return}
   let holder=new T.Group();holder.add(asset);holder.rotation.y=info.turn*rad
   let size=new T.Box3().setFromObject(holder).getSize(new T.Vector3())
   holder.scale.setScalar(Math.min(6.9/size.x,6.9/size.z,3.5/size.y))
   asset.traverse(o=>{
    if(o.isMesh){
     o.material.dispose();o.material=m.body
     if(!o.geometry.attributes.normal)o.geometry.computeVertexNormals()
    }
   })
   clear();body.add(holder)
   asset.traverse(o=>{
    if(/^vector_vtol/i.test(o.name))anim.pivots.push([o,o.rotation.x])
    if(/^vector_gear/i.test(o.name))anim.struts.push([o,o.scale.y])
    if(/^vector_engine/i.test(o.name)&&o.isMesh)o.material=m.jet
   })
   outline();source='LOCAL GLB';loadedAt=performance.now()
  }catch{if(ticket===rev)source='GLB ERROR · PROXY'}
 }
 function update(p){
  info=p
  let next=[p.file,p.version,p.turn,p.kind].join('|')
  if(next!==which){which=next;build()}
  if(style!==p.style+p.color){style=p.style+p.color;palette()}
  let u=field.material.uniforms
  field.visible=p.show&&[1,2,4].includes(p.faces.length)
  u.mode.value=p.faces.length
  for(let i=0;i<4;i++){
   let v=p.faces[i]||0
   if(!p.reduced&&p.ripple!==false&&prev.length===p.faces.length&&prev[i]-v>.008)hits[i]=1
   u.v.value[i]=v
  }
  prev=p.faces.slice()
  return source
 }
 function render(now){
  if(!el.isConnected)return
  frame=requestAnimationFrame(render)
  if(!info||now-stamp<15||document.hidden)return
  const dt=Math.min(.08,(now-stamp)/1000);stamp=now
  let p=info,amt=p.reduced?0:p.motion/100
  if(!down){dragX=ease(dragX,0,dt,8);dragY=ease(dragY,0,dt,8)}
  const live=now-p.time<460&&p.flying&&!down?amt:0
  bank=ease(bank,-p.roll*12*rad*live,dt,8)
  tilt=ease(tilt,p.pitch*8*rad*live,dt,8)
  turn=ease(turn,-p.yaw*6*rad*live,dt,8)
  rig.rotation.set(tilt+dragY,turn+dragX,bank,'YXZ')
  canvas.dataset.pose=[bank,tilt,turn,dragX,dragY].map(v=>Math.round(v/rad*10)/10).join(',')
  rig.position.z=ease(rig.position.z,p.boost?.11*live:0,dt,6)
  gear=ease(gear,p.gear?1:0,dt,5);vtol=ease(vtol,p.vtol?1:0,dt,5)
  for(let [o,initial] of anim.pivots)o.rotation.x=initial+vtol*PI/2
  for(let [o,initial] of anim.struts)o.scale.y=initial*Math.max(.001,gear)
  for(let o of anim.legs)o.scale.y=Math.max(.01,gear)
  for(let o of anim.motors)o.rotation.x=vtol*PI/2
  m.hot.color.setHex(p.engines?0xf6ffff:0x182838)
  m.jet.color.setHex(!p.engines?0x0a1520:p.quantum?0x755aff:p.boost?0xff9933:0x31dfff)
  let growth=p.reduced?1:clamp((now-loadedAt)/460,0,1)
  body.scale.y=.02+.98*growth
  for(let i=0;i<4;i++)hits[i]=Math.max(0,hits[i]-dt*1.65)
  field.material.uniforms.hit.value=hits
  field.material.uniforms.tint.value.set(p.quantum?'#838cff':p.color)
  renderer.render(scene,camera)
 }
 frame=requestAnimationFrame(render)
 return {update,dispose(){++rev;cancelAnimationFrame(frame);disposeTree(scene);for(let v of Object.values(m))v.dispose();canvas.remove();renderer.dispose();renderer.forceContextLoss()}}
}
