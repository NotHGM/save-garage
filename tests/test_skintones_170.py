"""1.70.0: the skin tone palette in NPC swap (asked for on Discord again and again). Every complexion kit of the game with
its colour (engine/skintones.py), written as Custom hash's part 'skin'. Synthetic saves (test_mandysave_157's)."""
import json
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import charlookshash as AH
import skintones as T
import test_anyhash_162 as A
import test_mandysave_157 as MS

APP = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')
UNNAMED = ('20410793', '6177ca19')         # two tones no look and no list of the app names


def tones(b, who, slot=MS.LOOK):
    return [k for k in MS.kits(b, slot, who) if k in T.TONES]


def go(b, who, **c):
    return L.apply(b, {'experimental': True, who: c})


class Tones(unittest.TestCase):
    def test_the_list(self):
        self.assertGreater(len(T.TONES), 120)
        for k, rgb in T.TONES.items():
            self.assertRegex(rgb, r'^[0-9a-f]{6}$')
            self.assertEqual(L.ROLES[k], 'complexion', k)
            self.assertEqual(AH.where_of(k)['part'], 'skin', k)
        self.assertEqual(len(set(T.SHOWN)), len(T.SHOWN))
        light = [sum(w * int(rgb[i:i + 2], 16) for w, i in ((.299, 0), (.587, 2), (.114, 4))) for _, rgb in T.rows()]
        self.assertEqual(light, sorted(light, reverse=True))                       # lightest first
        for own in re.search(r"TONE_OWN = \{lucia: '(\w+)', jason: '(\w+)'\}", APP).groups():
            self.assertIn(own, T.SHOWN)

    def test_every_tone_fits_both(self):
        for who in L.WHO:
            for k in T.SHOWN:
                self.assertEqual(AH.verdict(who, 'skin', k)[0], 'ok', (who, k))
        self.assertNotEqual(AH.verdict('lucia', 'piece', T.SHOWN[0])[0], 'ok')

    def test_one_tone_at_a_time_and_back(self):
        b = MS.save()
        for who in L.WHO:
            copy = A.own_copy(b, who)
            one, _ = go(b, who, custom=[{'part': 'skin', 'hash': UNNAMED[0]}])
            self.assertEqual(tones(one, who), [UNNAMED[0]], who)
            two, _ = go(one, who, custom=[{'part': 'skin', 'hash': UNNAMED[1]}])   # another browser: no 'hashes'
            self.assertEqual(tones(two, who), [UNNAMED[1]], who)
            self.assertEqual(A.strip(two, who), A.strip(b, who))
            self.assertEqual(go(two, who, restore=copy)[0], b, who)

    def test_a_look_brings_its_own_tone_afterwards(self):
        one, _ = go(MS.save(), 'lucia', custom=[{'part': 'skin', 'hash': UNNAMED[0]}])
        self.assertEqual(tones(go(one, 'lucia', preset='valentina')[0], 'lucia'), ['69967828'])
        both, _ = go(MS.save(), 'lucia', preset='valentina', custom=[{'part': 'skin', 'hash': UNNAMED[0]}])
        self.assertEqual(tones(both, 'lucia'), [UNNAMED[0]])

    def test_the_page_gets_them(self):
        self.assertEqual(L.read(MS.save())['tones'], T.rows())

    def test_the_page_says_to_load_twice(self):
        """1.71.0: a player picked a tone on a PS5 and saw no change (Discord, 31 December 2026)."""
        body = APP[APP.index('  function nsToneHtml('):APP.index("  const TONE_OWN = {")]
        root = pathlib.Path(__file__).resolve().parents[1]
        for text in ('No change in the game?', 'Load the changed save twice without closing the game.'):
            self.assertIn("esc('%s')" % text, body)
            for f in sorted((root / 'ui' / 'i18n').glob('*.json')):
                self.assertTrue(json.loads(f.read_text(encoding='utf-8')).get(text), (f.name, text))


if __name__ == '__main__':
    unittest.main()
