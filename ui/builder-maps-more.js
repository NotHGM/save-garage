// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// More of the Map builder's ready stunt maps (an ES module without three.js, so node can run it). builder-maps.js puts
// them behind its own and says how a map is written. The places are flat and open in the game's ground: the airport's
// runways and apron, the airfield in the Keys, a field in the north and the beach, all without a building in them.

import {RAD, moved, curve, topAt, LONG, SHORT, PIECES} from './builder-pieces.js';
import {CAR, car, put, kicker, at, on, flip, mirror, spun, BLACK, WHITE, ORANGE, dye, road, at2, every, rails, bank, kerbs, row} from './builder-mapkit.js';

const RUNWAY = {x: -3250, y: -248, h: -90}, RUNWAY2 = {x: -2990, y: -664, h: -90}, APRON = {x: -2290, y: -1240, h: 0}, KEYS = {x: -6842, y: -6926, h: 10}, YARD = {x: -7060, y: -6616, h: 0}, FIELD = {x: -538, y: 3380, h: 0}, MEADOW = {x: -568, y: 3276, h: 0};
const BEACH = {x: 2134, y: 250, h: 5}, BAY = {x: 160, y: 1500, h: 0, sky: true, pad: true};
const start = (barriers = 3, y = 0, x = 0) => at(PIECES.gate.make({barriers}), x, y);
const ramp = (long, wide, angle, y, ks = [ORANGE, WHITE, BLACK]) => on(at(dye(PIECES.ramp.make({long, wide, angle}), ks), 0, y), 0, y);
// a ramp the other way round, its foot at y + its length: to land on
const land = (long, wide, angle, y, ks = [BLACK, WHITE]) => { const l = LONG.l * long * Math.cos(angle * RAD); return on(at(flip(dye(PIECES.ramp.make({long, wide, angle}), ks)), 0, y + l), 0, y + l); };
const reach = (long, angle) => LONG.l * long * Math.cos(angle * RAD), height = (long, angle) => LONG.l * long * Math.sin(angle * RAD);
const lights = (x, y, k = 'floodlight_tall') => [put(k, x, y, 0.22, 90), put(k, -x, y, 0.22, -90)];
const flags = (x, y) => [put('flag_feather', x, y), put('flag_feather_b', -x, y)];
// short containers in two colours, a few in a row
const band = (items, each = 8) => { let n = 0; return items.map(i => i.k === SHORT.k && Math.floor(n++ / each) % 2 ? {...i, k: 'container_short_c'} : i); };
const level = (p, z = 0) => [p[0], p[1], z];
// a deck of containers with the middle of its near side at p
const deck = (p, across, along, k = WHITE) => row(across, i => row(along, j => [{...topAt(LONG, [p[0] + (i - (across - 1) / 2) * LONG.w, p[1] + LONG.l * (j + 0.5), p[2]], [0, 0, 0]), k}]));
// a square of container walls round 0, 0 with a way in at the south
const ring = (half, high = 1, ks = [WHITE, ORANGE, BLACK]) => {
  const n = Math.round(half * 2 / LONG.l), out = [], d = half * 2 / n;
  for (let z = 0; z < high; z++) for (let i = 0; i < n; i++) {
    const c = -half + d * (i + 0.5), k = ks[(i + z) % ks.length];
    out.push(put(k, c, half, z * LONG.h, 90), put(k, -half, c, z * LONG.h), put(k, half, c, z * LONG.h));
    if (Math.abs(c) > 7) out.push(put(k, c, -half, z * LONG.h, 90));
  }
  return out;
};

