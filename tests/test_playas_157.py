"""Play as another character on the Edit step's main view (ui/app.js paCard and its sheet, 1.57.0 playas): the card is
in the task hub without the new Wardrobe's preview switch and names the looks confirmed by working saves (Mandy, Vicki,
Sexyy Red, Valentina); the sheet stages a look through Character looks' own handler (onCharLooks), with or without her
clothes, behind the Experimental gate, says how to see it in the game, and puts Lucia back; the edit lists say "Lucia
will look like Mandy"; Find a feature, the Experimental options list and Help lead to it; every word is in all 13
languages. On test_charlooks_157's small synthetic save (nothing here comes from a real save)."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import json
import os
import re
import shutil
import tempfile
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import test_charlooks_157 as CL
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
LANGS = ('ar', 'de', 'es', 'fr', 'it', 'ja', 'ko', 'nl', 'pl', 'pt-BR', 'ru', 'tr', 'zh-CN')

PAGE_JS = r"""
const fs = require('node:fs'), vm = require('node:vm');
const js = fs.readFileSync(process.argv[1], 'utf8');
const R = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const src = js.slice(js.indexOf('  // ---- Character looks'), js.indexOf('  // ---- Experimental options'));
const store = {}, calls = [];
const ctx = {
  S: {items: {}, wd: {}, slot: 'f', tab: 'overview'}, esc: v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c])),
  ic: n => `<i:${n}>`, T: s => s, nf: new Intl.NumberFormat('en-US'), riskTag: r => `<risk:${r}>`, expMark: () => '<exp>', sign: k => `<sign:${k}>`, EXP: false,
  WD_EXP: 'sg-wardrobe-experimental', WD_EXP_GO: 'Turn on Experimental options', wd3Fold: (k, s, b) => `<fold ${s}>${b}</fold>`, wd3Problem: x => `<problem ${x.title}>`,
  ERR: {}, D: {}, draftOf: f => ctx.D, mdFreeSlot: () => '9dc7a0b3', ofLeft: () => 3, slotOf: () => ({file: 'f'}), toast: m => { ctx.last = m; },
  wdRender() { calls.push('wdRender'); }, $: () => null, $$: () => [], CSS: {escape: s => s}, localStorage: {getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; }},
  loading: t => `<loading ${t}>`, MC_BADGE: '', whoName: w => (w === 'jason' ? 'Jason' : 'Lucia'),
  nw3GoTo: (p, w) => calls.push('goTo:' + p + ':' + w), findGo: g => calls.push('findGo:' + JSON.stringify(g)), viewFor: () => 'edit', S_state: null,
  document: {activeElement: null, body: {}}, main: {querySelector: () => null}, JSON, Object, Array, Number, String, console, Promise,
};
ctx.wdExp = () => ctx.EXP;
vm.runInNewContext(src + '\nthis.api = {paCard, paBody, onPlayAs, onPlayAsInput, onCharLooks, clSent, clReview, clEdit, clKept, PA, PA_LOOKS};', ctx);
const A = ctx.api, out = {};
// the PA state the sheet would have open, without a DOM: paDraw draws nothing (no dialog), so paBody is read directly
A.PA.file = 'f';
(async () => {
  out.cardStatic = A.paCard({file: 'f'});                                  // before the save's looks are read
  ctx.S.items.f = {charLooks: R};
  out.card = A.paCard({file: 'f'});
  out.sheetOff = A.paBody();
  await A.onPlayAs('pa-use', {dataset: {}});                               // nothing picked: nothing staged
  out.stagedNone = JSON.stringify(ctx.D.charLooks || null);
  A.onPlayAsInput({dataset: {paWho: ''}, value: 'vicki'});
  await A.onPlayAs('pa-use', {dataset: {}});                               // Experimental options off: the gate holds
  out.gated = JSON.stringify(ctx.D.charLooks || null);
  A.onPlayAsInput({dataset: {paExp: ''}, checked: true});                  // the sheet's own switch
  out.expStored = store['sg-wardrobe-experimental'];
  ctx.EXP = true;
  out.sheetOn = A.paBody();
  await A.onPlayAs('pa-use', {dataset: {}});
  out.staged = ctx.D.charLooks;
  out.kept = !!A.clKept('f', 'lucia');
  out.toast = ctx.last;
  out.sheetPicked = A.paBody();
  out.cardPicked = A.paCard({file: 'f'});
  out.review = A.clReview(ctx.D.charLooks, 'f');
  A.onPlayAsInput({dataset: {paClothes: ''}, checked: false});             // without her clothes: picked again
  out.noClothes = ctx.D.charLooks;
  await A.onPlayAs('pa-unpick', {dataset: {}});
  out.unpicked = JSON.stringify(ctx.D.charLooks || null);
  R.characters.lucia.now = 'mandy';                                       // a save that has Mandy's look already
  out.sheetMandy = A.paBody();
  await A.onPlayAs('pa-back', {dataset: {}});                             // a kept copy of her own look: put back exactly
  out.back = ctx.D.charLooks;
  ctx.localStorage.setItem('sg-charlooks-own', '{}');
  ctx.D = {};
  await A.onPlayAs('pa-back', {dataset: {}});                             // no copy: the look the game gives her
  out.backOwn = ctx.D.charLooks;
  out.sheetBack = A.paBody();
  await A.onPlayAs('pa-go', {dataset: {place: 'modelswap'}});
  out.sent = [A.clSent({feature: 'charlooks', character: 'lucia', label: 'Mandy look (Lucia)', look: 'mandy', parts: ['face', 'hair', 'body', 'outfit']}),
              A.clSent({feature: 'charlooks', character: 'lucia', label: 'Own look put back (Lucia)', look: 'restore', parts: []}),
              A.clSent({kind: 'bank', label: 'Bank account'})];
  out.calls = calls;
  out.looks = A.PA_LOOKS;
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def run_page():
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'read.json')
        with open(f, 'w') as fh:
            json.dump(L.read(CL.save()), fh)
        proc = nodescript.run(['node', '-e', PAGE_JS, str(ROOT / 'ui' / 'app.js'), f], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Sheet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run_page()

    def test_card(self):
        """The card names the confirmed looks before and after the save's looks are read, and opens the sheet."""
        for html in (self.r['cardStatic'], self.r['card']):
            names = re.findall(r'class="pa-face-n" data-no-i18n>([^<]+)<', html)
            self.assertEqual(names, ['Mandy', 'Vicki', 'Sexyy Red', 'Valentina'])
            self.assertIn('data-act="pa-open"', html)
            self.assertIn('Play as Mandy, Vicki and more', html)
            self.assertIn('Keep a backup of your save.', html)
        self.assertIn('Lucia will look like Vicki when you save your edits.', self.r['cardPicked'])

    def test_gate(self):
        """With Experimental options off the sheet offers its switch, the tiles and Use this look are disabled, and a
        click stages nothing; the switch is Wardrobe and gear's own (the same key in this browser)."""
        off = self.r['sheetOff']
        self.assertIn('data-pa-exp', off)
        self.assertRegex(off, r'data-act="pa-use" disabled')
        self.assertEqual(len(re.findall(r'data-pa-who="[^"]+"[^>]*disabled', off)), 4)
        self.assertEqual(self.r['stagedNone'], 'null')
        self.assertEqual(self.r['gated'], 'null')
        self.assertEqual(self.r['expStored'], '1')
        on = self.r['sheetOn']
        self.assertNotIn('data-pa-exp', on)
        self.assertNotRegex(on, r'data-act="pa-use" disabled')
        for s in ('Experimental', 'Keep a backup of your save.', 'With her clothes', 'Use this look', 'Pick a character'):
            self.assertIn(s, on)

    def test_use_goes_through_character_looks(self):
        """Use this look stages the pick through onCharLooks: her clothes by default, her own look kept first, its toast;
        without her clothes it is picked again with the face, hair and body only."""
        self.assertEqual(self.r['staged'], {'lucia': {'preset': 'vicki', 'parts': ['face', 'hair', 'body', 'outfit']}})
        self.assertTrue(self.r['kept'])
        self.assertEqual(self.r['toast'], 'Look picked. It is written when you save.')
        self.assertEqual(self.r['noClothes'], {'lucia': {'preset': 'vicki', 'parts': ['face', 'hair', 'body']}})
        self.assertEqual(self.r['unpicked'], 'null')
        self.assertIn('wdRender', self.r['calls'])

    def test_after_applying(self):
        """Once picked: what is picked, Remove pick, and How to see it in the game with the three tips."""
        p = self.r['sheetPicked']
        self.assertIn('Lucia will look like Vicki when you save your edits.', p)
        self.assertIn('data-act="pa-unpick"', p)
        self.assertIn('How to see it in the game', p)
        for t in ['Save your edits, then send the save back.', 'Load the save as Jason, then switch to Lucia.',
                  'If the look doesn’t show, load the save a second time.', 'Another save slot may keep the look until you load that slot again.']:
            self.assertIn(t, p)
        self.assertNotIn('How to see it in the game', self.r['sheetOn'])

    def test_put_lucia_back(self):
        """A save with another look on offers Put Lucia back: the kept copy when there is one, else the game's look."""
        self.assertIn('data-act="pa-back"', self.r['sheetMandy'])
        self.assertIn('Mandy', self.r['sheetMandy'])
        self.assertIn('restore', self.r['back']['lucia'])
        self.assertEqual(self.r['backOwn'], {'lucia': {'preset': 'own', 'parts': ['face', 'hair', 'body']}})
        self.assertIn('Lucia’s own look goes back when you save.', self.r['sheetBack'])

    def test_more_and_model_swap(self):
        """The sheet leads on to Character looks and the player model swap (the fork is named in Credits only)."""
        p = self.r['sheetOn']
        self.assertIn('data-place="charlooks"', p)
        self.assertIn('data-place="modelswap"', p)
        self.assertNotIn('expcodes', p)
        self.assertNotIn('My Mods', p)
        self.assertIn('goTo:modelswap:lucia', self.r['calls'])

    def test_edit_lists(self):
        """The Review list and What's being sent say who Lucia will look like."""
        self.assertEqual(self.r['review'], [{'label': 'Lucia will look like Vicki', 'plain': 'Experimental'}])
        a, b, c = self.r['sent']
        self.assertEqual(a, {'label': 'Lucia will look like Mandy', 'value': 'With her clothes'})
        self.assertEqual(b['label'], 'Lucia’s own look goes back')
        self.assertIsNone(c)

    def test_looks_are_the_confirmed_presets(self):
        """PA_LOOKS (the card before the save is read) is charlooks' confirmed looks for Lucia, in their order."""
        want = [[p['id'], p['name']] for (w, _), p in L.PRESETS.items() if w == 'lucia' and p.get('confirmed')]
        self.assertEqual(self.r['looks'], want)


class Engine(unittest.TestCase):
    def test_change_label_is_what_the_page_reads(self):
        """The engine's change line for a look ("Mandy look (Lucia)", look id, parts) is the one clSent reads."""
        _, log = CL.go(CL.save(), preset='mandy')
        c = log[0]
        self.assertEqual((c['feature'], c['character'], c['look']), ('charlooks', 'lucia', 'mandy'))
        self.assertRegex(c['label'], r'^(.+) look \((?:Lucia|Jason)\)$')
        self.assertIn('outfit', c['parts'])


class Page(unittest.TestCase):
    EN = ['Characters you can play as', 'Play as Mandy, Vicki and more',
          'Give Lucia another character’s face, hair, body and clothes, from saves players confirmed working on PS5 and Xbox. Keep a backup of your save.',
          'Lucia will look like {0} when you save your edits.', 'Change or undo', 'Choose a character',
          'Turn on Experimental options to pick a character. The same switch is at the top of Wardrobe and gear.',
          'Look now', 'Pick a character', 'With her clothes',
          'Her outfit goes into the outfit Lucia wears. Turn this off to keep Lucia’s own clothes.', 'Put Lucia back',
          'How to see it in the game', 'Save your edits, then send the save back.',
          'More looks, for Lucia and Jason, and which parts change are in Character looks.',
          'Lucia takes the face, hair, body and clothes of the character you pick. Each look matches a save that players confirmed working on PS5 and Xbox.',
          'Jason’s own look goes back', 'Lucia’s own look goes back', 'Lucia will look like {0}', 'Jason will look like {0}',
          'Play as Mandy, Vicki, Sexyy Red or Valentina: Lucia takes on their face, hair, body and clothes:',
          'Playing as Mandy, Vicki, Sexyy Red or Valentina is one of them. Its sheet has the same switch, so you can turn it on there.',
          'How do I play as Mandy, Vicki or another character?',
          'Lucia can take the face, hair, body and clothes of Mandy, Vicki, Sexyy Red or Valentina. Each look matches a save that players confirmed working on PS5 and Xbox. It is experimental: keep a backup of your save.',
          'Open your save, then click Choose a character under Play as Mandy, Vicki and more.',
          'It is at the top of the Edit step, under What do you want to change?',
          'Turn on Experimental options if the sheet asks, pick a character, and click Use this look.',
          'Leave With her clothes on to wear her outfit too.',
          'To undo it, open the sheet again and click Put Lucia back, then save and send the save back.',
          # reused from Character looks and the new Wardrobe
          'Play as another character', 'Use this look', 'Remove pick', 'Picked', 'Look now:', 'Experimental options',
          'Open Character looks', 'Player model swap', 'Reading this save…']
    NAMES = ('Lucia', 'Jason', 'Mandy', 'Vicki', 'Sexyy Red', 'Valentina', 'PS5', 'Xbox')

    def test_in_every_language(self):
        for code in LANGS:
            d = json.loads((ROOT / 'ui' / 'i18n' / (code + '.json')).read_text(encoding='utf-8'))
            for s in self.EN:
                self.assertTrue(d.get(s), (code, s))
                self.assertNotIn('—', d[s], (code, s))
                self.assertEqual(s.count('{0}'), d[s].count('{0}'), (code, s))
                for n in self.NAMES:                       # the game's names stay as the game writes them
                    if n in s:
                        self.assertIn(n, d[s], (code, s, n))

    def test_strings_are_the_pages(self):
        for s in self.EN:
            probe = s.split('{0}')[0] if '{0}' in s else s
            if s in ('Lucia will look like {0}', 'Jason will look like {0}'):   # ${whoName(who)} will look like ${name}
                probe = '} will look like ${'
            self.assertTrue(probe[:60] in APP, s)
        self.assertFalse(any('—' in s for s in self.EN))

    def test_card_on_the_edit_home(self):
        """The card is in the task hub (no preview switch on the way), under the hub's heading."""
        i = APP.index('function taskHub(s)')
        hub = APP[i:APP.index('\n  }\n', i)]
        self.assertIn('${paCard(s)}', hub)
        self.assertLess(hub.index('id="hub-h"'), hub.index('${paCard(s)}'))
        self.assertLess(hub.index('${paCard(s)}'), hub.index('class="hub-grid"'))
        self.assertNotIn('nw3On', APP[APP.index('function paCard('):APP.index('function paBody(')])

    def test_wired(self):
        self.assertIn("if (a.startsWith('pa-')) { onPlayAs(a, b); return; }", APP)
        self.assertIn('onPlayAsInput(el); return; }', APP)
        self.assertIn("if (go.playas) { paOpen(null, true); return; }", APP)
        self.assertIn('.concat(clReview(d.charLooks, s.file))', APP)
        self.assertIn('const cl = clSent(c);', APP)
        self.assertIn('data-act="pa-open">Play as another character</button>', APP)   # the Experimental options list
        self.assertIn("['play-as', 'How do I play as Mandy, Vicki or another character?',", APP)

    def test_find_words(self):
        """Find a feature finds the sheet under the words players use."""
        m = re.search(r"\['Play as another character', \[W_EDIT\], '([^']+)', \{tab: 'overview', playas: true\}\]", APP)
        self.assertTrue(m)
        words = m.group(1)
        for w in ('play as', 'mandy', 'vicki', 'npc', 'character swap', 'model swap', 'sexy red', 'sexyy', 'valentina'):
            self.assertTrue(all(x in words for x in w.split()), w)
        self.assertIn("'Play as another character',", APP[APP.index('const FIND_START'):APP.index('\n', APP.index('const FIND_START'))])

    def test_model_swap_credit_kept(self):
        self.assertIn("['save-garage (fork)', 'https://github.com/expcodes/save-garage', 'expcodes',", APP)   # 11 Dec: Credits only
        self.assertIn('${MC_BADGE}', APP[APP.index('function paBody('):APP.index('function paDraw(')])


if __name__ == '__main__':
    unittest.main()
