#!/usr/bin/env python3
"""1.71.0, the 3D Wardrobe for somebody who has never used it (the owner, 29 Dec 2026: "in the wardrobe editor like dari
said so its easy for people to understand"): the four steps from the editor to the game over what is worn, until Got it is
pressed, and again from the More menu; words on the bare icon buttons; one bright button (Put in my save), Done a quiet
one; on a phone the sheet opens with clothes in sight. Synthetic: reads the page's own files."""
import json
import pathlib
import re
import unittest

UI = pathlib.Path(__file__).resolve().parent.parent / 'ui'
WD = UI / 'wardrobe'
INDEX = (WD / 'index.js').read_text('utf-8')
STUDIO = (WD / 'studio.css').read_text('utf-8')


class Guide(unittest.TestCase):
    def steps(self):
        return INDEX[INDEX.index('function guideHtml('):INDEX.index('function drawGuide(')]

    def test_the_steps_in_order(self):
        g = self.steps()
        at = [g.index(x) for x in ('Pick clothes under Clothes.', 'Press Put in my save and choose', 'press Save edits', 'In the game, go to a wardrobe')]
        self.assertEqual(at, sorted(at))
        self.assertIn('${guideHtml(studio)}<div class="wdx-wearing"', INDEX)

    def test_got_it_and_back_from_more(self):
        self.assertIn("ctx.prefs.set('guide', 'off')", INDEX)
        self.assertIn("ctx.prefs.set('guide', 'on')", INDEX)
        self.assertIn("el.hidden = !!ctx.host.demo || ctx.prefs.get('guide', 'on') === 'off'", INDEX)
        more = INDEX[INDEX.index('id="wdx-more-p"'):INDEX.index('data-wdx-classic>')]
        self.assertIn('data-wdx-guide-on', more)

    def test_words_on_the_icons(self):
        v = (WD / 'viewer.js').read_text('utf-8')
        for label, word in (('Spin around', 'Spin around'), ('Idle animation', 'Animation'), ('Arms out, to check the fit', 'Arms out'), ('Reset view', 'Reset view')):
            self.assertRegex(v, r"ico\('\w+', '%s', [^\n]*?'%s'\)" % (re.escape(label), word))
        self.assertRegex((WD / 'viewer.css').read_text('utf-8'), r'@container wdx-stage \(min-width: \d+px\)')

    def test_one_bright_button(self):
        self.assertRegex(STUDIO, r'\.wds \.wds-done \{ background: var\(--sg-surface-2')
        self.assertIn('<button type="button" class="btn primary" data-wdx-write', INDEX)

    def test_the_write_sheet_names_pieces_as_wearing_does(self):
        self.assertIn("?.name || ctx.builder?.pieceName?.(id, who) || ''", INDEX)
        self.assertIn('asSaved, pieceName, target', (WD / 'builder.js').read_text('utf-8'))

    def test_translated(self):
        texts = re.findall(r'<li>([^<$]+)</li>', self.steps()) + re.findall(r"'((?:Close the Wardrobe, p|P)ress Save edits[^']+)'", self.steps()) \
            + ['How to wear an outfit in the game', 'Got it', 'How it works', 'Keep it in Save Garage or share it', 'Spin around', 'Animation', 'Arms out',
               'Closed. How it works is in the More menu.']
        self.assertEqual(len(texts), 13)
        files = sorted((UI / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 17)
        for f in files:
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if not d.get(t)], [], f.name)


if __name__ == '__main__':
    unittest.main()