export const MORE = {
  // ----------------------------------------------------------------------------------------------------------- jumps
  gap: {name: 'Canyon gap', kind: 'stunt', group: 'jumps', note: 'Climb to a cliff of containers 14 m up and jump 40 m of nothing to the other side. You need about 130 km/h.', at: RUNWAY2,
    make() {
      const y = 70, r = road([0, y, 0], 0, {wide: 3}).rise(14).go(5).slope(6).go(1).gap(40, 5).slope(0).go(5).rise(-10.2);
      return {items: [car(CAR.super, -3, 0), car(CAR.bike, 3, 0), ...start(3, 16), ...on(dye(r.items, [ORANGE, ORANGE, ORANGE, WHITE, WHITE, WHITE]), 0, y), ...lights(12, y - 10)],
        start: [-6, 0, 0], gates: [[0, 16, 0], ...every(r.line, 3), level([0, r.end[1] + 50])], width: 10};
    }},
  hoops: {name: 'Hoop jumps', kind: 'stunt', group: 'jumps', note: 'Five ramps, and after each one an arch hanging in the air. Fly through all of them.', at: RUNWAY,
    make() {
      const items = [car(CAR.sport, -3, 0), car(CAR.dirt, 3, 0), ...start(2, 14)], g = [[0, 14, 0]];
      for (let i = 0; i < 5; i++) { const y = 120 + i * 130; items.push(kicker(0, y), put('race_arch', 0, y + 30, 4 + i * 0.3), put('tyre_block_b', -7.4, y), put('tyre_block_b', 7.4, y), ...flags(12, y + 30)); g.push([0, y - 12, 0], [0, y + 60, 0]); }
      return {items: [...items, put('race_arch', 0, 800)], start: [-6, 0, 0], gates: [...g, [0, 800, 0]], width: 14};
    }},
  mega: {name: 'Mega ramp', kind: 'stunt', group: 'jumps', note: 'A tower 50 m high, a steep run down, a big kicker and a long ramp to land on.', at: {...RUNWAY, y: -248},
    make() {
      const up = road([0, 40, 0], 0).rise(50).go(2), top = up.end, down = road(top, 0).slope(-12).go(1).slope(-28).go(1).slope(-36).go(5).slope(-24).go(1).slope(-12).go(1).slope(0).go(1), low = down.end, k = road([0, low[1], Math.max(low[2], 0.05)], 0).slope(10).go(1).slope(20).go(1).slope(27).go(1), e = k.end;
      const y = e[1] + 58, l = reach(4, 18);
      return {items: [car(CAR.super, -1.4, 0), car(CAR.bike, 1.6, 0), ...on([...dye(up.items, [WHITE, WHITE, BLACK, BLACK]), ...dye(down.items, [ORANGE, ORANGE, WHITE, WHITE]), ...dye(k.items, [ORANGE]), ...rails(up.line.slice(-3), 2.9)], 0, 40), ...land(4, 5, 18, y), ...lights(16, y)],
        start: [4, 0, 0], gates: [[0, 14, 0], ...every(up.line, 5), ...every(down.line, 4).slice(1), e, [0, y, height(4, 18)], [0, y + l + 10, 0], [0, y + l + 80, 0]], width: 9};
    }},
  lorries: {name: 'Truck stop jump', kind: 'stunt', group: 'jumps', note: 'Eight lorries parked side by side between two wide ramps. You need about 140 km/h.', at: RUNWAY2,
    make() {
      const y = 170, s = y + reach(4, 13), far = s + 8 * 4.2 + 6;
      return {items: [car(CAR.muscle, -3, 0), car(CAR.bike, 3, 0), ...start(4, 16), ...ramp(4, 3, 13, y), ...land(4, 3, 13, far), ...row(8, i => [car(CAR.lorry, 0, s + 5 + i * 4.2, 0, 90, true)]), ...lights(14, s + 20)],
        start: [-6, 0, 0], gates: [[0, 16, 0], [0, y - 5, 0], [0, s, height(4, 13)], [0, far + reach(4, 13) + 20, 0], [0, far + reach(4, 13) + 110, 0]], width: 12};
    }},
  steps: {name: 'Giant’s stairs', kind: 'stunt', group: 'jumps', note: 'Four decks, each one higher than the last, with a jump between them.', at: RUNWAY2,
    make() {
      const y = 60, r = road([0, y, 0], 0, {wide: 3}).rise(4);
      for (let i = 0; i < 3; i++) r.slope(0).go(3).slope(9).go(1).gap(13, -1.2);
      r.slope(0).go(3).slope(7).go(1);
      const e = r.end, far = e[1] + 40, l = reach(4, 13);
      return {items: [car(CAR.sport, -3, 0), car(CAR.dirt, 3, 0), ...start(2, 14), ...on(dye(r.items, [WHITE, ORANGE, WHITE]), 0, y), ...land(4, 5, 13, far)], start: [-6, 0, 0], gates: [[0, 14, 0], ...every(r.line, 3), [0, far, height(4, 13)], [0, far + l + 10, 0], [0, far + l + 80, 0]], width: 11};
    }},
  rhythm: {name: 'Whoops', kind: 'stunt', group: 'jumps', note: 'Twenty humps on the sand, like a motocross track.', at: BEACH,
    make() {
      const items = [car(CAR.dirt, -2, 0), car(CAR.dirt, 2, 0), car(CAR.quad, 5, 0), ...start(1, 14)];
      let y = 50; const g = [[0, 14, 0]];
      for (let i = 0; i < 10; i++) { items.push(kicker(0, y), kicker(0, y + 6.72, 180)); if (i % 3 === 0) items.push(put('tyre_block_b', -7.6, y + 3), put('tyre_block_b', 7.6, y + 3)); if (i % 2) g.push([0, y + 14, 0]); y += [22, 22, 30][i % 3]; }
      return {items: [...items, put('race_arch', 0, y + 10)], start: [-5, 0, 0], gates: [...g, [0, y + 10, 0]], width: 13};
    }},
  helis: {name: 'Over the helicopters', kind: 'stunt', group: 'jumps', note: 'Seven helicopters in a row between two ramps.', at: KEYS,
    make() {
      const y = 170, s = y + reach(3, 14), far = s + 7 * 6 + 5;
      return {items: [car(CAR.super, -3, 0), car(CAR.bike, 3, 0), ...start(3, 16), ...ramp(3, 3, 14, y), ...land(3, 4, 14, far), ...row(7, i => [put('heli', 0, s + 6 + i * 6, 0, 90)])],
        start: [-6, 0, 0], gates: [[0, 16, 0], [0, y - 5, 0], [0, s, height(3, 14)], [0, far + reach(3, 14) + 20, 0], [0, far + reach(3, 14) + 100, 0]], width: 12};
    }},
  bears: {name: 'Bear country', kind: 'stunt', group: 'jumps', note: 'Giant bears stand on both sides of three jumps.', at: RUNWAY2,
    make() {
      const items = [car(CAR.jeep, -3, 0), car(CAR.buggy, 3, 0), ...start(2, 14)], g = [[0, 14, 0]];
      for (let i = 0; i < 3; i++) { const y = 100 + i * 140; items.push(...ramp(2, 3, 12, y), ...land(2, 4, 12, y + 52), put('giant_bear', -11, y + 38, 3.31, 90), put('giant_bear', 11, y + 38, 3.31, -90)); g.push([0, y - 8, 0], [0, y + 90, 0]); }
      return {items: [...items, put('giant_bear', 0, 540, 3.31, 180), put('race_arch', 0, 505)], start: [-6, 0, 0], gates: [...g, [0, 505, 0]], width: 12};
    }},
  cross: {name: 'Crossfire', kind: 'stunt', group: 'jumps', note: 'Two jumps cross in the air.', at: {x: -2736, y: -652, h: 0},
    make() {
      const one = [...ramp(2, 3, 14, -48), ...land(2, 3, 14, 48 - reach(2, 14))];
      return {items: [...one, ...spun(one.map(({o, ...i}) => i), 90), ...row(4, i => [spun([put('tyre_block_b', 9, 9)], 90 * i)[0]]), put('race_arch', 0, -14, 5), car(CAR.sport, 0, -66), car(CAR.muscle, 200, 0, 0, 90), car(CAR.bike, 200, 3, 0, 90)],
        start: [204, 0, 0], gates: null};
    }},
  boats: {name: 'Boat show jump', kind: 'stunt', group: 'jumps', note: 'A long ramp by the sea and four yachts lying across the way.', at: BEACH,
    make() {
      const y = 140, s = y + reach(3, 15), far = s + 4 * 6 + 5;
      return {items: [car(CAR.buggy, -3, 0), car(CAR.dirt, 3, 0), ...start(2, 14), ...ramp(3, 3, 15, y), ...land(3, 4, 15, far), ...row(4, i => [put(i % 2 ? 'boat_yacht' : 'sailing_boat', 0, s + 6 + i * 6, 0, 90)]), put('beer', -12, 30), put('gazebo_big', 12, 30), put('speaker', 8, 28, 3.02), ...flags(9, y - 10)],
        start: [-6, 0, 0], gates: [[0, 14, 0], [0, y - 5, 0], [0, s, height(3, 15)], [0, far + reach(3, 15) + 15, 0], [0, far + reach(3, 15) + 60, 0]], width: 12};
    }},
  hay: {name: 'Hay day', kind: 'stunt', group: 'jumps', note: 'Ramps over haystacks on a field.', at: MEADOW,
    make() {
      const items = [car(CAR.dirt, -2, 0), car(CAR.jeep, 2.5, 0), car(CAR.tractor, 7, 0), ...start(1, 14)], g = [[0, 14, 0]];
      [70, 130, 186].forEach((y, i) => { items.push(kicker(0, y), ...row(3, j => [put('hay_stack', (j - 1) * 6.9, y + 11 + (i === 2 ? 2 : 0), 0.18, 0)]), kicker(0, y + 26, 180), put('hay_wall', -14, y + 12), put('hay_wall', 14, y + 12)); g.push([0, y - 8, 0], [0, y + 36, 0]); });
      return {items, start: [-5, 0, 0], gates: g, width: 12};
    }},
  far: {name: 'Long jump', kind: 'stunt', group: 'jumps', note: 'One big ramp and a mark every 10 m behind it, with a flag at every 50 m.', at: RUNWAY,
    make() {
      const y = 260, s = y + reach(4, 15);
      return {items: [car(CAR.super, -3, 0), car(CAR.sport, 3, 0), car(CAR.bike, 7, 0), ...start(5, 16), ...ramp(4, 3, 15, y), ...row(24, i => { const m = (i + 1) * 10; return m % 50 ? [put('cone', -9, s + m), put('cone', 9, s + m)] : [put('flag_feather', -9, s + m), put('flag_feather_c', 9, s + m), put('race_marker_b', -11, s + m), put('race_marker_c', 11, s + m)]; }), ...lights(13, s + 4)],
        start: [-6, 0, 0], gates: [[0, 16, 0], [0, y - 10, 0], [0, s, height(4, 15)], [0, s + 70, 9], [0, s + 250, 0]], width: 14};
    }},
  high: {name: 'High jump', kind: 'stunt', group: 'jumps', note: 'Three lanes with a wall of two, three or four containers.', at: RUNWAY2,
    make() {
      const items = [car(CAR.sport, -20, 0), car(CAR.super, 0, 0), car(CAR.bike, 20, 0)];
      [[-20, 2, 12], [0, 3, 16], [20, 4, 20]].forEach(([x, high, a]) => { const y = 160, e = y + reach(3, a); items.push(...ramp(3, 2, a, y).map(i => ({...i, p: [i.p[0] + x, i.p[1], i.p[2]], o: [x, y]})), ...row(high, z => [put([WHITE, ORANGE][z % 2], x, e + 14, z * LONG.h, 90)]), ...land(3, 3, a, e + 34).map(i => ({...i, p: [i.p[0] + x, i.p[1], i.p[2]], o: [x, i.o[1]]})), put('flag_race', x - 7, e + 14), put('flag_race', x + 7, e + 14)); });
      const e = 160 + reach(3, 16);
      return {items, start: [-4, 0, 0], gates: [[0, 20, 0], [0, 150, 0], [0, e, height(3, 16)], [0, e + 34 + reach(3, 16) + 15, 0], [0, e + 34 + reach(3, 16) + 90, 0]], width: 9};
    }},
  // --------------------------------------------------------------------------------------------------- loops and walls
  triple: {name: 'Triple loop', kind: 'stunt', group: 'loops', note: 'Three loops in a row, each 9 m further to the right. Come in on the left side at 110 km/h or more.', at: RUNWAY2,
    make() {
      const y = 130, L = [8, 8, 8], items = [car(CAR.super, 0, 0), car(CAR.sport, 4, 0), ...start(3, 18)], g = [[0, 18, 0]];
      L.forEach((R, i) => { items.push(...on(at(dye(curve(R, -9, 351, 0, 0.04, 9), [WHITE]), i * 9, y + i * 60), i * 9, y + i * 60)); g.push([i * 9, y - 12 + i * 60, 0], [i * 9 + 9, y + 20 + i * 60, 0]); });
      return {items: [...items, put('race_arch', 27, y + 190)], start: [-4, 0, 0], gates: [...g, [27, y + 190, 0]], width: 11};
    }},
  giant: {name: 'Giant loop', kind: 'stunt', group: 'loops', note: 'A loop 28 m high. The run down from the tower gives you the speed for it.', at: RUNWAY2,
    make() {
      const up = road([0, 30, 0], 0).rise(26).go(1).rise(-26, 20), y = up.end[1] + 45, R = 14, b = 360 / (2 * Math.PI * R / SHORT.w) / 2;
      return {items: [car(CAR.super, -1.4, 0), car(CAR.sport, 1.6, 0), ...on(dye(up.items, [WHITE, WHITE, BLACK, BLACK]), 0, 30), ...on(curve(R, -b, 360 - b, y, 0.04, 9), 0, y), put('race_arch', 9, y + 90), ...lights(22, y, 'floodlight_mast')],
        start: [5, 0, 0], gates: [[0, 12, 0], ...every(up.line, 4), [0, y - 14, 0], [9, y + 26, 0], [9, y + 90, 0]], width: 10};
    }},
  leap: {name: 'Loop and leap', kind: 'stunt', group: 'loops', note: 'Out of the loop, up the ramp and over five buses.', at: RUNWAY2,
    make() {
      const y = 130, x = 9, k = y + 60, s = k + reach(3, 13), far = s + 5 * 3.8 + 6, side = L => L.map(i => ({...i, p: [i.p[0] + x, i.p[1], i.p[2]], o: [x, i.o[1]]}));
      return {items: [car(CAR.super, 0, 0), car(CAR.fast, 4, 0), ...start(3, 18), ...on(curve(9, -8, 352, y, 0.04, 9), 0, y), ...side(ramp(3, 3, 13, k)), ...row(5, i => [car(CAR.bus, x, s + 5 + i * 3.8, 0, 90, true)]), ...side(land(3, 4, 13, far))],
        start: [-4, 0, 0], gates: [[0, 18, 0], [0, y - 12, 0], [x, y + 24, 0], [x, k - 4, 0], [x, s, height(3, 13)], [x, far + reach(3, 13) + 15, 0], [x, far + reach(3, 13) + 90, 0]], width: 11};
    }},
  snake: {name: 'Snake wall', kind: 'stunt', group: 'loops', note: 'Two banked walls, one to the left and one to the right.', at: {x: -2330, y: -1270, h: 0},
    make() {
      const R = 30, n = 9, a = bank(R, n), b = spun(dye(mirror(bank(R, n)), [WHITE, ORANGE, BLACK]), 180);
      return {items: [...on(dye(a, [BLACK, ORANGE, WHITE]), 0, 0), ...on(at(b, -2 * R - 4, -44), -2 * R - 4, -44), car(CAR.super, 1, -70), car(CAR.sport, 5, -70), ...start(2, -52, 1)], start: [-3, -70, 0],
        gates: [[1, -52, 0], [1, -14, 0], [1.4, 6, 0.6], [-R, R + 2.2, 1], [-2 * R - 1.5, 6, 0.6], [-2 * R - 4.5, -38, 0], [-2 * R - 5.5, -50, 0.6], [-3 * R - 4, -46.2 - R, 1], [-4 * R - 2.5, -50, 0.6], [-4 * R - 3, 0, 0]], width: 13};
    }},
  drome: {name: 'Wall of death', kind: 'stunt', group: 'loops', note: 'A round wall 12 m high. Ride a bike round the bottom, get faster and climb it.', at: APRON,
    make() {
      const R = 20, items = bank(R, 20, {from: -81, to: 261, box: SHORT, rows: [[1.2, 0.4, 20], [3.3, 1.9, 48], [4.6, 4.2, 74], [4.9, 6.8, 86]]});
      return {items: [...at(items, R, 0), car(CAR.bike, -2, -38), car(CAR.dirt, 2, -38), car(CAR.sport, 6, -38), put('speaker', -5, -32, 3.02), put('speaker', 5, -32, 3.02), put('race_arch', 0, -34), ...row(4, i => [spun([put('floodlight_tall', 31, 0, 0.22, 90)], 45 + 90 * i)[0]])], start: [-5, -38, 0], gates: null};
    }},
  skate: {name: 'Skate park', kind: 'stunt', group: 'loops', note: 'Quarter pipes at both ends, a table in the middle and kickers in the corners. For bikes, BMX and buggies.', at: FIELD,
    make() {
      const end = row(6, j => at(curve(8, 0, 80, 0, 0.04, 0), (j - 2.5) * SHORT.l, 30)), table = deck([0, -LONG.l / 2, 3], 5, 1, ORANGE), up = PIECES.ramp.make({long: 1, wide: 5, angle: 14}), l = reach(1, 14);
      return {items: [...on([...end, ...flip(end)], 0, 0), ...on([...table, ...at(up, 0, -LONG.l / 2 - l), ...at(flip(up), 0, LONG.l / 2 + l)], 0, 0), kicker(-19, 0, 0, false), kicker(-19, 6.7, 180, false), kicker(19, 0, 0, false), kicker(19, 6.7, 180, false), put('tyre_straight', -13, 0, 0, 90), put('tyre_straight', 13, 0, 0, 90),
        car(CAR.bmx, -25, -6, 0, -90), car(CAR.bmx, -25, -4, 0, -90), car(CAR.dirt, -25, -1, 0, -90), car(CAR.buggy, -26, 4, 0, -90), put('speaker', -23, -14, 3.02), put('speaker', -23, 14, 3.02), ...row(4, i => [spun([put('floodlight_tall', 33, 0, 0.22, 90)], 45 + 90 * i)[0]])], start: [-28, 0, 0], gates: null};
    }},
  spine: {name: 'Double half pipe', kind: 'stunt', group: 'loops', note: 'Two half pipes side by side with a spine between them.', at: FIELD,
    make() {
      const wall = row(6, i => at(curve(8, 0, 82, 0, 0.04, 0), (i - 2.5) * SHORT.l, 0)), pipe = [...at(wall, 0, 6), ...at(flip(wall), 0, -6)];
      return {items: [...on([...at(pipe, 0, 15.6), ...at(pipe, 0, -15.6)], 0, 0), car(CAR.dirt, -27, 15, 0, -90), car(CAR.bike, -27, 18, 0, -90), car(CAR.buggy, -27, -15, 0, -90), car(CAR.bmx, -27, -12, 0, -90), put('speaker', -24, 0, 3.02), put('floodlight_tall', -24, 32, 0.22, 0), put('floodlight_tall', -24, -32, 0.22, 180)], start: [-31, 0, 0], gates: null};
    }},
  // ------------------------------------------------------------------------------------------------ climbs and drops
  towers: {name: 'Twin towers', kind: 'stunt', group: 'climbs', note: 'Wind your way up one tower, cross the bridge 28 m up and wind down the other.', at: {x: -2736, y: -664, h: -90},
    make() {
      const up = road([0, 0, 0], 0, {box: SHORT}).slope(5).go(1).slope(10).turn(18).go(24).turn(0).slope(4).go(1), e = up.end, h = up.heading, br = road(e, h).go(5), f = br.end;
      const down = road(f, h, {box: SHORT}).slope(-4).go(1).slope(-10).turn(18).go(24).turn(0).slope(-5).go(1), d = down.end, g = moved([0, 0, 0], [0, 0, down.heading], [0, 1, 0]);
      return {items: [...on([...band(up.items), ...dye(br.items, [ORANGE]), ...rails(br.line, 2.9), ...band(down.items)], 0, 0), car(CAR.sport, -1.4, -22), car(CAR.bike, 1.6, -22), ...start(1, -10)], start: [4, -22, 0], gates: [[0, -10, 0], ...every(up.line, 3), ...every(br.line, 3).slice(1), ...every(down.line, 3).slice(1), [d[0] + g[0] * 25, d[1] + g[1] * 25, 0]], width: 8};
    }},
  ski: {name: 'Ski jump', kind: 'stunt', group: 'climbs', note: 'Up to 40 m, down the slope, off the lip and onto the hill below.', at: RUNWAY,
    make() {
      const up = road([0, 40, 0], 0).rise(40).go(1), run = road(up.end, 0).slope(-12).go(1).slope(-26).go(3).slope(-16).go(1).slope(-4).go(1).slope(4).go(1), e = run.end;
      const h = Math.min(16, e[2] - 1), n = 4, a = Math.asin(h / (LONG.l * n)) / RAD, y = e[1] + 34;
      return {items: [car(CAR.muscle, -1.4, 0), car(CAR.bike, 1.6, 0), ...on([...dye(up.items, [WHITE, WHITE, BLACK, BLACK]), ...dye(run.items, [WHITE]), ...rails(run.line.slice(0, 5), 2.9)], 0, 40), ...land(n, 6, a, y, [WHITE]), ...flags(10, y + reach(n, a) + 6), put('race_arch', 0, y + reach(n, a) + 80)],
        start: [4, 0, 0], gates: [[0, 14, 0], ...every(up.line, 4), ...every(run.line, 3).slice(1), [0, y + 6, h], [0, y + reach(n, a) + 6, 0], [0, y + reach(n, a) + 80, 0]], width: 9};
    }},
  down: {name: 'Down the steps', kind: 'stunt', group: 'climbs', note: 'Up a long ramp, then bump down eight huge steps.', at: RUNWAY2,
    make() {
      const y = 30, r = road([0, y, 0], 0, {wide: 3}).rise(22.6).go(1);
      for (let i = 0; i < 7; i++) r.gap(0.3, 2.82).go(1);
      return {items: [car(CAR.jeep, -2, 0), car(CAR.dirt, 2, 0), car(CAR.monster, -8, 0), ...on(dye(r.items, [WHITE, WHITE, WHITE, ORANGE, ORANGE, ORANGE]), 0, y), put('race_arch', 0, r.end[1] + 40)], start: [5, 0, 0], gates: [[0, 14, 0], ...every(r.line, 3), [0, r.end[1] + 40, 0]], width: 11};
    }},
  hairpin: {name: 'Hairpin hill', kind: 'stunt', group: 'climbs', note: 'Four ramps up a tower with a tight turn at the end of each. The way down is a jump.', at: APRON,
    make() {
      const items = [], g = [[0, -30, 0]], leg = 6, a = 9, l = LONG.l * leg * Math.cos(a * RAD), h = LONG.l * leg * Math.sin(a * RAD), wide = 9;
      for (let i = 0; i < 4; i++) {
        const north = i % 2 === 0, x = north ? 0 : wide, z = h * i, p = [x, north ? 0 : l, z], r = road(p, north ? 0 : 180, {wide: 3, slope: a}).go(leg), e = r.end;
        items.push(...r.items, ...deck([wide / 2, north ? e[1] : e[1] - LONG.l, e[2]], 7, 1, ORANGE));
        for (const j of [-1.4, 1.4]) items.push(put('barrier_long', wide / 2 + j * 3.2, north ? e[1] + LONG.l - 0.4 : e[1] - LONG.l + 0.4, e[2]));
        g.push(...every(r.line, 3), [wide / 2, north ? e[1] + 7 : e[1] - 7, e[2]]);
      }
      const z = h * 4, last = road([0, 0, z], 0, {wide: 3}).go(3).slope(10).go(1), e = last.end;
      return {items: [...on([...dye(items, [WHITE, WHITE, WHITE, BLACK, BLACK, BLACK]).map((i, n) => items[n].k === ORANGE ? items[n] : i), ...last.items], 0, 0), car(CAR.sport, -1.5, -42), car(CAR.dirt, 1.5, -42)], start: [5, -42, 0], gates: [...g, [0, 6, z], e], width: 9};
    }},
  pyramid: {name: 'The pyramid', kind: 'stunt', group: 'climbs', note: 'Ramps on all four sides meet on a deck 13 m up.', at: APRON,
    make() {
      const a = 15, n = 4, h = height(n, a), l = reach(n, a), side = 7.95, top = [...deck([0, -LONG.l, h + 0.03], 6, 2, ORANGE)], ways = row(4, i => spun(at(PIECES.ramp.make({long: n, wide: 4, angle: a}), 0, -(i % 2 ? side : LONG.l) - l), 90 * i));
      return {items: [...on([...top, ...dye(ways, [WHITE, WHITE, WHITE, WHITE, BLACK, BLACK, BLACK, BLACK])], 0, 0), ...row(4, i => spun([put('floodlight_mast', 34, 34, 0.22, 135)], 90 * i)), car(CAR.muscle, -4, -80), car(CAR.bike, 0, -80), car(CAR.jeep, 4, -80)], start: [-8, -80, 0], gates: [[0, -68, 0], [0, -LONG.l, h], [0, LONG.l, h], [0, 68, 0]], width: 11};
    }},
  toboggan: {name: 'Toboggan run', kind: 'stunt', group: 'climbs', note: 'Climb 34 m, then race down a chute with six bends and barriers on both sides.', at: {...RUNWAY2, x: -2996},
    make() {
      const up = road([0, 30, 0], 0).rise(34).go(1), r = road(up.end, 0, {box: SHORT}).slope(-6).go(1).slope(-8).turn(-10).go(4).turn(10).go(8).turn(-10).go(8).turn(10).go(8).turn(-10).go(4).turn(0).slope(-4).go(1);
      return {items: [car(CAR.sport, -1.4, 0), car(CAR.caddy, 1.6, 0), ...on([...dye(up.items, [WHITE, WHITE, BLACK, BLACK]), ...band(r.items, 4), ...rails(r.line, 3.1)], 0, 30), put('race_arch', r.end[0], r.end[1] + 30)], start: [5, 0, 0], gates: [[0, 14, 0], ...every(up.line, 5), ...every(r.line, 3).slice(1), [r.end[0], r.end[1] + 30, 0]], width: 8};
    }},
  coaster: {name: 'Roller coaster', kind: 'stunt', group: 'climbs', note: 'Up and down over five hills, each one smaller than the last.', at: RUNWAY2,
    make() {
      const r = road([0, 40, 0], 0).rise(20, 14).go(1).rise(-15, 14).rise(12, 13).rise(-12, 13).rise(9, 12).rise(-9, 12).rise(6, 11).rise(-10.4, 11);
      return {items: [car(CAR.muscle, -1.4, 0), car(CAR.bike, 1.6, 0), ...start(2, 16), ...on(dye(r.items, [ORANGE, ORANGE, WHITE, WHITE]), 0, 40), put('race_arch', 0, r.end[1] + 30)], start: [5, 0, 0], gates: [[0, 16, 0], ...every(r.line, 3), [0, r.end[1] + 30, 0]], width: 9};
    }},
  hundred: {name: 'Tower of 100 metres', kind: 'stunt', group: 'climbs', note: 'Three times round and up to a deck 100 m above the airport.', at: {x: -2736, y: -664, h: 0},
    make() {
      const r = road([0, 0, 0], 0, {box: SHORT}).slope(5).go(1).slope(12).turn(15).go(1), top = 100;
      while (r.end[2] < top - 1.8) r.go(1);
      r.turn(0).slope(4).go(1);
      const e = r.end, d = spun(deck([0, 0, 0], 5, 2, ORANGE), r.heading);
      return {items: [...on([...band(r.items), ...at(d, ...e)], 0, 0), car(CAR.sport, -1.4, -20), car(CAR.bike, 1.6, -20), ...start(1, -8)], start: [5, -20, 0], gates: [[0, -8, 0], ...every(r.line, 5)], width: 8};
    }},
  rope: {name: 'Tightrope', kind: 'stunt', group: 'climbs', note: 'One container wide, 12 m up, with bends and two small gaps.', at: RUNWAY2,
    make() {
      const r = road([0, 30, 0], 0, {wide: 1}).rise(12, 13).go(2).turn(6).go(3).turn(-6).go(6).turn(6).go(3).turn(0).go(1).gap(4, 0.6).go(3).gap(5, 0.8).go(2).rise(-10.5, 13);
      return {items: [car(CAR.dirt, 0, 0), car(CAR.kit, 3, 0), car(CAR.bmx, -2, 0), ...on(dye(r.items, [ORANGE, WHITE, BLACK]), 0, 30), ...flags(6, 24)], start: [6, 0, 0], gates: [[0, 14, 0], ...every(r.line, 2), [r.end[0], r.end[1] + 25, 0]], width: 6};
    }},
  slide: {name: 'The long slide', kind: 'stunt', group: 'climbs', note: 'Up one side to 70 m, round the deck at the top and all the way down the other.', at: RUNWAY,
    make() {
      const up = road([-8, 40, 0], 0).rise(70).go(1), e = up.end, d = deck([0, e[1], e[2]], 9, 2, ORANGE), down = road([8, e[1], e[2]], 180).rise(-70.05, 15);
      return {items: [car(CAR.super, -9.4, 0), car(CAR.bike, -6.4, 0), ...on([...dye(up.items, [WHITE, WHITE, BLACK, BLACK]), ...d, ...dye(down.items, [ORANGE, ORANGE, WHITE, WHITE]), put('barrier_long', -8, e[1] + 23.6, e[2]), put('barrier_long', 0, e[1] + 23.6, e[2]), put('barrier_long', 8, e[1] + 23.6, e[2])], 0, 40)], start: [-12, 0, 0],
        gates: [[-8, 14, 0], ...every(up.line, 5), [-5, e[1] + 12, e[2]], [5, e[1] + 14, e[2]], ...every(down.line, 5), [8, down.end[1] - 40, 0]], width: 9};
    }},
  // ----------------------------------------------------------------------------------------------------- in the sky
  skyloop: {name: 'Loop in the clouds', kind: 'stunt', group: 'sky', note: 'A road, a loop and a jump to a wide deck, 200 m over the bay. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 200},
    make() {
      const a = road([0, 0, 0], 0).go(8), y = a.end[1], b = road([9, y - 2, 0], 0).go(5).slope(9).go(1).gap(22, 1).slope(0), e = b.end;
      return {items: [...dye(a.items, [BLACK, BLACK, WHITE, WHITE]), ...curve(9, -8, 352, y, 0.02, 9), ...dye(b.items, [ORANGE, ORANGE, WHITE, WHITE]), ...deck(e, 6, 3, ORANGE), car(CAR.super, -1.3, 5), car(CAR.sport, -1.3, 12)], start: [0, 0, 0], gates: [[0, 24, 0], [0, y - 10, 0], [9, y + 14, 0], ...every(b.line, 3).slice(1), [e[0], e[1] + 24, e[2]]], width: 7};
    }},
  stones: {name: 'Stepping stones', kind: 'stunt', group: 'sky', note: 'Seven decks in the air, each a jump away from the last. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 150},
    make() {
      const r = road([0, 0, 0], 0, {wide: 3}).go(5);
      for (let i = 0; i < 6; i++) r.slope(6).go(1).gap(16 + i, 1.6).slope(0).go(3);
      return {items: [...dye(r.items, [WHITE, ORANGE, WHITE, BLACK, ORANGE, BLACK]), ...deck(r.end, 5, 2, ORANGE), car(CAR.super, -2.6, 5), car(CAR.bike, 2.6, 5)], start: [0, 0, 0], gates: [[0, 28, 0], ...every(r.line, 3).slice(3), [0, r.end[1] + 14, r.end[2]]], width: 9};
    }},
  slalom: {name: 'Sky snake', kind: 'stunt', group: 'sky', note: 'A narrow road with bend after bend and nothing on the sides. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 140},
    make() {
      const r = road([0, 0, 0], 0, {box: SHORT}).go(5).turn(-10).go(5).turn(10).go(10).turn(-10).go(10).turn(10).go(10).turn(-10).go(5).turn(0).go(3);
      return {items: [...band(r.items, 4), ...deck(r.end, 5, 2, ORANGE), car(CAR.sport, -1.3, 4), car(CAR.bike, 1.4, 4)], start: [0, 0, 0], gates: [[0, 20, 0], ...every(r.line, 4).slice(2), [r.end[0], r.end[1] + 14, 0]], width: 6};
    }},
  skyderby: {name: 'Sky derby', kind: 'stunt', group: 'sky', note: 'Ten old cars on a deck without a fence. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 180},
    make() {
      const old = [CAR.old, CAR.van, CAR.taxi, CAR.lowrider, CAR.truck];
      return {items: [...dye(PIECES.deck.make({across: 10, along: 4, height: 0}), [WHITE, BLACK, WHITE]), ...deck([19.8, -6, 0], 5, 1, ORANGE), ...row(10, i => { const a = 36 * i, d = i % 2 ? 9.5 : 5; return [car(old[i % 5], d * Math.cos(a * RAD), d * 1.7 * Math.sin(a * RAD), 0, a + 90)]; }), car(CAR.muscle, -10.5, -21), car(CAR.jeep, 10.5, -21)], start: [0, 0, 0], gates: null};
    }},
  strip: {name: 'Sky airstrip', kind: 'stunt', group: 'sky', note: 'A runway in the sky with two small planes to take off with, and room to land again. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 160},
    make() {
      return {items: [...dye(deck([0, 0, 0], 8, 15), [BLACK]), ...row(16, i => [put('work_light', -10, 6 + i * 11.4, 0, 90), put('work_light', 10, 6 + i * 11.4, 0, -90)]), car(CAR.duster, -4, 10), car(CAR.dodo, 0, 34), car(CAR.fast, 8, 8), put('flag_feather', -9, 1), put('flag_feather_b', 9, 1)], start: [0, 0, 0], gates: null};
    }},
  helix: {name: 'Sky helix', kind: 'stunt', group: 'sky', note: 'A corkscrew road from 220 m down to a deck near the water. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 220},
    make() {
      const r = road([0, 0, 0], 0, {box: SHORT}).go(3).slope(-9).turn(12).go(75).turn(0).slope(-3).go(1), e = r.end;
      return {items: [...deck([0, -24.4, 0], 5, 2, ORANGE), ...band(r.items, 10), ...at(spun(deck([0, 0, 0], 5, 3, ORANGE), r.heading), ...e), car(CAR.sport, -1.4, -14), car(CAR.bike, 1.6, -14)], start: [0, 0, 0], gates: [[0, -2, 0], ...every(r.line, 4).slice(1)], width: 7};
    }},
  rings: {name: 'Helicopter rings', kind: 'stunt', group: 'sky', note: 'Fourteen rings hang over the bay, high and low. Take the helicopter on the island and fly through all of them.', at: {...BAY, z: 40},
    make() {
      const items = row(14, i => { const a = 360 * i / 14, x = -20 + 150 * Math.cos(a * RAD), y = 150 * Math.sin(a * RAD), z = 22 * (1 + Math.sin(3 * a * RAD)); return [put('race_arch', x, y, z, a), {...put('race_arch', x, y, z, a), r: [0, 180, a]}]; });
      return {items: [...items, ...deck([-20, -18, 30], 9, 3, ORANGE), put('beer', -20, 8, 30), put('speaker', -26, 8, 33), put('speaker', -14, 8, 33)], start: [0, 0, 0], gates: null};
    }},
  // --------------------------------------------------------------------------------------------------------- arenas
  derby: {name: 'Demolition derby', kind: 'stunt', group: 'arenas', note: 'A closed arena with fourteen old cars, floodlights and music.', at: APRON,
    make() {
      const old = [CAR.old, CAR.van, CAR.taxi, CAR.lowrider, CAR.muscle, CAR.truck];
      return {items: [...ring(42.7, 2), ...row(14, i => { const a = 360 * i / 14 + 13, d = 27; return [car(old[i % 6], d * Math.cos(a * RAD), d * Math.sin(a * RAD), 0, a + 90)]; }), ...row(4, i => spun([put('floodlight_mast', 47, 47, 0.22, 135)], 90 * i)), ...row(8, i => spun([put('tyre_block_b', 9, 4)], 45 * i)), put('speaker', -38, 38, 3.02, -45), put('speaker', 38, 38, 3.02, 45), car(CAR.jeep, -2, -52), car(CAR.old, 2, -52)], start: [6, -52, 0], gates: null};
    }},
  monster: {name: 'Monster truck show', kind: 'stunt', group: 'arenas', note: 'Two Marshall monster trucks, rows of old cars to crush and ramps to fly off.', at: APRON,
    make() {
      const old = [CAR.old, CAR.taxi, CAR.lowrider, CAR.old], r = (x, y) => row(5, i => [car(old[(i + (x > 0 ? 1 : 0)) % 4], x, y + i * 2.6, 0, 90)]);
      return {items: [...ring(42.7, 1, [BLACK, ORANGE]), ...r(-16, -6), ...r(16, -6), kicker(-16, -16), kicker(-16, 14, 180), kicker(16, -16), kicker(16, 14, 180), ...on(at(PIECES.ramp.make({long: 1, wide: 4, angle: 20}), 0, -18), 0, -18), ...on(at(flip(PIECES.ramp.make({long: 1, wide: 4, angle: 20})), 0, 26), 0, 26), put('bus_part', 0, 4, 0.6), put('wreck_bus', -4, 4, 0, 90), put('wreck_bus', 5, 4, 0, 90), ...row(4, i => spun([put('floodlight_mast', 47, 47, 0.22, 135)], 90 * i)), put('speaker', -38, 38, 3.02, -45), put('speaker', 38, 38, 3.02, 45), car(CAR.monster, -3, -54), car(CAR.monster, 3, -54)], start: [9, -54, 0], gates: null};
    }},
  maze: {name: 'Container maze', kind: 'stunt', group: 'arenas', note: 'A maze as big as a football pitch with one way through. Find the arch on the other side.', at: FIELD,
    make() {
      const n = 8, d = LONG.l + 0.3, seen = new Set(['0,0']), open = new Set(), way = [[0, 0]];
      let seed = 7; const rnd = m => { seed = (seed * 16807) % 2147483647; return seed % m; };
      while (way.length) {
        const [x, y] = way[way.length - 1], next = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => [x + a, y + b]).filter(([a, b]) => a >= 0 && b >= 0 && a < n && b < n && !seen.has(a + ',' + b));
        if (!next.length) { way.pop(); continue; }
        const c = next[rnd(next.length)]; seen.add(c.join()); open.add([x + c[0], y + c[1]].join()); way.push(c);
      }
      const items = [], w = i => (i - n / 2) * d, ks = [WHITE, ORANGE, BLACK];
      for (let i = 0; i <= n; i++) for (let j = 0; j < n; j++) {
        if (!((i === 0 && j === 0) || (i === n && j === n - 1)) && (i === 0 || i === n || !open.has([2 * j, 2 * i - 1].join()))) items.push(put(ks[(i + j) % 3], w(j) + d / 2, w(i), 0, 90));
        if (i === 0 || i === n || !open.has([2 * i - 1, 2 * j].join())) items.push(put(ks[(i + 2 * j) % 3], w(i), w(j) + d / 2));
      }
      return {items: [...items, put('race_arch', w(n) - d / 2, w(n) + 4), car(CAR.buggy, w(0) + 4, w(0) - 12), car(CAR.dirt, w(0) + 8, w(0) - 12)], start: [w(0) + 12, w(0) - 12, 0], gates: null};
    }},
  caddies: {name: 'Golf cart derby', kind: 'stunt', group: 'arenas', note: 'Ten golf carts in a small ring of tyres with four little ramps.', at: YARD,
    make() {
      const R = 24, n = 29;
      return {items: [...row(n, i => { const a = -90 + 360 * (i + 0.5) / n; return i === 0 || i === n - 1 ? [] : [put('tyre_straight', R * Math.cos(a * RAD), R * Math.sin(a * RAD), 0, a + 90)]; }), ...row(10, i => [car(CAR.caddy, 15 * Math.cos(36 * i * RAD), 15 * Math.sin(36 * i * RAD), 0, 36 * i + 90)]), ...row(4, i => spun([kicker(0, -9, 0, false)], 90 * i + 45)), put('balloons', 0, 0), put('beer', -16, -30), put('gazebo_big', 16, -30), put('speaker', -6, -28, 3.02), put('speaker', 6, -28, 3.02), put('parasol_table', 24, -30), put('parasol_table', 28, -30)], start: [0, -32, 0], gates: null};
    }},
  bowling: {name: 'Lorry bowling', kind: 'stunt', group: 'arenas', note: 'Three lanes with ten barrels at the end of each.', at: RUNWAY2,
    make() {
      const lane = x => [...row(8, i => [put('race_barrier_long', x - 5, 60 + i * 13.8, 0, 90)]), ...row(4, r => row(r + 1, i => [{...put('barrel_plastic', x + (i - r / 2) * 1.5, 158 + r * 1.4), f: false}])), put(WHITE, x, 172, 0, 90), put(ORANGE, x, 172, LONG.h, 90)];
      return {items: [...lane(-10), ...lane(0), ...lane(10), ...row(8, i => [put('race_barrier_long', 15, 60 + i * 13.8, 0, 90)]), car(CAR.lorry, 0, 0), car(CAR.truck, -10, 0), car(CAR.caddy, 10, 0), ...lights(20, 150)], start: [5, 0, 0], gates: null};
    }},
  // -------------------------------------------------------------------------------------------------- driving courses
  assault: {name: 'Assault course', kind: 'stunt', group: 'courses', note: 'Slalom, humps, a narrow bridge, a tunnel and a last jump. Made for the Kamacho.', at: RUNWAY2,
    make() {
      const items = [car(CAR.jeep, -2, 0), car(CAR.buggy, 2, 0), ...start(1, 14)], g = [[0, 14, 0]];
      for (let i = 0; i < 6; i++) { const x = i % 2 ? 4 : -4, y = 40 + i * 20; items.push(put('barrier_long', x, y), put('tyre_block_b', x * 1.9, y)); g.push([-x * 0.9, y, 0]); }
      for (let i = 0; i < 4; i++) items.push(kicker(0, 172 + i * 17), kicker(0, 178.7 + i * 17, 180));
      const b = road([0, 256, 0], 0, {wide: 1}).rise(5.5, 12).go(4).rise(-5.5, 12), y = b.end[1] + 20;
      const tunnel = row(4, i => [put(WHITE, -4.4, y + 6 + i * 12.2), put(WHITE, 4.4, y + 6 + i * 12.2), ...row(3, j => [put(j % 2 ? BLACK : ORANGE, 0, y + 1.9 + i * 12.2 + j * 4.07, LONG.h, 90)])]);
      g.push([0, 160, 0], [0, 246, 0], ...every(b.line, 3), [0, y, 0], [0, y + 50, 0], [0, y + 90, 0], [0, y + 140, 0]);
      return {items: [...items, ...on(dye(b.items, [ORANGE]), 0, 256), ...on(tunnel, 0, y), kicker(0, y + 100), put('race_arch', 0, y + 140)], start: [-5, 0, 0], gates: g, width: 9};
    }},
  school: {name: 'Driving school', kind: 'stunt', group: 'courses', note: 'Cones for a slalom, a lane change, a tight turn and a parking bay.', at: APRON,
    make() {
      const cone = (x, y) => put('cone', x, y), line = (x, y0, y1, d = 4) => row(Math.floor((y1 - y0) / d) + 1, i => [cone(x, y0 + i * d)]);
      const items = [car(CAR.taxi, 0, -70), car(CAR.old, 4, -70), ...row(7, i => [cone(0, -50 + i * 10)]), ...line(-3, 24, 40), ...line(3, 24, 40), ...line(2, 48, 60), ...line(8, 48, 60)];
      items.push(...row(13, i => { const a = 180 - 15 * i; return [cone(17 + 12 * Math.cos(a * RAD), 66 + 12 * Math.sin(a * RAD)), cone(17 + 5.5 * Math.cos(a * RAD), 66 + 5.5 * Math.sin(a * RAD))]; }), ...line(22.5, 20, 62, 6), ...line(29, 20, 62, 6));
      items.push(...row(4, i => [cone(22 + i * 4, -14), cone(22 + i * 4, -8), cone(22 + i * 4, -2)]), car(CAR.van, 24, -9, 0, 0, true), car(CAR.truck, 32, -9, 0, 0, true), put('sign_parking', 28, -16, 0.8), put('race_tent_d', -12, -66));
      return {items, start: [-4, -70, 0], gates: [[0, -58, 0], [3, -45, 0], [-3, -35, 0], [3, -25, 0], [-3, -15, 0], [3, -5, 0], [-3, 5, 0], [0, 24, 0], [0, 40, 0], [5, 50, 0], [6.5, 66, 0], [17, 75, 0], [26, 66, 0], [25.7, 40, 0], [25.7, 16, 0], [28, 4, 0]], width: 8};
    }},
  tunnel: {name: 'Tunnel rush', kind: 'stunt', group: 'courses', note: 'Flat out through 120 m of dark tunnel, then a ramp right behind the exit.', at: RUNWAY2,
    make() {
      const y = 110, items = row(10, i => [put([BLACK, WHITE][i % 2], -5.6, y + 6.1 + i * 12.2), put([BLACK, WHITE][i % 2], 5.6, y + 6.1 + i * 12.2), put([BLACK, WHITE][i % 2], -5.6, y + 6.1 + i * 12.2, LONG.h), put([BLACK, WHITE][i % 2], 5.6, y + 6.1 + i * 12.2, LONG.h), ...row(4, j => [put(ORANGE, 0, y + 1.5 + i * 12.2 + j * 3.05, 2 * LONG.h, 90)])]), e = y + 122;
      return {items: [...on(items, 0, y), car(CAR.super, -2, 0), car(CAR.bike, 2, 0), ...start(2, 16), ...ramp(2, 3, 13, e + 25), ...land(2, 4, 13, e + 95), put('race_arch', 0, e + 80, 3)], start: [-5, 0, 0], gates: [[0, 16, 0], [0, y - 5, 0], [0, y + 60, 0], [0, e, 0], [0, e + 22, 0], [0, e + 130, 0], [0, e + 180, 0]], width: 9};
    }},
  rocks: {name: 'Rock crawl', kind: 'stunt', group: 'courses', note: 'Boulders, tree trunks and pipes on a field.', at: MEADOW,
    make() {
      const rock = ['rock_flat', 'rock_flat_b', 'rock_big', 'rock_flat', 'rock_big_c', 'rock_flat_b'], items = [car(CAR.jeep, -2.5, 0), car(CAR.buggy, 2.5, 0), car(CAR.quad, 6, 0), put('race_arch', 0, 10)];
      let s = 5; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
      for (let i = 0; i < 40; i++) items.push(put(rock[i % 6], (rnd() - 0.5) * 16, 24 + i * 2.6, 0.2, Math.round(rnd() * 360 - 180)));
      for (let i = 0; i < 6; i++) items.push(put(i % 2 ? 'tree_log' : 'tree_log_b', (i % 3 - 1) * 3, 138 + i * 6, -0.9, 90 + (i % 3 - 1) * 12));
      for (let i = 0; i < 5; i++) items.push(put('pipes_b', 0, 182 + i * 5, -1.1, 90), put('pipes_b', 7.6, 182 + i * 5, -1.1, 90), put('pipes_b', -7.6, 182 + i * 5, -1.1, 90));
      return {items: [...items, put('race_arch', 0, 216), put('tent_big', -13, 8, 0, 90), put('beach_fire', -13, 2)], start: [-6, 0, 0], gates: null};
    }},
  drift: {name: 'Drift yard', kind: 'stunt', group: 'courses', note: 'Three islands of tyres to slide round, with an old Futo waiting at the line.', at: APRON,
    make() {
      const island = (x, y, r, n) => row(n, i => [put('tyre_bend', x + r * Math.cos(360 * i / n * RAD), y + r * Math.sin(360 * i / n * RAD), 0, 360 * i / n + 90)]), around = (x, y, r, a0, a1, n) => row(n, i => { const a = a0 + (a1 - a0) * i / (n - 1); return [[x + r * Math.cos(a * RAD), y + r * Math.sin(a * RAD), 0]]; });
      return {items: [...island(0, 0, 6, 7), ...island(0, 42, 8, 9), ...island(-36, 21, 7, 8), car(CAR.drift, 14, -50), car(CAR.muscle, 18, -50), ...start(1, -36, 14), put('speaker', 24, -36, 3.02), put('speaker', 24, 58, 3.02), ...lights(52, 21, 'floodlight_mast')], start: [10, -50, 0],
        gates: [[14, -36, 0], ...around(0, 0, 14, 0, 100, 3), ...around(-36, 21, 15, -60, -290, 6), ...around(0, 42, 16, 120, -80, 5), [30, 0, 0], [30, -36, 0]], width: 13};
    }},
  trials: {name: 'Bike trials', kind: 'stunt', group: 'courses', note: 'Beams, pipes, pallets and steps for a bike and a calm hand.', at: YARD,
    make() {
      const beam = road([0, -30, 0], 0, {wide: 1}).slope(13).go(1).slope(0).go(2), e = beam.end, steps = row(4, i => [put('container_small', 10, 22 - i * 3.75, (i - 3) * 0.7, 0)]);
      return {items: [...on(dye(beam.items, [ORANGE, WHITE]), 0, -30), {...topAt(SHORT, [0, e[1] + 6, e[2]], [0, 0, 0])}, ...deck([5, e[1] + 12, e[2]], 5, 1, WHITE), ...steps, ...row(4, i => [put('pipes_b', 10, -4 - i * 5, -1.4, 90)]), ...row(5, i => [put('flatrack', -11, -28 + i * 13, i % 2 ? 0.5 : 0)]), ...row(6, i => [put('tyres_stack_b', -18, -24 + i * 7)]), car(CAR.dirt, -2, -42), car(CAR.bmx, 0, -42), car(CAR.dirt, 2, -42), put('race_tent_d', 14, -42)], start: [-5, -42, 0], gates: null};
    }},
  // --------------------------------------------------------------------------------------------------------- racing
  drag: {name: 'Drag strip', kind: 'race', note: 'A quarter mile between barriers with a start light and an arch at the end.', at: RUNWAY,
    make() {
      return {items: [...row(28, i => [put('race_barrier_long', -9, 6 + i * 14.4, 0, 90), put('race_barrier_long', 9, 6 + i * 14.4, 0, 90)]), put('drag_light', 0, 5), put('race_arch', 0, 0), put('race_arch', 0, 402), ...row(4, i => lights(13, 20 + i * 120)), put('speaker', -11, -4, 3.02), put('speaker', 11, -4, 3.02), put('race_tent_b', 16, -14, 0, 90), put('race_tent_c', 16, -24, 0, 90), car(CAR.drag, -2.4, -12), car(CAR.muscle, 2.4, -12)], start: [6, -14, 0], gates: [[0, 0, 0], [0, 200, 0], [0, 402, 0]], width: 14};
    }},
  eight: {name: 'Figure eight', kind: 'race', note: 'The track crosses itself on a bridge.', at: APRON,
    make() {
      const w = 4, H = 7.6, br = road([0, 0, 0], 0, {wide: w}).rise(H, 14).go(2).rise(-H, 14), l = br.end[1], b = at(br.items, 0, -l / 2), g = [[0, -l / 2 - 6, 0], ...every(br.line, 3).map(p => [p[0], p[1] - l / 2, p[2]]), [6, l / 2 + 14, 0], [28, l / 2 + 20, 0], [46, l / 2, 0], [44, 26, 0], [26, 4, 0], [8, 0, 0], [-8, 0, 0], [-26, -4, 0], [-44, -26, 0], [-46, -l / 2, 0], [-28, -l / 2 - 20, 0], [-6, -l / 2 - 16, 0]];
      return {items: [...on([...dye(b, [ORANGE, WHITE, WHITE, ORANGE]), ...rails(br.line.map(p => [p[0], p[1] - l / 2, p[2]]), 5.6)], 0, 0), ...kerbs(g, {side: 8, skip: [0, 1, 2, 3, 4, 5, 6, 7, 13, 14, 15, 20]}), car(CAR.fast, 2, -l / 2 - 16), car(CAR.sport, -2, -l / 2 - 16)], start: [6, -l / 2 - 22, 0], gates: g, closed: true, laps: 3, width: 11};
    }},
  oval: {name: 'Speed oval', kind: 'race', note: 'Two straights and two banked bends.', at: {x: -2736, y: -664, h: -90},
    make() {
      const R = 27, l = 110, a = at(bank(R, 9), R, l / 2), b = spun(a, 180), side = row(8, i => [put('race_barrier_long', R + 7.5, -48 + i * 13.8, 0, 90), put('race_barrier_long', -R - 7.5, -48 + i * 13.8, 0, 90)]);
      return {items: [...on(dye(a, [BLACK, ORANGE, WHITE]), 0, l / 2), ...on(dye(b, [BLACK, ORANGE, WHITE]), 0, -l / 2), ...side, put('race_arch', R + 0.5, -20), put('race_tent_b', 8, -20, 0, 90), put('race_tent_c', 8, -10, 0, 90), put('drag_light', R - 6, -19), car(CAR.fast, R + 2, -32), car(CAR.super, R - 2, -36), ...row(2, i => lights(8, -30 + 60 * i))], start: [R - 8, -30, 0],
        gates: [[R + 0.5, -20, 0], [R + 0.5, 30, 0], [R + 1.5, l / 2 + 4, 0.6], [0, l / 2 + R + 2.2, 1], [-R - 1.5, l / 2 + 4, 0.6], [-R - 0.5, 20, 0], [-R - 0.5, -30, 0], [-R - 1.5, -l / 2 - 4, 0.6], [0, -l / 2 - R - 2.2, 1], [R + 1.5, -l / 2 - 4, 0.6]], closed: true, laps: 5, width: 12};
    }},
  kart: {name: 'Kart track', kind: 'race', note: 'Short, tight and full of tyres.', at: YARD,
    make() {
      const g = [[-30, -20], [-30, 10], [-22, 28], [-8, 24], [-6, 8], [6, 4], [12, 18], [24, 28], [34, 16], [30, -4], [14, -14], [16, -28], [2, -34], [-16, -34]].map(p => [...p, 0]);
      return {items: [...kerbs(g, {side: 6, k: 'tyre_double', l: 1.8}), put('race_arch', -30, -20), put('race_tent_d', -40, -24), put('race_tent_d', -40, -28), put('drag_light', -35, -19), ...row(6, i => [put('tyre_double', -1 + i * 2, -8)]), car(CAR.caddy, -31.4, -30), car(CAR.caddy, -28.6, -30), car(CAR.kit, -31.4, -36), car(CAR.quad, -28.6, -36)], start: [-36, -30, 0], gates: g, closed: true, laps: 4, width: 9};
    }},
  sand: {name: 'Beach cross', kind: 'race', note: 'Out along the water and back along the dunes, with jumps on both sides.', at: BEACH,
    make() {
      const x = 11, far = 240, g = [[x, 10], [x, 80], [x, 160], [x, far - 14], [9, far + 2], [0, far + 9], [-9, far + 2], [-x, far - 14], [-x, 160], [-x, 80], [-x, 10], [-9, -6], [0, -13], [9, -6]].map(p => [...p, 0]), items = [];
      for (const [i, y] of [50, 110, 180].entries()) items.push(kicker(x, y, 0, false), kicker(x, y + 6.7 + i * 4, 180, false), kicker(-x, y + 30, 180, false), kicker(-x, y + 30 - 6.7 - i * 4, 0, false));
      return {items: [...items, ...row(18, i => [put('race_bale', 0, 12 + i * 13, 0.02, 0)]), ...row(5, i => [put('tyre_straight', 0, far - 12 + i * 0.1, 0, 90)]).slice(0, 1), put('race_arch', x, 24), put('gazebo_big', -20, 20), put('beer', -20, 34), put('speaker', -16, 24, 3.02), ...flags(16, 24), car(CAR.dirt, x - 1.5, 2), car(CAR.dirt, x + 1.5, 2), car(CAR.buggy, x, -6)], start: [14, 0, 0], gates: g, closed: true, laps: 3, width: 9};
    }},
  super: {name: 'Supercross', kind: 'race', note: 'Four lanes in a row with humps, tables and doubles, and a hairpin at each end. For dirt bikes.', at: FIELD,
    make() {
      const X = [-33, -11, 11, 33], y = 42, items = [], g = [];
      X.forEach((x, i) => {
        const d = i % 2 ? -1 : 1, h = d > 0 ? 0 : 180, up = p => kicker(x, d * p, h, true), dn = p => kicker(x, d * p, wrap180(h + 180), true);
        items.push(...[[up(-26), dn(-19.3), up(-8), dn(-1.3), up(12), dn(18.7)], [up(-24), dn(-10), up(8), dn(22)], [up(-28), dn(-21.3), up(-14.6), dn(-7.9), up(10), dn(26)], [up(-20), dn(-13.3), up(4), dn(18)]][i]);
        g.push([x, d * -36], [x, d * 32], [x + (i < 3 ? 5 : 3), d * (y + 3)]);
        if (i < 3) g.push([x + 17, d * (y + 3)]);
      });
      g.push([40, -52], [20, -56], [-20, -56], [-32, -52]);
      const gates = g.map(p => [...p, 0]);
      return {items: [...items, ...row(3, i => row(5, j => [put('tyre_straight', -22 + i * 22, -24 + j * 12, 0, 90)])), put('race_arch', -33, -34), ...row(4, i => spun([put('floodlight_mast', 52, 58, 0.22, 135)], 90 * i)), put('speaker', 0, -46, 3.02), put('race_tent_b', -8, -48), put('race_tent_c', 8, -48), car(CAR.dirt, -34.5, -44), car(CAR.dirt, -31.5, -44), car(CAR.quad, -33, -48)], start: [-39, -44, 0], gates, closed: true, laps: 3, width: 12};
    }},
  city: {name: 'Container city', kind: 'race', note: 'A street race between blocks of containers.', at: APRON,
    make() {
      const s = 32, items = [], ks = [WHITE, ORANGE, BLACK];
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = 0; k < 6; k++) for (let z = 0; z < 1 + ((i + 2 * j + 5) % 3 === 0 ? 1 : 0); z++) { const c = ks[(i + j + 2 + z) % 3]; if (k === 1 || k === 4) continue; items.push(put(c, i * s + (k < 3 ? -6.15 : 6.15), j * s + (k % 3 - 1) * 8, z * LONG.h, 90)); }
      const a = s / 2, b = s * 1.5, g = [[-b, -a], [-b, b - 6], [-b + 6, b], [-a - 6, b], [-a, b - 6], [-a, a + 6], [-a + 6, a], [a - 6, a], [a, a + 6], [a, b - 6], [a + 6, b], [b - 6, b], [b, b - 6], [b, -a + 6], [b - 6, -a], [a + 6, -a], [a, -a - 6], [a, -b + 6], [a - 6, -b], [-b + 6, -b], [-b, -b + 6]].map(p => [...p, 0]);
      return {items: [...items, put('race_arch', -b, -a), ...row(4, i => spun([put('floodlight_tall', 60, 60, 0.22, 135)], 90 * i)), ...[[-b, b, 1, 1], [b, b, -1, 1], [b, -a, -1, -1], [-b, -b, 1, -1]].map(([x, y, u, v]) => put('tyre_straight', x - u * 6, y + v * 6, 0, u * v > 0 ? 45 : -45)), car(CAR.sport, -b - 1.6, -a - 12), car(CAR.drift, -b + 1.6, -a - 14)], start: [-b - 6, -a - 10, 0], gates: g, closed: true, laps: 2, width: 11};
    }},
  fly: {name: 'Flyover circuit', kind: 'race', note: 'Half of the lap is on the ground, the other half on a bridge 9 m up with a bend in it.', at: APRON,
    make() {
      const r = road([40, -34, 0], 0, {wide: 3}).rise(9, 13).turn(9).go(10).turn(9).go(10), e = r.end, d = road(e, r.heading, {wide: 3}).rise(-9, 13), f = d.end;
      const g = [[40, -50, 0], ...every(r.line, 3), ...every(d.line, 2).slice(1), [f[0], f[1] - 16, 0], [f[0] + 10, f[1] - 32, 0], [f[0] + 26, f[1] - 30, 0], [-10, -52, 0], [10, -70, 0], [28, -82, 0], [39, -70, 0]];
      return {items: [...on([...dye(r.items, [WHITE, ORANGE, WHITE]), ...dye(d.items, [WHITE, ORANGE, WHITE]), ...rails([...r.line, ...d.line.slice(1)], 4.3)], 40, -34), ...kerbs(g, {side: 8, skip: [...g.keys()].filter(i => g[i][2] > 0.1 || i < 2)}), car(CAR.fast, 41.6, -60), car(CAR.super, 38.4, -62)], start: [48, -58, 0], gates: g, closed: true, laps: 3, width: 10};
    }},
  dash: {name: 'Runway dash', kind: 'race', note: 'The whole length of the runway, round the tyres and back.', at: RUNWAY,
    make() {
      const g = [[14, 0], [14, 200], [14, 480], [14, 620], [11, 646], [0, 658], [-11, 646], [-14, 620], [-14, 480], [-14, 200], [-14, 0], [-11, -26], [0, -38], [11, -26]].map(p => [...p, 0]), end = (y, d) => row(5, i => { const a = 180 * i / 4; return [put('tyre_straight', 5 * Math.cos(a * RAD), y + d * 5 * Math.sin(a * RAD), 0, a + 90)]; });
      return {items: [...end(640, 1), ...end(-18, -1), ...row(22, i => [put('cone', 0, 20 + i * 28)]), ...row(6, i => [put('race_marker_b', 23, 570 + i * 10)]), put('race_arch', 14, 0), put('drag_light', 4, 4), put('race_tent_b', 28, -4, 0, 90), put('race_tent_c', 28, 6, 0, 90), car(CAR.super, 16, -8), car(CAR.fast, 12, -10)], start: [20, -6, 0], gates: g, closed: true, laps: 2, width: 13};
    }},
  skyoval: {name: 'Sky speedway', kind: 'race', note: 'Two long straights and two wide bends, 150 m over the bay and without a fence. You start on the island below, next to a helicopter to fly up with.', at: {...BAY, z: 150},
    make() {
      const r = road([0, 0, 0], 0, {wide: 3}).go(8).turn(15).go(12).turn(0).go(8).turn(15).go(12);
      return {items: [...dye(r.items, [WHITE, ORANGE, WHITE, BLACK, ORANGE, BLACK]), ...deck([LONG.w * 4, 20, 0], 5, 2, ORANGE), car(CAR.super, 1.5, 8), car(CAR.fast, -1.5, 8), car(CAR.sport, 11, 30)], start: [0, 0, 0], gates: r.line.slice(0, 40).filter((_, i) => i % 2 === 0), closed: true, laps: 3, width: 8};
    }},
  airfield: {name: 'Airfield lap', kind: 'race', note: 'A long lap round the airfield in the Keys, marked with cones.', at: KEYS,
    make() {
      const g = [[14, 20], [14, 160], [16, 300], [6, 390], [-8, 398], [-16, 370], [-12, 300], [-18, 220], [-10, 150], [-18, 80], [-14, 10], [-4, -14], [8, -10]].map(p => [...p, 0]);
      return {items: [...kerbs(g, {side: 7.5, k: 'tyre_straight'}), kicker(14, 230), ...row(14, i => [put('cone', 21, 40 + i * 24), put('cone', 0, 60 + i * 20)]), put('race_arch', 14, 20), put('race_tent_b', 25, 14, 0, 90), put('race_tent_c', 25, 24, 0, 90), car(CAR.fast, 12.4, 6), car(CAR.muscle, 15.6, 4)], start: [20, 6, 0], gates: g, closed: true, laps: 2, width: 12};
    }},
  farm: {name: 'Tractor derby', kind: 'race', note: 'Three laps round the hay bales in tractors.', at: FIELD,
    make() {
      const g = [[-40, 0], [-38, 30], [-20, 42], [0, 30], [20, 42], [40, 30], [42, 0], [36, -28], [14, -34], [0, -20], [-16, -34], [-36, -26]].map(p => [...p, 0]);
      return {items: [...kerbs(g, {side: 8, k: 'race_bale', l: 1.4}), ...row(5, i => [put('hay_stack', -20 + i * 10, 4, 0.18, 0)]), put('hay_wall', -8, 8), put('hay_wall', 8, 8), put('race_arch', -40, 0), put('hay_machine', 56, 10), put('haybales_load', 56, -10, 1.29), put('bbq_smoker', -54, 4), put('picnic', -54, -4), car(CAR.tractor, -42, -12), car(CAR.tractor, -38, -14), car(CAR.tractor, -42, -20), car(CAR.quad, -38, -22)], start: [-48, -10, 0], gates: g, closed: true, laps: 3, width: 13};
    }},
  loopy: {name: 'Loop circuit', kind: 'race', note: 'A lap with a loop on each straight.', at: APRON,
    make() {
      const a = on(curve(8, -9, 351, 0, 0.04, 9), 0, 0), b = spun(curve(8, -9, 351, 0, 0.04, 9), 180), x = 24, one = at(a.map(({o, ...i}) => i), x - 9, -4), two = at(b, -x + 9, 4);
      const g = [[x - 9, -52, 0], [x - 9, -20, 0], [x, 22, 0], [x, 50, 0], [x - 10, 66, 0], [0, 70, 0], [-x + 19, 66, 0], [-x + 9, 52, 0], [-x + 9, 20, 0], [-x, -22, 0], [-x, -50, 0], [-x + 10, -68, 0], [0, -72, 0], [x - 14, -66, 0]];
      return {items: [...on(one, x - 9, -4), ...on(two, -x + 9, 4), ...kerbs(g, {side: 8, skip: [0, 1, 2, 8, 9]}), put('race_arch', x - 9, -52), car(CAR.super, x - 7, -64), car(CAR.fast, x - 11, -66)], start: [x - 1, -62, 0], gates: g, closed: true, laps: 3, width: 11};
    }},
};
function wrap180(a) { return a > 180 ? a - 360 : a; }
