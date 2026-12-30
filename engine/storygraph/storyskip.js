// storyskip.js - the story skip: moves a save's story flow to a target (a mission on offer, the start of a chapter, the end)
// the way the game's flow runner would, and writes what the game writes beside it. No Node or DOM dependency: the editor
// page loads it as a global, Node with require(). Data: storyflow.json (research/pso/storyflow_build.py).
//   const G = StorySkip.load(blob)
//   StorySkip.skip(G, texts, target, opts)  -> { texts: {blockHashHex: newText} (changed blocks only), report }
//   StorySkip.complete(G, texts, node, code) -> same shape: one on-offer mission's result, then the flow settles
//   StorySkip.missions(G, texts)            -> every mission in flow order with its state in this save
//   StorySkip.menuWord(G, word, report)      -> the load menu's header word (blob 0 +0x154) after a skip
//   StorySkip.aheadOf(G, state)              -> completion records ahead of the story (added by hand; see aheadOf)
//   StorySkip.rewind(G, texts, target, opts) -> like skip, for a target the story is already past (see unwind)
//   StorySkip.read(G, texts) / verify(G, texts) / play(...) for tests
// texts = { '<block hash hex>': block text } for at least ScriptFlow d9851844, ScriptGameCompletion 5299e475, ContentTags
// 8496351d, ScriptContentPersistent c5c89169, Discovery 940e954d, Stats_2 0635cbd9. Only these blocks are ever changed,
// and with opts.place also PlayerPed e528fe31 and ScriptInitialSpawn ec2a7ce9 (see place).
// target = content node hex ('A03CE927') | mission id ('mtl_wake') | 'chapter N' | 'end'.
// opts = { passTarget: deliver the target mission's result too, ending: 'A' | 'B' (Protective Custody code 0 / 1),
//          epilogue: pass the last 'The End of the Road' after the end (default true for 'end'),
//          dropAhead: remove completion records still ahead of the story after the skip (aheadOf; complete() takes it too),
//          place: for 'chapter 2', also make Lucia the active character and put her at the chapter's own start spot }
// Model (all in research/pso): the runner is runner_sim.Runner (rules R1-R15, behaviours from flowfacts) plus the dd87b432
// holder-token rule (fullchain.md 2); the planner is fullchain's goalsim (each step: what the next chain step still needs;
// every world push on that way and ONE content result) plus R16 (a list-B race goes to the world side, raceFirst); the
// writer follows findings/savetruth.md 6. Numbers stay lossless
// (JSON.rawJSON), and a block that does not round-trip is refused.
const StorySkip = (() => {
'use strict';
const joaat = s => {
  let h = 0;
  for (const c of new TextEncoder().encode(s.toLowerCase())) { h = (h + c) >>> 0; h = (h + (h << 10)) >>> 0; h = (h ^ (h >>> 6)) >>> 0; }
  h = (h + (h << 3)) >>> 0; h = (h ^ (h >>> 11)) >>> 0; return (h + (h << 15)) >>> 0;
};
const PORT_WORDS = ['read', 'option4', 'received', 'unlocked', 'continue', 'option3', 'completed', 'activated', 'fail', 'option1', 'option2', 'pass', 'option5'];
const PORT = Object.fromEntries(PORT_WORDS.map(w => [w, joaat(w)]));
const PORT_BIT = new Map(PORT_WORDS.map((w, i) => [PORT[w], 1 << i]));   // f_38BB2B: port -> fired-mask bit
const PORT_NAME = new Map(PORT_WORDS.map(w => [PORT[w], w]));
const NOT_FOLLOWED = new Set([PORT.option4, PORT.option5]);   // ports missing from the cancel walk f_A07E6
const RELAY = 'a46faa0e', NJOIN = 'd65a6753', AND = '1868b8dd', HOLDER = 'dd87b432', GUIDNODE = '587765de';
const PASS_TYPES = new Set(['8c92cd03', '7706f79a', 'c0d84a70', 'aa9ac97d', '887a8613', '62b83456', '0a09362e', '530aa6e3', '33112d05', 'a1726db3']);
const CONTENT = new Set(['35d4c724', '5ccd7730', '16a2ba4b', '3a48571f', 'b5dacfe6']);
const TOKEN_TEST = 'cda832e2', FLAG_TEST = '8bc1ed56';
const COMP_TOKEN = { '04d39f78': true, 'f3c54a39': false };   // component holds when its token is present / absent
const WORLD_MODES = new Set(['wait', 'soon', 'async']);
const INF = 1e9, C_PASS = 100, C_PUSH = 1, C_HOLD = 1000;
const MISSION_KINDS = new Set(['storymission', 'contactmission', 'charactermission', 'flowtask']);
const OFFER_KINDS = new Set(['storymission', 'contactmission', 'charactermission']);
const BLOCK = { flow: 'd9851844', comp: '5299e475', tags: '8496351d', cp: 'c5c89169', disc: '940e954d', stats: '0635cbd9' };
const STORY = '5b5eeffe', FLOW_VERSION = 4099, FLOW_ID = 0x5b5eeffe;
const DONE_BIT = 0x80, OFFER = 0x140, OFFERED_DONE = 0x1c0;
const hx = n => (n >>> 0).toString(16).padStart(8, '0'), HX = n => hx(n).toUpperCase();
const s32 = h => (typeof h === 'string' ? parseInt(h, 16) : h) | 0;
const bySigned = (a, b) => s32(a) - s32(b);

// ------------------------------------------------------------------------------------------------ data
function load(blob) {
  const ids = blob.ids, ports = blob.ports.map(p => parseInt(p, 16)), n = new Map();
  blob.rows.forEach(([ti, max, comps, out], i) => {
    const po = new Map();
    for (const [pi, a, b] of out) po.set(ports[pi], [a.map(k => ids[k]), b.map(k => ids[k])]);
    n.set(ids[i], { id: ids[i], type: blob.types[ti], max, comps: comps.map(c => blob.ctypes[c]), ports: po, inc: [] });
  });
  for (const x of n.values()) for (const [p, [a]] of x.ports) for (const t of a) {
    const y = n.get(t); if (y && !y.inc.some(([s, q]) => s === x.id && q === p)) y.inc.push([x.id, p]);
  }
  for (const x of n.values()) x.inc.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const col = c => new Map(Object.entries(c || {}).map(([k, v]) => [ids[+k], v]));
  const P = Object.fromEntries(Object.entries(blob.props).map(([k, c]) => [k, col(c)]));
  const cprops = {};
  for (const [nm, c] of Object.entries(blob.cprops)) cprops[nm] = new Map(Object.entries(c).map(([k, v]) => { const [i, j] = k.split(':'); return [i + ':' + ids[+j], v]; }));
  const tok = new Map(Object.entries(blob.tok).map(([k, v]) => [ids[+k], new Map(Object.entries(v).map(([p, t]) => [parseInt(p, 16), t]))]));
  const content = new Map(Object.entries(blob.content).map(([k, v]) => [ids[+k], v]));
  const G = { n, P, cprops, tok, content, beh: blob.beh, names: blob.names, alias: blob.alias, filt: new Set(blob.filt),
    backfill: blob.backfill, oceanBeach: new Set(blob.oceanBeach), statFreeze: blob.statFreeze, noDiscovery: new Set(blob.noDiscovery),
    guid: col(blob.guid), chapters: blob.chapters, end: parseInt(blob.end, 16), epilogue: parseInt(blob.epilogue, 16),
    finalMission: parseInt(blob.finalMission, 16), stateful: blob.stateful, root: ids[blob.root], menuIndex: blob.menuIndex || {}, start: blob.start || null, awards: blob.awards || {} };
  G.chain = blob.chain.map((s, i) => ({ ...s, i, ids: s.nodes.map(h => parseInt(h, 16)) }));
  G.missions = blob.missions.map(m => ({ ...m, id32: parseInt(m.node, 16) }));
  G.byNode = new Map(G.missions.map(m => [m.id32, m]));
  G.need = new Map();
  for (const x of n.values()) {
    const k = x.inc.length, ced = P.ced85689.get(x.id);
    G.need.set(x.id, x.type === AND ? Math.max(1, Math.min(k, x.max)) : x.type === NJOIN ? Math.max(1, Math.min(k, ced === undefined ? 1 : ced)) : 1);
  }
  G.holderTok = new Map([...n.values()].filter(x => x.type === HOLDER && P['7bf6dc5f'].get(x.id)).map(x => [x.id, P['7bf6dc5f'].get(x.id)]));
  G.setTok = new Set([...[...n.values()].filter(x => x.type === 'fea4e5f0').map(x => P['6e4a88bf'].get(x.id)).filter(Boolean),
    ...[...tok.values()].flatMap(m => [...m.values()].flat())]);   // tokens some other writer than a holder sets
  return G;
}
const ty = (G, x) => G.n.get(x).type;
const mode = (G, x) => (G.beh[ty(G, x)] || {}).mode;
const title = (G, x) => { const c = G.content.get(x); const t = c && G.names[c[0]]; return t ? (t[0] ? t[0] + ' ' : '') + '"' + (t[1] || c[0]) + '"' : HX(x); };

// ------------------------------------------------------------------------------------------------ runner (runner_sim.Runner + HRunner)
class Runner {
  constructor(G, active, finished, tokens, flags) {
    this.G = G; this.active = new Map([...active].map(([k, v]) => [k, [...v]])); this.finished = new Set(finished);
    this.tokens = new Set(tokens); this.flags = new Map(flags);
    this.linkq = []; this.evq = []; this.pending = new Map(); this.log = [];
  }
  post(node, port = 0, kind = 0, flag = 0) {   // v30 PostNodeEvent: dedupe, then enqueue
    for (const e of this.evq) {
      if (e[0] === node && e[1] === kind && e[2] === port && e[3] === flag) return false;
      if (e[0] === node && (e[1] === 0 || e[1] === 2)) return false;
    }
    this.evq.push([node, kind, port, flag]); return true;
  }
  tick() {   // v6 Tick without the budget: links first, then one event
    for (;;) {
      if (this.linkq.length) this._propagate();
      else if (this.evq.length) { const e = this.evq.shift(); if (!this.finished.has(e[0])) this._event(...e); }
      else break;
    }
  }
  _pend(t, d) { const c = (this.pending.get(t) || 0) + d; if (c <= 0) this.pending.delete(t); else this.pending.set(t, c); }
  _propagate() {   // f_7FF57F: list A targets, then list B targets
    const [node, port, from] = this.linkq[0], l = this.G.n.get(node)?.ports.get(port) || [[], []];
    for (const t of l[0].slice(from)) this._activate(t);
    for (const b of l[1]) if (!this.finished.has(b)) this._cancel(b);
    this.linkq.shift();
    if ((this.pending.get(node) || 0) <= 1) this.pending.delete(node); else this._pend(node, -1);
  }
  _activate(t) {   // f_7B892A
    if (this.active.has(t)) return this._reactivate(t);
    if (this.finished.has(t)) return;
    const n = this.G.n.get(t); if (!n) return;
    let pt = false, mark = false;
    if (!n.comps.length) {
      if (n.type === RELAY) pt = true;
      else if (n.type === NJOIN) { const j = this.G.P.ced85689.get(t); if (j !== undefined && j <= 1) pt = mark = true; }
    }
    if (pt || PASS_TYPES.has(n.type)) {
      this.log.push(['pass', t]); this.linkq.push([t, PORT.continue, 0]); this._pend(t, 1);
      if (mark && n.max > 1) { this.finished.add(t); this.log.push(['finished', t, 'join']); }
      return;
    }
    this.active.set(t, [1, 0]); this.log.push(['activated', t]); this._behave(t);
  }
  _reactivate(t) {   // f_31CCA1
    const a = this.active.get(t);
    if (a[0] >= this.G.n.get(t).max) return;
    a[0]++; this.log.push(['count', t, a[0]]); this._behave(t);
  }
  _behave(t) {   // T18648 (N-of-M join) / T27261 (AND); everything else by its decoded Execute
    const n = this.G.n.get(t);
    if (n.comps.length && !this._componentsHold(t, n)) return;   // R12: the executor holds it
    const [count, mask] = this.active.get(t);
    if (n.type === NJOIN) {
      const j = this.G.P.ced85689.get(t);
      if (mask > 0) this.post(t, 0, 3); else if (j !== undefined && count >= j) this.post(t, PORT.continue, 3);
    } else if (n.type === AND) {
      if (count === n.max) this.post(t, PORT.continue, 0); else if (count > n.max) this.post(t, 0, 2);
    } else this._execute(t, n);
  }
  _componentsHold(t, n) {   // only token conditions and zero timers can be decided offline; the rest waits for the world
    for (let i = 0; i < n.comps.length; i++) {
      const c = n.comps[i], cp = nm => this.G.cprops[nm]?.get(i + ':' + t);
      if (c === '8e38e8ea') {
        const h = ['hours', 'minutes', 'seconds'].map(cp);
        if (h.includes(undefined) || h[0] * 3600 + h[1] * 60 + h[2] > 0) return false;
        continue;
      }
      const want = COMP_TOKEN[c], tok = want === undefined ? undefined : cp('6e4a88bf');
      if (want === undefined || tok === undefined || this.tokens.has(tok) !== want) return false;
    }
    return true;
  }
  _execute(t, n) {
    const e = this.G.beh[n.type]; if (!e) return;
    const P = nm => this.G.P[nm].get(t);
    let m = e.mode, ports = e.ports.map(joaat);
    if (n.type === 'fea4e5f0' && P('6e4a88bf')) this.tokens.add(P('6e4a88bf'));
    if (n.type === '933d1311' && P('e9806307') !== undefined) this.flags.set(P('e9806307'), !!P('1e720953'));
    if (n.type === HOLDER && P('7bf6dc5f')) this.tokens.add(P('7bf6dc5f'));
    if (m === 'soon' && P('0c00c098')) m = 'wait';   // the player must read / view it
    if (m === 'branch') {
      let port;
      if (n.type === FLAG_TEST) port = this.flags.get(P('e9806307')) ? PORT.option2 : PORT.option1;
      else if (n.type === TOKEN_TEST) port = this.tokens.has(P('6e4a88bf')) ? PORT.option2 : PORT.option1;
      else { port = PORT.option1; this.log.push(['guess', t, port]); }   // game state not modelled
      return this.post(t, port, 0);
    }
    if (['pass', 'instant', 'async', 'soon'].includes(m)) {
      if (!ports.length) ports = [[...n.ports.keys()][0] || 0];
      return this.post(t, ports[0], 0);
    }
    for (const p of e.kind1) {   // wait types that fire ports at once (kind 1)
      if (n.type === '8ea8f71f' && !P({ unlocked: '98bab591', activated: 'e64e0807' }[p])) continue;
      this.post(t, joaat(p), 1);
    }
  }
  _exit(node) { this.active.delete(node); this.log.push(['exit', node]); }
  _event(node, kind, port) {   // f_7B7D8D
    const a = this.active.get(node); if (!a) return;
    const mx = this.G.n.get(node).max;
    if (kind === 0) this._exit(node);
    else if (kind === 1) { /* stays active */ }
    else if (kind === 2 || (kind === 3 && !(a[1] > 0) && port === 0)) { if (a[0] >= mx) this._exit(node); }
    else if (kind === 3) {
      if (a[0] < mx) { this.active.delete(node); if (!this.finished.has(node)) { this.finished.add(node); this.log.push(['finished', node, 'kind3']); } }
      this._exit(node);
    }
    if (port === 0) return;
    const bit = PORT_BIT.get(port) || 0;
    if ((a[1] & bit) === bit) return;   // already fired (or an unknown port)
    a[1] |= bit; this.log.push(['fire', node, port]); this.linkq.push([node, port, 0]); this._pend(node, 1);
  }
  _downstream(node) {   // f_7B84EE + T10966.v4: everything below over list A; joins stop the walk (preorder, as the recursion)
    const out = new Set(), stack = [[node, this._targets(node), 0]];
    while (stack.length) {
      const f = stack[stack.length - 1];
      if (f[2] >= f[1].length) { stack.pop(); continue; }
      const t = f[1][f[2]++], tn = this.G.n.get(t);
      if (!tn || tn.type === NJOIN || out.has(t)) continue;
      out.add(t); stack.push([t, this._targets(t), 0]);
    }
    return out;
  }
  _targets(node) { const n = this.G.n.get(node); return n ? [...n.ports].filter(([p]) => !NOT_FOLLOWED.has(p)).flatMap(([, [a]]) => a) : []; }
  _cancel(b) {   // list B target: cancel it and everything downstream; a dd87b432 holder that ends loses its token
    const holders = () => [...this.active.keys()].filter(x => this.G.n.get(x).type === HOLDER);
    const before = holders();
    if (this.active.delete(b)) this.log.push(['cancel', b, 'B target']);
    if (!this.finished.has(b)) { this.finished.add(b); this.log.push(['finished', b, 'B target']); }
    for (const d of this._downstream(b)) {
      const fin = this.G.n.get(d).type === AND || this.pending.has(d);
      if (this.active.delete(d)) this.log.push(['cancel', d, 'downstream']);
      if (fin) { if (!this.finished.has(d)) { this.finished.add(d); this.log.push(['finished', d, 'downstream']); } }
      else this.log.push(['removed', d]);
    }
    const gone = before.filter(x => !this.active.has(x)); if (!gone.length) return;
    const keep = new Set(holders().map(x => this.G.P['7bf6dc5f'].get(x)));
    for (const x of gone) {
      const t = this.G.P['7bf6dc5f'].get(x);
      if (t && !keep.has(t) && this.tokens.has(t)) { this.tokens.delete(t); this.log.push(['untoken', x, t]); }
    }
  }
}

// ------------------------------------------------------------------------------------------------ planner (goalsim.Search)
const EMPTY = new Map();
class Search {
  constructor(G, r, prefer) { this.G = G; this.r = r; this.prefer = prefer || new Map(); this.memo = new Map(); this.stack = new Set(); }
  kind(x) {
    const t = ty(this.G, x), m = mode(this.G, x);
    if (CONTENT.has(t)) return 'content';
    if (t === AND) return 'and';
    if (t === NJOIN) return 'merge';
    if (t === TOKEN_TEST || t === FLAG_TEST) return 'cond';
    if (this.G.n.get(x).comps.length || WORLD_MODES.has(m)) return 'world';
    if (m === 'hold') return 'hold';
    if (m === 'branch') return 'branch';
    return 'auto';   // instant / pass: fires by itself on activation
  }
  fireCost(x, p) {   // extra cost, once x is active, to make it fire p, and the action that does it
    const k = this.kind(x), n = this.G.n.get(x);
    if (p !== null && !n.ports.has(p)) return [INF, null];
    if (k === 'content') return this.prefer.has(x) && p !== this.prefer.get(x) ? [INF, null] : [C_PASS, 'pass'];
    if (k === 'world') return [C_PUSH, 'push'];
    if (k === 'hold') return [C_HOLD, 'hold'];
    if (k === 'cond') {
      if (p === null) return [0, null];
      const on = n.type === TOKEN_TEST ? this.r.tokens.has(this.G.P['6e4a88bf'].get(x) || 0) : !!this.r.flags.get(this.G.P.e9806307.get(x) || 0);
      return (p === PORT.option2) === on ? [0, null] : [INF, null];
    }
    if (k === 'branch') return p === null || p === PORT.option1 ? [0, null] : [C_HOLD, 'branch'];
    if (k === 'and' || k === 'merge') return [0, null];
    const ports = ((this.G.beh[n.type] || {}).ports || []).map(joaat);
    const nat = ports.length ? ports[0] : n.ports.size ? [...n.ports.keys()][0] : null;
    return p === null || p === nat || !ports.length ? [0, null] : [INF, null];
  }
  need(x, p = null) {   // [cost, Map(node -> [port, action])] to make x fire p (p null: become active)
    const key = x + ':' + p;
    if (this.memo.has(key)) return this.memo.get(key);
    if (this.stack.has(key)) return [INF, EMPTY];
    this.stack.add(key);
    const res = this._need(x, p);
    this.stack.delete(key);
    this.memo.set(key, res);   // shortcut: a result cut by a graph cycle is kept too (exact version is exponential); goals are near
    return res;
  }
  _need(x, p) {
    const r = this.r, G = this.G;
    if (r.finished.has(x)) return [INF, EMPTY];
    const k = this.kind(x);
    if (r.active.has(x)) {
      if (p === null) return [0, EMPTY];
      if (k === 'and' || k === 'merge') return this.inputs(x, Math.max(0, (k === 'merge' ? G.need.get(x) : G.n.get(x).max) - r.active.get(x)[0]));
      const [c, act] = this.fireCost(x, p);
      return c >= INF ? [INF, EMPTY] : [c, act ? new Map([[x, [p, act]]]) : EMPTY];
    }
    const [ca, A] = this.inputs(x, k === 'and' ? G.n.get(x).max : k === 'merge' ? G.need.get(x) : 1);
    if (ca >= INF) return [INF, EMPTY];
    if (p === null) return [ca, A];
    return [Math.min(INF, ca + this.fireCost(x, p)[0]), A];
  }
  inputs(x, n) {
    if (n <= 0) return [0, EMPTY];
    const opts = [];
    for (const [s, p] of this.G.n.get(x).inc) { const [c, A] = this.need(s, p); if (c < INF) opts.push([c, s, A]); }
    if (opts.length < n) return [INF, EMPTY];
    opts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let tot = 0; const A = new Map();
    for (const [c, , a] of opts.slice(0, n)) { tot += c; for (const [k, v] of a) A.set(k, v); }
    return [tot, A];
  }
}

const choosePort = (G, x, prefer) => prefer && prefer.has(x) ? prefer.get(x)
  : [...G.n.get(x).ports.keys()].sort((a, b) => (a !== PORT.completed) - (b !== PORT.completed) || (a !== PORT.option1) - (b !== PORT.option1) || a - b)[0];
function resultCode(G, x, p) {   // R10: 35d4c724 has one result; else option(code + 1)
  if (ty(G, x) === '35d4c724') return 0;
  for (let i = 0; i < 5; i++) if (PORT['option' + (i + 1)] === p) return i;
  throw new Error(`port ${hx(p)} of ${HX(x)} is no result port`);
}
const resultPort = (G, x, code) => ty(G, x) === '35d4c724' && code === 0 ? PORT.completed : PORT['option' + (code + 1)];
function deliver(G, r, x, code) {   // 'flow pass NODE CODE' (skipdrive.apply_line): the result tokens, then the port
  if (!r.active.has(x)) throw new Error(`${HX(x)} is not active: the runner would ignore its result`);
  const port = resultPort(G, x, code);
  for (const t of G.tok.get(x)?.get(port) || []) r.tokens.add(t);
  r.post(x, port, 0);
}

// R16 (race): a result that lets an instant node cancel (list B) a world node which, firing, would cancel that node in turn: the
// game's world wins that race in play (keep-v117 .. CHAPTER2: timer B3806E76 and message 1A8666A0 fired and ended BDCE1EA0, which
// Home Sweet Home's result reaches; else texts toward Maritime Disputes die). When the world node can fire by world pushes alone
// (no result, hold or stateful gate), those pushes go first. Tried on a copy of the runner; each push at most once.
function raceFirst(G, r, Sr, x, p, done) {
  const c = new Runner(G, r.active, r.finished, r.tokens, r.flags);
  deliver(G, c, x, resultCode(G, x, p)); c.tick();
  const fired = new Set(c.log.filter(e => e[0] === 'pass' || e[0] === 'fire').map(e => e[1])), acts = new Map();
  for (const [what, b, how] of c.log) {
    if (what !== 'finished' || how !== 'B target' || r.finished.has(b) || Sr.kind(b) !== 'world') continue;
    for (const [q, [, l]] of G.n.get(b).ports) {
      if (!l.some(y => fired.has(y) && Sr.kind(y) === 'auto')) continue;
      const [cost, A] = Sr.need(b, q);
      if (cost >= C_PASS || [...A].some(([k, [v, a]]) => a !== 'push' || G.stateful[ty(G, k)] || done.has(k + ':' + v))) continue;
      for (const [k, v] of A) acts.set(k, v);
    }
  }
  for (const [k, [v]] of acts) done.add(k + ':' + v);
  return [...acts];
}

// The goal-directed play (goalsim.run): from state S toward `targets` (done when one is activated) along `chain`.
// `runner` / `prev` continue an earlier play (replay delivers its results one after the other).
function play(G, S, { targets, chain = [], prefer, maxSteps = 3000, epilogue = false, runner, prev } = {}) {
  const r = runner || new Runner(G, S.active, S.finished, S.tokens, S.flags);
  r.tick();
  const order = new Map(); chain.forEach((s, i) => s.ids.forEach(x => order.set(x, i)));
  const tset = new Set(targets), raced = new Set(), out = { passes: [], pushes: [], holds: [], ran: [], markers: [], ...(prev || {}), stall: null, done: false, steps: 0 };
  const holderCh = new Map(G.chapters.map(c => [parseInt(c.holder, 16), c.n]));
  let chapter = Math.max(prev ? prev.chapter : 0, ...[...r.active.keys()].map(x => holderCh.get(x) || 0)), seen = r.log.length, n = 0, hit = null;
  const scan = () => {
    for (const [what, node] of r.log.slice(seen)) {
      if (what === 'activated' && holderCh.has(node)) { chapter = Math.max(chapter, holderCh.get(node)); out.markers.push([n, HX(node), 'chapter ' + holderCh.get(node)]); }
      if (what === 'activated' && ty(G, node) === GUIDNODE) out.ran.push(node);
      if (tset.has(node) && (what === 'activated' || what === 'pass') && hit === null) hit = node;
    }
    seen = r.log.length;
  };
  const pass = (x, p, why) => {
    const code = resultCode(G, x, p);
    out.passes.push({ step: n, node: HX(x), code, port: PORT_NAME.get(p), title: title(G, x), chapter, why });
    deliver(G, r, x, code);
  };
  for (n = 1; n <= maxSteps; n++) {
    scan();
    if (hit === null) for (const t of tset) if (r.active.has(t)) { hit = t; break; }
    if (hit !== null) { out.done = true; break; }
    const Sr = new Search(G, r, prefer), passed = new Set(out.passes.map(q => q.node));
    let goal = null;
    for (const s of chain) {
      if (s.ids.some(x => passed.has(HX(x))) || s.ids.every(x => r.finished.has(x))) continue;
      let best = null;
      for (const x of s.ids) { const [c, A] = Sr.need(x); if (!best || c < best[0]) best = [c, A, x]; }
      if (best[0] < INF) { goal = [s.title, best]; break; }
    }
    if (!goal) {   // no chain step left: the cheapest target
      let best = null;
      for (const t of tset) { const [c, A] = Sr.need(t); if (!best || c < best[0]) best = [c, A, t]; }
      goal = ['target', best];
    }
    let [cost, A, gx] = goal[1];
    if (r.active.has(gx) && CONTENT.has(ty(G, gx))) A = new Map([[gx, [choosePort(G, gx, prefer), 'pass']]]);
    if (cost >= INF || !A.size) { out.stall = `the next step ${goal[0]} (${HX(gx)}) cannot be reached from this state`; break; }
    let acts = [...A].filter(([, [, a]]) => a !== 'pass');
    const ps = [...A].filter(([, [, a]]) => a === 'pass').sort((a, b) => (order.get(a[0]) ?? 1e6) - (order.get(b[0]) ?? 1e6) || a[0] - b[0]);
    if (ps.length) acts.push(ps[0]);
    const race = ps.length ? raceFirst(G, r, Sr, ps[0][0], ps[0][1][0], raced) : [];
    if (race.length) { acts = race; goal[0] = 'race before ' + title(G, ps[0][0]); }
    for (const [x, [p, a]] of acts) {
      if (a === 'pass') { pass(x, p, goal[0]); continue; }
      const nd = G.n.get(x);
      (a === 'push' ? out.pushes : out.holds).push({ step: n, node: HX(x), port: PORT_NAME.get(p) || hx(p), type: nd.type, comps: nd.comps, chapter, why: goal[0] });
      r.post(x, p, 0);
    }
    r.tick();
  }
  scan(); out.steps = n;
  if (out.done && epilogue && r.active.has(G.epilogue)) { n++; pass(G.epilogue, choosePort(G, G.epilogue, prefer), 'epilogue'); r.tick(); scan(); }
  out.hit = hit; out.chapter = chapter;
  return { r, out };
}

// ------------------------------------------------------------------------------------------------ the save blocks
const parse = t => JSON.parse(t, (k, v, x) => typeof v === 'number' ? JSON.rawJSON(x.source) : v);
const num = v => v !== null && typeof v === 'object' && 'rawJSON' in v ? Number(v.rawJSON) : v;
const unwrap = o => { const w = Object.values(Object.values(o)[0])[0]; return w['$0x45a134ec'] || w; };
const dat = v => v['$data'].slice(2);
function statRows(o) {   // Stats_2: per value type parallel arrays (name, sub key, scope, value) -> 'name.sub@scope'
  const [A, B, S] = ['$0x50983a95', '$0x592f1d24', '$0xe93457ea'].map(k => (o[k]['$data'] || []).map(v => hx(num(v))));
  const rows = new Map();
  for (const [g, v] of Object.entries(o)) {
    if (!v || !v['$0x92f37a48']) continue;
    const [a, b, s] = ['$0x92f37a48', '$0x4d20ff5b', '$0x46be9d78'].map(k => v[k]['$data'] || []);
    const val = v['$0x450ce2f0']['$data'] || v['$0x450ce2f0'];
    for (let i = 0; i < a.length; i++) {
      const key = `${A[num(a[i])]}.${B[num(b[i])]}@${S[num(s[i])]}`;
      if (!rows.has(key)) rows.set(key, { arr: val, i, v: num(val[i]) });
    }
  }
  return rows;
}
function open(texts) {
  if (typeof JSON.rawJSON !== 'function') throw new Error('this browser cannot edit the story losslessly (no JSON.rawJSON)');
  const B = {};
  for (const [k, h] of Object.entries(BLOCK)) {
    const t = texts[h]; if (t === undefined) throw new Error('the save has no block ' + h);
    const o = parse(t);
    if (JSON.stringify(o) !== t) throw new Error(`block ${h} does not round-trip`);
    B[k] = { o, body: unwrap(o) };
  }
  return B;
}
function stateOf(B) {
  const fl = B.flow.body['$0xb1c573d9'], st = statRows(B.stats.body);
  const hdr = fl['$0x34a340f1'];
  const version = num(hdr['$0x53149a19']);
  const ps5Layout = version === 4101 && num(hdr['$0x0b7eba0f']) === 4101 &&
    hdr['$0x35500787'] === true && hdr['$0x8ef931f5'] === true &&
    fl['$0xaabfe8db'].every(r => Object.keys(r).length === 3 &&
      ['$0xe30a73b2', '$0xfd24cf9c', '$0x7c27f103'].every(k => k in r)) &&
    fl['$0xe528edb8'].every(r => Object.keys(r).length === 1 && '$0xe30a73b2' in r);
  if ((version !== FLOW_VERSION && !ps5Layout) || (num(hdr['$0xe30a73b2']) >>> 0) !== FLOW_ID)
    throw new Error('Unsupported ScriptFlow layout (version ' + version + ').');
  return {
    active: new Map(fl['$0xaabfe8db'].map(e => [num(e['$0xe30a73b2']) >>> 0, [num(e['$0xfd24cf9c']), num(e['$0x7c27f103'] ?? 0)]])),
    finished: new Set(fl['$0xe528edb8'].map(e => num(e['$0xe30a73b2']) >>> 0).filter(x => x !== 0)),
    guids: fl['$0x93206268'].map(g => g['$0x7ba4461c']['$data']),
    tokens: new Set(B.tags.body['$0x87fcfc4b'].map(e => parseInt(dat(e['$0x964561c1']), 16))),
    flags: new Map(B.cp.body['$0x7e28a2a9'].map(e => [parseInt(dat(e['$0x6098a50e']), 16), !!num(e['$0xf4e53011'])])),
    completions: B.comp.body['$0x7ed0c5af'].map(e => dat(e['$0xea0ddfb4'])),
    ctype: new Map(B.comp.body['$0x7ed0c5af'].map(e => [dat(e['$0xea0ddfb4']), num(e['$0x56a4ee91'])])),
    disc: new Map(B.disc.body['$0xe7c7e525'].map(e => [dat(e['$0xacec22be']), num(e['$0x56df0684'])])),
    order: B.disc.body['$0x84a65919'].map(dat),
    stat702: hx(st.get(`702d5a0c.00000000@${STORY}`)?.v ?? 0),
  };
}
const read = (G, texts) => stateOf(open(texts));

// What the pass hook T3985.v7 inserts for one passed content name (savetruth.md 4, saverules 'completion' / 'stat702').
const OCEAN_ADDS = ['f17f1279', 'ae78970f', '3ad0562c', 'c90e04b5'];
function hook(G, comp, stat, c) {
  const have = new Set(comp), add = h => { if (!have.has(h)) { have.add(h); comp.push(h); } };
  if (!G.filt.has(c) || have.has(c)) return stat;
  add(c);
  if (stat !== c && stat !== G.statFreeze) stat = c;
  for (const h of G.backfill[c] || []) add(h);
  if (G.oceanBeach.has(c)) {
    add('f17f1279');
    if (!have.has('de5b4ebf')) add('ae78970f');
    if (!have.has('d3fdd3be')) add('3ad0562c');
    add('c90e04b5');
  }
  return stat;
}

// Writes the runner's end state and the pass side effects into the blocks; returns the changed texts and the report.
function write(G, texts, B, S0, r, out, why, { ahead = new Set(), drop = false } = {}) {
  const fl = B.flow.body['$0xb1c573d9'];
  const act = [...r.active].sort((a, b) => (a[0] | 0) - (b[0] | 0));
  fl['$0xaabfe8db'] = act.map(([x, [k, m]]) => ({ '$0xe30a73b2': x | 0, '$0xfd24cf9c': k, '$0x7c27f103': m }));
  const fin = [...r.finished].sort((a, b) => (a | 0) - (b | 0));
  fl['$0xe528edb8'] = (fin.length ? fin : [0]).map(x => ({ '$0xe30a73b2': x | 0 }));
  const guids = new Set(S0.guids), guidAdd = [];
  for (const x of out.ran) { const g = G.guid.get(x); if (g && !guids.has(g)) { guids.add(g); guidAdd.push(g); fl['$0x93206268'].push({ '$0x7ba4461c': { '$data': g } }); } }
  // completions + stat 702d5a0c (hook), sorted by signed id, type 1
  const passed = out.passes.map(p => G.content.get(parseInt(p.node, 16))?.[0]).filter(Boolean), passedSet = new Set(passed);
  // a mission passed whose record is already there keeps that one entry: the hook skips it (the game's Has(id) rule). With
  // dropAhead a record ahead of the story counts as not there, so its pass writes what a real one does (stat 702d5a0c, backfill)
  let comp = [...S0.completions], stat = S0.stat702;
  if (drop) comp = comp.filter(c => !(ahead.has(c) && passedSet.has(c) && G.filt.has(c)));
  for (const c of passed) stat = hook(G, comp, stat, c);
  comp.sort(bySigned);
  // dropAhead: the source's records still ahead of the story in the result (aheadOf there; never passed here, never game-written)
  let dropped = [];
  if (drop && ahead.size) {
    const A = aheadOf(G, { active: r.active, finished: r.finished, tokens: r.tokens, flags: r.flags, ctype: S0.ctype, completions: comp });
    dropped = comp.filter(c => A.has(c) && !passedSet.has(c) && S0.completions.includes(c));
    comp = comp.filter(c => !dropped.includes(c));
  }
  const cl = B.comp.body, old = new Map(cl['$0x7ed0c5af'].map(e => [dat(e['$0xea0ddfb4']), e]));
  cl['$0x7ed0c5af'] = comp.map(h => old.get(h) || { '$0xea0ddfb4': { '$data': '0x' + h }, '$0x56a4ee91': 1 });
  // ContentTags: the runner's tokens; {id, 0, 0}; order token & 0x1ff, new after old in a bucket
  const tg = B.tags.body, tid = e => parseInt(dat(e['$0x964561c1']), 16);
  // a holder held by its components (R12) has not run its Execute yet; every game save has the token of each holder in progress
  for (const [x, t] of G.holderTok) if (r.active.has(x)) r.tokens.add(t);
  const tokAdd = [...r.tokens].filter(t => !S0.tokens.has(t)), tokDel = [...S0.tokens].filter(t => !r.tokens.has(t));
  tg['$0x87fcfc4b'] = tg['$0x87fcfc4b'].filter(e => r.tokens.has(tid(e)));
  for (const t of tokAdd.sort((a, b) => a - b)) tg['$0x87fcfc4b'].push({ '$0x964561c1': { '$data': '0x' + hx(t) }, '$0xc4a17a2d': 0, '$0x75ccd129': 0 });
  tg['$0x87fcfc4b'].sort((a, b) => (tid(a) & 0x1ff) - (tid(b) & 0x1ff));
  // ScriptContentPersistent flags the graph's 933d1311 nodes set: change in place, new ones appended
  const fls = B.cp.body['$0x7e28a2a9'], flagSet = [];
  for (const [k, v] of r.flags) {
    if (S0.flags.get(k) === v) continue;
    flagSet.push(hx(k) + '=' + v);
    const e = fls.find(e => parseInt(dat(e['$0x6098a50e']), 16) === k);
    if (e) e['$0xf4e53011'] = v; else fls.push({ '$0x6098a50e': { '$data': '0x' + hx(k) }, '$0xf4e53011': v });
  }
  // Discovery: passed missions |= 0x80 (a new entry 0x1c0, as the game's offer + pass), off the order list; new offers 0x140.
  // When the story ends here, a mission still on offer is 0x40: the game wrote Thrillbillies (03cdad54) 0x40 in all six
  // autosaves after loading an end save that had it 0x140 (tests-20261202/cand-*end*-autosave-*), and 0x140 mid-story (cand-ch3-*)
  const endTok = parseInt(G.chapters[4].completeToken, 16), ends = r.tokens.has(endTok) && !S0.tokens.has(endTok);
  const ds = B.disc.body, ent = new Map(ds['$0xe7c7e525'].map(e => [dat(e['$0xacec22be']), e])), discNew = [];
  for (const c of passed) {
    const e = ent.get(c);
    if (e) e['$0x56df0684'] = num(e['$0x56df0684']) | DONE_BIT;
    else if (G.filt.has(c) && !G.noDiscovery.has(c)) { const ne = { '$0xacec22be': { '$data': '0x' + c }, '$0x56df0684': OFFERED_DONE }; ds['$0xe7c7e525'].push(ne); ent.set(c, ne); discNew.push(c); }
  }
  ds['$0x84a65919'] = ds['$0x84a65919'].filter(e => !passedSet.has(dat(e)));
  const offers = [];
  for (const x of r.active.keys()) {
    if (!CONTENT.has(ty(G, x))) continue;
    const [c, kind] = G.content.get(x) || [];
    if (ends && ent.has(c) && num(ent.get(c)['$0x56df0684']) === OFFER && OFFER_KINDS.has(kind)) ent.get(c)['$0x56df0684'] = 0x40;
    if (S0.active.has(x) || !c || !OFFER_KINDS.has(kind) || !G.filt.has(c) || G.noDiscovery.has(c) || ent.has(c) || passedSet.has(c)) continue;
    const ne = { '$0xacec22be': { '$data': '0x' + c }, '$0x56df0684': ends ? 0x40 : OFFER }; ds['$0xe7c7e525'].push(ne); ent.set(c, ne);
    ds['$0x84a65919'].push({ '$data': '0x' + c }); offers.push(c);
  }
  // Stats_2: 702d5a0c, 88b7a27f@C = 1 on existing rows (else the mission id with the same title), story % and total %
  const rows = statRows(B.stats.body), setRow = (key, v) => { const x = rows.get(key); if (x) x.arr[x.i] = v; return !!x; };
  if (!setRow(`702d5a0c.00000000@${STORY}`, s32(stat))) throw new Error('the save has no stat 702d5a0c');
  const noRow = passed.filter(c => ![c, ...(G.alias[c] || [])].some(h => rows.has(`88b7a27f.00000000@${h}`) && setRow(`88b7a27f.00000000@${h}`, 1)));
  // the game counts type-1 records only and caps at 100; once the story is complete it holds 100 and the header shows total %
  // (its autosaves after loading the end candidates, tests-20261202/cand-end*-autosave-*)
  const done = r.tokens.has(endTok);
  const type1 = cl['$0x7ed0c5af'].filter(e => num(e['$0x56a4ee91']) === 1).length;
  const story = done ? 100 : Math.min(100, Math.fround(0.99 * type1)), v = k => rows.get(`d3526971.${k}@${STORY}`)?.v || 0;
  // total % = half the story % + everything else the game counts (collectables and so on). The rest is what the source's
  // own two rows leave: the game's autosaves after loading final-end-lf, final-end-real and final-ch2-real agree to 1e-5
  // (the real saves hold 8.12 % of it). A story row raised by hand without its total (the old "mark done" on a save
  // the game has not written since) leaves less than nothing: then the two terms fitted on the Lab Fees saves stand in.
  const rest = Math.max(v('00000000') - 0.5 * v('ae6e9c22'), 0.02 * v('986f9d9b') + 0.01 * v('7f85cc27') + 0.076508);
  const total = Math.fround(0.5 * story + rest);
  if (comp.length !== S0.completions.length || comp.some(c => !S0.completions.includes(c))) {   // the game recomputes both on load
    setRow(`d3526971.ae6e9c22@${STORY}`, JSON.rawJSON(story.toFixed(6)));
    setRow(`d3526971.00000000@${STORY}`, JSON.rawJSON(total.toFixed(6)));
  }
  // only the blocks whose text changed
  const res = {};
  for (const [k, h] of Object.entries(BLOCK)) { const t = JSON.stringify(B[k].o); if (t !== texts[h]) res[h] = t; }
  const onOffer = [...r.active.keys()].filter(x => CONTENT.has(ty(G, x)) && MISSION_KINDS.has(G.content.get(x)?.[1])).map(x => HX(x) + ' ' + title(G, x));
  const waiting = [...r.active.keys()].filter(x => G.stateful[ty(G, x)]).map(x => `${HX(x)} ${G.stateful[ty(G, x)]}`);
  // cash the flow's award nodes hand out (storyflow.json awards): the ones this run executed. The engine does not write it
  // (it lives in Inventory_2): the page adds it to the player's cash when asked
  const awarded = [...new Set(r.log.filter(e => e[0] === 'activated').map(e => HX(e[1])))].filter(h => G.awards[h]).map(h => ({ node: h, cash: G.awards[h] }));
  const report = {
    target: why, awards: awarded, cash: awarded.reduce((a, x) => a + x.cash, 0), chapter: out.chapter, passes: out.passes, pushes: out.pushes, holds: out.holds, markers: out.markers,
    active: [S0.active.size, r.active.size], finished: [S0.finished.size, r.finished.size],
    completionsAdded: comp.filter(h => !S0.completions.includes(h)), completionsRemoved: dropped, aheadRecords: [...ahead], stat702: stat, storyPct: story, totalPct: total, headerPct: done ? total : story,
    label: '(Autosave) ' + ((G.names[stat] || [])[1] || stat),
    tokensAdded: tokAdd.map(hx), tokensRemoved: tokDel.map(hx), flags: flagSet, guidsAdded: guidAdd,
    discoveryNew: discNew, offersNew: offers, no88b7a27fRow: noRow, onOffer, statefulInProgress: waiting,
    statefulPushed: out.pushes.filter(p => G.stateful[p.type]).map(p => `${p.node} ${G.stateful[p.type]}`),
    notWritten: [
      'what the skipped missions\' own scripts write: money and bank ledger, items, vehicles, phone contacts and texts, unlocks, social / news, heist and payment records, objective records, script-only tokens and flags (954f931d, a737b4c8, ...)',
      'stat 6c7628d0 (mission time) and the per-character counters 2c89e9c5',
      'nodes the game would have fired by itself on the way (texts, timers, side content): the skip pushes only what the next step needs',
    ],
  };
  const bad = verify(G, res, texts);
  if (bad.length) throw new Error('the written story does not pass its own checks: ' + bad.slice(0, 8).join('; '));
  return { texts: res, report };
}

// Invariants of a written story (mkch2 verify): order, duplicates, graph, counts / masks, holder tokens, token order, header.
function verify(G, changed, base = {}) {
  const t = { ...base, ...changed }, bad = [], ok = (c, m) => { if (!c) bad.push(m); };
  let S; try { S = read(G, t); } catch (e) { return [e.message]; }
  const B = open(t), fl = B.flow.body['$0xb1c573d9'];
  const inc = l => l.every((x, i) => !i || (l[i - 1] | 0) < (x | 0));
  ok(inc(fl['$0xaabfe8db'].map(e => num(e['$0xe30a73b2']))), 'in-progress list not in signed-id order or has duplicates');
  ok(inc(fl['$0xe528edb8'].map(e => num(e['$0xe30a73b2']))), 'finished list not in signed-id order or has duplicates');
  ok(inc(S.completions.map(h => s32(h))), 'completion list not in signed-id order or has duplicates');
  // new entries are type 1; the game itself writes other types too (type 2 for 610ac10e in a real autosave), kept as they were
  let was = new Map(); try { was = new Map(open(base).comp.body['$0x7ed0c5af'].map(e => [dat(e['$0xea0ddfb4']), num(e['$0x56a4ee91'])])); } catch { }
  ok(B.comp.body['$0x7ed0c5af'].every(e => { const k = num(e['$0x56a4ee91']); return k === 1 || was.get(dat(e['$0xea0ddfb4'])) === k; }), 'completion type not 1 on an entry the source did not have');
  ok(new Set(S.guids).size === S.guids.length, 'duplicate content GUID');
  for (const x of S.finished) ok(G.n.has(x), `finished ${HX(x)} not in the graph`);
  let was0 = new Map(); try { was0 = read(G, base).active; } catch { }
  for (const [x, [k, m]] of S.active) {
    const n = G.n.get(x); if (!n) { bad.push(`in progress ${HX(x)} not in the graph`); continue; }
    ok(!S.finished.has(x), `${HX(x)} both in progress and finished`);
    const w = was0.get(x); if (w && w[0] === k && w[1] === m) continue;   // as the source had it: the game's own masks (a read text 0x5) are not ours to judge
    ok(k >= 1 && k <= Math.max(n.max, 1) && (k === 1 || n.type === AND || n.type === NJOIN), `${HX(x)} (${n.type}) ActivationCount ${k}`);
    const bits = [...PORT_BIT].filter(([, b]) => m & b).map(([p]) => p);
    ok(!(m & ~0x1fff) && (n.type === '8ea8f71f' ? [0, 8, 0x80, 0x88].includes(m)
      : m === 0 || (['49269997', 'cb534cdb'].includes(n.type) && m === 4) || bits.every(p => n.ports.has(p))), `${HX(x)} (${n.type}) mask 0x${m.toString(16)}`);
  }
  for (const [x, tk] of G.holderTok) {
    if (S.active.has(x)) ok(S.tokens.has(tk), `token ${hx(tk)} missing while its holder ${HX(x)} is in progress`);
    else if (S.tokens.has(tk) && !G.setTok.has(tk) && ![...G.holderTok].some(([y, u]) => u === tk && S.active.has(y))) bad.push(`token ${hx(tk)} present, its holder ${HX(x)} not in progress`);
  }
  const tl = B.tags.body['$0x87fcfc4b'].map(e => parseInt(dat(e['$0x964561c1']), 16) & 0x1ff);
  // slot order of a 512-slot table with linear probing: a token whose bucket is taken sits in the next free slot (the game's
  // keep-CHAPTER2-v130 has 63f7f2eb (bucket 0xeb) after 046378ec (0xec), behind 157bc6eb)
  let start = 0, end = -1;
  ok(tl.every(b => { if (b > end + 1) start = b; end = Math.max(b, end + 1); return b >= start && end < 0x200; }), 'tokens not in bucket (token & 0x1ff, linear probing) order');
  ok(tl.length === S.tokens.size, 'duplicate token');
  return bad;
}

// The load menu's header word, blob 0 +0x154 (blob 1 +0x18 mirrors it; the menu reads neither the label nor +0x158): bits
// 31-25 total %, 24-18 story % (min(127, round(1.27 x %)), 0x28BB670; story 127 = the menu shows the total), 15-8 the
// index into the game's mission list of the last completed mission (stat 702d5a0c), from storyflow.json's menuIndex
// (read from game autosaves); a mission not in that table keeps the source's index (the old name until the first autosave).
function menuWord(G, w, R) {
  const p = x => x > 100 ? 127 : Math.floor(Math.min(Math.max(x, 0), 100) * 1.27 + 0.5), i = G.menuIndex[R.stat702];
  return { word: ((w & 0x300ff) | (i === undefined ? w & 0xff00 : i << 8) | p(R.storyPct) << 18 | p(R.totalPct) << 25) >>> 0, known: i !== undefined };
}

// ------------------------------------------------------------------------------------------------ who and where
// The active character and the position are saved twice, in PlayerPed (#4e97df33 the ped model as an unsigned hash, #Position,
// heading #0834e1d0) and in ScriptInitialSpawn (#LastPlayerCharacter the same hash as a signed int32, #LastSavePosition). The
// game writes both alike; which one places the player on load is not known, so both are written (in the 2026-12-19 load test
// the game put the player at the motel itself with the spot written and without it: docs/STORY-SKIP.md). Chapter 2's start is the spot
// where the game leaves Lucia after Home Sweet Home: in its own saves with FlowChapter2 in progress (tests-20261202
// keep-CHAPTER2-v128-1543, tests-20261210 keep-arm-chapter2-v93 / skiploop1-ch2-v94 / skiploop2-ch2-v94) x, y and heading 130
// are equal and z is 6.9113 to 6.9116 (the ped settling). A skip from a chapter 1 save leaves Jason where that save had him.
const PED = 'e528fe31', SPAWN = 'ec2a7ce9', PLAYERS = { 0x072b3ff4: 'Jason', 0xd058819f: 'Lucia' };
const START_PLACE = { 2: { model: 0xd058819f, pos: ['-2349.977295', '-5532.449219', '6.911500'], heading: '130.000000' } };
function place(texts, spot) {   // -> { texts: the two blocks' new text (those that differ), was: { who, pos, heading } }
  if (texts[PED] === undefined || texts[SPAWN] === undefined) throw new Error('the save has no PlayerPed or ScriptInitialSpawn block');
  const ped = parse(texts[PED]), spawn = parse(texts[SPAWN]);
  if (JSON.stringify(ped) !== texts[PED] || JSON.stringify(spawn) !== texts[SPAWN]) throw new Error('PlayerPed or ScriptInitialSpawn does not round-trip');
  const p = unwrap(ped), q = unwrap(spawn)['$0xdee94c27'], at = q && q['$0x2118c848'], pos = p['$0x0c928991'];
  if (!pos || !at || num(p['$0x4e97df33']) === undefined || num(q['$0x72f469e2']) === undefined) throw new Error('the save has no player position or model in PlayerPed / ScriptInitialSpawn');
  const m = num(p['$0x4e97df33']) >>> 0, was = { who: PLAYERS[m] || hx(m), pos: ['$x', '$y', '$z'].map(k => String(num(pos[k]))), heading: String(num(p['$0x0834e1d0'])) };
  p['$0x4e97df33'] = JSON.rawJSON(String(spot.model >>> 0)); q['$0x72f469e2'] = JSON.rawJSON(String(spot.model | 0));
  ['$x', '$y', '$z'].forEach((k, i) => { pos[k] = JSON.rawJSON(spot.pos[i]); at[k] = JSON.rawJSON(spot.pos[i]); });
  p['$0x0834e1d0'] = JSON.rawJSON(spot.heading);
  const res = {}; for (const [h, o] of [[PED, ped], [SPAWN, spawn]]) { const t = JSON.stringify(o); if (t !== texts[h]) res[h] = t; }
  return { texts: res, was };
}

// ------------------------------------------------------------------------------------------------ going back
// What the story graph and the pass hook own in the six blocks (everything else there was written by the missions' own scripts
// or by play: map discoveries, collectables, script tokens and flags the graph never reads, stats). unwind() puts these parts back as the game's
// first autosave of a new game has them (storyflow.json 'start', research/pso/mkstart.js), so a forward skip from there
// reaches any target, also one the save is past. What the later missions' scripts wrote stays: it cannot be told apart.
function owned(G) {
  if (G.owned) return G.owned;
  // tokens it writes (fea4e5f0, holders, results) and tokens it tests (token tests, components): a script token the graph tests
  // decides the way a replay takes, so it goes back to the new game's value too, as a forward skip from a new game has it
  const tokens = new Set([...G.P['7bf6dc5f'].values(), ...G.P['6e4a88bf'].values(), ...(G.cprops['6e4a88bf']?.values() || [])]);
  for (const m of G.tok.values()) for (const v of m.values()) for (const t of [].concat(v)) tokens.add(t);
  const comps = new Set([...G.filt, ...Object.values(G.backfill).flat(), ...OCEAN_ADDS]);
  return (G.owned = { tokens, flags: new Set([...G.P['e9806307'].values()]), guids: new Set(G.guid.values()), comps });
}
function startOf(G, texts) {   // the owned parts of a save, as plain data (mkstart.js stores the game's Prologue autosave's)
  const B = open(texts), S = stateOf(B), O = owned(G), fl = B.flow.body['$0xb1c573d9'];
  return {
    active: [...S.active].map(([x, [k, m]]) => [x, k, m]), finished: S.finished.size,
    guids: S.guids.filter(g => O.guids.has(g)), tokens: [...S.tokens].filter(t => O.tokens.has(t)).map(hx),
    flags: [...S.flags].filter(([k]) => O.flags.has(k)).map(([k, v]) => [hx(k), v]),
    completions: S.completions.filter(c => O.comps.has(c)).map(c => [c, S.ctype.get(c)]),
    disc: [...S.disc].filter(([c]) => G.filt.has(c)).map(([c, v]) => [c, v]), order: S.order.filter(c => G.filt.has(c)),
    stat702: S.stat702, activeRaw: fl['$0xaabfe8db'].length,
  };
}
function unwind(G, texts) {
  const st = G.start; if (!st) throw new Error('this build of the page has no start state (storyflow.json start)');
  const B = open(texts), S0 = stateOf(B), O = owned(G), fl = B.flow.body['$0xb1c573d9'];
  fl['$0xaabfe8db'] = st.active.map(([x, k, m]) => ({ '$0xe30a73b2': x | 0, '$0xfd24cf9c': k, '$0x7c27f103': m }));
  fl['$0xe528edb8'] = [{ '$0xe30a73b2': 0 }];
  fl['$0x93206268'] = [...st.guids.map(g => ({ '$0x7ba4461c': { '$data': g } })), ...fl['$0x93206268'].filter(g => !O.guids.has(g['$0x7ba4461c']['$data']))];
  const tg = B.tags.body, tid = e => parseInt(dat(e['$0x964561c1']), 16), stTok = st.tokens.map(t => parseInt(t, 16));
  tg['$0x87fcfc4b'] = tg['$0x87fcfc4b'].filter(e => !O.tokens.has(tid(e)));
  const have = new Set(tg['$0x87fcfc4b'].map(tid));
  for (const t of stTok) if (!have.has(t)) tg['$0x87fcfc4b'].push({ '$0x964561c1': { '$data': '0x' + hx(t) }, '$0xc4a17a2d': 0, '$0x75ccd129': 0 });
  tg['$0x87fcfc4b'].sort((a, b) => (tid(a) & 0x1ff) - (tid(b) & 0x1ff));
  const stFlag = new Map(st.flags.map(([k, v]) => [parseInt(k, 16), v])), cp = B.cp.body;
  cp['$0x7e28a2a9'] = cp['$0x7e28a2a9'].filter(e => { const k = parseInt(dat(e['$0x6098a50e']), 16); if (!O.flags.has(k)) return true; if (!stFlag.has(k)) return false; e['$0xf4e53011'] = stFlag.get(k); stFlag.delete(k); return true; });
  for (const [k, v] of stFlag) cp['$0x7e28a2a9'].push({ '$0x6098a50e': { '$data': '0x' + hx(k) }, '$0xf4e53011': v });
  // Save Garage: keep optional and side records, discovery and medals when rewinding.
  const side = c => S0.ctype.has(c) && S0.ctype.get(c) !== 1;
  const cl = B.comp.body, keep = cl['$0x7ed0c5af'].filter(e => num(e['$0x56a4ee91']) !== 1 || !O.comps.has(dat(e['$0xea0ddfb4'])));
  cl['$0x7ed0c5af'] = [...keep, ...st.completions.map(([c, t]) => ({ '$0xea0ddfb4': { '$data': '0x' + c }, '$0x56a4ee91': t }))].sort((a, b) => bySigned(dat(a['$0xea0ddfb4']), dat(b['$0xea0ddfb4'])));
  const ds = B.disc.body, stDisc = new Map(st.disc);
  ds['$0xe7c7e525'] = ds['$0xe7c7e525'].filter(e => { const c = dat(e['$0xacec22be']); if (side(c) || !G.filt.has(c)) return true; if (!stDisc.has(c)) return false; e['$0x56df0684'] = stDisc.get(c); stDisc.delete(c); return true; });
  for (const [c, v] of stDisc) ds['$0xe7c7e525'].push({ '$0xacec22be': { '$data': '0x' + c }, '$0x56df0684': v });
  ds['$0x84a65919'] = [...st.order.map(c => ({ '$data': '0x' + c })), ...ds['$0x84a65919'].filter(e => side(dat(e)) || !G.filt.has(dat(e)))];
  const rows = statRows(B.stats.body), setRow = (key, v) => { const x = rows.get(key); if (x) x.arr[x.i] = v; };
  setRow(`702d5a0c.00000000@${STORY}`, s32(st.stat702));
  const passedAtStart = new Set(st.completions.map(([c]) => c));
  for (const c of S0.completions) if (!side(c) && G.filt.has(c) && !passedAtStart.has(c)) for (const h of [c, ...(G.alias[c] || [])]) setRow(`88b7a27f.00000000@${h}`, 0);
  const res = {};
  for (const [k, h] of Object.entries(BLOCK)) res[h] = JSON.stringify(B[k].o);
  return res;
}
function rewind(G, texts, target, opts = {}) {
  const S0 = read(G, texts), t1 = { ...texts, ...unwind(G, texts) };
  const r = skip(G, t1, target, { ...opts, dropAhead: false, place: false }), after = { ...t1, ...r.texts }, res = {};
  for (const h of Object.values(BLOCK)) if (after[h] !== texts[h]) res[h] = after[h];
  const S1 = read(G, after), R = r.report;
  R.completionsAdded = S1.completions.filter(c => !S0.completions.includes(c)); R.completionsRemoved = S0.completions.filter(c => !S1.completions.includes(c));
  R.active = [S0.active.size, S1.active.size]; R.finished = [S0.finished.size, S1.finished.size]; R.rewind = true; R.aheadRecords = [];
  delete R.place; R.awards = []; R.cash = 0;   // going back leaves who and where the save has; the missions replayed up to the target paid out when they were first played
  R.notWritten = ['what the missions after the target wrote by their own scripts stays: money, items, vehicles, phone texts, unlocks, script-only tokens and flags', ...R.notWritten];
  return { texts: res, report: R };
}

// ------------------------------------------------------------------------------------------------ targets and the API
function missionOf(G, x) {
  if (typeof x === 'number') return G.byNode.get(x);
  const s = String(x).trim();
  if (/^(0x)?[0-9a-f]{8}$/i.test(s)) return G.byNode.get(parseInt(s.replace(/^0x/i, ''), 16));
  const l = s.toLowerCase();
  return G.missions.find(m => m.id && m.id.toLowerCase() === l) || G.missions.find(m => m.title.toLowerCase() === l);
}
const stepDone = (G, S, s, ahead) => s.ids.some(x => { const c = G.content.get(x)?.[0]; return c && S.completions.includes(c) && !ahead?.has(c); }) || s.ids.every(x => S.finished.has(x));

// D3: completion records ahead of the story. A record does not prove a mission ran (the editor's old "mark done" wrote
// records only). Ahead: a type-1 record of the mission table whose content is in progress now, or is started later on the
// planner's way to the end from this state, played without looking at those records (a chain step counts as done only when
// all its contents finished). A mission that ran has ended (its content exited or finished), so the flow does not start it
// again. Records not in the mission table, of other types or of a mission the way never starts are not ahead, nor the ids
// the pass hook adds beside a record that is not ahead itself (backfill, Ocean Beach): the game writes those.
function aheadOf(G, S) {
  const cand = new Map();
  for (const m of G.missions) if (S.ctype.get(m.name) === 1) cand.set(m.name, [...(cand.get(m.name) || []), m.id32]);
  if (!cand.size) return new Set();
  const { r } = play(G, S, { targets: [G.end], chain: G.chain.filter(s => !stepDone(G, S, s, cand)) });
  const act = new Set([...S.active.keys(), ...r.log.filter(e => e[0] === 'activated').map(e => e[1])]);
  const A = new Set([...cand].filter(([, xs]) => xs.some(x => act.has(x))).map(([c]) => c));
  const by = new Set(S.completions.filter(c => !A.has(c)).flatMap(c => [...(G.backfill[c] || []), ...(G.oceanBeach.has(c) ? OCEAN_ADDS : [])]));
  return new Set([...A].filter(c => !by.has(c)));
}
const aheadIn = (G, texts, S) => {   // aheadOf for a save's texts, kept for the last texts asked (the page asks on every render)
  const key = ['flow', 'comp', 'tags', 'cp'].map(k => texts[BLOCK[k]]);
  if (!G.aheadKey || key.some((t, i) => t !== G.aheadKey[i])) { G.aheadVal = aheadOf(G, S); G.aheadKey = key; }
  return G.aheadVal;
};
const prefers = (G, opts) => new Map(opts.ending === 'B' ? [[G.finalMission, PORT.option2]] : opts.ending === 'A' || !opts.ending ? [[G.finalMission, PORT.option1]] : []);

function resolve(G, S, target, opts, ahead) {
  const t = String(target).trim().toLowerCase(), m = /^chapter[ :]?([1-5])$/.exec(t);
  const todo = G.chain.filter(s => !stepDone(G, S, s, ahead));
  if (t === 'end') return { what: 'end of the story', targets: [G.end], chain: todo, epilogue: opts.epilogue !== false };
  if (m) {
    const c = G.chapters[+m[1] - 1], first = G.chain[c.firstStep];
    return { what: `start of ${c.title}: ${first.title} on offer`, targets: first.ids, chain: todo.filter(s => s.i < c.firstStep), mission: missionOf(G, first.ids[0]), chapter: c.n };
  }
  const ms = missionOf(G, target);
  if (!ms) throw new Error(`unknown target '${target}': give a content node, a mission id, 'chapter N' or 'end'`);
  // The recovery is a later mission sharing a title with step 31, with its own prerequisites.
  const step = ms.step === null || ms.node === '9A2D377C' ? null : G.chain[ms.step], req = new Set(ms.req);
  return { what: `${ms.title} (${ms.node}) on offer`, targets: step ? step.ids : [ms.id32], mission: ms,
    chain: todo.filter(s => (step ? s.i < step.i : true) && req.has(s.key)) };
}

function skip(G, texts, target, opts = {}) {
  const B = open(texts), S0 = stateOf(B), A0 = aheadIn(G, texts, S0), T = resolve(G, S0, target, opts, A0), prefer = prefers(G, opts);
  if (T.mission) {
    const c = T.mission.name;
    if (G.filt.has(c) && S0.completions.includes(c) && !A0.has(c)) throw new Error(`${T.mission.title} is already done in this save`);
    if (T.targets.every(x => S0.finished.has(x))) throw new Error(`${T.mission.title} can no longer happen in this save: its content ended without a result`);
  }
  if (T.targets.includes(G.end) && S0.tokens.has(parseInt(G.chapters[4].completeToken, 16))) throw new Error('the story is already complete in this save');
  const { r, out } = play(G, S0, { targets: T.targets, chain: T.chain, prefer, epilogue: T.epilogue });
  if (!out.done) throw new Error(`cannot reach ${T.what}: ${out.stall || 'no progress within the step limit'}`);
  if (opts.passTarget && T.mission) passHit(G, r, out, prefer);
  const res = write(G, texts, B, S0, r, out, T.what, { ahead: A0, drop: opts.dropAhead }), spot = START_PLACE[T.chapter];
  if (spot && !opts.passTarget) {   // a chapter start the game has a known spot for: offered always, written when asked
    const P = res.report.place = { who: PLAYERS[spot.model], pos: spot.pos, heading: spot.heading, applied: false };
    try {   // always read, so the preview can say who is there now; written only when asked
      const pl = place({ ...texts, ...res.texts }, spot); P.was = pl.was;
      if (opts.place) { Object.assign(res.texts, pl.texts); P.applied = true; P.changed = Object.keys(pl.texts).length > 0; }
    } catch (e) { P.error = e.message; }
  }
  return res;
}
function passHit(G, r, out, prefer, code) {   // deliver the result of the target play() reached, then let the flow settle
  const x = out.hit, seen = r.log.length;
  if (!r.active.has(x) || !CONTENT.has(ty(G, x))) throw new Error(`${HX(x)} is not a mission on offer: nothing to pass`);
  const p = code === undefined ? choosePort(G, x, prefer) : resultPort(G, x, code);
  out.passes.push({ step: out.steps + 1, node: HX(x), code: resultCode(G, x, p), port: PORT_NAME.get(p), title: title(G, x), chapter: out.chapter, why: 'target' });
  deliver(G, r, x, resultCode(G, x, p)); r.tick();
  for (const [what, node] of r.log.slice(seen)) if (what === 'activated' && ty(G, node) === GUIDNODE) out.ran.push(node);
}

// Exactly these results in this order (code 0 unless 'NODE:code'), each with the world pushes it needs (tests vs real saves).
function replay(G, texts, results) {
  const B = open(texts), S0 = stateOf(B);
  let r, out;
  for (const s of results) {
    const [h, c] = String(s).split(':'), x = parseInt(h, 16);
    ({ r, out } = play(G, S0, { targets: [x], runner: r, prev: out }));
    if (!out.done) throw new Error(`cannot reach ${HX(x)}: ${out.stall || 'no progress'}`);
    passHit(G, r, out, null, c === undefined ? undefined : +c);
  }
  return write(G, texts, B, S0, r, out, 'replay ' + results.join(' '));
}

function complete(G, texts, node, code = 0, opts = {}) {
  const B = open(texts), S0 = stateOf(B), A0 = aheadIn(G, texts, S0), x = typeof node === 'number' ? node : parseInt(String(node).replace(/^0x/i, ''), 16);
  if (!S0.active.has(x) || !CONTENT.has(ty(G, x))) throw new Error(`${HX(x)} is not a mission on offer in this save`);
  const r = new Runner(G, S0.active, S0.finished, S0.tokens, S0.flags), out = { passes: [], pushes: [], holds: [], markers: [], ran: [], chapter: 0 };
  out.passes.push({ step: 1, node: HX(x), code, port: PORT_NAME.get(resultPort(G, x, code)), title: title(G, x), why: 'complete' });
  deliver(G, r, x, code); r.tick();
  for (const [what, n] of r.log) if (what === 'activated' && ty(G, n) === GUIDNODE) out.ran.push(n);
  return write(G, texts, B, S0, r, out, 'complete ' + title(G, x), { ahead: A0, drop: opts.dropAhead });
}

// Every mission in flow order with its state: done (completion recorded), on offer (in progress), cut off (its content ended
// without a result: finished), not yet. A record ahead of the story (aheadOf) does not make it done: its state is the flow's
// (on offer / not yet) and aheadRecord is set. For the ones without a completion id (record false) 'done' is read from what a result
// leaves: a result token only this content (or its chain step's twins) writes, a node below fed by it alone (or by the twins),
// or, for a chain step, a mission in progress or recorded done that needs its result (storydeps required_content).
function missions(G, texts) {
  const S = read(G, texts), A = aheadIn(G, texts, S), comp = new Set(S.completions.filter(c => !A.has(c))), writers = new Map();
  const needed = new Set(G.missions.filter(m => S.active.has(m.id32) || (G.filt.has(m.name) && comp.has(m.name))).flatMap(m => m.req));
  for (const [x, m] of G.tok) for (const v of m.values()) for (const u of [].concat(v)) writers.set(u, (writers.get(u) || new Set()).add(x));
  const own = x => { const s = G.byNode.get(x).step; return new Set(s === null ? [x] : G.chain[s].ids); };
  // a shared hub in progress says nothing about which feeder ran; after a list-B cancel (x finished) its finished joins neither
  const below = (s, mine) => [...G.n.get(s).ports.values()].flatMap(([a]) => a).filter(t => G.n.get(t)?.inc.every(([u]) => mine.has(u)));
  const played = x => {   // shortcut: up to 3 links below the result (instant nodes leave no trace)
    const step = G.byNode.get(x).step, mine = own(x);
    if (step !== null && needed.has(G.chain[step].key)) return true;
    // another writer of the token is ruled out when it carries a completion record the save does not have (a played one writes it)
    const out = w => { const n = G.byNode.get(w)?.name; return n !== undefined && G.filt.has(n) && !comp.has(n); };
    if ([...(G.tok.get(x)?.values() || [])].flat().some(u => S.tokens.has(u) && [...writers.get(u)].every(w => mine.has(w) || out(w)))) return true;
    const seen = S.finished.has(x) ? t => S.active.has(t) : t => S.active.has(t) || S.finished.has(t);
    let q = below(x, mine);
    for (let d = 0; d < 3 && q.length; d++) {
      if (q.some(seen)) return true;
      q = q.flatMap(t => CONTENT.has(ty(G, t)) ? [] : below(t, new Set([t])));
    }
    return false;
  };
  return G.missions.map(m => {
    const rec = G.filt.has(m.name);
    // a played content can land in finished later (a list-B end), so 'played' is asked before 'cut off'
    const state = rec && comp.has(m.name) ? 'done' : S.active.has(m.id32) ? 'on offer' : !rec && played(m.id32) ? 'done' : S.finished.has(m.id32) ? 'cut off' : 'not yet';
    return { node: m.node, id: m.id, title: m.title, kind: m.kind, chapter: m.chapter, order: m.order, inChain: m.step !== null, record: rec, state,
      aheadRecord: A.has(m.name), waits: m.req.filter(k => { const s = G.chain.find(c => c.key === k); return s && !stepDone(G, S, s, A); }) };
  });
}

return { load, read, verify, play, skip, complete, replay, missions, aheadOf, menuWord, rewind, unwind, startOf, place, START_PLACE, Runner, Search, joaat, PORT, BLOCK, PLACED: [PED, SPAWN] };
})();
if (typeof module !== 'undefined') module.exports = StorySkip;
