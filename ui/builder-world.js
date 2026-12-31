// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's real world: the game's own ground, buildings, streets, trees and street furniture round the camera, from
// hosted tiles of 128 m (builder-world-plan.js says which, builder-world-gpu.js keeps their pictures, builder-world-look.js
// draws them). A tile shows its middle tier first and swaps to the near one when that is complete, so nothing overlaps or
// blinks; where a tile shows, the page's old ground is left out (mask). Files come a few at a time, nearest first, are
// unpacked a few milliseconds a frame, and requests nobody needs any more are called off.
//
// createWorld(o) with o {renderer, scene, camera, origin [ox, oy], base, level, request(), mask(tiles or null), log} is a promise of
// null (nothing hosted) or {update(target, moved), frame(), hit(ray), down(x, y, from), covers(x, y), stats(), setOn(v), on, dispose()}.
// Positions are the page's scene: x east, y up, z south, round the map's own middle.

import * as THREE from 'three';
import {CELL, LEVELS, tileKey, readManifest, tighter, wantedTiles, wantedBlocks, evict, groundSize, pictureSide, spareOf, matters, readBin, rayTriangles} from './builder-world-plan.js';
import {createPools} from './builder-world-gpu.js';
import {TAB, uniforms, materials, plantMaterial, grassMaterial, sky, water, bedMaterial} from './builder-world-look.js';

const TIERS = ['low', 'mid', 'near'], DIRS = {low: 'l/', mid: 'm/', near: 'n/'}, SHARP = {near: [20, 100], thing: [25, 70], mid: [150, 300], low: [0, 0], plants: [190, 460]};
const SOLID = 0, CUT = 1, GROUND = 4, FAR = 5, BED = 1536;

