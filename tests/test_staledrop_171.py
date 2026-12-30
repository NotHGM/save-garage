# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, 5owr: a file put into the save, then "i can not save any edit"): save_stale_item said "Reload the
page" over "Change or undo the edit" and never which edit. The card names the part, and its button takes only that part
out of the draft; the other changes stay. Synthetic values only."""
import re
import unittest
from pathlib import Path

import i18nlook
import test_problem_cards as PC

JS = PC.JS
ROOT = Path(__file__).resolve().parents[1]


def cut(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


@unittest.skipUnless(PC.shutil.which('node'), 'Node.js is not installed')
class Card(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = cut('  const BAD_PART = {', '  function badRequestMessage')
        cls.out = PC.node(names + """
console.log(JSON.stringify([problemOf({code: 'save_stale_item', part: 'ammo'}), problemOf({code: 'save_stale_item', part: 'completion.heistPrep'}),
  problemOf({code: 'save_stale_item'}), problemOf({code: 'save_verify_failed', part: 'garage'}), problemOf({code: 'save_verify_failed'})].map(p => ({title: p.title, why: p.why, steps: p.steps}))));""")

    def test_names_the_part(self):
        a, b, c, *_ = self.out
        self.assertIn('under Ammo', a['why'])
        self.assertIn('Take out what you changed under Ammo, then make that change again.', a['steps'])
        self.assertIn('under Heist prep', b['why'])
        for x in (a, b, c):
            self.assertEqual(x['title'], 'One change doesn’t fit this save any more')
            self.assertNotIn('Change or undo the edit.', x['steps'])
            self.assertNotIn('Reload the page', x['why'])

    def test_a_read_back_that_failed_names_the_part(self):
        """collfr, 30 Dec 2026: "Error code: save_verify_failed", and nobody could say which edit it was."""
        v, w = self.out[3:]
        self.assertIn('under Garage', v['why'])
        self.assertIn('saved nothing', v['why'])
        self.assertIn('Take out what you changed under Garage, then make fewer changes there at a time.', v['steps'])
        self.assertNotIn('Change or undo the edit.', v['steps'])
        self.assertIn('Change or undo the edit.', w['steps'], 'no part known: as before')

    def test_sixteen_languages(self):
        a, _, c, v, w = self.out
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = i18nlook.load(f) if hasattr(i18nlook, 'load') else __import__('json').loads(f.read_text('utf-8'))
            for t in (a['title'], c['why'], 'Take that change out', 'That change is out. Your other changes are still here.', *c['steps'], w['why'], *w['steps']):
                self.assertTrue(i18nlook.look(d, t), (f.name, t))
            for t in (v['why'], v['steps'][1]):
                self.assertTrue(d.get(t.replace('Garage di', '{0} di', 1).replace('under Garage,', 'under {0},')), (f.name, t))


@unittest.skipUnless(PC.shutil.which('node'), 'Node.js is not installed')
class WhichCards(unittest.TestCase):
    def test_a_value_the_game_does_not_take_has_the_button_too(self):
        line = cut('  const canTakeOut = ', '\n')
        out = PC.node(line + "\nconsole.log(JSON.stringify([['save_stale_item'], ['save_bad_value', 'stats'], ['save_out_of_range', 'ammo'], ['save_verify_failed', 'garage'], ['save_verify_failed'],"
                      " ['save_bad_value'], ['save_too_big', 'items'], [undefined, 'stats']].map(a => canTakeOut(...a))));")
        self.assertEqual(out, [True, True, True, True, False, False, False, False])
        self.assertIn('if (canTakeOut(code, err.part) && ', JS)


@unittest.skipUnless(PC.shutil.which('node'), 'Node.js is not installed')
class Drop(unittest.TestCase):
    """dropPart: one part of the draft back to what is saved, the rest as it was."""
    @classmethod
    def setUpClass(cls):
        fn = cut('  function dropPart(s, part) {', '  const rawKey = ')
        cls.out = PC.node("""{
const base = {money: {}, ammo: {'0:1': {newValue: 5}}, world: {time: 3}, completion: {}, stacksOn: {}, repairOn: {}};
const fresh = () => ({money: {'0:9': {newValue: 1}}, ammo: {'0:1': {newValue: 5}, '0:2': {newValue: 7}}, world: {time: 3, levels: {a: 1}},
  completion: {heistPrep: {x: 1}, cheats: 'all'}, stacksOn: {'0:9': true}, repairOn: {}, charLooks: {lucia: {preset: 'x'}}});
let D; const draftOf = () => D, baseDraft = () => base;
""" + fn + """
const run = part => { D = fresh(); const ok = dropPart({file: 'S'}, part); return {ok, d: D}; };
console.log(JSON.stringify(['ammo', 'money', 'world.levels', 'completion.heistPrep', 'charLooks', 'world.nothing', '', 'garage'].map(run)));
}""")

    def test_only_that_part(self):
        ammo, money, levels, heist, looks, inner, none, absent = self.out
        self.assertTrue(ammo['ok'])
        self.assertEqual(ammo['d']['ammo'], {'0:1': {'newValue': 5}}, 'the saved ammo edit stays')
        self.assertIn('0:9', ammo['d']['money'])
        self.assertEqual((money['d']['money'], money['d']['stacksOn']), ({}, {}))
        self.assertEqual(len(money['d']['ammo']), 2)
        self.assertEqual(levels['d']['world'], {'time': 3})
        self.assertEqual(heist['d']['completion'], {'cheats': 'all'})
        self.assertNotIn('charLooks', looks['d'])
        self.assertEqual(inner['d']['world'], {'time': 3}, 'an inner name the draft has not got: its whole part')
        self.assertEqual((none['ok'], absent['ok']), (False, False), 'nothing to take out: the button discards all')


class Wiring(unittest.TestCase):
    def test_button_and_undo(self):
        self.assertIn('data-act="stale-drop"', JS)
        h = cut("    if (a === 'stale-drop') {", "    if (a === 'discard-undo') {")
        self.assertIn("act: 'discard-undo'", h)
        self.assertRegex(h, r'S\.staleDone = S\.state\.job\?\.id')
        self.assertTrue(re.search(r"job\.status === 'error' && S\.staleDone", JS))


if __name__ == '__main__':
    unittest.main()
