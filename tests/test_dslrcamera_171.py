# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (GitHub #918, pedrolara-boop): the DSLR camera for the character who doesn't have it, one at a time, as the row
the game itself writes: in the weapons list, right under the character. Tried by him for both characters on a PS5."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: F401
import featurelib as fl
import givetools as GT
import guns
import money as M
import savedit
import i18nlook
import test_givetools as T

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CAM = 0xa6023444
TEXTS = ['DSLR camera', 'Give Lucia the camera', 'Give Jason the camera', 'Don’t give Lucia the camera', 'Don’t give Jason the camera', 'Lucia has it', 'Jason has it',
         'Gives the camera to the one who doesn’t have it. One player tried it for both on a PS5, and it was there in the game. Nobody has tried it on an Xbox. The camera can’t take photos: that is how the game made it.']


def give(b, *who):
    return GT.apply(b, {'experimental': True, 'give': ['camera_' + w for w in who]})


def camera(b, who):
    """The camera's row with every column of the weapons list, or None."""
    _, invs = guns._inventories(fl.Save(b).text(M.SEC_INV))
    inv = invs[guns.NTH[who]]
    v = guns._view(inv, who)
    rows = [r for r in v['rows'] if r['item'] == CAM]
    if not rows:
        return None
    assert len(rows) == 1
    r, L = rows[0], inv[guns.K_WEAPONS]
    val = lambda k: (L[k] if isinstance(L[k], list) else L[k]['$data'])[r['pos']]                       # noqa: E731
    return {'list': r['list'], 'under': r['parent_guid'] == v['root'], **{n: val(getattr(guns, n)) & 0xffffffff if n not in ('F', 'FAVOURITE', 'X08', 'X59') else val(getattr(guns, n))
                                                                          for n in ('S', 'Q', 'F', 'DAMAGE', 'ATTACH', 'X73', 'LOCATIONS', 'SOURCES', 'FAVOURITE', 'X08', 'X59')}}


class Camera(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = T.tool_save()

    def test_the_row_is_the_games(self):
        out, log = give(self.b, 'jason')
        self.assertEqual(camera(out, 'jason'), {'list': 3, 'under': True, 'S': GT.SLOT_TOOL & 0xffffffff, 'Q': 1, 'F': False, 'DAMAGE': 0, 'ATTACH': 0xffffffff, 'X73': 0,
                                                'LOCATIONS': guns.INVENTORY_ID['jason'], 'SOURCES': 0, 'FAVOURITE': True, 'X08': True, 'X59': False})
        self.assertIsNone(camera(out, 'lucia'), 'only the one picked')
        self.assertEqual([x['owner'] for x in log], ['jason'])
        a, z = fl.Save(self.b), fl.Save(out)
        self.assertEqual([e[0] for e, x, y in zip(a.ents, a.secs, z.secs) if bytes(x) != bytes(y)], [M.SEC_INV], 'no award, no stat, no unlock')

    def test_again_changes_nothing(self):
        out, _ = give(self.b, 'lucia', 'jason')
        self.assertTrue(camera(out, 'lucia') and camera(out, 'jason'))
        self.assertEqual(give(out, 'lucia', 'jason'), (out, []))

    def test_read(self):
        cams = lambda b: {t['who']: t['canGive'] for t in GT.read(b)['tools'] if t['id'].startswith('camera_')}      # noqa: E731
        self.assertEqual(cams(self.b), {'lucia': True, 'jason': True})
        self.assertEqual(cams(give(self.b, 'lucia')[0]), {'lucia': False, 'jason': True})

    def test_together_with_a_tool_and_through_savedit(self):
        out, log = savedit.apply(self.b, {'giveTools': {'experimental': True, 'give': ['snapgun', 'camera_lucia']}})[:2]
        self.assertTrue(camera(out, 'lucia'))
        self.assertEqual(len(T.rows(out, 'lucia', T.SNAP)), 1)

    def test_refused(self):
        with self.assertRaises(fl.FeatureError):
            GT.apply(self.b, {'give': ['camera_lucia']})
        with self.assertRaises(fl.FeatureError):
            GT.apply(self.b, {'experimental': True, 'give': ['camera_trevor']})


class Page(unittest.TestCase):
    def test_a_button_for_each(self):
        s = APP[APP.index('  function gtBlock(s) {'):]
        s = s[:s.index('\n  }\n')]
        for x in ('camera_lucia', 'camera_jason', 'DSLR camera'):
            self.assertIn(x, s)

    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in TEXTS if not i18nlook.look(d, t)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
