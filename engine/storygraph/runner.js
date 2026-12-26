'use strict';
const fs = require('node:fs');
const S = require('./storyskip.js');
const G = S.load(JSON.parse(fs.readFileSync(require('node:path').join(__dirname, '../../data/mission-planner/storyflow.json'), 'utf8')));
const targets = require('./targets.json');

function plan(texts, mid) {
  const nodes = targets[mid];
  if (!Array.isArray(nodes)) throw Error('No verified target');
  let error;
  for (const action of ['skip', 'rewind']) {
    for (const node of nodes) {
      try {
        const {texts: changed, report} = S[action](G, texts, node, {dropAhead:true});
        if (mid === 'mtl_wake') Object.assign(changed, S.place(texts, S.START_PLACE[2]).texts);
        const final = {...texts, ...changed};
        const state = S.read(G, final);
        const hit = nodes.find(id => state.active.has(parseInt(id,16)));
        if (!hit) throw Error('The requested mission is not on offer');
        const bad = S.verify(G, changed, texts);
        if (bad.length) throw Error(bad[0]);
        return {changed, node:hit, action, label:report.label, percent:report.totalPct,
          word:S.menuWord(G, 0, report), passes:report.passes.length};
      } catch (e) { error = e; }
    }
  }
  throw error;
}
if (require.main === module) {
  try {
    const {texts,mid} = JSON.parse(fs.readFileSync(0,'utf8'));
    process.stdout.write(JSON.stringify(plan(texts,mid)));
  } catch(e) { process.stdout.write(JSON.stringify({error:e.message})); }
}
module.exports = {plan};
