"""1.71.0: the 3D views in a browser without import maps (Safari before 16.4, macOS 11 and 12).
Run: python3 tests/test_nomap_171.py"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import models3d  # noqa: E402

UI = ROOT / 'ui'
SPEC = re.compile(r'''(?:\bfrom|\bimport|\bimport\(|\bimportAgain\()\s*(['"])(three(?:/[^'"]*)?)\1''')


class Scripts(unittest.TestCase):
    def test_no_script_names_three_by_the_map_any_more(self):
        seen = 0
        for f in UI.rglob('*.js'):
            if f.name == 'three.module.min.js':
                continue
            raw = f.read_bytes()
            out = models3d.without_map(raw)
            if not SPEC.search(raw.decode('utf-8')):
                self.assertEqual(out, raw, f.name)               # every other script as it is
                continue
            seen += 1
            self.assertIsNone(SPEC.search(out.decode('utf-8')), f.name)
            for p in re.findall(rb'''['"](/vendor/three/[^'"]+)['"]''', out):
                self.assertTrue((UI / p.decode().lstrip('/')).is_file(), (f.name, p))
        self.assertGreater(seen, 12)

    def test_the_same_file_the_map_names(self):
        """One three.js only: the path is the one of the page's import map."""
        self.assertIn('"three": ".%s"' % '/vendor/three/build/three.module.min.js', (UI / 'index.html').read_text('utf-8'))
        self.assertEqual(models3d.without_map(b"import * as THREE from 'three';"), b"import * as THREE from '/vendor/three/build/three.module.min.js';")

    def test_only_for_a_browser_that_asks(self):
        app = (ROOT / 'engine' / 'app.py').read_text('utf-8')
        self.assertIn("if f.suffix == '.js' and models3d.NO_MAP_COOKIE in (self.headers.get('Cookie') or ''):", app)
        boot = (UI / 'boot-check.js').read_text('utf-8')
        self.assertIn("supports('importmap')", boot)
        self.assertIn("document.cookie = '%s;" % models3d.NO_MAP_COOKIE, boot)


if __name__ == '__main__':
    unittest.main()
