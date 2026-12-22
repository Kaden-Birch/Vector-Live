const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm')
const plan=vm.runInNewContext(fs.readFileSync('atlas_plan.js','utf8')+'\nAtlasPlan',{
 esc:s=>String(s).replaceAll('<','&lt;'),btn:(s,f)=>s+' '+f})
const task={id:1,kind:'task',label:'<svg onload=alert(1)>',remaining:0,state:'Open'}
const t=plan.row(task,1,true,{})
assert.match(t,/Due now/)
assert.doesNotMatch(t,/<svg/)
assert.match(t,/Done/)
assert.match(plan.row({...task,state:'Done'},null,true,{}),/Reopen/)
const monitor={id:2,kind:'level',label:'Shields',field:'shield',state:'Watching'}
assert.match(plan.row(monitor,null,true,{}),/No reading/)
monitor.state='Paused'
assert.doesNotMatch(plan.row(monitor,null,false,{}),/Resume/)
assert.match(plan.row(monitor,null,true,{}),/Resume/)
console.log('Atlas task rendering, missing readings and label escaping passed')
