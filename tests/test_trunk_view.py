# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Wardrobe shows everything in the trunk, and one press refills it (ui/app.js ofTrunkAll, rfPlan)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def part(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i)]


class View(unittest.TestCase):
    def test_the_trunk_view(self):
        code = part('  function ofTrunkAll(s, c) {', '  function onTrunk(b) {')
        self.assertIn("tkGet(file, D, '/api/slot'", code)                                # the ammo is read before it says there is none
        self.assertIn('data-tk-place=', code)                                    # a place can be swapped or taken out
        self.assertIn("if (p.kind === 'game' && !p.name) tkKeep(who, p.ref);", code)
        self.assertIn("ofv: 'trunk'", JS)
        self.assertIn('data-ofv="trunk"', JS)
        texts = set(re.findall(r"T\('((?:[^'\\])+)'\)", code)) | set(re.findall(r"none\('([^']+)'\)", code))
        self.assertGreater(len(texts), 12)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if not d.get(t)], [], f.stem)

    def test_the_same_cards_in_the_garage(self):
        self.assertEqual(JS.count("gaBagCards(file, 'tk')") + JS.count("gaBagCards(s.file, 'ga')"), 2)
        code = part('  function gaBagCards(file, at) {', '  // EVERYTHING IN THE TRUNK')
        self.assertIn('gaTrunkState(file, v)', code)                             # the edits not saved yet are counted in
        self.assertIn('</div>${gaBagSection(s)}`;', JS)                          # after what the tab had, nothing in its place

    def test_ammo_that_is_short_is_told_apart_without_the_colour(self):
        code = part('  function ofTrunkAll(s, c) {', '  function onTrunk(b) {')
        self.assertIn("class=\"vh\">${esc(T('Not full'))}", code)


class Pockets(unittest.TestCase):
    def test_the_consumables_and_the_food_are_shown(self):
        code = part('  function ofTrunkAll(s, c) {', '  // what may go into a place:')
        self.assertIn('data-only="cons"', code)
        self.assertIn("filter(x => x.now > 0 || !x.unseen)", code)                 # one the game shows nowhere only when it is there
        self.assertLess(code.index("T('Ammo')} (${me})"), code.index("T('Consumables')} (${me})"))
        self.assertIn("fold('food'", code)


class Refill(unittest.TestCase):
    def test_what_is_left_out(self):
        code = part('  function rfPlan(file, whos, all', '  const rfSnap = ')
        self.assertIn("x.byItself || x.type === 'minigun'", code)                                     # minigun ammo
        self.assertIn("x.state === 'add' && x.unseen", code)                     # a pocket item the game shows nowhere, unless carried
        self.assertIn('return all ? out : out.filter(x => !x.exp);', code)       # the experimental ones only when asked for
        self.assertEqual(len(re.findall(r'\bexp: ', code)), 3)                     # consumables, ammo types and spare vests
        self.assertEqual(code.count('room-- < 1'), 2)                            # never past the free inventory slots
        self.assertEqual(JS.count('${refillCard(s)}'), 2)                        # in the trunk view and on Guns and ammo

    def test_the_count_is_told_by_kind(self):
        code = part('  function rfPlan(file, whos, all', '  const rfDraw = ')
        self.assertEqual({k for k in re.findall(r"kind: '(\w+)'", code)}, {'Consumables', 'Armour'})       # the rest is ammo
        self.assertEqual(code.count('ammo: true'), 2)
        self.assertIn("S.keep['rf-list'] ?? S.tab === 'wardrobe'", code)                       # open in the trunk view until it is closed

    def test_every_language(self):
        code = part('  function rfPlan(file, whos, all', '  // EVERYTHING IN THE TRUNK')
        texts = set(re.findall(r"T\('([^']+)'\)", code)) | {'Everything is picked. Save your edits to write it.', 'Nothing is missing: both are full.', '{0} picked. It is written when you save your edits.', '{0} bags', '1 bag'}
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if not d.get(t)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
