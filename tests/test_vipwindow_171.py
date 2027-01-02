# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0: VIP's own window on the Edit home. It says that Save Garage itself is free, what VIP gives (the month of
GarlicSaves Priority first), and that linking Discord on garlicsaves.com is the one thing to do for the month. It comes
up by itself once an hour at most, never on a first run, during a job, for an account with Priority or after "I
already have VIP". Runs the page's own code in Node."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
HTML = (ROOT / 'ui' / 'index.html').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
NODE = shutil.which('node')
i = APP.index('  const SUPPORT_URL = ')
CODE = APP[i:APP.index('  // the dialog is in the page only while it is open', i)]
HARNESS = r"""
const store = {'save-garage-support': '{"since":1}'};
const mk = o => ({getItem: k => o[k] ?? null, setItem: (k, v) => { o[k] = String(v); }});
Object.defineProperty(globalThis, 'localStorage', {value: mk(store), configurable: true});
Object.defineProperty(globalThis, 'sessionStorage', {value: mk({}), configurable: true});
const S = {state: {version: '1.71.0'}}, WEB = false;
let clock = 1000000; Date.now = () => clock;
const waits = []; globalThis.setTimeout = (f, ms) => { waits.push([f, ms]); return waits.length; }; globalThis.clearTimeout = () => {};
let job = false, prio = false, hub = true, open = null;
const running = () => job, gsPrio = () => prio, supportDlg = null, main = {querySelector: () => hub ? {} : null}, $ = () => ({hidden: true});
const document = {querySelector: () => open, hidden: false, activeElement: null};
const ic = id => `<svg><use href="#i-${id}"/></svg>`;
const shown = []; const openSupport = m => shown.push(m);
%s
const out = {html: supportBody('vip'), panel: supportBody('panel'), may: vipMay()};
job = true; out.job = vipMay(); job = false;
prio = true; out.prio = vipMay(); prio = false;
open = {}; vipPop(); open = null; hub = false; vipPop(); hub = true; out.blocked = shown.length;
vipPop(); vipPop(); out.shown = [...shown]; out.again = vipMay();
out.timer = waits.at(-1)[1]; S.state.version = '1.72.0'; out.update = vipMay();
clock += 3599999; out.early = vipMay(); vipSoon(); out.soon = waits.at(-1)[1];
clock += 1; out.next = vipMay(); waits.at(-1)[0](); out.twice = shown.length;
clock -= 7200000; out.back = vipMay(); clock += 7200000 * 2;
savePrefs({...prefs(), vipAsked: '1.71.0'}); out.old = vipMay();
savePrefs({...prefs(), vip: true}); out.have = vipMay(); out.bar = vipNudge();
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([NODE, '-e', HARNESS % CODE], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr or r.stdout)
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_what_it_says(self):
        h = self.out['html']
        order = [h.index(x) for x in ('1 month of GarlicSaves Priority</h2>', 'Save Garage is free to use.', '£15, paid once',
                                      'skip GarlicSaves’ free queue', 'The VIP role', 'GIFs in chat', 'link the same Discord account on garlicsaves.com',
                                      'Get VIP</a>', 'Not now', 'I already have VIP', 'Leave a tip', 'Get a custom role')]
        self.assertEqual(order, sorted(order))
        self.assertRegex(h, r'<h2 [^>]*data-first>')                 # the keyboard starts at the top: a phone shows the start
        self.assertIn('while the offer lasts', h)                    # the number of months is limited
        self.assertIn('Xbox and PC saves don’t use GarlicSaves', h)
        self.assertEqual(re.findall(r'data-act="([^"]+)"', h), ['vip', 'support-later', 'vip-have', 'support-open', 'roles'])
        self.assertIn('Save Garage is free to use.', self.out['panel'])
        for icon in re.findall(r'#i-([a-z-]+)', h):
            self.assertIn('id="i-%s"' % icon, HTML)

    def test_when_it_comes_up(self):
        o = self.out
        self.assertEqual((o['may'], o['job'], o['prio']), (True, False, False))
        self.assertEqual(o['blocked'], 0)
        self.assertEqual(o['shown'], ['vip'])                        # once, however often the page is drawn
        self.assertEqual((o['again'], o['update'], o['early'], o['next']), (False, False, False, True))     # an hour later, not with a new version
        self.assertEqual((o['timer'], o['soon'], o['twice']), (3600000, 900, 2))                            # also on a page that stays open
        self.assertEqual((o['back'], o['old']), (True, True))        # a clock set back doesn't keep it away
        self.assertEqual((o['have'], o['bar']), (False, ''))

    def test_every_text_in_every_language(self):
        h = self.out['html']
        texts = {t.strip() for t in re.findall(r'>([^<>]+)<', h)} - {''}
        for lang, d in LANGS.items():
            for t in texts:
                self.assertIn(t, d, (lang, t))


if __name__ == '__main__':
    unittest.main()
