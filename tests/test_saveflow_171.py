"""1.71.0 (the owner: "make the process of sending saves or using manual saves easier to understand since people find it
confusing"): a download opens the manual save made last instead of the Autosave the game writes over, the choice is a
question with Recommended on it, a save file has its own way onto the PS5, and How do saves work? answers what players
ask."""
import json
import pathlib
import re
import shutil
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))

import app
import i18nlook
import nodescript
import savetimes

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
AUTO = 'sdimg_sce_sdmemory'
M = lambda n: 'sdimg_SAVEDATASARC%04d' % n


def between(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i)]


class Order(unittest.TestCase):
    def first(self, times):
        return app.page_order(list(times), times)[0]

    def test_the_manual_save_made_last(self):
        t = {M(0): '2026-12-29T10:00:00Z', M(4): '2026-12-20T10:00:00Z', AUTO: '2026-12-29T11:30:00Z'}
        self.assertEqual(app.page_order(list(t), t), [M(0), M(4), AUTO])            # an hour and a half: still the manual one

    def test_the_autosave_when_the_progress_is_only_there(self):
        t = {M(0): '2026-12-28T10:00:00Z', AUTO: '2026-12-29T11:30:00Z'}
        self.assertEqual(self.first(t), AUTO)
        self.assertEqual(self.first({AUTO: '2026-12-29T11:30:00Z'}), AUTO)          # the only one

    def test_the_xbox_autosave_is_one_too(self):
        t = {M(3): '2026-12-29T10:00:00+00:00', M(15): '2026-12-29T11:00:00+00:00', M(1): '2026-12-28T10:00:00+00:00'}
        self.assertEqual(app.page_order(list(t), t), [M(3), M(1), M(15)])

    def test_without_times_it_stays_as_it_was(self):
        self.assertEqual(app.page_order([M(1), AUTO, M(4)]), [AUTO, M(4), M(1)])
        self.assertEqual(self.first({M(1): None, AUTO: '2026-12-29T11:30:00Z'}), AUTO)
        self.assertEqual(self.first({M(1): '2026-12-29T11:30:00Z', AUTO: None}), M(1))
        self.assertEqual(self.first({M(1): 'yesterday', M(2): '2026-12-29T11:30:00Z', AUTO: None}), M(2))
        self.assertIsNone(savetimes.seconds('2026-02-30T00:00:00Z'))

    def test_the_download_decrypts_that_one(self):
        slots = [{'file': f, 'savedAt': t, 'decrypt': 'waiting'} for f, t in
                 ((AUTO, '2026-12-29T11:00:00Z'), (M(2), '2026-12-29T10:30:00Z'), (M(7), '2026-12-01T10:00:00Z'))]
        self.assertEqual(app.prefetch_choice(slots), M(2))


