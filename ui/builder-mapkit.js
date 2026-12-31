// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// What the ready maps are drawn with (an ES module without three.js, so node can run it): vehicles standing on their
// wheels, ramps, and roads made of containers laid like a pencil line. builder-maps.js and builder-maps-more.js use it.

import {RAD, wrap, moved, topAt, LONG} from './builder-pieces.js';

export const CAR = {super: 'v:4ee74355', sport: 'v:c1e908d2', muscle: 'v:734c5e50', buggy: 'v:fe6d9e0b', dirt: 'v:2ef89e46', bus: 'v:f57463bb', jeep: 'v:f8c2e0e7', bike: 'v:4e4efe36', old: 'v:d7278283', van: 'v:afbb2ca4', truck: 'v:35ed670b', fast: 'v:7b8ab45f', heli: 'v:ebc24df2',
  monster: 'v:49863e9c', lorry: 'v:21eee87d', dump: 'v:810369e2', tractor: 'v:843b73de', caddy: 'v:44623884', quad: 'v:11cbc051', bmx: 'v:43779c54', taxi: 'v:a7ede74d', drift: 'v:7836ce2f', drag: 'v:cf37bcc3', kit: 'v:070da056',
  chopper: 'v:9d0450ca', dodo: 'v:ca495705', duster: 'v:39d6779e', jet: 'v:b39b0ae6', taco: 'v:744ca80d', lowrider: 'v:cb84df29'};
// vehicles stand on the height they are given by the middle of the car: how far that is above their wheels
export const RIDE = {[CAR.super]: 0.3, [CAR.sport]: 0.6, [CAR.muscle]: 0.4, [CAR.buggy]: 0.6, [CAR.dirt]: 0.5, [CAR.bus]: 0.9, [CAR.jeep]: 0.7, [CAR.bike]: 0.5, [CAR.old]: 0.5, [CAR.van]: 0.8, [CAR.truck]: 0.8, [CAR.fast]: 0.5, [CAR.heli]: 0.7,
  [CAR.monster]: 1.3, [CAR.lorry]: 1.15, [CAR.dump]: 1.35, [CAR.tractor]: 1.2, [CAR.caddy]: 0.4, [CAR.quad]: 0.65, [CAR.bmx]: 0.4, [CAR.taxi]: 0.6, [CAR.drift]: 0.5, [CAR.drag]: 0.4, [CAR.kit]: 0.4, [CAR.chopper]: 0.8,
  [CAR.dodo]: 1.7, [CAR.duster]: 1.7, [CAR.jet]: 1.5, [CAR.taco]: 0.9, [CAR.lowrider]: 0.4};
export const car = (k, x, y, z = 0, h = 0, fixed = false) => ({k, p: [x, y, z + RIDE[k] + 0.03], r: [0, 0, h], f: fixed});
export const put = (k, x, y, z = 0, h = 0) => ({k, p: [x, y, z], r: [0, 0, h], f: true});
export const kicker = (x, y, h = 0, wide = true) => put(wide ? 'boat_ramp_long' : 'boat_ramp', x, y, 1.22, h);      // its box begins 1.22 m below its own zero
export const at = (items, x, y, z = 0) => items.map(i => ({...i, p: [i.p[0] + x, i.p[1] + y, i.p[2] + z]}));
// a thing of several parts keeps its shape on uneven ground: it stands on the height at x, y
export const on = (items, x, y) => items.map(i => ({...i, o: [x, y]}));
export const flip = items => items.map(i => ({...i, p: [-i.p[0], -i.p[1], i.p[2]], r: [i.r[0], i.r[1], wrap(i.r[2] + 180)]}));   // the same thing coming the other way

export const mirror = items => items.map(i => ({...i, p: [-i.p[0], i.p[1], i.p[2]], r: [i.r[0], -i.r[1], wrap(-i.r[2])]}));   // left for right
export const spun = (items, a) => items.map(i => ({...i, p: moved([0, 0, 0], [0, 0, a], i.p), r: [i.r[0], i.r[1], wrap(i.r[2] + a)]}));    // the whole thing turned

// other containers of the same size, for the colour: `each` that many in a row before the next one
export const BLACK = 'container_line', WHITE = 'container_long_d', ORANGE = 'container_plain_c';
export const dye = (items, ks, each = 1) => { let n = 0; return items.map(i => i.k === LONG.k ? {...i, k: ks[Math.floor(n++ / each) % ks.length]} : i); };

