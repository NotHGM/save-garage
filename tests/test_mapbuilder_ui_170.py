"""The Map builder's page (ui/builder.js, ui/builder3d.js): the ready pieces, the rotation the game uses and the build
codes, run in node; every ready piece goes into a save as it is, and the page is reachable from the Edit step."""
import json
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
import test_mapbuilder_170 as mb

UI = pathlib.Path(__file__).resolve().parent.parent / 'ui'
APP = (UI / 'app.js').read_text(encoding='utf-8')

SCRIPT = r"""
import {PIECES, matrix, moved, encode, decode, CODE} from %s;
const out = {pieces: {}};
for (const [id, P] of Object.entries(PIECES)) for (const pick of [2, 3, 4]) {
  const v = Object.fromEntries(P.fields.map(f => [f[0], f[pick]]));
  out.pieces[id + pick] = P.make(v).map(x => ({...x, r: x.r.map(a => a + 0)}));
}
// a loop: the tops' middles are on one circle, and each container's up points at its middle
const loop = PIECES.loop.make({radius: 8}), H = 2.82;
out.loop = loop.map(it => { const t = moved(it.p, it.r, [0, 0, H]), m = matrix(it.r); return {top: t, up: [m[0][2], m[1][2], m[2][2]]}; });
out.turn = matrix([0, 0, 90]).map(r => r.map(x => Math.round(x)));
const lim = {maxItems: 60, maxVehicles: 1, bounds: {x: [-9999, 9999], y: [-9999, 9999], z: [-50, 1500]}}, known = new Map([['cone', 1], ['v:1044926f', 1]]);
const item = (k, p = [1.5, 2, 3]) => ({k, p, r: [0, 10, 90], f: true, g: 2});
const code = await encode([item('cone'), item('v:1044926f')], [1, 2, 3]);
out.code = [code.startsWith(CODE), await decode(' ' + code + '\n', known, lim)];
out.bad = [];
const deny = async t => { try { await decode(t, known, lim); out.bad.push('taken'); } catch { out.bad.push('refused'); } };
await deny('hello'); await deny(code.slice(0, -8)); await deny(CODE + 'AAAA');
await deny(await encode([item('nope')], null)); await deny(await encode([item('cone', [1, 2, 99999])], null));
await deny(await encode([item('v:1044926f'), item('v:1044926f')], null)); await deny(await encode(Array(61).fill(item('cone')), null));
await deny(await encode([], [1, 2, 99999]));
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            m = pathlib.Path(d) / 'builder.js'
            for f in ('builder.js', 'builder-pieces.js', 'builder-mapkit.js', 'builder-maps.js', 'builder-maps-more.js', 'builder-race.js'):
                (pathlib.Path(d) / f).write_text((UI / f).read_text(encoding='utf-8'), encoding='utf-8')
            (pathlib.Path(d) / 'package.json').write_text('{"type": "module"}', encoding='utf-8')      # whatever node thinks of .js
            r = nodescript.run(['node', '--input-type=module', '-e', SCRIPT % json.dumps(m.as_uri())], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.out = json.loads(r.stdout)

    def test_the_cruise_ship_lies_in_the_sea(self):
        # the PC test of 1 January 2027: put down by its box it was wrong by metres; only on the water, not on land
        js = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'builder.js').read_text('utf-8')
        part = js[js.index('  const draught ='):]; part = part[:part.index(chr(10))]
        p = nodescript.run(['node', '-e', part + "console.log(JSON.stringify([draught('cruise_ship', 0), draught('cruise_ship', 12), draught('barge', 0)]))"], capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(p.stdout), [8.5, 0, 0])
        self.assertIn('- draught(k, z))', js)

    def test_every_piece_goes_into_a_save(self):
        """At its smallest, largest and usual size: known objects, and no more than a build holds."""
        for name, items in self.out['pieces'].items():
            if len(items) > placed.MAX_ITEMS:
                self.fail('%s has %d objects' % (name, len(items)))
            b, _ = placed.apply(mb.make(), {'items': [dict(x, p=[x['p'][0] - 2264, x['p'][1] - 1230, x['p'][2] + 5], g=1) for x in items]})
            self.assertEqual(len(placed.read(b)['items']), len(items), name)

    def test_the_loop_is_a_loop(self):
        r = 8
        for x in self.out['loop']:
            _, y, z = x['top']
            self.assertAlmostEqual((y ** 2 + (z - 0.04 - r) ** 2) ** .5, r, 3)
            self.assertAlmostEqual(x['up'][1], -y / r, 3)                 # up is towards the middle
            self.assertAlmostEqual(x['up'][2], -(z - 0.04 - r) / r, 3)
        self.assertAlmostEqual(self.out['loop'][0]['top'][2], 0.04, 3)       # level with the ground where you drive in
        self.assertEqual(self.out['turn'], [[0, -1, 0], [1, 0, 0], [0, 0, 1]])   # heading 90 is west

    def test_codes(self):
        ok, got = self.out['code']
        self.assertTrue(ok)
        self.assertEqual(got['items'][0], {'k': 'cone', 'p': [1.5, 2, 3], 'r': [0, 10, 90], 'f': True, 'g': 2})
        self.assertEqual(got['start'], [1, 2, 3])
        self.assertEqual(set(self.out['bad']), {'refused'})


class Wiring(unittest.TestCase):
    def test_reachable(self):
        self.assertIn("['builder', 'Map builder', 'cube']", APP)
        self.assertIn("'cube', 'builder', '', ['builder']]", APP)
        self.assertIn('redesign/builder.css', (UI / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('data-act="mb-open"', APP)
        self.assertIn("if (a === 'mb-open') { mbOpen(); return; }", APP)

    def test_pictures(self):
        """Every object has its picture, and there is none for an object that is gone."""
        have = {p.stem for p in (UI / 'art' / 'props').glob('*.webp')}
        self.assertEqual(have, set(placed.OBJECTS))

    def test_every_model_can_be_listed(self):
        """The page takes every object's 3D model from the list: room for all of them, and each key in a form it reads."""
        js = (UI / 'builder-models.js').read_text(encoding='utf-8')
        self.assertLessEqual(len(placed.OBJECTS), int(re.search(r'j\.props \|\| \{\}\)\.slice\(0, (\d+)\)', js)[1]))
        self.assertEqual([k for k in placed.OBJECTS if not re.fullmatch('[a-z0-9_]{1,40}', k)], [])

    def test_the_teleport_map_is_untouched(self):
        """What the builder needs of the shared map (ui/map3d/scene.js) is off unless asked for."""
        js = (UI / 'map3d' / 'scene.js').read_text(encoding='utf-8')
        for s in ('const VEX = opts.vex || RELIEF', 'opts.grain || 0', 'opts.grain ? grainTexture() : null', 'if (opts.walls && mat.map)', 'opts.beforeRender?.()'):
            self.assertIn(s, js)
        for other in ('teleport-map.js',):
            t = (UI / other).read_text(encoding='utf-8')
            for name in ('trueGround', 'freeCamera', 'walls:', 'grain:'):
                self.assertNotIn(name, t)

    def test_buttons_have_actions(self):
        """Each data-mb of the studio is one of its actions (a checkbox is read in the change listener)."""
        js = (UI / 'builder.js').read_text(encoding='utf-8')
        acts = js[js.index('  const acts = {'):js.index('  function side(k)')]
        used = set(re.findall(r'data-mb="([a-z]+)"', js)) | set(re.findall(r"btn\('([a-z]+)'", js)) | set(re.findall(r"cam\('([a-z]+)'", js))
        for a in used - {'others'}:
            self.assertRegex(acts, r'\b%s\(' % a)

    def test_shapes_known(self):
        """Every way an object is drawn that the engine names is drawn by the 3D view (a plain box needs no case)."""
        js = (UI / 'builder3d.js').read_text(encoding='utf-8')
        drawn = set(re.findall(r"s === '([a-z]+)'", js)) | {'box', 'slab', 'panel'}
        self.assertLessEqual({o['shape'] for o in placed.catalogue()['objects']}, drawn)
        for kind in {v['kind'] for v in placed.catalogue()['vehicles']}:
            self.assertRegex(js, r'\b%s: \[' % kind)


if __name__ == '__main__':
    unittest.main()
