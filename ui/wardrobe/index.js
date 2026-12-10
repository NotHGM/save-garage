// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe (preview), put together (lane H; ui/wardrobe/CONTRACT.md). ui/app.js imports this file only while
// "Try the new Wardrobe (preview)" is on, and calls mount(root, host) with an element it keeps across the page's
// drawings and the host bridge (app.js nw3Host: the engine, the save's outfit draft, the 3D assets, the page's words).
// This file draws the shell (its regions), makes the shared context, imports the other modules with the page's version
// in their address, creates them in a fixed order and mounts each into its region. The modules never import each
// other: each gets the others through ctx (CONTRACT.md, "Context").
export const CONTRACT_VERSION = 1;
export const PREFIX = 'wdx-';
// in creation order: what a module's create(ctx) may use is created before it
export const MODULES = Object.freeze(['bus', 'store', 'data', 'viewer', 'lighting', 'builder', 'browse', 'looks', 'share']);
// the shell's regions and the module that draws into each (lane H draws 'bar', 'footer' and 'live')
export const REGIONS = Object.freeze({bar: 'index', looks: 'looks', stage: 'viewer', browse: 'browse', wearing: 'builder', footer: 'index', overlay: 'share', live: 'index'});
// the performance budgets (01-ux-spec.md 3.7); lane I measures against these
export const BUDGETS = Object.freeze({
  frameMs: {desktop: 16.7, phone: 33},          // while interacting; nothing is drawn while idle
  drawCalls: 150,                               // a full outfit, web tier
  triangles: {web: 300000, hd: 1500000},
  gpuBytes: {simple: 192 << 20, web: 384 << 20, hd: 1200 << 20},
  pixelRatio: {simple: 1, web: 1.5, hd: 2},     // caps: min(devicePixelRatio, cap)
  photoMax: 4096,                               // the longest side of a photo
  longTaskMs: 50,                               // no main-thread task longer during a try-on
  firstFrameMs: {warm: 1000, cold: 2500},       // first lit frame after opening
  tryOnMs: {warm: 150, cold: 600},              // one piece on the model
  previewDelayMs: 120,                          // hover or long-press before a preview
  hdParallel: 2,                                // HD fetches at a time
  domTiles: 60,                                 // Browse tiles in the DOM at once
  manifestGzipBytes: 400 * 1024,                // the per-character wardrobe manifest, over the wire
});

let current = null;                             // the mounted editor: {root, ctx, mods, abort}

// the version the page was loaded at (app.js imports this file with ?v=...), passed on to every module and stylesheet
const query = () => { try { return new URL(import.meta.url).search; } catch { return ''; } };

function shellHtml(who) {
  const b = w => `<button type="button" class="wdx-who-b" data-wdx-who="${w}" aria-pressed="${who === w}" data-no-i18n>${w === 'jason' ? 'Jason' : 'Lucia'}</button>`;
  return `<div class="wdx-shell" data-wdx-shell>
    <div class="wdx-bar" data-wdx-region="bar">
      <div class="wdx-who" role="group" aria-label="Lucia or Jason">${b('lucia')}${b('jason')}</div>
      <div class="wdx-hist"><button type="button" class="btn small quiet" data-wdx-undo disabled>Undo</button><button type="button" class="btn small quiet" data-wdx-redo disabled>Redo</button></div>
    </div>
    <section class="wdx-looks" data-wdx-region="looks" aria-label="Looks"></section>
    <section class="wdx-stage" data-wdx-region="stage" aria-label="3D view"></section>
    <section class="wdx-browse" data-wdx-region="browse" aria-label="Browse"></section>
    <section class="wdx-wearing" data-wdx-region="wearing" aria-label="Wearing"></section>
    <div class="wdx-foot" data-wdx-region="footer"><p class="wdx-status">The new Wardrobe is being built. Its parts show up here as they’re finished.</p></div>
    <div class="wdx-overlay" data-wdx-region="overlay"></div>
    <p class="wdx-live vh" data-wdx-region="live" role="status" aria-live="polite"></p>
  </div>`;
}

