# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0: the app walked through as a console player who has never edited a save. What stopped that player, and what is
checked here: the bar counted what was saved already as not saved, a ticked outfit was only "selected" and Save left it
out, a greyed choice said nothing, a save opened from a file showed four steps it never went through, and the first
things a player wants (dress a character, strong characters, more guns, stuck in a mission) had no way in of their own."""
import json
import pathlib
import re
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
CSS = (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8')
NODE = shutil.which('node')


def cut(start, end, src=APP):
    a = src.index(start)
    return src[a:src.index(end, a + len(start))]


def run(script):
    r = nodescript.run([NODE, '-e', script], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipUnless(NODE, 'Node.js is not installed')
class OnlyWhatIsNew(unittest.TestCase):
    """After Save edits the bar counts only what the next Save edits would change."""

    def counts(self, applied, draft):
        code = cut('  const stable = v =>', '  const worldKey = ') + cut('  const baseSeen = new WeakMap();', '  // ---- unsaved edits kept across a restart')
        return run("""
const DRAFT_PARTS = ['money', 'ammo', 'stats', 'items'];
const empty = () => ({money: {}, ammo: {}, stats: {}, items: {}});
const S = {drafts: {}, garage: {}};
const seedDraft = s => { S.drafts[s.file] = Object.assign(empty(), JSON.parse(JSON.stringify(s.applied || {}))); };
const draftOf = f => S.drafts[f] || (S.drafts[f] = empty());
const editCount = d => DRAFT_PARTS.reduce((n, k) => n + Object.keys(d[k] || {}).length, 0);
const dirty = s => stable(draftOf(s.file)) !== stable(Object.assign(empty(), s.applied || {}));
""" + code + "\nconst s = {file: 'f', applied: " + json.dumps(applied) + "};\nS.drafts.f = Object.assign(empty(), " + json.dumps(draft) + """);
const n = newCount(s);
console.log(JSON.stringify({n, bank: savedValue(s, 'money', '0:1', 5), draft: Object.keys(S.drafts.f.ammo).length}));
""")

    SAVED = {'ammo': {f'a{i}': {'newValue': 300} for i in range(6)}}

    def test_one_more_after_six_saved(self):
        r = self.counts(self.SAVED, {**self.SAVED, 'money': {'0:1': {'newValue': 100}}})
        self.assertEqual(r, {'n': 1, 'bank': 5, 'draft': 6})             # it said 7 changes not saved yet

    def test_a_saved_one_changed_and_one_taken_back(self):
        ammo = {k: dict(v) for k, v in self.SAVED['ammo'].items()}
        ammo['a0'] = {'newValue': 12}
        del ammo['a1']
        self.assertEqual(self.counts(self.SAVED, {'ammo': ammo})['n'], 2)

    def test_nothing_saved_before(self):
        self.assertEqual(self.counts(None, {'ammo': {'x': {'newValue': 1}, 'y': {'newValue': 2}}})['n'], 2)

    def test_all_saved_is_the_whole(self):
        self.assertEqual(self.counts(self.SAVED, self.SAVED)['n'], 6)    # "Edits saved: 6 changes."

    def test_the_value_in_the_save_is_the_saved_one(self):
        self.assertEqual(self.counts({'money': {'0:1': {'newValue': 777}}}, {})['bank'], 777)

    def test_where_it_is_used(self):
        self.assertIn('fresh = isDirty ? newCount(s) : n', APP)
        self.assertIn('try { count = newCount(s); } catch { count = editCount(d, s.file); }', APP)      # the banner after a restart too; never a reason to keep nothing
        self.assertIn('reviewLines(s).map(', APP)


class TickAdds(unittest.TestCase):
    """Saved outfits: a tick adds the outfit; there is no second button to find."""

    def test_no_second_step(self):
        for gone in ('of-these', 'ofSelected(', 'ofSetSel(', 'Add selected outfits to free slots', 'Selected. Add it with the button above.'):
            self.assertNotIn(gone, APP)

    def test_only_the_ticked_one_and_only_with_room(self):
        f = cut('  function onOutfitBox(el) {', '  // one occupied slot')
        self.assertIn('cur.add(id);', f)
        self.assertIn('if (!ofLeft(s.file, who)) {', f)
        self.assertNotIn('ofOpen(', f)                                   # never others (1.51.0, THATDONFC)
        self.assertIn('id="of-count" role="status"', APP)


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Steps(unittest.TestCase):
    def steps(self, st, view, pc=False, demo=False):
        code = cut("  const STEPS = [['connect', 'Connect']", '  // the masthead') + cut('  const FILE_STEPS = ', '  // a step’s chip' if '  // a step’s chip' in APP else "  // a step's chip")
        return run('const pc = ' + json.dumps(pc) + '; const window = {SG_DEMO: ' + json.dumps(demo) + '}; const xboxUI = () => false, pcPage = () => pc; const flowView = () => ' + json.dumps(view) + ';\n' + code
                   + '\nconsole.log(JSON.stringify(stepsOf(' + json.dumps(st) + ').map(x => x[1])));')

    def test_a_file_has_three(self):
        self.assertEqual(self.steps({'localEdit': True, 'garlic': {}}, 'edit'), ['Open a save', 'Edit', 'Send back'])

    def test_the_demo_shows_them_all(self):
        self.assertEqual(self.steps({'localEdit': True, 'garlic': {}}, 'edit', demo=True), ['Connect', 'Sign in', 'Pair', 'Download', 'Edit', 'Send back'])

    def test_a_ps5_save_keeps_its_own(self):
        self.assertEqual(len(self.steps({'garlic': {}}, 'edit')), 6)
        self.assertEqual(len(self.steps({}, 'edit')), 5)
        self.assertEqual(len(self.steps({'localEdit': True, 'garlic': {}}, 'pair')), 6)      # pairing from a file: where it is

    def test_the_pc_page_has_three(self):
        self.assertEqual(self.steps({'garlic': {}}, 'connect', pc=True), ['Open a save', 'Edit', 'Send back'])


class AskOnThePlace(unittest.TestCase):
    """A greyed choice asks once, turns the untested options on and does what was pressed."""

    def test_the_zones(self):
        for zone in ('class="wd-barber" data-exp-ask', 'class="wd-eyes" data-exp-ask', 'cl-stage" data-exp-ask',
                     'class="ns-cards" data-exp-ask', 'class="group bs-sec" data-exp-ask', "' data-exp-ask'}>${h.owned === h.worn"):
            self.assertIn(zone, APP)

    def test_it_asks_first_and_presses_again(self):
        f = cut("    const zone = wdExp() ? null : e.target.closest?.('[data-exp-ask]');", '  function wdExpPanel() {')
        self.assertLess(f.index('confirm(T(WD_EXP_ASK))'), f.index('wdExpTurnOn();'))
        self.assertLess(f.index('wdExpTurnOn();'), f.index('again.click();'))
        self.assertIn('[data-exp-ask] :disabled { pointer-events: none; }', CSS)


class WaysIn(unittest.TestCase):
    def test_dress_in_3d_is_the_first_thing(self):
        self.assertIn("'Dress Jason in 3D' : 'Dress Lucia in 3D'", APP)
        self.assertRegex(APP, r'const wdStart = who => `[^`]*Open the Wardrobe|wdStart = who =>')

    def test_max_both(self):
        self.assertIn('data-act="world-fill" data-what="both">Max both characters</button>', APP)
        f = cut("      if (b.dataset.what === 'both') {", "      const s = slotOf(S.slot), w = S.world[s.file]")
        self.assertIn("for (const k of ['lucia', 'jason'])", f)
        self.assertIn('[data-what="everything"]', f)                     # each one's own button, nothing of its own

    def test_guns_missions_and_stats_lead_on(self):
        for act, go in (('mg3-more-guns', "{tab: 'ammo', find: 'Add guns'}"), ('ms-stuck', "{tab: 'completion', find: 'Story fixes'}"),
                        ('stats-strong', "{tab: 'world', find: ''}")):
            self.assertIn(f'data-act="{act}"', APP)
            self.assertIn(f"if (a === '{act}') {{ findGo({go}); return; }}", APP)

    def test_stuck_in_a_mission_is_the_first_problem(self):
        f = cut('  const FIXES = [', ']];')
        self.assertTrue(f.split('\n')[1].strip().startswith("['I’m stuck in a mission, or one won’t start'"))

    def test_a_car_just_added_can_be_painted(self):
        self.assertIn("{act: 'added-look', label: T('Change its colour')}", APP)
        self.assertIn("if (a === 'added-look')", APP)
        self.assertIn("id.startsWith('v:') ? 'Colour and parts' : 'Try colours'", APP)
        self.assertNotIn('.ga-card-foot > .ge-open .btn-lbl { position: absolute', CSS)      # the words show

    def test_after_saving_it_says_where_the_save_is(self):
        self.assertIn('Not in your game yet. Press Send to PS5, or export the file.', APP)
        self.assertIn('Not in your game yet. Send them to the PS5, or edit another save first.', APP)


@unittest.skipUnless(NODE, 'Node.js is not installed')
class EverydayWords(unittest.TestCase):
    """Find a feature, with the words a player types."""

    def first(self, *queries):
        code = cut("  const W_EDIT = ", "  const fold = t =>") if '  const W_EDIT = ' in APP else ''
        code += cut('  const fold = t =>', '  let findDlg = null')
        return run("const T = x => x, HELP = [];\n" + code + "\nconsole.log(JSON.stringify(" + json.dumps(queries) + ".map(q => findResults(q).slice(0, 6).map(e => e.t))));")

    def test_words(self):
        want = {'money': 'Money', 'lots of money': 'Money', 'car': 'Add a car', 'fast car': 'Add a car', 'strong': 'Max both characters',
                'strength': 'Max both characters', 'stamina': 'Max both characters', 'all guns': 'Add guns', 'undo': 'Take your changes back',
                'pants': 'Clothes and outfits', 'shirt': 'Clothes and outfits', 'hat': 'Clothes and outfits', 'wanted': 'Stats',
                'stuck': 'I’m stuck in a mission, or one won’t start'}
        try:
            got = self.first(*want)
        except (AssertionError, ValueError) as e:
            self.fail(str(e)[-900:])
        for (q, t), r in zip(want.items(), got):
            if q in ('car', 'stuck', 'undo'):
                continue                                                 # among many: found, not first
            self.assertIn(t, r, q)


class WholeWords(unittest.TestCase):
    def test_a_word_inside_another_one_comes_last(self):
        """ "hat" found "What can go wrong with Teleport" first, and "pants" nothing at all."""
        got = EverydayWords('first').first('hat', 'pants', 'save')
        self.assertEqual(got[0][0], 'Clothes and outfits')
        self.assertEqual(got[1][0], 'Clothes and outfits')
        self.assertFalse(got[2][0].startswith('Save Garage'))


class RangeRewards(unittest.TestCase):
    """dragonetta on Discord, 29 Dec 2026: gold on every shooting range, and the reward guns still locked in the shop."""

    def test_the_medals_line_says_it_and_offers_the_rewards(self):
        note = cut('  function rrNote(s) {', '\n  }\n')
        self.assertIn('if (!rr || rr.problem || !rr.missing || !rrGoldAfter(s.file)) return', note)     # as soon as they are picked
        self.assertIn('The medals alone don’t unlock the reward guns, finishes and tattoos in the shops.', note)
        self.assertIn('data-act="rr-ask"', note)
        act = cut("    if (a === 'rr-ask') {", '\n    }\n')
        self.assertLess(act.index('confirm('), act.index("d.rangeRewards" if "d.rangeRewards" in act else 'rangeRewards = '))
        self.assertIn('compExpSet(S.slot, true);', act)


class Words(unittest.TestCase):
    def test_the_3d_wardrobe_names_its_own_tabs(self):
        index = (ROOT / 'ui' / 'wardrobe' / 'index.js').read_text('utf-8')
        for old in ('Pick clothes in Browse', 'Writing needs the', 'Nothing to write yet', 'outfit slot the editor can write to'):
            self.assertNotIn(old, index)

    def test_the_studio_bar_has_the_saves_name(self):
        self.assertIn('<p class="wds-save">${slotName(s)}</p>', APP)          # it said sdimg_SAVEDATASARC0002

    def test_no_dashes_and_no_jargon_in_the_new_lines(self):
        for s in ('Add only one here at a time.', 'Tick the outfits you want. Each one goes into', 'Want strong characters?',
                  'Change the cars you have, add new ones'):
            i = APP.index(s)
            self.assertFalse(re.search('[\u2013\u2014]', APP[i:i + 260]), s)


@unittest.skipUnless(NODE, 'Node.js is not installed')
class TheSlotTheGameHides(unittest.TestCase):
    """manfredomoosbach asked how to fix "Hidden in the game": he was making an outfit in the slot the game never lists."""

    def note(self, sel, free):
        return run("""
