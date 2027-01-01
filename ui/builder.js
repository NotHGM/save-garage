// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder (an ES module, loaded by app.js when the tab opens): a studio over the whole window, laid out as the
// Car Editor Studio is (its .st styles, ui/mm-studio.css; what is the builder's own is in redesign/builder.css): what
// can be placed on the left, the 3D view (builder3d.js) in the middle, the selection, the whole build, the start and
// the build code on the right. The tab itself only shows a card that opens it.
//
// createBuilder(o): o.read (placed.py's read()), o.draft (the draft's {items, start} or null), o.position (where the save
// loads in now), o.onChange(edit or null, summary), o.onClose(), o.title (the save's name), o.assets() (a promise of
// {base, garage, configs} or null, builder-models.js), o.carPic(model) (a car's picture as HTML), o.esc, o.ic, o.nf.
// There are two ways to work: free building, and racing, where a track of checkpoints is laid that can be driven here
// against other cars (builder-race.js), or ramps go onto a race the game has. The track itself isn't part of a save (a
// save holds no route), so it is kept in this browser and in the build code; what goes into the save are its objects.
// An item here: {id, k, p: [x, y, z], r: [tilt, lean, heading], f: fixed in place, g: piece}. The save's own form
// leaves the id out.

import {RAD, r2, r3, wrap, matrix, moved, PIECES} from './builder-pieces.js';
import {MAPS, MAP_GROUPS, placeMap} from './builder-maps.js';
import {makeWorld, makeTrack, createRace, grid, LEVELS} from './builder-race.js';
export {matrix, moved, PIECES};
export const CODE = 'SGMB1-';

