// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Make-up panel (1.70.0; a private file of lighting.js, whose button opens it). Players on Discord
// asked to see a make-up before they apply it: every whole make-up of the game (engine makeups.py, makeup-list.js) as a
// picture of Lucia's face, and the picked one on her 3D face at once (viewer.js makeup). A view only, until Add to my look
// stages it as Custom hash's part 'overlay' (host.makeupUse; Experimental, written with the page's other edits).
export const NAME = 'makeup';
export const LANE = 'B';

const V = (() => { try { return new URL(import.meta.url).search; } catch { return ''; } })();
const urlOf = (kit, small = false) => new URL(`../art/makeup/${small ? 't/' : ''}${kit}.webp`, import.meta.url).pathname + V;
const icon = n => `<svg class="icon" aria-hidden="true"><use href="#i-${n}"/></svg>`;

// list: makeup-list.js, which lighting.js reads with this file
export function create(ctx, {MAKEUPS, SALON, FRECKLES = []}) {
  const {host, bus} = ctx, numberOf = kit => MAKEUPS.indexOf(kit) + 1;
  let kit = '', shows = true, busy = 0;
  // the make-up picked on the page or in the save, one of ours ('' none)
  const now = () => { try { const x = host.makeupNow?.() || {}; return {staged: numberOf(x.staged) ? x.staged : '', saved: numberOf(x.saved) ? x.saved : ''}; } catch { return {staged: '', saved: ''}; } };
  const exp = () => { try { return !!host.experimental?.(); } catch { return false; } };

  async function show(id, {camera = true} = {}) {
    kit = numberOf(id) ? id : '';
    const job = ++busy;
    if (camera) ctx.viewer?.camera?.('face');
    const ok = await ctx.viewer?.makeup?.(kit, {url: kit ? urlOf(kit) : ''});
    if (job !== busy) return false;
    shows = !kit || !!ok;
    bus.emit('makeup:change', {kit});
    return shows;
  }
  // what covers the face (masks, helmets, glasses) is out of the picture while the panel is open; the outfit keeps it
  let off = [];
  function uncover(on) {
    const v = ctx.viewer;
    for (const id of off.splice(0)) v?.veil?.(id, false);
    if (!on) return;
    for (const p of ctx.store?.outfit?.('lucia')?.pieces || []) {
      const x = ctx.data?.item?.(p.id, 'lucia');
      if (!p.hidden && x && (x.cat === 'glasses' || ['mask', 'helmet', 'wrap'].includes(x.sub))) { v?.veil?.(p.id, true); off.push(p.id); }
    }
  }
  // the save's own make-up on her face as the editor opens
  function start() { const n = now(), id = n.staged || n.saved; if (id) show(id, {camera: false}); }

  function card(id) {
    const n = numberOf(id), what = id ? `Make-up ${n}` : 'No make-up';
    return `<button type="button" class="wdx-mk-c" data-wdx-mk="${id}" aria-pressed="${id === kit}" tabindex="${id === kit ? 0 : -1}">
      <img src="${id ? urlOf(id, true) : urlOf('none', true)}" alt="" width="144" height="144" loading="lazy" decoding="async"><span class="wdx-mk-n">${what}</span>${SALON.includes(id) ? '<span class="wdx-mk-s">Salon</span>' : ''}${FRECKLES.includes(id) ? '<span class="wdx-mk-s">Freckles</span>' : ''}</button>`;
  }
  function footHtml() {
    const n = now(), on = n.staged || n.saved;
    if (!kit) {
      return n.staged ? `<div class="wdx-mk-row"><button type="button" class="btn small" data-wdx-mk-out>${icon('minus')}<span>Take it off again</span></button></div><p class="wdx-lt-muted">${`Make-up ${numberOf(n.staged)} is picked for your save.`}</p>`
        : '<p class="wdx-lt-muted">Pick a make-up to see it on Lucia’s face.</p>';
    }
    const why = !shows ? '<p class="wdx-mk-warn" role="status">This make-up couldn’t be shown. Pick it again.</p>' : '';
    const code = `<code class="wdx-mk-code" data-no-i18n>0x${kit.toUpperCase()}</code>`;
    if (!host.makeupUse) return `${why}<div class="wdx-mk-row"><b>${`Make-up ${numberOf(kit)}`}</b>${code}</div>`;
    const act = n.staged === kit ? `<button type="button" class="btn small" data-wdx-mk-out>${icon('minus')}<span>Take it off again</span></button>`
      : n.saved === kit && !n.staged ? '' : `<button type="button" class="btn small primary" data-wdx-mk-add>${icon('check')}<span>Use this make-up</span></button>`;
    const say = n.staged === kit ? 'Picked. It goes into your save with Save edits.' : on === kit ? 'This make-up is in your save.'
      : 'Not fully tested yet. Players saw it in the game, but it can go away after sleeping.';
    return `${why}<div class="wdx-mk-row"><b>${`Make-up ${numberOf(kit)}`}</b>${code}${act}</div><p class="wdx-lt-muted">${say}</p>`;
  }
  const html = () => `<div class="wdx-mk"><p class="wdx-lt-muted">See each make-up of the game on Lucia, from soft to bold.${off.length ? ' <span>Masks and glasses are hidden while you look.</span>' : ''}</p>
      <div class="wdx-mk-grid" role="group" aria-label="Make-up" data-wdx-mk-grid>${['', ...MAKEUPS].map(card).join('')}</div>
      <div class="wdx-mk-foot" data-wdx-mk-foot>${footHtml()}</div></div>`;
  // the panel's parts after a change, without drawing its pictures again (the scroll place stays)
  function sync(root) {
    if (!root) return;
    for (const b of root.querySelectorAll('[data-wdx-mk]')) { const on = b.dataset.wdxMk === kit; b.setAttribute('aria-pressed', String(on)); b.tabIndex = on ? 0 : -1; }
    const f = root.querySelector('[data-wdx-mk-foot]');
    if (f) { const s = footHtml(); if (f.dataset.was !== s) { f.innerHTML = s; f.dataset.was = s; } }
  }
  // a press in the panel; answers whether it was one of its buttons
  async function click(t, root) {
    if (t.dataset.wdxMk !== undefined) {
      const id = t.dataset.wdxMk, wait = show(id);
      sync(root);
      ctx.announce?.(id ? `Make-up ${numberOf(id)}` : 'No make-up');
      await wait; sync(root);
      return true;
    }
    if ('wdxMkAdd' in t.dataset || 'wdxMkOut' in t.dataset) {
      if ('wdxMkAdd' in t.dataset && !exp() && !host.expAsk?.()) return true;      // asked once, here (1.71.0)
      await host.makeupUse?.('wdxMkAdd' in t.dataset ? kit : '', MAKEUPS);
      sync(root);
      root?.querySelector('[data-wdx-mk-foot] button')?.focus();
      return true;
    }
    return false;
  }
  // the arrow keys inside the grid of pictures; answers whether the key was used
  function key(e, root) {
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
  return {html, sync, click, key, show, start, uncover, kit: () => kit};
}
