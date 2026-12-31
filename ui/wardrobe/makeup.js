// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Make-up panel (1.70.0; a private file of lighting.js, whose button opens it). Players on Discord
// asked to see a make-up before they apply it: every whole make-up of the game (engine makeups.py, makeup-list.js) as a
// picture of Lucia's face, and the picked one on her 3D face at once (viewer.js makeup). A view only, until Use this
// make-up stages it as Custom hash's part 'overlay' (host.makeupUse; Experimental, written with the page's other edits).
// 1.71.0: blush, lips, eyeliner, eyeshadow and face tattoos as picks of their own (engine makeuppieces.py),
// one of each kind (tattoos: as many as wanted) and each as strong as one of the strengths the game has for it. All of
// them show together, in the order the face is painted
export const NAME = 'makeup';
export const LANE = 'B';

const V = (() => { try { return new URL(import.meta.url).search; } catch { return ''; } })();
const urlOf = (kit, small = false) => new URL(`../art/makeup/${small ? 't/' : ''}${kit}.webp`, import.meta.url).pathname + V;
const icon = n => `<svg class="icon" aria-hidden="true"><use href="#i-${n}"/></svg>`;
// kind: [the button, one piece's name, the card without one, what the panel says about it]
export const KINDS = Object.freeze({
  look: ['Whole looks', n => `Make-up ${n}`, 'No make-up', 'See each make-up of the game on Lucia, from soft to bold. A whole make-up comes off when she showers or sleeps. Players say single pieces stay on, like blush, lips, eyeliner and eyeshadow.'],
  blush: ['Blush', n => `Blush ${n}`, 'No blush', 'Only the cheeks and the base. It goes together with a whole make-up.'],
  lips: ['Lips', n => `Lips ${n}`, 'No lipstick', 'Only the lips. They go over a whole make-up.'],
  liner: ['Eyeliner', n => `Eyeliner ${n}`, 'No eyeliner', 'Only the eyeliner. It goes over a whole make-up.'],
  shadow: ['Eyeshadow', n => `Eyeshadow ${n}`, 'No eyeshadow', 'Only the eyeshadow. It goes over a whole make-up.'],
  skin: ['Freckles', () => 'Freckles and moles', 'No freckles', 'The skin of a woman in the game with freckles on her face and moles on her body.'],
  tattoo: ['Face tattoos', n => `Tattoo ${n}`, 'No tattoos', 'Pick as many as you like. They all show together.'],
});
const PLACE = {forehead: n => `Forehead ${n}`, right: n => `Right side ${n}`, left: n => `Left side ${n}`, chin: n => `Chin ${n}`, face: n => `Whole face ${n}`, neck: n => `Neck ${n}`};
const WHERE = [['', 'Every place'], ['forehead', 'Forehead'], ['right', 'Right side'], ['left', 'Left side'], ['chin', 'Chin'], ['face', 'Whole face'], ['neck', 'Neck']];
const PAINT = ['tattoo', 'look', 'blush', 'shadow', 'liner', 'lips'];       // the lowest first

