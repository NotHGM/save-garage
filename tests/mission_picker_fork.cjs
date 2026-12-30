const fs=require('node:fs'), assert=require('node:assert/strict');
const js=fs.readFileSync(require('node:path').join(__dirname, '../ui/app.js'),'utf8');
const body=js.slice(js.indexOf('  let msCheckpoint = null;'),js.indexOf('  const msPct ='));
const S={state:{selectionId:'test'},missions:{slot:{missions:[{id:'first',title:'First',chapter:1}],graphTargets:['first'],ps5Picker:true,known:true,library:[]}}};
const render=Function('S','esc','dirty',body+'\n return msCheckpointPanel;')(S,String,()=>false);
for(const localEdit of [false,true]){
 S.state.localEdit=localEdit;
 const html=render({file:'slot'});
 assert.match(html,/Prepare mission/);assert.match(html,/data-ms-graph-risk/);
 assert.equal(html.includes('Switch story checkpoint'),localEdit)
}
S.state.localEdit=false;S.missions.slot.ps5Picker=false;
assert.doesNotMatch(render({file:'slot'}),/Prepare mission/);
assert.ok(js.includes('${msCheckpointPanel(s)}'));
console.log('PS5 and local picker render, ineligible slot hidden');