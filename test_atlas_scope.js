const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict')
const scope=vm.runInNewContext(fs.readFileSync('atlas_scope.js','utf8')+'\nAtlasScope',{esc:s=>String(s).replaceAll('<','&lt;')})
const card=sections=>scope.render({sections,source:'Replay'})
const metric={label:'Hull',current:45,unit:'%',stats:{low:45,high:45,net:0},points:[[10,45],[5,45],[0,45]]}
const chart=card([{kind:'trend',title:'Systems',seconds:10,items:[metric]}])
assert.match(chart,/<polyline/)
assert.doesNotMatch(chart,/NaN|Infinity/)
const other=card([{kind:'timeline',events:[{ageSeconds:4,event:'Hit'}],observedSeconds:8},
 {kind:'incident',title:'Hit',age:4,items:[{label:'Shields',before:70,atEvent:20}]},
 {kind:'market',title:'UEX',units:'aUEC',rows:[{terminal:'<img onerror=alert(1)>',unitPrice:200,age:'unknown'}]},
 {kind:'change',items:[['Hull',-25]],seconds:30}])
assert.match(other,/70 → 20%/)
assert.match(other,/&lt;img/)
assert.doesNotMatch(other,/<img|NaN|Infinity/)
console.log('Atlas plots, comparisons and escaped provider labels passed')
