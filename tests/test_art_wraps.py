# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Artist wraps (garage.py art_wraps, ui/app.js gaArtWraps): the wraps artists made for the game's mod shop, each added on its
vehicle as Add a car's own add with the wrap as its livery mod."""
import json
import re
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import garagemods as gm

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class ArtWraps(unittest.TestCase):
    def test_each_is_its_models_own_shop_part(self):
        got = garage.art_wraps()
        self.assertIn({'model': '4ee74355', 'word': '228d17f9', 'name': 'Artist Felipe Pantone'}, got)
        self.assertEqual(len(got), 16)
        for x in got:
            mh, w = int(x['model'], 16), int(x['word'], 16)
            self.assertTrue(gm.ITEM.get(w), x)
            self.assertEqual(garage._check_mods(mh, [('livery', w)]), {'livery': (w, gm.ITEM[w])})

    def test_the_build_an_add_writes_holds_it(self):
        for x in garage.art_wraps():
            mh, w = int(x['model'], 16), int(x['word'], 16)
            build = garage._mods_for_build(mh, garage._donor(mh, False), [('livery', w)])[0]
            self.assertEqual(garage._slot_words(mh, garage._build_words(build))['livery'], [w], x)          # one livery, the asked one

    def test_the_page(self):
        self.assertIn('gaArtWraps(s, plan)', JS)
        act = JS[JS.index("if (a === 'ga-art-add') {"):JS.index("if (a === 'ga-standout-add') {")]
        self.assertIn('!gaExpOn(s.file)', act)
        self.assertIn('mods: {livery: x.wrap[0]}', act)
        block = JS[JS.index('  function gaArtWraps('):JS.index("<ul class=\"ga-grid so-grid\">${list.map(card)")]
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in re.findall(r"T\('([^']+)'\)", block):
                self.assertTrue(d.get(t), (f.stem, t))

    def test_the_sheet_lists_them_with_the_versions(self):
        sheet = JS[JS.index('  function gaSheetVersions('):JS.index('  function gaSheetText(')]
        self.assertIn('all.length + art.length', sheet)
        self.assertEqual(sheet.count('${add(`cat:'), 2)                        # Add to my garage on every version, the wraps too
        rows = JS[JS.index('  function gaSheetAll('):JS.index('  function gaSheetCar(')]
        self.assertIn('cat:art:', rows)                                    # and in the list of vehicles, with a sheet of its own
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in ('With a wrap', 'The picture doesn’t show the wrap'):
                self.assertTrue(t in sheet and d.get(t), (f.stem, t))


if __name__ == '__main__':
    unittest.main()
