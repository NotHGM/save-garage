"""Rim 1, 2 and 3 are colours of one rim (nkhowell93 on Discord, 30 Dec 2026: "why is there only 3 options"): the rim
colours' help says so, and so does the 3D Garage's own list of a car's Wheel Rim rows."""
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from i18nlook import look  # noqa: E402
import json  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class TestRimColoursSay(unittest.TestCase):
    def say(self):
        return re.search(r"const ST_RIM_SAY = '([^']+)'", APP).group(1)

    def test_the_text(self):
        self.assertIn('not three wheels', self.say())
        self.assertIn('All four wheels', self.say())

    def test_both_places_show_it(self):
        self.assertIn("const ST_RIM_GRP = ['Rim colours', ST_RIM_SAY,", APP)
        self.assertIn('/^Wheel Rim \\d/i.test(x.c?.label', APP)
        self.assertIn('${esc(T(ST_RIM_SAY))}', APP)

    def test_every_language_has_it(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertTrue(look(d, self.say()), f.name)


if __name__ == '__main__':
    unittest.main()
