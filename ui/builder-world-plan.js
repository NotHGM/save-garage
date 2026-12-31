// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's real world (builder-world.js), the part without a screen, so node can test it: which tiles are wanted
// round the camera and in which order, what goes when memory runs short, and how the hosted files are read.
//
// The host has <assets>/map/world/manifest.json ("sg-world/1") and, per tile of 128 m (ix = floor(x / 128), iy likewise):
//   m/<ix>_<iy>.bin   the middle tier: ground, buildings and big things as they look from some way off, and where plants stand
//   l/<ix>_<iy>.bin   the same with fewer triangles, for further away
//   n/<ix>_<iy>.bin   the near tier: everything as it looks from close by, and where the shared things (o/) stand
//   f/<bx>_<by>.bin   8 x 8 tiles from kilometres away: only the big buildings, in plain colours
//   g/<ix>_<iy>_<px>.webp  the ground's picture from above, at 256, 512 and 1024 pixels
// and shared by all: o/<aa>/<hash>.bin things, t/<aa>/<hash>.webp pictures, i/<hash>.webp plants seen from eight sides.

export const CELL = 128;
export const tileKey = (ix, iy) => ix + '_' + iy;

// what the page can afford: metres for the tiers, triangles for plants in their real shape, memory in bytes, requests at a time
export const LEVELS = {
  high: {near: 175, keep: 1.18, mid: 430, low: 1150, far: 5200, objects: 1, plants: 95, leaves: 2.6e6, shade: true, memory: 480e6, jobs: 8, ground: [[190, 1024], [460, 512], [1e9, 256]]},
  medium: {near: 95, keep: 1.18, mid: 300, low: 850, far: 3600, objects: 0.75, plants: 55, leaves: 0.9e6, shade: true, memory: 300e6, jobs: 6, ground: [[130, 1024], [330, 512], [1e9, 256]]},
  low: {near: 0, keep: 1.18, mid: 220, low: 600, far: 2200, objects: 0, plants: 0, leaves: 0, shade: false, memory: 160e6, jobs: 4, ground: [[90, 512], [1e9, 256]]},
};

// less reach while the shapes don't fit (k below 1): what is far off gives way first, what is close by only after that
export const tighter = (L, k) => k < 1 ? {...L, low: L.low * Math.max(0.6, k), mid: L.mid * Math.min(1, k / 0.75), near: L.near * Math.min(1, k / 0.75)} : L;

export function readManifest(j) {
  if (j?.format !== 'sg-world/1' || j.cell !== CELL || !j.mid || typeof j.mid !== 'object') throw new Error('world: format');
  const ok = /^-?\d{1,3}_-?\d{1,3}$/, take = o => { const m = new Map(); for (const [k, v] of Object.entries(o || {}).slice(0, 20000)) if (ok.test(k) && v > 0) m.set(k, +v); return m; };
  return {rev: /^[\w-]{1,24}$/.test(j.rev || '') ? j.rev : '0', mid: take(j.mid), low: take(j.low), near: take(j.near), far: take(j.far), detail: Array.isArray(j.detail) ? j.detail.slice(0, 4) : [], plants: j.plants && typeof j.plants === 'object' ? j.plants : {}, water: !!j.water};
}

// how far the camera is from a tile, over the ground and up
export function tileDistance(ix, iy, cam) {
  const x0 = ix * CELL, y0 = iy * CELL, dx = Math.max(x0 - cam.x, 0, cam.x - x0 - CELL), dy = Math.max(y0 - cam.y, 0, cam.y - y0 - CELL);
  return Math.hypot(dx, dy, Math.max(0, cam.h - 25));
}

