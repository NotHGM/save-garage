// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// Save Garage in the browser: the save folder of the PC game (Tequila or VODKA; engine/vodka.py says how it is laid out).
//
// The player opens the folder; its saves are copied into the engine's memory (/PC), which lists, opens and writes them as
// it does on a computer. What a write made there, a new version beside the old one, then goes
//   - into the real folder, when it was opened with the File System Access API (Chrome, Edge and others, on a secure
//     page) and the player allowed changes: the new version's files, its manifest last (the game skips a version without
//     one, so a copy that stops halfway is never read as a save), each read back and compared. Nothing is ever deleted
//     or changed in place there;
//   - else into a zip the player unpacks over the folder. That is the case in Firefox and Safari, for a folder that was
//     dropped on the page, and for the launchers' own folder under %APPDATA%, which Chrome and Edge let no page open
//     that way (kBlockedPaths in Chromium's chrome_file_system_access_permission_context.cc: AppData, ProgramData,
//     Program Files, Windows), though they do let the player hand its files over to be read.
// Before a write the folder is looked at again, so saves the game made meanwhile are there, and the file "playing", which
// Tequila holds for itself alone while it runs, says whether the game is open. Whether VODKA runs, no page can tell: the
// page asks the player to close it.
(() => {
  'use strict';
  const SG = window.SG_WEB;
  if (!SG) return;
  const TITLE = '7952987A', SLOT = /~[0-9a-f]{16}$/i, VERSION = /^v[1-9][0-9]{0,17}$/;
  const MAX_FILES = 6000, MAX_BYTES = 384 * 1024 * 1024, LOOK = 4000;
  // the folder open here: {name, port, dir (handle, or null: read only), at (path parts from dir to `virtual`), virtual
  // (where the engine sees it), sign (what was there when it was last read)}
  let open = null, known = null;
  const fail = (code, detail) => Object.assign(new Error(code), {code, detail: detail || ''});
  const json = (body, status = 200) => new Response(JSON.stringify(body), {status, headers: {'Content-Type': 'application/json'}});
  const canWrite = () => typeof window.showDirectoryPicker === 'function' && window.isSecureContext;

  // ---------------------------------------------------------------- the handle, kept for the next visit
  const store = (mode, f) => new Promise((res, rej) => {
    const o = indexedDB.open('savegarage-folder', 1);
    o.onupgradeneeded = () => o.result.createObjectStore('folder');
    o.onerror = () => rej(o.error);
    o.onsuccess = () => {
      const t = o.result.transaction('folder', mode), q = f(t.objectStore('folder'));
      t.oncomplete = () => { res(q && q.result); o.result.close(); };
      t.onerror = t.onabort = () => { rej(t.error); o.result.close(); };
    };
  });
  const remember = h => store('readwrite', s => (h ? s.put(h, 'pc') : s.delete('pc'))).catch(() => { /* a private window: asked again next time */ });

  // ---------------------------------------------------------------- finding the saves in what was chosen
  // files: [{parts, get() -> File}] under the chosen folder (parts without its own name). What the engine needs of them:
  // 7952987A/saves and Tequila's 7952987A/profiles, wherever the chosen folder is (above it, it, or inside saves)
  function place(files, name) {
    const lower = x => x.toLowerCase(), T = lower(TITLE), all = [name, ...files.slice(0, LOOK).map(f => f.parts.join('/'))].join('\n');
    const port = /vodka|skuza/i.test(all) && !/tequila/i.test(all) ? 'vodka' : /tequila/i.test(all) || files.some(f => /^(playing|profiles\.txt)$/i.test(f.parts[f.parts.length - 1])) ? 'tequila' : 'vodka';
    const slotAt = f => f.parts.findIndex((p, i) => SLOT.test(p) && VERSION.test(f.parts[i + 1] || ''));
    let at = null, virtual = null;
    if (lower(name) === T) { at = []; virtual = [TITLE]; } else {
      // the folder with the most saves, should there be more than one
      const n = new Map();
      for (const f of files) { const i = f.parts.findIndex(p => lower(p) === T); if (i >= 0) { const k = f.parts.slice(0, i + 1).join('/'); n.set(k, (n.get(k) || 0) + (slotAt(f) > i ? 1 : 0.001)); } }
      const best = [...n].sort((a, b) => b[1] - a[1])[0];
      if (best) { at = best[0].split('/'); virtual = [TITLE]; } else {
        const f = files.find(x => slotAt(x) >= 0), d = f ? slotAt(f) : -1;
        if (d === 2) { at = []; virtual = [TITLE, 'saves']; } else if (d === 1) { at = []; virtual = [TITLE, 'saves', name]; }
      }
    }
    if (!at) throw fail('vodka_not_a_folder', name);
    const inside = f => at.every((p, i) => f.parts[i] === p) && (virtual.length > 1 || /^(saves|profiles)$/i.test(f.parts[at.length] || '') || /^(profiles\.txt|playing)$/i.test(f.parts[at.length] || '') && f.parts.length === at.length + 1);
    const picked = files.filter(inside).map(f => ({path: [...virtual, ...f.parts.slice(at.length)].join('/'), get: f.get}));
    return {at, virtual, port, files: picked};
  }

  // a chosen folder by its handle: only the way to 7952987A and what is in it (the folder may hold the whole game)
  async function list(dir) {
    const out = [];
    let seen = 0;
    const all = async (d, parts, depth) => {
      for await (const [n, h] of d.entries()) {
        if (out.length > MAX_FILES) throw fail('platform_too_big', out.length + ' files');
        if (h.kind === 'file') out.push({parts: [...parts, n], get: () => h.getFile()});
        else if (depth < 9) await all(h, [...parts, n], depth + 1);
      }
    };
    const look = async (d, parts) => {
      const next = [];
      for await (const [n, h] of d.entries()) {
        if (++seen > LOOK) return;
        if (h.kind === 'file') { if (/^(tequila|vodka)[-.]/i.test(n)) out.push({parts: [...parts, n], get: () => h.getFile()}); continue; }
        if (n.toUpperCase() === TITLE) { await all(h, [...parts, n], 0); continue; }
        next.push([h, [...parts, n]]);
      }
      if (parts.length < 4) for (const [h, p] of next) await look(h, p);
    };
    const inside = dir.name.toUpperCase() === TITLE || /^(saves|[0-9a-f]{16})$/i.test(dir.name);
    if (inside) await all(dir, [], 0); else await look(dir, []);
    return out;
  }

  const buffer = async f => { try { return await (await f.get()).arrayBuffer(); } catch (e) { if (/\/playing$/i.test(f.path)) return null; throw fail('web_folder_read', f.path + ': ' + (e.message || e)); } };
  const signOf = files => files.filter(f => VERSION.test(f.path.split('/').slice(-2)[0])).map(f => f.path).sort().join('\n');

  // into the engine: its answer is the folder's status, or the error that says what was wrong with the folder
  async function mount(files, name, dir) {
    const p = place(files, name);
    if (p.files.length > MAX_FILES) throw fail('platform_too_big', p.files.length + ' files');
    let bytes = 0, playing = false;
    const got = [];
    for (const f of p.files) {
      const b = await buffer(f);
      if (!b) { playing = true; continue; }     // held by the game (Tequila, on Windows)
      bytes += b.byteLength;
      if (bytes > MAX_BYTES) throw fail('platform_too_big', bytes + ' bytes');
      got.push([f.path, b]);
    }
    const folder = p.port === 'tequila' ? 'Tequila' : 'VODKA';
    await SG.send({type: 'pcRuns', on: playing});
    const r = await SG.send({type: 'pcOpen', name: folder, files: got, dirs: [TITLE + '/saves']}, got.map(x => x[1]));
    if (r.error) throw fail('internal', r.error);
    open = {name, port: p.port, dir: dir || null, at: p.at, virtual: p.virtual, sign: signOf(p.files)};
    SG.folder = {name, port: p.port, write: !!dir};
    return new Response(r.body, {status: r.status, headers: r.headers});
  }

  // ---------------------------------------------------------------- choosing it
  // read only: the folder's files handed over by the browser's own upload window
  const byInput = () => new Promise((res, rej) => {
    const i = document.createElement('input');
    i.type = 'file'; i.webkitdirectory = true; i.hidden = true;
    i.addEventListener('change', () => { i.remove(); res([...i.files]); });
    i.addEventListener('cancel', () => { i.remove(); rej(fail('cancelled')); });
    document.body.append(i); i.click();
  });
  const fromInput = files => {
    const name = (files[0]?.webkitRelativePath || '').split('/')[0];
    if (!name) throw fail('vodka_not_a_folder', 'empty');
    return mount(files.map(f => ({parts: f.webkitRelativePath.split('/').slice(1), get: async () => f})), name, null);
  };
  async function pick(readOnly) {
    if (!canWrite() || readOnly) return fromInput(await byInput());
    let dir;
    try { dir = await window.showDirectoryPicker({id: 'pcgame', mode: 'readwrite'}); } catch (e) {
      if (e.name === 'AbortError') throw fail('cancelled');
      throw fail(e.name === 'NotAllowedError' ? 'web_folder_denied' : 'web_folder_read', e.message);
    }
    return byHandle(dir);
  }
  async function byHandle(dir) {
    const r = await mount(await list(dir), dir.name, dir);
    if (r.ok) { known = dir; remember(dir); }
    return r;
  }
  // a folder dropped on the page: every browser can read it. entry: FileSystemDirectoryEntry
  async function filesOfEntry(entry) {
    const out = [];
    const file = e => new Promise((a, b) => e.file(a, b));
    const walk = async (e, parts) => {
      if (out.length > 20000) return;
      if (e.isFile) { out.push({parts, get: () => file(e)}); return; }
      const rd = e.createReader();
      for (;;) {
        const some = await new Promise((a, b) => rd.readEntries(a, b));
        if (!some.length) break;
        for (const x of some) await walk(x, [...parts, x.name]);
      }
    };
    await walk(entry, []);
    return out;
  }
  // is this the PC game's folder? Then it is opened here (true); else app.js opens what is in it as saves
  async function dropped(entry) {
    const files = await filesOfEntry(entry);
    try { place(files, entry.name); } catch { return {files}; }
    return {response: await mount(files, entry.name, null)};
  }

  // the folder of the last visit: opened by itself while the browser still allows it, else by a press (again())
  async function again(ask) {
    if (!canWrite()) return false;
    if (!known) { try { known = await store('readonly', s => s.get('pc')); } catch { return false; } }
    if (!known) return false;
    SG.lastFolder = known.name;
    try {
      const how = {mode: 'readwrite'};
      let p = await known.queryPermission(how);
      if (p !== 'granted' && ask) p = await known.requestPermission(how);
      if (p !== 'granted') return false;
      return (await byHandle(known)).ok;
    } catch (e) { SG.notes.push('folder: ' + (e.message || e)); if (ask) throw fail('web_folder_read', e.message); return false; }
  }

  // ---------------------------------------------------------------- before and after the engine
  // what the game did meanwhile: a changed folder is read again
  async function refresh() {
    if (!open || !open.dir) return;
    const files = await list(open.dir), p = place(files, open.name);
    if (signOf(p.files) !== open.sign) { await mount(files, open.name, open.dir); return; }
    await SG.send({type: 'pcRuns', on: await playing()});
  }
  async function playing() {
    if (!open || !open.dir || open.virtual.length > 1) return false;
    let f;
    try { f = await (await sub(open.dir, open.at)).getFileHandle('playing'); } catch { return false; }
    try { await (await f.getFile()).arrayBuffer(); return false; } catch { return true; }
  }
  const sub = async (dir, parts, create) => { let d = dir; for (const p of parts) d = await d.getDirectoryHandle(p, {create: !!create}); return d; };
  const same = (a, b) => { const x = new Uint8Array(a), y = new Uint8Array(b); if (x.length !== y.length) return false; for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return false; return true; };
  const real = path => [...open.at, ...path.split('/').slice(open.virtual.length)];

  // the engine's new version into the real folder: {how: 'folder'} once every file reads back as it should be
  async function bring() {
    const {files, error} = await SG.send({type: 'pcNew'});
    if (error) throw fail('internal', error);
    if (!files.length) return {how: open && open.dir ? 'folder' : 'zip', none: true};
    if (!open.dir) return zip(files);
    const names = files.map(f => f[0]);
    try {
      if (await open.dir.requestPermission({mode: 'readwrite'}) !== 'granted') throw fail('web_folder_denied');
      const seen = new Set();
      for (const [path, data] of files) {
        const parts = real(path), dirs = parts.slice(0, -1), key = dirs.join('/');
        if (!seen.has(key)) {
          // a version of that number the game made in this very moment is never written into
          const up = await sub(open.dir, dirs.slice(0, -1), true);
          let there = true;
          try { await up.getDirectoryHandle(dirs[dirs.length - 1]); } catch { there = false; }
          if (there) throw fail('web_folder_changed', key);
          seen.add(key);
        }
        const h = await (await sub(open.dir, dirs, true)).getFileHandle(parts[parts.length - 1], {create: true});
        const w = await h.createWritable();
        await w.write(data);
        await w.close();
        if (!same(await (await h.getFile()).arrayBuffer(), data)) throw fail('web_folder_write', path + ' does not read back as written');
      }
    } catch (e) {
      await SG.send({type: 'pcDrop', paths: names});
      open.sign = '';                           // read again before the next try
      if (e.code) throw e;
      throw fail(e.name === 'NotAllowedError' || e.name === 'SecurityError' ? 'web_folder_denied' : e.name === 'QuotaExceededError' ? 'vodka_disk_full' : 'web_folder_write', (e.name || '') + ': ' + (e.message || e));
    }
    open.sign = [...open.sign.split('\n'), ...names].filter(Boolean).sort().join('\n');
    return {how: 'folder'};
  }
  const README = `Save Garage: your edited save, for the PC game's folder

1. Close the game.
2. Open the folder that holds the folder ${TITLE}. That is the data folder of the launcher.
3. Copy the folder ${TITLE} from this zip there. Windows asks nothing, or says the folders are merged: that is right.
   Nothing of yours is replaced. The save goes in as a new version beside the old one.
4. Start the game and load the save.

To go back to the old save, delete the new folder this zip added (the highest number, v...).
`;
  async function zip(files) {
    const slot = (files.map(f => f[0].split('/')).map(p => p.find(x => SLOT.test(x))).find(Boolean) || 'save').split('~')[0];
    const r = await SG.send({type: 'pcZip', files, readme: README}, files.map(f => f[1]));
    if (r.error) throw fail('internal', r.error);
    last = {blob: new Blob([r.body], {type: 'application/zip'}), name: `Save Garage ${slot} for ${open.port === 'tequila' ? 'Tequila' : 'VODKA'}.zip`};
    SG.save(last.blob, last.name);
    return {how: 'zip', file: last.name};
  }
  let last = null;

  // what shim.js asks for every /api/vodka/ request; go(): the engine's own answer to it
  async function answer(method, path, text, headers, go) {
    const what = path.split('/').pop();
    try {
      if (what === 'browse') return await pick(/"read"\s*:\s*true/.test(text));
      if (what === 'folder' && !/"forget"/.test(text)) return json({error: 'vodka_not_a_folder'}, 409);
      if (what === 'folder') { open = null; known = null; SG.folder = null; SG.lastFolder = null; await remember(null); return go(); }
      if (what === 'status' && !open) await again(false);
      if (what === 'running' && open && open.dir) await SG.send({type: 'pcRuns', on: await playing()});
      const writes = ['write', 'undo', 'rename'].includes(what);
      if (writes && !open) return json({error: 'web_folder_gone'}, 409);
      if (open && (writes || what === 'open' || what === 'status')) await refresh();
      const r = await go();
      if (!writes || !r.ok) return r;
      const out = await r.json(), how = await bring();
      return json({...out, web: how.how, webFile: how.file});
    } catch (e) {
      if (e.code === 'cancelled') return json({error: 'web_cancelled'}, 409);
      return json({error: e.code || 'internal', detail: e.detail || String(e.message || e)}, 409);
    }
  }
  SG.pc = {answer, dropped, again, canWrite, saveAgain: () => last && SG.save(last.blob, last.name), isOpen: () => !!open};
})();
