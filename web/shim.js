// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// Save Garage in the browser, the page's side. Loaded before app.js: every /api/* request the page makes goes to the
// engine in a Web Worker (web/worker.js) instead of over the network, and comes back as the engine's own answer. app.js
// reads window.SG_WEB to leave out what a web page can't do (webMode there); a request for such a thing that comes all
// the same is answered here, web_unsupported, and never reaches the engine.
(() => {
  'use strict';
  const realFetch = window.fetch.bind(window), here = document.currentScript.src;
  const SG = window.SG_WEB = {ready: false, failed: null, kept: true, back: false, log: [], patches: [], notes: []};
  const waiting = new Map(), wanted = new Map();
  let worker = null, next = 1, last = null, starting = [];

  // ---------------------------------------------------------------- the cover: what is happening until the engine answers
  const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text) x.textContent = text; return x; };
  const cover = el('div', 'sgweb-cover'), box = el('div', 'sgweb-box'), bar = el('progress', 'sgweb-bar'), say = el('p', 'sgweb-text', 'Loading Save Garage…');
  cover.setAttribute('role', 'status');
  bar.max = 100; bar.setAttribute('aria-label', 'Loading Save Garage…');
  box.append(el('strong', 'sgweb-h', 'Save Garage'), say, bar, el('p', 'sgweb-sub', 'Runs in your browser, on this device. Your save is never uploaded.'));
  cover.append(box);
  const slow = setTimeout(() => { if (!SG.ready && !SG.failed) box.append(el('p', 'sgweb-sub', 'The first visit takes longest. After that your browser keeps most of it.')); }, 9000);
  const onPage = f => document.body ? f() : document.addEventListener('DOMContentLoaded', f, {once: true});
  onPage(() => { if (!SG.ready) { document.body.append(cover); document.documentElement.classList.add('sgweb-loading'); } });
  const uncover = () => { clearTimeout(slow); cover.remove(); document.documentElement.classList.remove('sgweb-loading'); };

  // the engine never started, or stopped for good: what happened, and Start again (a reload; saved edits are kept)
  function broken(kind, detail) {
    if (SG.failed) return;
    SG.failed = kind; SG.detail = detail;
    clearTimeout(slow);
    const why = {
      net: ['A part of Save Garage didn’t load.', 'Check your internet connection, then start again.'],
      old: ['This browser can’t run Save Garage.', 'Update your browser, or use a recent Chrome, Edge, Firefox or Safari. You can also use the Save Garage app on a computer.'],
      memory: ['Your browser ran out of memory.', 'Close other tabs, then start again. The edits you saved are still here.'],
      stopped: ['Save Garage stopped.', 'Start again to carry on. The edits you saved are still here.'],
    }[kind];
    if (!SG.kept && /^(memory|stopped)$/.test(kind)) why[1] = 'This tab can’t keep your edits after a reload.';
    box.replaceChildren(el('strong', 'sgweb-h', why[0]), el('p', 'sgweb-text', why[1]));
    const again = el('button', 'btn primary', 'Start again'), app = el('a', 'btn quiet', 'Get the Save Garage app'), acts = el('div', 'sgweb-acts');
    again.type = 'button'; app.href = '/download';
    again.addEventListener('click', () => location.reload());
    acts.append(again, app);
    const more = el('details', 'sgweb-more'), pre = el('pre', '', detail || kind);
    pre.setAttribute('data-no-i18n', '');
    more.append(el('summary', '', 'Show details'), pre);
    box.append(acts, more);
    cover.setAttribute('role', 'alertdialog');
    onPage(() => { document.body.append(cover); document.documentElement.classList.add('sgweb-loading'); again.focus(); });
    for (const w of waiting.values()) w.fail(new TypeError('the engine stopped'));
    waiting.clear();
    for (const s of starting) s.fail(new TypeError('the engine did not start'));
    starting = [];
  }
  const oldBrowser = t => /WebAssembly\.(compile|instantiate|Module)|CompileError|import\(\)|dynamic import|SyntaxError|Unexpected token/i.test(t);

  // ---------------------------------------------------------------- the worker
  function start() {
    try { worker = new Worker(new URL('worker.js' + new URL(here).search, here)); } catch (e) { broken('old', String(e)); return; }
    worker.onerror = e => { if (!SG.ready) broken('old', (e.message || 'the worker did not start') + (e.filename ? ' (' + e.filename.split('/').pop() + ':' + e.lineno + ')' : '')); else SG.notes.push('worker: ' + e.message); };
    worker.onmessage = e => {
      const m = e.data;
      if (m.type === 'reply') { const w = waiting.get(m.id); waiting.delete(m.id); if (w) w.done(m); return; }
      if (m.type === 'progress') {
        if (m.stage === 'load') { bar.value = Math.round(m.part * 90); return; }
        bar.value = m.stage === 'resume' ? 98 : 94;
        say.textContent = m.stage === 'resume' ? 'Looking for your last save…' : 'Starting…';
        return;
      }
      if (m.type === 'ready') {
        Object.assign(SG, {ready: true, kept: m.kept, back: m.back, startMs: Math.round(performance.now())});
        last = m.state;
        uncover();
        for (const s of starting) s.done();
        starting = [];
        return;
      }
      if (m.type === 'kept') { SG.saved = m.ok; if (!m.ok) { SG.kept = false; SG.notes.push('not kept: ' + m.why); window.dispatchEvent(new Event('sgweb-kept')); } return; }
      if (m.type === 'log') { SG.notes.push(m.text); if (SG.notes.length > 200) SG.notes.shift(); console.warn('[engine]', m.text); return; }
      if (m.type === 'failed') broken(m.net ? 'net' : oldBrowser(m.error) ? 'old' : /memory/i.test(m.error) ? 'memory' : 'stopped', m.error);
    };
  }
  const ready = () => SG.ready ? Promise.resolve() : SG.failed ? Promise.reject(new TypeError('the engine did not start')) : new Promise((done, fail) => starting.push({done, fail}));
  const send = async (m, move = []) => {
    await ready();
    if (SG.failed) throw new TypeError('the engine stopped');
    const id = next++;
    const r = await new Promise((done, fail) => { waiting.set(id, {done, fail}); worker.postMessage({...m, id}, move); });
    if (r.dead) { broken(/memory|allocat/i.test(r.error) ? 'memory' : 'stopped', r.error); throw new TypeError('the engine stopped'); }
    if (r.state) last = r.state;
    return r;
  };
  SG.send = send;
  // a tab that is being closed or put aside: what isn't in this browser's storage yet goes there now
  document.addEventListener('visibilitychange', () => { if (document.hidden && worker && SG.ready) worker.postMessage({type: 'save'}); });
  window.addEventListener('pagehide', () => { if (worker && SG.ready) worker.postMessage({type: 'save'}); });

  const json = (body, status = 200) => new Response(JSON.stringify(body), {status, headers: {'Content-Type': 'application/json'}});
  const stateNow = () => new Response(last.slice(0), {status: 200, headers: {'Content-Type': 'application/json'}});
  const asResponse = r => new Response(r.status === 204 ? null : r.body, {status: r.status, headers: r.headers});
  async function engine(method, url, headers = {}, body = null) {
    const r = await send({type: 'request', method, url, headers, body}, body ? [body] : []);
    SG.log.push([method, url.split('?')[0], r.error ? 500 : r.status, r.ms]);
    if (SG.log.length > 500) SG.log.shift();
    return r.error ? json({error: 'internal', detail: r.error.slice(-600)}, 500) : asResponse(r);
  }
  SG.engine = engine;

  // ---------------------------------------------------------------- what a web page can't do
  // a PS5 on the home network, GarlicSaves and everything that signs in or sends, the Xbox app's own login (Windows only),
  // updates, the firewall, folders of the computer. app.js doesn't offer them here; this is the second lock.
  const NO_WEB = /^\/api\/(discover|console|pair|download|upload|retry-decrypt|choose-account|decrypt-slot|pending-decrypt|signin|signout|update|network|local-enc|firewall|xbox-cloud|quit|local-open-folder|worker|pool|line|queue|velocity|reachout|freshrevision|garlic|local-garlic-backups|cloud-fix|cloud-check|key-check|open-history|open-backup-slot|recover-slot|send-prep|send-tool|backup\/settings|webedit)(\/|$)/;

  // the Xbox key file: from its published address, straight into this browser, then to the engine as the file a player
  // would pick (it checks what it is, as in the app)
  async function xboxKeys() {
    const st = await (await engine('GET', '/api/xbox/status')).json();
    let r;
    try { r = await realFetch(st.keysSource, {cache: 'no-store', referrerPolicy: 'no-referrer', credentials: 'omit'}); } catch (e) { return json({error: 'xbox_keys_download', detail: String(e)}, 409); }
    if (!r.ok) return json({error: 'xbox_keys_download', detail: 'HTTP ' + r.status}, 409);
    return engine('POST', '/api/xbox/keys', {'Content-Type': 'application/octet-stream'}, await r.arrayBuffer());
  }
  // pictures the player added for outfits live in the engine's memory: as addresses of this page
  const art = new Map();
  async function outfitArt(res) {
    const got = await res.json();
    const walk = async v => {
      if (typeof v === 'string' && v.startsWith('/api/outfit-art/')) {
        if (!art.has(v)) { const r = await engine('GET', v); art.set(v, r.ok ? URL.createObjectURL(await r.blob()) : ''); }
        return art.get(v);
      }
      if (Array.isArray(v)) return Promise.all(v.map(walk));
      if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) o[k] = await walk(v[k]); return o; }
      return v;
    };
    return json(await walk(got), res.status);
  }
  const models = () => {
    const root = new URL('/', location.href).origin;
    return {feature: 'models3d', six: {on: false, origin: 'https://six.mics.dev', pageItem: 'https://six.mics.dev/clothes?item=', garments: {}, vehicles: {}},
      assets: {base: root + '/assets3d/'}, source: 'Save Garage 3D models on savegarage.dev'};
  };

  async function bodyOf(init, input) {
    const b = init.body;
    if (b == null) return input instanceof Request && input.method !== 'GET' ? input.arrayBuffer() : null;
    if (typeof b === 'string') return new TextEncoder().encode(b).buffer;
    if (b instanceof Blob) return b.arrayBuffer();
    if (b instanceof ArrayBuffer) return b.slice(0);
    if (ArrayBuffer.isView(b)) return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
    return new Response(b).arrayBuffer();
  }
  window.fetch = async (input, init = {}) => {
    const url = new URL(typeof input === 'string' ? input : input.url || String(input), location.href), path = url.pathname;
    if (url.hostname === 'discord.com' && path.includes('/invites/')) return json({code: 'savegarage'});
    if (url.origin !== location.origin || !path.startsWith('/api/')) return realFetch(input, init);
    const method = String(init.method || (input instanceof Request ? input.method : '') || 'GET').toUpperCase();
    if (NO_WEB.test(path)) { SG.log.push(['-', path, 'web_unsupported', 0]); return json({error: 'web_unsupported', detail: path}, 409); }
    if (path === '/api/models3d') return json(models());
    if (method === 'GET' && path === '/api/state') {
      await ready();
      // busy: the state as the last request left it, so the page never waits behind a long one
      return waiting.size ? stateNow() : engine('GET', '/api/state');
    }
    const headers = {};
    new Headers(init.headers || (input instanceof Request ? input.headers : {})).forEach((v, k) => { headers[k] = v; });
    const text = typeof init.body === 'string' ? init.body : '';
    if (path === '/api/xbox/keys' && /"fetch"\s*:\s*true/.test(text)) return xboxKeys();
    if (path === '/api/patch' && text && SG.keepPatches) SG.patches.push(JSON.parse(text));
    if (path.startsWith('/api/vodka/') && SG.pc) return SG.pc.answer(method, path, text, headers, () => engine(method, path + url.search, headers, text ? new TextEncoder().encode(text).buffer : null));
    // the same question asked twice while the first is waiting (two parts of the page at once) is one question
    const target = path + url.search;
    if (method === 'GET') {
      if (!wanted.has(target)) wanted.set(target, engine(method, target, headers).finally(() => wanted.delete(target)));
      const r = (await wanted.get(target)).clone();
      return path === '/api/outfit-art' ? outfitArt(r) : r;
    }
    const r = await engine(method, target, headers, await bodyOf(init, input));
    return path.startsWith('/api/outfit-art') && r.ok && (r.headers.get('Content-Type') || '').includes('json') ? outfitArt(r) : r;
  };

  // a link to a file of the engine's (Download): the file comes from the worker, then the browser saves it
  SG.save = (blob, name) => {
    const a = document.createElement('a'), url = URL.createObjectURL(blob);
    a.href = url; a.download = name;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  };
  const engineLink = a => a && a.href && a.origin === location.origin && a.pathname.startsWith('/api/');
  async function fileOf(a) {
    const r = await engine('GET', a.pathname + a.search);
    if (!r.ok) { console.warn('[engine]', a.pathname, r.status); return; }
    const said = /filename="?([^";]+)"?/.exec(r.headers.get('Content-Disposition') || '');
    SG.save(await r.blob(), a.getAttribute('download') || (said && said[1]) || 'save');
  }
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () { if (engineLink(this)) fileOf(this); else click.call(this); };
  window.addEventListener('click', e => {
    const a = e.target.closest?.('a[href]');
    if (engineLink(a)) { e.preventDefault(); fileOf(a); }
  }, true);

  if (!window.SG_WEB_OLD) start();               // check.js has said it already
})();