// list: makeup-list.js, which lighting.js reads with this file
export function create(ctx, {PIECES, STRENGTHS = {}, PLACES = {}, SALON = [], FRECKLES = [], SETS = {}}) {
  const {host, bus} = ctx;
  // every kit the panel knows, a strength of a piece under the piece: {kind, id, v (its strength, 255 the full one)}
  const known = new Map(), steps = {}, placeNo = {};
  for (const [kind, ids] of Object.entries(PIECES)) {
    const count = {};
    for (const id of ids) {
      known.set(id, {kind, id, v: 255});
      steps[id] = [...(STRENGTHS[id] || '').split(' ').filter(Boolean).map(x => { const [v, kit] = x.split(':'); known.set(kit, {kind, id, v: Number(v)}); return [Number(v), kit]; }), [255, id]];
      if (PLACES[id]) placeNo[id] = count[PLACES[id]] = (count[PLACES[id]] || 0) + 1;
    }
  }
  const allOf = kind => PIECES[kind].flatMap(id => SETS[id] || steps[id].map(x => x[1]));
  const label = id => { const k = known.get(id)?.kind; return !k ? '' : PLACES[id] ? PLACE[PLACES[id]](placeNo[id]) : KINDS[k][1](PIECES[k].indexOf(id) + 1); };
  let kind = 'look', shows = true, busy = 0, last = '', where = '';
  const on = {}, tats = [];                              // on her face: {kind: {id, v}}, and the tattoos' ids
  // picked on the page or in the save, the kits of ours
  const now = () => { try { const x = host.makeupNow?.() || {}, ours = l => [].concat(l || []).filter(k => known.has(k)); return {staged: ours(x.staged), saved: ours(x.saved)}; } catch { return {staged: [], saved: []}; } };
  const exp = () => { try { return !!host.experimental?.(); } catch { return false; } };
  const cur = () => (kind === 'tattoo' ? (tats.includes(last) ? last : '') : on[kind]?.id || '');
  const kitOf = k => { const x = on[k]; return x ? (steps[x.id].find(s => s[0] === x.v) || steps[x.id].at(-1))[1] : ''; };
  const curKit = () => (kind === 'tattoo' ? cur() : kitOf(kind));

  async function draw() {
    const layers = PAINT.flatMap(k => (k === 'tattoo' ? tats.map(id => ({url: urlOf(id), alpha: 1})) : on[k] ? [{url: urlOf(on[k].id), alpha: on[k].v / 255}] : []));
    const key = PAINT.flatMap(k => (k === 'tattoo' ? tats : [kitOf(k)])).filter(Boolean).join('+'), job = ++busy;
    const ok = await ctx.viewer?.makeup?.(key, {url: layers.length === 1 ? layers[0].url : '', layers});
    if (job !== busy) return false;
    shows = !key || !!ok;
    bus.emit('makeup:change', {kit: key});
    return shows;
  }
  function put(kit) {
    const x = known.get(kit);
    if (!x) return;
    if (x.kind === 'tattoo') { if (!tats.includes(x.id)) tats.push(x.id); } else on[x.kind] = {id: x.id, v: x.v};
  }
  // one piece on her face ('' takes the open kind's off)
  async function show(id, {camera = true} = {}) {
    const x = known.get(id);
    if (x) { put(id); last = x.id; } else if (kind === 'tattoo') tats.length = 0; else delete on[kind];
    if (camera) ctx.viewer?.camera?.('face');
    return draw();
  }
  // what covers the face (masks, helmets, glasses) is out of the picture while the panel is open; the outfit keeps it
  let off = [];
  function uncover(to) {
    const v = ctx.viewer;
    for (const id of off.splice(0)) v?.veil?.(id, false);
    if (!to) return;
    for (const p of ctx.store?.outfit?.('lucia')?.pieces || []) {
      const x = ctx.data?.item?.(p.id, 'lucia');
      if (!p.hidden && x && (x.cat === 'glasses' || ['mask', 'helmet', 'wrap'].includes(x.sub))) { v?.veil?.(p.id, true); off.push(p.id); }
    }
  }
  // the save's own make-up on her face as the editor opens, with the picks waiting over it
  function start() { const n = now(); for (const k of [...n.saved, ...n.staged]) put(k); if (n.saved.length || n.staged.length) draw(); }

  const isOn = id => (kind === 'tattoo' ? (id ? tats.includes(id) : !tats.length) : id === cur());
  function card(id) {
    const down = isOn(id);
    return `<button type="button" class="wdx-mk-c" data-wdx-mk="${id}" aria-pressed="${down}" tabindex="${(kind === 'tattoo' && last ? id === last : down) ? 0 : -1}">
      <img src="${urlOf(SETS[id] ? 'none' : id || 'none', true)}" alt="" width="144" height="144" loading="lazy" decoding="async"><span class="wdx-mk-n">${id ? label(id) : KINDS[kind][2]}</span>${SETS[id] ? '<span class="wdx-mk-s">No picture yet</span>' : ''}${SALON.includes(id) ? '<span class="wdx-mk-s">Salon</span>' : ''}${FRECKLES.includes(id) ? '<span class="wdx-mk-s">Freckles</span>' : ''}</button>`;
  }
  const pct = v => Math.max(1, Math.round(v / 2.55));
  function footHtml() {
    const n = now(), id = cur(), kit = curKit(), same = k => known.get(k)?.kind === kind, staged = n.staged.filter(same), saved = n.saved.filter(same);
    const out = `<button type="button" class="btn small" data-wdx-mk-out>${icon('minus')}<span>Take it off again</span></button>`;
    if (!id) {
      return kind !== 'tattoo' && staged.length ? `<div class="wdx-mk-row">${out}</div><p class="wdx-lt-muted"><span>Picked for your save</span> <b>${label(known.get(staged[0]).id)}</b></p>`
        : `<p class="wdx-lt-muted">${kind === 'tattoo' ? 'Pick a tattoo to see it on Lucia’s face.' : kind === 'skin' ? 'They can’t be shown on her face here yet.' : 'Pick a make-up to see it on Lucia’s face.'}</p>`;
    }
    const why = !shows ? '<p class="wdx-mk-warn" role="status">This make-up couldn’t be shown. Pick it again.</p>' : '';
    const code = `<code class="wdx-mk-code" data-no-i18n>${(SETS[id] || [kit]).map(k => `0x${k.toUpperCase()}`).join(' ')}</code>`, st = steps[id], at = Math.max(0, st.findIndex(s => s[1] === kit));
    const strong = st.length > 1 ? `<label class="wdx-mk-str"><span>How strong</span><input type="range" min="0" max="${st.length - 1}" step="1" value="${at}" data-wdx-mk-v aria-valuetext="${pct(st[at][0])}%"><output data-no-i18n>${pct(st[at][0])}%</output></label>` : '';
    if (!host.makeupUse) return `${why}<div class="wdx-mk-row"><b>${label(id)}</b>${code}</div>${strong}`;
    const mine = staged.includes(kit), there = !mine && saved.includes(kit) && (kind === 'tattoo' || !staged.length);
    const act = mine ? out : there ? '' : `<button type="button" class="btn small primary" data-wdx-mk-add>${icon('check')}<span>${kind === 'tattoo' ? 'Use this tattoo' : kind === 'skin' ? 'Use these freckles' : 'Use this make-up'}</span></button>`;
    const say = mine ? 'Picked. It goes into your save with Save edits.' : there ? (kind === 'tattoo' ? 'This tattoo is in your save.' : kind === 'skin' ? 'The freckles are in your save.' : 'This make-up is in your save.')
      : kind === 'look' ? 'Not fully tested yet. Players saw it in the game, but it can go away after sleeping.'
        : kind === 'skin' ? 'Nobody has tried this on Lucia yet. If her skin turns red in the game, take it off again.'
        : kind === 'tattoo' ? 'Not tested in the game yet. Tell us on Discord how it looks.' : 'Not fully tested yet. One player says these stay on after sleeping and washing.';
    return `${why}<div class="wdx-mk-row"><b>${label(id)}</b>${code}${act}</div>${strong}<p class="wdx-lt-muted">${say}</p>`;
  }
  const kindB = k => `<button type="button" data-wdx-mk-kind="${k}" aria-pressed="${k === kind}">${KINDS[k][0]}${(k === 'tattoo' ? tats.length : on[k]) ? '<span class="wdx-mk-dot" aria-hidden="true"></span>' : ''}</button>`;
  const cardsOf = () => ['', ...PIECES[kind].filter(id => kind !== 'tattoo' || !where || PLACES[id] === where)];
  const html = () => `<div class="wdx-mk wdx-mk6"><div class="wdx-hs-parts wdx-mk-kinds" role="group" aria-label="Kind">${Object.keys(KINDS).filter(k => PIECES[k]?.length).map(kindB).join('')}</div>
      <div class="wdx-mk-say"><p class="wdx-lt-muted">${KINDS[kind][3]}${off.length ? ' <span>Masks and glasses are hidden while you look.</span>' : ''}</p>${kind === 'tattoo' ? `<select data-wdx-mk-where aria-label="Where">${WHERE.map(([k, l]) => `<option value="${k}"${k === where ? ' selected' : ''}>${l}</option>`).join('')}</select>` : ''}</div>
      <div class="wdx-mk-grid" role="group" aria-label="${KINDS[kind][0]}" data-wdx-mk-grid>${cardsOf().map(card).join('')}</div>
      <div class="wdx-mk-foot" data-wdx-mk-foot>${footHtml()}</div></div>`;
  // the panel's parts after a change, without drawing its pictures again (the scroll place stays)
  function sync(root) {
    if (!root) return;
    const cards = [...root.querySelectorAll('[data-wdx-mk]')], stop = cards.find(b => b.dataset.wdxMk === (kind === 'tattoo' ? last : cur()));
    for (const b of cards) { b.setAttribute('aria-pressed', String(isOn(b.dataset.wdxMk))); b.tabIndex = b === (stop || cards[0]) ? 0 : -1; }
    for (const b of root.querySelectorAll('[data-wdx-mk-kind]')) {
      const k = b.dataset.wdxMkKind, has = !!(k === 'tattoo' ? tats.length : on[k]), d = b.querySelector('.wdx-mk-dot');
      if (has && !d) b.insertAdjacentHTML('beforeend', '<span class="wdx-mk-dot" aria-hidden="true"></span>'); else if (!has) d?.remove();
    }
    const f = root.querySelector('[data-wdx-mk-foot]');
    if (f) { const s = footHtml(); if (f.dataset.was !== s) { f.innerHTML = s; f.dataset.was = s; } }
  }
  // a press in the panel; answers whether it was one of its buttons
  async function click(t, root) {
    const d = t.dataset;
    if (d.wdxMkKind !== undefined) {
      if (d.wdxMkKind === kind || !PIECES[d.wdxMkKind]) return true;
      kind = d.wdxMkKind; last = kind === 'tattoo' ? tats.at(-1) || '' : '';
      const box = root?.querySelector('.wdx-mk'), row = box?.querySelector('.wdx-mk-kinds')?.scrollLeft || 0;
      if (box) {
        box.outerHTML = html();
        const r = root.querySelector('.wdx-mk-kinds'), b = root.querySelector(`[data-wdx-mk-kind="${kind}"]`);
        if (r) r.scrollLeft = row;
        b?.focus({preventScroll: true}); b?.scrollIntoView?.({block: 'nearest', inline: 'nearest'});
        root.querySelector('[data-wdx-mk][aria-pressed="true"]')?.scrollIntoView?.({block: 'nearest', inline: 'center'});
      }
      return true;
    }
    if (d.wdxMk !== undefined) {
      const id = d.wdxMk, away = kind === 'tattoo' && id && tats.includes(id);
      if (away) { tats.splice(tats.indexOf(id), 1); last = id; }                 // a tattoo pressed again comes off
      const wait = away ? draw() : show(id);
      sync(root);
      ctx.announce?.(id && !away ? label(id) : KINDS[kind][2]);
      await wait; sync(root);
      return true;
    }
    if ('wdxMkAdd' in d || 'wdxMkOut' in d) {
      const add = 'wdxMkAdd' in d;
      if (add && !exp() && !host.expAsk?.()) return true;      // asked once, here (1.71.0)
      await host.makeupUse?.(add ? SETS[cur()] || curKit() : '', kind === 'tattoo' ? [cur()] : allOf(kind), kind === 'tattoo');
      if (!add && kind === 'tattoo') { const i = tats.indexOf(cur()); if (i >= 0) tats.splice(i, 1); await draw(); }
      sync(root);
      root?.querySelector('[data-wdx-mk-foot] button')?.focus();
      return true;
    }
    return false;
  }
  // the strength; answers whether it was the slider
  let slow = 0;
  function input(e, root) {
    const x = e.target;
    if (x.dataset?.wdxMkWhere !== undefined) {              // the tattoos of one place
      where = WHERE.some(([k]) => k === x.value) ? x.value : '';
      const g = root?.querySelector('[data-wdx-mk-grid]');
      if (g) { g.innerHTML = cardsOf().map(card).join(''); g.scrollTop = 0; g.scrollLeft = 0; sync(root); }
      return true;
    }
    if (x.dataset?.wdxMkV === undefined || !on[kind]) return false;
    const [v, kit] = steps[on[kind].id][Number(x.value)] || [];
    if (!kit) return true;
    on[kind].v = v;
    x.setAttribute('aria-valuetext', `${pct(v)}%`);
    const o = x.parentElement?.querySelector('output');
    if (o) o.textContent = `${pct(v)}%`;
    clearTimeout(slow);
    slow = setTimeout(() => { const f = root?.querySelector('[data-wdx-mk-foot]'), had = document.activeElement === x; draw(); sync(root); if (had) f?.querySelector('[data-wdx-mk-v]')?.focus({preventScroll: true}); }, 120);
    return true;
  }
  // the arrow keys inside the grid of pictures; answers whether the key was used
  function key(e) {
    const b = e.target.closest?.('[data-wdx-mk]'), g = b?.closest('[data-wdx-mk-grid]');
    if (!g) return false;
    const all = [...g.querySelectorAll('[data-wdx-mk]')], i = all.indexOf(b), rtl = getComputedStyle(g).direction === 'rtl';
    const cols = Math.max(1, all.filter(x => x.offsetTop === all[0].offsetTop).length);
    const to = {ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1, ArrowDown: cols, ArrowUp: -cols, Home: -i, End: all.length - 1 - i}[e.key];
    if (to === undefined) return false;
    e.preventDefault(); e.stopPropagation();
    const n = all[Math.max(0, Math.min(all.length - 1, i + to))];
    for (const x of all) x.tabIndex = x === n ? 0 : -1;
    n?.focus();
    return true;
  }
  return {html, sync, click, input, key, show, start, uncover, kit: () => PAINT.flatMap(k => (k === 'tattoo' ? tats : [kitOf(k)])).filter(Boolean).join('+')};
}
