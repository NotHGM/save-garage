# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Vix (Oiled up Jason) (1.71.0, engine/barber.py THE VIX): Jason's sweat all the way up, or off."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import barber as B  # noqa: E402
import charlooks as L  # noqa: E402
import featurelib as fl  # noqa: E402
import i18nlook  # noqa: E402
import savedit  # noqa: E402
import test_charlooks_157 as CL  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def raw(b, who='jason'):
    return L.field_spans(bytes(fl.Save(b).text(B.LOOKS)), who)[B.SWEAT][1]


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = fl.Save(CL.save())                          # the made-up save's characters have no RPGData: give them some
        t = bytes(s.text(B.LOOKS))
        for who, n in (('jason', b'0.350221'), ('lucia', b'0.112425')):
            m = L._entry(t, who)
            text = b'{"%s":%s,"$0x7f35453e":0,"$0x00621e80":0}' % (B.SWEAT.encode(), n)
            if L.K_RPG in m:
                a, z = m[L.K_RPG]
                t = t[:a] + text + t[z:]
            else:
                a = min(v[0] for v in m.values())
                a = t.rindex(b'{', 0, a) + 1
                t = t[:a] + b'"%s":%s,' % (L.K_RPG.encode(), text) + t[a:]
        s.set_text(B.LOOKS, t)
        cls.b = s.build()

    def now(self, b):
        return next(c for c in B.read(b)['characters'] if c['key'] == 'jason')['sweat']

    def test_up_and_off(self):
        self.assertEqual(self.now(self.b), 'some')
        out, log = savedit.apply(self.b, {'barber': {'jason': {'sweat': 'max'}}})
        self.assertEqual((raw(out), self.now(out)), (b'1.000000', 'max'))
        self.assertEqual(log[0]['to'], 'The Vix (Oiled up Jason)')
        t0, t1 = (bytes(fl.Save(x).text(B.LOOKS)) for x in (self.b, out))
        (a, z), _ = L.field_spans(t0, 'jason')[B.SWEAT]
        self.assertEqual(raw(out, 'lucia'), b'0.112425')
        self.assertEqual(t1, t0[:a] + b'1.000000' + t0[z:], 'one number, nothing else')
        self.assertEqual(B.apply(out, {'jason': {'sweat': 'max'}}), (out, []))
        self.assertEqual(raw(B.apply(out, {'jason': {'sweat': 'off'}})[0]), b'0.000000')

    def test_stays_with_a_look_that_clears_it(self):
        look = {'experimental': True, 'jason': {'preset': 'hitman', 'parts': ['face', 'hair', 'body', 'outfit']}}
        out = savedit.apply(self.b, {'barber': {'jason': {'sweat': 'max'}}, 'charLooks': look})[0]
        self.assertEqual(raw(out), b'1.000000')

    def test_refusals(self):
        for bad in ({'lucia': {'sweat': 'max'}}, {'jason': {'sweat': '2'}}, {'jason': {'sweat': 1}}, {'jason': {'sweat': []}}):
            with self.assertRaises(fl.FeatureError):
                B.apply(self.b, bad)
        self.assertEqual(B.apply(self.b, {'jason': {'sweat': None}}), (self.b, []))


class Page(unittest.TestCase):
    def test_words(self):
        note = APP[APP.index('Turns Jason’s sweat all the way up'):]
        texts = [*B.SWEAT_SAYS.values(), 'Sweat (Jason)', note[:note.index("'")]]
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if i18nlook.look(d, t) is None], [], f.name)
        for t in B.SWEAT_SAYS.values():
            self.assertIn("'%s'" % t, APP)


if __name__ == '__main__':
    unittest.main()
