# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A standout or a game configuration look added (or put in another car's place) can have its parts changed in the same
edit: what is written is what adding it, sending the save back and changing it then would write."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import featurelib as fl                                                            # noqa: E402
import garage as g                                                                 # noqa: E402
import garagemods as gmods                                                         # noqa: E402
import standout                                                                    # noqa: E402
import test_garage_standout as base                                                # noqa: E402


class StandoutMods(unittest.TestCase):
    setUp = base.Standout.setUp
    pick = base.Standout.pick

    def car(self, out):
        s = fl.Save(out)
        view = g._view(s.text(g.SEC_INV))
        car, = view['vehicles']
        r = next(v for v in g.read(out)['vehicles'])
        words = r['mods']['words'] if (r.get('mods') or {}).get('words') else None
        kids = sorted((x['item'], x['slot'], x['eq']) for x in view['kids'].get(car['guid'], ()))
        return r, words, kids

    def test_the_same_as_changing_it_later(self):
        done, seen = 0, set()
        for (mh, preset), _recipe in standout.offered():
            if standout.called(mh, preset) or done >= 8 or mh in seen:
                continue
            add = {'experimental': True, 'add': [self.pick(mh, preset)]}
            first, _ = g.apply(self.base, add)
            car, words, _kids = self.car(first)
            if not car.get('modEdit') or not words:
                continue
            now = g._slot_words(mh, [int(w, 16) for w in words])
            slot, part = next(((sl, w) for sl, d in gmods.slots(mh).items() for w in d['options']
                               if len(now.get(sl) or []) <= 1 and [w] != (now.get(sl) or [])), (None, None))
            if slot is None:
                continue
            with self.subTest(car=fl.hexid(mh), preset=fl.hexid(preset), slot=slot):
                later, _ = g.apply(first, {'experimental': True, 'mods': [{'key': car['key'], 'set': {slot: fl.hexid(part)}}]})
                once, _ = g.apply(self.base, {'experimental': True, 'add': [dict(self.pick(mh, preset), record='donor', mods={slot: fl.hexid(part)})]})
                a, b = self.car(later), self.car(once)
                self.assertEqual(sorted(a[1]), sorted(b[1]))
                self.assertEqual(a[2], b[2])
                self.assertIn(fl.hexid(part), b[1])
                self.assertEqual(len({k[1] for k in b[2]}), len(b[2]))              # no slot holds two rows
                done += 1
                seen.add(mh)
        self.assertEqual(done, 8)

    def test_the_studios_swap_and_the_shield(self):
        mh, preset = base.GOLD
        words = g.added_build(fl.hexid(mh), preset=fl.hexid(preset))['words']
        plain = g.added_build(fl.hexid(mh))['words']
        self.assertNotEqual(words, plain)
        out, _ = g.apply(self.base, {'experimental': True, 'add': [dict(self.pick(mh, preset), record='donor', bulletproof='stack',
                                                                         mmswap={'put': [], 'drop': [words[-1]]})]})
        car, got, _ = self.car(out)
        self.assertNotIn(words[-1], got)
        self.assertTrue(car['protectionStacked'])
        self.assertTrue(g.read(self.base)['standoutMods'])

    def test_one_that_is_called_still_refuses(self):
        (mh, preset), = [k for k, _ in standout.offered() if standout.called(*k)][:1]
        slot = fl.hexid(next(m['hash'] for m in g.MODELS.values() if m['item'] and fl.hexid(m['hash']) == g.read(self.base)['slotDefault']))
        with self.assertRaises(fl.FeatureError):
            g.apply(self.base, {'experimental': True, 'add': [dict(self.pick(mh, preset), slotModel=slot, record='donor', mods={'livery': None})]})


if __name__ == '__main__':
    unittest.main()
