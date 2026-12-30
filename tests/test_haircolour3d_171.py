# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hair colours in the 3D Wardrobe (1.71.0; dari.anis's pictures: a list of hair colours beside the 3D head): the Hair panel
(ui/wardrobe/hairs.js) has a second half with every colour the Barber page offers, a press shows it on the hair in the view
(viewer-hair.js hairTint, viewer.js tintHair) and Use this colour is the Barber page's own pick."""
import json
import re
import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import barber as B
from test_npchairs_170 import APP, LANGS, NODE, STUDIO, WD, cut, node
from test_wardrobe3d_hair import GROOM
from test_wardrobe3d_viewer import Sandbox, node as node3d, url

COLS = r'''
const cols = [{id: '18661102', name: 'Light Blonde', own: false, barber: true, worn: [], a: '#d6bd8a', b: null, styles: null},
  {id: '2ad6cf0d', name: 'Vicki', own: false, barber: false, worn: ['Vicki'], a: '#141412', b: '#ad0562', styles: ['22222222']}];
let nowC = {staged: '', colour: '', style: 'aaaaaaaa'};
const mk = () => { const c = make0(); return c; };
const make0 = () => M.create({esc: s => String(s ?? ''), t: s => s, store: {get: () => ({who}), outfit: () => ({pieces: []})}, data: {item: () => null}, announce: () => {},
  viewer: {camera: () => {}, tryHair: async () => true, veil: () => {}, tintHair: (w, x) => calls.push(['tint', w, x && x.a, x && x.b])},
  host: {npcHairs: async () => list, hairColours: () => cols, hairNow: () => ({...now, ...nowC}), useHair: (w, id) => { now = {id: id || '', only: true}; },
    useHairColour: (w, id) => { calls.push(['use', w, id]); nowC = {...nowC, staged: id || '', colour: id || ''}; }, experimental: () => exp, expAsk: () => false}});
'''


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Panel(unittest.TestCase):
    def run_js(self, body):
        return node(STUDIO % json.dumps((WD / 'hairs.js').as_uri()) + COLS + body + '\nconsole.log(JSON.stringify(out));')

    def test_a_press_shows_it_and_the_button_picks_it(self):
        out = self.run_js('''
const h = mk(); await h.load(); await press(h, {wdxHsPart: 'colour'}); out.list = h.html();
await press(h, {wdxHsCol: '18661102'}); out.shown = calls.splice(0); out.foot = h.html();
await press(h, {wdxHsCadd: ''}); out.add = calls.splice(0); out.after = h.html();
await press(h, {wdxHsPart: 'style'}); await press(h, {wdxHs: '11111111'}); out.style = h.html();
await press(h, {wdxHsPart: 'colour'}); calls.length = 0; await press(h, {wdxHsCout: ''}); out.out = calls.splice(0);
exp = false; await press(h, {wdxHsCol: '2ad6cf0d'}); calls.length = 0; await press(h, {wdxHsCadd: ''}); out.off = calls.splice(0);''')
        self.assertEqual(re.findall(r'data-wdx-hs-col="(\w*)"', out['list']), ['', '18661102', '2ad6cf0d'])
        self.assertIn('Pick a hair colour to see it on Lucia.', out['list'])
        self.assertEqual(out['shown'], [['tint', 'lucia', '#d6bd8a', None]], 'a press only shows it')
        self.assertIn('A barber sells this colour.', out['foot'])
        self.assertEqual(out['add'], [['use', 'lucia', '18661102']])
        self.assertIn('Picked. It goes into your save with Save edits.', out['after'])
        self.assertIn('Your picked hair colour goes on it.', out['style'])
        self.assertNotIn('data-wdx-hs-at', out['style'], 'the dots would change nothing')
        self.assertEqual(out['out'], [['use', 'lucia', None], ['tint', 'lucia', None, None]])
        self.assertEqual(out['off'], [], 'Experimental not turned on: nothing is picked')

    def test_streaks_on_another_hairstyle_are_said(self):
        out = self.run_js('''
const h = mk(), say = 'The coloured streaks may not show on this hairstyle.'; await h.load(); await press(h, {wdxHsPart: 'colour'});
await press(h, {wdxHsCol: '2ad6cf0d'}); out.other = h.html().includes(say);
await press(h, {wdxHsPart: 'style'}); await press(h, {wdxHs: '22222222'}); await press(h, {wdxHsPart: 'colour'}); out.own = h.html().includes(say);''')
        self.assertEqual(out, {'other': True, 'own': False})

    def test_shades_and_search(self):
        every = [B.swatch(x['id'])[0] for w in B.OFFER.values() for x in w['colour']]
        out = self.run_js('''
const f = o => M.colours(cols, o).map(c => c.name).join();
out.streaks = f({shade: 'streaks'}); out.blonde = f({shade: 'blonde'}); out.word = f({cq: 'vick'}); out.code = f({cq: '0x1866'});
out.of = %s.map(M.shadeOf); out.some = ['#1c1714', '#3a2a20', '#d6bd8a', '#7d3f22', '#8a8a8c', '#e0609a', '#4a90c0'].map(M.shadeOf);''' % json.dumps(every))
        self.assertEqual([out['streaks'], out['blonde'], out['word'], out['code']], ['Vicki', 'Light Blonde', 'Vicki', 'Light Blonde'])
        self.assertNotIn('', out['of'], 'every colour on offer is found under one shade')
        self.assertEqual(out['some'][0], 'black')
        self.assertEqual(out['some'][1], 'brown')
        self.assertEqual(out['some'][2], 'blonde')
        self.assertEqual(out['some'][4:], ['grey', 'bright', 'bright'])


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Strands(unittest.TestCase):
    def test_tint_is_for_the_hair_on_the_head(self):
        with Sandbox() as d:
            out = node3d(GROOM % url('viewer-hair.js') + '''
const hair = await H.buildHair(THREE, groom(400, 'hair_0', 'hair'), {shared}), brows = await H.buildHair(THREE, groom(400, 'brows_0', 'brows'), {shared});
const U = hair.material.uniforms, V = brows.material.uniforms, R = hair.geometry.getAttribute('iR').array;
const on = H.hairTint(shared, '#141412', '#ad0562'), again = H.hairTint(shared, '#141412', '#ad0562');
const a = [U.sgTint.value, U.sgTintB.value.getHexString(), V.sgTint.value, U.sgHead.value, V.sgHead.value, U.sgLum.value > 0.05];
const plain = (H.hairTint(shared, '#d6bd8a'), U.sgTintB.value.getHexString()), off = (H.hairTint(shared, null), U.sgTint.value), bad = (H.hairTint(shared, 'red;}'), U.sgTint.value);
const roots = [H.hairTint(shared, '#b4164f', null, '#121212'), U.sgRootA.value.getHexString(), U.sgRootB.value.getHexString(), H.hairTint(shared, '#b4164f'), U.sgRootA.value.getHexString()]; H.hairTint(shared, null);
const lock = [...R].filter(x => x >= 2).length / R.length, brow = [...brows.geometry.getAttribute('iR').array].some(x => x >= 2);
console.log(JSON.stringify({on, again, a, roots, plain, off, bad, lock, brow}));''', cwd=d)
        self.assertEqual([out['on'], out['again']], [True, False])
        self.assertEqual(out['a'], [1, 'ad0562', 1, 1, 0, True], 'shared by every strand, used on the head only')
        self.assertEqual(out['roots'], [True, '121212', '121212', True, 'b4164f'], 'roots in their own colour, or the tips\'')
        self.assertEqual([out['plain'], out['off'], out['bad']], ['d6bd8a', 0, 0])
        self.assertTrue(0.2 < out['lock'] < 0.45, out['lock'])
        self.assertFalse(out['brow'])


class Page(unittest.TestCase):
    def test_the_pick_is_the_barbers(self):
        host = cut(APP, '      hairColours: who =>', '      // 1.60.0 (npcdress)')
        self.assertIn("bbSetPick(f, who, 'colour', id)", host)
        self.assertIn("bbDropPick(f, who, 'colour')", host)
        self.assertIn('tintHair', (WD / 'viewer.js').read_text('utf-8'))

    def test_words(self):
        src = (WD / 'hairs.js').read_text('utf-8')
        for text in ('Any colour', 'Blonde', 'Grey and white', 'Bright colours', 'His colour now', 'Her colour now', 'Use this colour', 'Search hair colours', 'Like “copper” or “Vicki”',
                     'Pick a hair colour to see it on Jason.', 'Pick a hair colour to see it on Lucia.', 'Your picked hair colour goes on it.', 'A barber sells this colour.',
                     'The game’s colour can look a little different from this view.'):
            self.assertIn(text, src)
            for code, d in LANGS.items():
                self.assertTrue(d.get(text), (code, text))


if __name__ == '__main__':
    unittest.main()
