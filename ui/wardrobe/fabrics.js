// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Clothes colours panel (1.71.0; a private file of lighting.js, whose button opens it, as does the
// button of a worn piece): the game's own plain colours and patterns (fabrics-list.js, engine garmentcolour.py) for the
// pieces that can take one, shown on the piece in the view at once. A view only, until Use this one stages it
// (host.useFabric; Experimental, written with the page's other edits). The game keeps one colour per piece and character.
export const NAME = 'fabrics';
export const LANE = 'B';

const V = (() => { try { return new URL(import.meta.url).search; } catch { return ''; } })();
const icon = n => `<svg class="icon" aria-hidden="true"><use href="#i-${n}"/></svg>`;
export const urlOf = id => new URL(`../art/fabric/${id}.webp`, import.meta.url).pathname + V;
export const FAMILIES = Object.freeze({white: 'White', grey: 'Grey', black: 'Black', beige: 'Beige',
  brown: 'Brown', red: 'Red', orange: 'Orange', yellow: 'Yellow', green: 'Green',
  turquoise: 'Turquoise', blue: 'Blue', purple: 'Purple', pink: 'Pink'});
export const KINDS = Object.freeze({checks: 'Checks', stripes: 'Stripes', camo: 'Camouflage', animal: 'Animal print',
  flowers: 'Flowers and leaves', tiedye: 'Tie-dye', shapes: 'Shapes and swirls', fun: 'Pictures and words'});
export const REPEAT = 4;                             // how often a pattern's picture goes across a piece in the view

