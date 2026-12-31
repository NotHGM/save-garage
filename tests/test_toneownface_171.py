# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0: a skin tone picked by itself on Lucia or Jason with their own face gets its drawing entry inside the entries the
game keeps (bigemc30504, frankilin_no_1 and ahmanetprincessofegypt on Discord, 30 and 31 December 2026: no change in the
game). Another character's face stays as it was. Synthetic saves."""
import json
import pathlib
import re
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402,F401  (puts engine on sys.path)
import charlooks as L  # noqa: E402
import featurelib as fl  # noqa: E402
import skintones as T  # noqa: E402
import test_anyhash_162 as A  # noqa: E402
import test_mandysave_157 as MS  # noqa: E402
from i18nlook import look  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
ONE, TWO = '4886671d', '669a3f29'


def go(b, who, **c):
    return L.apply(b, {'experimental': True, who: c})[0]


def text(b):
    return bytes(fl.Save(b).text(L.LOOKS))


def cache(b, who):
    return [bytes(e) for e in L.worn_state(text(b), who)['cache'][1]]


def ids(b, who):
    return [L._kitid(e) for e in cache(b, who)]


class ToneAlone(unittest.TestCase):
    def test_inside_what_the_game_keeps_and_nothing_else_moves(self):
        b = MS.save()
        for who in L.WHO:
            was, new = cache(b, who), cache(go(b, who, custom=[{'part': 'skin', 'hash': ONE}]), who)
            self.assertEqual(len(new), len(was), who)
            moved = [i for i, (x, y) in enumerate(zip(was, new)) if x != y]
            self.assertEqual(len(moved), 1, who)
            self.assertLess(moved[0], L.CACHE_N, who)
            self.assertEqual(was[moved[0]], L.EMPTY_ENTRY, who)
            self.assertEqual(new[moved[0]], L.CUSTOM_CACHE[ONE], who)

    def test_another_tone_takes_its_place_and_put_back_is_exact(self):
        b = MS.save()
        for who in L.WHO:
            copy = A.own_copy(b, who)
            one = go(b, who, custom=[{'part': 'skin', 'hash': ONE}])
            two = go(one, who, custom=[{'part': 'skin', 'hash': TWO}])
            self.assertIn(TWO, ids(two, who), who)
            self.assertNotIn(ONE, ids(two, who), who)
            self.assertEqual(go(two, who, restore=copy), b, who)

    def test_a_full_list_stays_as_it_is(self):
        b = MS.save()
        st = L.worn_state(text(b), 'lucia')
        full = [L.CUSTOM_CACHE[k] for k in list(L.CUSTOM_CACHE)[-L.CACHE_N:]]
        out, info = [], {}
        L._tone_swapped(b'', 'lucia', [{'part': 'skin', 'kit': ONE}], {**st, 'cache': (st['cache'][0], full)}, None, out, info)
        self.assertEqual((out, info), ([], {}))

    def test_another_characters_face_stays_as_it_was(self):
        m = go(MS.save(), 'lucia', preset='mandy', parts=['face', 'hair', 'body'])
        self.assertEqual(cache(go(m, 'lucia', custom=[{'part': 'skin', 'hash': ONE}]), 'lucia'), cache(m, 'lucia'))

    def test_every_tone_on_the_page_has_an_entry(self):
        self.assertEqual([r[0] for r in T.rows() if r[0] not in L.CUSTOM_CACHE], [])

    def test_the_page_says_so(self):
        text = re.search(r"const TONE_ALONE = '([^']+)';", APP)
        self.assertIsNotNone(text)
        self.assertIn('${esc(TONE_ALONE)}', APP)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertTrue(look(json.loads(f.read_text(encoding='utf-8')), text.group(1)), f.name)


if __name__ == '__main__':
    unittest.main()