async function getFile(url, signal) {
  const r = await fetch(url, {signal, credentials: 'omit', mode: 'cors'});
  if (!r.ok) throw Object.assign(new Error('HTTP ' + r.status), {gone: r.status === 404});
  return r;
}
const getBin = async (url, signal) => new Response((await getFile(url, signal)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();

export async function loadManifest(base) {                 // null when this host has no real world
  if (typeof DecompressionStream === 'undefined' || typeof createImageBitmap === 'undefined') return null;
  try { return readManifest(await (await fetch(base + 'map/world/manifest.json', {credentials: 'omit', mode: 'cors', cache: 'no-cache'})).json()); } catch { return null; }
}

export async function createWorld(o) {
  const M = o.manifest || await loadManifest(o.base);
  if (!M) return null;
  const L = LEVELS[o.level] || LEVELS.medium, {renderer, scene, camera, origin: [ox, oy]} = o, root = o.base + 'map/world/', rev = '?r=' + M.rev, log = o.log || (() => {});
  const entries = new Map(), tiles = new Map(), things = new Map();        // pictures by file, tiles by key, shared things by hash
  const grains = [];
  let gone = false, on = true, cam = {x: 0, y: 0, h: 0, tx: 0, ty: 0}, clock = 0;

  // ---- pictures and materials
  const pools = createPools(renderer, L.memory * 0.5, {spare: (P, e) => spareOf(P.held, P.side, e.order)});
  // is there a place for a picture of this size? Asked before it is fetched, looked up once a round
  let roomAt = -1, rooms = [];
  function fits(size, alpha, order, exact) {                // exact: a sharper one of a picture that is there already
    if (roomAt !== pass) { roomAt = pass; rooms = pools.pools.map(P => { let worst = 0, loose = 0; for (const e of P.held) if (!e.pinned) { if (e.uses <= 0 || e.want && e.want < P.side && P.side > 128) loose++; else if (e.order > worst) worst = e.order; } return {P, loose, worst}; }); }
    return rooms.some(({P, loose, worst}) => P.alpha === (alpha ? 1 : 0) && (exact ? P.side === size : P.side <= Math.max(128, size)) && (P.free.length || loose || worst > matters(order)));
  }
  // the same for a picture that is there already in another size: as sharp as there is a place for
  function sharper(e) {
    if (e.has > e.want) return fits(e.want, e.alpha, e.order, true) ? e.want : 0;
    for (let s = e.want; s > Math.max(128, e.has); s /= 2) if (fits(s, e.alpha, e.order, true)) return s;
    return 0;
  }
  // the size to fetch: the one wanted, or a bigger one where only the pool of bigger ones has places left; 0: no room now
  function sizeFor(e) {
    if (e.pinned || fits(e.want, e.alpha, e.order)) return e.want;
    const P = !e.ground && pools.pools.filter(p => p.alpha === (e.alpha ? 1 : 0) && p.side > e.want && p.side <= e.side && p.free.length > 40).sort((a, b) => a.side - b.side)[0];
    return P ? P.side : 0;
  }
  const texTab = pools.table(TAB, 128), matTab = pools.table(TAB, 256), freeIds = Array.from({length: TAB * 64}, (_, i) => TAB * 64 - 1 - i);
  const U = uniforms(pools, matTab, texTab);
  U.grid.value.set(((ox % 2048) + 2048) % 2048, ((-oy % 2048) + 2048) % 2048);
  const slot = e => texTab.set(e.id * 2, e.pool ?? -1, e.layer ?? 0, e.pool >= 0 ? pools.pools[e.pool].side : 0, 1);
  function picture(file, side, alpha, mean) {              // file: 't/…' or for the ground 'g/<key>'
    let e = entries.get(file);
    if (!e) {
      const id = freeIds.pop();
      if (id === undefined) return null;
      entries.set(file, e = {file, side, alpha, id, uses: 0, st: 0, pool: -1, layer: 0, used: 0, want: side, order: 1e9, onDrop: () => { e.st = 0; e.has = 0; if (!gone) slot(e); }});
      texTab.set(id * 2 + 1, mean[0] / 255, mean[1] / 255, mean[2] / 255, 1); slot(e);
    }
    return e;
  }
  function forget() {                                      // pictures long unused give their number back
    if (freeIds.length > 2000) return;
    for (const [f, e] of entries) if (e.uses <= 0 && e.st !== 1 && !e.pinned) { pools.drop(e); entries.delete(f); freeIds.push(e.id); if (freeIds.length > 6000) break; }
  }
  // runs of numbers in the material table
  const runs = [[1, TAB * 128 - 1]];
  function take(n) { for (const r of runs) if (r[1] >= n) { const at = r[0]; r[0] += n; r[1] -= n; return at; } return -1; }
  function give(at, n) {
    if (at < 0 || !n) return;
    runs.push([at, n]); runs.sort((a, b) => a[0] - b[0]);
    for (let i = runs.length - 1; i > 0; i--) if (runs[i - 1][0] + runs[i - 1][1] === runs[i][0]) { runs[i - 1][1] += runs[i][1]; runs.splice(i, 1); }
    for (let i = runs.length - 1; i >= 0; i--) if (!runs[i][1] && runs.length > 1) runs.splice(i, 1);
  }
  // a file's own materials into the table: returns {base, n, pics}
  function useMaterials(h, tile) {
    const T = h.t || [], base = take(T.length), pics = [];
    if (base < 0) throw new Error('world: too many materials');
    const cls = new Uint8Array(T.length);
    h.kinds?.forEach((k, i) => { cls[i] = k; });
    T.forEach(([file, side, alpha, r, g, b, us, glow, cut], i) => {
      let e = null;
      if (cls[i] === GROUND) { e = tile?.ground || null; matTab.set((base + i) * 2, e ? e.id : -1, 1, 0, GROUND); matTab.set((base + i) * 2 + 1, tile ? tile.ix * CELL - ox : 0, tile ? -(tile.iy * CELL - oy) : 0, 0, 1); }
      else {
        if (typeof file === 'string' && /^[0-9a-f]{12}$/.test(file)) e = picture('t/' + file.slice(0, 2) + '/' + file + '.webp', side, !!alpha, [r, g, b]);
        matTab.set((base + i) * 2, e ? e.id : -1, us || 1, cls[i] === CUT ? cut || 0.5 : 0, cls[i] + (glow === 2 ? 16 : glow ? 8 : 0));       // 2: drawn-out asphalt
        matTab.set((base + i) * 2 + 1, (r || 0) / 255, (g || 0) / 255, (b || 0) / 255, 1);
      }
      if (e) { e.uses++; pics.push(e); }
    });
    return {base, n: T.length, pics};
  }
  function dropMaterials(m) { if (!m) return; for (const e of m.pics) { e.uses--; e.used = clock; } give(m.base, m.n); m.pics = []; }

  // ---- meshes
  const tileMats = materials(U, false), thingMats = materials(U, true), plantMat = plantMaterial(U);
  const group = new THREE.Group(); group.matrixAutoUpdate = false; scene.add(group);
  const free = function () { this.array = null; };          // after it went to the card
  function geometry(g, h, r, keep, plain) {                 // plain: no pictures on it, so nothing about where they lie
    const pos = new THREE.BufferAttribute(r.pos, 4), uv = new THREE.BufferAttribute(r.uv, 2), nrm = new THREE.BufferAttribute(r.nrm, 4, true), col = new THREE.BufferAttribute(r.col, 4, true), idx = new THREE.BufferAttribute(r.idx, 1);
    g.setAttribute('aPos', pos); if (!plain) g.setAttribute('aUv', uv); g.setAttribute('aNrm', nrm); g.setAttribute('aCol', col); g.setIndex(idx);
    if (!keep) pos.onUpload(free);
    for (const a of [uv, nrm, col]) a.onUpload(free);
    for (const [cls, first, count] of h.g) g.addGroup(first, count, cls);
    const c = [0, 1, 2].map(i => (h.b[i + 3] - h.b[i]) / 2 / h.s);
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...c), Math.hypot(...c));
    return g;
  }
  const kindsOf = (h, r) => {                              // the class of each material, from the groups that use it
    const k = new Uint8Array(h.t.length);
    for (const [cls, first, count] of h.g) for (let i = first; i < first + count; i++) k[r.pos[r.idx[i] * 4 + 3]] = cls;
    h.kinds = k;
  };
  const bytesOf = h => h.nv * 20 + h.ni * (h.nv > 65535 ? 4 : 2);       // on the card
  const rebase = (r, base) => { const p = r.pos; for (let i = 3; i < p.length; i += 4) p[i] += base; };

  // ---- work done a little a frame
  const work = [];
  const soon = gen => new Promise((ok, no) => { work.push({gen, ok, no}); o.request(); });
  function doWork(ms) {
    const end = performance.now() + ms;
    while (work.length && performance.now() < end) {
      const w = work[0];
      try { const s = w.gen.next(); if (s.done) { work.shift(); w.ok(s.value); } } catch (e) { work.shift(); w.no(e); }
    }
  }
  function* once(fn) { return fn(); }

  // ---- what to load
  let queue = [], active = 0, stale = false, wanted = [];
  function start(job, run) {
    active++;
    run().catch(e => { if (e?.name !== 'AbortError') { job.fail?.(e); if (!e?.gone) log('world: ' + (e?.message || e)); } }).finally(() => { active--; if (!gone) { stale = true; pump(); o.request(); } });
  }
  function loadPart(T, tier) {
    const p = T[tier] = {st: 1, tier, stop: new AbortController(), used: clock};
    start({fail: () => { if (T[tier] === p) T[tier] = {st: 3, tier, retry: clock + 20000}; }}, async () => {
      try {
        const buf = await getBin(root + DIRS[tier] + T.key + '.bin' + rev, p.stop.signal);
        await soon(buildPart(T, p, buf));
      } catch (e) { if (T[tier] === p && e?.name === 'AbortError') T[tier] = null; throw e; }
    });
  }
  function* buildPart(T, p, buf) {
    const r = yield* readBin(buf), h = r.h;
    if (gone || T[p.tier] !== p) return;
    p.h = h; p.at = [T.ix * CELL - ox, 0, -(T.iy * CELL - oy)];
    if (h.nv) {
      kindsOf(h, r); yield;
      if (h.g0 && !T.ground) { T.ground = picture('g/' + T.key, 1024, false, [120, 124, 96]); if (T.ground) T.ground.ground = true; }
      p.mat = useMaterials(h, T); rebase(r, p.mat.base); yield;
      const mesh = p.mesh = new THREE.Mesh(geometry(new THREE.BufferGeometry(), h, r, true), tileMats.list);
      mesh.customDepthMaterial = tileMats.depth; mesh.matrixAutoUpdate = false;
      mesh.matrix.makeScale(h.s, h.s, h.s).setPosition(p.at[0] + h.o[0], h.o[1], p.at[2] + h.o[2]); mesh.matrixWorld.copy(mesh.matrix); mesh.matrixWorldAutoUpdate = false;
      mesh.visible = false; mesh.receiveShadow = true; mesh.castShadow = p.tier === 'near' || p.tier === 'mid' && !M.near.has(T.key); mesh.renderOrder = 3;
      p.pos = r.pos; p.idx = r.idx;
      group.add(mesh);
    }
    const rest = new DataView(r.rest);
    if (p.tier !== 'near' && h.bn) p.plants = plantCards(T, h, rest);
    if (p.tier === 'near' && h.n) {
      p.things = h.i.map((hash, i) => useThing(hash, (h.r?.[i] ?? 20) / 10)); p.n = h.n; p.rest = rest;
    }
    p.bytes = (h.nv ? bytesOf(h) : 0) + r.rest.byteLength; p.st = 2; p.since = clock;
    stale = true;
  }
  // ---- what stands kilometres away: a mesh per 8 x 8 tiles, a cell of the material table for each tile, so that it goes where the tile itself shows
  const blocks = new Map();
  function loadBlock(b) {
    b.st = 1; b.stop = new AbortController();
    start({fail: () => { b.st = 3; b.retry = clock + 30000; }}, async () => {
      try {
        const buf = await getBin(root + 'f/' + b.key + '.bin' + rev, b.stop.signal);
        await soon((function* () {
          const r = yield* readBin(buf), h = r.h;
          if (gone || blocks.get(b.key) !== b) return;
          b.base = take(h.t.length); if (b.base < 0) throw new Error('world: too many materials');
          b.n = h.t.length; b.of = h.k; rebase(r, b.base);
          h.g = [[FAR, 0, h.ni]];
          const m = b.mesh = new THREE.Mesh(geometry(new THREE.BufferGeometry(), h, r, false, true), tileMats.list);
          m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; m.matrix.makeScale(h.s, h.s, h.s).setPosition(b.bx * CELL * 8 - ox + h.o[0], h.o[1], oy - b.by * CELL * 8 + h.o[2]); m.matrixWorld.copy(m.matrix); m.renderOrder = 3;
          b.bytes = bytesOf(h) - h.nv * 4; b.st = 2; group.add(m); blockTable(b); shownChanged();
        })());
      } catch (e) { if (e?.name === 'AbortError') b.st = 0; throw e; }
    });
  }
  function blockTable(b) { for (let i = 0; i < b.n; i++) { const k = b.of[i]; matTab.set((b.base + i) * 2, -1, tiles.get(tileKey(b.bx * 8 + k % 8, b.by * 8 + (k >> 3)))?.shown ? 0 : 1, 0, 0); matTab.set((b.base + i) * 2 + 1, 1, 1, 1, 1); } }
  function dropBlock(b) { b.stop?.abort(); if (b.mesh) { group.remove(b.mesh); b.mesh.geometry.dispose(); give(b.base, b.n); } blocks.delete(b.key); }
  function useThing(hash, radius) {
    let t = things.get(hash);
    if (!t) things.set(hash, t = {hash, radius, plant: !!M.plants[hash], st: 0, uses: 0, used: 0, gap: 1e9, d: 1e9, bytes: 0});
    t.uses++;
    return t;
  }
  function loadThing(t) {
    t.st = 1; t.stop = new AbortController();
    start({fail: e => { t.st = 3; t.retry = e?.gone ? Infinity : clock + 15000; }}, async () => {
      try {
        const buf = await getBin(root + 'o/' + t.hash.slice(0, 2) + '/' + t.hash + '.bin', t.stop.signal);
        await soon((function* () {
          const r = yield* readBin(buf), h = r.h;
          if (gone || !things.has(t.hash)) return;
          kindsOf(h, r); t.mat = useMaterials(h, null); rebase(r, t.mat.base);
          t.h = h; t.bytes = bytesOf(h); t.radius = Math.hypot(h.b[3] - h.b[0], h.b[4] - h.b[1], h.b[5] - h.b[2]) / 2;
          const solid = t.radius > 1.6 && !t.plant && h.g.some(g => g[0] === SOLID);       // big enough to stand something on: its shape stays for hit()
          const g = geometry(new THREE.InstancedBufferGeometry(), h, r, solid); g.instanceCount = 0;
          if (solid) { t.pos = r.pos; t.idx = r.idx; }
          const m = t.mesh = new THREE.Mesh(g, thingMats.list);
          m.customDepthMaterial = thingMats.depth; m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; m.matrix.makeScale(h.s, h.s, h.s).setPosition(...h.o); m.matrixWorld.copy(m.matrix);
          m.receiveShadow = true; m.castShadow = true; m.visible = false; m.renderOrder = 3; m.frustumCulled = false;
          t.st = 2; group.add(m); placedAt = null;
        })());
      } catch (e) { if (e?.name === 'AbortError') t.st = 0; throw e; }
    });
  }
  function loadPicture(e) {
    // a big picture comes small first and sharp when the rest is there
    const first = e.st === 0 && !e.ground && !e.pinned && e.side >= 256 ? Math.min(e.want, Math.max(128, e.side / 4)) : e.want, back = e.st, size = back === 2 ? sharper(e) : fits(first, e.alpha, e.order) ? first : sizeFor(e);
    if (!size) { if (back === 0) e.st = 4; e.retry = clock + 4000; return; }
    e.st = 1; e.stop = new AbortController();
    start({fail: x => { e.st = 3; e.retry = x?.gone ? Infinity : clock + 15000; }}, async () => {
      try {
        const url = e.ground ? root + e.file + '_' + size + '.webp' + rev : root + (size < e.side ? e.file.replace('.webp', `_${size}.webp`) : e.file), blob = await (await getFile(url, e.stop.signal)).blob();
        const side = Math.max(128, Math.min(1024, size)), img = await createImageBitmap(blob, {premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...(size < 128 ? {resizeWidth: 128, resizeHeight: 128, resizeQuality: 'pixelated'} : {})});
        if (img.width !== side || img.height !== side) throw new Error('world: a picture of the wrong size ' + url.slice(root.length));
        await soon(once(() => {
          if (gone) return;
          const ok = pools.put(img, side, e.alpha, e);
          img.close(); e.st = ok || e.pool >= 0 ? 2 : 4; e.retry = ok ? 0 : clock + 8000; if (ok) e.has = size; e.used = clock; slot(e);
        }));
      } catch (x) { if (x?.name === 'AbortError') e.st = back === 2 ? 2 : 0; throw x; }
    });
  }

  // ---- far plants: cards, a mesh per tile
  const card = new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2), cardIdx = new THREE.BufferAttribute(new Uint16Array([0, 1, 2, 0, 2, 3]), 1);
  function plantCards(T, h, v) {
    const n = h.bn, pos = new Float32Array(n * 4), look = new Float32Array(n * 4), pics = [], used = h.i.map(([hash]) => {
      const p = M.plants[hash];
      if (!p || Math.max(p[0], p[1]) < 1.5) return null;    // too small to see from where the cards begin
      const e = picture('i/' + hash + '.webp', p[3] === 256 ? 256 : 512, true, [84, 92, 52]);
      if (e) { e.uses++; pics.push(e); }
      return e && {id: e.id, w: p[0], h: p[1], foot: p[2]};
    });
    let k = 0;
    for (let i = 0; i < n; i++) {
      const at = i * 12, q = used[v.getUint16(at + 6, true)], s = v.getUint16(at + 8, true) / 4096;
      if (!q || h.bn * 12 > v.byteLength) continue;
      pos.set([T.ix * CELL - 64 + v.getUint16(at, true) * 256 / 65535 - ox, v.getUint16(at + 2, true) * 0.01 - 50, -(T.iy * CELL - 64 + v.getUint16(at + 4, true) * 256 / 65535 - oy), v.getUint16(at + 10, true) / 65535 * Math.PI * 2], k * 4);
      look.set([q.id, q.w * s, q.h * s, q.foot * s], k * 4); k++;
    }
    if (!k) return null;
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('corner', card); g.setIndex(cardIdx);
    g.setAttribute('iPos', new THREE.InstancedBufferAttribute(pos.subarray(0, k * 4), 4)); g.setAttribute('iLook', new THREE.InstancedBufferAttribute(look.subarray(0, k * 4), 4));
    g.instanceCount = k; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((T.ix + 0.5) * CELL - ox, pos[1] + 5, -((T.iy + 0.5) * CELL - oy)), 220);
    const m = new THREE.Mesh(g, plantMat);
    m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; m.visible = false; m.renderOrder = 3; m.receiveShadow = true;
    m.onBeforeRender = () => { plantMat.uniforms.close.value = T.shown === 'near' ? plantReach : 0; plantMat.uniformsNeedUpdate = true; };
    group.add(m);
    return {mesh: m, pics};
  }

  // ---- dropping
  function dropPart(T, tier) {
    const p = T[tier];
    if (!p) return;
    p.stop?.abort(); T[tier] = null;
    if (p.mesh) { group.remove(p.mesh); p.mesh.geometry.dispose(); }
    dropMaterials(p.mat);
    if (p.plants) { group.remove(p.plants.mesh); p.plants.mesh.geometry.dispose(); for (const e of p.plants.pics) { e.uses--; e.used = clock; } }
    for (const t of p.things || []) { t.uses--; t.used = clock; }
    if (T.shown === tier) T.shown = null;
  }
  function unloadThing(t) { t.stop?.abort(); if (t.mesh) { group.remove(t.mesh); t.mesh.geometry.dispose(); } dropMaterials(t.mat); Object.assign(t, {st: 0, mesh: null, mat: null, pos: null, idx: null, buf: null, room: 0, n: 0, bytes: 0}); }
  function dropThing(t) { unloadThing(t); things.delete(t.hash); }
  function shapeBytes() {                                  // on the card: near, middle, low tier, things, far blocks
    const s = {near: 0, mid: 0, low: 0, things: 0, far: 0};
    for (const T of tiles.values()) for (const k of TIERS) s[k] += T[k]?.bytes || 0;
    for (const t of things.values()) s.things += t.bytes;
    for (const b of blocks.values()) s.far += b.bytes || 0;
    return s;
  }
  const geometryBytes = () => Object.values(shapeBytes()).reduce((a, b) => a + b, 0);

  // ---- choosing: every so often, when the camera moved or something came
  const ready = p => p && p.st === 2;
  function complete(p) {                                   // the near tier may show: its things and pictures are here, or it waited long enough
    if (!ready(p)) return false;
    if (p.full || clock - p.since > 6000) return true;
    let n = 0, ok = 0;
    for (const t of p.things || []) if (t.gap < 0) { n++; if (t.st >= 2) ok++; }
    if (ok < n * 0.97) return false;
    n = ok = 0;
    for (const e of p.mat?.pics || []) { n++; if (e.st >= 2) ok++; }
    if (ok < n * 0.9) return false;
    return p.full = true;
  }
  // how near the closest copy of each shared thing is, and how far that is from where it is drawn at all
  function measure() {
    const e = camera.position;
    for (const t of things.values()) t.gap = t.d = 1e9;
    for (const T of tiles.values()) {
      const p = T.near, v = p?.rest;
      if (!ready(p) || !p.n || v.byteLength < p.n * 36) continue;
      for (let i = 0; i < p.n; i++) {
        const at = i * 36, t = p.things[v.getUint16(at + 26, true)];
        if (!t) continue;
        const s = v.getUint16(at + 22, true) / 2048, d = Math.max(0, Math.hypot(v.getFloat32(at, true) + p.at[0] - e.x, v.getFloat32(at + 4, true) - e.y, v.getFloat32(at + 8, true) + p.at[2] - e.z) - t.radius * s), gap = d - reachOf(t, v.getUint16(at + 34, true), s);
        if (d < t.d) t.d = d; if (gap < t.gap) t.gap = gap;
      }
    }
  }
  const reachOf = (t, far, s) => t.plant ? L.plants : Math.min(far, t.radius * s * 90) * L.objects;
  let tight = 1, pass = 0;                                 // tight: less reach while the shapes in use don't fit
  function choose() {
    stale = false; pass++;
    const Q = tighter(L, tight);
    wanted = on ? wantedTiles(cam, Q, M, k => tiles.has(k)) : [];
    measure();
    for (const T of tiles.values()) { T.wants = {}; }
    for (const w of wanted) { let T = tiles.get(w.key); if (!T) tiles.set(w.key, T = {key: w.key, ix: w.ix, iy: w.iy, wants: {}, low: null, mid: null, near: null, shown: null, ground: null}); T.d = Object.keys(T.wants).length ? Math.min(T.d, w.d) : w.d; T.wants[w.tier] = w; }
    // called off: what is still on its way and no longer wanted
    for (const T of tiles.values()) for (const tier of TIERS) if (T[tier]?.st === 1 && !T.wants[tier]) dropPart(T, tier);
    // the queue, by order; pictures behind the shapes that carry them
    queue = [];
    const pics = [];
    const pic = (e, order, d, sharp) => {
      if (e.pass !== pass) { e.pass = pass; e.want = 0; e.order = 1e9; e.used = clock; pics.push(e); }
      e.want = Math.max(e.want, e.ground ? groundSize(d, L) : e.pinned ? e.side : pictureSide(e.side, d, sharp)); e.order = Math.min(e.order, order);
    };
    for (const w of wanted) {
      const T = tiles.get(w.key), p = T[w.tier];
      if (w.tier !== 'near' && T.shown === 'near' && !p && (w.tier === 'low' || !T.low)) continue;
      if (!p || p.st === 3 && clock > p.retry) { queue.push({order: w.order, T, tier: w.tier}); continue; }
      if (p.st !== 2) continue;
      p.used = clock;
      if (T.ground) pic(T.ground, w.order + 20, T.d);
      for (const e of p.mat?.pics || []) if (!e.ground) pic(e, w.order + (w.tier === 'near' ? 70 : 160), w.d, SHARP[w.tier]);
      for (const e of p.plants?.pics || []) pic(e, w.order + 40, w.d, SHARP.plants);          // whole trees: they fill much of the view
      for (const t of p.things || []) {
        if (t.gap > 30) continue;
        if (t.st === 3 && clock > t.retry) t.st = 0;
        if (t.st === 0) { if (t.pass !== pass) { t.pass = pass; queue.push({order: 60 + t.d, t}); } }
        else if (t.st === 2) for (const e of t.mat.pics) pic(e, 100 + t.d, t.d, SHARP.thing);
      }
    }
    for (const e of pics) if (e.st === 0 || e.st > 2 && clock > e.retry && (e.st = 0, true)) { if (sizeFor(e)) queue.push({order: e.order, e}); else { e.st = 4; e.retry = clock + 4000; } } else if (e.st === 2 && clock > (e.retry || 0) && (e.has < e.want || e.ground && e.has > e.want * 2) && sharper(e)) queue.push({order: e.order + 320, e});
    const far = on ? wantedBlocks(cam, L, M) : [], keep = new Set(far.map(b => b.key)); let lost = false;
    for (const b of [...blocks.values()]) if (!keep.has(b.key)) { lost ||= !!b.mesh; dropBlock(b); }
    for (const w of far) { let b = blocks.get(w.key); if (!b) blocks.set(w.key, b = {...w, st: 0}); if (b.st === 0 || b.st === 3 && clock > b.retry) queue.push({order: 520 + w.d * 0.2, b}); }
    queue.sort((a, b) => b.order - a.order);                // the last one is next
    pump();
    // what shows
    let changed = lost;
    for (const T of tiles.values()) {
      const near = T.wants.near && complete(T.near), any = T.wants.low || T.wants.mid || T.wants.near, next = near ? 'near' : !any ? null : ready(T.mid) && (T.wants.mid || !ready(T.low)) ? 'mid' : ready(T.low) && !(T.shown === 'near' && T.wants.mid) ? 'low' : ready(T.near) && complete(T.near) ? 'near' : null;
      if (next !== T.shown) { T.shown = next; changed = true; }
      for (const tier of TIERS) if (T[tier]?.mesh) T[tier].mesh.visible = next === tier;
      const card = next === 'low' ? T.low.plants : T.mid?.plants || T.low?.plants;       // the near tier has its trees from the middle one's cards from some way off on
      for (const q of [T.low?.plants, T.mid?.plants]) if (q) q.mesh.visible = q === card && next !== null;
    }
    // room: tiles and things nobody wants, the longest unseen first
    const held = [];
    for (const T of tiles.values()) for (const tier of TIERS) if (T[tier]?.st === 2) held.push({id: [T, tier], bytes: T[tier].bytes, used: T[tier].used, wanted: !!T.wants[tier] || T.shown === tier});
    for (const t of things.values()) { if (t.gap < 40) t.used = clock; if (t.st === 2) held.push({id: t, bytes: t.bytes, used: t.used, wanted: t.uses > 0 && t.gap < 60}); }
    const room = L.memory * 0.66;    // the rest is for the pictures, see builder-world-gpu.js
    for (const id of evict(held, room - shapeBytes().far)) { if (Array.isArray(id)) dropPart(...id); else if (id.uses > 0) unloadThing(id); else dropThing(id); }
    const now = geometryBytes(); if (now > room * 1.02 && tight > 0.55) { tight *= 0.92; stale = true; } else if (now < room * 0.7 && tight < 1) tight = Math.min(1, tight * 1.03);
    for (const [k, T] of tiles) if (!Object.keys(T.wants).length && !T.low && !T.mid && !T.near) tiles.delete(k);
    forget();
    if (changed) { shownChanged(); }
  }
  function pump() {
    while (active < L.jobs * 2 && queue.length) {
      const q = queue.pop();
      if (q.T) { if (active >= L.jobs && q.order > 400) { queue.push(q); break; } const p = q.T[q.tier]; if (!p || p.st === 3) loadPart(q.T, q.tier); }
      else if (q.b) { if (active >= 3) { queue.push(q); break; } if ((q.b.st === 0 || q.b.st === 3) && blocks.get(q.b.key) === q.b) loadBlock(q.b); }       // last, and not many at once
      else if (q.t) { if (q.t.st === 0 && q.t.uses > 0) loadThing(q.t); }
      else if (q.e.st === 0 || q.e.st === 2 && q.e.has !== q.e.want) loadPicture(q.e);
    }
  }
  let bedStale = true;
  function shownChanged() {
    placedAt = null; bedStale = true; shadowStale = true;
    const list = [];
    for (const b of blocks.values()) if (b.mesh) { blockTable(b); for (let k = 0; k < 64; k++) list.push([b.bx * 8 + k % 8, b.by * 8 + (k >> 3), 128]); }
    for (const T of tiles.values()) if (T.shown) list.push([T.ix, T.iy, 255]);
    o.mask(list);
  }

  // ---- the shared things round the camera, as copies of one shape each
  let plantReach = L.plants, placedAt = null, shadowStale = true, placed = 0;
  function place() {
    const e = camera.position;
    if (placedAt && Math.hypot(e.x - placedAt.x, e.y - placedAt.y, e.z - placedAt.z) < 3) return;
    placedAt = e.clone(); U.plantEye.value.copy(e); shadowStale = true; placed = 0;
    for (const t of things.values()) t.list = null;
    const green = [];                                      // plants wait for the end: as many as may be, the nearest first
    for (const T of tiles.values()) {
      if (T.shown !== 'near' || !T.near?.n) continue;
      const p = T.near, v = p.rest;
      if (v.byteLength < p.n * 36) continue;
      for (let i = 0; i < p.n; i++) {
        const at = i * 36, t = p.things[v.getUint16(at + 26, true)];
        if (!t || t.st !== 2) continue;
        const x = v.getFloat32(at, true) + p.at[0], y = v.getFloat32(at + 4, true), z = v.getFloat32(at + 8, true) + p.at[2], sy = v.getUint16(at + 22, true) / 2048;
        const d = Math.hypot(x - e.x, y - e.y, z - e.z), size = t.radius * sy, near = v.getUint16(at + 32, true), far = reachOf(t, v.getUint16(at + 34, true), sy);
        if (d - size > far || d < near) continue;
        const a = t.plant ? [] : t.list ||= [];
        if (t.plant) green.push({d, t, a});
        a.push(x, y, z, v.getInt16(at + 12, true) / 32767, v.getInt16(at + 14, true) / 32767, v.getInt16(at + 16, true) / 32767, v.getInt16(at + 18, true) / 32767, v.getUint16(at + 20, true) / 2048, sy, v.getUint16(at + 24, true) / 2048);
      }
    }
    let room = L.leaves; plantReach = L.plants;
    for (const g of green.sort((a, b) => a.d - b.d)) { if ((room -= g.t.h.ni / 3) < 0) { plantReach = Math.max(8, g.d); break; } (g.t.list ||= []).push(...g.a); }
    for (const t of things.values()) {
      if (!t.mesh) continue;
      const a = t.list, g = t.mesh.geometry, n = a ? a.length / 10 : 0;
      t.mesh.visible = n > 0; g.instanceCount = t.n = n; placed += n;
      if (!n) continue;
      if (!t.room || t.room < n) {
        t.room = Math.max(4, Math.ceil(n * 1.4));
        t.buf = new THREE.InstancedInterleavedBuffer(new Float32Array(t.room * 10), 10); t.buf.setUsage(THREE.DynamicDrawUsage);
        g._maxInstanceCount = undefined;                     // three keeps the count of the first buffer, and would leave out what is new in a longer one
        g.setAttribute('iPos', new THREE.InterleavedBufferAttribute(t.buf, 3, 0)); g.setAttribute('iQuat', new THREE.InterleavedBufferAttribute(t.buf, 4, 3)); g.setAttribute('iScale', new THREE.InterleavedBufferAttribute(t.buf, 3, 7));
      }
      t.buf.array.set(a); t.buf.clearUpdateRanges(); t.buf.addUpdateRange(0, a.length); t.buf.needsUpdate = true; t.list = null; t.n = n;
    }
  }

  // ---- the ground's heights from straight above, for the water's depth and the grass
  const bedSize = o.level === 'high' ? 2048 : 1024, bed = renderer.getContext().getExtension('EXT_color_buffer_float') ? new THREE.WebGLRenderTarget(bedSize, bedSize, {type: THREE.FloatType, format: THREE.RGFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false}) : null;
  const bedCam = new THREE.OrthographicCamera(-BED / 2, BED / 2, BED / 2, -BED / 2, 0, 3000), bedMat = bedMaterial(U), bedBox = {value: new THREE.Vector4(1e9, 1e9, BED, BED)};
  bedCam.up.set(0, 0, -1);
  U.bed = {value: bed?.texture || null}; U.bedBox = bedBox;
  function drawBed() {
    const e = camera.position, cx = Math.round(e.x / 32) * 32, cz = Math.round(e.z / 32) * 32, b = bedBox.value;
    if (!bed || !bedStale && Math.hypot(cx - b.x - BED / 2, cz - b.y - BED / 2) < 220) return;
    bedStale = false;
    bedCam.position.set(cx, 1500, cz); bedCam.lookAt(cx, 0, cz); bedCam.updateMatrixWorld(true);
    b.set(cx - BED / 2, cz - BED / 2, BED, BED);
    const S = new THREE.Scene(); S.matrixWorldAutoUpdate = false;
    for (const T of tiles.values()) {
      const p = T.shown && T[T.shown];
      if (!p?.mesh) continue;
      const g = p.h.g.find(x => x[0] === GROUND);
      if (!g) continue;
      const m = new THREE.Mesh(p.mesh.geometry, new Array(6).fill(null).map((_, i) => i === GROUND ? bedMat : hidden)); m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; m.matrixWorld.copy(p.mesh.matrixWorld); S.add(m);
    }
    const old = renderer.getRenderTarget(), auto = renderer.shadowMap.autoUpdate, colour = renderer.getClearColor(new THREE.Color()), alpha = renderer.getClearAlpha();
    renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(bed); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(S, bedCam);
    renderer.setRenderTarget(old); renderer.setClearColor(colour, alpha); renderer.shadowMap.autoUpdate = auto;
  }
  const hidden = new THREE.MeshBasicMaterial({visible: false});

  // ---- sky, water, grass
  const dome = sky(U); scene.add(dome);
  let sea = null;
  if (M.water) getFile(root + 'water.json' + rev).then(r => r.json()).then(q => {
    if (gone || !Array.isArray(q)) return;
    const v = [], B = [1e9, 1e9, -1e9, -1e9]; for (const r of q) if (r[4] < 1) { B[0] = Math.min(B[0], r[0]); B[1] = Math.min(B[1], r[1]); B[2] = Math.max(B[2], r[2]); B[3] = Math.max(B[3], r[3]); }
    const R = 12000, open = B[0] < B[2] ? [[B[0] - R, B[1] - R, B[2] + R, B[1], 0.3, 0], [B[0] - R, B[3], B[2] + R, B[3] + R, 0.3, 0], [B[0] - R, B[1], B[0], B[3], 0.3, 0], [B[2], B[1], B[2] + R, B[3], 0.3, 0]] : [];   // the open sea round the map
    for (const [x0, y0, x1, y1, z, s] of q.slice(0, 20000).concat(open)) {   // s: 0 a rectangle, 1 to 4 the half with its right angle at sw, se, ne, nw
      const c = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], tri = s ? [[c[(s + 2) % 4], c[s - 1], c[s % 4]]] : [[c[0], c[1], c[2]], [c[0], c[2], c[3]]];
      for (const t of tri) for (const [x, y] of t) v.push(x - ox, z, -(y - oy));
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    sea = water(U, g); sea.visible = on; scene.add(sea); o.request();
  }).catch(e => log('world water: ' + (e?.message || e)));
  const grass = L.plants && bed ? grassMaterial(U, o.level === 'high' ? 60000 : 24000) : null;
  if (grass) scene.add(grass);

  // ---- the grain of the ground
  M.detail.forEach((file, i) => { const e = picture('d/' + i + '.webp', 512, false, [128, 128, 128]); e.pinned = true; e.uses = 1; e.grain = i; grains.push(e); });
  function useGrains() { const v = [-1, -1, -1, -1]; for (const e of grains) if (e.st === 2 && e.pool === 0) v[e.grain] = e.layer; if (v.every(x => x >= 0)) U.detail.value.set(...v); }

  // ---- driven by the page
  let seen = null, last = 0, moving = 0, before = 0;
  function update(target) {                                // target: {x, y} in the scene's metres; called when the camera moved
    const e = camera.position;
    cam = {x: e.x + ox, y: oy - e.z, h: Math.max(0, e.y - (target.y ?? 0)), tx: target.x + ox, ty: oy - target.z};
    if (!seen || Math.hypot(e.x - seen.x, e.y - seen.y, e.z - seen.z) > 6 || Math.hypot(cam.tx - seen.tx, cam.ty - seen.ty) > 12) { seen = {x: e.x, y: e.y, z: e.z, tx: cam.tx, ty: cam.ty}; stale = true; }
    moving = performance.now();
  }
  function frame() {                                       // before each picture
    clock = performance.now();
    if (!on) return;
    for (const e of grains) if (e.st === 0) loadPicture(e);
    if (stale && clock - last > 120) { last = clock; choose(); } else pump();
    doWork(Math.max(clock - moving < 200 ? 5 : 11, Math.min(200, clock - before) * 0.3)); before = clock;       // a few milliseconds, or a third of what a slow computer takes anyway
    useGrains(); pools.settle();
    U.eye.value.copy(camera.position); U.time.value = clock / 1000 % 3600;
    place(); drawBed();
    dome.scale.setScalar(camera.far * 0.8);
    if (grass) grass.visible = camera.position.y - 3 < 400;
    if (stale || work.length || active) o.request();
  }

  // ---- what is where, for the pointer and for putting things down
  const inv = [0, 0, 0], dir = [0, 0, 0], iq = new THREE.Quaternion(), io = new THREE.Vector3(), id = new THREE.Vector3();
  function hit(rayO, rayD, far = 4000) {                    // along a ray of the scene: the distance to the nearest solid surface, or null
    let best = null;
    for (const T of tiles.values()) {
      const p = T.shown && T[T.shown];
      if (!p?.mesh || !p.pos) continue;
      const h = p.h, x0 = p.at[0] + h.o[0], y0 = h.o[1], z0 = p.at[2] + h.o[2], size = [h.b[3] - h.b[0], h.b[4] - h.b[1], h.b[5] - h.b[2]];
      let t0 = 0, t1 = best ?? far;
      const O = [rayO.x - x0, rayO.y - y0, rayO.z - z0], R = [rayD.x, rayD.y, rayD.z];
      for (let c = 0; c < 3 && t0 <= t1; c++) {
        if (Math.abs(R[c]) < 1e-9) { if (O[c] < 0 || O[c] > size[c]) t1 = -1; continue; }
        const a = -O[c] / R[c], b = (size[c] - O[c]) / R[c]; t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b));
      }
      if (t0 > t1 + 1e-6) continue;
      for (let c = 0; c < 3; c++) { inv[c] = O[c] / h.s; dir[c] = R[c] / h.s; }
      for (const [cls, first, count] of h.g) {
        if (cls !== GROUND && cls !== SOLID) continue;
        const q = rayTriangles(inv, dir, p.pos, p.idx, first, count, 4, best ?? far);
        if (q) best = q.t;
      }
    }
    return hitThings(rayO, rayD, far, best);
  }
  function hitThings(rayO, rayD, far, best) {              // the shared things: each copy in its own turn and size
    for (const t of things.values()) {
      if (!t.pos || !t.n) continue;
      const h = t.h, c = [0, 1, 2].map(i => h.o[i] + (h.b[i + 3] - h.b[i]) / 2);
      for (let i = 0; i < t.n; i++) {
        const a = t.buf.array, k = i * 10, big = Math.max(a[k + 7], a[k + 8], a[k + 9]), R = (t.radius + Math.hypot(...c)) * big;
        io.set(rayO.x - a[k], rayO.y - a[k + 1], rayO.z - a[k + 2]);
        const along = -io.dot(rayD); if (along < -R || io.lengthSq() - along * along > R * R || along - R > (best ?? far)) continue;
        iq.set(-a[k + 3], -a[k + 4], -a[k + 5], a[k + 6]); io.applyQuaternion(iq); id.copy(rayD).applyQuaternion(iq);
        inv[0] = (io.x / a[k + 7] - h.o[0]) / h.s; inv[1] = (io.y / a[k + 8] - h.o[1]) / h.s; inv[2] = (io.z / a[k + 9] - h.o[2]) / h.s;
        dir[0] = id.x / a[k + 7] / h.s; dir[1] = id.y / a[k + 8] / h.s; dir[2] = id.z / a[k + 9] / h.s;
        for (const [cls, first, count] of h.g) { if (cls !== SOLID) continue; const q = rayTriangles(inv, dir, t.pos, t.idx, first, count, 4, best ?? far); if (q) best = q.t; }
      }
    }
    return best;
  }
  // straight down is asked for often: each near tile sorts its triangles into squares of 4 m the first time
  function squares(p) {
    const n = 40, h = p.h, cell = 4 / h.s, off = 16 / h.s, x0 = (p.at[0] - (p.at[0] + h.o[0])) / h.s, z0 = (p.at[2] - 128 - (p.at[2] + h.o[2])) / h.s, G = p.squares = Array.from({length: n * n}, () => []), P = p.pos, I = p.idx;
    const at = v => Math.max(0, Math.min(n - 1, Math.floor((v + off) / cell)));
    for (const [cls, first, count] of h.g) {
      if (cls !== GROUND && cls !== SOLID) continue;
      for (let i = first; i < first + count; i += 3) {
        const a = I[i] * 4, b = I[i + 1] * 4, c = I[i + 2] * 4, i0 = at(Math.min(P[a], P[b], P[c]) - x0), i1 = at(Math.max(P[a], P[b], P[c]) - x0), j0 = at(Math.min(P[a + 2], P[b + 2], P[c + 2]) - z0), j1 = at(Math.max(P[a + 2], P[b + 2], P[c + 2]) - z0);
        for (let j = j0; j <= j1; j++) for (let k = i0; k <= i1; k++) G[j * n + k].push(cls === GROUND ? i : ~i);
      }
    }
    G.find = (x, z) => G[at(z - z0) * n + at(x - x0)];
    return G;
  }
  function under(o, ground) {
    let best = null;
    for (const T of tiles.values()) {
      const p = T.shown === 'near' && T.near;
      if (!p?.mesh || !p.pos || o.x < p.at[0] - 14 || o.x > p.at[0] + 142 || o.z > p.at[2] + 14 || o.z < p.at[2] - 142) continue;
      const h = p.h, x = (o.x - p.at[0] - h.o[0]) / h.s, y = (o.y - h.o[1]) / h.s, z = (o.z - p.at[2] - h.o[2]) / h.s, G = p.squares || squares(p);
      inv[0] = x; inv[1] = y; inv[2] = z; dir[0] = dir[2] = 0; dir[1] = -1 / h.s;
      for (const i of G.find(x, z)) { if (i < 0 && ground) continue; const q = rayTriangles(inv, dir, p.pos, p.idx, i < 0 ? ~i : i, 3, 4, best ?? 3000); if (q) best = q.t; }
    }
    return ground ? best : hitThings(o, DOWN, 3000, best);
  }
  const DOWN = new THREE.Vector3(0, -1, 0), from = new THREE.Vector3();
  const covers = (x, y) => !!tiles.get(tileKey(Math.floor(x / CELL), Math.floor(y / CELL)))?.shown;

  const api = {
    get on() { return on; }, level: o.level, U,
    update, frame, hit, covers,
    down(x, y, top = 1000, ground = false) { const t = under(from.set(x - ox, top, -(y - oy)), ground); return t === null ? null : top - t; },       // the first surface under a point, in the game's metres; only where it is shown as from close by
    get shadowStale() { const s = shadowStale; shadowStale = false; return s; },
    setOn(v) { on = v; group.visible = v; dome.visible = v; if (sea) sea.visible = v; if (grass) grass.visible = v; if (!v) { for (const T of [...tiles.values()]) for (const k of TIERS) dropPart(T, k); tiles.clear(); for (const b of [...blocks.values()]) dropBlock(b); o.mask(null); } stale = true; o.request(); },
    stats() {
      let mid = 0, near = 0, low = 0; for (const T of tiles.values()) { if (T.shown === 'low') low++; if (T.shown === 'mid') mid++; if (T.shown === 'near') near++; }
      let far = 0; for (const b of blocks.values()) if (b.mesh) far++;
      return {far, low, tight: +tight.toFixed(2), done: !stale && !active && !work.length && !queue.length, mid, near, wanted: wanted.length, queue: queue.length, active, work: work.length, placed, pictures: pools.used(), pictureMB: Math.round(pools.bytes() / 1e6), shapeMB: Math.round(geometryBytes() / 1e6), shapes: Object.values(shapeBytes()).map(b => Math.round(b / 1e6)), packed: pools.packed};
    },
    dispose() {
      gone = true;
      for (const T of tiles.values()) for (const k of TIERS) dropPart(T, k); for (const t of [...things.values()]) dropThing(t);
      for (const b of [...blocks.values()]) dropBlock(b);
      for (const e of entries.values()) e.stop?.abort();
      tiles.clear(); entries.clear(); o.mask(null);
      scene.remove(group, dome); if (sea) { scene.remove(sea); sea.geometry.dispose(); sea.material.dispose(); } if (grass) { scene.remove(grass); grass.geometry.dispose(); grass.material.dispose(); }
      dome.geometry.dispose(); dome.material.dispose(); bed?.dispose(); bedMat.dispose(); plantMat.dispose();
      for (const m of [...tileMats.list, ...thingMats.list, tileMats.depth, thingMats.depth]) m.dispose();
      pools.dispose();
    },
  };
  return api;
}
