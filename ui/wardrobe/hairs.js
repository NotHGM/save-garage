// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Hairstyles panel (1.70.0; a private file of lighting.js, whose button opens it): every hairstyle the
// people of NPC swap wear (host.npcHairs, the same list as the page's NPC hairstyles), found by word, length or kind, and
// the picked one on the character's own head at once (viewer.js tryHair). A view only, until Add to my look picks that
// person's hair in NPC swap (host.useHair: Only the hair; Experimental, written with the page's other edits).
export const NAME = 'hairs';
export const LANE = 'B';
export const PAGE = 48;                              // cards drawn at once ("Show more" adds as many)
export const LENGTHS = Object.freeze([['', 'Any length'], ['short', 'Short hair'], ['medium', 'Medium hair'], ['long', 'Long hair']]);

const icon = n => `<svg class="icon" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const HEX = /^#[0-9a-f]{6}$/;
const fold = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

// the styles a search, a length and a kind leave (a word is found in the style's words, English or the page's, its code, and
// the names of the people who wear it); t: a text in the page's language
export function filter(list, {q = '', long = '', kind = ''} = {}, t = s => s) {
  const words = fold(q).split(/\s+/).filter(Boolean);
  return (list || []).filter(h => (!long || h.long === long) && (!kind || h.kind === kind)
    && (!words.length || (s => words.every(w => s.includes(w)))(fold([h.name, h.texture, h.length, t(h.name), t(h.texture), t(h.length), `0x${h.kit}`, ...h.names].join(' ')))));
}

export function create(ctx) {
  const {host} = ctx, esc = ctx.esc, t = s => (s ? ctx.t(s) : '');
  const who = () => ctx.store?.get?.().who || 'lucia';
  const view = {who: '', list: null, failed: false, q: '', long: '', kind: '', shown: PAGE, kit: '', id: '', plain: false};
  const now = () => { try { return host.hairNow?.(who()) || {id: ''}; } catch { return {id: ''}; } };
  const exp = () => { try { return !!host.experimental?.(); } catch { return false; } };
  const styleOf = id => (id ? view.list?.find(h => h.looks.some(x => x.id === id)) : null) || null;
  const lookOf = (h, id) => h?.looks.find(x => x.id === id) || h?.looks[0] || null;

  async function load() {
    const w = who();
    if (view.who !== w) Object.assign(view, {who: w, list: null, kit: '', id: '', kind: '', shown: PAGE});
    if (!view.list) {
      let got = null;
      try { got = await host.npcHairs?.(w); } catch { got = null; }
      if (who() !== w) return load();
      view.list = Array.isArray(got) ? got : null; view.failed = !view.list;
    }
    if (!view.id) { const id = now().id, h = styleOf(id); if (h) Object.assign(view, {kit: h.kit, id: lookOf(h, id).id}); }
    return view.list;
  }
  // the picked style on the head: '' is the hair the character has without the panel
  async function show(id) {
    const h = styleOf(id);
    Object.assign(view, {kit: h?.kit || '', id: h ? id : ''});
    ctx.viewer?.camera?.('face');
    view.plain = !!h && (await ctx.viewer?.tryHair?.(who(), id)) === false;
    if (!h) await ctx.viewer?.tryHair?.(who(), '');
  }
  // what covers the hair (hats, helmets, a hairstyle of the wardrobe) is out of the picture while the panel is open
  let off = [];
  function uncover(on) {
    const v = ctx.viewer;
    for (const id of off.splice(0)) v?.veil?.(id, false);
    if (!on) return;
    for (const p of ctx.store?.outfit?.(who())?.pieces || []) {
      const x = ctx.data?.item?.(p.id, who());
      if (!p.hidden && x && ['hats', 'hair'].includes(x.cat)) { v?.veil?.(p.id, true); off.push(p.id); }
    }
  }

  const dot = x => HEX.test(x.a || '') ? `<span class="wdx-hs-dot" aria-hidden="true" style="background:${HEX.test(x.b || '') ? `linear-gradient(115deg, ${x.a} 0 36%, ${x.b} 36% 62%, ${x.a} 62%)` : x.a}"></span>` : '<span class="wdx-hs-dot" aria-hidden="true"></span>';
  const pic = url => `<span class="wdx-hs-pic" aria-hidden="true">${icon('scissors')}${url ? `<img src="${esc(url)}" alt="" width="144" height="144" loading="lazy" decoding="async">` : ''}</span>`;
  function card(h) {
    const on = h.kit === view.kit, x = lookOf(h, on ? view.id : '');
    return `<button type="button" class="wdx-mk-c wdx-hs-c" data-wdx-hs="${h.kit}" aria-pressed="${on}" tabindex="${on ? 0 : -1}">${pic(x.face)}<span class="wdx-mk-n">${esc(h.name)}</span></button>`;
  }
  function gridHtml() {
    if (view.failed) return '<p class="wdx-mk-warn" role="alert">The hairstyles couldn’t be read. Close this panel and open it again.</p>';
    if (!view.list) return '<p class="wdx-lt-muted" role="status">Loading…</p>';
    const all = filter(view.list, view, t), page = all.slice(0, view.shown), sel = all.find(h => h.kit === view.kit);
    if (sel && !page.includes(sel)) page.unshift(sel);
    return `<button type="button" class="wdx-mk-c wdx-hs-c" data-wdx-hs="" aria-pressed="${!view.kit}" tabindex="${view.kit ? -1 : 0}">${pic('')}<span class="wdx-mk-n">${who() === 'jason' ? 'His hair now' : 'Her hair now'}</span></button>`
      + page.map(card).join('') + (all.length ? '' : '<p class="wdx-lt-muted wdx-hs-none">Nothing matches that search.</p>')
      + (all.length > view.shown ? `<button type="button" class="btn small quiet wdx-hs-more" data-wdx-hs-more>${`Show more (${all.length - view.shown} left)`}</button>` : '');
  }
  function footHtml() {
    const n = now(), h = view.list?.find(x => x.kit === view.kit), x = lookOf(h, view.id);
    const out = `<button type="button" class="btn small" data-wdx-hs-out>${icon('minus')}<span>Take it off again</span></button>`;
    if (!h) return n.id && styleOf(n.id) && n.only ? `<div class="wdx-mk-row">${out}</div>` : `<p class="wdx-lt-muted">${who() === 'jason' ? 'Pick a hairstyle to see it on Jason.' : 'Pick a hairstyle to see it on Lucia.'}</p>`;
    const words = [h.name, h.texture, h.length].filter(Boolean).map(s => `<span>${esc(s)}</span>`).join(' · ');
    const dots = h.looks.length > 1 ? `<div class="wdx-hs-dots" role="group" aria-label="${esc(t('Hair colour'))}">${h.looks.slice(0, 14).map(l => `<button type="button" class="wdx-hs-db" data-wdx-hs-at="${esc(l.id)}" aria-pressed="${l.id === x.id}" title="${esc(l.name)}" aria-label="${esc(`${t('Hair colour')}: ${l.name}`)}">${dot(l)}</button>`).join('')}</div>` : '';
    const act = n.id === x.id ? (n.only ? out : '') : n.blocked ? '' : `<button type="button" class="btn small primary" data-wdx-hs-add>${icon('check')}<span>Use this hair</span></button>`;
    const say = n.id === x.id ? 'Picked. It goes into your save with Save edits.' : n.blocked ? 'The own look is picked to go back. Remove that pick in NPC swap first.'
      : 'Not fully tested yet. The game may show another hair colour.';
    return `${view.plain ? '<p class="wdx-mk-warn" role="status">There is no 3D model of this hair yet, so the view doesn’t change.</p>' : ''}
      <div class="wdx-mk-row"><b class="wdx-hs-w">${words}</b>${act}</div>${dots}
      <p class="wdx-lt-muted"><span>Worn by</span> <span data-no-i18n>${esc(x.name)}</span> <code class="wdx-mk-code" data-no-i18n>0x${esc(h.kit.toUpperCase())}</code></p><p class="wdx-lt-muted">${say}</p>`;
  }
  const opt = (v, label, on) => `<option value="${esc(v)}"${on ? ' selected' : ''}>${esc(label)}</option>`;
  function toolsHtml() {
    const kinds = new Map();
    for (const h of view.list || []) kinds.set(h.kind, {name: h.name, n: (kinds.get(h.kind)?.n || 0) + 1});
    return `<div class="wdx-hs-tools"><input type="search" class="wdx-hs-q" data-wdx-hs-q value="${esc(view.q)}" placeholder="${esc(t('Like “ponytail” or “Vicki”'))}" aria-label="${esc(t('Search NPC hairstyles'))}" autocomplete="off" spellcheck="false">
      <select data-wdx-hs-f="long" aria-label="${esc(t('How long'))}">${LENGTHS.map(([k, l]) => opt(k, t(l), view.long === k)).join('')}</select>
      <select data-wdx-hs-f="kind" aria-label="${esc(t('Kind'))}">${opt('', t('Every kind'), !view.kind)}${[...kinds].sort((a, b) => b[1].n - a[1].n).map(([k, x]) => opt(k, `${t(x.name)} (${x.n})`, view.kind === k)).join('')}</select></div>`;
  }
  const html = () => `<div class="wdx-mk wdx-hs">${toolsHtml()}
      <div class="wdx-mk-grid" role="group" aria-label="${esc(t('NPC hairstyles'))}" data-wdx-hs-grid>${gridHtml()}</div>
      <div class="wdx-mk-foot" data-wdx-hs-foot>${footHtml()}</div></div>`;
  function drawGrid(root) { const g = root?.querySelector('[data-wdx-hs-grid]'); if (g) { g.innerHTML = gridHtml(); g.scrollTop = 0; g.scrollLeft = 0; } }
  // the panel's parts after a change, without drawing its pictures again (the scroll place stays)
  function sync(root) {
    if (!root) return;
    for (const b of root.querySelectorAll('[data-wdx-hs]')) {
      const on = b.dataset.wdxHs === view.kit; b.setAttribute('aria-pressed', String(on)); b.tabIndex = on ? 0 : -1;
      const face = on && view.kit ? lookOf(view.list?.find(h => h.kit === view.kit), view.id)?.face : null, im = b.querySelector('img');
      if (face && im && im.getAttribute('src') !== face) im.src = face;
    }
    const f = root.querySelector('[data-wdx-hs-foot]');
    if (f) { const s = footHtml(); if (f.dataset.was !== s) { const at = document.activeElement?.dataset?.wdxHsAt; f.innerHTML = s; f.dataset.was = s; if (at) f.querySelector(`[data-wdx-hs-at="${CSS.escape(at)}"]`)?.focus({preventScroll: true}); } }
  }
  // a press in the panel; answers whether it was one of its buttons
  async function click(b, root) {
    const d = b.dataset;
    if (d.wdxHs !== undefined || d.wdxHsAt !== undefined) {
      const h = d.wdxHsAt !== undefined ? styleOf(d.wdxHsAt) : view.list?.find(x => x.kit === d.wdxHs), x = d.wdxHsAt !== undefined ? lookOf(h, d.wdxHsAt) : h?.looks[0], wait = show(x?.id || '');
      view.plain = false; sync(root);
      ctx.announce?.(h ? h.name : who() === 'jason' ? 'His hair now' : 'Her hair now');
      await wait; sync(root);
      return true;
    }
    if ('wdxHsMore' in d) { const n = view.shown; view.shown += PAGE; const g = root?.querySelector('[data-wdx-hs-grid]'), top = g?.scrollTop || 0; drawGrid(root); if (g) g.scrollTop = top; root?.querySelectorAll('[data-wdx-hs]')[n + 1]?.focus({preventScroll: true}); return true; }
    if ('wdxHsAdd' in d || 'wdxHsOut' in d) {
      const add = 'wdxHsAdd' in d;
      if (add && !exp() && !host.expAsk?.()) return true;          // asked once, here, not by a switch on another page (1.71.0)
      host.useHair?.(who(), add ? view.id : null);
      if (!add) await show('');
      sync(root);
      root?.querySelector('[data-wdx-hs-foot] button')?.focus();
      return true;
    }
    return false;
  }
  // the search box and the two lists; answers whether it was one of them
  let typing = 0;
  function input(e, root) {
    const x = e.target;
    if (x.dataset?.wdxHsQ === undefined && !x.dataset?.wdxHsF) return false;
    if (x.dataset.wdxHsF) view[x.dataset.wdxHsF === 'long' ? 'long' : 'kind'] = x.value; else view.q = x.value;
    view.shown = PAGE;
    clearTimeout(typing);
    typing = setTimeout(() => drawGrid(root), x.dataset.wdxHsF ? 0 : 150);
    return true;
  }
  // the arrow keys inside the grid of pictures; answers whether the key was used
  function key(e) {
    const b = e.target.closest?.('[data-wdx-hs]'), g = b?.closest('[data-wdx-hs-grid]');
    if (!g) return false;
    const all = [...g.querySelectorAll('[data-wdx-hs]')], i = all.indexOf(b), rtl = getComputedStyle(g).direction === 'rtl';
    const cols = Math.max(1, all.filter(x => x.offsetTop === all[0].offsetTop).length);
    const to = {ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1, ArrowDown: cols, ArrowUp: -cols, Home: -i, End: all.length - 1 - i}[e.key];
    if (to === undefined) return false;
    e.preventDefault(); e.stopPropagation();
    const n = all[Math.max(0, Math.min(all.length - 1, i + to))];
    for (const x of all) x.tabIndex = x === n ? 0 : -1;
    n?.focus();
    return true;
  }
  return {html, sync, click, input, key, load, show, uncover, picked: () => view.id};
}