export function create(ctx, {PLAIN, PATTERNS}) {
  const {host, bus} = ctx, esc = ctx.esc, t = s => (s ? ctx.t(s) : '');
  const who = () => ctx.store?.get?.().who || 'lucia';
  // every colour by its id: {id, hex, group, pattern, word and n: "Camouflage 3"}
  const all = new Map(), lists = {plain: [], pattern: []};
  for (const [part, rows, words] of [['plain', PLAIN, FAMILIES], ['pattern', PATTERNS, KINDS]]) {
    const count = {};
    for (const [id, hex, group] of rows) {
      count[group] = (count[group] || 0) + 1;
      const x = {id, hex, group, pattern: part === 'pattern', word: words[group], n: count[group]};
      all.set(id, x); lists[part].push(x);
    }
  }
  const label = x => (x ? `${t(x.word)} ${x.n}` : t('The game’s own'));       // in the page's language already
  const named = x => `<b data-no-i18n>${esc(label(x))}</b>`;
  const view = {part: 'plain', group: {plain: '', pattern: ''}, piece: ''};
  const tried = {lucia: {}, jason: {}};              // looked at and not used yet: {piece: a colour's id, or '' for the game's own}
  const exp = () => { try { return !!host.experimental?.(); } catch { return false; } };
  const now = w => { try { return host.fabricNow?.(w) || {}; } catch { return {}; } };
  const can = id => { try { return !!host.fabricTakes?.(id); } catch { return false; } };
  const worn = w => (ctx.store?.outfit?.(w)?.pieces || []).filter(p => can(p.id));
  // a piece nobody has named yet is called by its kind, or by its code
  const nameOf = id => { const x = ctx.data?.item?.(id, who()), cat = (ctx.exports?.data?.CATEGORIES || []).find(c => c[0] === x?.cat)?.[1];
    return x?.name && !/^(0x)?[0-9a-f]{8}$/i.test(x.name) ? x.name : `${cat ? `${t(cat)} · ` : ''}0x${id.toUpperCase()}`; };
  // what a piece has with Save edits, and what it shows: '' the game's own, 'other' a colour this list doesn't have
  const kept = (w, id) => { const n = now(w), s = n.staged || {}; return id in s ? s[id] || '' : (n.saved?.[id] ? (all.has(n.saved[id]) ? n.saved[id] : 'other') : ''); };
  const shown = (w, id) => (id in tried[w] ? tried[w][id] : kept(w, id));

  // ---- on the piece in the view (viewer.js calls it for each piece it draws, through ctx.paint)
  const pics = new Map();
  function picture(THREE, id) {
    if (!pics.has(id)) pics.set(id, new Promise((ok, no) => {
      new THREE.TextureLoader().load(urlOf(id), x => {
        x.wrapS = x.wrapT = THREE.RepeatWrapping; x.repeat.set(REPEAT, REPEAT); x.flipY = false; x.anisotropy = 4;
        if (THREE.SRGBColorSpace) x.colorSpace = THREE.SRGBColorSpace;
        x.userData.sgCached = true;                  // stays when a piece goes: another may wear it
        ok(x);
      }, undefined, e => { pics.delete(id); no(e); });
    }));
    return pics.get(id);
  }
  const cloth = m => m && !m.isShaderMaterial && m.color && !/skin|body|hair/i.test(m.name || '');
  async function paint(id, root, THREE) {
    if (!root || !THREE || !can(id)) return;
    const x = all.get(shown(who(), id)), job = root.userData.sgFabric = {};
    let tex = null;
    if (x?.pattern) { try { tex = await picture(THREE, x.id); } catch { tex = null; } }
    if (root.userData.sgFabric !== job) return;      // another colour was picked meanwhile
    root.traverse(o => {
      if (!o.isMesh) return;
      for (const m of [].concat(o.material || [])) {
        if (!cloth(m)) continue;
        const was = m.userData.sgCloth ||= {map: m.map || null, color: m.color.clone()};
        const map = !x ? was.map : x.pattern ? tex || was.map : null;
        if (!!m.map !== !!map) m.needsUpdate = true;
        m.map = map;
        if (!x) m.color.copy(was.color); else if (x.pattern) m.color.set(tex ? '#ffffff' : `#${x.hex}`); else m.color.set(`#${x.hex}`);
      }
    });
    if (tex) ctx.viewer?.redraw?.();
  }
  const repaint = id => ctx.viewer?.repaint?.(x => !id || x === id);
  // anything of this character in another colour (the panel's file is then needed before it is opened)
  const any = w => { const n = now(w); return !!(Object.keys(n.staged || {}).length || Object.keys(n.saved || {}).length); };

  // ---- the panel
  function open(id = '') {
    const list = worn(who()).map(p => p.id), sel = ctx.store?.get?.().selected;
    view.piece = [id, view.piece, sel, list[0]].find(x => x && list.includes(x)) || '';
    const at = all.get(view.piece ? shown(who(), view.piece) : '');
    if (at) view.part = at.pattern ? 'pattern' : 'plain';
    if (view.piece) { const c = ctx.data?.item?.(view.piece, who())?.cat; ctx.viewer?.camera?.(({shoes: 'feet', hats: 'face', glasses: 'face', tops: 'upper', jewellery: 'upper'})[c] || 'full'); }
    return view.piece;
  }
  function close() { for (const w of ['lucia', 'jason']) if (Object.keys(tried[w]).length) { tried[w] = {}; repaint(); } }   // looked at only: the piece's own again
  const words = () => (view.part === 'plain' ? FAMILIES : KINDS);
  const rows = () => lists[view.part].filter(x => !view.group[view.part] || x.group === view.group[view.part]);
  function card(x) {
    const on = !!view.piece && shown(who(), view.piece) === (x?.id || '');
    const pic = !x ? `<span class="wdx-hs-pic" aria-hidden="true">${icon('restore')}</span>` : x.pattern ? `<img src="${urlOf(x.id)}" alt="" width="96" height="96" loading="lazy" decoding="async">`
      : `<span class="wdx-fb-sw" aria-hidden="true" style="background:#${x.hex}"></span>`;
    return `<button type="button" class="wdx-mk-c wdx-fb-c" data-wdx-fb="${x?.id || ''}" aria-pressed="${on}" tabindex="${on ? 0 : -1}">${pic}<span class="wdx-mk-n" data-no-i18n>${esc(label(x))}</span></button>`;
  }
  const opt = (v, label, on) => `<option value="${esc(v)}"${on ? ' selected' : ''}>${esc(label)}</option>`;
  const gridHtml = () => [null, ...rows()].map(card).join('');
  function footHtml() {
    const w = who(), id = view.piece, s = shown(w, id), k = kept(w, id), x = all.get(s), staged = id in (now(w).staged || {});
    const out = `<button type="button" class="btn small" data-wdx-fb-out>${icon('minus')}<span>Take it off again</span></button>`;
    if (s === k) {
      if (staged) return `<div class="wdx-mk-row">${named(x)}${out}</div><p class="wdx-lt-muted">Picked. It goes into your save with Save edits, when an outfit in the save has this piece.</p>`;
      if (k === 'other') return '<p class="wdx-lt-muted">Your save has another colour on this piece that isn’t in this list. The view shows the game’s own.</p>';
      return x ? `<div class="wdx-mk-row">${named(x)}</div><p class="wdx-lt-muted">This colour is in your save.</p>` : '<p class="wdx-lt-muted">Pick a colour or a pattern to see it on the piece.</p>';
    }
    return `<div class="wdx-mk-row">${named(x)}<button type="button" class="btn small primary" data-wdx-fb-add>${icon('check')}<span>Use this one</span></button></div>
      <p class="wdx-lt-muted">${w === 'jason' ? 'Not fully tested yet. Every outfit of Jason’s with this piece gets it.' : 'Not fully tested yet. Every outfit of Lucia’s with this piece gets it.'}${x?.pattern ? ' <span>In the game a pattern can be bigger or smaller.</span>' : ''}</p>`;
  }
  const partB = (k, label) => `<button type="button" data-wdx-fb-part="${k}" aria-pressed="${view.part === k}">${label}</button>`;
  function html() {
    const list = worn(who());
    if (!list.length) return `<div class="wdx-mk wdx-fb-none"><p><b>${who() === 'jason' ? 'Nothing Jason has on can change its colour.' : 'Nothing Lucia has on can change its colour.'}</b></p>
      <p class="wdx-lt-muted">Clothes from the shops always keep their colour. Many clothes that other characters wear can change it.</p>
      <div class="wdx-mk-row"><button type="button" class="btn small primary" data-wdx-fb-find>${icon('search')}<span>Show clothes that can</span></button></div></div>`;
    const g = view.group[view.part];
    return `<div class="wdx-mk wdx-hs wdx-fb"><div class="wdx-hs-parts" role="group" aria-label="Colour or pattern">${partB('plain', 'Plain colours')}${partB('pattern', 'Patterns')}</div>
      <div class="wdx-hs-tools"><select data-wdx-fb-f="piece" data-no-i18n aria-label="${esc(t('Which piece'))}">${list.map(p => opt(p.id, nameOf(p.id), p.id === view.piece)).join('')}</select>
      <select data-wdx-fb-f="group" aria-label="${esc(t('Kind'))}">${opt('', t(view.part === 'plain' ? 'Any colour' : 'Every kind'), !g)}${Object.entries(words()).map(([k, x]) => opt(k, t(x), g === k)).join('')}</select></div>
      <div class="wdx-mk-grid wdx-fb-grid" role="group" aria-label="Colours and patterns" data-wdx-fb-grid>${gridHtml()}</div>
      <div class="wdx-mk-foot" data-wdx-fb-foot>${footHtml()}</div></div>`;
  }
  function redraw(root) { const b = root?.querySelector('.wdx-mk'); if (b) { b.outerHTML = html(); root.querySelector('[data-wdx-fb][aria-pressed="true"]')?.scrollIntoView?.({block: 'nearest', inline: 'center'}); } }
  // after a change, without drawing the pictures again; a piece put on or taken off meanwhile draws the panel again
  function sync(root) {
    if (!root) return;
    const list = worn(who()), has = root.querySelector('[data-wdx-fb-f="piece"]');
    if (!!has !== !!list.length || (has && [...has.options].map(o => o.value).join() !== list.map(p => p.id).join())) { open(); redraw(root); return; }
    if (!has) return;
    const s = shown(who(), view.piece), cards = [...root.querySelectorAll('[data-wdx-fb]')], stop = cards.find(b => b.dataset.wdxFb === s) || cards[0];
    for (const b of cards) { b.setAttribute('aria-pressed', String(b.dataset.wdxFb === s)); b.tabIndex = b === stop ? 0 : -1; }
    const f = root.querySelector('[data-wdx-fb-foot]');
    if (f) { const h = footHtml(); if (f.dataset.was !== h) { f.innerHTML = h; f.dataset.was = h; } }
  }
  // a press in the panel; answers whether it was one of its buttons
  async function click(b, root) {
    const d = b.dataset, w = who(), id = view.piece;
    if (d.wdxFbPart !== undefined) {
      if (d.wdxFbPart !== view.part) { view.part = d.wdxFbPart === 'pattern' ? 'pattern' : 'plain'; redraw(root); root?.querySelector(`[data-wdx-fb-part="${view.part}"]`)?.focus({preventScroll: true}); }
      return true;
    }
    if ('wdxFbFind' in d) { bus?.emit('dye:open', {}); return true; }
    if (d.wdxFb !== undefined && id) {
      if (d.wdxFb === kept(w, id)) delete tried[w][id]; else tried[w][id] = d.wdxFb;
      sync(root); repaint(id);
      ctx.announce?.(label(all.get(d.wdxFb)));
      return true;
    }
    if (('wdxFbAdd' in d || 'wdxFbOut' in d) && id) {
      const add = 'wdxFbAdd' in d;
      if (add && !exp() && !host.expAsk?.()) return true;
      host.useFabric?.(w, id, add ? shown(w, id) || null : undefined);
      delete tried[w][id];
      sync(root); repaint(id);
      root?.querySelector('[data-wdx-fb-foot] button, [data-wdx-fb][tabindex="0"]')?.focus({preventScroll: true});
      return true;
    }
    return false;
  }
  function input(e, root) {
    const x = e.target, f = x.dataset?.wdxFbF;
    if (!f) return false;
    if (f === 'piece') { open(x.value); if (ctx.store?.get?.().selected !== x.value) { ctx.store?.set?.({selected: x.value}); bus?.emit('item:select', {id: x.value}); } } else view.group[view.part] = words()[x.value] ? x.value : '';
    redraw(root);
    root?.querySelector(`[data-wdx-fb-f="${f}"]`)?.focus({preventScroll: true});
    return true;
  }
  // the arrow keys inside the grid; answers whether the key was used
  function key(e) {
    const b = e.target.closest?.('[data-wdx-fb]'), g = b?.closest('[data-wdx-fb-grid]');
    if (!g) return false;
    const list = [...g.querySelectorAll('[data-wdx-fb]')], i = list.indexOf(b), rtl = getComputedStyle(g).direction === 'rtl';
    const cols = Math.max(1, list.filter(x => x.offsetTop === list[0].offsetTop).length);
    const to = {ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1, ArrowDown: cols, ArrowUp: -cols, Home: -i, End: list.length - 1 - i}[e.key];
    if (to === undefined) return false;
    e.preventDefault(); e.stopPropagation();
    const n = list[Math.max(0, Math.min(list.length - 1, i + to))];
    for (const x of list) x.tabIndex = x === n ? 0 : -1;
    n?.focus();
    return true;
  }
  return {html, sync, click, input, key, open, close, paint, repaint, any, uncover: on => { if (!on) close(); }, piece: () => view.piece};
}
