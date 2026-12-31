# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0: at GarlicSaves' limit on an account without Priority, the page says how the month that comes with VIP reaches
the account (Discord, 25 Dec: VIP buyers whose Discord wasn't linked). Also on the cards of a job that failed for it."""
import pathlib
import json
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

SCRIPT = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const fn = n => { const a = js.indexOf(`\n  function ${n}(`); return js.slice(a, js.indexOf('\n  }\n', a) + 5); };
const a = js.indexOf('  const vipLinkHint = '), hint = js.slice(a, js.indexOf('</div>`;', a) + 8).replace('const', 'var');
let prio = false; const gsPrio = () => prio, S = {state: {garlic: {stored: true}}};
const esc = String, ic = () => '', sign = () => '', GS_CODES = [], gsWant = () => {}, pbHash = () => 'x', pbWhere = () => '', helpLink = () => '', guideLink = () => '', problemOf = () => null, poolOffer = () => '';
const LIMIT_CODES_PB = ['key_rate_limited', 'garlic_rate_limited'], T = String;
const b = js.indexOf('  const gsReset = '), reset = js.slice(b, js.indexOf('</p>`;', b) + 6).replace('const', 'var');
eval(hint + reset + fn('problemCard'));
const card = code => problemCard({pb: 1, code, title: 't', why: 'w', steps: ['s'], tone: 'warn'});
for (const c of ['key_rate_limited', 'send_keys_late', 'key_gate_cap']) assert.ok(card(c).includes('Do you have VIP on the Save Garage Discord?'), c);
assert.ok(!card('console_not_found').includes('VIP'));                       // another problem: nothing about VIP
prio = true; assert.ok(!card('send_keys_late').includes('VIP'));             // the account has Priority already
prio = false; S.state.garlic.stored = false; assert.ok(!card('send_keys_late').includes('VIP'));   // no sign-in kept here
// where to see when the limit resets: on the limit's own cards, and on a send without keys only when the limit was why
const link = 'https://garlicsaves.com/account';
prio = true;
assert.ok(card('key_rate_limited').includes('One transfer uses several of them'));      // "15 of 15" after one send
assert.ok(card('key_rate_limited').includes(link) && card('garlic_rate_limited').includes(link));
assert.ok(!card('send_keys_late').includes(link) && !card('console_not_found').includes(link));
assert.ok(problemCard({pb: 1, code: 'send_keys_late', title: 't', why: 'w', steps: ['s'], tone: 'warn', limited: true}).includes(link));
console.log('ok');
"""


class VipHint(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_failure_cards(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('ok', r.stdout)
        says = 'The page counts “Free PPR derivations”. One transfer uses several of them, so a single send can be enough to reach the limit.'
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertIn(json.dumps(says, ensure_ascii=False) + ':', f.read_text('utf-8'), f.stem)

    def test_second_account(self):
        """GarlicSaves' account page: making more accounts for the limit may get the account banned (visiteuse, 31 Dec 2026)."""
        says = 'Don’t make a second account to get around it: GarlicSaves says that can get you banned there.'
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        card = app[app.index('  const gsReset = () =>'):app.index('  function gsLine(')]
        self.assertIn(says, card)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertIn(json.dumps(says, ensure_ascii=False) + ':', f.read_text('utf-8'), f.stem)


if __name__ == '__main__':
    unittest.main()
