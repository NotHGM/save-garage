# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Which Kitty Litter labs a save has left, and whether the game counted the others (sicwan on Discord, 30 Dec 2026: "I
*think* i have all 20 but the final mission isn't triggering"; GitHub #832). engine/kittylabs.py, read only."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'engine'), str(HERE)]
import synth                                           # noqa: F401  (engine/ on the path)
import app
import featurelib as fl
import kittylabs as K
import sidemissions

ROOT = HERE.parent
FIRST = 0x0ff67528


def read(recorded, count=None, twice=False):
    """kittylabs.read of a save with these content ids recorded and the flow's count."""
    recs = [{sidemissions.K_ID: h, sidemissions.K_TYPE: 2} for h in recorded]
    step = [(K.storyfixes._s32(K.COUNT_STEP), count, 0)] * (2 if twice else 1) if count is not None else []
    with patch.object(K.fl, 'Save'), patch.object(sidemissions, '_docs', return_value=(recs, {}, {})), \
            patch.object(K.storyfixes, '_lists', return_value=(0, 0, step, [])):
        return K.read(b'')


class Labs(unittest.TestCase):
    ALL = list(K.LABS)

    def test_the_labs_are_those_that_are_never_recorded(self):
        self.assertEqual(set(K.LABS) | {K.LAST_STEP, K.MISSION}, set(sidemissions.PLAY_ONLY))
        self.assertEqual(len(K.LABS), 20)

    def test_what_is_left_is_named(self):
        got = read([FIRST, 0xe3a0dd4c, 0x56b7e1ba], 2)
        self.assertEqual((got['done'], got['of'], got['counted'], got['behind'], got['mission']), (3, 20, 3, False, False))
        self.assertEqual({x['name'] for x in got['labs'] if x['done']}, {'La Perle 1', 'VCIA', 'Decor District'})

    def test_the_first_lab_alone_and_none_are_fine(self):
        self.assertFalse(read([FIRST])['behind'])
        self.assertFalse(read([])['behind'])

    def test_labs_the_game_never_counted(self):
        self.assertTrue(read(self.ALL)['behind'])                                 # every lab marked by an editor
        self.assertTrue(read(self.ALL, 7)['behind'])
        self.assertTrue(read([FIRST, K.MISSION])['behind'])                       # the mission marked, not played
        self.assertFalse(read(self.ALL, 19)['behind'])

    def test_a_finished_strand_is_never_behind(self):
        got = read(self.ALL + [K.LAST_STEP, K.MISSION])
        self.assertEqual((got['behind'], got['counted'], got['done']), (False, None, 20))

    def test_a_save_it_can_not_read(self):
        self.assertEqual(read([FIRST], 1, twice=True), {'problem': 'layout_changed'})
        with patch.object(K.fl, 'Save', side_effect=fl.FeatureError('no_section')):
            self.assertEqual(K.read(b''), {'problem': 'no_section'})

    def test_each_lab_is_a_place_on_the_map(self):
        d = json.loads((ROOT / 'ui' / 'map' / 'places.json').read_text(encoding='utf-8'))
        P = d['pts']['labs']
        self.assertEqual(next(c for c in d['cats'] if c['id'] == 'labs')['track'], 'labs')
        self.assertEqual({P['id'][int(i)]: k for i, k in P['k'].items()}, {p: '%08x' % h for h, (_, p) in K.LABS.items()})
        self.assertEqual({P['id'][int(i)]: t for i, t in P['t'].items()},
                         {p: 'Synthetics Lab - ' + n for n, p in K.LABS.values()})

    def test_the_completion_tab_gets_it_on_every_console(self):
        for ps5 in (True, False):
            with patch.object(app, 'is_ps5_session', return_value=ps5):
                self.assertIn('kittyLabs', [k for k, _ in app.completion_readers(b'')])

    def test_the_page(self):
        js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn('(kittyLabs(s) + houseRepairs(s) + leftToPlay(s))', js)
        self.assertIn("if (a === 'map-place')", js)
        self.assertIn("cat.track === 'labs' ? labs", js)


if __name__ == '__main__':
    unittest.main()
