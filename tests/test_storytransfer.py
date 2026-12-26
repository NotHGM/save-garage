"""Optional regression tests using the local checkpoint library, read-only."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import app
import featurelib as fl
import missioncheckpoint as cp
import missions
import money
import storytransfer as st
import tasks
import xboxsave


class StoryTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not {'air_final', 'mny_car', 'ant_intro'} <= set(st.presets()):
            raise unittest.SkipTest('Needs local test checkpoints')
        rows = cp.library()
        keys = app.xbox_keys()
        if not rows or not keys:
            raise unittest.SkipTest('Needs the local checkpoint library and configured PC save support')
        cls.saves = {r['title']: cp.load_entry(r['id'], keys)[0] for r in rows
                     if r['title'] in ('Gone Fishing', 'Headliners')}
        if len(cls.saves) != 2:
            raise unittest.SkipTest('Needs Gone Fishing and Headliners')

    def test_both_directions(self):
        for name, source in self.saves.items():
            donor = next(v for k, v in self.saves.items() if k != name)
            result = st.merge(source, donor)
            xboxsave.check_jsav(result)
            app.validate_recovery(result, source)
            old, new = fl.Save(source), fl.Save(result)
            self.assertEqual(money.scan(source)['items'], money.scan(result)['items'])
            self.assertEqual(old.text(fl.INVENTORY), new.text(fl.INVENTORY))
            self.assertEqual(old.text(money.SEC_LEDGER), new.text(money.SEC_LEDGER))
            self.assertEqual(new.text(st.flow.SEC), fl.Save(donor).text(st.flow.SEC))
            def side(save):
                return sorted((h, t) for h, t in tasks.records(save) if t != 1)
            self.assertEqual(side(old), side(new))
            self.assertEqual(missions.read(result)['upNext'], missions.read(donor)['upNext'])
            self.assertEqual(st.merge(result, donor), result)

    def test_bundled_presets(self):
        source = self.saves['Gone Fishing']
        before = fl.Save(source)
        ids = st.presets()
        self.assertTrue(ids)
        self.assertEqual(len(set(ids)), len(ids))
        for mid in ids:
            with self.subTest(mid=mid):
                preset, menu = st.presets(mid)
                result = st.merge(source, preset)
                xboxsave.check_jsav(result)
                app.validate_recovery(result, source)
                after = fl.Save(result)
                self.assertEqual(missions.read(result)['upNext'], mid)
                self.assertEqual(after.text(st.flow.SEC), fl.Save(preset).text(st.flow.SEC))
                self.assertEqual(money.scan(source)['items'], money.scan(result)['items'])
                for section in (fl.INVENTORY, money.SEC_LEDGER):
                    self.assertEqual(before.text(section), after.text(section))
                self.assertEqual(sorted(r for r in tasks.records(before) if r[1] != 1),
                                 sorted(r for r in tasks.records(after) if r[1] != 1))

    def test_prison_transition(self):
        preset, _ = st.presets('mny_car')
        donor = fl.Save(preset)
        old = fl.Save(self.saves['Gone Fishing'])
        blank = donor.text(st.RESUME)
        prison = blank.replace(st.ZERO_ID, st.PRISON_IDS[0], 1).replace(st.ZERO_ID, st.PRISON_IDS[1], 1)
        old.set_text(st.RESUME, prison)
        before = list(old.secs)
        st.transition(old, donor)
        self.assertEqual(old.text(st.RESUME), blank)
        changed = {e[0] for e, a, b in zip(old.ents, before, old.secs) if a != b}
        self.assertEqual(changed, {st.RESUME, st.PED})
        for key in ('$0x0c928991', '$0x0834e1d0'):
            def field(t):
                i, j = fl.walk(t, '$0x7a47cb05', fl.key(st.PED), key)
                return t[i:j]
            expected = donor.text(st.PED) if key == '$0x0c928991' else before[old.index(st.PED)]
            self.assertEqual(field(old.text(st.PED)), field(expected))
        old.set_text(st.RESUME, prison.replace(st.PRISON_IDS[1], st.ZERO_ID))
        previous = list(old.secs)
        st.transition(old, donor)
        self.assertEqual(previous, old.secs)

    def test_world_presets(self):
        source = self.saves['Headliners']
        before = fl.Save(source)
        self.assertEqual(st.presets(titles=True)['air_final'], 'Headliners')
        for mid in st.presets():
            with self.subTest(mid=mid):
                checkpoint, _ = st.presets(mid)
                result = st.apply_world(source, checkpoint)
                app.validate_recovery(result, source)
                xboxsave.check_jsav(result)
                after = fl.Save(result)
                self.assertEqual(missions.read(result)['upNext'], mid)
                for section in (fl.INVENTORY, money.SEC_LEDGER, 0x7e56d644, 0x6ac593ca):
                    self.assertEqual(before.text(section), after.text(section))
                self.assertEqual(money.scan(source)['items'], money.scan(result)['items'])
                self.assertEqual(sorted(r for r in tasks.records(before) if r[1] != 1),
                                 sorted(r for r in tasks.records(after) if r[1] != 1))
                for section in st.WORLD:
                    self.assertEqual(after.text(section), fl.Save(checkpoint).text(section))

    def test_rewind_clears_future_times(self):
        source = self.saves['Headliners']
        preset, _ = st.presets('ant_intro')
        result = st.apply_world(source, preset)
        target = fl.Save(preset)
        records, stats = st.records(target)[0], missions._stats(target)
        before, after = missions._stats(fl.Save(source)), missions._stats(fl.Save(result))
        cleared = 0
        for mission in st.missionorder.MAIN:
            for part in mission['parts']:
                owner = part['owner']
                passed = missions._part_state(part, records, stats)[0]
                previous = before.get(owner, (0, 0))[1]
                self.assertEqual(after.get(owner, (0, 0))[1], previous if passed else 0)
                cleared += int(not passed and previous > 0)
        self.assertGreater(cleared, 0)

    def test_checkpoint_inventory(self):
        source = self.saves['Headliners']
        before = fl.Save(source)
        for mid in st.presets():
            with self.subTest(mid=mid):
                checkpoint, _ = st.presets(mid)
                result = st.carry_inventory(source, checkpoint)
                app.validate_recovery(result, source)
                xboxsave.check_jsav(result)
                after = fl.Save(result)
                for section in (fl.INVENTORY, money.SEC_LEDGER):
                    self.assertEqual(fl.Save(checkpoint).text(section), b'{}')
                    self.assertEqual(before.text(section), after.text(section))
                self.assertEqual(money.scan(source)['items'], money.scan(result)['items'])
                self.assertEqual(missions.read(result)['upNext'], mid)
                self.assertEqual(tasks.records(after), tasks.records(fl.Save(checkpoint)))
        with self.assertRaises(fl.FeatureError):
            st.carry_inventory(source, self.saves['Gone Fishing'])
