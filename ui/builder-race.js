// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's races and test drive (an ES module without three.js, so node can run it): a track through
// checkpoints, a simple car that drives on the ground and on what is placed, and drivers that follow the track.
// Everything is in the game's metres, z up, headings in degrees with 0 north and 90 west, as the builder has them.
//
// It is an arcade car for trying a build out, not the game's own physics: a car keeps its speed over a bend in the road,
// flies when the road ends, and holds in a loop as long as it is fast enough. Traffic, trees and buildings aren't there.
//
// makeWorld({floor, items, boxOf})   what can be driven on
// makeTrack(points, closed)          the line through the checkpoints
// createRace({world, track, laps, width, cars, start})   the cars and the race; step(seconds, input) moves it on

import {RAD, matrix, moved} from './builder-pieces.js';

const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = a => Math.hypot(a[0], a[1], a[2]);
const unit = a => { const n = len(a) || 1; return [a[0] / n, a[1] / n, a[2] / n]; }, clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const flat = (a, n) => add(a, n, -dot(a, n));             // the part of a along a surface with the normal n
const UP = [0, 0, 1];
export const headingOf = (a, b) => Math.atan2(-(b[0] - a[0]), b[1] - a[1]) / RAD;
const ahead = h => [-Math.sin(h * RAD), Math.cos(h * RAD), 0];

// ---------------------------------------------------------------------------------------------------------- the world
// the solid parts of a thing: a box, and for what isn't one the parts that are
const THROUGH = /^(flag|cone|balloon|race_marker|parasol|race_bale|bollard|blimp$|streetlight|floodlight)/;
export function solids(k, b) {
  if (THROUGH.test(k)) return [];
  if (/^(race_arch|statue_arch)$/.test(k)) { const w = (b[3] - b[0]) * 0.11; return [{b: [b[0], b[1], b[2], b[0] + w, b[4], b[5]]}, {b: [b[3] - w, b[1], b[2], b[3], b[4], b[5]]}]; }
  if (k === 'container_tunnel') return [{b: [b[0], b[1], b[2], b[0] + 0.15, b[4], b[5]]}, {b: [b[3] - 0.15, b[1], b[2], b[3], b[4], b[5]]}, {b: [b[0], b[1], b[5] - 0.15, b[3], b[4], b[5]]}];
  if (/^boat_ramp/.test(k)) {                             // up to the north, from the bottom of its box to the top
    const l = b[4] - b[1], h = b[5] - b[2] - 0.15, a = Math.atan2(h, l) / RAD, m = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2] + 0.05 + h / 2], w = (b[3] - b[0]) / 2, s = Math.hypot(l, h) / 2;
    return [{b: [-w, -s, -0.3, w, s, 0], p: m, r: [a, 0, 0]}];
  }
  return [{b}];
}
// the ground's height between its measured points, every 8 m; a step of more than 3 m stays one
export function smooth(floor) {
  const kept = new Map(), at = (i, j) => { const k = i * 100003 + j; let z = kept.get(k); if (z === undefined) { z = floor(i * 8 + 4, j * 8 + 4); if (kept.size > 60000) kept.clear(); kept.set(k, z); } return z; };
  return (x, y) => {
    const fx = (x - 4) / 8, fy = (y - 4) / 8, i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j, a = at(i, j), b = at(i + 1, j), c = at(i, j + 1), d = at(i + 1, j + 1);
    if (Math.max(a, b, c, d) - Math.min(a, b, c, d) > 3) return u < 0.5 ? (v < 0.5 ? a : c) : v < 0.5 ? b : d;
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
  };
}
export function makeWorld({floor, items = [], boxOf}) {
  const ground = smooth(floor), boxes = [];
  for (const it of items) for (const s of solids(it.k, boxOf(it.k))) {
    let p = it.p, m = matrix(it.r);
    if (s.p) { const q = matrix(s.r); p = moved(it.p, it.r, s.p); m = m.map(row => [0, 1, 2].map(j => row[0] * q[0][j] + row[1] * q[1][j] + row[2] * q[2][j])); }
    const [x0, y0, z0, x1, y1, z1] = s.b, mid = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2];
    boxes.push({p, m, b: s.b, c: m.map((r, i) => p[i] + r[0] * mid[0] + r[1] * mid[1] + r[2] * mid[2]), far: Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2});
  }
  // the first box a ray from o along d (a unit vector) enters within max metres: {t, n}
  function hit(o, d, max) {
    let best = null;
    for (const B of boxes) {
      const q = [o[0] - B.c[0], o[1] - B.c[1], o[2] - B.c[2]];
      if (Math.abs(q[0]) > B.far + max || Math.abs(q[1]) > B.far + max || Math.abs(q[2]) > B.far + max) continue;
      const w = [o[0] - B.p[0], o[1] - B.p[1], o[2] - B.p[2]];
      let t0 = -Infinity, t1 = Infinity, axis = -1, side = 0;
      for (let i = 0; i < 3; i++) {
        const lo = B.m[0][i] * w[0] + B.m[1][i] * w[1] + B.m[2][i] * w[2], ld = B.m[0][i] * d[0] + B.m[1][i] * d[1] + B.m[2][i] * d[2];
        if (Math.abs(ld) < 1e-9) { if (lo < B.b[i] || lo > B.b[i + 3]) { t0 = Infinity; break; } continue; }
        const a = (B.b[i] - lo) / ld, b = (B.b[i + 3] - lo) / ld, near = Math.min(a, b);
        if (near > t0) { t0 = near; axis = i; side = ld > 0 ? -1 : 1; }
        t1 = Math.min(t1, Math.max(a, b));
      }
      if (t0 > t1 || t0 < 0 || t0 > max || (best && best.t <= t0)) continue;
      best = {t: t0, n: [B.m[0][axis] * side, B.m[1][axis] * side, B.m[2][axis] * side], box: true};
    }
    return best;
  }
  const slope = (x, y) => unit([(ground(x - 1, y) - ground(x + 1, y)) / 2, (ground(x, y - 1) - ground(x, y + 1)) / 2, 1]);
  // what is under a car: the first of the boxes and the ground
  function under(o, d, max) {
    const h = hit(o, d, max);
    if (d[2] > -0.15) return h;
    let t = (o[2] - ground(o[0], o[1])) / -d[2];
    for (let i = 0; i < 2 && t > 0; i++) t = (o[2] - ground(o[0] + d[0] * t, o[1] + d[1] * t)) / -d[2];
    t = Math.max(0, t);
    return t <= max && (!h || t < h.t) ? {t, n: slope(o[0], o[1])} : h;
  }
  return {ground, hit, under, boxes};
}

