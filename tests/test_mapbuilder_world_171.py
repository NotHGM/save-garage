"""The Map builder's real world (ui/builder-world*.js): which tiles are wanted round the camera, what goes when memory runs
short, how a hosted file is read, what a computer gets, and that nothing of it reaches a computer without the host or the
Teleport tab."""
import json
import pathlib
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import nodescript

UI = pathlib.Path(__file__).resolve().parent.parent / 'ui'
read = lambda f: (UI / f).read_text(encoding='utf-8')

SCRIPT = r"""
import * as W from %s;
const out = {};
const no = f => { try { f(); return 'taken'; } catch { return 'refused'; } };
const mid = {}, near = {}, far = {'0_0': 9, '-3_1': 9, '40_0': 9};
for (let x = -20; x < 20; x++) for (let y = -20; y < 20; y++) { mid[x + '_' + y] = 1000; if (x < 0) near[x + '_' + y] = 5000; }
const M = W.readManifest({format: 'sg-world/1', cell: 128, rev: 'abc', mid, low: mid, far, near: {...near, '../x': 5, '1_1_1': 4}, water: true});
out.manifest = [M.mid.size, M.near.size, M.rev, M.water];
out.bad = [no(() => W.readManifest(null)), no(() => W.readManifest({format: 'sg-world/2', cell: 128, mid: {}})), no(() => W.readManifest({format: 'sg-world/1', cell: 64, mid: {}}))];
const L = W.LEVELS.high, cam = {x: -300, y: 10, h: 2, tx: -340, ty: 10}, list = W.wantedTiles(cam, L, M);
out.first = list[0].key + list[0].tier;
out.sorted = list.every((t, i) => !i || list[i - 1].order <= t.order);
out.reach = [Math.max(...list.filter(t => t.tier === 'mid').map(t => t.d)) <= L.mid, Math.max(...list.filter(t => t.tier === 'near').map(t => t.d)) <= L.near];
out.once = new Set(list.map(t => t.key + t.tier)).size === list.length;
out.lowBehind = list.filter(t => t.tier === 'low').every(t => t.d > L.mid * 0.9 && t.d <= L.low);
out.covered = (() => { const got = new Set(list.map(t => t.key)); for (const k of M.mid.keys()) { const [x, y] = k.split('_').map(Number); if (W.tileDistance(x, y, cam) <= L.low && !got.has(k)) return k; } return ''; })();
out.blocks = W.wantedBlocks(cam, L, M).map(b => b.key);
out.sides = [W.pictureSide(512, 10, [20, 100]), W.pictureSide(512, 50, [20, 100]), W.pictureSide(512, 500, [20, 100]), W.pictureSide(256, 500, [20, 100]), W.pictureSide(64, 500, [20, 100])];
out.nearIsMid = list.filter(t => t.tier === 'near').every(t => list.some(o => o.key === t.key && o.tier === 'mid'));
out.east = W.wantedTiles({x: 600, y: 10, h: 2, tx: 640, ty: 10}, L, M).filter(t => t.tier === 'near').length;      // no near files there
const ahead = list.find(t => t.key === '-5_0' && t.tier === 'mid'), behind = list.find(t => t.key === '-1_0' && t.tier === 'mid');
out.ahead = [ahead.order < behind.order, ahead.d, behind.d];
out.low = W.wantedTiles(cam, W.LEVELS.low, M).filter(t => t.tier === 'near').length;
out.sky = W.wantedTiles({...cam, h: 4000}, L, M).length;
// a tile held stays a little longer than it takes to be wanted, so nothing flickers at the edge
const edge = {x: -129 - L.near, y: 64, h: 2, tx: -900, ty: 64}, wants = has => W.wantedTiles(edge, L, M, has).some(t => t.key === '-1_0' && t.tier === 'near');
out.keep = [wants(() => false), wants(k => k === '-1_0')];
out.level = Object.values(W.LEVELS).map(l => [l.memory, l.mid, l.jobs, l.low, l.far]);
const P = (id, uses, used, want, order, pinned) => ({id, uses, used, want, order, pinned}), pic = (l, o) => W.spareOf(l, 256, o)?.id || null;
out.spare = [pic([P('a', 1, 1, 256, 900), P('b', 1, 2, 128, 5), P('c', 0, 9, 256, 1), P('d', 0, 1, 256, 1, true)], 10), pic([P('a', 1, 1, 256, 900), P('b', 1, 2, 128, 5)], 10), pic([P('a', 1, 1, 256, 900), P('b', 1, 2, 256, 950)], 10), pic([P('a', 1, 1, 256, 120), P('b', 1, 2, 256, 100)], 60)];
out.tight = [1, 0.8, 0.6].map(k => { const q = W.tighter(L, k); return [q.near / L.near, q.mid / L.mid, q.low / L.low].map(x => Math.round(x * 100)); });
// room
const held = [{id: 'a', bytes: 50, used: 5, wanted: false}, {id: 'b', bytes: 50, used: 1, wanted: false}, {id: 'c', bytes: 50, used: 0, wanted: true}, {id: 'd', bytes: 10, used: 9, wanted: false}];
out.evict = [W.evict(held, 200), W.evict(held, 120), W.evict(held, 70), W.evict(held, 10)];
out.ground = [W.groundSize(10, L), W.groundSize(300, L), W.groundSize(5000, L)];
// a file: a square of two triangles, written as the host's files are
const zz = v => (v << 1) ^ (v >> 31), V = [[0, 0, 0, 0, 0, 0], [65535, 0, 0, 0, 2048, 0], [65535, 0, 40000, 0, 2048, 2048], [0, 0, 40000, 0, 0, -2048]], I = [0, 1, 2, 0, 2, 3], S = [];
for (let c = 0; c < 6; c++) { let l = 0; const lo = [], hi = []; for (const v of V) { const d = zz((v[c] - l) << 16 >> 16) & 65535; l = v[c]; lo.push(d & 255); hi.push(d >> 8); } S.push(...lo, ...hi); }
for (let c = 0; c < 6; c++) S.push(...[1, 2, 255, 7].map((x, i, a) => (x - (i ? a[i - 1] : 0)) & 255));
let hw = 0; const code = I.map(i => { const c = hw - i; if (i === hw) hw++; return c; });
S.push(...code.map(c => c & 255), ...code.map(c => c >> 8 & 255), ...code.map(c => c >> 16));
const file = (h, body) => { let j = JSON.stringify(h); while ((j.length + 4) %% 4) j += ' '; const b = new Uint8Array(4 + j.length + body.length); new DataView(b.buffer).setUint32(0, j.length, true); b.set(new TextEncoder().encode(j), 4); b.set(body, 4 + j.length); return b.buffer; };
const run = (b, base) => { const g = W.readBin(b, base); let s; do s = g.next(); while (!s.done); return s.value; };
const r = run(file({v: 1, nv: 4, ni: 6}, [...S, 9, 8]), 3);
out.read = [[...r.pos], [...r.uv], [...r.idx], [...new Uint8Array(r.rest)], [...r.col].slice(0, 4), [...r.nrm].filter((_, i) => i %% 4 === 0)];
out.broken = [no(() => run(new ArrayBuffer(4))), no(() => run(file({v: 1, nv: 4000, ni: 6}, S))), no(() => run(file({v: 2, nv: 4, ni: 6}, S))), no(() => run(file({v: 1, nv: 4, ni: 6}, [...S.slice(0, -18), ...S.slice(-18).fill(200)])))];
out.ray = [W.rayTriangles([100, 50, 100], [0, -1, 0], r.pos, r.idx, 0, 6, 4, 1e9)?.t, W.rayTriangles([-100, 50, 100], [0, -1, 0], r.pos, r.idx, 0, 6, 4, 1e9), W.rayTriangles([100, 50, 100], [0, -1, 0], r.pos, r.idx, 0, 6, 4, 20)];
const g = (gpu, more) => W.chooseLevel({gpu, layers: 2048, ...more});
out.choose = [g('ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)'), g('ANGLE (Intel, Intel(R) UHD Graphics 620)'), g('ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device))'), g('Adreno (TM) 740', {coarse: true, narrow: true}), g('ANGLE (AMD, AMD Radeon RX 6700 XT)', {layers: 128}), g('Apple M2'), g('Mystery card'), g('ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)', {memory: 2})];
out.lower = ['high', 'medium', 'low'].map(W.lower);
const slow = W.slowness(55, 5); out.slow = [100, 100, 10, 100, 100, 100, 100, 100].map(slow);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Plan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            m = pathlib.Path(d) / 'plan.mjs'
            m.write_text(read('builder-world-plan.js'), encoding='utf-8')
            r = nodescript.run(['node', '--input-type=module', '-e', SCRIPT % json.dumps(m.as_uri())], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.out = json.loads(r.stdout)

    def test_the_manifest_is_checked(self):
        self.assertEqual(self.out['manifest'], [1600, 800, 'abc', True])
        self.assertEqual(self.out['bad'], ['refused'] * 3)

    def test_the_tiles_round_the_camera_come_nearest_first(self):
        o = self.out
        self.assertEqual(o['first'], '-3_0mid')
        self.assertTrue(o['sorted'])
        self.assertEqual(o['reach'], [True, True])
        self.assertTrue(o['once'])
        self.assertTrue(o['nearIsMid'], 'a near tile without its middle tier behind it')
        self.assertTrue(o['lowBehind'])
        self.assertEqual(o['covered'], '', 'a tile in reach that nothing is asked for')
        self.assertEqual(o['blocks'], ['0_0', '-3_1'])
        self.assertTrue(o['ahead'][0], 'what is behind the camera comes before what is ahead')

    def test_tiers_follow_what_is_hosted_and_the_level(self):
        o = self.out
        self.assertEqual(o['east'], 0)
        self.assertEqual(o['low'], 0)
        self.assertEqual(o['sky'], 0, 'from high up the old map is enough')
        self.assertEqual(o['keep'], [False, True])

    def test_memory_goes_down_with_the_level(self):
        for k in range(5):
            v = [x[k] for x in self.out['level']]
            self.assertEqual(v, sorted(v, reverse=True))
            self.assertEqual(len(set(v)), 3)
        self.assertLessEqual(self.out['level'][0][0], 600e6)

    def test_what_is_far_off_gives_way_first(self):
        self.assertEqual(self.out['tight'], [[100, 100, 100], [100, 100, 80], [80, 80, 60]])

    def test_a_full_pool_gives_up_the_least_important_picture(self):
        # unused first, then too sharp for its distance, then much less important; never two that push each other out
        self.assertEqual(self.out['spare'], ['c', 'b', 'b', None])

    def test_room_is_made_by_what_nobody_wants(self):
        self.assertEqual(self.out['evict'], [[], ['b'], ['b', 'a'], ['b', 'a', 'd']])

    def test_the_ground_is_sharp_near_by_only(self):
        self.assertEqual(self.out['ground'], [1024, 512, 256])

    def test_pictures_get_smaller_with_the_distance(self):
        self.assertEqual(self.out['sides'], [512, 256, 128, 128, 64])

    def test_a_file_is_read_and_a_broken_one_refused(self):
        pos, uv, idx, rest, col, nrm = self.out['read']
        self.assertEqual(pos, [0, 0, 0, 3, 65535, 0, 0, 3, 65535, 0, 40000, 3, 0, 0, 40000, 3])
        self.assertEqual(uv, [0, 0, 2048, 0, 2048, 2048, 0, -2048])
        self.assertEqual(idx, [0, 1, 2, 0, 2, 3])
        self.assertEqual(rest, [9, 8])
        self.assertEqual(col, [1, 1, 1, 1])
        self.assertEqual(nrm, [1, 2, -1, 7])
        self.assertEqual(self.out['broken'], ['refused'] * 4)

    def test_pointing_at_a_surface(self):
        self.assertEqual(self.out['ray'], [50, None, None])

    def test_what_a_computer_gets(self):
        self.assertEqual(self.out['choose'], ['high', 'medium', 'weak', 'low', 'none', 'high', 'medium', 'low'])
        self.assertEqual(self.out['lower'], ['medium', 'low', None])
        self.assertEqual(self.out['slow'], [False] * 6 + [True, False])


class Wiring(unittest.TestCase):
    """What can't run without a graphics card is held by the source."""

    def test_without_the_host_the_old_view_stays(self):
        s = read('builder3d.js')
        self.assertIn("A?.base && level !== 'none' ? await loadManifest(A.base) : null", s)
        self.assertIn("if (style === 'real' && !hosted) style = 'sat';", s)
        self.assertIn("(hosted && level !== 'weak' ? 'real' : 'sat')", s)
        self.assertRegex(s, r'if \(real \|\| starting \|\| !hosted\) return;')
        w = read('builder-world.js')
        self.assertIn('catch { return null; }', w[w.index('export async function loadManifest'):][:600])

    def test_the_choice_shows_only_with_the_host(self):
        s = read('builder.js')
        self.assertIn("k === 'real' ? ' hidden' : ''", s)
        self.assertIn("$('[data-to=\"real\"]').hidden = !view.hosted;", s)

    def test_the_teleport_tab_has_none_of_it(self):
        self.assertNotRegex(read('teleport-map.js'), r'realTiles|builder-world')
        for f in ('map3d/scene.js', 'map3d/data.js'):
            self.assertNotIn('builder-world.js\'', read(f), f)
        s = read('map3d/scene.js')
        # everything the real world needs of the shared scene hangs on its option
        self.assertIn('const REAL = opts.realTiles ? ', s)
        for m in re.finditer(r'(?:cutTile\(vWorld\)|realCut\(mat\);|CUT_TILE : )', s):
            line = s[s.rfind('\n', 0, m.start()) + 1:s.find('\n', m.end())]
            self.assertIn('REAL', line)
        self.assertIn("...(REAL && {realCut", s)

    def test_no_game_names_and_no_other_hosts(self):
        for f in ('builder-world.js', 'builder-world-plan.js', 'builder-world-gpu.js', 'builder-world-look.js'):
            s = read(f)
            self.assertNotRegex(s, r'\.rpf|https?://|setInterval|(?:prop|prefab)_am_', f)


if __name__ == '__main__':
    unittest.main()
