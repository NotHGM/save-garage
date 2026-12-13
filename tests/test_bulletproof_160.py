# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Bulletproof (issue #370; EXPERIMENTAL, tested on an Xbox Series X on normal cars, 12 Dec 2026). The game's own armour
parts, put on a car as words of its record, sent as mmSwaps like a part of another car, from Car Editor Studio's Car
tab or the Garage page.

Checked here: each word is the joaat hash of the game's part name and passes the part-swap spec; a car with another
grade of a kind gets it swapped, and a swap that would leave two grades of one kind is refused (the engine's own check,
not only the page's); the review names the armour; across every model Save Garage can add, the three parts go on a
queued car and a parked car alike (the same bytes), the record's CRC still matches, and taking them off gives back the
car without them; and the page's wiring (the studio rows, the Garage page switches, the review row)."""
import pathlib
import re
import sys
import unittest
import zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (adds engine/ to sys.path)
from test_garage_trunks_add_157 import base_save
import featurelib as fl
import garage

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
NAMES = {'b8f23806': 'cmn_windows_statmod_bulletproof_01',
         '814a5969': 'cmn_tyre_armour_statmod_bulletproof_01', '701436fd': 'cmn_tyre_armour_statmod_bulletproof_02',
         'cdfb47ab': 'cmn_body_armour_statmod_bulletproof_01', 'db37e224': 'cmn_body_armour_statmod_bulletproof_02',
         'f9951ee2': 'cmn_body_armour_statmod_bulletproof_03', '06f8b9a9': 'cmn_body_armour_statmod_bulletproof_04'}
BEST = ['b8f23806', '814a5969', 'f9951ee2']          # what the page puts on: the grades seen working on a console


def add(model, **kw):
    return dict(model=fl.hexid(garage.J(model)), spot='72254fb4:0', record='donor', **kw)


def apply(data, **choice):
    return garage.apply(data, dict(experimental=True, **choice))


def words(data):
    v, = garage.read(data)['vehicles']
    return v['key'], (list(v['mods']['words']) if v.get('mods') else None)


def crc_ok(data):
    recs = fl.payload(fl.Save(data).text(garage.SEC_VEH), garage.SEC_VEH)[garage.K_RECORDS]
    return all(zlib.crc32(garage._record_raw(r)) == r[garage.K_REC_CRC] & garage.M32 for r in recs)


class Parts(unittest.TestCase):
    def test_words_are_the_game_names(self):
        for w, name in NAMES.items():
            self.assertEqual(garage.J(name) & 0xffffffff, int(w, 16), name)
        self.assertEqual({fl.hexid(w) for w in garage.ARMOUR_WORDS}, set(NAMES))

    def test_put_and_drop_pass_the_swap_spec(self):
        for w in NAMES:
            self.assertEqual(garage._swap_spec({'put': [w]})['put'], [int(w, 16)])
            self.assertEqual(garage._swap_spec({'drop': [w]})['drop'], [int(w, 16)])


class Grades(unittest.TestCase):
    def setUp(self):   # a Furia with body grade 4 (the '92 Patriot's), as a factory car may carry another grade
        self.src, _ = apply(base_save(), add=[add('furia', mmswap={'put': ['06f8b9a9']})])
        self.key, self.words = words(self.src)
        self.assertIn('06f8b9a9', self.words)

    def test_swapped_not_stacked(self):
        out, log = apply(self.src, mmSwaps=[dict(key=self.key, put=['f9951ee2'], drop=['06f8b9a9'])])
        _, w = words(out)
        self.assertIn('f9951ee2', w)
        self.assertNotIn('06f8b9a9', w)
        self.assertEqual(w.index('f9951ee2'), self.words.index('06f8b9a9'))   # in the old grade's place
        self.assertTrue(crc_ok(out))
        self.assertEqual(log[-1]['label'], 'Bulletproof (experimental): Furia (Garage 72254fb4, spot 1)')
        self.assertEqual((log[-1]['from'], log[-1]['to']), ('body grade 4', 'body grade 3'))

    def test_a_second_grade_is_refused(self):
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):
            apply(self.src, mmSwaps=[dict(key=self.key, put=['f9951ee2'])])
        with self.assertRaisesRegex(fl.FeatureError, 'mod_slot_locked'):     # and on a car being added
            apply(base_save(), add=[add('furia', mmswap={'put': ['814a5969', '701436fd']})])

    def test_off_takes_every_grade_out(self):
        out, log = apply(self.src, mmSwaps=[dict(key=self.key, drop=['06f8b9a9'])])
        self.assertFalse(set(words(out)[1]) & set(NAMES))
        self.assertEqual(log[-1]['to'], 'none')


