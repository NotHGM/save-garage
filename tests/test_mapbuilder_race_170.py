"""The Map builder's stunt maps, tracks and AI drivers (ui/builder-maps.js, ui/builder-race.js), run in node: every
ready map goes into a save as it is, every one with a race can be driven to the end by the drivers, and a build code
with a track in it comes back whole while a damaged one is refused."""
import json
import math
import pathlib
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import nodescript
import synth  # noqa: F401  the engine's folder on the path
import placed
import teleport
import test_mapbuilder_170 as mb

UI = pathlib.Path(__file__).resolve().parent.parent / 'ui'
MODULES = ('builder.js', 'builder-pieces.js', 'builder-mapkit.js', 'builder-maps.js', 'builder-maps-more.js', 'builder-race.js', 'teleport-map.js')

SCRIPT = r"""
import fs from 'fs'; import zlib from 'zlib';
const U = %s, cat = JSON.parse(fs.readFileSync(new URL('cat.json', U)));
const {encode, decode, CODE} = await import(U + 'builder.js'), {MAPS, MAP_GROUPS, placeMap} = await import(U + 'builder-maps.js');
const {makeWorld, makeTrack, createRace, grid} = await import(U + 'builder-race.js'), {parseGround, groundAt} = await import(U + 'teleport-map.js');
const G = parseGround(zlib.gunzipSync(fs.readFileSync(new URL('ground.bin.gz', U))).buffer.slice(0));
const floor = (x, y) => { const g = groundAt(G, x, y, 'street'); return g.problem ? 0 : g.surface; };
const T = new Map([...cat.objects, ...cat.vehicles].map(o => [o.k, o])), boxOf = k => T.get(k).box;
const out = {maps: {}, codes: {}, bad: []};
const race = (world, track, laps, width, n, seconds, skill = 0.88) => {
  const R = createRace({world, track, laps, width, cars: Array.from({length: n}, (_, i) => ({id: i, skill}))});
  let down = 1;
  for (let k = 0; k < 60 * seconds && R.cars.some(c => c.end === null); k++) { R.step(1 / 60); for (const c of R.cars) if (c.on) down = Math.min(down, c.u[2]); }
  return {ends: R.cars.map(c => c.end), down, order: R.order().map(c => c.id)};
};
for (const [id, M] of Object.entries(MAPS)) {
  const m = placeMap(id, floor), row = out.maps[id] = {name: M.name, note: M.note, kind: M.kind, group: M.group, items: m.items, start: m.start, gates: m.race?.gates || null, closed: m.race?.closed, laps: m.race?.laps, width: m.race?.width};
  row.up = m.start[2] - floor(m.start[0], m.start[1]);
  if (m.items.some(i => !T.has(i.k)) || !m.race) continue;
  const world = makeWorld({floor, items: m.items.filter(i => !i.k.startsWith('v:') || i.f), boxOf});
  Object.assign(row, race(world, makeTrack(m.race.gates, m.race.closed), m.race.laps, m.race.width, 3, 300));
}
// a flat square course of our own, two laps: harder drivers are faster, and the grid stands behind the line
const flat = makeWorld({floor: () => 0, items: [], boxOf}), sq = makeTrack([[0, 0, 0], [0, 150, 0], [150, 150, 0], [150, 0, 0]], true);
out.easy = race(flat, sq, 2, 12, 2, 300, 0.72); out.hard = race(flat, sq, 2, 12, 2, 300, 1.04);
// a checkpoint far below the road: a driver goes over it, not through it
out.missed = race(flat, makeTrack([[0, 0, 0], [0, 150, -20], [150, 150, 0], [150, 0, 0]], true), 1, 12, 2, 300).ends;
out.grid = grid(sq, 6, 12).map(g => g.p);
// your own car: gas drives it, and it isn't in the race before the count is over
const own = createRace({world: flat, cars: [{id: 'me', player: true}], start: {p: [0, 0, 0], h: 0}});
own.step(0.2, {gas: 1, steer: 0}); const held = own.player.p[1];
for (let i = 0; i < 60 * 8; i++) own.step(1 / 60, {gas: 1, steer: 0});
out.own = [held, own.player.p[1], own.player.p[0]];
out.groups = MAP_GROUPS.map(g => g[0]);

const lim = {maxItems: 60, maxVehicles: 16, bounds: {x: [-9999, 9999], y: [-9999, 9999], z: [-50, 1500]}}, known = new Map([['cone', 1]]);
const item = {k: 'cone', p: [1.5, 2, 3], r: [0, 10, 90], f: true, g: 2}, track = {gates: [[1, 2, 3], [40.25, 50, 3]], closed: true, laps: 3, rivals: 5, level: 'hard', width: 14};
out.codes.track = (await decode(await encode([item], [1, 2, 3], track), known, lim)).race;
out.codes.none = (await decode(await encode([item], [1, 2, 3]), known, lim)).race;
out.codes.empty = (await decode(await encode([item], null, {...track, gates: []}), known, lim)).race;
// a build code made before tracks were in them
out.codes.old = await decode('SGMB1-' + zlib.deflateRawSync(Buffer.from(JSON.stringify({i: [['cone', [1, 2, 3], [0, 0, 0], 1, 0]], s: null}))).toString('base64url'), known, lim);
const deny = async more => { try { await decode(await encode([item], null, {...track, ...more}), known, lim); out.bad.push(['taken', more]); } catch { out.bad.push('refused'); } };
await deny({gates: [[1, 2, 99999]]}); await deny({gates: Array(41).fill([1, 2, 3])}); await deny({laps: 0}); await deny({laps: 21}); await deny({laps: 1.5});
await deny({rivals: 8}); await deny({rivals: -1}); await deny({level: 'unfair'}); await deny({width: 4}); await deny({width: 21});
const raw = async t => { try { await decode('SGMB1-' + zlib.deflateRawSync(Buffer.from(JSON.stringify({i: [], s: null, t}))).toString('base64url'), known, lim); out.bad.push(['taken', t]); } catch { out.bad.push('refused'); } };
await raw(null); await raw(5); await raw([]); await raw([[['1', 2, 3]], 1, 1, 1, 1, 10]); await raw(['x', 1, 1, 1, 1, 10]);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Maps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            for f in MODULES:
                shutil.copy(UI / f, d / f)
            shutil.copy(UI / 'map' / 'ground.bin.gz', d / 'ground.bin.gz')
            (d / 'package.json').write_text('{"type": "module"}', encoding='utf-8')
            (d / 'cat.json').write_text(json.dumps(placed.catalogue()), encoding='utf-8')
            r = nodescript.run(['node', '--input-type=module', '-e', SCRIPT % json.dumps(d.as_uri() + '/')], capture_output=True, text=True, timeout=900)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.out = json.loads(r.stdout)
        cls.maps = cls.out['maps']

    def test_every_map_goes_into_a_save(self):
        """As it is: known objects, at most what a build holds, its start too, and it reads back the same."""
        self.assertGreaterEqual(len(self.maps), 74)
        for name, m in self.maps.items():
            items = m['items']
            self.assertLessEqual(len(items), placed.MAX_ITEMS, name)
            self.assertLessEqual(sum(x['k'].startswith('v:') for x in items), placed.MAX_VEHICLES, name)
            b, _ = placed.apply(mb.make(), {'items': items, 'start': m['start']})
            got = placed.read(b)['items']
            self.assertEqual([x['k'] for x in got], [x['k'] for x in items], name)
            for a, c in zip(got, items):
                for x, y in zip(a['p'], c['p']):
                    self.assertAlmostEqual(x, y, 2, name)

    def test_every_map_starts_on_the_ground(self):
        """The game puts the player on the nearest ground, whatever height the save asks for (the owner's tests of Sky road
        and of a roof), so a map in the sky has a helicopter next to the start."""
        for name, m in self.maps.items():
            self.assertLess(abs(m['up']), 0.5, name)
            x, y, z = m['start']
            near = [i for i in m['items'] if i['k'].startswith('v:') and math.dist(i['p'], (x, y, z)) < 25]
            self.assertTrue(near, name)
            if min(i['p'][2] for i in m['items'] if i['f']) > z + 50:
                self.assertIn('heli', [placed.VEHICLES[i['k']][0] for i in near], name)
        self.assertEqual({n for n, m in self.maps.items() if min(i['p'][2] for i in m['items'] if i['f']) > 50}, {'sky', 'halo', 'cloud', 'skyloop', 'stones', 'slalom', 'skyderby', 'strip', 'helix', 'skyoval'})

    def test_every_race_can_be_finished(self):
        raced = [n for n, m in self.maps.items() if m['gates']]
        self.assertGreaterEqual(len(raced), 10)
        for name in raced:
            for end in self.maps[name]['ends']:
                self.assertIsNotNone(end, '%s: a driver never arrived' % name)
                self.assertGreater(end, 5, name)
        self.assertEqual({n for n, m in self.maps.items() if m['kind'] == 'race'} - set(raced), set())

    def test_a_missed_checkpoint_does_not_hang_the_race(self):
        """A driver that jumps over a checkpoint goes back to it, and after a few tries on past it."""
        self.assertNotIn(None, self.out['missed'])

    def test_a_loop_is_driven_upside_down(self):
        self.assertLess(self.maps['loops']['down'], -0.9)
        self.assertGreater(self.maps['hops']['down'], 0)

    def test_drivers(self):
        self.assertLess(min(self.out['hard']['ends']), min(self.out['easy']['ends']))
        self.assertEqual(len({tuple(p) for p in self.out['grid']}), 6)
        self.assertTrue(all(p[1] < 0 for p in self.out['grid']), self.out['grid'])       # the course sets off north
        held, y, x = self.out['own']
        self.assertAlmostEqual(held, 0, 3)
        self.assertGreater(y, 60)
        self.assertAlmostEqual(x, 0, 1)

    def test_codes(self):
        c = self.out['codes']
        self.assertEqual(c['track'], {'gates': [[1, 2, 3], [40.25, 50, 3]], 'closed': True, 'laps': 3, 'rivals': 5, 'level': 'hard', 'width': 14})
        self.assertIsNone(c['none'])
        self.assertIsNone(c['empty'])
        self.assertIsNone(c['old']['race'])
        self.assertEqual(len(c['old']['items']), 1)
        self.assertEqual([x for x in self.out['bad'] if x != 'refused'], [])
        self.assertEqual(len(self.out['bad']), 15)

    def test_names_and_pictures(self):
        self.assertEqual({p.stem for p in (UI / 'art' / 'maps').glob('*.webp')}, set(self.maps))
        self.assertEqual(len({m['name'] for m in self.maps.values()}), len(self.maps))
        self.assertTrue(all(m['note'] for m in self.maps.values()))

    def test_every_stunt_map_is_in_a_group(self):
        """The page lists them by group: one without would never be seen, and an empty group would be a bare heading."""
        self.assertEqual({m['group'] for m in self.maps.values() if m['kind'] == 'stunt'}, set(self.out['groups']))
        self.assertEqual({m.get('group') for m in self.maps.values() if m['kind'] == 'race'}, {None})


class Races(unittest.TestCase):
    def test_the_games_races(self):
        """Names, places and checkpoints only, on the map."""
        d = json.loads((UI / 'map' / 'races.json').read_text(encoding='utf-8'))
        self.assertEqual(d['format'], 'sg-races/1')
        self.assertEqual(len(d['races']), 12)
        bounds, meets = placed.read(mb.make())['bounds'], {}
        for r in d['races']:
            vc = r['series'] == "Hit 'n' Run VC"
            self.assertEqual(set(r), {'name', 'series', 'gates', 'ramps', 'meet', 'go'})
            self.assertIn(r['meet'], ('Salton', 'La Perle', 'Ocean Beach', 'Gloriana Key') if vc else ("Redshaw's", 'Ranchers', 'Big Pine'))
            self.assertEqual(meets.setdefault(r['meet'], r['go']), r['go'])      # one place for each meet
            x, y, z = r['go']                                                    # on the ground beside the organiser
            self.assertLess(abs(teleport.ground(x, y)['surface'] - z), .6, r['name'])
            self.assertRegex(r['name'], r"^[A-Z][A-Za-z ]+$")
            self.assertGreaterEqual(len(r['gates']), 8)
            for g in r['gates']:
                self.assertEqual(len(g), 4)
                for a, v in zip('xyz', g):
                    lo, hi = bounds[a]
                    self.assertTrue(lo <= v <= hi, r['name'])

    def test_ramps_stand_in_the_street(self):
        """The checkpoints lie on corners and at the roadside, so ramps put there stood beside the middle of the road (the
        owner's test of Little Cuba Run). Each race has its own places: near the course, on the ground, apart."""
        d = json.loads((UI / 'map' / 'races.json').read_text(encoding='utf-8'))
        for r in d['races']:
            self.assertGreaterEqual(len(r['ramps']), 6, r['name'])
            for x, y, z, h in r['ramps']:
                near = min(r['gates'], key=lambda g: math.dist(g[:2], (x, y)))
                self.assertLess(math.dist(near[:2], (x, y)), 50, r['name'])
                if [x, y, z, h] not in r['gates']:                         # moved to the middle: only where the street is on the ground
                    self.assertLess(abs(teleport.ground(x, y)['surface'] - z), 1, r['name'])
            for i, a in enumerate(r['ramps']):
                for b in r['ramps'][:i]:
                    self.assertGreater(math.dist(a[:2], b[:2]), 25, r['name'])
        cuba = next(r for r in d['races'] if r['name'] == 'Little Cuba Run')
        self.assertFalse([p for p in cuba['ramps'] if p in cuba['gates']])
        js = (UI / 'builder.js').read_text(encoding='utf-8')
        self.assertIn('const G = RACES[S.game].ramps', js)

    def test_a_race_is_never_sent(self):
        """The save holds no route, so the track stays out of the edit, and the page says so."""
        js = (UI / 'builder.js').read_text(encoding='utf-8')
        with self.assertRaises(Exception):
            placed.apply(mb.make(), {'items': [], 'race': {'gates': []}})
        self.assertTrue(re.search(r'save-garage-builder-track', js))


if __name__ == '__main__':
    unittest.main()
