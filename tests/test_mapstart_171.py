"""Where the ready maps of the Map builder stand (1.71.0, after two rounds of tests in the game on a PC): none on the
military airfield in the Keys, and the maps in the sky over the sea off the beach, their helicopter on the sand."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'engine'))
import synth  # noqa: F401,E402
import nodescript  # noqa: E402
import teleport  # noqa: E402

JS = r'''
import(require('url').pathToFileURL(process.argv[1]).href).then(({MAPS, placeMap}) => {
  const out = {};
  for (const id of Object.keys(MAPS)) { const m = placeMap(id, () => 2); out[id] = {sky: !!MAPS[id].at.sky, note: MAPS[id].note, start: m.start, items: m.items.map(i => i.p), first: m.items[0].k}; }
  console.log(JSON.stringify(out));
});
'''


class Start(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run(['node', '-e', JS, os.path.join(ROOT, 'ui', 'builder-maps.js')], capture_output=True, text=True, timeout=60)
        cls.maps = json.loads(r.stdout)

    def test_no_map_on_the_military_airfield(self):
        for i, m in self.maps.items():
            for x, y, _ in [m['start']] + m['items']:
                self.assertFalse(-7800 < x < -6200 and -7600 < y < -6000, i)

    def test_sky_maps_over_the_sea_with_a_helicopter_on_the_beach(self):
        sky = {i: m for i, m in self.maps.items() if m['sky']}
        self.assertGreater(len(sky), 8)
        for i, m in sky.items():
            for x, y, z in m['items'][1:]:
                with self.assertRaises(teleport.fl.FeatureError, msg=i) as e:
                    teleport.ground(x, y)
                self.assertEqual(str(e.exception), 'teleport_water', i)
            heli, start = m['items'][0], m['start']
            self.assertLess(((heli[0] - start[0]) ** 2 + (heli[1] - start[1]) ** 2) ** 0.5, 15, i)
            for p in (heli, start):
                self.assertLess(teleport.ground(p[0], p[1])['surface'], 4, i)        # dry sand, not a roof
            self.assertIn('on the beach', m['note'], i)


class BigPieces(unittest.TestCase):
    def test_the_lowest_point_stands_on_the_ground(self):
        """The game lifts an object so its lowest point is at the row's height: with the exact box a bridge stands on the
        ground instead of hanging in the air, as the first test pack's pieces did."""
        import placed
        import placeddata as D
        big = [o for o in D.OBJECTS if o[1] == 'big']
        self.assertEqual(len(big), 21)
        for o in big:
            ground = 4.0
            rows, _ = placed._build([{'k': o[0], 'p': [0, 0, ground - o[6][2]], 'r': [0, 0, 0]}])
            self.assertIn(b'%.6f' % ground, rows[0], o[0])

    def test_a_loose_flag_hangs_above_the_ground(self):
        js = open(os.path.join(ROOT, 'ui', 'builder.js'), encoding='utf-8').read()
        self.assertIn('+ 0.01 + loose(k)', js)
        self.assertIn("x.shape === 'panel'", js)


if __name__ == '__main__':
    unittest.main()