class EveryModel(unittest.TestCase):
    def test_on_and_off_on_every_model_save_garage_adds(self):
        models = [m for m in garage.MODELS if garage._donor(m, False) and m not in garage.HELD_BACK]
        self.assertGreater(len(models), 250)
        src, done, locked = base_save(), 0, 0
        for mh in models:
            a = dict(model=fl.hexid(mh), spot='72254fb4:0', record='donor')
            with self.subTest(model=garage.MODELS[mh]['name']):
                plain, _ = apply(src, add=[a])
                key, before = words(plain)
                if before is None:                # a record the editor can't change: refused, not guessed at
                    with self.assertRaises(fl.FeatureError):
                        apply(plain, mmSwaps=[dict(key=key, put=BEST)])
                    locked += 1
                    continue
                if set(before) & set(NAMES):      # a build that already has armour is left to the grade tests
                    continue
                queued, _ = apply(src, add=[dict(a, mmswap={'put': BEST})])
                parked, log = apply(plain, mmSwaps=[dict(key=key, put=BEST)])
                self.assertEqual(fl.Save(queued).secs, fl.Save(parked).secs)       # the same bytes either way
                self.assertEqual(words(parked)[1], before + BEST)
                self.assertTrue(crc_ok(parked))
                self.assertEqual(log[-1]['to'], 'windows grade 1, tires grade 1, body grade 3')
                off, _ = apply(parked, mmSwaps=[dict(key=key, drop=BEST)])
                self.assertEqual(fl.Save(off).secs, fl.Save(plain).secs)            # off gives the car back as it was
                done += 1
        self.assertGreater(done, 250)
        print('\nbulletproof on and off: %d models, %d locked' % (done, locked))


class Page(unittest.TestCase):
    def test_the_grades(self):
        block = re.search(r'const ST_ARMOR = \[(.*?)\}\];', APP, re.S).group(1)
        self.assertEqual(re.findall(r"best: '([0-9a-f]{8})'", block), BEST)
        self.assertEqual(sorted(set(re.findall(r"'?([0-9a-f]{8})'?: \d", block))), sorted(NAMES))
        self.assertIn("ok: ['f9951ee2']", block)          # body: only grade 3 counts as on

    def test_written_as_part_swaps(self):
        pick = re.search(r'function stArmorPick\(s, car, k\) \{(.*?)\n  \}', APP, re.S).group(1)
        self.assertIn('pmStore(s.file, car, true)', pick)
        self.assertIn("'mg:bp:' + k", pick)
        self.assertIn('drop: n.has', pick)                # off: every grade of its kind
        self.assertIn('drop: n.has.filter(w => w !== a.best)', pick)   # on: the other grade swapped out

    def test_studio_garage_page_and_review(self):
        self.assertIn("'st-armor', 'st-light'", APP)
        act = re.search(r"if \(a === 'st-armor'\) \{(.*?)\n    \}", APP, re.S).group(1)
        self.assertIn('pmWrites(s.file, car)', act)
        self.assertIn('ST.hist.push', act)
        self.assertIn("(k === 'car' ? stArmorUi(s, car) : '')", APP)
        self.assertIn("${stHmvUi(s, car, X)}\n          ${stArmorUi(s, car)}", APP)
        self.assertIn('const armorHtml = gaArmorCtl(file, v);', APP)
        ga = re.search(r"\} else if \(d\.gaArmor !== undefined\) \{(.*?)\n    \}", APP, re.S).group(1)
        self.assertIn('gaExpOn(s.file)', ga)
        self.assertIn('if (el.dataset.gaArmor !== undefined) onGarage(el);', APP)
        self.assertIn("row('<span>Bulletproof</span>'", APP)


if __name__ == '__main__':
    unittest.main()