// ---------------------------------------------------------------------------------------------------------- the track
// A smooth line through the checkpoints, a point every 3 m: {pts: [{p, s, h}], length, gates: [the point of each
// checkpoint], heads: [the heading there], closed}
export function makeTrack(points, closed) {
  const n = points.length, P = i => points[closed ? (i % n + n) % n : clamp(i, 0, n - 1)], pts = [], gates = [];
  if (n < 2) return {pts: points.map(p => ({p: [...p], s: 0, h: 0})), length: 0, gates: points.map(() => 0), heads: points.map(() => 0), closed: false};
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const a = P(i - 1), b = P(i), c = P(i + 1), d = P(i + 2), L = Math.max(0.1, len(add(c, b, -1))), k = Math.max(1, Math.round(L / 3));
    // the tangents as long as the step they belong to, so a long straight next to a short bend doesn't swing out
    const tan = (p, q, r) => { const u = len(add(q, p, -1)), v = len(add(r, q, -1)); if (u < 0.01 || v < 0.01) return add(r, p, -1).map(x => x * L / Math.max(0.01, u + v)); return [0, 1, 2].map(j => ((q[j] - p[j]) / u * v + (r[j] - q[j]) / v * u) / (u + v) * L); };
    const m0 = tan(a, b, c), m1 = tan(b, c, d);
    gates.push(pts.length);
    for (let q = 0; q < k; q++) {
      const t = q / k, t2 = t * t, t3 = t2 * t;
      pts.push({p: [0, 1, 2].map(j => (2 * t3 - 3 * t2 + 1) * b[j] + (t3 - 2 * t2 + t) * m0[j] + (-2 * t3 + 3 * t2) * c[j] + (t3 - t2) * m1[j]), s: 0, h: 0});
    }
  }
  if (!closed) { gates.push(pts.length); pts.push({p: [...points[n - 1]], s: 0, h: 0}); }
  let s = 0;
  pts.forEach((x, i) => { if (i) s += len(add(x.p, pts[i - 1].p, -1)); x.s = s; });
  const N = pts.length;
  pts.forEach((x, i) => { const a = pts[closed ? (i - 1 + N) % N : Math.max(0, i - 1)].p, b = pts[closed ? (i + 1) % N : Math.min(N - 1, i + 1)].p; x.h = headingOf(a, b); });
  return {pts, gates, closed, length: closed ? s + len(add(pts[0].p, pts[N - 1].p, -1)) : s, heads: gates.map(g => pts[g].h)};
}
// where n cars stand behind the start, two next to each other, the last place first: [{p, h}]
export function grid(track, n, width = 12) {
  const g = track.pts[track.gates[0]], f = ahead(g.h), r = [f[1], -f[0], 0], side = Math.min(2.6, width / 4), out = [];
  for (let i = 0; i < n; i++) {
    const back = 6 + Math.floor(i / 2) * 7.5 + (i % 2) * 2.5;
    out.push({p: add(add(g.p, f, -back), r, (i % 2 ? 1 : -1) * side), h: g.h});
  }
  return out;
}

