# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Make every vehicle bulletproof (ui/app.js gaArmourAll): the shield's own pick, 5 of 5, on every car that isn't there yet
and can be changed; a vehicle without a body and windows is left out, and so is one that is leaving the save."""
import json
import re
import shutil
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
I = JS.index('  const GA_BP_CLASSES = ')
CODE = JS[I:JS.index('  const gaCarsN = ', I)]

NODE = """
const car = (guid, model, o = {}) => ({guid, key: 'k' + guid, model, label: guid, spotId: 's' + guid, protectionEdit: true, protection: [], ...o});
const cls = {sport: 'Sports', bike: 'Bikes', boat: 'Watercraft', off: 'Off-Road Vehicles'};
const S = {garage: {f: {vehicles: [car('a', 'sport'), car('b', 'sport', {protectionStacked: true}), car('c', 'off', {protection: ['glass', 'tyres', 'body']}), car('d', 'bike'), car('e', 'boat'),
  car('g', 'sport', {protectionEdit: false}), car('h', 'sport'), car('i', 'sport'), car('j', 'sport')]}}};
const g = {remove: {sh: true}, replace: {si: {}}, bulletproof: {kj: 'stack'}, add: {1: {uid: 'n', model: 'sport', record: 'donor'}, 2: {uid: 'o', model: 'sport', record: 'none'}}};
const T = s => s, gaDraft = () => g, gaIndex = () => ({byId: {get: m => ({class: cls[m], label: m})}}), gaLooseId = v => 'l' + v.guid, gaBuildProtection = () => [];
const gaProtectionCount = v => v.protectionStacked ? 5 : v.protection.length;
%s
console.log(JSON.stringify(gaArmourAll('f')));
"""


@unittest.skipUnless(shutil.which('node'), 'needs Node.js')
class Plan(unittest.TestCase):
    def test_who_gets_it(self):
        r = nodescript.run(['node', '-e', NODE % CODE], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {'todo': ['car-a', 'car-c', 'add-n'], 'picked': ['car-j'],
                         'cars': [{'label': 'a', 'have': 0}, {'label': 'c', 'have': 3}, {'label': 'sport', 'have': 0}], 'pickedCars': [{'label': 'j', 'have': 0}], 'full': 1, 'kind': ['d', 'e'], 'locked': ['g', 'sport']})


class Page(unittest.TestCase):
    def test_all_five_parts_and_an_undo(self):
        self.assertIn("gaBulletproofPick(s.file, key, a === 'ga-bp-all' ? 'stack' : null)", JS)
        self.assertEqual((JS.count('data-act="ga-bp-all" '), JS.count('data-act="ga-bp-none">')), (1, 2))

    def test_without_experimental_it_asks_first(self):
        i = JS.index("if (a === 'ga-bp-all' || a === 'ga-bp-none') {")
        self.assertIn("if (a === 'ga-bp-all' && !gaExpOn(s.file)) { if (!confirm(T(GA_BP_ASK))) return; gaExpSet(true); }", JS[i:i + 400])
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertIn('Making every vehicle bulletproof is Experimental', f.read_text('utf-8'), f.stem)

    def test_the_classes_are_the_catalogue_s(self):
        known = set(re.findall(r"'([^']+)'", JS[JS.index('  const GA_CLASSES = ['):].split('];')[0]))
        self.assertLessEqual(set(re.findall(r"'([^']+)'", CODE.split(']);')[0])), known)

    def test_in_every_language(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([k for k in ('Make every vehicle bulletproof', 'Vehicles the button makes bulletproof:', 'Can’t be changed in this save:', 'Left out, as nobody has seen it work on this kind of vehicle:',
                                          '{0} vehicles will be bulletproof, {1} of {2}. Save edits to apply it.') if not d.get(k)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
