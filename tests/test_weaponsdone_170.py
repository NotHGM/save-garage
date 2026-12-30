# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Compendium, weapons (GitHub #860: "216 of 228" and an open button after every load). The reward weapons
players' saves list are marked too, and what the game itself doesn't count isn't shown as still open. A full garage points at its own free parking (GitHub #856)."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compendium as CP                                                             # noqa: E402
import featurelib as fl                                                             # noqa: E402
import nodescript                                                                   # noqa: E402
import synth                                                                        # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
ST = 'story000'
LEFT = {'weaponspec_melee_switchblade_default', 'weaponspec_proximity_mine_default', 'weaponspec_special_flaregun_default',
        'weaponspec_launched_speargun_default', 'weaponspec_special_stungun_default', 'weaponspec_melee_baton_default',
        'weaponspec_melee_crowbar_01a', 'weaponspec_melee_shovel_01a', 'weaponspec_melee_shovel_02a', 'weaponspec_melee_spade_01a',
        'weaponspec_melee_spade_02a', 'weaponspec_melee_sledgehammer_01a'}    # the 12 the game's own full list doesn't have


def weapons(b):
    return next(t for t in CP.read(b)['types'] if t['group'] == 'weapons')


def save(have=(), studied=0, standard=0):
    def arr(v):
        return {'$content': 'int_array', '$data': list(v)} if v else {'$content': 'int_array'}
    lists = [{CP.K_TYPE: t, CP.K_NAMES: arr(have if t == CP.T_WEAPONS else ()),
              CP.K_FLAGS: arr([1] * len(have) if t == CP.T_WEAPONS else ())} for t in range(7)]
    rows = [('int32', 'studied', q, ST, v) for q, v in (
        ('animals', 0), (CP.C_ANIMALS2, 0), ('weapons', studied), (CP.C_STANDARD, standard), ('vehicles', 0), (CP.C_BASE, 0))]
    rows += [('float', 'totalprogressmade', q, ST, 0.0) for q in ('animalsdiscovered', 'vehiclesdiscovered', 'weaponsdiscovered', 0)]
    return synth.container([(CP.SEC, synth.code_section(CP.SEC, {CP.K_LIST: lists})),
                            (fl.STATS, synth.stats_section(rows)), (0x3000010d, synth.empty_challenges())])


class Weapons(unittest.TestCase):
    def test_only_the_ones_the_game_does_not_count_are_left_out(self):
        new, _ = CP.apply(save(), {'groups': ['weapons']})
        w = weapons(new)
        self.assertEqual({e['name'] for e in w['entries'] if not e['discovered']}, LEFT)
        self.assertEqual((w['missingSeen'], w['discovered']), (0, 216))
        self.assertEqual(CP.apply(new, {'groups': ['weapons']}), (new, []))

    def test_a_reward_weapon_counts_as_a_weapon_only(self):
        kit = next(c for c in CP.CANDIDATES[CP.T_WEAPONS] if c['name'] == 'weaponkit_pistol_service_character_raul_01')
        self.assertEqual((kit['grade'], kit['counts']), ('seen', ('weapons',)))


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def run_js(self, src):
        return json.loads(nodescript.run(['node', '-e', src], capture_output=True, text=True, check=True).stdout)

    def test_the_button_closes_when_nothing_is_left_to_mark(self):
        i = JS.index('  function compParts(s) {')
        src = JS[i:JS.index('    // map discoveries: shop and place categories', i)] + 'return comp; }'
        types = [{'group': 'weapons', 'discovered': 216, 'candidates': 228, 'missingSeen': 0, 'missingNamed': 12},
                 {'group': 'weapons', 'discovered': 178, 'candidates': 228, 'missingSeen': 38, 'missingNamed': 12}]
        done, part = [self.run_js("const T = x => x, esc = x => x, nf = {format: String}, S = {comp: {f: {compendium: {types: [%s]}}}},"
                                  " draftOf = () => ({completion: {}});\n%s\nconsole.log(JSON.stringify(compParts({file: 'f'})))"
                                  % (json.dumps(t), src)) for t in types]
        self.assertIn('216 of 216 discovered', done)
        self.assertIn('disabled>All discovered', done)
        self.assertIn('178 of 216 discovered', part)
        self.assertIn('>Mark all discovered', part)
        self.assertNotIn('disabled', part)

    def test_a_full_garage_names_its_free_parking(self):
        i = JS.index('      const parkFree = grp.main')
        src = JS[i:JS.index('      const body = mainItems.length', i)]
        for car, want in ((None, True), ({'key': 'x'}, False)):
            got = self.run_js("const T = x => x, esc = x => x, ic = () => '', exp = true, qWords = [], main = {kind: 'garage'};"
                              "const grp = {main, parkLists: [[{ambient: true}, [{car: %s, open: %s}]]]};\n%s\nconsole.log(JSON.stringify(lists(main, [{car: {}}], ['car'])))"
                              % (json.dumps(car), json.dumps(car is None), src))
            self.assertIn('This garage is full.', got)
            self.assertEqual('Or use one of its free parking spots below.' in got, want)


if __name__ == '__main__':
    unittest.main()
