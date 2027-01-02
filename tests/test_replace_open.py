"""Garage: a Replace left open (Replace pressed, then another tab, with neither Add nor Cancel). Its button goes back to the
list of cars and keeps the choice, and picking a free spot ends it, so the next car goes where the player said (ui/app.js)."""
import unittest
from pathlib import Path

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')


def action(name):
    i = JS.index("      if (a === '%s') {" % name)
    return JS[i:JS.index('\n      }\n', i)]


class ReplaceOpen(unittest.TestCase):
    def test_the_button_goes_on_and_only_cancel_ends_it(self):
        code = action('ga-replace')
        self.assertNotIn('S.ga.replaceFor = null', code)
        self.assertLess(code.index('if (!on) {'), code.index("S.ga.sub = 'add';"))
        self.assertIn('S.ga.replaceFor = null', action('ga-repl-cancel'))

    def test_a_free_spot_picked_ends_it(self):
        self.assertIn("if (!on) { S.ga.sub = 'add'; S.ga.replaceFor = null; }", action('ga-here'))


if __name__ == '__main__':
    unittest.main()
