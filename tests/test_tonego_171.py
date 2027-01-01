# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""ilijava (Discord, 1 Jan 2027): told to pick a lighter Skin tone in NPC swap, he found only "Keep Lucia's own skin".
The tones are in a folded box further down, so the parts under What to change lead to it."""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
SAY = 'Pick a lighter or darker skin tone'


class ToneButton(unittest.TestCase):
    def test_beside_the_own_skin_box_in_npc_swap_only(self):
        a = JS.index('${clOwnSkinHtml(who, list, pick, on)}')
        part = JS[a:a + 400]
        self.assertIn("S.tab === 'npcswap' ? `<div class=\"cl-tone-go\">", part)       # Character looks has no tone box
        self.assertIn('data-act="ns-tone-go" data-who="${who}"', part)                 # without a character nothing happens

    def test_opens_the_box_it_names(self):
        a = JS.index("if (a === 'ns-tone-go')")
        body = JS[a:JS.index("if (a === 'ns-wear-go')", a)]
        self.assertIn("$('#ns-tone-box')", body)
        self.assertIn('S.keep.nsToneFold = true', body)                               # stays open when the page is drawn again
        self.assertEqual(JS.count('id="ns-tone-box"'), 1)

    def test_in_every_language(self):
        self.assertIn(SAY, JS)
        for p in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            self.assertNotIn(json.loads(p.read_text(encoding='utf-8')).get(SAY), (None, '', SAY), p.stem)


if __name__ == '__main__':
    unittest.main()
