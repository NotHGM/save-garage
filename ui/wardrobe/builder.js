// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's outfit builder (lane E; ui/wardrobe/CONTRACT.md, "builder.js"): the rules of putting a piece on
// (what shares its wardrobe slot comes off, a one-piece takes off top and bottom, the pairs the game wears together stay:
// /api/outfit-editor 'layers' and 'pieceLayers'), wear styles (StateNames the game writes for that piece), the diff
// with the save's outfit, each piece's status from the engine's check, and the Wearing strip. Every change is one
// store.commit (one undo step). Writing goes through the page: stage() hands the target to host.stageSlot (the Outfit
// editor's draft, oeSet), and the page's Save edits writes it with the engine's checks, unchanged.
//
// STUB (contract 1): apply() handles every action without the slot rules (a piece is added or taken off as asked), and
// the strip is empty. Lane E replaces the bodies, keeping every name and shape in CONTRACT.md.
export const NAME = 'builder';
export const LANE = 'E';
// the actions apply() takes ({type, ...}); CONTRACT.md lists their fields
export const ACTIONS = Object.freeze(['wear', 'remove', 'state', 'hide', 'pin', 'clear', 'load', 'slot', 'label', 'allow']);
// a piece's status words (tile marks, chips, the footer count)
export const STATUS = Object.freeze(['safe', 'added', 'experimental', 'refused', 'unknown']);

const HEX8 = /^[0-9a-f]{8}$/;

export function create(ctx = {}) {
  const store = ctx.store, bus = ctx.bus;
  const offs = [];
  let el = null;
  const now = who => store.outfit(who);
  // one action -> one undo step (false when nothing changed or the action is unknown)
  function apply(a = {}) {
    if (!store || !ACTIONS.includes(a.type)) return false;
    const who = a.who || store.get().who, o = now(who), ps = o.pieces;
    const one = (id, f) => ps.map(p => (p.id === id ? {...p, ...f(p)} : p));
    let next = null, label = '';
    if (a.type === 'wear' && HEX8.test(a.id || '')) {
      next = {...o, pieces: [...ps.filter(p => p.id !== a.id), {id: a.id, state: a.state || null, hidden: false, pinned: false}]}; label = 'Put on';
    } else if (a.type === 'remove') { next = {...o, pieces: ps.filter(p => p.id !== a.id)}; label = 'Took off'; }
    else if (a.type === 'state') { next = {...o, pieces: one(a.id, () => ({state: a.state || null}))}; label = 'Changed how it’s worn'; }
    else if (a.type === 'hide') { next = {...o, pieces: one(a.id, () => ({hidden: !!a.hidden}))}; label = a.hidden ? 'Hid' : 'Showed'; }
    else if (a.type === 'pin') { next = {...o, pieces: one(a.id, () => ({pinned: !!a.pinned}))}; label = 'Pinned'; }
    else if (a.type === 'clear') { next = {...o, pieces: ps.filter(p => p.pinned && a.keepPinned)}; label = 'Cleared'; }
    else if (a.type === 'load' && a.outfit && Array.isArray(a.outfit.pieces)) { next = {...o, ...a.outfit, who}; label = 'Loaded a look'; }
    else if (a.type === 'slot') { next = {...o, slot: a.slot || null}; label = 'Picked an outfit slot'; }
    else if (a.type === 'label') { next = {...o, label: a.label || null}; label = 'Named the outfit'; }
    else if (a.type === 'allow') { next = {...o, allowUnwritten: !!a.on}; label = 'Allowed pieces'; }
    return next ? store.commit(next, {who, label}) : false;
  }
  const undo = who => store?.undo(who) || false;
  const redo = who => store?.redo(who) || false;
  // the draft against the save's outfit: {added: [id], removed: [id], changed: [{id, from, to}]}
  function diff(who) {
    const o = now(who), s = store.get().saved[o.who]?.pieces || [];
    const was = new Map(s.map(p => [p.id, p])), is = new Map(o.pieces.map(p => [p.id, p]));
    return {added: [...is.keys()].filter(id => !was.has(id)), removed: [...was.keys()].filter(id => !is.has(id)),
      changed: [...is.values()].filter(p => was.has(p.id) && was.get(p.id).state !== p.state).map(p => ({id: p.id, from: was.get(p.id).state, to: p.state}))};
  }
  // the engine's target for the draft (outfiteditor.py _target): {kits: [[id, state]], label, flag, allowUnwritten?}
  function target(who) {
    const o = now(who);
    return {kits: o.pieces.filter(p => p.state).map(p => [p.id, p.state]), label: o.label || '00000000', flag: o.flag || 0,
      ...(o.allowUnwritten ? {allowUnwritten: true} : {})};
  }
  // a piece's STATUS word for the current check ('unknown' until a check came back)
  const status = (id, who) => store?.get().status[who || store.get().who]?.[id] || 'unknown';
  // the engine's check of the draft (POST /api/outfit-editor/check through host); stub: no request
  async function check(who) { void who; return null; }
  // Write to save: the draft into its outfit slot as an edit of this save (host.stageSlot); answers {ok, code}
  async function stage(who) {
    const w = who || store.get().who, o = now(w);
    if (!ctx.host?.stageSlot || ctx.host.demo) return {ok: false, code: 'no_engine'};
    if (!o.slot) return {ok: false, code: 'no_slot'};
    ctx.host.stageSlot(w, o.slot, target(w));
    bus?.emit('write:done', {who: w, ok: true, code: ''});
    return {ok: true, code: ''};
  }
  // the Wearing strip into its region (the shell's 'wearing' element)
  function mount(host) {
    el = host;
    if (el) el.insertAdjacentHTML('beforeend', '<ul class="wdx-chips" data-wdx-chips></ul>');
    if (bus) {
      offs.push(bus.on('item:try', d => apply({type: 'wear', id: d.id, who: d.who})));
      offs.push(bus.on('look:wear', d => apply({type: 'load', outfit: d.look?.outfit, who: d.look?.who})));
      offs.push(bus.on('write:request', d => { stage(d.who); }));
    }
  }
  function dispose() { for (const f of offs.splice(0)) f(); el?.querySelector('[data-wdx-chips]')?.remove(); el = null; }
  return {mount, apply, undo, redo, diff, target, status, check, stage, dispose};
}
