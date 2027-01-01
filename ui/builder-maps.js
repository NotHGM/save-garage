// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's ready stunt maps (an ES module without three.js, so node can run it), made for Save Garage out of
// the objects a save can hold. Each is drawn round 0, 0 with the ground at 0 and its way north, and then turned and put
// where it belongs: at {x, y, heading, z}, z above the ground there (or above the sea with `sky`).
//
// MAPS[id] = {name, note, kind ('stunt' or 'race'), at, make()}, make() giving {items, start, gates, closed, laps, width}:
// start is where the player stands, gates the checkpoints of its race and test drive. placeMap(id, floor) turns it into
// the map's own numbers.
//
// THE PLAYER STARTS ON THE GROUND: a save that asks for a height loads the player on the nearest ground instead (tests
// in the game, 28 Dec 2026: Sky road 160 m over the bay put him on the little island below it, a roof on the street in
// front). So a map with a deck starts at the bottom of a way up, and one in the sky over the sea off the beach.
//
// AND SELDOM ON THE SPOT ITSELF (two rounds of tests on a PC, 1 Jan 2027): every start was moved to a street, a pavement
// or the player's own car near the place, from a few metres (the field, the beach) to about 420 m (the apron: the
// terminal). The little island had no street at all, so nobody reached the helicopter waiting there. That is why the sky
// maps' helicopter stands on the sand by the beach park (PAD), and why no map stands on the airfield in the Keys any
// more: that is a military base, and its soldiers end a visit within seconds.

import {RAD, r2, r3, wrap, moved, curve, topAt, LONG, SHORT, PIECES} from './builder-pieces.js';
import {CAR, RIDE, car, put, kicker, at, on, flip, BLACK, WHITE, ORANGE, dye, road, at2, every} from './builder-mapkit.js';
import {MORE} from './builder-maps-more.js';

