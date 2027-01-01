# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Jason's body hair (1.71.0, engine/barber.py BODY HAIR): out of his looks, or his own back in place of what another
character's look brought (bigemc30504, lawhorn, hxnterdev and others on Discord)."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: F401  (puts engine/ on the path)
import barber as B
import charlooks as L
import featurelib as fl
import test_charlooks_157 as CL

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
OWN = {'b2024167', 'c8c73da0'}
ALL = {'%08x' % h for h in B.BODY_HAIR}


def held(b, slot=0x3db5f65a):
    return {k for k, _ in CL.kits(b, 'jason', slot)}


def now(b):
    return next(c for c in B.read(b)['characters'] if c['key'] == 'jason').get('bodyHair')


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = CL.save()
        cls.b = b if now(b) == 'own' else B.apply(b, {'jason': {'bodyHair': 'own'}})[0]

    def test_out_and_back(self):
        self.assertEqual(now(self.b), 'own')
        self.assertLessEqual(OWN, held(self.b))
        out, log = B.apply(self.b, {'jason': {'bodyHair': 'none'}})
        self.assertEqual((now(out), held(out) & ALL), ('none', set()))
        self.assertEqual(held(out), held(self.b) - OWN, 'nothing else goes')
        self.assertEqual((log[0]['kind'], log[0]['to'], log[0]['experimental']), ('bodyHair', 'No body hair', True))
        self.assertEqual(B.apply(out, {'jason': {'bodyHair': 'none'}}), (out, []))
        back, _ = B.apply(out, {'jason': {'bodyHair': 'own'}})
        self.assertEqual((now(back), held(back)), ('own', held(self.b)))

    def test_what_another_character_brought(self):
        v = L.apply(self.b, {'experimental': True, 'jason': {'preset': 'hitman', 'parts': ['face', 'hair', 'body', 'outfit']}})[0]
        self.assertEqual(now(v), 'other')
        own, log = B.apply(v, {'jason': {'bodyHair': 'own'}})
        self.assertEqual((now(own), log[0]['kitsRemoved']), ('own', ['d770593c']))
        none, _ = B.apply(v, {'jason': {'bodyHair': 'none'}})
        self.assertEqual(now(none), 'none')
        for slot in (0x3db5f65a, L.WORN):
            self.assertEqual(held(none, slot), held(v, slot) - ALL)
            self.assertEqual(held(own, slot), held(v, slot) - {'d770593c'}, 'his own goes only where the game keeps it')

    def test_lucia_and_everything_else_untouched(self):
        out, _ = B.apply(self.b, {'jason': {'bodyHair': 'none'}})
        s0, s1 = fl.Save(self.b), fl.Save(out)
        a, z = json.loads(s0.text(B.LOOKS)), json.loads(s1.text(B.LOOKS))
        me = '0x%08x' % CL.P.OUTFIT_KEY['jason']
        pick = lambda d: [x for x in d[fl.CODE][fl.key(B.LOOKS)][B.K_OUTFITS] if x.get('$key') != me]
        self.assertEqual(pick(a), pick(z))

    def test_refusals(self):
        for bad in ({'lucia': {'bodyHair': 'none'}}, {'jason': {'bodyHair': 'yes'}}, {'jason': {'bodyHair': True}}):
            with self.assertRaises(fl.FeatureError):
                B.apply(self.b, bad)
        self.assertEqual(B.apply(self.b, {'jason': {'bodyHair': None}}), (self.b, []))
        self.assertEqual(B.preview(self.b, {'jason': {'bodyHair': 'none'}}), {})


class Page(unittest.TestCase):
    def test_words(self):
        texts = [*B.BODY_HAIR_SAYS.values(), 'Body hair', 'Body hair (Jason)', 'Keep as it is', 'Not tried in the game yet.',
                 'In the game, he can also shave it off at a bathroom mirror at home.',
                 'The hair on his chest, arms and legs.', 'A character from NPC swap can bring body hair in another colour.']
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if t not in d], [], f.name)
        for t in B.BODY_HAIR_SAYS.values():
            self.assertIn("'%s'" % t, APP)

    def test_the_pick_survives_a_reload(self):
        self.assertIn("k === 'bodyHair' && Object.hasOwn(BB_BODY, id)", APP)
        self.assertIn("!(who === 'jason' && (kind === 'bodyHair' || kind === 'sweat'))", APP)


if __name__ == '__main__':
    unittest.main()