// ------------------------------------------------------------------------------------------------------------ the car
const G = 9.81, HIGH = 1;                                 // HIGH: how far above the wheels it feels for the road from
export const LEVELS = {easy: 0.72, medium: 0.88, hard: 1.04};
export function makeCar(at, more = {}) {
  const f = ahead(at.h || 0);
  return {p: [...at.p], v: [0, 0, 0], f, u: [...UP], on: false, steer: 0, top: 62, pull: 11.5, crash: 0, ...more};
}
const turnTo = (a, b, k) => unit([a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]);
// one small step: input {gas -1..1, steer -1 (right)..1 (left), hand}
export function moveCar(c, input, world, dt) {
  const r = cross(c.f, c.u);
  c.steer += clamp(input.steer - c.steer, -dt * 6, dt * 6);
  let s = dot(c.v, c.f);
  if (c.on) {
    const gas = input.gas;
    let a = 0;
    if (gas > 0) a = s < -0.5 ? 16 : c.pull * gas * Math.max(0, 1 - Math.max(0, s) / c.top) ** 0.7;
    else if (gas < 0) a = s > 0.5 ? 17 * gas : 6 * gas * Math.max(0, 1 + s / 14);
    c.v = add(c.v, c.f, a * dt);
    const side = dot(c.v, r), hold = Math.min(1, (input.hand ? 1.6 : 9) * dt);
    c.v = add(c.v, r, -side * hold);
    const slow = (input.hand ? 5 : 0.35) + (gas ? 0 : 1.2);
    s = dot(c.v, c.f);
    c.v = add(c.v, c.f, -Math.sign(s) * Math.min(Math.abs(s), slow * dt));
    const w = Math.sign(s) * Math.min(Math.abs(s) / 5.5, (input.hand ? 26 : 17) / Math.max(1, Math.abs(s))) * c.steer * dt;
    c.f = unit(add(c.f, r, -w));                          // left is against r
  } else {
    c.f = unit(add(c.f, r, -input.steer * 0.9 * dt));     // a little say in the air
  }
  c.v[2] -= G * dt;
  c.v = c.v.map(x => x * (1 - 0.004 * dt * Math.min(80, len(c.v)) * 0.25));
  c.p = add(c.p, c.v, dt);

  // the road under it
  const o = add(c.p, c.u, HIGH), down = c.u.map(x => -x), h = world.under(o, down, HIGH + (c.on ? 0.45 : 0.03));
  const was = c.on;
  c.on = false;
  if (h && dot(h.n, c.u) > 0.35) {
    const gap = h.t - HIGH, out = dot(c.v, h.n), above = h.n[2] > 0.25;
    if (gap <= 0.01 || (was && above && out < 1.6)) {     // touching, or a dip it follows: the crest of a ramp lets go
      const along = flat(c.v, h.n), sp = len(c.v), al = len(along);
      if (out < 0) { if (was && al > sp * 0.8) c.v = along.map(x => x * sp / al); else { c.crash = Math.max(c.crash, -out); c.v = along; } }
      else if (above) c.v = along;
      c.p = add(o, down, h.t);
      c.u = turnTo(c.u, h.n, Math.min(1, dt * 18));
      c.on = true;
    } else c.on = was && gap < 0.4;                       // over a loop's top: still near enough to steer
  } else if (world.ground(c.p[0], c.p[1]) > c.p[2] + 0.05) {        // under the ground by its side: put back on it
    c.p[2] = world.ground(c.p[0], c.p[1]); c.v[2] = Math.max(0, c.v[2]); c.u = turnTo(c.u, UP, 0.2);
  }
  if (!c.on) {                                            // in the air it comes back onto its wheels, nose along its way
    const sp = len(c.v);
    if (sp > 6 && dot(c.v, c.f) > 0) c.f = turnTo(c.f, unit(c.v), Math.min(1, dt * 0.9));
    const level = unit(flat(UP, c.f));
    c.u = turnTo(c.u, dot(level, c.u) < -0.95 ? r : level, Math.min(1, dt * 2.2));
  }
  c.f = unit(flat(c.f, c.u));

  // walls: in front, behind and at both sides
  s = dot(c.v, c.f);
  const m = add(c.p, c.u, 0.65), side = cross(c.f, c.u);
  for (const [d, reach] of [[c.f.map(x => x * (s < 0 ? -1 : 1)), 2.3 + Math.abs(s) * dt], [side, 1], [side.map(x => -x), 1]]) {
    const w = world.hit(m, d, reach);
    if (!w || Math.abs(dot(w.n, c.u)) > 0.55) continue;
    c.p = add(c.p, d, w.t - reach);
    const into = dot(c.v, w.n);
    if (into < 0) { c.crash = Math.max(c.crash, -into); c.v = add(c.v, w.n, -into * 1.15); }
  }
  c.crash *= 1 - Math.min(1, dt * 4);
}

