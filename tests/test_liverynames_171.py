# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (mattia39casti, GitHub #840, 30 Dec 2026: "the N.O.O.S.E. livery of the '92 Patriot exists in the game, a Patriot
from Save Garage doesn't have it"): it could be put on, but the list called it "Option 2". The liveries of police, army, rescue
and company vehicles carry what is written on them now."""
import pathlib
import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import garage
import garagemods as gm
import garagepolicekit as pk

J = garage.J


def livery(name):
    return {gm.NAME.get(w) for w in gm.slots(J(name))['livery']['options']}


class Names(unittest.TestCase):
    def test_the_92_patriot(self):
        model = 0xd80f4a44
        got = [gm.NAME.get(w) for w in (0x90fcad07, 0xcd68d39e, 0x1d220406)]
        self.assertEqual(got, ['N.O.O.S.E.', 'U.S. Army, Military Police', 'U.S. Army'])
        self.assertTrue({0x90fcad07, 0xcd68d39e, 0x1d220406} <= set(gm.slots(model)['livery']['options']))

    def test_other_vehicles(self):
        words = {w for m in gm.MODS for k, x in gm.slots(m).items() if k == 'livery' for w in x['options']}
        for w in (0x24157728, 0x3404de72, 0xf600d955, 0x5a205855, 0x616fe8d7, 0xb2a18e0a, 0x004ded54, 0xeab3b7a4):
            self.assertIn(w, words)
            self.assertTrue(gm.NAME.get(w), hex(w))

    def test_the_games_own_names_stay(self):
        self.assertEqual(gm.NAME[0xd719a663], 'Mystery Paint Job')

    def test_they_agree_with_the_games_police_cars(self):
        """The department of a police car's livery (garagepolicekit, from the game's own configurations) starts its name."""
        n = 0
        for x in pk.MODELS.values():
            for w, ds in x['liveries']:
                if ds and w in gm.NAME:
                    n += 1
                    self.assertTrue(gm.NAME[w].startswith(pk.DEPARTMENTS[ds[0]]), (hex(w), gm.NAME[w], ds))
        self.assertGreater(n, 60)

    def test_the_police_editor_shows_them(self):
        app = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')
        at = app.index('data-gp-sel="livery"')
        self.assertIn('geName(s.file, p) || T(`Option ${i + 1}`)', app[at:at + 700])


if __name__ == '__main__':
    unittest.main()
