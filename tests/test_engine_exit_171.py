# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (wiljoshwian, Discord, 31 Dec 2026): "Its engine stopped while starting (exit code -1073741818)" said nothing
about what to do. The number is 0xC0000006: Windows couldn't read a file of the program from its drive."""
import re
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / 'desktop' / 'windows' / 'src' / 'SaveGarage.Desktop' / 'Engine.cs'


class ExitCodes(unittest.TestCase):
    def test_an_unreadable_drive_says_what_to_do(self):
        text = ENGINE.read_text('utf-8')
        self.assertEqual(-1073741818 & 0xFFFFFFFF, 0xC0000006)
        body = text[text.index('private EngineProblem ExitProblem()'):text.index('private void Launch()')]
        message, = re.findall(r'== 0xC0000006\)[^\n]*\n\s*message = "([^"]*)"', body)
        self.assertIn("the PC's own drive", message)
        self.assertNotRegex(message, '[–—]')


if __name__ == '__main__':
    unittest.main()
