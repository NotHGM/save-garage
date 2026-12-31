# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""GitHub #617: Add all missing leaves minigun ammo out (nobody has found a minigun in the story). It can still be added by
itself, and a pick of it that is there already stays."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import ammo
import featurelib as fl
import nodescript  # noqa: E402
import savedit

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
MINIGUN = fl.hexid(savedit.AMMO_HASH['minigun'])


class Minigun(unittest.TestCase):
    def test_it_is_still_offered(self):
        self.assertEqual(ammo.BY_ITSELF, ('minigun',))
        self.assertEqual(ammo._choice({'lucia': [MINIGUN]}), {'lucia': [savedit.AMMO_HASH['minigun']]})

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_the_button_leaves_it_out(self):
        fn = JS[JS.index('  function onMissingAmmo('):JS.index("    S.mainKey = ''; renderMain()", JS.index('  function onMissingAmmo('))] + '}'
        js = """const T = [{id: 'aa'}, {id: '%s', byItself: true}, {id: 'bb'}, {id: 'cc', nonLethal: true}], consRows = () => 0, slotOf = () => ({file: 'f'});
          const S = {detail: {f: {missingAmmo: {characters: [{key: 'lucia', itemsFree: 9, missing: T}, {key: 'jason', itemsFree: 2, missing: T}]}}}}; let D = {}; const draftOf = () => D;
          %s
          const out = []; onMissingAmmo('mammo-all'); out.push(D.missingAmmo);
          D = {missingAmmo: {jason: ['%s']}}; onMissingAmmo('mammo-all'); out.push(D.missingAmmo);
          D = {}; onMissingAmmo('mammo-add', {dataset: {who: 'lucia', id: '%s'}}); out.push(D.missingAmmo); console.log(JSON.stringify(out));""" % (MINIGUN, fn, MINIGUN, MINIGUN)
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [{'lucia': ['aa', 'bb'], 'jason': ['aa', 'bb']},
                                                {'lucia': ['aa', 'bb'], 'jason': [MINIGUN, 'aa']},       # its own pick stays, within the room
                                                {'lucia': [MINIGUN]}])

    def test_the_page_says_why(self):
        text = re.search(r'Minigun ammo isn’t added with all the others[^<]+', JS).group()
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            self.assertTrue(json.loads(f.read_text('utf-8')).get(text), f.stem)


if __name__ == '__main__':
    unittest.main()
