// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// Leonida 3D map: the flat map, for a browser without WebGL (or after a lost WebGL context). The same controller as
// scene.js (setCam, project, pickGround, setPlaces, ...), drawn on a 2D canvas: the ground's picture (paint.js) in
// square tiles kept once drawn, then the places from the same sprite atlas. North is always up; tilt and turn are
// ignored.
import {paint, prepareRoads, backdrop} from './paint.js';
import {cellAt, terrainZ} from './data.js';

const TS = 256, ZMIN = -3, ZMAX = 6, FOV = 40;

export function createFlat(stage, B, opts = {}) {
  const canvas = document.createElement('canvas');
  canvas.className = 'm3d-canvas';
  stage.prepend(canvas);
  const ctx = canvas.getContext('2d');
  const P = {game: null, land: null, roads: prepareRoads(B.world, B.grid.x0, B.grid.y1)};
  let w = 1, h = 1, dpr = 1, frame = 0, disposed = false, look = {style: 'map', night: false}, key = '';
  let cam = {x: 0, y: 0, dist: 30000, tilt: 0, bearing: 0}, PL = null, A = null, state = null;
  const tiles = new Map();
  const mppOf = () => cam.dist * 2 * Math.tan(FOV * Math.PI / 360) / h;
  const toScreen = (x, y) => { const k = mppOf(); return [(x - cam.x) / k + w / 2, (cam.y - y) / k + h / 2]; };
  const toWorld = (px, py) => { const k = mppOf(); return {x: cam.x + (px - w / 2) * k, y: cam.y - (py - h / 2) * k}; };
  function tile(z, tx, ty) {
    const id = key + z + '/' + tx + '/' + ty;
    let t = tiles.get(id);
    if (t) { t.used = performance.now(); return t; }
    return null;
  }
  function makeTile(z, tx, ty) {
    const size = TS * 2 ** z, n = Math.round(TS * dpr), c = document.createElement('canvas');
    c.width = c.height = n;
    paint(c.getContext('2d'), P, tx * size, -ty * size, size / n, n, n, n / TS, look);
    tiles.set(key + z + '/' + tx + '/' + ty, {c, used: performance.now()});
    const keep = dpr > 1.5 ? 64 : 160;
    if (tiles.size > keep) for (const [id] of [...tiles.entries()].sort((a, b) => a[1].used - b[1].used).slice(0, tiles.size - keep)) tiles.delete(id);
  }
  function draw() {
    frame = 0;
    if (disposed || !w || !h) return;
    const k = mppOf(), z = Math.min(ZMAX, Math.max(ZMIN, Math.floor(Math.log2(k) + 0.35))), size = TS * 2 ** z;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = backdrop(look).sea;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.imageSmoothingEnabled = true;
    const tx0 = Math.floor((cam.x - w / 2 * k) / size), tx1 = Math.floor((cam.x + w / 2 * k) / size);
    const ty0 = Math.floor(-(cam.y + h / 2 * k) / size), ty1 = Math.floor(-(cam.y - h / 2 * k) / size);
    const sx = x => Math.round(((x - cam.x) / k + w / 2) * dpr), sy = y => Math.round(((cam.y - y) / k + h / 2) * dpr);
    const queue = [];
    for (let ty = ty0; ty <= ty1; ty++) for (let tx = tx0; tx <= tx1; tx++) {
      const x0 = tx * size, y1 = -ty * size, dx = sx(x0), dy = sy(y1), dw = sx(x0 + size) - dx, dh = sy(y1 - size) - dy;
      const t = tile(z, tx, ty);
      if (t) { ctx.drawImage(t.c, dx, dy, dw, dh); continue; }
      queue.push([z, tx, ty, Math.hypot(x0 + size / 2 - cam.x, y1 - size / 2 - cam.y)]);
      for (let up = 1; up <= 4 && z + up <= ZMAX; up++) {
        const f = 2 ** up, px = Math.floor(tx / f), py = Math.floor(ty / f), p = tile(z + up, px, py);
        if (!p) continue;
        const n = p.c.width / f;
        ctx.drawImage(p.c, (tx - px * f) * n, (ty - py * f) * n, n, n, dx, dy, dw, dh);
        break;
      }
    }
    if (queue.length && key) {
      queue.sort((a, b) => a[3] - b[3]);
      const t0 = performance.now();
      let made = 0;
      while (queue.length && (made === 0 || performance.now() - t0 < 14)) { const [z2, a, b] = queue.shift(); makeTile(z2, a, b); made++; }
      request();
    }
    // the places, from the sprite atlas
    if (PL && A && state) {
      const cs = A.cell, base = (opts.size?.() || 34) * dpr, pad = 40;
      for (let g = 0; g < PL.n; g++) {
        const s = state[4 * g];
        if (s <= 0) continue;
        const [px, py] = toScreen(PL.x[g], PL.y[g]);
        if (px < -pad || py < -pad || px > w + pad || py > h + pad) continue;
        const sz = base * s * (state[4 * g + 3] > 0.5 ? 1.25 : 1), cell = A.index.get(PL.cats[PL.cat[g]].id) ?? 0;
        ctx.globalAlpha = state[4 * g + 1];
        ctx.drawImage(A.canvas, (cell % A.cols) * cs, Math.floor(cell / A.cols) * cs, cs, cs, px * dpr - sz / 2, py * dpr - sz, sz, sz);
        const badge = state[4 * g + 2];
        if (badge > 0.5) {
          const bc = badge < 1.5 ? A.tick : badge < 2.5 ? A.up : A.down, bs = sz * 0.36;
          ctx.drawImage(A.canvas, (bc % A.cols) * cs, Math.floor(bc / A.cols) * cs, cs, cs, px * dpr - sz / 2 + sz * 0.62, py * dpr - sz, bs, bs);
        }
        if (state[4 * g + 3] > 0.5) {
          ctx.globalAlpha = 1;
          ctx.beginPath(); ctx.arc(px * dpr, py * dpr - sz * 0.594, sz * 0.42, 0, 2 * Math.PI);
          ctx.lineWidth = 3 * dpr; ctx.strokeStyle = '#ff2e88'; ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
    }
    opts.onFrame?.();
  }
  const request = () => { if (!frame && !disposed) frame = requestAnimationFrame(draw); };
  function resize() {
    const r = stage.getBoundingClientRect();
    w = Math.max(1, r.width); h = Math.max(1, r.height);
    const d = Math.min(window.devicePixelRatio || 1, 2);
    if (d !== dpr) { dpr = d; tiles.clear(); }
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    request();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(stage);
  async function setLook(l) {
    look = {style: l.style === 'terrain' ? 'terrain' : 'map', night: !!l.night};
    if (look.style === 'terrain' && !P.land) {
      const img = new Image(); img.src = B.base + 'land.webp'; await img.decode();
      const L = B.meta.land;
      P.land = {img, xMin: L.xMin, xMax: L.xMax, yMin: L.yMin, yMax: L.yMax};
    }
    if (look.style === 'map' && !P.game && opts.loadGameMap) P.game = await opts.loadGameMap();
    key = look.style + (look.night ? 'n' : 'd') + ':';
    request();
  }
  const heightAt = (x, y) => terrainZ(B.world.terrain, x, y) ?? 0;
  resize();
  return {
    kind: '2d', canvas,
    setCam(c) { cam = {...c, tilt: 0, bearing: 0}; request(); return cam; },
    get cam() { return cam; },
    setLook, setFlat() {}, setLevel() { request(); },
    setPlaces(pl, atlas) { PL = pl; A = atlas; state = new Float32Array(4 * pl.n); request(); return state; },
    updatePlaces() { request(); },
    project(x, y) { const [px, py] = toScreen(x, y); return [px, py, px > -w * 0.2 && px < w * 1.2 && py > -h * 0.2 && py < h * 1.2]; },
    pickGround(px, py) { const p = toWorld(px, py); return {...p, z: heightAt(p.x, p.y)}; },
    pickPlane(px, py) { return {...toWorld(px, py), z: 0}; },
    heightAt, cell: (x, y) => cellAt(B.ground, x, y),
    request, resize, stats: () => ({calls: 0, tris: 0, tiles: tiles.size}),
    get mpp() { return mppOf(); },
    frame() { draw(); return canvas; },
    dispose() { disposed = true; cancelAnimationFrame(frame); ro.disconnect(); tiles.clear(); canvas.remove(); },
  };
}
