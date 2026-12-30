# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The app for somebody who uses it for the first time (1.71.0; the owner: "play around with the app yourself as a normal
user who hasnt done this before so it can be easier for people"): what stopped or misled such a walk through every page."""
import json
import re
import unittest
from pathlib import Path

import i18nlook
import nodescript

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}


def cut(start, end, js=APP):
    i = js.index(start)
    return js[i:js.index(end, i)]


class FirstTime(unittest.TestCase):
    def test_saved_edits_are_not_asked_for_again(self):
        """After Save edits a page still said "Save edits to apply it." """
        self.assertRegex(APP, r"applied && S\.drafts\[s\.file\] && !dirty\(s\) \? html\.replace\([^)]*\)\\\.[^']*'Already saved\.'\)")

    def test_a_press_in_the_studio_asks_instead_of_doing_nothing(self):
        """With Experimental off, new parts refused every press; now the first press asks once."""
        self.assertGreater(APP.count('mmXAsk()'), 6)
        self.assertIn('expAsk: ', APP)

    def test_the_studios_own_things_are_found_by_its_search(self):
        own = cut('  const ST_OWN = ', '];')
        for w in ('Bulletproof', 'tint'):
            self.assertIn(w.lower(), own.lower())
        self.assertIn('stOwnFound(ST.gq)', APP)

    def test_the_studio_search_takes_words_one_by_one(self):
        """taketheslipbro on Discord (30 Dec 2026): 32 inch wheels, and "I don't see radius"."""
        a = APP.index('  const ST_OWN = ')
        js = APP[a:APP.index('  function stSearch(', a)]
        src = '''const T = x => x, pmNorm = t => String(t || '').toLowerCase().replace(/[_-]+/g, ' ').replace(/\\s+/g, ' ').trim();
''' + js + '''
console.log(JSON.stringify(['radius', '32 inch wheels', 'bigger wheels', '32"', 'bulletproof', 'winch', '32'].map(q => stOwnFound(q).map(x => x[0]))));'''
        out = nodescript.run(['node', '-e', src], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [['Wheels'], ['Wheels'], ['Wheels'], [], ['Make Bulletproof'], [], []])

    def test_long_pages_have_ways_to_their_parts(self):
        self.assertIn('data-act="bb-jump"', APP)
        self.assertIn('Fix my mission', APP)

    def test_guns_can_be_shown_where_they_are_missed(self):
        self.assertIn('Show the guns you can add', APP)

    def test_what_the_trophies_risk_is_said_before_the_press(self):
        self.assertIn('cp3-trwarn', APP)

    def test_the_old_look_has_an_answer(self):
        """The most asked question of all after a look or hair edit (Discord)."""
        self.assertGreaterEqual(APP.count('I still see my old look or old hair in the game'), 2)

    def test_every_new_text_in_every_language(self):
        for t in ('Already saved.', 'Fix my mission', 'Fix a mission that is stuck.', 'Show the guns you can add', 'Why is a download needed?', 'Send your save to your PS5',
                  'The file is in your Downloads folder.', 'I still see my old look or old hair in the game', 'In this studio', 'Prize money and rewards aren’t given.', 'In short'):
            self.assertIn(t, APP)
            for code, d in LANGS.items():
                v = i18nlook.look(d, t)
                self.assertTrue(v, (code, t))
                self.assertNotRegex(v, '[\u2013\u2014]', (code, t))


if __name__ == '__main__':
    unittest.main()
