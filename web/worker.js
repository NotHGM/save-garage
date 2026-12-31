// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// Save Garage in the browser: the engine in a Web Worker (web/shim.js starts it, web/sgweb.py is its Python side).
// Loads Pyodide from this site, unpacks the engine into memory, and answers each request the page sends with the
// engine's own answer, one at a time and in the order they came (Python here has one thread).
//
// The data folder (/sg/data: opened files, drafts, saved outfits) is kept in this browser's IndexedDB, so a reload finds it
// again. One tab at a time: copying the folder back removes what the other tab put there, so the second tab works
// without it and the page says so.
//
// To the page: progress, ready, failed (it never started), reply, kept (is the folder being kept?), log.
'use strict';
const HERE = self.location.href;
const DATA = '/sg/data';
const SAVE_AFTER = 700;                 // ms after a request that may have written something
let M = null;                           // engine.json: what to load, with sizes (lib/edit.mjs in the site's repo)
let py = null, sgweb = null, kept = false, dirty = false, saving = null, timer = 0;
const queue = [];
let busy = false;

const post = (m, move) => self.postMessage(m, move || []);
const text = e => String((e && e.message) || e).slice(-1500);
const at = p => new URL(p, new URL('engine.json', HERE)).href;
self.addEventListener('securitypolicyviolation', e => post({type: 'log', text: 'csp ' + e.violatedDirective + ' ' + e.blockedURI}));
self.addEventListener('unhandledrejection', e => post({type: 'log', text: 'rejected ' + text(e.reason)}));

// ---------------------------------------------------------------- loading, with one bar for all of it
const nap = ms => new Promise(r => setTimeout(r, ms));
let total = 1, got = 0;
async function bytes(url, size, tries = 4) {
  for (let n = 1; ; n++) {
    let mine = 0;
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error(url.split('/').pop() + ': HTTP ' + r.status);
      const parts = [];
      if (r.body && r.body.getReader) {
        const rd = r.body.getReader();
        for (;;) {
          const {done, value} = await rd.read();
          if (done) break;
          parts.push(value); mine += value.length; got += value.length;
          post({type: 'progress', stage: 'load', part: Math.min(1, got / total)});
        }
      } else { const b = new Uint8Array(await r.arrayBuffer()); parts.push(b); mine = b.length; got += mine; }
      if (size && mine !== size) throw new Error(url.split('/').pop() + ': ' + mine + ' of ' + size + ' bytes');
      const out = new Uint8Array(mine);
      let o = 0;
      for (const p of parts) { out.set(p, o); o += p.length; }
      return out;
    } catch (e) {
      got -= mine;
      if (n >= tries) throw Object.assign(new Error('net: ' + text(e)), {net: true});
      await nap(500 * n * n);
    }
  }
}

// a table of the engine that a first visit doesn't load: Python wants it now and can't wait, so the request blocks this
// worker (never the page)
function bytesNow(entry, name) {
  let why = '';
  for (let n = 1; n <= 4; n++) {
    try {
      const x = new XMLHttpRequest();
      x.open('GET', at(entry.url), false);
      x.responseType = 'arraybuffer';
      x.send();
      if (x.status === 200 && (!entry.size || x.response.byteLength === entry.size)) return new Uint8Array(x.response);
      why = 'HTTP ' + x.status;
    } catch (e) { why = text(e); }
  }
  throw new Error('could not load ' + name + ': ' + why);
}

async function boot() {
  const r = await fetch(at('engine.json'), {cache: 'no-cache'});
  if (!r.ok) throw Object.assign(new Error('engine.json: HTTP ' + r.status), {net: true});
  M = await r.json();
  const P = M.pyodide;                  // {base, files: {name: size}}
  total = M.core.size + Object.values(P.files).reduce((a, b) => a + b, 0);
  const files = {};
  const core = bytes(at(M.core.url), M.core.size);
  await Promise.all(Object.entries(P.files).map(async ([n, size]) => { files[at(P.base + n)] = await bytes(at(P.base + n), size); }));
  const zip = await core;
  post({type: 'progress', stage: 'start'});
  // Pyodide asks for the same files by itself: it gets the ones that are here
  const real = self.fetch.bind(self);
  const TYPE = {wasm: 'application/wasm', json: 'application/json'};
  self.fetch = (u, o) => {
    const b = files[new URL(typeof u === 'string' ? u : u.url || String(u), HERE).href];
    return b ? Promise.resolve(new Response(b, {headers: {'Content-Type': TYPE[String(u).split('.').pop()] || 'application/octet-stream'}})) : real(u, o);
  };
  importScripts(at(P.base + 'pyodide.js'));
  py = await self.loadPyodide({indexURL: at(P.base), stdout: () => {}, stderr: s => post({type: 'log', text: '[py] ' + s})});
  self.fetch = real;
  py.unpackArchive(zip, 'zip', {extractDir: '/sg'});
  await keep();
  py.registerJsModule('sgjs', {
    pack: name => bytesNow(M.lazy[name] || M.wheels[name], name),
    file: name => bytesNow(M.files[name], name),
    drawing: name => bytesNow({url: M.drawings + name}, name),
  });
  py.globals.set('_lazy', Object.keys(M.lazy).join(' '));
  py.globals.set('_files', Object.keys(M.files).join(' '));
  py.globals.set('_wheels', Object.keys(M.wheels).join(' '));
  py.runPython(`
import sys
sys.path.insert(0, '/sg')
import sgjs, sgweb
sgweb.start(lazy=_lazy.split(), fetch=lambda n: sgjs.pack(n).to_bytes(), files=_files.split(), fetch_file=lambda n: sgjs.file(n).to_bytes(),
            wheels={'cryptography': _wheels.split()}, drawings=lambda n: sgjs.drawing(n).to_bytes())
`);
  sgweb = py.pyimport('sgweb');
  let back = false;
  if (kept) { post({type: 'progress', stage: 'resume'}); back = sgweb.resume(); }
  const state = sgweb.answer('GET', '/api/state').toJs({create_proxies: false})[2].slice().buffer;
  post({type: 'ready', kept, back, state, heap: heap()}, [state]);
}

