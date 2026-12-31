"""1.71.0 (streakhair-171; dari.anis, Discord, 29 December: Vicki's magenta streak in one of her saves and not in the
other). Both saves wore Vicki's own hair colour 2ad6cf0d; the one without the streak wore it with an NPC's lob in place of
Vicki's buns 49ac91c5. A hair colour with streaks is made for the strands of one character's own hair (engine barber.py
STREAKS), so the Barber and the look's card in NPC swap say so when another hairstyle is worn or picked with it, and one
press puts the look's own hair back. How hair is written is unchanged. On test_charlooks_157's synthetic save."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import json
import shutil
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import barber as B
import charlooks as L
import npchaircolours as N
import test_charlooks_157 as TC
import nodescript

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
BUN, STREAK, OTHER = '49ac91c5', '2ad6cf0d', 'a187dec1'
KEYS = ('The coloured streaks may not show on this hairstyle.',
        'This hair colour was made for one character’s own hair. On other hair you may see only one colour.',
        'Put the matching hair on',
        'Another hairstyle is on, so the coloured streaks may not show. This puts the look’s own hair back.')


def between(a, b):
    i = APP.index(a)
    return APP[i:APP.index(b, i)]


class Engine(unittest.TestCase):
    def test_each_streak_colour_names_a_look_that_has_both(self):
        for who, x in B.STREAKS.items():
            for colour, (look, styles) in x.items():
                hair = [k for k, _ in L.PRESETS[(who, look)]['hair']]
                self.assertIn(colour, hair)
                self.assertTrue(set(styles) & set(hair), look)
                self.assertTrue(N.COLOURS[colour][3][1], 'one colour only: it shows on any hair')

    def test_the_barber_sends_them(self):
        r = B.read(TC.save())
        self.assertEqual(r['streaks']['lucia'][STREAK], {'look': 'vicki', 'styles': [BUN, '1e21faa6']})

    def test_vicki_with_another_hairstyle_and_back(self):
        b, _ = TC.go(TC.save(), preset='vicki')
        cur = B.read(b)['characters'][0]['current']
        self.assertEqual((cur['style']['id'], cur['colour']['id']), (BUN, STREAK))
        b, _ = B.apply(b, {'lucia': {'style': OTHER}})
        cur = B.read(b)['characters'][0]['current']
        self.assertEqual((cur['style']['id'], cur['colour']['id']), (OTHER, STREAK))      # what her save held
        b, _ = TC.go(b, preset='vicki', parts=['hair'])                                    # what the button picks
        cur = B.read(b)['characters'][0]['current']
        self.assertEqual((cur['style']['id'], cur['colour']['id']), (BUN, STREAK))


@unittest.skipUnless(shutil.which('node'), 'node not installed')
class Page(unittest.TestCase):
    def looks(self, cases):
        """bbStreakLook for (worn style, worn colour, the draft)."""
        streaks = {w: {c: {'look': k, 'styles': list(s)} for c, (k, s) in x.items()} for w, x in B.STREAKS.items()}
        script = '''const S = {items: {f: {}}}; let D = {};
          const draftOf = () => D, clEdit = x => x || {};
          %s
          const out = [];
          for (const [style, colour, d] of %s) {
            D = d;
            S.items.f = {barber: {streaks: %s, offer: {lucia: {style: [{id: 'shop', wears: 'e5b081a3'}], colour: []}},
              characters: [{key: 'lucia', problem: null, current: {...(style ? {style: {id: style}} : {}), ...(colour ? {colour: {id: colour}} : {})}}]}};
            out.push(bbStreakLook('f', 'lucia'));
          }
          console.log(JSON.stringify(out));''' % (between('  function bbStreakLook(', '\n  function bbStreakHtml('), json.dumps(cases), json.dumps(streaks))
        r = nodescript.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_when_it_says_so(self):
        lob = '010c8f9c'
        self.assertEqual(self.looks([
            [lob, STREAK, {}],                                                # her save
            [BUN, STREAK, {}],                                                # Vicki as she is
            [lob, 'afa8b4c2', {}],                                            # no streaks to lose
            [BUN, STREAK, {'barber': {'lucia': {'style': 'shop'}}}],          # another hairstyle picked now
            [lob, 'afa8b4c2', {'barber': {'lucia': {'colour': STREAK}}}],     # her colour picked onto another hairstyle
            [lob, STREAK, {'barber': {'lucia': {'colour': 'afa8b4c2'}}}],     # the streaks are going anyway
            [lob, STREAK, {'charLooks': {'lucia': {'preset': 'vicki'}}}],     # a look is picked: its own hair goes in
            [lob, STREAK, {'storyHair': {'lucia': {'style': 'x'}}}],
            [None, STREAK, {}],
        ]), ['vicki', '', '', 'vicki', 'vicki', '', '', '', ''])

    def test_where_it_is_said(self):
        section = between('  function bbSection(', '\n  function wdBarberStage(')
        self.assertEqual(section.count('bbStreakHtml(s.file, who)'), 2)        # the Barber's list and the NPC hairstyles
        self.assertIn('bbStreakLook(slotOf(S.slot)?.file, who) === p.id', between('  function nsCard(', '\n  }'))
        self.assertIn('data-act="nh-streak"', between('  function bbStreakHtml(', '\n  function bbSection('))
        act = between("if (a === 'nh-streak') {", "back('#bb-h-style')")
        self.assertIn("onCharLooks('cl-use', {dataset: {who, id: b.dataset.id, one: 'hair'}})", act)
        self.assertIn('delete d.barber[who].style', act)

    def test_every_language(self):
        files = sorted((ROOT / 'ui' / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 17)
        for f in files:
            d = json.loads(f.read_text(encoding='utf-8'))
            for k in KEYS:
                self.assertTrue(d.get(k), (f.name, k))


if __name__ == '__main__':
    unittest.main()
