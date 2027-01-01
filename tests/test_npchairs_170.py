# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""NPC hairstyles (1.70.0; the owner, 28 Dec 2026: "make it easier to find the npc hairstyles"): every style an NPC swap
look wears, once each, in Barber & salon > Hairstyles > NPC hairstyles (engine/npchairs.py, GET /api/charlooks/hairs) and
in the new Wardrobe's Hairstyles panel (ui/wardrobe/hairs.js), which shows it on the character's own head; a pick that is
only somebody's hair leaves the character who they are in the 3D views (app.js ndLook)."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import charlooks as L   # noqa: E402
import npchairs as H    # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
WD = ROOT / 'ui' / 'wardrobe'
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
NODE = shutil.which('node')


def cut(js, start, end):
    i = js.index(start)
    return js[i:js.index(end, i)]


def node(script):
    r = nodescript.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout)


class KeepsAColour(unittest.TestCase):
    """1.71.0 (torn.lovelettrs, ia2q_: "NPC hair doesn't show"): a hairstyle without a hair colour of its own no longer
    leaves Lucia's look records with none."""
    STYLE, SHOP = ('c1795585', L.BASE), ('1121b4aa', L.BASE)

    def put(self, *hair):
        p = L._preset('lucia', 'ped_97dc48c7')
        return [k for k, _ in L.reskin('lucia', [('c4a50ff5', L.BASE), *hair], p, ['hair']) if L.head_colour(k) or k == self.STYLE[0]]

    def test_her_colour_stays(self):
        self.assertEqual(self.put(('465039c2', L.BASE), self.SHOP), ['c1795585', '1121b4aa'])

    def test_story_colour_after_another_characters_hair(self):
        vicki = [tuple(x) for x in L._preset('lucia', 'vicki')['hair']]
        self.assertTrue(any(L.drawn_colour(k) for k, _ in vicki))
        self.assertEqual(self.put(*vicki), ['c1795585', 'b9691420'])

    def test_every_look_with_hair_ends_with_one_colour(self):
        for (who, pid), p in L.PRESETS.items():
            if who != 'lucia' or pid == 'own' or p.get('rawworn') or p.get('confirmed') or p.get('cw') or not L.look_styles(who, p):
                continue
            out = L.reskin(who, [('465039c2', L.BASE), self.SHOP], L._preset(who, pid), ['hair'])
            self.assertEqual(sum(L.head_colour(k) for k, _ in out), 1, pid)


class Gallery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = H.gallery()

    def test_each_style_once_with_the_looks_that_wear_it(self):
        for who in ('lucia', 'jason'):
            kits = [h['kit'] for h in self.g[who]]
            self.assertEqual(len(kits), len(set(kits)), who)
            for h in self.g[who]:
                self.assertRegex(h['kit'], r'^[0-9a-f]{8}$')
                self.assertTrue(h['looks'], h['kit'])
                self.assertTrue(1 <= h['length'] <= 9, h)
                for row in h['looks']:
                    self.assertIn((who, row[0]), L.PRESETS)
                    self.assertIn(h['kit'], {k[0] for k in L._preset(who, row[0])['hair']}, (who, row[0]))

    def test_a_style_is_named_after_its_own_hair(self):
        """1.71.0: the kinds came from the hair an outfit of the game lists for the piece, often another one: Lucia's sleek
        bun was a "Half bun, wavy", the very long straight hair a "Long bob, wavy". They are the entry's own now."""
        k = {w: H.of(w) for w in ('lucia', 'jason')}
        self.assertEqual(k['lucia']['c1795585'][:2], ('bun', 'straight'))
        self.assertEqual(k['lucia']['d0ca3df5'], ('lob', 'straight', 9))
        self.assertEqual(k['jason']['c749fd49'][0], 'receding')           # had no name, so it wasn't in the gallery

    def test_the_pages_numbers_are_the_engines(self):
        n = re.search(r'const NH_N = \{lucia: (\d+), jason: (\d+)\}', APP)
        self.assertEqual([int(n[1]), int(n[2])], [len(self.g['lucia']), len(self.g['jason'])])
        self.assertGreater(len(self.g['lucia']), 150)

    def test_every_kind_has_a_name(self):
        names = cut(APP, '  const NH_KIND = {', '};')
        for who in ('lucia', 'jason'):
            for h in self.g[who]:
                self.assertRegex(names, r'[{\s]%s: ' % h['kind'])

    def test_vicki_is_there_without_a_picture_of_her_hair(self):
        rows = [(h, r) for h in self.g['lucia'] for r in h['looks'] if 'vicki' in r[0]]
        self.assertTrue(rows)
        self.assertTrue(any(r[3:] and r[3] for _, r in rows), 'her face picture shows no hair: the card has the scissors')

    def test_endpoint_reads_no_save(self):
        src = (ROOT / 'engine' / 'app.py').read_text('utf-8')
        self.assertIn("if path == '/api/charlooks/hairs':", src)
        self.assertIn('/api/charlooks/hairs', (ROOT / 'docs' / 'API.md').read_text('utf-8'))