const heap = () => { try { return py._module.HEAP8.buffer.byteLength; } catch { return 0; } };

// ---------------------------------------------------------------- the data folder, kept in this browser
// Only with the lock (Web Locks): see the top. A page without a secure address has no locks and is only ever a test.
async function mine() {
  if (!self.indexedDB) return false;
  if (!navigator.locks) return true;
  return new Promise(res => {
    navigator.locks.request('savegarage-edit-data', {ifAvailable: true}, lock => { res(!!lock); return lock ? new Promise(() => {}) : null; }).catch(() => res(false));
  });
}
const sync = into => new Promise((res, rej) => py.FS.syncfs(into, e => (e ? rej(e) : res())));
async function keep() {
  py.FS.mkdirTree(DATA);
  if (!await mine()) return;
  try {
    py.FS.mount(py.FS.filesystems.IDBFS, {}, DATA);
    await sync(true);
    kept = true;
  } catch (e) {                         // private windows, a full disk: everything works, a reload starts empty
    post({type: 'log', text: 'not kept: ' + text(e)});
    try { py.FS.unmount(DATA); } catch { /* it never got there */ }
  }
}
function saveSoon() {
  if (!kept) return;
  dirty = true;
  if (!timer) timer = setTimeout(() => { timer = 0; save(); }, SAVE_AFTER);
}
async function save() {
  if (!kept || !dirty) return saving;
  if (saving) { await saving; return save(); }
  dirty = false;
  saving = sync(false).then(() => post({type: 'kept', ok: true}), e => post({type: 'kept', ok: false, why: text(e)})).then(() => { saving = null; });
  return saving;
}

// ---------------------------------------------------------------- requests
const CALLS = {
  async request(m) {
    const r = sgweb.handle(m.method, m.url, JSON.stringify(m.headers || {}), m.body ? new Uint8Array(m.body) : null);
    const [status, headers, payload, state] = r.toJs({create_proxies: false});
    r.destroy();
    if (m.method === 'POST') saveSoon();
    const body = payload.slice().buffer, st = state ? state.slice().buffer : null;
    return [{status, headers, body, state: st}, st ? [body, st] : [body]];
  },
  async pcOpen(m) {
    const r = sgweb.pc_open(m.name, m.files.map(([p, b]) => [p, new Uint8Array(b)]), m.dirs || []);
    const [status, headers, payload] = r.toJs({create_proxies: false});
    return [{status, headers, body: payload.slice().buffer}];
  },
  async pcNew() {
    const files = sgweb.pc_new().toJs({create_proxies: false}).map(([p, b]) => [p, b.slice().buffer]);
    return [{files}, files.map(f => f[1])];
  },
  async pcDrop(m) { sgweb.pc_drop(m.paths); return [{}]; },
  async pcZip(m) { const b = sgweb.pc_zip(m.files.map(([p, x]) => [p, new Uint8Array(x)]), m.readme).toJs().slice().buffer; return [{body: b}, [b]]; },
  async pcRuns(m) { sgweb.pc_runs(!!m.on); return [{}]; },
  async flush() { await save(); return [{kept}]; },
};
async function pump() {
  if (busy || !sgweb) return;
  busy = true;
  while (queue.length) {
    const m = queue.shift(), t = performance.now();
    try {
      const [out, move] = await CALLS[m.type](m);
      post({type: 'reply', id: m.id, ms: Math.round(performance.now() - t), ...out}, move);
    } catch (e) {
      // out of memory or a crash inside Python ends the engine for good; a plain error is this request's own
      post({type: 'reply', id: m.id, error: text(e), dead: !!(e && (e.pyodide_fatal_error || e instanceof WebAssembly.RuntimeError || e instanceof RangeError))});
    }
  }
  busy = false;
}
self.onmessage = e => {
  if (e.data.type === 'save') { save(); return; }
  queue.push(e.data);
  pump();
};
boot().then(pump).catch(e => post({type: 'failed', net: !!(e && e.net), error: text(e)}));
