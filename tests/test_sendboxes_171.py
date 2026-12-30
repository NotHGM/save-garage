# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (the walk through the app as a first-time player, 29 Dec 2026): five notice boxes stood before the Send button, two
of them red. Only "Don't delete the save on your PS5" is red now, and "Your save is ready to send" is a line without a box."""
import pathlib
import re
import unittest

UI = pathlib.Path(__file__).resolve().parents[1] / 'ui'
JS = (UI / 'app.js').read_text(encoding='utf-8')
CSS = (UI / 'redesign' / 'send.css').read_text(encoding='utf-8')


class Boxes(unittest.TestCase):
    def test_one_red_box(self):
        self.assertIn('<div class="callout warn send-musts${', JS)
        self.assertIn('<div class="callout danger send-safe" role="note" data-send-safe>', JS)

    def test_ready_is_a_line(self):
        rule = re.search(r'\.st3-body \.callout\.send-prep\.ready \{([^}]*)\}', CSS).group(1)
        self.assertIn('border-color: transparent', rule)
        self.assertIn('--tint: transparent', rule)


if __name__ == '__main__':
    unittest.main()