class Page(unittest.TestCase):
    def test_the_ways_in(self):
        self.assertIn("pill('look', 'NPC hairstyles'", APP)
        self.assertEqual(APP.count('data-act="nh-open"') >= 2, True, 'from the Barber and from NPC swap')
        self.assertRegex(APP, r"tab: 'wardrobe', wd: 'barber', nh: true", 'Find a feature')
        self.assertIn("bus?.emit('hairs:open', {})", (WD / 'browse.js').read_text('utf-8'))
        self.assertIn('data-wdx-lt-own="hair"', (WD / 'lighting.js').read_text('utf-8'))

    @unittest.skipUnless(NODE, 'Node.js is not installed')
    def test_only_somebodys_hair_leaves_the_character(self):
        code = cut(APP, '  function ndLook(f, who) {', '  const ndNpc = ')
        out = node('''
const code = %s;
const run = L => new Function('nw3CharLooks', 'slotOf', 'clPending', code + '; return ndLook("f", "lucia");')(() => ({who: {lucia: L}}), () => ({}), () => true);
const presets = [{id: 'vicki', name: 'Vicki'}, {id: 'mandy', name: 'Mandy'}];
console.log(JSON.stringify({
  hair: run({now: 'own', presets, picked: {preset: 'vicki', parts: ['hair']}}),
  whole: run({now: 'own', presets, picked: {preset: 'vicki', parts: ['hair', 'face', 'skin']}}),
  onMandy: run({now: 'preset', nowId: 'mandy', nowName: 'Mandy', presets, picked: {preset: 'vicki', parts: ['hair']}}),
  second: run({now: 'own', presets, picked: {preset: 'mandy', parts: ['face', 'skin'], hairFrom: 'vicki'}}),
  none: run({now: 'own', presets, picked: null})}));''' % json.dumps(code))
        self.assertEqual(out['hair'], {'own': True, 'staged': True, 'hair': 'vicki'})
        self.assertEqual(out['whole']['id'], 'vicki')
        self.assertNotIn('hair', out['whole'])
        self.assertEqual([out['onMandy']['id'], out['onMandy']['hair']], ['mandy', 'vicki'])
        self.assertEqual([out['second']['id'], out['second']['hair']], ['mandy', 'vicki'])
        self.assertNotIn('hair', out['none'])