class Page(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_the_page_opens_the_save_the_engine_names(self):
        script = """const S = {};
%s
%s
const slots = [{file: 'sdimg_SAVEDATASARC0001'}, {file: 'sdimg_SAVEDATASARC0004', decrypt: 'waiting'}, {file: 'sdimg_sce_sdmemory'}];
const o = (first, list = slots) => firstOpen(openOrder({slots: list, openFirst: first})).file;
console.log(JSON.stringify([o('sdimg_SAVEDATASARC0001'), o(undefined), o('sdimg_SAVEDATASARC0004'),
  o('sdimg_SAVEDATASARC0004', slots.map(x => ({...x, decrypt: x.decrypt && 'queued'})))]));""" % (
            between('  const firstOpen = ', '\n'), between('  function sortedSlots(st) {', "  // 1.60.0: the open save's own facts"))
        out = json.loads(nodescript.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)
        # a save that would have to be decrypted first gives way to one that is open already
        self.assertEqual(out, ['sdimg_SAVEDATASARC0001', AUTO, AUTO, 'sdimg_SAVEDATASARC0004'])
        self.assertEqual(JS.count('firstOpen(openOrder(st))'), 2)

    def test_the_choice_is_a_question(self):
        view = between('  function viewEdit() {', '  function taskHub(')
        self.assertIn('Which save do you want to change?', view)
        self.assertIn("choose && x.file === st.openFirst && !isAuto(x) ? '<span class=\"slot-tag is-best\">Recommended</span>'", view)
        self.assertIn('Your newest progress is only in the Autosave.', view)
        self.assertNotIn('Your progress is in your manual saves', JS)

    def test_a_file_has_its_own_way_to_the_ps5(self):
        for view in (between('  function viewPSConnect()', 'const CAPS = ['), between('  function viewDownload() {', '  function overallOf(')):
            self.assertIn('${sendFileButton()}', view)
        b = between('  const sendFileButton = ', '\n')
        self.assertIn('data-send-open', b)
        self.assertIn('!returnFile', b)
        note = between('  const returnNote = () =>', '\n\n')
        self.assertLess(note.index('Copy the saves from your PS5'), note.index('Choose which save your file replaces'))
        self.assertLess(note.index('Choose which save your file replaces'), note.index('Send it to the PS5'))

    def test_with_a_file_on_its_way_the_step_is_only_that(self):
        view = between('  function viewEdit() {', '  function taskHub(')
        only = view.index("if (returnFile && !st.localEdit && home) return")
        self.assertLess(only, view.index('taskHub(s)'))
        block = view[only:view.index('// 1.56.0: a save not decrypted yet', only)]
        self.assertIn('${returnPanel(s)}', block)
        self.assertNotIn('pickHead', block)
        self.assertIn('manualFirst(slots).map', between('  function returnPanel(s) {', '  // 1.60.1 (pcport-160'))

    def test_the_answers_are_on_every_step_with_saves(self):
        for a, b in (('  function viewDownload() {', '  function overallOf('), ('  function viewEdit() {', '  function taskHub('), ('  function viewSend() {', 'const stallSlot')):
            self.assertIn('howSaves()', between(a, b), a)
        self.assertEqual(between('  function viewSend() {', 'const stallSlot').count('howSaves()'), 2)      # before, and when it is done
        self.assertIn("['how-saves', 'How do saves work?', () => savesQA()]", JS)
        self.assertIn('All your other saves go back to the PS5 unchanged.', between('  function viewSend() {', 'const stallSlot'))

    def test_the_cloud_check_is_folded_until_it_has_something(self):
        draw = between('function cloudDraw()', 'const freshSwitch')
        need = between("const needed = ", '    const head = ')
        got = nodescript.run(['node', '-e', """
const src = require('fs').readFileSync(0, 'utf8');
const f = new Function('C', 'r', 'st', src + '; return needed;');
const none = {job: null, freshRevision: {on: false}};
console.log(JSON.stringify([f({}, null, none), f({}, {flagged: 0}, none), f({}, {flagged: 2}, none), f({error: 'internal'}, null, none),
  f({}, {flagged: 0}, {job: {kind: 'repack', status: 'done'}}), f({}, {flagged: 0}, {freshRevision: {on: true}})]));"""],
                             input=need, capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(got.stdout), [False, False, True, True, True, True])
        self.assertIn('<details class="other-save adv cloud-check"', draw)
        self.assertIn('Check my saves for cloud problems</summary>', draw)

    def test_every_language(self):
        qa = re.findall(r"\['([^']+)', '([^']+)'\]", between('  const SAVES_QA = [', '  const savesQA'))
        self.assertEqual(len(qa), 7)
        texts = [t for x in qa for t in x] + ['Which save should your file replace?', 'How do saves work?', 'Recommended', 'Put a save file on my PS5', 'Pick the manual save you played last.',
                 'Your newest progress is only in the Autosave.', 'Want to change more later?', 'More about backups and waiting', 'Copy the saves from your PS5']
        for lang, d in LANGS.items():
            for t in texts:
                parts = [t] if i18nlook.look(d, t) else re.split(r'(?<=[.?]) ', t)      # the page does the same
                for x in parts:
                    self.assertNotIn(i18nlook.look(d, x), (None, x), (lang, x))
                    self.assertNotRegex(i18nlook.look(d, x), '[\u2013\u2014]')


if __name__ == '__main__':
    unittest.main()