const esc = String, sign = () => '', T = String;
const oeFree = (f, w, c, sl) => sl.listed !== false && """ + json.dumps(free) + """.includes(sl.slot);
""" + cut('  const wd3Problem = (', '  // Lucia or Jason, as two big toggles') + cut('  function w3eHiddenSlot(', '  // Choose an outfit slot: "Wearing now"') + """
const c = {slots: [{slot: 'a'}, {slot: 'x', listed: false}, {slot: 'u', unknown: true}, {slot: 'b'}]};
console.log(JSON.stringify(w3eHiddenSlot({file: 'f'}, 'jason', c, """ + json.dumps(sel) + """)));
""")

    def test_it_says_why_and_leads_to_a_free_slot(self):
        t = self.note('x', ['x', 'u', 'b'])
        self.assertIn('The game never shows this outfit slot', t)
        self.assertIn('data-act="oe-pick" data-slot="b"', t)
        self.assertIn('Go to Outfit 4', t)                               # numbered as the cards are

    def test_no_button_without_a_free_slot(self):
        t = self.note('x', [])
        self.assertIn('Make your outfit in another slot.', t)
        self.assertNotIn('<button', t)

    def test_other_slots_say_nothing(self):
        for sel in ('a', 'b', 'current'):
            self.assertEqual(self.note(sel, ['b']), '')

    def test_the_picker_shows_it(self):
        self.assertIn('${w3eHiddenSlot(s, who, c, sel)}', cut('  function w3eSlots(', '  // the 3D character, camera chips'))


if __name__ == '__main__':
    unittest.main()
