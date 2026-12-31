"""The window tint on a high-quality car in the Car Editor Studio (itsgimmy, Discord, 31 Dec 2026): every tint drew the glass
pure black, because the see-through share was taken from the glass's own record, which has none, and came out as NaN."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript

SCRIPT = r"""
const fs = require('fs'), src = fs.readFileSync(process.argv[1], 'utf8');
const cut = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw new Error('missing ' + a); return src.slice(i, j); };
class Color { constructor(r = 1, g = 1, b = 1) { this.r = r; this.g = g; this.b = b; } clone() { return new Color(this.r, this.g, this.b); }
  copy(c) { this.r = c.r; this.g = c.g; this.b = c.b; return this; } setRGB(r, g, b) { this.r = r; this.g = g; this.b = b; return this; } setHex() { return this; } }
const THREE = {NormalBlending: 1, CustomBlending: 5, AddEquation: 100, SrcAlphaFactor: 204, ConstantColorFactor: 211, OneFactor: 201, OneMinusSrcAlphaFactor: 205};
const kindOf = cut('const mmTintKind = name => {', 'const shaderOf');
const V = new Function('THREE', 'matName', kindOf + '\nreturn new (class {' + cut('  mmTints() {', '  // EXPCODES\u2019 FORK: NEON'.replace('\u2019', "'")) + '})();')(THREE, m => m.name);
const glass = () => ({name: 'glass', color: new Color(), opacity: 0.35, blending: 1, blendColor: new Color(0, 0, 0), userData: {sgGlass: {k: {value: 0}, to: {value: new Color()}}}});
const mesh = n => ({isMesh: true, name: 'car@' + n, material: glass()});
const all = ['windscreen', 'window_lf', 'window_lr', 'headlight_glass_l'].map(mesh);
const root = {traverse: f => all.forEach(f)};
V.vehicle = {root}; V.mmLookRoot = root;
const out = {};
for (const [k, t] of [['light', 'f2f2f2'], ['half', '7f7f7f'], ['dark', '191919'], ['red', 'ff0000'], ['none', null]]) {
  V.mmLookState = {tints: t && {ws: t, fs: t, rs: t, lf: t}};
  V.mmTints();
  out[k] = all.map(o => [o.material.opacity, o.material.blendColor.r, o.material.blendColor.g, o.material.blending]);
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class WindowTint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'viewer3d.js')], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        cls.out = json.loads(r.stdout)                 # NaN comes out as null

    def test_every_tint_lets_its_share_through(self):
        for k in ('light', 'half', 'dark', 'red'):
            for opacity, r, g, _ in self.out[k]:
                self.assertIsNotNone(opacity, k)
                self.assertIsNotNone(r, k)
                self.assertTrue(0 < opacity < 1, (k, opacity))

    def test_a_darker_tint_is_darker(self):
        for i in range(4):
            light, half, dark = (self.out[k][i] for k in ('light', 'half', 'dark'))
            self.assertLess(light[0], half[0])
            self.assertLess(half[0], dark[0])
            self.assertGreater(light[1], half[1])
            self.assertGreater(half[1], dark[1])

    def test_a_coloured_tint_keeps_its_colour(self):
        for _, r, g, _b in self.out['red']:
            self.assertGreater(r, 0.5)
            self.assertEqual(g, 0)

    def test_no_tint_gives_the_glass_back(self):
        for opacity, _, _g, blending in self.out['none']:
            self.assertEqual((opacity, blending), (0.35, 1))


if __name__ == '__main__':
    unittest.main()
