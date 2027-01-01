# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Wear it now with a police outfit over an NPC look (1.71.0; Discord, bigliquidg: six police outfits of the 3D Wardrobe went
into his outfits, and Save edits answered save_npc_only 524db099). Every police outfit the Wardrobe offers can be worn
now, and the page asks for it without a second switch."""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import nodescript  # noqa: E402
import synth  # noqa: E402,F401
import charlooks as L  # noqa: E402
import featurelib as fl  # noqa: E402
import npcdress as N  # noqa: E402
import savedit  # noqa: E402
import test_mandybatch_160 as MB  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
LIST = (ROOT / 'ui' / 'wardrobe' / 'police-list.js').read_text(encoding='utf-8')
SETS = {m[1]: (m[2], [list(x) for x in re.findall(r"\['([0-9a-f]{8})', '([0-9a-f]{8})'\]", m[3])])
        for m in re.finditer(r"\['(m-[jl]-[a-z0-9-]+)', '(\w+)', '[^']+', \[(.*?\])\]\]", LIST)}
LOOK = {'jason': 'tyrone_russo', 'lucia': 'mandy'}


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = {who: savedit.apply(MB.synthetic()[0], {'charLooks': {'experimental': True, who: {'preset': p, 'parts': ['face', 'hair', 'body']}}})[0]
                 for who, p in LOOK.items()}

    def test_every_police_outfit(self):
        self.assertGreater(len(SETS), 25)
        for name, (who, kits) in SETS.items():
            with self.subTest(name):
                out, log = N.apply(self.b[who], {'experimental': True, 'force': True, who: {'kits': kits}})
                on = [list(x) for x in L.worn_state(fl.Save(out).text(L.LOOKS), who)['kits'][1]]
                self.assertEqual([x for x in kits if x not in on], [])
                self.assertEqual(N.apply(out, {'experimental': True, 'force': True, who: {'kits': kits}}), (out, []))

    def test_without_the_yes_it_still_refuses(self):
        for name in ('m-j-stf', 'm-l-vicecity'):
            who, kits = SETS[name]
            with self.assertRaises(fl.FeatureError) as e:
                N.apply(self.b[who], {'experimental': True, who: {'kits': kits}})
            self.assertEqual(str(e.exception), 'npc_only')

    def test_a_state_nobody_wears_it_in(self):
        with self.assertRaises(fl.FeatureError) as e:
            N.apply(self.b['jason'], {'experimental': True, 'force': True, 'jason': {'kits': [['524db099', '12345678']]}})
        self.assertEqual(str(e.exception), 'bad_state')


class Page(unittest.TestCase):
    def run_js(self, body):
        a = JS.index('  const ND_MAX = 60;')
        js = '''const clHex = x => /^[0-9a-f]{8}$/.test(x);
let WDX = {byId: new Map([['239be3cc', {l: 4, c: 'LJ'}], ['11111111', {l: 4, c: 'L'}]])};
%s
const P = (id, how) => ({jason: {kits: [[id, '44e21c90']]}, ...how});
console.log(JSON.stringify(%s));''' % (JS[a:JS.index('  // npcwearmerge-168: wear MULTIPLE', a)], body)
        p = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_which_outfits_need_it(self):
        self.assertEqual(self.run_js("[ndNeeds(P('524db099')), ndNeeds(P('239be3cc')), ndNeeds(P('11111111')), ndNeeds({})]"), [True, False, True, False])

    def test_how_it_goes_out(self):
        self.assertEqual(self.run_js("[ndHow(P('a', {force: true})), ndHow(P('a', {force: true, wear: true})), ndHow(P('a', {wear: true})), ndHow(null)]"),
                         [{'force': True}, {'force': True, 'wear': True}, {}, {}])
        self.assertIn('{npcDress: {experimental: true, ...ndHow(d.npcDress), ...ndEdit(d.npcDress)}}', JS)
        self.assertIn('d.npcDress = {...ndEdit(a.npcDress), ...ndHow(a.npcDress)};', JS)          # a saved edit opened again
        self.assertIn('if (ndForce() || ndNeeds(next)) next.force = true;', JS)

    def test_the_problem_card_can_be_put_away(self):
        a = JS.index('  function pbBox(lines) {')
        js = '''const S = {pbShut: null}, esc = x => x;
%s
const card = '<div class="job-line pb-line sv3-msg" data-pb-key="job|7|save_npc_only">CARD</div>', out = [pbBox(card)];
S.pbShut = 'job|7|save_npc_only'; out.push(pbBox(card), pbBox(card.replace('|7|', '|8|')), pbBox(''), pbBox('<div data-pb-key="skip|7">S</div>'));
console.log(JSON.stringify(out));''' % JS[a:JS.index('  function localErrLine(err, s) {')]
        p = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        shown, shut, again, none, skip = json.loads(p.stdout)
        self.assertIn('>Hide</button>', shown)
        self.assertNotIn('is-shut', shown)
        self.assertIn('is-shut', shut)
        self.assertIn('>Show</button>', shut)
        self.assertNotIn('is-shut', again)                       # the next try shows its card
        self.assertEqual((none, skip), ('', '<div data-pb-key="skip|7">S</div>'))
        self.assertIn('.pb-box.is-shut .pb-line { display: none; }', (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
