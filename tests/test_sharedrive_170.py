# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (dtrappleyea, #car-discussion, 28 Dec 2026): "does it not transfer over the awd stuff with the share code?" A car
on another handling set (engine/garagedrive.py) went in on its own set from a code or a file, so a '74 Vamos made
all-wheel drive came out rear-wheel drive. The car dict now has 'drive', SGV2 writes a 0 bit and the set after the rows, and
the import writes and reads it back. Codes without it stay as they were. Synthetic saves."""
import json
import pathlib
import shutil
import struct
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401 (puts engine/ on the path)
import featurelib as fl
import garage as g
import garagedrive as gdr
import vehicleshare as vs
from test_vehicle_share import err
from test_sharelivery_158 import M32, one_car_save, police_bison, words_of

ROOT = pathlib.Path(__file__).resolve().parents[1]
VAMOS = 0xfd128dfd
KEY = '00001001'


def set_of(b, key):
    recs = fl.payload(fl.Save(b).text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
    rec = next(r for r in recs if r[g.K_REC_ID] & M32 == int(key, 16))
    return struct.unpack_from('<I', g._record_raw(rec), 20)[0]


class DriveInACode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        name = g.MODELS[VAMOS]['name']
        cls.plain = one_car_save(name, vs.bases(VAMOS)[0][2])
        cls.awd = next(w for w in gdr.choices(VAMOS) if 0 < gdr.info(w)['share'] < 1000)
        cls.b, _ = g.apply(cls.plain, {'drives': [{'key': KEY, 'set': '%08x' % cls.awd}], 'experimental': True})

    def test_the_set_goes_in_the_code_and_back_into_a_save(self):
        self.assertEqual(set_of(self.b, KEY), self.awd)
        x = vs.export(self.b, KEY)
        self.assertEqual(x['car']['drive'], '%08x' % self.awd)
        self.assertEqual(vs.decode(x['code'])['drive'], '%08x' % self.awd)
        for entry in ({'code': x['code']}, {'car': vs.parse_file(vs.build_file([x['car']]))[0]}):
            out, log = g.apply(self.plain, {'shared': [dict(entry, replace=KEY)], 'experimental': True})
            key = next(e for e in log if e.get('step') == 'shared')['key']
            self.assertEqual(set_of(out, key), self.awd)
            self.assertEqual(words_of(out, key), x['car']['words'])
            self.assertEqual(vs.export(out, key)['car']['drive'], x['car']['drive'])

    def test_the_same_car_on_its_own_set_does_not_count_as_there_already(self):
        """The spot holds the car on its own set: the code with the swap is another car, the same code twice is not."""
        spot = vs.export(self.plain, KEY)['spot']
        spot = spot if isinstance(spot, str) else next(c['spot'] for c in g.view(self.plain)['cars'] if c['key'] == KEY)
        x = vs.export(self.b, KEY)
        with self.assertRaises(fl.FeatureError) as e:
            g.apply(self.plain, {'shared': [{'code': x['code'], 'spot': spot}], 'experimental': True})
        self.assertEqual(e.exception.args[0], 'spot_taken')

    def test_a_car_on_its_own_set_keeps_the_code_it_had(self):
        x = vs.export(self.plain, KEY)
        self.assertNotIn('drive', x['car'])
        self.assertEqual(x['dropped']['drive'], 0)
        longer = vs.export(self.b, KEY)
        self.assertGreater(len(longer['code']), len(x['code']))

    def test_the_card_says_what_comes_with_it(self):
        n = next(n for n in vs.notes(vs.export(self.b, KEY)['car']) if n['kind'] == 'drive')
        self.assertEqual(n['share'], gdr.info(self.awd)['share'])
        self.assertTrue(n['label'])
        self.assertFalse([n for n in vs.notes(vs.export(self.plain, KEY)['car']) if n['kind'] == 'drive'])

    def test_the_card_names_the_cars_own_drive_when_the_code_has_none(self):
        """1.71.0 (isayweee, 30 Dec 2026): a rear-wheel drive '85 Blista shared from 1.69.1 came in front-wheel drive."""
        blista = 0x3dee5eda
        own = gdr.OWN[blista]['share']
        self.assertEqual(own, 1000)
        car = {'model': '%08x' % blista, 'words': [], 'rows': []}
        self.assertEqual([n for n in vs.notes(car) if n['kind'].startswith('drive')], [{'kind': 'drive_own', 'share': own}])
        rear = next(w for w in gdr.choices(blista) if gdr.info(w)['share'] == 0)
        self.assertEqual([n['kind'] for n in vs.notes(dict(car, drive='%08x' % rear)) if n['kind'].startswith('drive')], ['drive'])
        # rear-wheel drive as almost every road car is: nothing to say; nor on a police spec
        self.assertFalse([n for n in vs.notes(vs.export(self.plain, KEY)['car']) if n['kind'] == 'drive_own'])
        self.assertFalse([n for n in vs.notes(dict(car, spec='police')) if n['kind'] == 'drive_own'])

    def test_a_set_that_may_not_go_on_the_model_is_refused(self):
        car = vs.export(self.plain, KEY)['car']
        tall = next(w for w, x in gdr.SETS.items() if gdr.BODY.get(gdr.CLASS.get(x[0])) == 'tall')
        for bad in ('%08x' % tall, '%08x' % VAMOS, '12345678', 'x', None):
            self.assertEqual(err(vs.check_car, dict(car, drive=bad)), 'share_bad_code', bad)

    def test_the_police_spec_still_has_its_one_bit(self):
        b, _ = police_bison()
        x = vs.export(b, KEY)
        self.assertEqual(vs.decode(x['code'])['spec'], 'police')
        self.assertNotIn('drive', x['car'])


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class Page(unittest.TestCase):
    def test_the_import_card_names_the_drive(self):
        ui = (ROOT / 'ui/app.js').read_text('utf-8')
        a, d = ui.index('  function vshNotes(G, x) {'), ui.index('  function gaDriveSay(d) {')
        js = ("const T=s=>s,esc=s=>s,ic=s=>'',nf=new Intl.NumberFormat('en');%s%s"
              "console.log(vshNotes({}, {notes: [{kind: 'drive', share: 400, label: 'Banshee GTS'}]}))"
              % (ui[d:ui.index('\n  }\n', d) + 5], ui[a:ui.index('\n  }\n', a) + 5]))
        out = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True, timeout=30).stdout
        self.assertIn('It comes with its changed drive:', out)
        self.assertIn('All-wheel drive, 60% rear / 40% front (Banshee GTS)', out)
        js = js.replace("kind: 'drive', share: 400, label: 'Banshee GTS'", "kind: 'drive_own', share: 1000")
        out = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True, timeout=30).stdout
        self.assertIn('It drives as this car normally does:', out)
        self.assertIn('Front-wheel drive', out)
        self.assertIn('Ask for a new code, or change the drive under Your garages once the car is in.', out)
        for path in (ROOT / 'ui/i18n').glob('*.json'):
            words = json.loads(path.read_text('utf-8'))
            self.assertTrue(words.get('It comes with its changed drive:'), path.stem)
            self.assertTrue(words.get('It drives as this car normally does:'), path.stem)
            self.assertTrue(words.get('Weight, engine and grip come from that car too. Experimental.'), path.stem)


if __name__ == '__main__':
    unittest.main()
