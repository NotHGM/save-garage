# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A step drawn again while a job runs keeps its job box as it is: the Send back step is drawn anew every 5 seconds while
GarlicSaves' limit counts down, and each time an open Show details closed (ui/app.js renderMain, keepJobs)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')

FAKE = r'''
const made = (name, job, html, extra = {}) => ({name, dataset: {job, ...(html ? {html} : {}), ...extra}, replaceWith(b) { page[page.indexOf(this)] = b; }});
let page = [], back = [];
const main = {querySelectorAll: () => [...page]};
const keepLogs = b => () => back.push(b.name);
'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class KeepJobs(unittest.TestCase):
    def run_js(self, body):
        code = JS[JS.index('  function keepJobs() {'):JS.index('  // GitHub #311 (1.57.0, Windows): while a job ran, scrolling')]
        r = nodescript.run(['node', '-e', FAKE + code + body + ';console.log(JSON.stringify([page.map(b => b.name), back]))'],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_same_box_goes_into_the_new_drawing(self):
        got = self.run_js("page = [made('old', 'upload restore', '<x>'), made('stall', undefined, '<y>', {stall: ''})]; const put = keepJobs();"
                          "page = [made('other', 'pair', ''), made('new', 'upload restore', ''), made('new stall', undefined, '', {stall: ''})]; put()")
        self.assertEqual(got, [['other', 'old', 'stall'], ['old', 'stall']])

    def test_an_empty_box_or_one_that_is_gone_is_left_alone(self):
        got = self.run_js("page = [made('empty', 'upload', ''), made('gone', 'restore', '<x>'), made('for one', 'redecrypt', '<x>', {jobFor: 'a'})]; const put = keepJobs();"
                          "page = [made('new', 'upload', ''), made('for another', 'redecrypt', '', {jobFor: 'b'})]; put()")
        self.assertEqual(got, [['new', 'for another'], []])

    def test_every_step_drawn_again_uses_it_and_stays_where_it_was(self):
        view = JS[JS.index('  function renderMain() {'):]
        before, put, scroll = view.index('const jobs = newView ? null : keepJobs()'), view.index('    jobs?.();'), view.index('else if (!newView && window.scrollY !== scroll) window.scrollTo(0, scroll);')
        self.assertLess(before, view.index('    main.innerHTML = '))
        self.assertLess(view.index('    main.innerHTML = '), put)
        self.assertLess(put, scroll)


if __name__ == '__main__':
    unittest.main()
