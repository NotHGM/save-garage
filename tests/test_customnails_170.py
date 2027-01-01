"""1.70.0: fingernails and toenails that other characters wear, for Lucia (engine/customnails.py, NPC swap's Nails).
Based on triniboy64's add-on for 1.69.1, who had them on Lucia on a PS5: they go in the old nails' place in her look
records and into the outfit worn, with their drawing data. Synthetic saves (test_mandysave_157's)."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import json
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import charlookshash as AH
import customnails as N
import featurelib as fl
import test_anyhash_162 as A
import test_mandysave_157 as MS

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
FINGER, WHITE, TOE = '1060aa2d', '301cb368', '7364c788'
POLISH = 0x27297d1b                                        # the salon's French manicure
BOTH = [{'part': 'fingernails', 'hash': FINGER}, {'part': 'toenails', 'hash': TOE}]
HASHES = [[FINGER, 'fingernails'], [TOE, 'toenails']]


def go(b, who='lucia', **c):
    return L.apply(b, {'experimental': True, who: c})


def worn(b):
    return L.worn_state(fl.Save(b).text(L.LOOKS), 'lucia')


def nails(kits):
    return [k if isinstance(k, str) else k[0] for k in kits if N.part_of(k if isinstance(k, str) else k[0])]


def cached(b):
    return nails([L._kitid(e) for e in worn(b)['cache'][1]])


def polished():
    """A save whose outfit worn has a natural toenail and the salon's polish of its own, beside a garment."""
    return MS.save(worn=((MS.OWNGARMENT, MS.BASE), (POLISH, MS.BASE), (int(N.NATURAL_TOENAIL, 16), MS.BASE)))


class Nails(unittest.TestCase):
    def test_the_list(self):
        rows = N.choices()
        self.assertGreater(len(rows), 70)
        self.assertEqual(rows[0][:4], [FINGER, 'fingernails', 'fingernailsbeauty_fr1_002', 'Long, zebra'])
        self.assertEqual({r[1] for r in rows}, set(N.PARTS))
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        for kit, part, model, seen, name in rows:
            self.assertTrue(seen or name, kit)
            self.assertIn(kit, L.CUSTOM_CACHE)
            r = AH.check('lucia', part, kit)
            self.assertEqual((r['verdict'], r['cache'], r['worn'], r['where']['part']), ('ok', True, True, part), kit)
            self.assertIn(f"{model}: '", APP)
        self.assertEqual(L.read(MS.save())['nails'], rows)

    def test_for_lucia_only(self):
        self.assertNotIn('toenails', AH.WHO_PARTS['jason'])
        for who, part, kit in (('jason', 'fingernails', FINGER), ('jason', 'piece', FINGER), ('lucia', 'fingernails', TOE),
                               ('lucia', 'head', FINGER), ('lucia', 'fingernails', '432f5278')):       # the last: a man's
            with self.assertRaises(fl.FeatureError, msg=(who, part, kit)):
                AH.entries(who, [{'part': part, 'hash': kit}])

    def test_they_replace_the_old_ones(self):
        b = polished()
        out, log = go(b, custom=BOTH)
        self.assertEqual([k for k, _ in worn(out)['kits'][1]], ['%08x' % MS.OWNGARMENT, FINGER, TOE])
        self.assertEqual(sorted(cached(out)), sorted([FINGER, TOE]))
        self.assertNotIn('noDrawing', log[-1])
        t0, t1 = fl.Save(b).text(L.LOOKS), fl.Save(out).text(L.LOOKS)
        for (slot, _, was), (_, _, now) in zip(L.records(t0, 'lucia'), L.records(t1, 'lucia')):
            self.assertEqual([x for x in was if not N.part_of(x[0])], [x for x in now if not N.part_of(x[0])])
            toes = [N.part_of(k) for k, _ in was].count('toenails')
            self.assertEqual(nails(now), [TOE, FINGER] if toes else [], slot)       # 1.71.0: beside the toenail without a manicure
            self.assertLessEqual(set(nails(now)), {FINGER, TOE})
        self.assertEqual(MS.ent(b, 'jason'), MS.ent(out, 'jason'))
        self.assertEqual(go(out, custom=BOTH)[0], out)

    def test_fingernails_go_beside_the_toenail_without_a_manicure(self):
        """1.71.0: proven on a PC. Without a manicure her look records have no fingernail, and hers stayed the natural ones."""
        b = MS.save()
        before = [nails(k) for _, _, k in L.records(fl.Save(b).text(L.LOOKS), 'lucia') if k]
        self.assertIn([N.NATURAL_TOENAIL], before)
        out, _ = go(b, custom=[{'part': 'fingernails', 'hash': FINGER}])
        after = [nails(k) for _, _, k in L.records(fl.Save(out).text(L.LOOKS), 'lucia') if k]
        self.assertEqual(after, [[N.NATURAL_TOENAIL, FINGER] if x else [] for x in before])
        other, _ = go(out, custom=[{'part': 'fingernails', 'hash': WHITE}], hashes=[[FINGER, 'fingernails']])
        self.assertEqual([nails(k) for _, _, k in L.records(fl.Save(other).text(L.LOOKS), 'lucia') if k],
                         [[N.NATURAL_TOENAIL, WHITE] if x else [] for x in before])
        self.assertEqual(go(out, restore={**A.own_copy(b), 'hashes': [[FINGER, 'fingernails']]})[0], b)

    def test_a_nail_typed_as_a_piece_goes_to_its_part(self):
        self.assertEqual(go(polished(), custom=[{'part': 'piece', 'hash': TOE}])[0],
                         go(polished(), custom=[{'part': 'toenails', 'hash': TOE}])[0])

    def test_another_edit_keeps_them(self):
        one, _ = go(polished(), custom=BOTH)
        two, _ = go(one, custom=[{'part': 'piece', 'hash': '809a989f'}], hashes=HASHES)          # body piercings
        self.assertEqual(nails(worn(two)['kits'][1]), [FINGER, TOE])
        self.assertEqual(sorted(cached(two)), sorted([FINGER, TOE]))
        three, _ = go(one, custom=[{'part': 'fingernails', 'hash': WHITE}], hashes=HASHES)
        self.assertEqual(nails(worn(three)['kits'][1]), [WHITE, TOE])
        self.assertEqual(sorted(cached(three)), sorted([WHITE, TOE]))

    def test_the_way_back(self):
        b = MS.save()
        out, _ = go(b, custom=BOTH)
        self.assertEqual(sorted(cached(out)), sorted([FINGER, TOE]))
        self.assertEqual(go(out, restore={**A.own_copy(b), 'hashes': HASHES})[0], b)          # the kept copy: byte for byte
        own, _ = go(out, preset='own', hashes=HASHES)                                         # without one
        self.assertEqual((nails(worn(own)['kits'][1]), cached(own)), ([], []))
        for _, _, kits in L.records(fl.Save(own).text(L.LOOKS), 'lucia'):
            self.assertLessEqual(set(nails(kits)), {N.NATURAL_TOENAIL})

    def test_the_page(self):
        self.assertIn('${nsNailsHtml(s, who, R, pick, on)}', APP)
        self.assertIn("find: 'Nails'}", APP)
        de = json.loads((ROOT / 'ui' / 'i18n' / 'de.json').read_text(encoding='utf-8'))
        for r in N.choices():
            if r[3]:
                self.assertIn(r[3], de)


if __name__ == '__main__':
    unittest.main()
