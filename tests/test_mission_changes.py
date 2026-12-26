"""Regression tests for local story-order edits and session-scoped checkpoints."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth
import test_sidemissions as fixtures
import missioncheckpoint
import missionorder
import missions
import featurelib as fl
import tasks


class MissionChanges(unittest.TestCase):
    def test_move_both_ways(self):
        original = fixtures.build(records=[(0x11111111, 2)], medal_rows=[0x43449fd5, 0xbcb712d0])
        for target in ('int_bank', 'ban_final', 'bil_pent'):
            with self.subTest(target=target):
                result, log = missionorder.apply(original, target)
                self.assertTrue(log)
                self.assertEqual(missions.read(result)['upNext'], target)
                self.assertEqual(missionorder.apply(result, target), (result, []))
                self.assertIn((0x11111111, 2), tasks.records(fl.Save(result)))
                self.assertEqual(fl.Save(result).text(0xd9851844), fl.Save(original).text(0xd9851844))

    def test_refusals(self):
        for target in (None, '', 'mtl_mud', 'unknown'):
            with self.assertRaises(fl.FeatureError):
                missionorder.apply(fixtures.sample(), target)
        for data in (b'', b'JSAV' + bytes(32), fixtures.sample()[:150]):
            with self.assertRaises(fl.FeatureError):
                missioncheckpoint.inspect(data)

    def test_session(self):
        data = fixtures.sample()
        token = missioncheckpoint.keep(data, 'one')['token']
        self.assertEqual(missioncheckpoint.get(token, 'one'), data)
        with self.assertRaises(fl.FeatureError):
            missioncheckpoint.get(token, 'two')
