# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0: two places that said nothing. A garage only edited saves own (3bb3ec12, GitHub #881, mattia39casti: "the garage
is in Save Garage but not in the game") says so where its cars are, and a file button that is off because a task runs
says why when it is pressed (.owzyy on Discord)."""
import json
import pathlib
import shutil
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import garage
import nodescript

JS = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')


class EditedOnly(unittest.TestCase):
    def test_which_garages(self):
        mega = {'%08x' % pid for pid, p in garage.PROPERTIES.items() if p['layout'] == 'mega' and p['kind'] == 'garage'}
        self.assertEqual(mega - {'%08x' % x for x in garage.NOT_IN_GAME}, {'3bb3ec12'})
        self.assertEqual(garage.PROPERTIES[0x5f5294a6]['layout'], 'game')      # Cal's story gives it (#848)
        self.assertIn("const gaEditedOnly = p => p?.kind === 'garage' && p.layout === 'mega' && p.inGame !== false;", JS)

    def test_shown_with_the_cars(self):
        self.assertIn("gaEditedOnly(grp.head.prop) ? '<span class=\"ga3-wait ga-noingame\">Edited saves only</span>'", JS)
        self.assertIn("T('Added. When you save, it is in this garage:')} ${gaPropText(at.garage.prop)}", JS)      # 1.71.0
        self.assertIn('gaEditedOnly(grp.head.prop) ? ga3Problem(esc(T(GA_EDITED_ONLY)), esc(T(GA_NOT_IN_GAME_FIX))', JS)


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class FileButton(unittest.TestCase):
    def test_says_why(self):
        i = JS.index("if (e.target.closest?.('.file-btn')?.querySelector('input:disabled')")
        line = JS[i:JS.index('\n', i)]
        js = """const T = x => x, ERR = {busy: 'Another task is running.'}, said = [], toast = x => said.push(x);
        let on = true; const running = () => on;
        const label = off => ({closest: q => (q === '.file-btn' ? {querySelector: () => (off ? {} : null)} : null)});
        const press = e => { %s };
        press({target: label(true)}); press({target: label(false)}); press({target: {closest: () => null}}); press({target: {}});
        on = false; press({target: label(true)}); console.log(JSON.stringify(said));""" % line
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), ['Another task is running.'])


if __name__ == '__main__':
    unittest.main()
