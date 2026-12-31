"""Issue #124 (1.52.0): edits that re-download fine but don't show in the game. No defect was found in the Autosave's
size path or in Copy to other saves; what the page now says: close GTA VI before deleting the save and sending (a game
left open or in rest mode can save the old one over the edits), and, on the races, drones and shooting ranges lines, how
many of the line's record lists the game hasn't made yet (Save Garage only writes into pools the game made, so the
game's Activities screen can stay behind the counter). Static checks on ui/app.js and the 14 translations."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
TEXTS = ['Close GTA VI first.',
         'Close the game on the PS5 before you delete its save and send. A game left open or in rest mode still has the old save, and can save it again over your edits.',
         'This still counts on the checklist.',                          # 1.71.0 (mqdeepblue asked what "open them in the game" means)
         'It makes each one the first time you play that race, drone trial or shooting range.',
         'To see your medals there too, start each of them once in the game, save, download the save again and press Apply again.']


class Guidance(unittest.TestCase):
    def test_send_musts_say_close_the_game(self):
        musts = JS[JS.index('const sendMusts'):JS.index('function loadGuide')]
        self.assertIn('<strong>Close GTA VI first.</strong>', musts)
        self.assertIn(TEXTS[1], musts)

    def test_records_note_on_activity_lines(self):
        row = JS[JS.index('function lineRow'):JS.index('const itemsChip')]
        self.assertIn("r.present === false", row)
        self.assertIn('${act}${notYet}', row)
        for t in TEXTS[2:]:
            self.assertIn(t, row)

    def test_translated(self):
        self.assertEqual(len(LANGS), 17)
        for code, d in LANGS.items():
            for t in TEXTS + ['Score lists the game hasn’t made yet: {0} of {1}.']:
                self.assertTrue(d.get(t), (code, t))
                self.assertNotIn('—', d[t])


if __name__ == '__main__':
    unittest.main()
