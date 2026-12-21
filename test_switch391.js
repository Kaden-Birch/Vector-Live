// Exercise the actual dashboard handlers without requiring a display.
const fs=require('node:fs'),assert=require('node:assert/strict')
const html=fs.readFileSync(__dirname+'/panel.html','utf8')
const logic=html.slice(html.indexOf('const browsing391='),html.indexOf('function pick(i)'))
const run=new Function('assert',`
const title=Array(21),pins=[false,false,false],model={ship:{}},modal={close(){}},draw=()=>{}
let mode=0,pages=[6,16,7]
const layouts=[[6,16,7],[16,1,7],[16,2,7],[14,3,8],[6,17,10],[8,5,7]]
const preset353=()=>layouts[mode]
${logic}
function change(next){const old=mode;mode=next;follow391(old)}
pin(1,17);change(0);assert.deepEqual(pages,[6,17,7])
change(1);assert.deepEqual(pages,layouts[1])
browse391(1,15);change(2);assert.deepEqual(pages,layouts[2])
pin(0,4);keep391(0);pin(1,5);change(3);assert.deepEqual(pages,[4,3,8])
release(0);assert.deepEqual(pages,layouts[3])
pins.fill(true);change(4);assert.deepEqual(pages,layouts[3])
toggle();assert.deepEqual(pages,layouts[4])
for(const context of [5,0,1,2,3]){pin(0,-1);pin(1,16);pin(2,3);change(context);assert.deepEqual(pages,layouts[context])}
`)
run(assert)
console.log('Automatic preset switching passed')