// A road of containers laid like a pencil line: go(n) lays n more, turn and climb change its way by degrees for each
// one laid after that, gap(m) leaves a hole, rise(m) climbs or drops that far and is level again after it. wide
// containers next to each other.
export function road(p, heading, {box = LONG, wide = 2, slope = 0} = {}) {
  let q = [...p], h = heading, a = slope, dh = 0, da = 0;
  const items = [], line = [[...p]], R = {items, line,
    turn(d) { dh = d; return R; }, climb(d) { da = d; return R; }, slope(d) { a = d; return R; },
    go(n) {
      for (let i = 0; i < n; i++) {
        h += dh; a += da;
        const f = moved([0, 0, 0], [a, 0, h], [0, 1, 0]), short = dh ? Math.tan(Math.abs(dh) * RAD / 2) * box.w * wide / 2 * 2 : 0;
        const from = q.map((v, j) => v - f[j] * short);   // the outside of a bend stays closed
        for (let j = 0; j < wide; j++) items.push(topAt(box, moved(from, [a, 0, h], [(j - (wide - 1) / 2) * box.w, box.l / 2, 0]), [a, 0, wrap(h)]));
        q = from.map((v, j) => v + f[j] * box.l);
        line.push([...q]);
      }
      return R;
    },
    gap(m, drop = 0) { const f = moved([0, 0, 0], [0, 0, h], [0, 1, 0]); q = q.map((v, j) => v + f[j] * m - (j === 2 ? drop : 0)); line.push([...q]); return R; },
    rise(m, steep = 16) {
      const s = Math.sign(m), ease = 2 * box.l * Math.sin(8 * RAD), n = Math.max(1, Math.ceil((Math.abs(m) - ease) / (box.l * Math.sin(steep * RAD))));
      R.turn(0).climb(0).slope(8 * s).go(1).slope(s * Math.asin(Math.max(0.02, Math.abs(m) - ease) / (box.l * n)) / RAD).go(n).slope(8 * s).go(1);
      return R.slope(0);
    },
    get end() { return [...q]; }, get heading() { return h; }};
  return R;
}
export const at2 = (line, y) => line.map(p => [p[0], p[1] + y, p[2]]);
export const every = (line, n) => line.filter((_, i) => i % n === 0 || i === line.length - 1);

// barriers on both edges of a road, from the points of its line
export function rails(line, half, k = 'barrier_long', l = 6.1) {
  const out = [];
  for (let i = 1; i < line.length; i++) {
    const a = line[i - 1], b = line[i], d = b.map((v, j) => v - a[j]), n = Math.hypot(...d), flat = Math.hypot(d[0], d[1]), h = Math.atan2(-d[0], d[1]) / RAD, s = Math.asin(d[2] / n) / RAD, c = Math.max(1, Math.round(n / l));
    for (let j = 0; j < c; j++) for (const e of [-half, half]) {
      const t = (j + 0.5) / c;
      // the barrier lies along x, so its slope is a turn round its own y
      out.push({k, p: [a[0] + d[0] * t + d[1] / flat * e, a[1] + d[1] * t - d[0] / flat * e, a[2] + d[2] * t], r: [0, -s, wrap(h + 90)], f: true});
    }
  }
  return out;
}
// three rows of containers leaning more and more, round a bend to the left with the middle at -R, 0
export function bank(R, n, {from = 0, to = 180, rows = [[1.25, 0.35, 16], [3.55, 1.6, 40], [5.15, 3.5, 60]], box = LONG} = {}) {
  const items = [];
  for (let i = 0; i < n; i++) {
    const a = from + (to - from) * (i + 0.5) / n, s = Math.sin(a * RAD), c = Math.cos(a * RAD);
    for (const [d, z, lean] of rows) items.push(topAt(box, [-R + (R + d) * c, (R + d) * s, z], [0, -lean, wrap(a)]));
  }
  return items;
}
// tyre stacks at the checkpoints of a lap, a longer row on the outside of a bend
export function kerbs(gates, {side = 8, k = 'tyre_straight', l = 5.2, skip = [0]} = {}) {
  const c = gates.reduce((s, g) => [s[0] + g[0] / gates.length, s[1] + g[1] / gates.length], [0, 0]), out = [];
  gates.forEach((g, i) => {
    if (skip.includes(i)) return;
    const a = gates[(i - 1 + gates.length) % gates.length], b = gates[(i + 1) % gates.length], h = Math.atan2(-(b[0] - a[0]), b[1] - a[1]) / RAD, f = [-Math.sin(h * RAD), Math.cos(h * RAD)];
    for (const s of [-1, 1]) {
      const x = g[0] + f[1] * side * s, y = g[1] - f[0] * side * s;
      for (const d of s * ((x - c[0]) * f[1] - (y - c[1]) * f[0]) > 0 ? [-l, 0, l] : [0]) out.push(put(k, x + f[0] * d, y + f[1] * d, 0, h + 90));
    }
  });
  return out;
}
export const row = (n, make) => Array.from({length: n}, (_, i) => make(i)).flat();
