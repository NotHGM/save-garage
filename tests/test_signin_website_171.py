"""Sign in to GarlicSaves: the page says that nothing but the code goes in on their website (1.71.0; drewwwwwskiii. on
Discord, new to it, got stuck on the website's own page, which asks for a profile and an Account ID)."""
import json
import re
import unittest
from pathlib import Path

from i18nlook import look

ROOT = Path(__file__).resolve().parent.parent
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
CODE = 'On their website you only enter the code. You don’t need to add a profile or an Account ID there.'
STEP = 'You don’t need to add a profile or an Account ID on their website.'


class TheWebsite(unittest.TestCase):
    def setUp(self):
        self.view = APP[APP.index('  function viewSignin() {'):APP.index('  const signoutNotes = ')]

    def test_beside_the_code(self):
        panel = self.view[self.view.index('data-signin-code'):self.view.index('return `\n      <section class="title-card st3-head">${chip}<h1>Sign in to')]
        self.assertIn(CODE, panel)
        self.assertLess(panel.index('data-signin-open'), panel.index(CODE))

    def test_in_the_steps_before(self):
        steps = re.search(r'<ol class="how">(.*?)</ol>', self.view, re.S)[1]
        self.assertIn(STEP, steps)

    def test_words(self):
        files = sorted((ROOT / 'ui' / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 17)
        for f in files:
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in (CODE, STEP):
                with self.subTest(f.name, text=t):
                    out = look(d, t)
                    self.assertTrue(out and out != t)
                    self.assertIn('Account ID', out)


if __name__ == '__main__':
    unittest.main()
