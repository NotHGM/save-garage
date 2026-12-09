"""1.57.0, the Teleport map's 3D and Game-map buildings now come from the game's REAL static-building geometry (map
placements x archetype bounding boxes, in derived/map/buildings.jsonl) instead of the old roof-minus-ground height-map
guess. This checks the generator's new rasteriser (tools/gen_teleportmap.py buildings_raster/point_in_poly) turns real
world footprints into the right 8 m grid cells and heights, and that the shipped ui/map artifacts still parse and carry
buildings. The on-disk SGWD/SGGM format is unchanged, so the app readers (ui/teleport-map.js, ui/teleport-gamemap.js)
and the site need no format change."""
import gzip
import importlib.util
import pathlib
import struct
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
GEN = ROOT / 'tools' / 'gen_teleportmap.py'
MAP = ROOT / 'ui' / 'map'


def load_gen():
    spec = importlib.util.spec_from_file_location('gen_teleportmap', GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Raster(unittest.TestCase):
    """buildings_raster / point_in_poly: real world footprints -> the 8 m grid cells and their roof-above-ground."""

    @classmethod
    def setUpClass(cls):
        cls.gen = load_gen()

    def test_point_in_poly_axis_box(self):
        # a 16 x 16 m square at the origin: the two cell centres inside it are True, those outside False
        poly = np.array([[-8.0, -8.0], [8.0, -8.0], [8.0, 8.0], [-8.0, 8.0]])
        gx = np.array([-4.0, 4.0, 20.0])          # cols' world x
        gy = np.array([4.0, -4.0, -20.0])         # rows' world y
        ins = self.gen.point_in_poly(gx, gy, poly)
        self.assertTrue(ins[0, 0] and ins[0, 1] and ins[1, 0] and ins[1, 1])
        self.assertFalse(ins[2, 2] or ins[0, 2] or ins[2, 0])

    def test_rotated_footprint_cells(self):
        # a 45-degree-turned long bar should cover a diagonal run of cells, not its bounding box's corners
        c, s = np.cos(np.pi / 4), np.sin(np.pi / 4)
        R = np.array([[c, -s], [s, c]])
        rect = np.array([[-30, -5], [30, -5], [30, 5], [-30, 5]], float) @ R.T
        gx = (np.arange(-6, 7) + 0.5) * 8.0
        gy = (np.arange(-6, 7)[::-1] + 0.5) * 8.0
        ins = self.gen.point_in_poly(gx, gy, rect)
        self.assertTrue(ins.any())
        # the top-right corner of the AABB is empty (a true diagonal bar, not a box)
        self.assertFalse(ins[0, -1])

    def test_raster_heights_and_mask(self):
        gen = self.gen
        import json
        import tempfile
        # grid: x_min 0, y_max 48, 6x6 cells of 8 m -> cell centres x in {4..44}, y in {44..4}
        low = np.zeros((6, 6), np.float64)
        buildings = [
            {'poly': [[2, 26], [22, 26], [22, 46], [2, 46]], 'roof': 30.0, 'base': 0.0, 'name': 'a'},     # a tall box
            {'poly': [[34, 2], [46, 2], [46, 14], [34, 14]], 'roof': 8.0, 'base': 0.0, 'name': 'b'},      # a short one
        ]
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / 'map'
            p.mkdir()
            (p / 'buildings.jsonl').write_text('\n'.join(json.dumps(b) for b in buildings) + '\n')
            mask, bheight, n = gen.buildings_raster(pathlib.Path(d), 0, 6 * 8, 6, 6, low)
        self.assertEqual(n, 2)
        self.assertTrue(mask.any())
        # the tall building's cells carry about its roof height above the ground (30 m), the short one about 8 m
        self.assertAlmostEqual(bheight[mask].max(), 30.0, delta=0.01)
        self.assertGreater((np.abs(bheight - 8.0) < 0.01).sum(), 0)
        # no building, no height
        self.assertEqual(bheight[~mask].max(), 0.0)

    def test_roof_is_above_the_ground_plane(self):
        # the stored height is roof MINUS ground, so a building on a hill is not taller than it is
        import json
        import tempfile
        gen = self.gen
        low = np.full((4, 4), 50.0)                     # ground at 50 m; grid x_min 0, y_max 32
        b = {'poly': [[2, 14], [22, 14], [22, 30], [2, 30]], 'roof': 65.0, 'base': 50.0, 'name': 'hill'}
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / 'map'
            p.mkdir()
            (p / 'buildings.jsonl').write_text(json.dumps(b) + '\n')
            mask, bheight, n = gen.buildings_raster(pathlib.Path(d), 0, 4 * 8, 4, 4, low)
        self.assertAlmostEqual(bheight[mask].max(), 15.0, delta=0.01)


class Artifacts(unittest.TestCase):
    """The shipped binaries still parse and carry real buildings (format unchanged: SGWD v2, SGGM v1)."""

    def test_world_bin_buildings(self):
        buf = gzip.decompress((MAP / 'world.bin.gz').read_bytes())
        self.assertEqual(buf[:4], b'SGWD')
        self.assertEqual(struct.unpack('<H', buf[4:6])[0], 2)
        # the building block starts after terrain + coast + roads + borders; rather than re-walk it all, just confirm
        # the magic/version and that leonida.json reports buildings from the map placements
        import json
        meta = json.loads((MAP / 'leonida.json').read_text('utf-8'))
        self.assertGreater(meta['land']['buildings'], 500)
        self.assertEqual(meta['land'].get('buildingSource'), 'map-placements')
        self.assertGreater(meta['land'].get('buildingInstances', 0), 500)

    def test_gamemap_has_building_layers(self):
        buf = gzip.decompress((MAP / 'gamemap.bin.gz').read_bytes())
        self.assertEqual(buf[:4], b'SGGM')
        self.assertEqual(struct.unpack('<H', buf[4:6])[0], 1)
        import json
        minfo = json.loads((MAP / 'leonida.json').read_text('utf-8'))['gamemap']
        building = [L for L in minfo['layers'] if L['kind'] >= 20]
        self.assertEqual(len(building), len(minfo['levels']))
        self.assertGreater(sum(L['shapes'] for L in building), 0)


if __name__ == '__main__':
    unittest.main()
