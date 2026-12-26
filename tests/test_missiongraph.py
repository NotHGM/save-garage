"""Regression tests for the direct mission planner with local reference saves."""
import unittest
import app
import featurelib as fl
import missioncheckpoint as cp
import missiongraph as mg
import missionorder
import money
import tasks
import xboxsave


@unittest.skipUnless(mg.catalog(), 'Needs local story data and Node.js')
class MissionGraph(unittest.TestCase):
    def test_catalog(self):
        targets = mg.catalog()
        missing = {m['id'] for m in missionorder.MAIN} - targets.keys()
        self.assertEqual(missing, {'cti_pil_rd_bc_parent','com_mech_intr','cti_mech_stfc','ant_recov'})
        with self.assertRaises(fl.FeatureError):
            mg.apply(b'', 'ant_recov')

    def test_round_trip(self):
        if not cp.library() or not app.xbox_keys():
            self.skipTest('Needs local reference saves')
        for title, mid in [('Headliners','mny_party'),('Gone Fishing','air_final'),('Headliners','mtl_wake')]:
            with self.subTest(target=mid):
                row = next(r for r in cp.library() if r['title'] == title)
                source, _ = cp.load_entry(row['id'],app.xbox_keys())
                out, menu, action = mg.apply(source,mid)
                app.validate_recovery(out,source)
                xboxsave.check_jsav(out)
                self.assertIn(mid, mg.offers(out))
                self.assertTrue(0 <= menu['percent'] <= 100)
                old, new = fl.Save(source), fl.Save(out)
                for k in (fl.INVENTORY, money.SEC_LEDGER, 0x7e56d644):
                    self.assertEqual(old.text(k),new.text(k))
                self.assertEqual(sorted(r for r in tasks.records(old) if r[1]!=1),
                                 sorted(r for r in tasks.records(new) if r[1]!=1))

    def test_prison_recovery(self):
        import storytransfer as st
        if not cp.library() or not app.xbox_keys():
            self.skipTest('Needs local reference saves')
        row = next(r for r in cp.library() if r['title'] == 'Gone Fishing')
        clean, _ = cp.load_entry(row['id'], app.xbox_keys())
        self.assertFalse(mg.prison_source(clean))
        with self.assertRaises(fl.FeatureError):
            mg.recover(clean, 'rob_drive')
        fixture = fl.Save(clean)
        fixture.set_text(0x56e4cf96, b'{"$0x7a47cb05":{"$0x56e4cf96":{"$0xcb9a5ac1":[],"$0x11aa129d":[],"$0x24447d1b":[]}}}')
        fixture.set_text(0x7e56d644, b'{"$0x7a47cb05":{"$0x7e56d644":{"$0x74b31be3":[]}}}')
        fixture.set_text(st.RESUME, fixture.text(st.RESUME).replace(st.ZERO_ID, st.PRISON_IDS[0], 1).replace(st.ZERO_ID, st.PRISON_IDS[1], 1))
        source = fixture.build()
        self.assertTrue(mg.prison_source(source))
        out, menu, action = mg.recover(source, 'rob_drive')
        self.assertIn('rob_drive', mg.offers(out))
        self.assertFalse(mg.prison_source(out))
        self.assertNotIn((menu['list'] >> 8) & 255, (1, 108))
        self.assertEqual(menu['title'], menu['selectorTitle'])
        self.assertEqual(fl.Save(out).text(fl.INVENTORY), fixture.text(fl.INVENTORY))
        self.assertEqual(fl.Save(out).text(money.SEC_LEDGER), fixture.text(money.SEC_LEDGER))
        app.validate_recovery(out, source)
        xboxsave.check_jsav(out)

    def test_menu_index(self):
        self.assertEqual(mg.set_index(0x77d46c00, 95), 0x77d45f00)
        if not cp.library() or not app.xbox_keys():
            self.skipTest('Needs local reference saves')
        row = next(r for r in cp.library() if r['title'] == 'Gone Fishing')
        source, _ = cp.load_entry(row['id'], app.xbox_keys())
        for mid, index in [('coa_ship', 95), ('air_final', 113), ('clb_party', 83), ('clb_meet', 35)]:
            with self.subTest(mid=mid):
                self.assertEqual(mg.menu_label(source, mid)[0], index)
        out, menu, _ = mg.apply(source, 'coa_ship')
        self.assertEqual((menu['list'] >> 8) & 255, 95)
        self.assertFalse(menu['preserveIndex'])
        self.assertIn('coa_ship', mg.offers(out))
        self.assertEqual(menu['title'], 'Operation Savage Glory')
