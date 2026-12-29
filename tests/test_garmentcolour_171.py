# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""garmentcolour-171 (the owner and players on Discord: clothes in other colours and patterns). engine/garmentcolour.py writes
one of the game's own material presets into a garment's drawing data; ui/wardrobe/fabrics.js shows and picks them."""
import json
import pathlib
import re
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import garmentcolour as G
import garmentcolourdata as data
import i18nlook
import items
import nodescript
import outfitdrawing as D
import savedit
import test_mandysave_157 as MS
from test_outfitdrawing_170 import edit, fam, slots, state

ROOT = pathlib.Path(__file__).resolve().parent.parent
WD = ROOT / 'ui' / 'wardrobe'
RED, CAMO = next(x[0] for x in data.PLAIN if x[2] == 'red'), next(x[0] for x in data.PATTERNS if x[2] == 'camo')


def colour(who='lucia', **k):
    return {'garmentColour': {'experimental': True, who: {n[1:]: p for n, p in k.items()}}}


def entries(b, kit, who='lucia'):
    return [e for e in state(b, who)['cache'][1][:L.CACHE_N] if L._kitid(e) == kit]


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = MS.save()
        cls.top = next(k for k in fam('lucia', 'tops', 400) if G.takes(k))
        cls.leg = next(k for k in fam('lucia', 'bottoms', 400) if G.takes(k))
        cls.at = sorted(slots(cls.b))[0]
        cls.dressed = savedit.apply(cls.b, edit({cls.at: [cls.top, cls.leg]}))[0]

    def test_a_colour_and_a_pattern(self):
        e = colour(**{'k' + self.top: RED, 'k' + self.leg: CAMO})
        out, log = savedit.apply(self.dressed, e)
        for kit, p in ((self.top, RED), (self.leg, CAMO)):
            got = entries(out, kit)
            self.assertEqual(got, [G.coloured(kit, p)])
            a, b = json.loads(L.CUSTOM_CACHE[kit]), json.loads(got[0])
            self.assertEqual({k for k in a if a[k] != b[k]} - {'$0xc4d75d79', '$0xf4fb3dec', '$0xab5d2a85'}, {'$0xe13ebaf8'})
            self.assertEqual([b[k] for k in ('$0xc4d75d79', '$0xf4fb3dec', '$0xab5d2a85')], [255] * 3)
        self.assertEqual(G.read(out)['lucia'], {self.top: RED, self.leg: CAMO})
        self.assertEqual(savedit.apply(out, e)[0], out)                                  # twice is once
        x = next(x for x in log if x.get('step') == 'colour')
        self.assertEqual((x['to'], x['noRoom'], x['notWorn']), (2, [], []))
        # nothing else of the save is different: the same edit undone is the save before it
        back = savedit.apply(out, colour(**{'k' + self.top: None, 'k' + self.leg: None}))[0]
        self.assertEqual([x for x in fl.Save(back).secs], [x for x in fl.Save(self.dressed).secs])

    def test_with_the_outfit_in_one_edit(self):
        out = savedit.apply(self.b, {**edit({self.at: [self.top, self.leg]}), **colour(**{'k' + self.top: RED})})[0]
        self.assertEqual(entries(out, self.top), [G.coloured(self.top, RED)])
        self.assertEqual(entries(out, self.leg), [L.CUSTOM_CACHE[self.leg]])

    def test_a_later_edit_keeps_it(self):
        out = savedit.apply(self.dressed, colour(**{'k' + self.top: RED}))[0]
        other = sorted(slots(self.b))[1]
        for e in (edit({other: [self.leg]}), {'charLooks': {'experimental': True, 'lucia': {'preset': 'mandy'}}}):
            self.assertEqual(entries(savedit.apply(out, e)[0], self.top), [G.coloured(self.top, RED)])

    def test_a_piece_in_no_outfit(self):
        out, log = savedit.apply(self.b, colour(**{'k' + self.top: RED}))
        self.assertEqual(out, self.b)
        self.assertEqual(next(x for x in log if x.get('step') == 'colour')['notWorn'], [self.top])

    def test_its_entry_makes_room_once_no_outfit_has_it(self):
        out = savedit.apply(self.dressed, colour(**{'k' + self.top: RED}))[0]
        self.assertTrue(D._ours(self.top, entries(out, self.top)[0]))
        self.assertFalse(D._ours(self.top, L.CUSTOM_CACHE[self.top].replace(b'"$0xa41d353b":0', b'"$0xa41d353b":9')))

    def test_refused(self):
        shop = next('%08x' % k for k in items.ITEMS if '%08x' % k in L.CUSTOM_CACHE)
        plain = next(k for k in sorted(L.CUSTOM_CACHE) if D.garment(k) and not G.takes(k))
        for e, code in (({'lucia': {self.top: RED}}, 'experimental_off'), ({'experimental': True}, 'bad_request'),
                        ({'experimental': True, 'lucia': {self.top: 'deadbeef'}}, 'bad_request'),
                        ({'experimental': True, 'mandy': {self.top: RED}}, 'bad_request'),
                        ({'experimental': True, 'lucia': {self.top.upper() + 'x': RED}}, 'bad_request'),
                        ({'experimental': True, 'lucia': {shop: RED}}, 'no_colour'), ({'experimental': True, 'lucia': {plain: RED}}, 'no_colour')):
            with self.subTest(e=e), self.assertRaises(fl.FeatureError) as c:
                G.apply(self.dressed, e)
            self.assertEqual(str(c.exception), code)

    def test_the_kept_list_is_the_one_the_entries_give(self):
        self.assertEqual(G.work_out(), G._takers())
        self.assertTrue(all(G.preset_of(G.coloured(k, RED)) == RED for k in sorted(G._takers())[::97]))

    def test_the_app_passes_it_on(self):
        import app
        e = colour(**{'k' + self.top: RED})
        self.assertEqual(app.patch_edits(e)['garmentColour'], e['garmentColour'])
        with self.assertRaises(ValueError):
            app.patch_edits({'garmentColour': [1]})
        got = app.summarize([{'what': 'outfits', 'step': 'colour', 'character': 'lucia', 'label': 'x', 'from': '', 'to': 0, 'noRoom': [], 'notWorn': [self.top]}])
        self.assertEqual((got[0]['step'], got[0]['notWorn']), ('colour', [self.top]))


STUDIO = '''
globalThis.location = {href: 'http://x/'};
const F = await import(%s), L = await import(%s);
const out = {}, calls = [];
const st = {who: 'lucia', selected: null};
const pieces = {lucia: [{id: 'aaaaaaaa'}, {id: 'bbbbbbbb'}], jason: []};
let now = {staged: {}, saved: {}};
const ctx = {esc: s => String(s), t: s => s, announce() {}, bus: {emit: (n, d) => calls.push([n, d])},
  store: {get: () => st, set: x => Object.assign(st, x), outfit: w => ({pieces: pieces[w]})}, data: {item: id => ({name: 'Name ' + id, cat: 'tops'})},
  viewer: {camera() {}, repaint: f => calls.push(['repaint', f('bbbbbbbb')]), redraw() {}},
  host: {fabricTakes: id => id === 'bbbbbbbb', fabricNow: () => now, experimental: () => true,
    useFabric: (w, k, p) => { calls.push(['use', w, k, p]); const s = {...now.staged}; if (p === undefined) delete s[k]; else s[k] = p; now = {...now, staged: s}; }}};
const P = F.create(ctx, L);
'''


class Panel(unittest.TestCase):
    def run_js(self, body):
        src = STUDIO % tuple(json.dumps((WD / f).as_uri()) for f in ('fabrics.js', 'fabrics-list.js')) + body + '\nconsole.log(JSON.stringify(out));'
        r = nodescript.run(['node', '--input-type=module', '-e', src], capture_output=True, text=True, timeout=90)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout)

    def test_the_lists_are_the_engines(self):
        got = self.run_js('out.p = L.PLAIN; out.q = L.PATTERNS; out.f = Object.keys(F.FAMILIES); out.k = Object.keys(F.KINDS);')
        self.assertEqual([tuple(x) for x in got['p']], list(data.PLAIN))
        self.assertEqual([tuple(x) for x in got['q']], list(data.PATTERNS))
        self.assertLessEqual({x[2] for x in data.PLAIN}, set(got['f']))
        self.assertEqual({x[2] for x in data.PATTERNS}, set(got['k']))
        self.assertEqual({p.stem for p in (ROOT / 'ui/art/fabric').glob('*.webp')}, {x[0] for x in data.PATTERNS})
        self.assertEqual(len(data.PRESETS), len(data.PLAIN) + len(data.PATTERNS))

    def test_only_pieces_that_can(self):
        got = self.run_js('out.a = P.open(); out.html = P.html(); st.who = "jason"; out.b = P.open(); out.none = P.html();')
        self.assertEqual((got['a'], got['b']), ('bbbbbbbb', ''))
        self.assertIn('Name bbbbbbbb', got['html'])
        self.assertNotIn('Name aaaaaaaa', got['html'])
        self.assertIn('Nothing Jason has on can change its colour.', got['none'])

    def test_look_use_and_take_out(self):
        got = self.run_js('''P.open(); const id = L.PLAIN[5][0], b = d => ({dataset: d});
          await P.click(b({wdxFb: id})); out.look = [now.staged, P.html().includes('Use this one')];
          await P.click(b({wdxFbAdd: ''})); out.use = [now.staged, P.html().includes('Take it off again')];
          await P.click(b({wdxFbOut: ''})); out.gone = now.staged; out.id = id;
          await P.click(b({wdxFb: id})); P.close(); out.closed = [now.staged, P.html().includes('Use this one')];''')
        self.assertEqual(got['look'], [{}, True])
        self.assertEqual(got['use'], [{'bbbbbbbb': got['id']}, True])
        self.assertEqual(got['gone'], {})
        self.assertEqual(got['closed'], [{}, False])

    def test_the_piece_in_the_view(self):
        got = self.run_js('''const C = v => ({v, clone() { return C(this.v); }, copy(o) { this.v = o.v; }, set(x) { this.v = x; }});
          const cloth = {name: 'cloth', map: 'M', color: C('w'), userData: {}}, skin = {name: 'skin_a', map: 'S', color: C('s'), userData: {}};
          const root = {userData: {}, traverse(f) { f({isMesh: true, material: [cloth, skin]}); }};
          now.staged = {bbbbbbbb: L.PLAIN[5][0]}; await P.paint('bbbbbbbb', root, {}); out.a = [cloth.map, cloth.color.v, skin.map, skin.color.v];
          now.staged = {}; await P.paint('bbbbbbbb', root, {}); out.b = [cloth.map, cloth.color.v]; out.hex = '#' + L.PLAIN[5][1];
          await P.paint('aaaaaaaa', root, {}); out.c = cloth.map;''')
        self.assertEqual(got['a'], [None, got['hex'], 'S', 's'])
        self.assertEqual(got['b'], ['M', 'w'])


class Page(unittest.TestCase):
    JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')

    def test_the_pick_rides_in_the_draft(self):
        a = self.JS.index('  const GC = {kits: null'); src = self.JS[a:self.JS.index('  // ---- The Fursuit part', a)]
        r = nodescript.run(['node', '-e', '''const D = {}, S = {slot: 1, items: {f: {garmentColour: {lucia: {cccccccc: 'dddddddd'}}}}}, NW3 = {}, api = async () => ({});
          const slotOf = () => ({file: 'f'}), draftOf = () => D, wdRender = () => {};
          %s
          const out = [];
          gcUse('lucia', 'aaaaaaaa', 'bbbbbbbb'); out.push(JSON.parse(JSON.stringify(D)), gcCount(D.garmentColour), gcReview(D.garmentColour));
          gcUse('lucia', 'aaaaaaaa', undefined); out.push(JSON.parse(JSON.stringify(D)));
          gcUse('lucia', 'aaaaaaaa', null); out.push(JSON.parse(JSON.stringify(D)));       // it has the game's own already
          gcUse('lucia', 'cccccccc', null); out.push(JSON.parse(JSON.stringify(D)));       // the save has another
          console.log(JSON.stringify(out));''' % src], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        got = json.loads(r.stdout)
        self.assertEqual(got[0], {'garmentColour': {'lucia': {'aaaaaaaa': 'bbbbbbbb'}}})
        self.assertEqual((got[1], got[2][0]['newValue']), (1, 1))
        self.assertEqual((got[3], got[4]), ({}, {}))
        self.assertEqual(got[5], {'garmentColour': {'lucia': {'cccccccc': None}}})
        for x in ('gcCount(d.garmentColour) ? {garmentColour: {experimental: true', "'|gc' + stable(gcEdit(e.garmentColour))", '&& !gcCount(d.garmentColour)',
                  "garmentColour: 'Clothes and outfits'", 'gcNote(changes)'):
            self.assertIn(x, self.JS)
        self.assertEqual(self.JS.count('+ gcCount(d.garmentColour) +'), 1)

    def test_every_text_in_every_language(self):
        src = (WD / 'fabrics.js').read_text('utf-8')
        texts = {x for m in re.findall(r"export const (?:FAMILIES|KINDS) = Object\.freeze\(\{(.*?)\}\);", src, re.S) for x in re.findall(r"'([^']+)'", m)}
        self.assertEqual(len(texts), 21)
        texts |= {'Clothes colours', 'Colours of the clothes', 'Colours and patterns', 'Plain colours', 'Patterns', 'Colour or pattern', 'Which piece', 'The game’s own', 'Use this one',
                  'Take it off again', 'Any colour', 'Every kind', 'Kind', 'Pick a colour or a pattern to see it on the piece.', 'This colour is in your save.',
                  'Colours and patterns of clothes (Lucia)', 'Colours and patterns of clothes (Jason)', 'In the game a pattern can be bigger or smaller.',
                  'Picked. It goes into your save with Save edits, when an outfit in the save has this piece.',
                  'Your save has another colour on this piece that isn’t in this list. The view shows the game’s own.',
                  'Clothes from the shops always keep their colour. Many clothes that other characters wear can change it.', 'Show clothes that can', 'Can change colour'}
        texts |= set(re.findall(r"'(Nothing (?:Lucia|Jason) has on[^']+|Not fully tested yet\. Every outfit[^']+)'", src))
        a = self.JS.index('  const GC_LEFT ='); b = self.JS.index('  const gcNote', a)
        texts |= set(re.findall(r"'([^']{40,})'", self.JS[a:b]))
        texts.add(re.search(r"save_no_colour: '([^']+)'", self.JS)[1])
        self.assertGreater(len(texts), 45)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([x for x in sorted(texts) if not i18nlook.look(d, x)], [], f.name)


if __name__ == '__main__':
    unittest.main()
