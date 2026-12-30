# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The PS5 and the computer on two networks (1.71.0; glaubus on Discord: pairing never got past "Waiting for the PS5 to
connect", the computer on 192.168.50.x behind a router of its own, the PS5 on 192.168.1.x, and every hint was about the
firewall)."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import synth  # noqa: E402,F401  (adds engine/ to sys.path)
os.environ.setdefault('SAVEGARAGE_DATA', tempfile.mkdtemp(prefix='sg-nets-'))
import app  # noqa: E402
import nodescript  # noqa: E402
from i18nlook import look  # noqa: E402

APP = ROOT / 'ui' / 'app.js'


class Engine(unittest.TestCase):
    def apart(self, mine, mask, ps5, advertise=''):
        with mock.patch.object(app, '_own_address', return_value=mine), mock.patch.object(app, '_own_mask', return_value=mask), \
                mock.patch.object(app, 'DT_ADVERTISE', advertise):
            return app._nets_apart(ps5)

    def test_two_routers(self):
        self.assertEqual(self.apart('192.168.50.135', '255.255.255.0', '192.168.1.161'), {'computer': '192.168.50', 'ps5': '192.168.1'})

    def test_a_vpn_that_takes_the_way_to_the_ps5(self):
        self.assertEqual(self.apart('10.8.0.2', '255.255.255.255', '192.168.1.161'), {'computer': '10.8.0', 'ps5': '192.168.1'})

    def test_one_home_network(self):
        self.assertIsNone(self.apart('192.168.1.20', '255.255.255.0', '192.168.1.161'))
        self.assertIsNone(self.apart('192.168.4.20', '255.255.252.0', '192.168.6.161'))      # a mesh router's /22

    def test_not_told_when_it_cannot_be_known(self):
        self.assertIsNone(self.apart('192.168.50.135', None, '192.168.1.161'))
        self.assertIsNone(self.apart('192.168.50.135', '255.255.255.0', 'ps5.example'))
        self.assertIsNone(self.apart('192.168.50.135', '255.255.255.0', '8.8.8.8'))
        self.assertIsNone(self.apart('172.17.0.2', '255.255.0.0', '192.168.1.161', advertise='192.168.1.20'))
        with mock.patch.object(app, '_own_address', side_effect=OSError):
            self.assertIsNone(app._nets_apart('192.168.1.161'))

    def test_this_computer_can_read_its_own_mask(self):
        self.assertEqual(app._own_mask('127.0.0.1'), '255.0.0.0')
        self.assertIsNone(app._own_mask('203.0.113.9'))


PAGE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); assert.ok(i >= 0, a); return js.slice(i, js.indexOf(b, i)); };
const esc = s => String(s);
eval(take('  const NETS_APART = ', '  // 1.60.0 (Discord, signin_bad_answer').replace(/^  const /gm, '  var '));
const st = {paired: false, console: {netsApart: {computer: '192.168.50', ps5: '192.168.1'}}};
const html = netsApart(st);
for (const t of ['192.168.50.x', '192.168.1.x', NETS_APART.title, 'same router']) assert.ok(html.includes(t), t);
assert.equal(netsApart({...st, paired: true}), '');               // it paired, so the PS5 does get through
assert.equal(netsApart({console: {netsApart: null}}), '');
assert.equal(netsApart({console: null}), '');
assert.equal(netsApart({console: {}}), '');                       // an older engine
const card = take("    if (raw === 'pair_failed' && ctx.netsApart)", '\n');
const run = ctx => { const raw = 'pair_failed', p = {title: 'x', steps: ['firewall'], fix: {retry: true}}; const f = new Function('raw', 'ctx', 'p', 'NETS_APART', card + '\n return p;'); return f(raw, ctx, p, NETS_APART); };
assert.equal(run({netsApart: true}).title, NETS_APART.title);
assert.ok(!run({netsApart: true}).steps.includes('firewall'));
assert.equal(run({netsApart: false}).title, 'x');
console.log(JSON.stringify([NETS_APART.title, NETS_APART.why, ...NETS_APART.steps.flat(), 'This computer']));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node')
class Page(unittest.TestCase):
    def test_said_before_pairing_and_when_it_failed(self):
        r = nodescript.run(['node', '-e', PAGE, str(APP)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for text in json.loads(r.stdout):
                self.assertTrue(look(d, text), (f.name, text))


if __name__ == '__main__':
    unittest.main()