function makeCtx(root, host, v, signal) {
  const T = typeof host.T === 'function' ? host.T : s => s;
  const ctx = {
    version: CONTRACT_VERSION, root, host, signal,
    // a text in the page's language, for text that isn't in the page (a canvas, a file name, a confirm); {0}, {1} filled
    t: (s, ...args) => String(T(s)).replace(/\{(\d+)\}/g, (m, i) => (args[i] ?? m)),
    esc: typeof host.esc === 'function' ? host.esc : s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`),
    // a stylesheet of ui/wardrobe/ (by file name), added once
    css(name) {
      if (!/^[a-z0-9-]+\.css$/.test(name) || typeof document === 'undefined') return;
      const href = new URL(name, import.meta.url).pathname + v;
      if (!document.querySelector(`link[data-wdx-css="${name}"]`)) document.head.insertAdjacentHTML('beforeend', `<link rel="stylesheet" href="${href}" data-wdx-css="${name}">`);
    },
    region: name => root.querySelector(`[data-wdx-region="${name}"]`),
    announce: text => { const el = ctx.region('live'); if (el) el.textContent = String(text || ''); },
    prefs: {
      get(k, d = null) { try { const p = JSON.parse(localStorage.getItem('sg-wdx-prefs') || '{}'); return k in p ? p[k] : d; } catch { return d; } },
      set(k, val) { try { const p = JSON.parse(localStorage.getItem('sg-wdx-prefs') || '{}'); p[k] = val; localStorage.setItem('sg-wdx-prefs', JSON.stringify(p)); } catch { /* storage off */ } },
    },
  };
  return ctx;
}

function syncBar(ctx) {
  const {store, root} = ctx, who = store.get().who;
  for (const b of root.querySelectorAll('[data-wdx-who]')) b.setAttribute('aria-pressed', String(b.dataset.wdxWho === who));
  const u = root.querySelector('[data-wdx-undo]'), r = root.querySelector('[data-wdx-redo]');
  if (u) u.disabled = !store.canUndo(who);
  if (r) r.disabled = !store.canRedo(who);
}

async function setWho(ctx, who) {
  if (!['lucia', 'jason'].includes(who)) return;
  ctx.store.set({who, selected: null, hover: null});
  ctx.bus.emit('char:change', {who});
  try { await ctx.data.load(who); await ctx.viewer.setCharacter(who); await ctx.viewer.dress(ctx.store.outfit(who).pieces); } catch (e) { ctx.bus.emit('error', {module: 'index', code: 'load', detail: String(e?.message || e)}); }
  ctx.browse.refresh();
}

// root: the element the page keeps for the editor; host: the page's bridge (CONTRACT.md, "Host bridge"). Answers the
// handle {ctx, update(), unmount()}.
export async function mount(root, host = {}) {
  if (current) unmount();
  const abort = new AbortController(), v = query();
  const who0 = typeof host.who === 'function' ? host.who() : 'lucia';
  root.classList.add('wdx');
  root.innerHTML = shellHtml(who0);
  const ctx = makeCtx(root, host, v, abort.signal);
  const me = current = {root, ctx, mods: {}, abort, offs: []};
  ctx.css('shell.css');
  const loaded = await Promise.all(MODULES.map(n => import(`./${n}.js${v}`)));
  if (current !== me) return {ctx, update() {}, unmount() {}};          // unmounted while loading
  MODULES.forEach((n, i) => {
    const m = loaded[i];
    if (n === 'store') ctx.store = m.create({bus: ctx.bus, initial: {who: who0, file: host.file?.() || '', quality: host.quality?.() || 'web'}});
    else ctx[n] = m.create(ctx);
    me.mods[n] = ctx[n];
  });
  ctx.store.restore();
  for (const [region, mod] of Object.entries(REGIONS)) if (mod !== 'index') ctx[mod].mount?.(ctx.region(region));
  me.offs.push(ctx.bus.on('outfit:change', () => syncBar(ctx)), ctx.bus.on('announce', d => ctx.announce(d?.text)),
    ctx.bus.on('toast', d => { if (d?.text) host.toast?.(d.text, d.kind || 'info'); }));
  const onClick = e => {
    const w = e.target.closest?.('[data-wdx-who]');
    if (w) { setWho(ctx, w.dataset.wdxWho).then(() => syncBar(ctx)); return; }
    if (e.target.closest?.('[data-wdx-undo]')) { ctx.builder.undo(); return; }
    if (e.target.closest?.('[data-wdx-redo]')) ctx.builder.redo();
  };
  // Ctrl+Z undoes, Ctrl+Shift+Z and Ctrl+Y redo, inside the editor and outside text boxes
  const onKey = e => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey || e.target.closest?.('input, textarea, select, [contenteditable]')) return;
    const k = e.key.toLowerCase();
    if (k === 'z' && !e.shiftKey) { e.preventDefault(); ctx.builder.undo(); }
    else if ((k === 'z' && e.shiftKey) || k === 'y') { e.preventDefault(); ctx.builder.redo(); }
  };
  root.addEventListener('click', onClick);
  root.addEventListener('keydown', onKey);
  me.offs.push(() => root.removeEventListener('click', onClick), () => root.removeEventListener('keydown', onKey));
  await setWho(ctx, who0);
  syncBar(ctx);
  return {ctx, update, unmount};
}

// the page drew again (another save, the language, the 3D list arrived): the modules hear host:update
export function update() {
  if (!current?.ctx.bus) return;
  const {ctx} = current, file = ctx.host.file?.() || '';
  if (file !== ctx.store.get().file) { ctx.store.set({file}); ctx.store.reset(); ctx.store.restore(); }
  ctx.bus.emit('host:update', {});
}

export function unmount() {
  const me = current;
  if (!me) return;
  current = null;
  me.abort.abort();
  for (const f of me.offs.splice(0)) { try { f(); } catch { /* gone already */ } }
  for (const n of [...MODULES].reverse()) { try { me.mods[n]?.dispose?.(); } catch (e) { try { console.error(`Wardrobe: ${n} did not close`, e); } catch { /* no console */ } } }
  me.root.innerHTML = '';
  me.root.classList.remove('wdx');
}
