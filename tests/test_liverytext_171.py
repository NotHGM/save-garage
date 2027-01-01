"""The note beside a livery the game writes on by itself (#1029): in the studio's list, the Wraps window and the car's
sheet, in every language."""
import json
import pathlib
import unittest

import i18nlook

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui/app.js').read_text('utf-8')


class GameText(unittest.TestCase):
    def test_the_three_places_say_it(self):
        self.assertIn("const WR_GAME_TEXT = new Set(['f4d6b6b1']);", APP)
        self.assertIn('WR_GAME_TEXT.has(w) ? `<p class="note wr-gametext">', APP)                # the Wraps window
        self.assertIn('WR_GAME_TEXT.has(cur) ? `<p class="st-note is-open">', APP)                # the studio's list
        self.assertIn('words.some(w => WR_GAME_TEXT.has(w)) ? WR_GAME_TEXT_NOTE : paintNote', APP)   # the car's sheet

    def test_it_is_a_livery_of_the_taxi(self):
        cars = json.loads((ROOT / 'ui/studio/studio-cars.json').read_text('utf-8'))['cars']
        self.assertEqual([m for m, c in cars.items() for w in c['o'].values() if 'f4d6b6b1' in w], ['33f2dea5'])

    def test_in_every_language(self):
        text = APP.split("const WR_GAME_TEXT_NOTE = '", 1)[1].split("';", 1)[0]
        for p in sorted((ROOT / 'ui/i18n').glob('*.json')):
            d = json.loads(p.read_text('utf-8'))
            got = i18nlook.look(d, text)
            self.assertTrue(got and got != text and 'black box' not in got, p.stem)


if __name__ == '__main__':
    unittest.main()