// ------------------------------------------------------------------------------------------------------- the drivers
function nearest(track, p, from) {                         // how far along the track, looking a little back and well ahead
  const N = track.pts.length;
  let best = from, d = Infinity;
  for (let k = -6; k <= 45; k++) {
    const i = track.closed ? ((from + k) % N + N) % N : from + k;
    if (i < 0 || i >= N) continue;
    const e = len(add(track.pts[i].p, p, -1)) + (k > 25 ? 4 : 0);
    if (e < d) { d = e; best = i; }
  }
  return best;
}
export function drive(c, track, skill) {
  const N = track.pts.length, at = i => track.pts[track.closed ? i % N : Math.min(N - 1, i)];
  c.i = nearest(track, c.p, c.i || 0);
  const s = Math.max(0, dot(c.v, c.f)), look = Math.round(clamp(7 + s * 0.55, 8, 34) / 3), t = at(c.i + look);
  const f = ahead(t.h), aim = add(t.p, [f[1], -f[0], 0], (c.lane || 0));
  const d = add(aim, c.p, -1), fl = unit([c.f[0], c.f[1], 0]), err = Math.atan2(fl[0] * d[1] - fl[1] * d[0], fl[0] * d[0] + fl[1] * d[1]);
  // as fast as the bends within braking distance allow
  let fast = c.top * skill;
  for (let k = 3; k < 40; k += 3) {
    const a = at(c.i + k), b = at(c.i + k + 3), bend = Math.abs(((b.h - a.h + 540) % 360) - 180) * RAD / Math.max(3, len(add(b.p, a.p, -1)));
    const corner = Math.sqrt(13 * skill / Math.max(bend, 1e-4));
    fast = Math.min(fast, Math.sqrt(corner * corner + 2 * 9 * k * 3));
  }
  const upright = c.u[2] > 0.5;
  return {gas: s > fast + 1 ? -0.8 : s > fast ? 0 : 1, steer: upright ? clamp(err * 2.6, -1, 1) : 0, hand: false};
}

