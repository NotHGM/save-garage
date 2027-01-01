# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A trunk the game may not open (1.71.0, Discord, redr5se, Xbox): bags in an added '64 Mamba GT and '64 Coquette could be
sold, but the trunk never opened. The game's files name no trunk for either, so the Trunks tab says so for such models."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import garage as G  # noqa: E402
import i18nlook  # noqa: E402
import nodescript  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')


class Shut(unittest.TestCase):
    def notes(self, source):
        part = JS[JS.index('    const selM = X.byId.get(sel.model), ownSize'):JS.index('    const byIdx = new Map(st.slots')]
        js = '''const T = x => x, esc = x => x, sel = {model: 'm', guid: 'g'}, st = {size: 2}, X = {byId: new Map([['m', {trunk: 2, trunkFrom: %s}]])};
%s
console.log(JSON.stringify([shutNote, ownOffer]));''' % (json.dumps(source), part)
        p = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_only_where_the_size_is_a_guess(self):
        for source in ('type', 'estimate'):
            shut, offer = self.notes(source)
            self.assertIn('may not open in the game', shut)
            self.assertIn('estimate for this model', offer)
        for source in ('game', 'saves', 'garagedata', None):
            shut, offer = self.notes(source)
            self.assertEqual(shut, '')
            self.assertIn('The game gives this model a 2-slot trunk.', offer)

    def test_the_two_cars(self):
        self.assertEqual({G.TRUNK_FROM[G.J(n)] for n in ('mambagt', 'coquette2')}, {'type'})

    def test_shown_and_translated(self):
        self.assertIn('${shutNote}${estNote}', JS)
        text = JS[JS.index('This trunk may not open in the game'):]
        text = text[:text.index("'")]
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertIsNotNone(i18nlook.look(json.loads(f.read_text(encoding='utf-8')), text), f.name)


if __name__ == '__main__':
    unittest.main()
