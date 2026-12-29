# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""roxytats-171 (the owner's PC, 29 Dec 2026: "Roxy doesn't load with her tats"). Her five tattoos are three skin decals her
look always wrote, with their entries inside the 23 the game keeps. But Lucia's own upper-body skin c4a50ff5 stood behind
Roxy's arms d16402d4 in the look records, on the same layer, as it did with Vicki until 1.63.0 (test_charlooks_vickihair_162).
Roxy's looks leave it out now, and the note and the Tattoos list say how her tattoos come."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import test_mandysave_157 as MS
import test_vicki23_170 as V

LOOKS = ('nastydimez_roxyrashad', 'nastydimez_roxyrashad_hair2')
TATTOOS = {'8158f13d', '0bec9d0c', 'f76153aa'}
HERS, LUCIAS = 'd16402d4', 'c4a50ff5'
ROOT = pathlib.Path(__file__).resolve().parents[1]


def records(b):
    """The kits of Lucia's whole look record (the made-up save's second one is cut short: it never had her arms)."""
    return [MS.kits(b, MS.LOOK)]


class Tattoos(unittest.TestCase):
    def setUp(self):
        self.b = MS.save()
        self.assertTrue(all(LUCIAS in r for r in records(self.b)))      # the save has Lucia's own arms

    def test_only_her_own_arms(self):
        for pid in LOOKS:
            for r in records(V.go(self.b, preset=pid)):
                self.assertEqual(r.count(HERS), 1, pid)
                self.assertNotIn(LUCIAS, r, pid)
                self.assertLessEqual(TATTOOS, set(r), pid)

    def test_her_tattoos_are_inside_the_23(self):
        for pid in LOOKS:
            self.assertLessEqual(TATTOOS | {HERS}, set(V.ids(V.go(self.b, preset=pid))[:L.CACHE_N]), pid)

    def test_a_save_with_the_look_of_an_older_version(self):
        """1.70.0 left both arms in: writing her look again takes Lucia's out."""
        keep = L.DROP_OWN_KEEP
        try:
            L.DROP_OWN_KEEP = {k: v for k, v in keep.items() if k[1] not in LOOKS}
            old = V.go(self.b, preset=LOOKS[0])
        finally:
            L.DROP_OWN_KEEP = keep
        self.assertTrue(all(LUCIAS in r and HERS in r for r in records(old)))
        again = V.go(old, preset=LOOKS[0])
        self.assertTrue(all(LUCIAS not in r and r.count(HERS) == 1 for r in records(again)))
        self.assertLessEqual(TATTOOS | {HERS}, set(V.ids(again)[:L.CACHE_N]))

    def test_without_body_and_skin_lucias_arms_stay(self):
        for r in records(V.go(self.b, preset=LOOKS[0], parts=['face', 'hair'])):
            self.assertIn(LUCIAS, r)
            self.assertNotIn(HERS, r)

    def test_with_her_own_skin_ticked_lucias_arms_stay(self):
        for r in records(V.go(self.b, preset=LOOKS[0], ownSkin=True)):
            self.assertIn(LUCIAS, r)

    def test_put_back(self):
        own = L.read(self.b)['characters']['lucia']['own']
        self.assertEqual(V.go(V.go(self.b, preset=LOOKS[0]), restore=own), self.b)
        for r in records(V.go(V.go(self.b, preset=LOOKS[0]), preset='own')):          # with no copy of her look at hand
            self.assertIn(LUCIAS, r)
            self.assertFalse(TATTOOS & set(r))

    def test_the_other_looks_keep_lucias_arms(self):
        for pid in ('mandy', 'monalisa', 'nastydimez_baelux'):
            self.assertTrue(all(LUCIAS in r for r in records(V.go(self.b, preset=pid))), pid)


class Page(unittest.TestCase):
    def test_the_tattoos_list_counts_them(self):
        got = L.read(V.go(MS.save(), preset=LOOKS[0]), lazy=True)['characters']['lucia']['lookTattoos']
        self.assertEqual(set(got) & TATTOOS, TATTOOS)

    def test_the_note_in_every_language(self):
        for pid in LOOKS:
            d = L.LOOK_NOTES[('lucia', pid)]
            self.assertEqual(d['tattoos'], TATTOOS)
            self.assertIn('Roxy’s tattoos need both parts', d['note'])
            for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
                self.assertNotIn(json.loads(f.read_text(encoding='utf-8')).get(d['note'], ''), ('', d['note']), (pid, f.name))


if __name__ == '__main__':
    unittest.main()