// the tiles wanted for a camera {x, y, h (over the ground), tx, ty (what it looks at)}, nearest first: [{key, ix, iy, tier, d, order}].
// The tile looked at counts as near as well, so that what one works on is sharp from a little way off
export function wantedTiles(cam, L, M, has = () => false) {
  const out = [], r = Math.max(L.mid, L.low) * L.keep, x0 = Math.floor((cam.x - r) / CELL), x1 = Math.floor((cam.x + r) / CELL), y0 = Math.floor((cam.y - r) / CELL), y1 = Math.floor((cam.y + r) / CELL);
  const look = {x: cam.tx, y: cam.ty, h: 0}, reach = Math.hypot(cam.x - cam.tx, cam.y - cam.ty, cam.h);
  for (let ix = x0; ix <= x1; ix++) for (let iy = y0; iy <= y1; iy++) {
    const key = tileKey(ix, iy);
    if (!M.mid.has(key) && !M.near.has(key)) continue;
    const d = tileDistance(ix, iy, cam), t = tileDistance(ix, iy, look), near = Math.min(d, reach < L.near * 2.2 ? t + reach * 0.45 : 1e9);
    const lim = q => q * (has(key) ? L.keep : 1);
    if (d > lim(Math.max(L.mid, L.low))) continue;
    // straight ahead before the sides and what is behind; the whole place in its middle tier before every small thing close by
    const cx = (ix + 0.5) * CELL - cam.x, cy = (iy + 0.5) * CELL - cam.y, vx = cam.tx - cam.x, vy = cam.ty - cam.y, n = Math.hypot(cx, cy) * Math.hypot(vx, vy), ahead = n > 1 ? (cx * vx + cy * vy) / n : 1;
    if (M.low.has(key) && (d > L.mid * 0.92 || !M.mid.has(key))) out.push({key, ix, iy, tier: 'low', d, order: d * (0.5 - 0.15 * ahead) + 90});
    if (M.mid.has(key) && d <= lim(L.mid)) out.push({key, ix, iy, tier: 'mid', d, order: d * (0.55 - 0.15 * ahead) + 40});
    if (L.near && M.near.has(key) && near <= lim(L.near)) out.push({key, ix, iy, tier: 'near', d: near, order: near * (1.4 - 0.4 * ahead) + 60});
  }
  return out.sort((a, b) => a.order - b.order);
}

// the far blocks of 8 x 8 tiles wanted for a camera, nearest first: [{key, bx, by, d}]
export function wantedBlocks(cam, L, M) {
  const out = [], B = CELL * 8;
  for (const key of M.far.keys()) {
    const [bx, by] = key.split('_').map(Number), d = Math.hypot(Math.max(bx * B - cam.x, 0, cam.x - bx * B - B), Math.max(by * B - cam.y, 0, cam.y - by * B - B));
    if (d <= L.far) out.push({key, bx, by, d});
  }
  return out.sort((a, b) => a.d - b.d);
}

// which held things to let go so that `bytes` fits `limit`: first what nobody wants, longest unseen first; what is in use stays
export function evict(held, limit) {                       // held: [{id, bytes, used (a time), wanted}]
  let sum = 0;
  for (const h of held) sum += h.bytes;
  const go = [];
  if (sum <= limit) return go;
  for (const h of held.filter(x => !x.wanted).sort((a, b) => a.used - b.used)) { if (sum <= limit) break; go.push(h.id); sum -= h.bytes; }
  return go;
}

// which picture of a full pool goes for one of this order: the longest unused that nobody shows, then one sharper than its distance
// needs, then the least important one if it matters far less (far, or the two would push each other out for ever)
export const matters = order => order * 1.6 + 60;
export function spareOf(held, side, order) {
  let old = null, last = null;
  for (const e of held) {
    if (e.pinned) continue;
    const kind = e.uses <= 0 ? 0 : e.want && e.want < side && side > 128 ? 1 : 2;
    if (kind === 2) { if (e.order > matters(order) && (!last || e.order > last.order)) last = e; }
    else if (!old || kind < old.kind || kind === old.kind && e.used < old.e.used) old = {kind, e};
  }
  return old ? old.e : last;
}

// how many pixels of a picture's side are worth having: all of them close by, then half, then a quarter
export const pictureSide = (side, d, [full, half]) => side < 256 || d <= full ? side : Math.max(128, d <= half ? side / 2 : side / 4);

export const groundSize = (d, L) => L.ground.find(([far]) => d <= far)[1];