const RUNWAY = {x: -3250, y: -248, h: -90}, APRON = {x: -2264, y: -1230, h: 0}, SEA = {x: 2380, y: 110, h: 0, sky: true, pad: true}, BEACH = {x: 2120, y: 420, h: -8};
const PAD = {start: [2128, 249], heli: [2139, 251]};
export const MAPS = {
  hops: {name: 'Runway hops', kind: 'stunt', group: 'jumps', note: 'Six wide ramps down the long runway with cars parked behind them. Keep your foot down and you clear every row.', at: RUNWAY,
    make() {
      const items = [car(CAR.sport, -3, 0), car(CAR.dirt, 3, 0), ...PIECES.gate.make({barriers: 3}).map(i => ({...i, p: [i.p[0], i.p[1] + 14, i.p[2]]}))], rows = [CAR.old, CAR.van, CAR.old, CAR.truck];
      for (let i = 0; i < 6; i++) {
        const y = 110 + i * 130;
        items.push(kicker(0, y), put('tyre_block_b', -7.4, y), put('tyre_block_b', 7.4, y));
        if (i < 4) for (const x of [-3.2, 0, 3.2]) items.push(car(rows[i], x, y + 14, 0, 0, true));
      }
      items.push(put('billboard_b', -18, 850, 0, 0), put('race_arch', 0, 860));
      return {items, start: [-6, 0, 0], gates: [[0, 14, 0], [0, 240, 0], [0, 500, 0], [0, 760, 0], [0, 860, 0]], width: 14};
    }},
  loops: {name: 'Twin loops', kind: 'stunt', group: 'loops', note: 'Two loops one after the other, the second one bigger. Drive in on the left side at 100 km/h or more and keep slightly right.', at: APRON,
    make() {
      const a = curve(8, -9, 351, 0, 0.04, 9), b = curve(10.5, -7, 353, 0, 0.04, 9);
      return {items: [car(CAR.super, 0, -118), car(CAR.sport, 4, -118), ...PIECES.gate.make({barriers: 2}).map(i => ({...i, p: [i.p[0], i.p[1] - 100, i.p[2]]})), ...a, ...at(b, 9, 62), put('race_arch', 18, 150)],
        start: [-4, -118, 0], gates: [[0, -100, 0], [0, -12, 0], [9, 30, 0], [9, 52, 0], [18, 100, 0], [18, 150, 0]], width: 12};
    }},
  drop: {name: 'The big drop', kind: 'stunt', group: 'climbs', note: 'Drive up the long ramp to a deck 45 m up, race down the other side and fly off the kicker at the bottom.', at: {x: -3150, y: -248, h: -90},
    make() {
      const r = road([0, 0, 45], 0, {wide: 2}).go(2).slope(-14).go(1).slope(-28).go(5).slope(-20).go(1).slope(-10).go(1), low = r.end;
      // the way up, laid from the ground: as long as it takes to reach the deck
      const way = () => road([0, 0, 0], 0, {wide: 2}).slope(8).go(1).slope(16).go(1), steep = 12, rest = 1, plain = way().slope(16).go(steep).slope(8).go(rest).end;
      const s = Math.asin(Math.sin(16 * RAD) + (45 - plain[2]) / (LONG.l * steep)) / RAD, rise = way().slope(s).go(steep).slope(8).go(rest), foot = -rise.end[1];
      // from here on it is on the ground, level, then up the kicker
      const up = road([0, low[1] + 24, 0.05], 0, {wide: 2, slope: 5}).go(1).slope(12).go(1).slope(18).go(1), side = [];
      for (const x of [-3.2, 3.2]) side.push({k: 'barrier', p: [x, 2, 45], r: [0, 0, 90], f: true}, {k: 'barrier', p: [x, 8, 45], r: [0, 0, 90], f: true});
      const land = up.end[1] + 62;
      return {items: [...on([...dye(at(rise.items, 0, foot), [WHITE, WHITE, BLACK], 2), ...dye(r.items, [ORANGE, ORANGE, WHITE], 2), ...side], 0, 0), car(CAR.super, -1.3, foot - 14), car(CAR.bike, 1.6, foot - 14), ...on(dye(up.items, [WHITE, ORANGE], 2), 0, low[1] + 24), ...[-6, 0, 6].flatMap(x => [car(CAR.old, x / 1.7, up.end[1] + 14, 0, 90, true)]), put('race_arch', 0, land + 60)],
        start: [4, foot - 14, 0], gates: [[0, foot - 4, 0], ...every(at2(rise.line, foot), 4).slice(1), [0, 23, 45], [0, low[1], Math.max(0, low[2])], up.end, [0, land + 60, 0]], width: 8};
    }},
  sky: {name: 'Sky road', kind: 'stunt', group: 'sky', note: 'A road in the clouds over the bay: a slalom, a gap to jump and a wide deck to stop on. A helicopter to fly up with stands on the beach below.', at: {...SEA, z: 160},
    make() {
      const r = road([0, 0, 0], 0).go(4).turn(-9).go(3).turn(9).go(6).turn(-9).go(3).turn(0).climb(4).go(2).climb(0).gap(22, 1).slope(0).go(3), e = r.end;
      const deck = [];
      for (let j = 0; j < 5; j++) deck.push(topAt(LONG, [e[0] + (j - 2) * LONG.w, e[1] + LONG.l / 2, e[2]], [0, 0, 0]), topAt(LONG, [e[0] + (j - 2) * LONG.w, e[1] + LONG.l * 1.5, e[2]], [0, 0, 0]));
      return {items: [...dye(r.items, [BLACK, BLACK, WHITE], 2), ...dye(deck, [ORANGE]), car(CAR.super, -1.3, 4), car(CAR.bike, 1.5, 4)], start: [1.3, 9, 0], gates: [[0, 23, 0], [0, 47, 0], ...every(r.line, 3).slice(3), [e[0], e[1] + 18, e[2]]], width: 6};
    }},
  screw: {name: 'Corkscrew', kind: 'stunt', group: 'climbs', note: 'A spiral ramp round a tower of air. Climb it to the deck at the top, turn round and slide all the way down.', at: {x: -2310, y: -1200, h: 0},
    make() {
      const top = 26, deck = PIECES.deck.make({across: 3, along: 3, height: top}).map(i => ({...i, p: [i.p[0], i.p[1] - LONG.l * 1.5, i.p[2]]}));
      const r = road([0, 0, top], 0, {box: SHORT, wide: 2, slope: -9}).turn(15).go(24), e = r.end;
      const f = moved([0, 0, 0], [0, 0, r.heading], [0, 1, 0]);
      const from = d => [e[0] + f[0] * d, e[1] + f[1] * d, 0], h = wrap(r.heading + 180), by = (d, x) => { const p = from(d); return [p[0] + f[1] * x, p[1] - f[0] * x]; };
      return {items: [...deck, ...r.items, car(CAR.muscle, ...by(24, -1.6), 0, h), car(CAR.bike, ...by(24, 1.6), 0, h)], start: [...by(24, 5), 0], gates: [from(14), ...every([...r.line].reverse(), 4), [0, -13, top]], width: 7};
    }},
  pipe: {name: 'Half pipe', kind: 'stunt', group: 'loops', note: 'Two curved walls facing each other. Swing from side to side on a bike or in a buggy.', at: {x: -2300, y: -1180, h: 0},
    make() {
      const side = [];
      for (let i = 0; i < 5; i++) side.push(...at(curve(8, 0, 85, 0, 0.04, 0), i * SHORT.l, 0));
      const items = [...at(side, 0, 7), ...flip(at(side, -4 * SHORT.l, 7))];
      return {items: [...items, car(CAR.dirt, -14, 1, 0, -90), car(CAR.buggy, -14, -3, 0, -90), car(CAR.bike, -14, 4.5, 0, -90), put('speaker', -8, -9, 3), put('speaker', -8, 9, 3)], start: [-17, 0, 0], gates: null};
    }},
  buses: {name: 'Bus jump', kind: 'stunt', group: 'jumps', note: 'Ten buses side by side between two long ramps. You need about 130 km/h.', at: RUNWAY,
    make() {
      const y = 190, up = dye(PIECES.ramp.make({long: 3, wide: 3, angle: 13}), [WHITE, ORANGE, WHITE]), end = LONG.l * 3 * Math.cos(13 * RAD), far = y + end + 10 * 3.7 + 6;
      const items = [car(CAR.sport, -3, 0), car(CAR.bike, 3, 0), ...PIECES.gate.make({barriers: 4}).map(i => ({...i, p: [i.p[0], i.p[1] + 16, i.p[2]]})), ...on(at(up, 0, y), 0, y), ...on(at(flip(up), 0, far + end), 0, far + end)];
      for (let i = 0; i < 10; i++) items.push(car(CAR.bus, 0, y + end + 4 + i * 3.7, 0, 90, true));
      return {items, start: [-6, 0, 0], gates: [[0, 16, 0], [0, y - 5, 0], [0, y + end, 8], [0, far + end + 20, 0], [0, far + end + 110, 0]], width: 12};
    }},
  beach: {name: 'Beach kickers', kind: 'stunt', group: 'jumps', note: 'Ramps on the sand with flags and music. Best on a dirt bike.', at: BEACH,
    make() {
      const items = [car(CAR.dirt, -2, 0), car(CAR.dirt, 2, 0), car(CAR.buggy, 6, 0)];
      [[0, 60, true], [-3, 120, false], [3, 180, false], [0, 240, true], [-3, 300, false], [3, 300, false], [0, 370, true]].forEach(([x, y, w], i) => items.push(kicker(x, y, 0, w), put(['flag_feather', 'flag_feather_b', 'flag_feather_c'][i % 3], x - 8, y), put(['flag_feather_c', 'flag_feather', 'flag_feather_b'][i % 3], x + 8, y)));
      items.push(put('race_arch', 0, 18), put('race_arch', 0, 450), put('beer', -14, 30), put('gazebo_big', 13, 18), put('speaker', 9, 14, 3), put('balloons', -11, 18));
      return {items, start: [0, -3, 0], gates: [[0, 18, 0], [0, 150, 0], [0, 270, 0], [0, 450, 0]], width: 16};
    }},
  wall: {name: 'Wall of speed', kind: 'stunt', group: 'loops', note: 'A long banked bend. Ride it high and it turns you right round.', at: {x: -2330, y: -1230, h: 0},
    make() {
      // three rows of containers leaning more and more, round a half circle to the left
      const R = 42, items = [], n = 13;
      for (let i = 0; i < n; i++) {
        const a = 180 * (i + 0.5) / n, s = Math.sin(a * RAD), c = Math.cos(a * RAD), out = (d, z) => [-R + (R + d) * c, (R + d) * s, z];
        for (const [d, z, lean] of [[1.25, 0.35, 16], [3.55, 1.6, 40], [5.15, 3.5, 60]]) items.push(topAt(LONG, out(d, z), [0, -lean, wrap(a)]));
      }
      return {items: [...dye(items, [BLACK, ORANGE, WHITE]), car(CAR.super, 1, -118), car(CAR.sport, 5, -118), ...at(PIECES.gate.make({barriers: 3}), 1, -100), put('race_arch', -2 * R - 1, -90)], start: [-3, -118, 0],
        gates: [[1, -100, 0], [1, -25, 0], [1.5, 6, 0.6], [-R, R + 2.2, 1], [-2 * R - 1.5, 6, 0.6], [-2 * R - 1, -90, 0]], width: 14};
    }},
  apron: {name: 'Apron circuit', kind: 'race', note: 'A fast lap on the airport’s concrete with tyre stacks in the bends. Made for racing: three laps against five drivers.', at: {x: -2290, y: -1240, h: 0},
    make() {
      const gates = [[0, 0], [0, 70], [-28, 110], [-62, 92], [-58, 40], [-86, 4], [-72, -48], [-30, -66], [-4, -44]].map(p => [...p, 0]), items = [put('race_arch', 0, 0), put('race_tent_b', 14, -10, 0, 90), put('race_tent_c', 14, 0, 0, 90), put('drag_light', 9.6, 4), put('beer', 15, 12)];
      const c = gates.reduce((s, g) => [s[0] + g[0] / gates.length, s[1] + g[1] / gates.length], [0, 0]);
      gates.forEach((g, i) => {
        if (!i) return;
        const a = gates[i - 1], b = gates[(i + 1) % gates.length], h = Math.atan2(-(b[0] - a[0]), b[1] - a[1]) / RAD, f = [-Math.sin(h * RAD), Math.cos(h * RAD)];
        for (const s of [-1, 1]) { const x = g[0] + f[1] * 8 * s, y = g[1] - f[0] * 8 * s; for (const d of s * ((x - c[0]) * f[1] - (y - c[1]) * f[0]) > 0 ? [-5.2, 0, 5.2] : [0]) items.push(put('tyre_straight', x + f[0] * d, y + f[1] * d, 0, h + 90)); }
      });
      return {items: [...items, car(CAR.fast, 1.8, -20), car(CAR.super, -1.8, -27)], start: [5, -20, 0], gates, closed: true, laps: 3, width: 14};
    }},
  halo: {name: 'Halo ring', kind: 'race', note: 'A ring of road high over the bay, with a deck beside it to land on. Two laps, no walls, and the other cars push. A helicopter stands on the beach below.', at: {...SEA, z: 120},
    make() {
      const r = road([0, 0, 0], 0).turn(360 / 26).go(26), items = dye(r.items.slice(0, 52), [ORANGE, WHITE], 2), land = [];
      for (let j = 0; j < 5; j++) land.push(topAt(LONG, [LONG.w * (1.5 + j), -LONG.l / 2, 0], [0, 0, 0]), topAt(LONG, [LONG.w * (1.5 + j), LONG.l / 2, 0], [0, 0, 0]));
      return {items: [...items, ...dye(land, [BLACK]), car(CAR.super, 1.2, 6), car(CAR.fast, -1.4, 6)], start: [-1.3, 1.5, 0], gates: r.line.slice(0, 26).filter((_, i) => i % 2 === 0), closed: true, laps: 2, width: 5};
    }},
  cloud: {name: 'Cloud party', kind: 'stunt', group: 'sky', note: 'A deck far above the bay with music and cars. A helicopter to fly up with stands on the beach below.', at: {...SEA, z: 260},
    make() {
      return {items: [...dye(PIECES.deck.make({across: 9, along: 3, height: 0}), [WHITE, BLACK]), car(CAR.fast, -9, 10, 0, -120), car(CAR.super, -9, 4, 0, -120), car(CAR.sport, -9, -2, 0, -120), car(CAR.heli, 5, 9, 0, 0), put('beer', -2, -13), put('speaker', -5, -14, 3), put('speaker', 1, -14, 3),
        put('sofa', 4, -11, 0, 0), put('sofa', 7, -11, 0, 0), put('parasol_table', 9, -7), put('pool_table', 4, -5), put('table_tennis', 8, -3), put('paddling_pool', 0, -7), put('flamingo_b', 2.2, -8), put('balloons', -11, -15), put('balloons', 11, -15), put('statue_ball', -10, -10), put('floodlight', -11, 16, 0, 180), put('floodlight', 11, 16, 0, 180), put('gazebo_big', 7, -15), put('flag_state', 11.5, 0, 0.8), put('flag_state', -11.5, 0, 0.8)],
        start: [0, 0, 0], gates: null};
    }},
  pit: {name: 'Crash pit', kind: 'stunt', group: 'arenas', note: 'A ring of containers with one way in, and old cars to smash.', at: {x: -2290, y: -1230, h: 0},
    make() {
      const R = 38, n = 18, items = [];
      for (let i = 1; i < n; i++) { const a = -90 + 360 * i / n; items.push(put(['container_long', 'container_long_d', 'container_line_b'][i % 3], R * Math.cos(a * RAD), R * Math.sin(a * RAD), 0, a)); }
      const wrecks = [CAR.old, CAR.van, CAR.old, CAR.truck, CAR.old, CAR.muscle];
      for (let i = 0; i < 12; i++) { const a = 360 * i / 12 + 12, d = i % 2 ? 22 : 13; items.push(car(wrecks[i % 6], d * Math.cos(a * RAD), d * Math.sin(a * RAD), 0, a + 40 * (i % 3))); }
      for (let i = 0; i < 4; i++) items.push(put('floodlight', (R - 5) * Math.cos((45 + 90 * i) * RAD), (R - 5) * Math.sin((45 + 90 * i) * RAD), 2.9 - 2.6, 45 + 90 * i - 90));
      return {items: [...items, car(CAR.jeep, -2, -44), car(CAR.buggy, 3, -44), kicker(0, 0)], start: [0.5, -46, 0], gates: null};
    }},
  ...MORE
};
// the stunt maps' groups in the builder, each with its name; the races have a list of their own
export const MAP_GROUPS = [['jumps', 'Jumps'], ['loops', 'Loops and walls'], ['climbs', 'Climbs and drops'], ['sky', 'In the sky'], ['arenas', 'Arenas'], ['courses', 'Driving courses']];

// a map at its place: {items, start, race: {gates, closed, laps, width} or null, look: [x, y, z]}
export function placeMap(id, floor) {
  const M = MAPS[id], {x, y, h, z = 0, sky, pad} = M.at, got = M.make();
  const c = Math.cos(h * RAD), s = Math.sin(h * RAD), xy = p => [x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c], to = (p, o) => [...xy(p).map(r2), r2(z + (sky ? 0 : floor(...xy(o || p))) + p[2])];
  const flat = (k, [px, py]) => [px, py, r2(floor(px, py) + (k ? RIDE[k] + 0.03 : 0))];
  const heli = pad ? [{k: CAR.heli, p: flat(CAR.heli, PAD.heli), r: [0, 0, 0], f: false, g: 0}] : [];
  return {items: [...heli, ...got.items.map(i => ({k: i.k, p: to(i.p, i.o), r: [r3(i.r[0]), r3(i.r[1]), r3(wrap(i.r[2] + h))], f: i.f, g: 1}))], start: pad ? flat(null, PAD.start) : to(got.start, got.o),
    race: got.gates ? {gates: got.gates.map(p => to(p)), closed: !!got.closed, laps: got.laps || 1, width: got.width || 12} : null};
}