// ---------------------------------------------------------------------------------------------------------- the race
// cars: [{id, player, skill}]; the player's is driven by step's input. Without a track it is only a drive from start.
export function createRace({world, track = null, laps = 1, width = 12, cars, start = null, count = 3}) {
  const total = track ? (track.closed ? laps * track.gates.length : track.gates.length - 1) : 0, places = track ? grid(track, cars.length, width) : null;
  const list = cars.map((x, i) => {
    const at = track ? places[i] : start, o = [...at.p], h = world.under([o[0], o[1], o[2] + 3], [0, 0, -1], 40);
    if (h) o[2] += 3 - h.t;
    const c = makeCar({p: o, h: at.h}, {id: x.id, player: !!x.player, skill: x.skill || 1, i: track ? track.gates[0] : 0, lane: track && !x.player ? (i % 2 ? 1 : -1) * Math.min(1.6, width / 8) : 0, home: {p: o, h: at.h}, next: 0, done: 0, end: null, still: 0});
    c.top *= x.skill && !x.player ? clamp(0.8 + (x.skill - 0.7) * 0.6, 0.7, 1.05) : 1;
    return c;
  });
  const R = {cars: list, time: -count, total, laps, finished: false, player: list.find(c => c.player) || null};
  // past checkpoint g of the lap: through the plane of it, near its middle
  const through = (c, g, was) => {
    const x = track.pts[track.gates[g]], f = ahead(x.h), q = add(c.p, x.p, -1), w = add(was, x.p, -1);
    return dot(w, f) <= 0 && dot(q, f) > 0 && Math.hypot(q[0], q[1]) < width * 0.75 + 4 && Math.abs(q[2]) < 14;
  };
  // back to the last checkpoint it passed. A driver takes it slower after that, and is let past the place it fails at
  // three times, so a race always ends
  const back = c => {
    if (!c.player && track) {
      c.fails = c.failed === c.done ? (c.fails || 0) + 1 : 1; c.failed = c.done; c.care = Math.max(0.55, (c.care || 1) * 0.9);
      if (c.fails > 3) { c.done++; c.next = (c.next + 1) % track.gates.length; if (c.done > total) c.end = R.time; }
    }
    let at = c.home;
    if (track && c.done) { const g = track.gates[(c.done - 1) % track.gates.length], x = track.pts[g]; at = {p: add(x.p, [0, 0, 1], 0.3), h: x.h}; c.i = g; }
    Object.assign(c, {p: [...at.p], v: [0, 0, 0], f: ahead(at.h), u: [...UP], on: false, still: 0, steer: 0});
  };
  // the first crossing of the start line only opens the race; after that every checkpoint counts
  function tick(dt, input) {
    R.time += dt;
    const go = R.time >= 0;
    for (const c of list) {
      const was = c.p, use = !go || c.end !== null ? {gas: c.end !== null && dot(c.v, c.f) > 1 ? -0.7 : 0, steer: 0, hand: !go} : c.player ? input : drive(c, track, c.skill * (c.care || 1));
      moveCar(c, use, world, dt);
      if (!track || c.end !== null) continue;
      c.i = nearest(track, c.p, c.i);
      if (through(c, c.next, was)) {
        c.done++; c.next = (c.next + 1) % track.gates.length;
        if (c.done > total) c.end = R.time;
      }
      if (go && !c.player) {
        c.still = len(c.v) < 2.5 ? c.still + dt : 0;
        const low = c.p[2] < track.pts[c.i].p[2] - 12, lost = Math.hypot(c.p[0] - track.pts[c.i].p[0], c.p[1] - track.pts[c.i].p[1]) > width + 45;
        // well past a checkpoint without going through it: it would drive on for ever, so it takes that part again
        const N = track.pts.length, past = track.closed ? (c.i - track.gates[c.next] + N) % N : c.i - track.gates[c.next], missed = past > 12 && past < N / 2;
        if (c.still > 2.5 || low || lost || missed) back(c);
      } else if (go && c.p[2] < track.pts[c.i].p[2] - 30) back(c);
    }
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {   // cars don't drive through each other
      const a = list[i], b = list[j], d = add(b.p, a.p, -1), n = len(d);
      if (n > 2.6 || n < 0.01) continue;
      const u = d.map(x => x / n), k = (2.6 - n) / 2, v = dot(add(b.v, a.v, -1), u);
      a.p = add(a.p, [u[0], u[1], 0], -k); b.p = add(b.p, [u[0], u[1], 0], k);
      if (v < 0) { a.v = add(a.v, u, v * 0.55); b.v = add(b.v, u, -v * 0.55); }
    }
  }
  let rest = 0;
  R.step = (seconds, input) => {
    rest = Math.min(0.25, rest + seconds);
    while (rest >= 1 / 120) { tick(1 / 120, input); rest -= 1 / 120; }
    if (R.player && R.player.end !== null) R.finished = true;
    return R;
  };
  R.back = () => { if (R.player) back(R.player); };
  const far = c => c.end !== null ? 1e9 - c.end : c.done * 1e5 - (track ? len(add(track.pts[track.gates[c.next]].p, c.p, -1)) : 0);
  R.order = () => [...list].sort((a, b) => far(b) - far(a));
  R.place = c => 1 + list.filter(x => x !== c && far(x) > far(c)).length;
  R.lap = c => track ? clamp(Math.ceil(c.done / track.gates.length) || 1, 1, laps) : 1;
  return R;
}