// ---- a hosted .bin, unpacked: u32 length, JSON header, then one stream per column (differences to the vertex before it; low
// bytes first, then high bytes), the triangles (distance to the highest vertex seen), and what is left (`rest`).
// A generator: it gives the page a moment after each piece of work
export function* readBin(buf, base = 0) {
  if (!(buf instanceof ArrayBuffer) || buf.byteLength < 8) throw new Error('world: a short file');
  const hl = new DataView(buf).getUint32(0, true);
  if (hl > 4e6 || hl + 4 > buf.byteLength) throw new Error('world: a broken file');
  const h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hl))), n = h.nv | 0, m = h.ni | 0;
  let at = 4 + hl;
  if (h.v !== 1 || n < 0 || m < 0 || m % 3 || at + n * 18 + m * 3 > buf.byteLength) throw new Error('world: a broken file');
  const u8 = new Uint8Array(buf), pos = new Uint16Array(n * 4), uv = new Int16Array(n * 2), nrm = new Int8Array(n * 4), col = new Uint8Array(n * 4);
  for (let c = 0; c < 6; c++) {
    let l = 0;
    const hi = at + n, o = c < 4 ? pos : uv, st = c < 4 ? 4 : 2, k = c < 4 ? c : c - 4, add = c === 3 ? base : 0;
    for (let i = 0; i < n; i++) { const z = u8[at + i] | u8[hi + i] << 8; l = l + ((z >>> 1) ^ -(z & 1)) << 16 >> 16; o[i * st + k] = l + add; }
    at += 2 * n;
    yield;
  }
  for (let c = 0; c < 6; c++) { let l = 0; const o = c < 2 ? nrm : col, k = c < 2 ? c : c - 2; for (let i = 0; i < n; i++) o[i * 4 + k] = l = l + u8[at + i] & 255; at += n; }
  yield;
  const idx = n > 65535 ? new Uint32Array(m) : new Uint16Array(m);
  let hw = 0;
  for (let i = 0; i < m; i++) { const d = u8[at + i] | u8[at + m + i] << 8 | u8[at + 2 * m + i] << 16, v = hw - d; if (v < 0 || v >= n) throw new Error('world: a broken file'); if (d === 0) hw++; idx[i] = v; }
  at += 3 * m;
  return {h, pos, uv, nrm, col, idx, rest: buf.slice(at)};
}

// ---- a height field of what one sees from above, for a tile: 1 m cells, the highest level surface under `roof`
export function rayTriangles(o, d, pos, idx, first, count, st, far) {     // the nearest hit along a ray (in the mesh's own units), or null
  let best = far, hit = -1;
  for (let i = first; i < first + count; i += 3) {
    const a = idx[i] * st, b = idx[i + 1] * st, c = idx[i + 2] * st;
    const ax = pos[a], ay = pos[a + 1], az = pos[a + 2], ex = pos[b] - ax, ey = pos[b + 1] - ay, ez = pos[b + 2] - az, fx = pos[c] - ax, fy = pos[c + 1] - ay, fz = pos[c + 2] - az;
    const px = d[1] * fz - d[2] * fy, py = d[2] * fx - d[0] * fz, pz = d[0] * fy - d[1] * fx, det = ex * px + ey * py + ez * pz;
    if (det === 0) continue;
    const inv = 1 / det, sx = o[0] - ax, sy = o[1] - ay, sz = o[2] - az, u = (sx * px + sy * py + sz * pz) * inv;
    if (u < 0 || u > 1) continue;
    const qx = sy * ez - sz * ey, qy = sz * ex - sx * ez, qz = sx * ey - sy * ex, v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv;
    if (v < 0 || u + v > 1) continue;
    const t = (fx * qx + fy * qy + fz * qz) * inv;
    if (t > 1e-6 && t < best) { best = t; hit = i; }
  }
  return hit < 0 ? null : {t: best, i: hit};
}

// ---- what this computer can do. g: {gpu (the card's name), software, layers (texture array layers), float (textures of floats
// in the vertex shader), narrow, coarse, memory (GB, as the browser says)}. 'none': the shaders can't run; 'weak': drawn by the
// processor, so only when asked for (then as 'low')
export function chooseLevel(g) {
  const n = String(g.gpu || '');
  if (!(g.layers >= 256)) return 'none';
  if (g.software || /swiftshader|llvmpipe|softpipe|software|basic render/i.test(n)) return 'weak';
  if (g.coarse && g.narrow || /mali|adreno|powervr|videocore|tegra/i.test(n) || g.memory <= 2) return 'low';
  if (g.coarse || g.memory <= 4 || /\b(u?hd graphics|iris|vega \d|gma|radeon graphics|radeon\(tm\) graphics)\b/i.test(n)) return 'medium';
  return /nvidia|geforce|rtx|gtx|quadro|radeon|amd|\barc\b|apple/i.test(n) ? 'high' : 'medium';
}
export const lower = level => level === 'high' ? 'medium' : level === 'medium' ? 'low' : null;
// frames that take too long while the camera moves: push(ms) is true when it is time for a lower level
export function slowness(limit = 55, most = 26) {
  let bad = 0;
  return ms => { bad = Math.max(0, bad + (ms > limit ? 1 : -1)); if (bad < most) return false; bad = 0; return true; };
}