// ------------------------------------------------------------------------------------------------------ build codes
const b64 = {
  out: u => btoa(String.fromCharCode(...u)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''),
  in: s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)),
};
const through = async (u, S) => new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(S)).arrayBuffer());
// race: {gates: [[x, y, z]], closed, laps, rivals, level, width} or null
export async function encode(items, start, race) {
  const j = {i: items.map(x => [x.k, x.p.map(r3), x.r.map(r3), x.f ? 1 : 0, x.g || 0]), s: start ? start.map(r3) : null};
  if (race?.gates.length) j.t = [race.gates.map(p => p.map(r2)), race.closed ? 1 : 0, race.laps, race.rivals, Object.keys(LEVELS).indexOf(race.level), race.width];
  return CODE + b64.out(await through(new TextEncoder().encode(JSON.stringify(j)), new CompressionStream('deflate-raw')));
}
const TRIED = 160;            // above this the page says how far it was tried (300 on a PC: engine placed.py, LIMITS)
const LOOK_KEY = 'mb-look', lastLook = () => { try { const k = localStorage.getItem(LOOK_KEY); return ['real', 'sat', 'map'].includes(k) ? k : null; } catch { return null; } };       // null: what this computer can show best
const MAX_JSON = 200000;
export const RACE = {gates: 40, laps: [1, 20], rivals: [0, 7], width: [5, 20]};     // the most a track has, and its choices
export async function decode(text, known, limits) {
  const t = String(text).replace(/\s+/g, '');
  if (!t.startsWith(CODE) || t.length > 60000) throw new Error('code');
  const rd = new Blob([b64.in(t.slice(CODE.length))]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(), parts = [];
  let n = 0;
  for (;;) {                                              // never more than a build can be
    const {done, value} = await rd.read();
    if (done) break;
    if ((n += value.length) > MAX_JSON) { rd.cancel(); throw new Error('code'); }
    parts.push(value);
  }
  const j = JSON.parse(await new Blob(parts).text());
  const vec = v => Array.isArray(v) && v.length === 3 && v.every(x => typeof x === 'number' && Number.isFinite(x));
  const inside = p => ['x', 'y', 'z'].every((a, i) => limits.bounds[a][0] <= p[i] && p[i] <= limits.bounds[a][1]);
  if (!Array.isArray(j?.i) || j.i.length > limits.maxItems) throw new Error('code');
  const items = j.i.map(x => {
    if (!Array.isArray(x) || !known.has(x[0]) || !vec(x[1]) || !vec(x[2]) || !inside(x[1]) || !(Number.isInteger(x[4]) && x[4] >= 0 && x[4] <= 255)) throw new Error('code');
    return {k: x[0], p: x[1], r: x[2].map(wrap), f: !!x[3], g: x[4]};
  });
  if (items.filter(x => x.k.startsWith('v:')).length > limits.maxVehicles) throw new Error('code');
  if (j.s !== null && !(vec(j.s) && inside(j.s))) throw new Error('code');
  let race = null;
  if (j.t !== undefined) {
    const [gates, closed, laps, rivals, level, width] = Array.isArray(j.t) ? j.t : [], whole = (v, [lo, hi]) => Number.isInteger(v) && lo <= v && v <= hi;
    if (!Array.isArray(gates) || !gates.length || gates.length > RACE.gates || !gates.every(p => vec(p) && inside(p)) || !whole(laps, RACE.laps) || !whole(rivals, RACE.rivals) || !Object.keys(LEVELS)[level] || !whole(width, RACE.width)) throw new Error('code');
    race = {gates, closed: !!closed, laps, rivals, level: Object.keys(LEVELS)[level], width};
  }
  return {items, start: j.s, race};
}

// ---------------------------------------------------------------------------------------------------------- the page
export function createBuilder(o) {
  const {esc, ic, nf} = o, C = o.read.catalogue, LIM = o.read;
  const thing = new Map([...C.objects.map(x => [x.k, x]), ...C.vehicles.map(x => [x.k, x])]);
  const isCar = k => k.startsWith('v:');
  const nameOf = k => thing.get(k)?.name || k;
  const tr = t => window.SGI18N?.tr(t) || t;               // the words in a select, which the page's translator leaves alone
  let nextId = 1, V3 = null, view = null, D = null, gone = false;
  const withId = x => ({id: nextId++, k: x.k, p: [...x.p], r: [...x.r], f: x.f !== false, g: x.g || 0});
  const saved = {items: o.read.items.map(withId), start: null};
  const newRace = (more = {}) => ({gates: [], closed: true, laps: 3, rivals: 5, level: 'medium', width: 12, ...more});
  const S = {mode: 'build', race: newRace(), lay: false, game: null, ramps: 4, races: 'all', rq: '', series: new Set(), driving: null, items: (o.draft?.items || o.read.items).map(withId), start: o.draft?.start ? [...o.draft.start] : null, sel: new Set(), step: 0.5, turn: 15, stick: true,
    tab: 'maps', q: '', group: 'road', piece: 'ramp', vals: {}, undo: [], redo: [], sec: 'sel', look: lastLook(), removeOthers: !!o.draft?.removeOthers, note: '', status: ''};
  const plain = x => ({k: x.k, p: x.p.map(r3), r: x.r.map(v => r3(wrap(v))), f: x.f, g: x.g});
  const same = (a, b) => JSON.stringify(a.map(plain)) === JSON.stringify(b.map(plain));
  const cars = () => S.items.filter(x => isCar(x.k)).length;

  const GOTO = [['', 'Go to…'], ['airport', 'Airport grounds'], ['bay', 'Over the bay'], ['now', 'Where the save loads in'], ['build', 'My build']];
  const RAIL = [['sel', 'Selected', 'focus'], ['all', 'Placed', 'checklist'], ['start', 'Start', 'flag'], ['share', 'Share', 'copy']];
  const TIPS = 'save-garage-builder-tips';
  const el = document.createElement('div');
  el.className = 'st mbs';
  el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-label', 'Map builder');
  el.tabIndex = -1; el.dataset.side = 'lib';
  const cam = (a, label, icon, more = '') => `<button type="button" data-mb="${a}" aria-label="${label}" title="${label}" ${more}>${ic(icon)}</button>`;
  el.innerHTML = `
    <header class="st-top">
      <button type="button" class="st-icon" data-mb="close" aria-label="Close the builder" title="Close the builder">${ic('x')}</button>
      <span class="st-brand">Map builder</span>${o.tag || ''}
      <span class="st-title"><b data-no-i18n>${esc(o.title || '')}</b></span>
      <span class="mb-seg mb-mode" role="group" aria-label="What to make">${[['build', 'Free build'], ['race', 'Racing']].map(([k, n]) => `<button type="button" data-mb="mode" data-to="${k}" aria-pressed="${k === 'build'}">${n}</button>`).join('')}</span>
      <span class="st-sp"></span>
      <span class="st-count" data-mb-count></span>
      <span class="mb-seg mb-side" role="group" aria-label="What to show">${[['lib', 'Add'], ['panel', 'Edit']].map(([k, n]) => `<button type="button" data-mb="side" data-to="${k}" aria-pressed="${k === 'lib'}">${n}</button>`).join('')}</span>
      <button type="button" class="st-icon st-help" data-mb="tips" aria-pressed="false" aria-label="How the Map builder works" title="How the Map builder works">${ic('info')}</button>
      <span class="st-ur"><button type="button" class="st-icon" data-mb="undo" aria-label="Undo" title="Undo">${ic('undo')}</button><button type="button" class="st-icon" data-mb="redo" aria-label="Redo" title="Redo">${ic('redo')}</button></span>
      <button type="button" class="st-done" data-mb="close">${ic('check')}<span>Done</span></button>
    </header>
    <aside class="st-strip mb-lib" aria-label="What to add">
      <div class="st-rail mb-tabs" role="group" aria-label="What to add">${[['maps', 'Maps'], ['race', 'Track'], ['pieces', 'Shapes'], ['objects', 'Objects'], ['vehicles', 'Vehicles']].map(([k, n]) => `<button type="button" class="st-rail-b" data-mb-tab="${k}" aria-pressed="${k === 'maps'}"${k === 'race' ? ' hidden' : ''}><span class="st-rail-t">${n}</span></button>`).join('')}</div>
      <div class="mb-list" data-mb-lib></div>
    </aside>
    <section class="st-view">
      <div class="st-stage" data-mb-view><p class="mb-wait">${ic('spinner')}<span>Loading the map…</span></p></div>
      <div class="mb-over mb-over-t">
        <div class="mb-seg" role="group" aria-label="Map look">${[['real', 'Real'], ['sat', 'Satellite'], ['map', 'Map']].map(([k, n]) => `<button type="button" data-mb="look" data-to="${k}" aria-pressed="${k === 'sat'}"${k === 'real' ? ' hidden' : ''}>${n}</button>`).join('')}</div>
        <label class="mb-pick"><span class="vh">Go to</span><select data-mb-goto></select></label>
        <button type="button" class="mb-flat" data-mb="whole" aria-pressed="false">${ic('pin')}<span>Choose on the map</span></button>
        <button type="button" class="mb-flat mb-go" data-mb="drive">${ic('car')}<span>Test drive</span></button>
      </div>
      <div class="mb-hud" data-mb-hud hidden></div>
      <p class="mb-hint" data-mb-hint hidden>Click the place where you want to build.</p>
      <p class="mb-load" data-mb-load hidden>${ic('spinner')}<span>Loading models…</span></p>
      <p class="st-toast mb-toast" data-mb-msg role="status" hidden></p>
      <div class="st-cams" role="group" aria-label="View controls">${cam('in', 'Closer', 'plus')}${cam('out', 'Farther', 'minus')}${cam('top', 'From above', 'eye')}${cam('fit', 'Show my build', 'focus')}</div>
      <div class="mb-over mb-over-b" role="group" aria-label="Building tools">
        <label class="mb-pick"><span>Move by</span><select data-mb-step>${[0.1, 0.5, 1, 5].map(v => `<option value="${v}" ${v === 0.5 ? 'selected' : ''}>${v} m</option>`).join('')}</select></label>
        <label class="mb-pick"><span>Turn by</span><select data-mb-turn>${[1, 5, 15, 45, 90].map(v => `<option value="${v}" ${v === 15 ? 'selected' : ''}>${v}°</option>`).join('')}</select></label>
        <label class="mb-check"><input type="checkbox" data-mb-stick checked><span>Snap edges together</span></label>
      </div>
    </section>
    <aside class="st-panel">
      <nav class="st-rail mb-rail" aria-label="Sections">${RAIL.map(([k, n, icon]) => `<button type="button" class="st-rail-b" data-mb-sec="${k}" aria-pressed="${k === 'sel'}"><span class="st-rail-ic">${ic(icon)}</span><span class="st-rail-t">${n}</span></button>`).join('')}</nav>
      <section class="st-tips" data-mb-tips hidden aria-labelledby="mb-tips-h"><h4 class="st-gh"><span id="mb-tips-h">${ic('info')}<span>How the Map builder works</span></span><button type="button" class="st-chip st-gh-act" data-mb="tipsok">${ic('check')}<span>Got it</span></button></h4>
        <ul>${['Maps are finished stunt maps: one click puts one in your save. Shapes are ramps, decks, loops and walls built for you.', 'Pick something on the left, or drag it onto the ground.', 'Click a piece to select it, and drag it to move it. Hold Shift to select more than one.', 'Free build is for anything you like. Racing lays a track with checkpoints, or puts ramps on a race the game has.', 'Test drive lets you drive your build right here, against other cars if you laid a track.', 'Drag the arrow for the height, and the ring to turn.',
    'Drag an empty spot to look around, drag with the right button (or two fingers) to move, and use the wheel or a pinch to zoom. Double-click the ground to go there.', 'Arrow keys move what is selected, Page Up and Page Down change the height, Q and E turn it.',
    'G puts it on the ground, Ctrl and D copies it, Delete removes it, Ctrl and Z undoes.', 'Nothing is written until you select Save edits at the bottom of the page.'].map(x => `<li>${x}</li>`).join('')}</ul></section>
      <div class="st-list mb-secs">
        <section class="mb-part" data-mb-sel data-sec="sel"></section>
        <section class="mb-part" data-mb-all data-sec="all" hidden></section>
        <p class="st-note mb-many" data-mb-many hidden>300 things loaded fine on a PC, and 400 crashed the game. Nobody has tried this many on a console yet, so keep your old save until you have seen it.</p>
        <section class="mb-part" data-mb-start data-sec="start" hidden></section>
        <section class="mb-part mb-code" data-sec="share" hidden>
          <h4 class="st-gh">Share this build</h4>
          <p class="st-note">Copy a code of what you built, or paste a friend’s code to load theirs. A code only holds the objects and the track, never your save.</p>
          <button type="button" class="st-chip" data-mb="copy">${ic('copy')}<span>Copy the code</span></button>
          <label class="vh" for="mb-code">Build code</label><textarea id="mb-code" rows="4" spellcheck="false" placeholder="Paste a build code here" data-mb-paste></textarea>
          <button type="button" class="st-chip" data-mb="paste">${ic('download')}<span>Load this code</span></button>
        </section>
      </div>
    </aside>`;
  const $ = q => el.querySelector(q);

  // ---- sizes and heights
  const boxOf = k => thing.get(k)?.box || [-1, -2.35, -0.55, 1, 2.35, 0.85];
  const corners = it => { const [x0, y0, z0, x1, y1, z1] = boxOf(it.k), out = []; for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [z0, z1]) out.push(moved(it.p, it.r, [x, y, z])); return out; };
  const span = list => { const c = list.flatMap(corners); return {lo: [0, 1, 2].map(i => Math.min(...c.map(p => p[i]))), hi: [0, 1, 2].map(i => Math.max(...c.map(p => p[i])))}; };
  // the height a selection stands on: its lowest point, or for something you drive up (a ramp, a loop) the lowest edge of
  // its tops, so the way on stays level with the ground
  function foot(list) {
    if (!list.some(it => { const n = matrix(it.r)[2][2]; return n < 0.998 && !isCar(it.k); })) return span(list).lo[2];
    const z = list.filter(it => matrix(it.r)[2][2] > 0.05).flatMap(it => corners(it).filter((_, i) => i % 2 === 1).map(p => p[2]));
    return z.length ? Math.min(...z) : span(list).lo[2];
  }
  const floor = (x, y) => D && V3 ? V3.floorAt(D, x, y) : 0, seen = (x, y, below) => view ? view.ground(x, y, below) : floor(x, y);
  // the surface to stand something on at x, y: the ground, or the top of what is there up to the height limit
  function surface(x, y, below = Infinity, skip = new Set()) {
    let z = seen(x, y, below);
    for (const it of S.items) {
      if (skip.has(it.id) || isCar(it.k)) continue;       // nothing is stood on a car by itself: it goes beside it
      const b = boxOf(it.k), m = matrix(it.r);
      if (m[2][2] < 0.5) continue;                        // on its side or upside down: not a floor
      // the top face's height straight above x, y
      const n = [m[0][2], m[1][2], m[2][2]], c = moved(it.p, it.r, [0, 0, b[5]]);
      const h = c[2] - (n[0] * (x - c[0]) + n[1] * (y - c[1])) / n[2], v = [x - it.p[0], y - it.p[1], h - it.p[2]];
      const lx = m[0][0] * v[0] + m[1][0] * v[1] + m[2][0] * v[2], ly = m[0][1] * v[0] + m[1][1] * v[1] + m[2][1] * v[2];
      if (lx >= b[0] - 0.05 && lx <= b[3] + 0.05 && ly >= b[1] - 0.05 && ly <= b[4] + 0.05 && h <= below && h > z) z = h;
    }
    return z;
  }
  const showLook = k => { for (const x of el.querySelectorAll('[data-mb="look"]')) x.setAttribute('aria-pressed', String(x.dataset.to === k)); };
  const chosen = () => S.items.filter(x => S.sel.has(x.id));
  const middle = list => { const b = span(list); return [0, 1, 2].map(i => (b.lo[i] + b.hi[i]) / 2); };

  // ---- changes, with undo
  const snap = () => ({items: S.items.map(x => ({...x, p: [...x.p], r: [...x.r]})), start: S.start && [...S.start], sel: [...S.sel], removeOthers: S.removeOthers, race: {...S.race, gates: S.race.gates.map(g => ({id: g.id, p: [...g.p]}))}});
  function put(s) { S.items = s.items; S.start = s.start; S.removeOthers = s.removeOthers; if (s.race) S.race = s.race; S.sel = new Set(s.sel.filter(id => id === 'start' ? s.start : typeof id === 'string' ? S.race.gates.some(g => g.id === id) : s.items.some(x => x.id === id))); }
  // the places that are chosen without being a thing: where the player starts, and checkpoints
  const spots = () => [...(S.sel.has('start') && S.start ? [S.start] : []), ...S.race.gates.filter(g => S.sel.has(g.id)).map(g => g.p)];
  const gate = p => ({id: 'g' + nextId++, p: p.map(r2)});
  const plainRace = () => S.race.gates.length ? {gates: S.race.gates.map(g => g.p), closed: S.race.closed, laps: S.race.laps, rivals: S.race.rivals, level: S.race.level, width: S.race.width} : null;
  const setRace = v => { S.race = newRace(v ? {...v, gates: v.gates.map(gate)} : {}); };
  const loop = () => S.race.closed && S.race.gates.length > 2;
  const track = () => makeTrack(S.race.gates.map(g => g.p), loop());
  const KEEP = 'save-garage-builder-track', whose = o.key || o.title || '';
  const keepRace = () => { try { const v = plainRace(); if (v) localStorage.setItem(KEEP, JSON.stringify({whose, race: v})); else if (JSON.parse(localStorage.getItem(KEEP) || 'null')?.whose === whose) localStorage.removeItem(KEEP); } catch { /* full or private */ } };
  try {                                                  // the track laid last time for this save
    const v = JSON.parse(localStorage.getItem(KEEP) || 'null'), n = (x, [lo, hi], d) => Number.isInteger(x) && lo <= x && x <= hi ? x : d;
    if (v?.whose === whose && Array.isArray(v.race?.gates) && v.race.gates.length <= RACE.gates && v.race.gates.every(p => Array.isArray(p) && p.length === 3 && p.every(Number.isFinite)))
      setRace({gates: v.race.gates, closed: !!v.race.closed, laps: n(v.race.laps, RACE.laps, 3), rivals: n(v.race.rivals, RACE.rivals, 5), level: LEVELS[v.race.level] ? v.race.level : 'medium', width: n(v.race.width, RACE.width, 12)});
  } catch { /* nothing kept, or not readable */ }
  function change(fn, quiet) {
    const was = snap();
    if (fn() === false) return false;
    S.undo.push(was); if (S.undo.length > 100) S.undo.shift();
    S.redo = [];
    after(quiet);
    return true;
  }
  function after(quiet) {
    if (!quiet) say('');
    const items = S.items.map(plain), touched = !same(S.items, saved.items);
    const edit = touched || S.start || S.removeOthers ? {...(touched ? {items} : {}), ...(S.start ? {start: S.start.map(r3)} : {}), ...(S.removeOthers ? {removeOthers: true} : {})} : null;
    o.onChange(edit, {placed: items.length, vehicles: cars(), before: saved.items.length});
    keepRace();
    draw();
  }
  let sayT = 0;
  const say = t => { S.status = t; const m = $('[data-mb-msg]'); m.textContent = t; m.hidden = !t; clearTimeout(sayT); if (t) sayT = setTimeout(() => { m.hidden = true; }, 7000); };
  function room(list) {
    const n = S.items.length + list.length, v = cars() + list.filter(x => isCar(x.k)).length;
    if (n > LIM.maxItems) { say(`That would be ${n} places, and a build can have ${LIM.maxItems}. Remove something first.`); return false; }
    if (v > LIM.maxVehicles) { say(`That would be ${v} vehicles, and a build can have ${LIM.maxVehicles}.`); return false; }
    return true;
  }
  const inside = it => ['x', 'y', 'z'].every((a, i) => LIM.bounds[a][0] <= it.p[i] && it.p[i] <= LIM.bounds[a][1]);
  const freePiece = () => { const used = new Set(S.items.map(x => x.g)); for (let g = 1; g < 256; g++) if (!used.has(g)) return g; return 0; };
  const target = () => view ? view.where() : {x: S.items[0]?.p[0] ?? -2264, y: S.items[0]?.p[1] ?? -1250, z: 0};
  // clear of what is there already: one step on to the side until nothing starts at the same place
  function clear(list) {
    const b = span(list), w = b.hi[0] - b.lo[0] + 1;
    const hit = q => S.items.some(it => { const c = span([it]); return [0, 1, 2].every(i => c.lo[i] < q.hi[i] - 0.05 && c.hi[i] > q.lo[i] + 0.05); });
    let dx = 0;
    for (let i = 0; i < 40; i++) {
      const q = {lo: [b.lo[0] + dx, b.lo[1], b.lo[2]], hi: [b.hi[0] + dx, b.hi[1], b.hi[2]]};
      if (!hit(q)) break;
      dx += w / 2;
    }
    return dx;
  }
  function add(list, keepPlace) {
    if (!room(list)) return;
    const fresh = list.map(withId);
    if (!keepPlace) { const dx = clear(fresh); for (const it of fresh) it.p[0] += dx; }
    if (!fresh.every(inside)) { say('That is outside the map.'); return; }
    S.sec = 'sel';
    change(() => { S.items.push(...fresh); S.sel = new Set(fresh.map(x => x.id)); });
    const m = middle(fresh), t = target();
    if (view && Math.hypot(m[0] - t.x, m[1] - t.y) > view.distance() * 0.6) view.look(m[0], m[1], m[2], Math.max(view.distance(), 30));
  }
  // a flag of loose cloth hangs down from its edge, as long as it is wide: on the ground it would lie in it (PC test, 1 Jan 2027)
  const loose = k => { const x = thing.get(k), b = boxOf(k); return x?.group === 'flag' && x.shape === 'panel' && b[4] <= 0.05 && b[4] - b[1] > b[5] - b[2] ? r2(b[4] - b[1]) : 0; };
  // the cruise ship lies in the sea, not on it: its keel 8.5 m under the water, lifeboats well above it (PC test, 1 Jan 2027)
  const draught = (k, z) => k === 'cruise_ship' && z <= 0.5 ? 8.5 : 0;
  function addThing(k, at) {
    const t = at || target(), b = boxOf(k), z = surface(t.x, t.y, Math.max(t.z, floor(t.x, t.y)) + 3);
    add([{k, p: [r2(t.x), r2(t.y), r2(z - b[2] + 0.01 + loose(k) - draught(k, z))], r: [0, 0, 0], f: !isCar(k), g: 0}], !!at);
  }
  function addPiece(id, at) {
    const P = PIECES[id], v = Object.fromEntries(P.fields.map(([k, , lo, hi, d]) => [k, Math.min(hi, Math.max(lo, Number(S.vals[id + k] ?? d) || d))]));
    const t = at || target(), z = surface(t.x, t.y, Math.max(t.z, floor(t.x, t.y)) + 3), g = freePiece();
    add(P.make(v).map(x => ({...x, p: [r2(x.p[0] + t.x), r2(x.p[1] + t.y), r2(x.p[2] + z)], r: x.r.map(r3), g})), !!at);
  }
  // moving, raising and turning a list of items; turned together round their middle
  const shift = (list, d) => list.forEach(it => { it.p = it.p.map((v, i) => r2(v + d[i])); });
  function spin(list, a, mid) {
    const c = Math.cos(a * RAD), s = Math.sin(a * RAD);
    for (const it of list) { const x = it.p[0] - mid[0], y = it.p[1] - mid[1]; if (list.length > 1) { it.p[0] = r2(mid[0] + x * c - y * s); it.p[1] = r2(mid[1] + x * s + y * c); } it.r[2] = r3(wrap(it.r[2] + a)); }
  }
  // edges that nearly meet are brought together: in the moved thing's own direction, against others turned a quarter or not
  function stickTo(list, d) {
    if (!S.stick || !list.length) return d;
    const h = list[0].r[2], c = Math.cos(-h * RAD), s = Math.sin(-h * RAD), ids = new Set(list.map(x => x.id)), turnIn = p => [p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]];
    const ext = L => { const q = L.flatMap(corners).map(turnIn); return [0, 1, 2].map(i => [Math.min(...q.map(p => p[i])), Math.max(...q.map(p => p[i]))]); };
    const me = ext(list), move = turnIn([d[0], d[1], 0]);
    for (const i of [0, 1]) me[i] = me[i].map(v => v + move[i]);
    let best = [null, null];
    for (const it of S.items) {
      if (ids.has(it.id) || Math.abs(wrap((it.r[2] - h) * 4)) > 4) continue;
      const ot = ext([it]);
      if (ot[2][0] > me[2][1] + 1 || ot[2][1] < me[2][0] - 1) continue;
      for (const i of [0, 1]) {
        const j = 1 - i;
        if (ot[j][0] > me[j][1] + 1 || ot[j][1] < me[j][0] - 1) continue;
        for (const v of [ot[i][1] - me[i][0], ot[i][0] - me[i][1], ot[i][0] - me[i][0], ot[i][1] - me[i][1]]) if (Math.abs(v) < 0.7 && (best[i] === null || Math.abs(v) < Math.abs(best[i]))) best[i] = v;
      }
    }
    const f = [best[0] || 0, best[1] || 0];
    return [d[0] + f[0] * c + f[1] * s, d[1] - f[0] * s + f[1] * c];
  }
  // ---- the 3D view's drags: worked out from where the drag began
  let from = null;
  function drag(kind, v, phase) {
    if (phase === 'start') { from = {was: snap(), items: chosen().map(x => ({id: x.id, p: [...x.p], r: [...x.r]})), spots: spots().map(p => ({p, was: [...p]}))}; return; }
    if (!from) return;
    if (v === undefined || v === null) { if (phase === 'end') from = null; return; }
    const list = chosen(), st = S.step, q = x => Math.round(x / st) * st;
    list.forEach(it => { const f = from.items.find(x => x.id === it.id); it.p = [...f.p]; it.r = [...f.r]; });
    for (const x of from.spots) x.p.splice(0, 3, ...x.was);
    if (kind === 'xy') { const d = stickTo(list, [q(v[0]), q(v[1])]); shift(list, [d[0], d[1], 0]); for (const {p} of from.spots) { const up = p[2] - surface(p[0], p[1], p[2] + 0.5); p[0] = r2(p[0] + d[0]); p[1] = r2(p[1] + d[1]); if (Math.abs(up) < 0.6 && p !== S.start) p[2] = r2(surface(p[0], p[1], p[2] + 3)); } }
    else if (kind === 'z') { shift(list, [0, 0, q(v)]); for (const {p} of from.spots) p[2] = r2(p[2] + q(v)); }
    else if (list.length) spin(list, Math.round(v / S.turn) * S.turn, middle(list));
    if (phase === 'end') {
      const was = from.was;
      from = null;
      if (![...S.items].every(inside)) { put(was); say('That is outside the map.'); draw(); return; }
      S.undo.push(was); S.redo = [];
      after();
    } else show();
  }

  // ---- what a button or a key does
  const NEXT = {ahead: [0, 1, 0], behind: [0, -1, 0], left: [-1, 0, 0], right: [1, 0, 0], top: [0, 0, 1]};
  const acts = {
    undo() { const s = S.undo.pop(); if (s) { S.redo.push(snap()); put(s); after(); } },
    redo() { const s = S.redo.pop(); if (s) { S.undo.push(snap()); put(s); after(); } },
    top() { view?.top(); }, in() { view?.zoom(1.4); }, out() { view?.zoom(1 / 1.4); },
    fit() { fit(true); },
    whole() { if (view) { if (view.far()) go('build'); else view.whole(); } },
    look(b) { S.look = b.dataset.to; try { localStorage.setItem(LOOK_KEY, S.look); } catch { /* kept for now only */ } if (view) view.setLook(S.look); else showLook(S.look); },
    close() { close(); },
    side(b) { side(b.dataset.to); }, tips() { side('panel'); tips($('[data-mb-tips]').hidden); }, tipsok() { tips(false); $('[data-mb="tips"]').focus({preventScroll: true}); },
    del() { if (!S.sel.size) return; change(() => { if (S.sel.has('start')) S.start = null; S.race.gates = S.race.gates.filter(g => !S.sel.has(g.id)); S.items = S.items.filter(x => !S.sel.has(x.id)); S.sel = new Set(); }); },
    copyit() { const L = chosen(); if (!L.length) return; const w = span(L), g = new Set(L.map(x => x.g)).size === 1 && L[0].g ? freePiece() : 0; add(L.map(x => ({...x, p: [r2(x.p[0] + w.hi[0] - w.lo[0]), x.p[1], x.p[2]], g})), true); },
    next(b) {
      const it = chosen()[0], v = NEXT[b.dataset.to], bx = boxOf(it.k);
      const d = [0, 1, 2].map(i => v[i] * (bx[i + 3] - bx[i]));
      add([{...it, p: moved(it.p, it.r, d).map(r2)}], true);
    },
    piece() { const g = chosen()[0]?.g; if (g) { S.sel = new Set(S.items.filter(x => x.g === g).map(x => x.id)); draw(); } },
    ground() {
      const L = chosen(), st = spots();
      if (!L.length && !st.length) return;
      change(() => {
        if (L.length) { const m = middle(L), lo = foot(L); shift(L, [0, 0, surface(m[0], m[1], lo + 0.5, S.sel) + 0.01 - lo]); }
        for (const p of st) p[2] = r2(surface(p[0], p[1], p[2] + 0.5));
      });
    },
    up() { nudge([0, 0, S.step]); }, down() { nudge([0, 0, -S.step]); },
    left() { turnBy(S.turn); }, right() { turnBy(-S.turn); },
    pick(b) { const id = /^\d+$/.test(b.dataset.id) ? Number(b.dataset.id) : b.dataset.id; S.sel = new Set([id]); fit(false); draw(); },
    show() { fit(false); },
    all() { S.sel = new Set(S.items.map(x => x.id)); draw(); },
    empty() { change(() => { S.items = []; S.sel = new Set(); }); },
    start() {                                            // on top of what is selected, or next to a vehicle
      const L = chosen(), t = target(), car = new Set(S.items.filter(x => isCar(x.k)).map(x => x.id));
      let p;
      if (L.length === 1 && isCar(L[0].k)) { p = moved(L[0].p, [0, 0, L[0].r[2]], [boxOf(L[0].k)[0] - 1.2, 0, 0]); p[2] = surface(p[0], p[1], span(L).lo[2] + 1, car); }
      else if (L.length) { const m = middle(L); p = [m[0], m[1], surface(m[0], m[1], Infinity, car)]; } else p = [t.x, t.y, surface(t.x, t.y, Math.max(t.z, floor(t.x, t.y)) + 3, car)];
      change(() => { S.start = p.map(r2); S.sel = new Set(['start']); });
    },
    nostart() { change(() => { S.start = null; S.sel.delete('start'); }); },
    others() { change(() => { S.removeOthers = !S.removeOthers; }); },
    async copy() {
      try { await navigator.clipboard.writeText(await encode(S.items, S.start, plainRace())); say('The build code is copied.'); }
      catch { $('[data-mb-paste]').value = await encode(S.items, S.start, plainRace()); $('[data-mb-paste]').select(); say('Copy the code from the box.'); }
    },
    async paste() {
      const box = $('[data-mb-paste]');
      if (!box.value.trim()) { box.focus(); return; }
      let got;
      try { got = await decode(box.value, thing, LIM); } catch { say('This isn’t a build code from Save Garage, or part of it is missing.'); return; }
      change(() => { S.items = got.items.map(withId); S.start = got.start; S.sel = new Set(); if (got.race) setRace(got.race); });
      if (got.race) setMode('race');
      box.value = ''; fit(true); say('The build is loaded. Undo brings yours back.');
    },
    mode(b) { setMode(b.dataset.to); },
    map(b) { loadMap(b.dataset.id); },
    lay() { S.lay = !S.lay; if (S.lay) S.game = null; draw(); drawLib(); },
    cleartrack() { change(() => { S.race.gates = []; }); drawLib(); },
    earlier() { reorder(-1); }, later() { reorder(1); },
    settrack() { putTrack(); },
    drive() { startDrive(); },
    again() { startDrive(); }, stop() { stopDrive(); }, reset() { S.driving?.race.back(); view?.canvas.focus({preventScroll: true}); },
    gamerace(b) { const i = Number(b.dataset.id); S.game = S.game === i ? null : i; S.lay = false; drawLib(); draw(); if (S.game !== null) lookAll([...RACES[S.game].gates, ...RACES[S.game].line]); },
    raceshow(b) { S.races = b.dataset.to; drawLib(); },
    series(b) { const k = b.dataset.to; if (S.series.has(k)) S.series.delete(k); else S.series.add(k); drawLib(); },
    gamestart() { const [x, y, z] = RACES[S.game].go; change(() => { S.start = [x, y, r2(Math.max(z, floor(x, y)))]; }); say(RACES[S.game].rivals ? 'The save now loads you in next to this race’s organiser. Save edits writes it.' : 'The save now loads you in next to its start. Save edits writes it.'); },
    gameramps() { addRamps(); }, gamewalls() { addWalls(); }, gamearch() { addArch(); },
    addpiece() { addPiece(S.piece); },
    add(b) { addThing(b.dataset.k); },
  };
  function nudge(d) {
    const L = chosen(), st = spots();
    if (!L.length && !st.length) return;
    change(() => { shift(L, d); for (const p of st) p.splice(0, 3, ...p.map((v, i) => r2(v + d[i]))); if (!L.every(inside)) { shift(L, d.map(v => -v)); return false; } });
  }
  const turnBy = a => { const L = chosen(); if (L.length) change(() => spin(L, a, middle(L))); };

  // ---- ready maps, tracks and the game's own races
  let RACES = [];
  function setMode(m) {
    S.mode = m; S.lay = false;
    if (m === 'race') S.tab = 'race'; else { S.game = null; if (S.tab === 'race') S.tab = 'maps'; S.sel = new Set([...S.sel].filter(id => id === 'start' || typeof id === 'number')); }
    for (const x of el.querySelectorAll('[data-mb="mode"]')) x.setAttribute('aria-pressed', String(x.dataset.to === m));
    drawLib(); draw();
  }
  function loadMap(id) {
    if (!D) { say('The map is still loading. Try again in a moment.'); return; }
    const m = placeMap(id, floor), had = S.items.length;
    change(() => { S.items = m.items.map(withId); S.start = m.start; S.sel = new Set(); setRace(m.race && {...m.race, rivals: MAPS[id].kind === 'race' ? 5 : 3}); });
    if (view) fit(true, S.items.filter(x => !MAPS[id].at.pad || x.f));      // not the helicopter on the ground below
    say(had ? 'The map is in place of what you had. Undo brings it back.' : 'The map is there, and the game starts near it. Save edits writes it.');
  }
  const lookAll = pts => { const lo = [0, 1].map(i => Math.min(...pts.map(p => p[i]))), hi = [0, 1].map(i => Math.max(...pts.map(p => p[i]))), x = (lo[0] + hi[0]) / 2, y = (lo[1] + hi[1]) / 2; view?.look(x, y, floor(x, y), Math.min(9000, Math.max(60, Math.hypot(hi[0] - lo[0], hi[1] - lo[1]) * 1.15))); };
  function lay(p) {                                      // one more checkpoint where the view was clicked
    if (S.race.gates.length >= RACE.gates) { say(`A track can have ${RACE.gates} checkpoints.`); return; }
    const q = [p.x, p.y, surface(p.x, p.y, (p.z ?? floor(p.x, p.y)) + 1)];
    change(() => { S.race.gates.push(gate(q)); });
    drawLib();
  }
  function reorder(d) {
    const i = S.race.gates.findIndex(g => S.sel.has(g.id)), j = i + d;
    if (i < 0 || j < 0 || j >= S.race.gates.length) return;
    change(() => { const G = S.race.gates; [G[i], G[j]] = [G[j], G[i]]; });
  }
  const FAST = ['v:7b8ab45f', 'v:c1e908d2', 'v:bb78956a', 'v:067bc037', 'v:4c3fff49', 'v:ac33179c', 'v:4ee74355'].filter(k => thing.has(k));
  const PAINT = ['#d9d9de', '#1f4fd8', '#f2a516', '#1c1d22', '#1c8f5a', '#7a2bd1', '#f4f4f0'];      // the drivers' cars, told apart
  const rideOf = k => -boxOf(k)[2] + 0.03;
  // the track as objects: an arch, a pair of markers at each checkpoint, the other cars on the grid and yours behind them
  function putTrack() {
    const t = track(), n = S.race.gates.length, w = S.race.width;
    if (n < 2) { say('Lay at least two checkpoints first.'); return; }
    const old = new Set(S.items.filter(x => x.g === 255).map(x => x.id)), fresh = [];
    const near = (k, p, h) => { const z = surface(p[0], p[1], p[2] + 1.5, old); if (Math.abs(z - p[2]) < 1.5) fresh.push({k, p: [r2(p[0]), r2(p[1]), r2(z)], r: [0, 0, r3(wrap(h))], f: true, g: 255}); };
    S.race.gates.forEach((g, i) => {
      const h = t.heads[i], side = [Math.cos(h * RAD), Math.sin(h * RAD)], d = w / 2 + 0.8;
      if (!i || (!loop() && i === n - 1)) { near('race_arch', g.p, h); return; }
      for (const s of [-1, 1]) near(i % 2 ? 'tyre_double' : 'race_marker_c', [g.p[0] + side[0] * d * s, g.p[1] + side[1] * d * s, g.p[2]], h);
    });
    const spots = grid(t, S.race.rivals + 1, w);
    let start = null;
    spots.forEach((x, i) => {
      const z = surface(x.p[0], x.p[1], x.p[2] + 1.5, old), k = FAST[i % FAST.length], mine = i === spots.length - 1;
      if (Math.abs(z - x.p[2]) > 2) return;
      fresh.push({k, p: [r2(x.p[0]), r2(x.p[1]), r2(z + rideOf(k))], r: [0, 0, r3(wrap(x.h))], f: false, g: 255});
      if (mine) { const c = Math.cos(x.h * RAD), s = Math.sin(x.h * RAD), q = [x.p[0] + (i % 2 ? 1 : -1) * 2 * c, x.p[1] + (i % 2 ? 1 : -1) * 2 * s]; start = [r2(q[0]), r2(q[1]), r2(surface(q[0], q[1], x.p[2] + 1.5, old))]; }
    });
    const left = S.items.filter(x => !old.has(x.id)), many = left.length + fresh.length, vs = [...left, ...fresh].filter(x => isCar(x.k)).length;
    if (many > LIM.maxItems) { say(`That would be ${many} places, and a build can have ${LIM.maxItems}. Remove something first.`); return; }
    if (vs > LIM.maxVehicles) { say(`That would be ${vs} vehicles, and a build can have ${LIM.maxVehicles}.`); return; }
    change(() => { S.items = [...left, ...fresh.map(withId)]; if (start) S.start = start; S.sel = new Set(); });
    say('The track is in your build: arch, markers and cars. The start is next to the last car.');
  }
  // the game's own courses: the line, the checkpoints in their order and the places for things come with each of them
  // (map/races.json). Ramps stand in the middle of straight, level parts and lean with the road, tyre walls behind the
  // outer edge of the sharpest corners, the arch where the road fits between its feet
  const lines = new Map();
  function onGround(r) {                                 // the line in short steps, lifted where this map's ground is a little higher
    if (!lines.has(r)) {
      const L = r.line, out = [];
      L.forEach((a, i) => {
        const b = L[i + 1] || (r.closed ? L[0] : null), n = b ? Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 12)) : 1;
        for (let j = 0; j < n; j++) { const p = j ? a.map((v, k) => v + (b[k] - v) * j / n) : a, g = floor(p[0], p[1]); out.push([p[0], p[1], g > p[2] && g < p[2] + 2.5 ? g : p[2]]); }
      });
      lines.set(r, out);
    }
    return lines.get(r);
  }
  const mostRamps = () => Math.min(12, RACES[S.game].ramps.length);
  const taken = (x, y, z, d) => S.items.some(it => Math.hypot(it.p[0] - x, it.p[1] - y) < d && Math.abs(it.p[2] - z) < 4);
  function addRamps() {
    const G = RACES[S.game].ramps, n = Math.min(S.ramps, mostRamps()), g = freePiece(), list = [];
    for (let i = 0; i < n; i++) {
      const [x, y, z, h, up] = G[Math.floor((i + 0.5) * G.length / n)];
      if (!taken(x, y, z, 6)) list.push({k: 'boat_ramp_long', p: [x, y, r2(z - boxOf('boat_ramp_long')[2])], r: [up, 0, wrap(h)], f: true, g});
    }
    if (!list.length) { say('There are ramps at these places already.'); return; }
    if (!room(list)) return;
    change(() => { S.items.push(...list.map(withId)); });
    say(list.length === 1 ? '1 ramp is on the course.' : `${list.length} ramps are on the course.`);
  }
  function addWalls() {
    const g = freePiece(), list = RACES[S.game].walls.flat().filter(([x, y, z]) => !taken(x, y, z, 2.5)).map(([x, y, z, h]) => ({k: 'tyre_straight', p: [x, y, z], r: [0, 0, wrap(h)], f: true, g}));
    if (!list.length) { say('There are tyre walls in these corners already.'); return; }
    if (!room(list)) return;
    change(() => { S.items.push(...list.map(withId)); });
    say('Tyre walls stand in the sharpest corners.');
  }
  function addArch() {
    const [x, y, z, h] = RACES[S.game].arch, list = [{k: 'race_arch', p: [x, y, z], r: [0, 0, wrap(h)], f: true, g: freePiece()}];
    if (taken(x, y, z, 4)) { say('Something stands at the place of the arch already.'); return; }
    if (!room(list)) return;
    change(() => { S.items.push(...list.map(withId)); });
    say('The arch stands over the course, shortly after the start.');
  }

  // ---- the test drive: the build is driven in the 3D view, alone from the start or against others on the track
  const held = new Set(), KEYS = {w: 'gas', arrowup: 'gas', s: 'brake', arrowdown: 'brake', a: 'left', arrowleft: 'left', d: 'right', arrowright: 'right', ' ': 'hand'};
  const clock = t => { const m = Math.floor(t / 60), s = t - m * 60; return `${m}:${s < 10 ? '0' : ''}${s.toFixed(1)}`; };
  function pad() {                                       // a game controller, if one is there
    const p = [...(navigator.getGamepads?.() || [])].find(x => x?.connected);
    if (!p) return null;
    const x = Math.abs(p.axes[0]) > 0.12 ? p.axes[0] : 0, gas = p.buttons[7]?.value || 0, brake = p.buttons[6]?.value || 0;
    return x || gas || brake || p.buttons[0]?.pressed ? {steer: -x, gas: gas - brake, hand: !!p.buttons[0]?.pressed} : null;
  }
  function startDrive() {
    if (!view) return;
    const racing = S.mode === 'race';
    if (racing && S.race.gates.length < 2) { say('Lay at least two checkpoints first.'); return; }
    stopDrive(true);
    const solid = S.items.filter(x => !isCar(x.k) || x.f), w = makeWorld({floor: (x, y) => view.ground(x, y, Infinity, true), items: solid, boxOf}), parked = S.items.filter(x => isCar(x.k) && !x.f && !/^(boat|heli|plane)$/.test(thing.get(x.k).kind));
    let cars, race, t = null;
    if (racing) {
      t = track();
      cars = Array.from({length: S.race.rivals + 1}, (_, i) => ({id: 'c' + i, key: FAST[i % FAST.length], player: i === S.race.rivals, skill: LEVELS[S.race.level] * (1 - 0.012 * (i % 5))}));
      race = createRace({world: w, track: t, laps: loop() ? S.race.laps : 1, width: S.race.width, cars});
    } else {                                              // the parked vehicle next to the start, or a car where the view looks
      const q = S.start || (() => { const v = target(); return [v.x, v.y, surface(v.x, v.y, Math.max(v.z, floor(v.x, v.y)) + 3)]; })();
      const mine = parked.map(x => [Math.hypot(x.p[0] - q[0], x.p[1] - q[1], x.p[2] - q[2]), x]).sort((a, b) => a[0] - b[0])[0];
      // a map in the sky starts next to a helicopter on the ground: the drive is up there, in the car nearest to it
      const fly = S.items.some(x => isCar(x.k) && thing.get(x.k).kind === 'heli' && Math.hypot(x.p[0] - q[0], x.p[1] - q[1], x.p[2] - q[2]) < 25);
      const it = mine && (fly || mine[0] < 25) ? mine[1] : null;
      cars = [{id: 'c0', key: it ? it.k : FAST[0], player: true}];
      race = createRace({world: w, cars, start: {p: it ? [it.p[0], it.p[1], it.p[2] + boxOf(it.k)[2] + 0.2] : q, h: it ? it.r[2] : view.heading()}, count: 0});
      S.hidden = it?.id;
    }
    S.driving = {race, cars, track: t, last: 0, told: 0, done: false};
    held.clear(); S.sel = new Set(); S.lay = false;
    el.classList.add('is-driving'); view.resize();
    show();
    view.setRacers(cars.map((c, i) => ({id: c.id, key: c.key, thing: thing.get(c.key), colour: !racing ? null : c.player ? '#e8216f' : PAINT[i % PAINT.length]})));
    drawHud(true);
    view.canvas.focus({preventScroll: true});
    requestAnimationFrame(frame);
  }
  function stopDrive(quiet) {
    if (!S.driving) return;
    const p = S.driving.race.player.p;
    S.driving = null; S.hidden = null; held.clear();
    el.classList.remove('is-driving'); $('[data-mb-hud]').hidden = true;
    if (!view) return;
    view.setRacers([]); view.setBeam(null); view.resize();
    if (!quiet) { view.look(p[0], p[1], p[2], 45, true); draw(); view.canvas.focus({preventScroll: true}); }
  }
  function frame(now) {
    const D = S.driving;
    if (!D || !el.isConnected) return;
    requestAnimationFrame(frame);
    if (D.last && now - D.last < 7) return;
    const dt = D.last ? Math.min(0.1, (now - D.last) / 1000) : 0.016;
    D.last = now;
    if (document.hidden) return;
    const on = k => held.has(k) ? 1 : 0;
    D.race.step(dt, pad() || {gas: on('gas') - on('brake'), steer: on('left') - on('right'), hand: !!on('hand')});
    for (const c of D.race.cars) view.poseRacer(c.id, c.p, c.f, c.u);
    const me = D.race.player, big = boxOf(D.cars.find(c => c.player).key), next = D.track && me.end === null ? D.track.pts[D.track.gates[me.next]].p : null;
    view.setBeam(next);
    view.chase(me.p, me.f, me.u, dt, Math.max(1, (big[4] - big[1]) / 5.5));
    if (now - D.told > 90) { D.told = now; drawHud(); }
  }
  function drawHud(fresh) {
    const D = S.driving, box = $('[data-mb-hud]'), R = D.race, me = R.player, over = R.finished;
    if (fresh || over !== D.done) {
      D.done = over; box.hidden = false;
      const act = (a, icon, text) => `<button type="button" class="mb-flat" data-mb="${a}">${ic(icon)}<span>${text}</span></button>`, order = over ? R.order() : [];
      box.innerHTML = `<div class="mb-hud-top">${D.track ? `<p class="mb-dial"><small>Place</small><b data-h="place"></b></p>${D.track.closed ? '<p class="mb-dial"><small>Lap</small><b data-h="lap"></b></p>' : '<p class="mb-dial"><small>Checkpoint</small><b data-h="gate"></b></p>'}` : ''}<p class="mb-dial"><small>Time</small><b data-h="time"></b></p></div>
        <div class="mb-hud-acts">${act('reset', 'undo', D.track ? 'Back to the checkpoint' : 'Back to the start')}${act('again', 'redo', 'Start again')}${act('stop', 'x', 'End the drive')}</div>
        <p class="mb-count" data-h="count" aria-live="assertive"></p>
        ${over ? `<section class="mb-result" aria-label="Result"><h4>${R.place(me) === 1 ? 'You won' : 'Finished'}</h4><ol>${order.map(c => `<li${c === me ? ' class="is-me"' : ''}><span ${c === me ? '' : 'data-no-i18n'}>${c === me ? 'You' : esc(nameOf(D.cars.find(x => x.id === c.id).key))}</span><b data-no-i18n>${c.end === null ? '…' : clock(c.end)}</b></li>`).join('')}</ol><div class="mb-row"><button type="button" class="btn small primary" data-mb="again">${ic('redo')}<span>Race again</span></button><button type="button" class="btn small" data-mb="stop"><span>Back to building</span></button></div></section>` : ''}
        <p class="mb-speed"><b data-h="speed"></b> <small>km/h</small></p>
        <p class="mb-keys">${D.track ? 'W A S D or the arrow keys drive, Space is the handbrake, R goes back to the last checkpoint, Escape ends it.' : 'W A S D or the arrow keys drive, Space is the handbrake, R goes back to the start, Escape ends it.'}</p>
        <div class="mb-pads" role="group" aria-label="Driving"><span>${[['left', 'dpad-left', 'Left'], ['right', 'dpad-right', 'Right']].map(([k, t, n]) => `<button type="button" data-pad="${k}" aria-label="${n}">${ic(t)}</button>`).join('')}</span><span>${[['brake', 'dpad-down', 'Brake'], ['gas', 'dpad-up', 'Accelerate']].map(([k, t, n]) => `<button type="button" data-pad="${k}" aria-label="${n}">${ic(t)}</button>`).join('')}</span></div>`;
    }
    const set = (k, v) => { const x = box.querySelector(`[data-h="${k}"]`); if (x && x.textContent !== v) x.textContent = v; };
    set('speed', String(Math.round(Math.hypot(...me.v) * 3.6)));
    set('time', clock(Math.max(0, me.end ?? R.time)));
    set('place', `${R.place(me)} / ${R.cars.length}`); set('lap', `${R.lap(me)} / ${R.laps}`); set('gate', `${Math.min(me.done, D.track?.gates.length || 0)} / ${D.track?.gates.length || 0}`);
    set('count', R.time < 0 ? String(Math.ceil(-R.time)) : R.time < 0.9 && D.track ? 'GO' : '');
  }
  el.addEventListener('pointerdown', e => { const b = e.target.closest('[data-pad]'); if (b) { e.preventDefault(); held.add(b.dataset.pad); b.setPointerCapture?.(e.pointerId); } });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(t, e => { const b = e.target.closest?.('[data-pad]'); if (b) held.delete(b.dataset.pad); });
  el.addEventListener('keyup', e => { const k = KEYS[e.key.toLowerCase()]; if (k) held.delete(k); });
  el.addEventListener('focusout', e => { if (S.driving && !el.contains(e.relatedTarget)) held.clear(); });

  // a phone has room for one of the two columns under the view
  function side(k) { el.dataset.side = k; for (const x of el.querySelectorAll('[data-mb="side"]')) x.setAttribute('aria-pressed', String(x.dataset.to === k)); }
  function tips(on) { $('[data-mb-tips]').hidden = !on; $('[data-mb="tips"]').setAttribute('aria-pressed', String(on)); if (!on) try { localStorage.setItem(TIPS, '1'); } catch { /* full or private */ } }

  // ---- where to build
  const PLACES = {airport: [-2264, -1230, 4.1], bay: [120, 1700, 60]};
  function go(to) {
    if (!view) return;
    if (to === 'build') { if (S.items.length || S.start) { fit(true); return; } to = 'airport'; }
    const p = to === 'now' ? o.position && [o.position.x, o.position.y, o.position.z] : PLACES[to];
    if (!p) return;
    view.look(p[0], p[1], to === 'bay' ? 0 : floor(p[0], p[1]), 110);
  }
  function fit(all, some = S.items) {
    const L = all ? some : chosen(), st = S.start && (all || S.sel.has('start'));
    if (!view) return;
    if (!L.length) { if (st) view.look(...S.start, 25); return; }
    const b = span(L), m = middle(L);
    view.look(m[0], m[1], m[2], Math.min(900, Math.max(14, Math.hypot(b.hi[0] - b.lo[0], b.hi[1] - b.lo[1], b.hi[2] - b.lo[2]) * 1.25)));
  }

  // ---- drawing
  function show() {                                       // the 3D view only
    if (!view) return;
    const go = S.driving, list = S.items.filter(x => !go || !isCar(x.k) || (go.track ? x.f : x.id !== S.hidden)).map(x => ({id: x.id, key: x.k, thing: thing.get(x.k), p: x.p, r: x.r}));
    const G = S.mode === 'race' && S.game === null ? S.race.gates : [], T = G.length ? track() : null;
    G.forEach((g, i) => list.push({id: g.id, key: `gate:${S.race.width}:${i ? 1 : 0}`, gate: S.race.width, first: !i, p: g.p, r: [0, 0, T.heads[i]]}));
    if (go) view.setCourse([], null);
    else if (S.game !== null && RACES[S.game]) view.setCourse(RACES[S.game].gates, onGround(RACES[S.game]), RACES[S.game].closed);
    else view.setCourse(G.map(g => g.p), T && T.pts.filter((_, i) => i % 2 === 0 || i === T.pts.length - 1).map(({p}) => { const z = surface(p[0], p[1], p[2] + 3); return [p[0], p[1], Math.abs(z - p[2]) < 5 ? z : p[2]]; }), T?.closed);
    if (S.start && !go) list.push({id: 'start', key: 'start', start: true, p: S.start, r: [0, 0, 0]});
    view.set(list, S.sel);
  }
  const propPic = k => `<img src="art/props/${esc(k)}.webp" alt="" width="240" height="160" loading="lazy" decoding="async" draggable="false">`;
  function drawLib() {
    const box = $('[data-mb-lib]'), at = box.scrollTop;
    for (const b of el.querySelectorAll('[data-mb-tab]')) { const on = b.dataset.mbTab === S.tab; b.setAttribute('aria-pressed', String(on)); b.classList.toggle('is-on', on); }
    const race = el.querySelector('[data-mb-tab="race"]'), maps = el.querySelector('[data-mb-tab="maps"]');
    race.hidden = S.mode !== 'race'; maps.hidden = S.mode === 'race';
    if (S.tab === 'maps') box.innerHTML = `<p class="st-note mb-lead">One click puts a finished map in your save, with cars to drive. The game starts you close to it, mostly on a street or next to your own car, and for the airport at the terminal. Driving onto the airfield brings the police. For a map in the sky, take the helicopter on the beach.</p>
      <label class="mb-kind"><span>Kind</span><select data-mb-mapkind><option value="">${tr('All')}</option>${mapKinds.map(([k, n]) => `<option value="${k}"${k === mapKind ? ' selected' : ''}>${tr(n)}</option>`).join('')}</select></label>
      ${mapKinds.filter(([k]) => !mapKind || k === mapKind).map(([k, n]) => `<h4 class="st-gh">${n}</h4><div class="mb-maps">${mapCards(k)}</div>`).join('')}`;
    else if (S.tab === 'race') box.innerHTML = raceTab();
    else if (S.tab === 'pieces') {
      box.innerHTML = Object.entries(PIECES).map(([id, P]) => `<div class="mb-piece${S.piece === id ? ' is-open' : ''}">
        <button type="button" class="mb-item" data-mb-piece="${id}" aria-expanded="${S.piece === id}"><i class="mb-shape" aria-hidden="true">${pieceArt(id)}</i><span>${P.name}</span></button>
        ${S.piece === id ? `<div class="mb-form"><p class="st-note">${P.note}</p>${P.fields.map(([k, n, lo, hi, d]) => `<label><span>${n}</span><input type="number" min="${lo}" max="${hi}" step="1" value="${esc(S.vals[id + k] ?? d)}" data-mb-val="${id + k}"></label>`).join('')}
          <button type="button" class="btn small primary" data-mb="addpiece">${ic('plus')}<span>Add it</span></button></div>` : ''}</div>`).join('');
    } else {
      const car = S.tab === 'vehicles', groups = car ? C.kinds : C.groups, q = S.q.trim().toLowerCase();
      if (!groups.some(([k]) => k === S.group)) S.group = groups[0][0];
      box.innerHTML = `<label class="st-search mb-find">${ic('search')}<input type="search" placeholder="Search" aria-label="Search" autocomplete="off" value="${esc(S.q)}" data-mb-q></label>
        <label class="mb-kind"${q ? ' hidden' : ''}><span>Kind</span><select data-mb-group>${groups.map(([k, n]) => `<option value="${k}"${k === S.group ? ' selected' : ''}>${tr(n)}</option>`).join('')}</select></label><p class="st-note" data-mb-big hidden>These stood whole in our test on a PC. You can drive on the steep ramp. Most of the others are solid too, but you go straight through the cruise ship.</p><p class="mb-n" data-mb-n aria-live="polite"></p><div class="mb-cards" data-mb-found></div>`;
      drawFound();
    }
    box.scrollTop = at;
  }
  let mapKind = '';
  const mapKinds = [...MAP_GROUPS, ['race', 'Tracks for racing']];
  const mapCards = kind => Object.entries(MAPS).filter(([, m]) => (m.group || m.kind) === kind).map(([id, m]) => `<button type="button" class="mb-map" data-mb="map" data-id="${id}"><span class="mb-map-pic"><img src="art/maps/${id}.webp" alt="" width="480" height="270" loading="lazy" decoding="async" draggable="false"></span><b>${m.name}</b><small>${m.note}</small></button>`).join('');
  function raceTab() {
    const R = S.race, n = R.gates.length, num = (k, label, [lo, hi]) => `<label><span>${label}</span><input type="number" min="${lo}" max="${hi}" step="1" value="${R[k]}" data-mb-race="${k}"></label>`, g = S.game !== null ? RACES[S.game] : null;
    return `<section class="mb-own"><h4 class="st-gh">Your own track</h4>
      <p class="st-note">Lay checkpoints on the real map, on the road or on your build, then race against other cars here.</p>
      <button type="button" class="btn small${n ? '' : ' primary'}" data-mb="lay" aria-pressed="${S.lay}">${ic(S.lay ? 'check' : 'pin')}<span>${S.lay ? 'Done with checkpoints' : n ? 'Add checkpoints' : 'Lay the track'}</span></button>
      ${n ? `<p class="mb-n">${n === 1 ? '1 checkpoint' : `${n} checkpoints`}${n > 1 ? ` · <span data-no-i18n>${nf.format(Math.round(track().length))} m</span>` : ''}</p>
      <div class="mb-form"><label class="mb-check"><input type="checkbox" data-mb-race="closed" ${R.closed ? 'checked' : ''}><span>Lap track (back to the start)</span></label>${loop() ? num('laps', 'Laps', RACE.laps) : ''}${num('rivals', 'Other drivers', RACE.rivals)}
        <label><span>How good they are</span><select data-mb-race="level">${[['easy', 'Easy'], ['medium', 'Medium'], ['hard', 'Hard']].map(([k, t]) => `<option value="${k}" ${R.level === k ? 'selected' : ''}>${tr(t)}</option>`).join('')}</select></label>${num('width', 'Width in metres', RACE.width)}</div>
      <div class="mb-row mb-duo is-one"><button type="button" class="btn small primary" data-mb="drive" ${n > 1 ? '' : 'disabled'}>${ic('car')}<span>Race it now</span></button>
        <button type="button" class="st-chip" data-mb="settrack" ${n > 1 ? '' : 'disabled'}>${ic('flag')}<span>Put it in the save</span></button>
        <button type="button" class="st-chip" data-mb="cleartrack">${ic('trash')}<span>Remove the track</span></button></div>
      <p class="st-note">In the save go the arch, the markers and the cars. A save can’t hold a route, so in the game the other cars stand on the grid without a driver.</p>` : ''}</section>
      <section><h4 class="st-gh">Ready tracks</h4><div class="mb-maps">${mapCards('race')}</div></section>
      <section class="mb-courses"><h4 class="st-gh">Races in the game</h4>${RACES.length ? `<p class="st-note">${`${RACES.filter(x => x.rivals).length} of these ${RACES.length} courses are raced against the game’s own drivers.`} Put ramps on the course, then start the race in the game as usual. On PC the ramps stay on the road during the race. This isn’t tested on PS5 and Xbox yet.</p>
      <label class="st-search mb-find">${ic('search')}<input type="search" placeholder="Search" aria-label="Search the races" autocomplete="off" value="${esc(S.rq)}" data-mb-rq></label>
      <div class="mb-which" role="group" aria-label="Which races">${[['all', 'All'], ['rivals', 'Against drivers'], ['alone', 'On your own']].map(([k, n]) => `<button type="button" class="st-chip" data-mb="raceshow" data-to="${k}" aria-pressed="${S.races === k}"><span>${n}</span></button>`).join('')}</div>
      <div data-mb-races>${raceList()}</div>` : ''}</section>`;
  }
  // the courses by series: one series is open at a time or more, all that fit are open while something is searched
  const HOW = {laps: 'Several laps', lap: 'One lap', way: 'Point to point', trial: 'Time trial', foot: 'On foot', stunt: 'Stunt run'};
  const SERIES = x => x.rivals ? `<b data-no-i18n>${esc(x.series)}</b>` : '<b>Racing challenges</b>';
  function raceList() {
    const q = S.rq.trim().toLowerCase(), by = new Map();
    RACES.forEach((x, i) => {
      if (S.races !== 'all' && x.rivals !== (S.races === 'rivals')) return;
      if (q && !`${x.name} ${x.series} ${x.meet} ${tr(HOW[x.type])}`.toLowerCase().includes(q)) return;
      by.set(x.series, [...(by.get(x.series) || []), i]);
    });
    if (!by.size) return '<p class="st-note" role="status">Nothing found.</p>';
    return [...by].map(([k, L], n) => {
      const on = !!q || S.series.has(k) || L.includes(S.game), one = RACES[L[0]];
      return `<div class="mb-series"><button type="button" class="mb-item mb-ser" data-mb="series" data-to="${esc(k)}" aria-expanded="${on}"${on ? ` aria-controls="mb-ser-${n}"` : ''}>${ic('chevron-right')}<span>${SERIES(one)}<small class="${one.rivals ? 'is-rivals' : ''}">${ic(one.rivals ? 'car' : 'time')}<span>${one.rivals ? 'Against the game’s drivers' : 'On your own, no drivers'}</span></small></span><small data-no-i18n>${L.length}</small></button>
        ${on ? `<div id="mb-ser-${n}">${L.map(raceRow).join('')}</div>` : ''}</div>`;
    }).join('');
  }
  const km = m => m < 1000 ? `${nf.format(m)} m` : `${nf.format(Math.round(m / 100) / 10)} km`;
  function raceRow(i) {
    const x = RACES[i], on = S.game === i, most = on ? mostRamps() : 0;
    return `<div class="mb-piece${on ? ' is-open' : ''}"><button type="button" class="mb-item mb-race" data-mb="gamerace" data-id="${i}" aria-expanded="${on}"><span><span data-no-i18n>${esc(x.name)}</span>${x.rivals ? '' : `<small data-no-i18n>${esc(x.meet)}</small>`}</span><small><span>${HOW[x.type]}</span>${x.length ? `<span data-no-i18n>${km(x.length)}</span>` : ''}</small></button>
        ${on ? `<div class="mb-form">${most ? `<label><span>Ramps</span><input type="number" min="1" max="${most}" step="1" value="${Math.min(S.ramps, most)}" data-mb-ramps></label><button type="button" class="btn small primary" data-mb="gameramps">${ic('plus')}<span>Put ramps on the course</span></button>` : ''}
          ${x.walls.length ? `<button type="button" class="st-chip" data-mb="gamewalls">${ic('plus')}<span>Tyre walls in the corners</span></button>` : ''}${x.arch ? `<button type="button" class="st-chip" data-mb="gamearch">${ic('plus')}<span>Start arch</span></button>` : ''}
          <button type="button" class="st-chip" data-mb="gamestart">${ic('flag')}<span>${x.rivals ? 'Load in at its organiser' : 'Load in next to its start'}</span></button></div>
          ${x.rivals ? '<p class="st-note mb-vs">You race against the game’s own drivers here.</p>' : '<p class="st-note">There are no other drivers here.</p>'}
          ${x.line.length ? `<p class="st-note">The line on the map is the course, and the numbers are the order you drive it in.${most ? ' The ramps stand on its straight parts, facing the way the race goes.' : ' It has no straight, level part for a ready ramp.'}</p>` : '<p class="st-note">You ride freely in the park here, so there is no line. The number on the map is where it starts.</p>'}
          ${x.walls.length || x.arch ? '<p class="st-note">Tyre walls and the arch aren’t tested during a race yet.</p>' : ''}
          ${x.rivals ? '<p class="st-note">You start this race with its organiser, not at the first checkpoint. The button puts you a few steps away. Talk to him, pick Browse Races, then rent a car or take your own.</p>' : '<p class="st-note">You start it at its marker on the map.</p>'}
          <p class="st-note"><span>Where it starts:</span> <b data-no-i18n>${esc(x.meet)}</b></p>${x.series.startsWith('Hit') ? '<p class="st-note">These meets open after Join a Street Race in chapter 3.</p>' : '<p class="st-note">If you can’t start it yet, it opens later in your story. We don’t know yet when.</p>'}` : ''}</div>`;
  }
  // a ready piece from the side, as a small drawing
  function pieceArt(id) {
    const P = {ramp: 'M3 27 41 10v5L3 31z', deck: 'M4 12h40v5H4zM9 17v13M39 17v13', loop: 'M24 5a12.5 12.5 0 1 0 .1 0zM24 10a7.5 7.5 0 1 1-.1 0z', quarter: 'M6 30h12C31 30 40 21 40 6h-5c0 12-7 19-17 19H6z',
      wall: 'M5 8h18v10H5zM25 8h18v10H25zM5 20h18v10H5zM25 20h18v10H25z', gate: 'M7 31V20C7 11 14 5 24 5s17 6 17 15v11h-6V21c0-6-4-10-11-10s-11 4-11 10v10z'}[id];
    return `<svg viewBox="0 0 48 36" fill-rule="evenodd"><path d="${P}"/></svg>`;
  }
  function drawFound() {
    const car = S.tab === 'vehicles', q = S.q.trim().toLowerCase();
    const L = (car ? C.vehicles : C.objects).filter(x => q ? `${x.name} ${x.make || ''} ${car ? '' : tr(x.name)}`.toLowerCase().includes(q) : (x.kind || x.group) === S.group);
    const size = b => `${nf.format(Math.round((b[3] - b[0]) * 10) / 10)} × ${nf.format(Math.round((b[4] - b[1]) * 10) / 10)} × ${nf.format(Math.round((b[5] - b[2]) * 10) / 10)} m`;
    const f = $('[data-mb-found]'), n = $('[data-mb-n]'), big = $('[data-mb-big]');
    if (big) big.hidden = car || !!q || S.group !== 'big';
    if (n) n.textContent = car ? (L.length === 1 ? '1 vehicle' : `${nf.format(L.length)} vehicles`) : L.length === 1 ? '1 object' : `${nf.format(L.length)} objects`;
    if (f) f.innerHTML = L.length ? L.map(x => `<button type="button" class="mb-tile" data-mb="add" data-k="${esc(x.k)}"><span class="mb-pic${car ? ' is-car' : ''}">${car ? o.carPic(x.k.slice(2)) : propPic(x.k)}</span><b${car ? ' data-no-i18n' : ''}>${esc(x.name)}</b><small data-no-i18n>${car ? esc(x.make) : size(x.box)}</small></button>`).join('') : `<p class="st-note">Nothing found.</p>`;
  }
  function drawSel() {
    const L = chosen(), box = $('[data-mb-sel]'), one = L.length === 1 && !S.sel.has('start') ? L[0] : null;
    if (box.contains(document.activeElement) && document.activeElement.matches('input[type="number"]')) return;   // typing in it
    if (!S.sel.size) { box.innerHTML = `<h4 class="st-gh">Selected</h4><p class="st-note">${S.items.length ? 'Click a piece in the view to move, turn or copy it.' : 'Pick something on the left to add it to the middle of the view, or drag it onto the ground.'}</p>`; return; }
    const btn = (a, icon, text, more = '') => `<button type="button" class="st-chip" data-mb="${a}" ${more}>${icon ? ic(icon) : ''}<span>${text}</span></button>`;
    const only = !L.length && spots().length === 1 ? spots()[0] : null, at = only && only !== S.start ? S.race.gates.findIndex(g => g.p === only) : -1;
    const p = one ? one.p : only, num = (a, i, label, v, st) => `<label><span>${label}</span><input type="number" step="${st}" value="${r2(v)}" data-mb-num="${a}" data-i="${i}"></label>`;
    const above = p ? r2((one ? foot([one]) : p[2]) - floor(p[0], p[1])) : L.length ? r2(foot(L) - floor(...middle(L))) : 0;
    const allFixed = L.length && L.every(x => x.f);
    box.innerHTML = `${one ? `<div class="mb-big-pic">${isCar(one.k) ? o.carPic(one.k.slice(2)) : propPic(one.k)}</div>` : ''}<h4 class="st-gh">${one ? `<span ${isCar(one.k) ? 'data-no-i18n' : ''}>${esc(nameOf(one.k))}</span>` : at >= 0 ? `Checkpoint ${at + 1}` : only ? 'Where you start' : L.length ? `${L.length} pieces selected` : `${S.sel.size} checkpoints selected`}</h4>
      <p class="st-note">${above > 0.05 ? `${nf.format(above)} m above the ground.` : above < -0.05 ? `${nf.format(-above)} m into the ground.` : 'On the ground.'}</p>
      <div class="mb-row mb-duo">${L.length ? btn('left', 'undo', 'Turn left') + btn('right', 'redo', 'Turn right') : ''}${btn('up', '', 'Higher')}${btn('down', '', 'Lower')}${btn('ground', 'download', 'Put it down')}${btn('show', 'focus', 'Look at it')}
        ${L.length ? btn('copyit', 'copy', 'Copy') : ''}${one?.g && S.items.filter(x => x.g === one.g).length > 1 ? btn('piece', 'cube', 'Select the whole piece') : ''}${at >= 0 ? (at ? btn('earlier', '', 'One earlier') : '') + (at < S.race.gates.length - 1 ? btn('later', '', 'One later') : '') : ''}${btn('del', 'trash', 'Remove')}</div>
      ${one ? `<p class="mb-lab">Add another one</p><div class="mb-row mb-duo">${[['ahead', 'In front'], ['behind', 'Behind'], ['left', 'Left'], ['right', 'Right'], ['top', 'On top']].map(([k, n]) => btn('next', '', n, `data-to="${k}"`)).join('')}</div>` : ''}
      ${p ? `<div class="mb-nums">${num('p', 0, 'X (east)', p[0], 0.1)}${num('p', 1, 'Y (north)', p[1], 0.1)}${num('p', 2, 'Z (height)', p[2], 0.1)}${one ? num('r', 2, 'Heading', one.r[2], 1) + num('r', 0, 'Slope', one.r[0], 1) + num('r', 1, 'Lean', one.r[1], 1) : ''}</div>` : ''}
      ${L.length ? `<label class="mb-check"><input type="checkbox" data-mb-fixed ${allFixed ? 'checked' : ''}><span>Fixed in place</span></label><p class="st-note">${L.some(x => isCar(x.k)) ? 'Leave this off for a vehicle you want to drive.' : 'Fixed pieces stay in the air and don’t move when hit.'}</p>` : ''}${L.some(x => thing.get(x.k)?.tracked) ? `<div class="w3e-note is-warn mb-tracked">${ic('sign-caution')}<div><p>With a military tracker</p><p class="st-note">On a PS5, a placed Valkyrie and a placed Cargobob brought five stars as soon as the engine ran. The tracker can’t be taken out of a placed vehicle.</p><p class="st-note">To use one in peace, keep it in a garage and choose Remove tracker there.</p></div></div>` : ''}`;
  }
  function drawRest() {
    $('[data-mb="undo"]').disabled = !S.undo.length; $('[data-mb="redo"]').disabled = !S.redo.length;
    $('[data-mb="fit"]').disabled = !S.items.length;
    const hint = $('[data-mb-hint]'), far = !!view?.far();
    hint.hidden = !(S.lay || (far && S.game === null)); hint.textContent = S.lay ? 'Click where the next checkpoint goes. The order you click is the order you drive.' : 'Click the place where you want to build.';
    for (const b of el.querySelectorAll('[data-mb-sec]')) { const on = b.dataset.mbSec === S.sec; b.setAttribute('aria-pressed', String(on)); b.classList.toggle('is-on', on); }
    for (const x of el.querySelectorAll('[data-sec]')) x.hidden = x.dataset.sec !== S.sec;
    $('[data-mb-count]').innerHTML = `<span>Placed</span> <b>${S.items.length}</b> / ${LIM.maxItems} · <span>Vehicles</span> <b>${cars()}</b> / ${LIM.maxVehicles}`;
    const many = $('[data-mb-many]'); many.hidden = S.items.length <= TRIED;
    $('[data-mb-start]').innerHTML = `<h4 class="st-gh">Start the game here</h4><p class="st-note">${S.start ? 'The save asks for the yellow figure. In our tests on a PC the game picked a street or your own car near it, a few metres to about 400 m away.' : 'Load in on your build instead of where you saved. Select the piece you want to stand on first.'}</p>
      ${S.start && S.start[2] - floor(S.start[0], S.start[1]) > 5 ? '<p class="st-note">This is above the ground. In our tests the game put the player on the ground below instead, so start on the ground and build a ramp, or park a helicopter next to you.</p>' : ''}
      <div class="mb-row mb-duo is-one"><button type="button" class="st-chip" data-mb="start">${ic('flag')}<span>${S.start ? 'Move the start here' : 'Start here'}</span></button>${S.start ? `<button type="button" class="st-chip" data-mb="nostart">${ic('x')}<span>Load in where I saved</span></button>` : ''}</div>`;
    const list = $('.mb-all'), y = list ? list.scrollTop : 0;
    $('[data-mb-all]').innerHTML = `<h4 class="st-gh">Everything placed</h4>${S.items.length ? `<div class="mb-row"><button type="button" class="st-chip" data-mb="all"><span>Select everything</span></button><button type="button" class="st-chip" data-mb="empty">${ic('trash')}<span>Remove everything</span></button></div>
      <ul class="mb-all">${S.items.map(x => `<li><button type="button" class="mb-item" data-mb="pick" data-id="${x.id}" aria-pressed="${S.sel.has(x.id)}"><i class="mb-thumb">${isCar(x.k) ? o.carPic(x.k.slice(2)) : propPic(x.k)}</i><span ${isCar(x.k) ? 'data-no-i18n' : ''}>${esc(nameOf(x.k))}</span><small data-no-i18n>${x.p.map(v => nf.format(Math.round(v))).join(', ')}</small></button></li>`).join('')}</ul>` : '<p class="st-note">Nothing yet.</p>'}
      ${o.read.others ? `<p class="st-note">This save also holds ${o.read.others} objects placed by the game or another tool. They are kept.</p><label class="mb-check"><input type="checkbox" data-mb="others" ${S.removeOthers ? 'checked' : ''}><span>Remove those too</span></label>` : ''}`;
    if (y) $('.mb-all').scrollTop = y;
  }
  function draw() { show(); drawSel(); drawRest(); }

  // ---- events: all of them on the page's own element
  el.addEventListener('click', e => {
    if (carried) { carried = false; e.preventDefault(); return; }            // the end of a drag, not a click
    const sc = e.target.closest('[data-mb-sec]'); if (sc) { S.sec = sc.dataset.mbSec; drawRest(); return; }
    const t = e.target.closest('[data-mb-tab]'); if (t) { S.tab = t.dataset.mbTab; S.q = ''; drawLib(); return; }
    const pc = e.target.closest('[data-mb-piece]'); if (pc) { S.piece = S.piece === pc.dataset.mbPiece ? '' : pc.dataset.mbPiece; drawLib(); el.querySelector(`[data-mb-piece="${pc.dataset.mbPiece}"]`)?.focus(); return; }
    const b = e.target.closest('[data-mb]');
    if (!b || b.disabled) return;
    const a = b.dataset.mb, sel = `[data-mb="${a}"]${b.dataset.to ? `[data-to="${b.dataset.to}"]` : ''}${b.dataset.id ? `[data-id="${b.dataset.id}"]` : ''}`;
    acts[a]?.(b);
    if (!b.isConnected) (el.querySelector(sel) || view?.canvas)?.focus({preventScroll: true});   // redrawn: the keyboard stays where it was
  });
  el.addEventListener('input', e => {
    const t = e.target;
    if (t.matches('[data-mb-rq]')) { S.rq = t.value; $('[data-mb-races]').innerHTML = raceList(); }
    else if (t.matches('[data-mb-q]')) { S.q = t.value; $('.mb-kind').hidden = !!S.q.trim(); drawFound(); }
    else if (t.matches('[data-mb-val]')) S.vals[t.dataset.mbVal] = t.value;
  });
  el.addEventListener('change', e => {
    const t = e.target;
    e.stopPropagation();
    if (t.matches('[data-mb-race]')) {
      const k = t.dataset.mbRace, v = k === 'closed' ? t.checked : k === 'level' ? t.value : Math.round(Number(t.value)), lim = RACE[k];
      if (lim && !(lim[0] <= v && v <= lim[1])) { t.setAttribute('aria-invalid', 'true'); return; }
      change(() => { S.race[k] = v; }); drawLib(); el.querySelector(`[data-mb-race="${k}"]`)?.focus({preventScroll: true});
    }
    else if (t.matches('[data-mb-ramps]')) S.ramps = Math.min(mostRamps(), Math.max(1, Math.round(Number(t.value)) || 1));
    else if (t.matches('[data-mb-goto]')) { if (t.value) go(t.value); t.value = ''; view?.canvas.focus({preventScroll: true}); }
    else if (t.matches('[data-mb-mapkind]')) { mapKind = t.value; drawLib(); $('[data-mb-mapkind]')?.focus(); $('[data-mb-lib]')?.scrollTo?.(0, 0); }
    else if (t.matches('[data-mb-group]')) { S.group = t.value; drawFound(); $('[data-mb-lib]')?.scrollTo?.(0, 0); }
    else if (t.matches('[data-mb-step]')) S.step = Number(t.value);
    else if (t.matches('[data-mb-turn]')) S.turn = Number(t.value);
    else if (t.matches('[data-mb-stick]')) S.stick = t.checked;
    else if (t.matches('[data-mb-fixed]')) change(() => { for (const x of chosen()) x.f = t.checked; });
    else if (t.matches('[data-mb-num]')) {
      const v = Number(t.value), i = Number(t.dataset.i), one = chosen()[0], what = t.dataset.mbNum;
      if (t.value.trim() === '' || !Number.isFinite(v)) { t.setAttribute('aria-invalid', 'true'); return; }
      if (what === 'p' && !(LIM.bounds['xyz'[i]][0] <= v && v <= LIM.bounds['xyz'[i]][1])) { t.setAttribute('aria-invalid', 'true'); say('That is outside the map.'); return; }
      t.setAttribute('aria-invalid', 'false');
      change(() => { if (one) one[what][i] = what === 'r' ? wrap(v) : v; else { const q = spots()[0]; if (q) q[i] = v; } });
    }
  });
  el.addEventListener('keydown', e => {
    if (S.driving) {
      const k = e.key.toLowerCase();
      if (k === 'escape') { e.preventDefault(); e.stopPropagation(); stopDrive(); return; }
      if (KEYS[k] && !e.ctrlKey && !e.metaKey && !(k === ' ' && e.target.closest('button'))) { e.preventDefault(); held.add(KEYS[k]); return; }
      if (k === 'r' && !e.ctrlKey && !e.metaKey) { e.preventDefault(); acts.reset(); return; }
      if (k !== 'tab') return;
    }
    if (e.key === 'Escape' && S.lay) { e.stopPropagation(); acts.lay(); return; }
    if (e.key === 'Escape') {
      e.stopPropagation();
      if (S.sel.size) { S.sel = new Set(); draw(); view?.canvas.focus({preventScroll: true}); } else close();
      return;
    }
    if (e.key === 'Tab') {                               // the keyboard stays in the studio
      const f = [...el.querySelectorAll('button, input, select, textarea, canvas, [href]')].filter(x => !x.disabled && x.offsetParent), i = f.indexOf(document.activeElement);
      if (f.length && (e.shiftKey ? i <= 0 : i === f.length - 1)) { e.preventDefault(); f[e.shiftKey ? f.length - 1 : 0].focus(); }
      return;
    }
    const cmd = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
    if (e.target.closest('input, select, textarea')) return;
    if (cmd && k === 'z') { e.preventDefault(); acts[e.shiftKey ? 'redo' : 'undo'](); return; }
    if (cmd && k === 'y') { e.preventDefault(); acts.redo(); return; }
    if (e.target !== view?.canvas) return;                // the rest only with the view in focus, so a list keeps its keys
    if (cmd && k === 'd') { e.preventDefault(); acts.copyit(); return; }
    if (cmd && k === 'a') { e.preventDefault(); acts.all(); return; }
    if (cmd || e.altKey) return;
    const dirs = {arrowup: 0, arrowleft: 90, arrowdown: 180, arrowright: 270};
    if (k in dirs) {
      e.preventDefault();
      const a = Math.round((S.sel.size ? view.heading() : view.heading() * 1) / (S.sel.size ? 90 : 1)) * (S.sel.size ? 90 : 1) + dirs[k], d = S.sel.size ? S.step * (e.shiftKey ? 5 : 1) : view.distance() * 0.12;
      const v = [r3(-Math.sin(a * RAD) * d), r3(Math.cos(a * RAD) * d), 0];
      if (S.sel.size) nudge(v); else view.pan(v[0], v[1]);
    } else if (k === 'pageup' || k === 'pagedown') { e.preventDefault(); nudge([0, 0, (k === 'pageup' ? 1 : -1) * S.step * (e.shiftKey ? 5 : 1)]); }
    else if (k === 'q' || k === 'e') turnBy(k === 'q' ? S.turn : -S.turn);
    else if (k === 'g') acts.ground();
    else if (k === 'delete' || k === 'backspace') { e.preventDefault(); acts.del(); }
    else if (k === '+' || k === '=') view.zoom(1.4);
    else if (k === '-') view.zoom(1 / 1.4);
  });

  // ---- from the list onto the ground: a tile or a ready piece dragged into the view
  let carry = null, carried = false;
  el.addEventListener('pointerdown', e => {
    carried = false;
    const b = e.target.closest('[data-mb="add"], [data-mb-piece]');
    if (!b || e.button || e.pointerType === 'touch') return;
    carry = {k: b.dataset.k, piece: b.dataset.mbPiece, x: e.clientX, y: e.clientY, pic: (b.querySelector('.mb-pic, .mb-shape') || b).cloneNode(true), on: false};
  });
  const carryMove = e => {
    if (!carry) return;
    if (!carry.on) { if (Math.hypot(e.clientX - carry.x, e.clientY - carry.y) < 8) return; carry.on = true; carry.pic.classList.add('mb-carry'); el.append(carry.pic); el.classList.add('is-carrying'); }
    carry.pic.style.transform = `translate(${e.clientX}px, ${e.clientY}px) translate(-50%, -60%)`;
    e.preventDefault();
  };
  const carryEnd = e => {
    const c = carry;
    carry = null;
    if (!c?.on) return;
    c.pic.remove(); el.classList.remove('is-carrying');
    carried = true; setTimeout(() => { carried = false; }, 0);
    const p = e.type === 'pointerup' && document.elementFromPoint(e.clientX, e.clientY) === view?.canvas ? view.at(e.clientX, e.clientY) : null;
    if (!p) return;
    const at = {x: r2(p.x), y: r2(p.y), z: view.real ? p.z : floor(p.x, p.y)};
    if (c.piece) addPiece(c.piece, at); else addThing(c.k, at);
    view.canvas.focus({preventScroll: true});
  };
  window.addEventListener('pointermove', carryMove); window.addEventListener('pointerup', carryEnd); window.addEventListener('pointercancel', carryEnd);
  el.addEventListener('dragstart', e => e.preventDefault());

  async function boot() {
    const box = $('[data-mb-view]');
    try {
      const tm = await import('./teleport-map.js');
      if (!tm.webglOK()) throw new Error('webgl');
      const assets = o.assets(), dataP = tm.loadData('map/'), m3 = import('./builder3d.js');
      const races = fetch('map/races.json').then(x => x.ok ? x.json() : null).catch(() => null);
      D = await dataP; V3 = await m3;
      const j = await races; if (j?.format === 'sg-races/2') { RACES = j.races; if (S.tab === 'race') drawLib(); }
      if (gone) return;
      view = await V3.createView(box, {D, assets, look: S.look, keepFrame: o.keepFrame, on: {drag,
        pick(id, more, at) { if (S.lay && (id === null || typeof id === 'number')) { if (at) lay(at); return; } if (id === null) { if (!more) S.sel = new Set(); } else { S.sec = 'sel'; if (more) { if (S.sel.has(id)) S.sel.delete(id); else S.sel.add(id); } else S.sel = new Set([id]); } draw(); },
        moved(far) { $('[data-mb-hint]').hidden = !(S.lay || (far && S.game === null && !S.driving)); const b = $('[data-mb="whole"]'); if (b.getAttribute('aria-pressed') !== String(far)) b.setAttribute('aria-pressed', String(far)); },
        ground(x, y, z) { view.look(x, y, z ?? floor(x, y), view.far() ? 110 : Math.min(view.distance(), 110)); },
        loading(n) { $('[data-mb-load]').hidden = !n; },
        look: showLook,
        lost() { say('The 3D view stopped. Close the builder and open the tab again to bring it back.'); }}});
      if (gone) { view.dispose(); return; }
      box.querySelector('.mb-wait')?.remove();
      $('[data-to="real"]').hidden = !view.hosted; showLook(view.style);
      view.canvas.setAttribute('role', 'application');
      view.canvas.setAttribute('aria-label', 'Your build in 3D');
      const b = S.items.length ? span(S.items) : null, m = b && middle(S.items);
      if (b) view.look(m[0], m[1], m[2], Math.min(900, Math.max(14, Math.hypot(...[0, 1, 2].map(i => b.hi[i] - b.lo[i])) * 1.25)), true);
      else if (S.start) view.look(...S.start, 40, true); else view.look(PLACES.airport[0], PLACES.airport[1], floor(...PLACES.airport), 110, true);
    } catch (e) {
      console.error('Map builder', e);
      box.innerHTML = `<p class="mb-wait">The 3D view couldn’t be shown here. You can still add pieces and set their numbers on the right.</p>`;
    }
    draw();
  }

  // ---- opened over the page, and put away again
  let back = null, ready = null;
  function open() {
    if (el.isConnected) return ready;
    back = document.activeElement;
    document.body.append(el); document.body.classList.add('st-open');
    $('[data-mb-goto]').innerHTML = GOTO.map(([k, n]) => `<option value="${k}">${tr(n)}</option>`).join('');
    drawLib(); draw();
    let seen = false;
    try { seen = localStorage.getItem(TIPS) === '1'; } catch { /* private */ }
    if (!seen) { $('[data-mb-tips]').hidden = false; $('[data-mb="tips"]').setAttribute('aria-pressed', 'true'); }
    el.focus({preventScroll: true});
    if (ready) view?.resize(); else ready = boot();
    return ready;
  }
  function close(quiet) {
    if (!el.isConnected) return;
    stopDrive(true);
    el.remove(); document.body.classList.remove('st-open');
    say('');
    if (!quiet) { o.onClose?.(); if (back?.isConnected) back.focus({preventScroll: true}); }
  }
  return {el, open, close, state: S, acts, add, addThing, addPiece, get ready() { return ready; }, get view() { return view; }, get isOpen() { return el.isConnected; }, redraw() { draw(); },
    summary: () => ({placed: S.items.length, vehicles: cars(), start: !!S.start}),
    reset() { setRace(null); put({items: saved.items.map(x => ({...x, p: [...x.p], r: [...x.r]})), start: null, sel: [], removeOthers: false}); S.undo = []; S.redo = []; draw(); },
    dispose() { gone = true; clearTimeout(sayT); close(true); window.removeEventListener('pointermove', carryMove); window.removeEventListener('pointerup', carryEnd); window.removeEventListener('pointercancel', carryEnd); view?.dispose(); }};
}