STUDIO = r'''
const M = await import(%s);
const list = [
  {kit: '11111111', kind: 'ponytail', name: 'Ponytail', texture: 'Wavy', length: 'Long', long: 'long', names: ['Debora', 'Anna'], looks: [{id: 'deb', name: 'Debora', a: '#101010', b: '', face: 'x.webp'}, {id: 'anna', name: 'Anna', a: '#aa8855', b: '#ffeedd', face: null}]},
  {kit: '22222222', kind: 'bun', name: 'Bun', texture: 'Straight', length: 'Shoulder length', long: 'medium', names: ['Vicki'], looks: [{id: 'vicki', name: 'Vicki', a: '', b: '', face: null}]},
  {kit: '33333333', kind: 'bob', name: 'Bob', texture: 'Curly', length: 'Short', long: 'short', names: ['Zoé'], looks: [{id: 'zoe', name: 'Zoé', a: 'red;}', b: '', face: null}]}];
const calls = [];
let now = {id: '', only: false, blocked: false}, exp = true, who = 'lucia', drawn = true;
const make = () => M.create({esc: s => String(s ?? '').replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`), t: s => (s === 'Ponytail' ? 'Coleta' : s), store: {get: () => ({who}), outfit: () => ({pieces: [{id: 'hat'}, {id: 'top'}, {id: 'wig'}]})},
  data: {item: id => ({cat: {hat: 'hats', top: 'tops', wig: 'hair'}[id]})}, announce: s => calls.push(['say', s]),
  viewer: {camera: c => calls.push(['camera', c]), tryHair: async (w, id) => { calls.push(['try', w, id]); return drawn; }, veil: (id, on) => calls.push(['hide', id, on])},
  host: {npcHairs: async w => (w === 'lucia' ? list : null), hairNow: () => now, useHair: (w, id) => { calls.push(['use', w, id]); now = {id: id || '', only: true}; }, experimental: () => exp, goTo: p => calls.push(['go', p])}});
const root = () => ({querySelector: () => null, querySelectorAll: () => []});
const press = (h, d) => h.click({dataset: d}, root());
const out = {};
'''


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Studio(unittest.TestCase):
    def run_js(self, body):
        return node(STUDIO % json.dumps((WD / 'hairs.js').as_uri()) + body + '\nconsole.log(JSON.stringify(out));')

    def test_search(self):
        out = self.run_js('''
const f = (o, t) => M.filter(list, o, t).map(h => h.kit[0]).join('');
out.all = f({}); out.name = f({q: 'vicki'}); out.accent = f({q: 'ZOE'}); out.two = f({q: 'long debora'}); out.code = f({q: '0x2222'});
out.long = f({long: 'long'}); out.kind = f({kind: 'bob'}); out.none = f({q: 'nobody'}); out.lang = f({q: 'coleta'}, s => (s === 'Ponytail' ? 'Coleta' : s));''')
        self.assertEqual(out, {'all': '123', 'name': '2', 'accent': '3', 'two': '1', 'code': '2', 'long': '1', 'kind': '3', 'none': '', 'lang': '1'})

    def test_pick_shows_it_and_only_add_stages_it(self):
        out = self.run_js('''
const h = make(); await h.load(); out.first = h.html().includes('Pick a hairstyle to see it on Lucia.');
await press(h, {wdxHs: '11111111'}); out.shown = calls.splice(0); out.html = h.html();
await press(h, {wdxHsAt: 'anna'}); out.dot = calls.splice(0).filter(c => c[0] === 'try'); out.picked = h.picked();
await press(h, {wdxHsAdd: ''}); out.add = calls.splice(0).filter(c => c[0] === 'use'); out.after = h.html();
await press(h, {wdxHsOut: ''}); out.out = calls.splice(0).filter(c => c[0] !== 'say'); out.end = h.picked();
exp = false; await press(h, {wdxHs: '11111111'}); out.off = h.html(); calls.length = 0; await press(h, {wdxHsAdd: ''}); out.go = calls.filter(c => c[0] === 'use');
out.unsafe = h.html().includes('red;');''')
        self.assertTrue(out['first'])
        self.assertIn(['try', 'lucia', 'deb'], out['shown'])
        self.assertFalse([c for c in out['shown'] if c[0] == 'use'], 'a press only shows it')
        self.assertIn('data-wdx-hs-add', out['html'])
        self.assertEqual(out['dot'], [['try', 'lucia', 'anna']])
        self.assertEqual(out['picked'], 'anna')
        self.assertEqual(out['add'], [['use', 'lucia', 'anna']])
        self.assertIn('data-wdx-hs-out', out['after'])
        self.assertIn('Picked. It goes into your save with Save edits.', out['after'])
        self.assertIn(['use', 'lucia', None], out['out'])
        self.assertIn(['try', 'lucia', ''], out['out'])
        self.assertEqual(out['end'], '')
        self.assertIn('data-wdx-hs-add', out['off'])            # 1.71.0: the button is there and asks once when pressed
        self.assertNotIn('data-wdx-hs-exp', out['off'])
        self.assertEqual(out['go'], [], 'not turned on: nothing goes into the save')
        self.assertFalse(out['unsafe'], 'a colour that is not one is left out')

    def test_no_model_is_said_and_hats_go(self):
        out = self.run_js('''
const h = make(); await h.load(); drawn = false; await press(h, {wdxHs: '22222222'}); out.html = h.html();
calls.length = 0; h.uncover(true); out.hide = calls.splice(0); h.uncover(false); out.back = calls.splice(0);
who = 'jason'; await h.load(); out.jason = h.html();''')
        self.assertIn('There is no 3D model of this hair yet', out['html'])
        self.assertEqual(out['hide'], [['hide', 'hat', True], ['hide', 'wig', True]])
        self.assertEqual(out['back'], [['hide', 'hat', False], ['hide', 'wig', False]])
        self.assertIn('role="alert"', out['jason'], 'a list that could not be read says so')

    def test_words(self):
        src = (WD / 'hairs.js').read_text('utf-8')
        for text in ('Her hair now', 'His hair now', 'Use this hair', 'Take it off again', 'Every kind', 'Any length', 'NPC hairstyles', 'Search NPC hairstyles',
                     'Pick a hairstyle to see it on Lucia.', 'Pick a hairstyle to see it on Jason.', 'Not fully tested yet. The game may show another hair colour.',
                     'There is no 3D model of this hair yet, so the view doesn’t change.'):
            self.assertIn(text, src)
            for code, d in LANGS.items():
                self.assertTrue(d.get(text), (code, text))
        for name in re.findall(r": '([A-Z][^']+)'", cut(APP, '  const NH_KIND = {', '  const nhLen = ')):
            for code, d in LANGS.items():
                self.assertTrue(d.get(name), (code, name))


if __name__ == '__main__':
    unittest.main()
