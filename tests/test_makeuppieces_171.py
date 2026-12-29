# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0: blush, lips, eyeliner, eyeshadow and face tattoos as picks of their own in the Make-up panel (players on
Discord; the owner, 29 Dec 2026: "get stuff like this added to 1.71.0"). The game draws one kit of a kind, so a lipstick
takes another lipstick's place and leaves the eyeliner; face tattoos stay beside each other. The panel shows all of them
together, each kind in one of the strengths the game has. Also: Vicki's eyeliner has a place among the 23 entries now."""
import json
import pathlib
import re
import shutil
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import charlookshash as AH
import makeups
import nodescript
import test_charlooks_157 as CL
import i18nlook

try:
    import makeuppieces as MP
except ImportError:
    MP = None

ROOT = pathlib.Path(__file__).resolve().parents[1]
WD = ROOT / 'ui' / 'wardrobe'
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
NODE = shutil.which('node')
KINDS = ('blush', 'lips', 'liner', 'shadow')
TEXTS = ['Whole looks', 'Blush', 'Lips', 'Eyeliner', 'Eyeshadow', 'Face tattoos', 'No blush', 'No lipstick', 'No eyeliner', 'No eyeshadow', 'No tattoos',
         'See each make-up of the game on Lucia, from soft to bold.', 'Only the cheeks and the base. It goes together with a whole make-up.',
         'Only the lips. They go over a whole make-up.', 'Only the eyeliner. It goes over a whole make-up.', 'Only the eyeshadow. It goes over a whole make-up.',
         'Pick as many as you like. They all show together.', 'How strong', 'Use this tattoo', 'This tattoo is in your save.', 'Tattoo picked. It is written when you save.', 'One edit takes at most 32 of these. Save first, or take one out.',
         'Pick a tattoo to see it on Lucia’s face.', 'Not tested in the game yet. Tell us on Discord how it looks.', 'Picked for your save',
         'Not fully tested yet. One player says these stay on after sleeping and washing.',
         'Every place', 'Forehead', 'Right side', 'Left side', 'Chin', 'Whole face', 'Neck', 'Kind', 'Where',
         'Blush 3', 'Lips 12', 'Eyeliner 7', 'Eyeshadow 9', 'Tattoo 5', 'Forehead 4', 'Right side 4', 'Left side 4', 'Chin 4', 'Whole face 4', 'Neck 4',
         'Freckles', 'Freckles and moles', 'No freckles', 'The skin of a woman in the game with freckles on her face and moles on her body.', 'No picture yet',
         'Nobody has tried this on Lucia yet. If her skin turns red in the game, take it off again.', 'Use these freckles', 'The freckles are in your save.',
         'They can’t be shown on her face here yet.']


def held(b):
    return {k for k, _ in CL.kits(b, 'lucia', CL.LOOK)}


def put(b, *ks):
    return L.apply(b, {'experimental': True, 'lucia': {'custom': [{'part': 'overlay', 'hash': k} for k in ks]}})[0]


@unittest.skipUnless(MP, 'needs makeuppieces')
class Engine(unittest.TestCase):
    def test_kinds(self):
        seen = {}
        for kind, ks in MP.KINDS.items():
            for k in ks:
                self.assertNotIn(k, seen)
                seen[k] = kind
                self.assertRegex(k, '^[0-9a-f]{8}$')
                self.assertEqual(MP.KIND[k], kind)
        for k in list(seen)[::9]:
            self.assertEqual(AH.verdict('lucia', 'overlay', k)[0], 'ok', k)

    def test_one_of_a_kind_and_the_others_stay(self):
        b = CL.save()
        a = {k: sorted(MP.KINDS[k])[:2] for k in KINDS}
        whole, t = sorted(makeups.KITS)[:2], sorted(MP.KINDS['tattoo'])[:3]
        x = put(b, whole[0], *(a[k][0] for k in KINDS), *t)
        self.assertLessEqual({whole[0], *(a[k][0] for k in KINDS), *t}, held(x))
        y = put(x, a['lips'][1])
        self.assertIn(a['lips'][1], held(y))
        self.assertNotIn(a['lips'][0], held(y), 'one lipstick')
        self.assertLessEqual({whole[0], a['liner'][0], a['shadow'][0], a['blush'][0], *t}, held(y), 'the rest stays')
        z = put(y, whole[1])
        self.assertNotIn(whole[0], held(z))
        self.assertIn(a['lips'][1], held(z))

    def test_a_softer_make_up_takes_the_full_ones_place(self):
        soft = sorted(MP.KINDS['look'] - makeups.KITS)[0]
        full = sorted(makeups.KITS)[0]
        x = put(put(CL.save(), full), soft)
        self.assertIn(soft, held(x))
        self.assertNotIn(full, held(x))

    def test_they_have_a_place_and_go_back(self):
        b = CL.save()
        own = L.read(b)['characters']['lucia']['own']
        ks = [sorted(MP.KINDS[k])[0] for k in KINDS] + sorted(MP.KINDS['tattoo'])[:2]
        x = put(b, *ks)
        import featurelib as fl
        got = [L._kitid(e) for e in L.worn_state(fl.Save(x).text(L.LOOKS), 'lucia')['cache'][1]]
        self.assertLessEqual(set(ks), set(got))
        back = {k: v for k, v in own.items() if k in ('records', 'size', 'worn', 'barber', 'whole') and v is not None}
        back['hashes'] = [[k, 'overlay'] for k in ks]
        self.assertEqual(L.apply(x, {'experimental': True, 'lucia': {'restore': back}})[0], b)

    def test_looks_keep_their_own(self):
        """A lipstick known as make-up now would have been left out of 18 looks of the library that hold one."""
        n = sum(1 for p in L.library().values() for g in L.GROUPS for k, _ in p[g] if k in ('d86bd72a', 'ed6a773c', 'd7ecebfc'))
        self.assertGreaterEqual(n, 15)

    def test_freckles_go_in_together_and_out_again(self):
        b = CL.save()
        ks = set(MP.SKIN)
        self.assertEqual(len(ks), 3)
        self.assertFalse(ks & set(MP.KIND), 'none takes the place of another')
        lips = sorted(MP.KINDS['lips'])[0]
        x = put(b, *MP.SKIN, lips)
        self.assertLessEqual(ks | {lips}, held(x))
        self.assertLessEqual(held(b), held(x))
        import test_vicki23_170 as V
        self.assertLessEqual(ks, set(V.ids(x)[:L.CACHE_N]), 'the game keeps their drawing data')


@unittest.skipUnless(MP, 'needs makeuppieces')
class Vicki(unittest.TestCase):
    def test_her_eyeliner_has_a_place(self):
        """GitHub #488 ("makeup doesn't even appear"): d7ecebfc is her eyeliner, and stood behind the marks of the body."""
        import test_vicki23_170 as V
        for parts in (V.PARTS, V.PARTS + ['outfit']):
            got = V.ids(V.go(V.MS.save(), preset='vicki', parts=parts))[:L.CACHE_N]
            self.assertLessEqual({'d7ecebfc', 'a18db6f1', '4ddc4266'}, set(got), parts)


@unittest.skipUnless(NODE, 'needs Node')
class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([NODE, '--input-type=module', '-e', '''
const M = await import(%s), list = await import(%s);
let used = [], shown = [], now = {staged: [], saved: []};
const ctx = {bus: {emit() {}}, viewer: {camera() {}, makeup: async (k, o) => { shown.push([k, (o.layers || []).map(l => [l.url.split('/').pop().slice(0, 8), Math.round(l.alpha * 255)])]); return !!k; }},
  host: {experimental: () => true, makeupNow: () => now, makeupUse: async (k, all) => { used.push([k, all.length]); }, goTo() {}}};
const m = M.create(ctx, list), out = {P: list.PIECES, S: list.STRENGTHS, where: list.PLACES};
const P = list.PIECES, go = k => m.click({dataset: {wdxMkKind: k}}, null);
out.kinds = Object.keys(M.KINDS);
await m.show(P.look[3]); await go('lips'); out.lips = m.html(); await m.show(P.lips[4]); await m.show(P.lips[5]);
await go('tattoo'); out.tattoo = m.html(); await m.click({dataset: {wdxMk: P.tattoo[0]}}, null); await m.click({dataset: {wdxMk: P.tattoo[9]}}, null);
out.together = shown.at(-1); out.tfoot = m.html(); await m.click({dataset: {wdxMkAdd: ''}}, null);
await m.click({dataset: {wdxMk: P.tattoo[0]}}, null); out.one = shown.at(-1);
await go('liner'); const soft = Object.keys(list.STRENGTHS).find(k => P.liner.includes(k)); await m.show(soft); out.slider = m.html();
const el = {dataset: {wdxMkV: ''}, value: '0', setAttribute() {}, parentElement: {querySelector: () => null}};
globalThis.document = {activeElement: null};
out.took = m.input({target: el}, null); await new Promise(r => setTimeout(r, 200)); out.soft = [soft, shown.at(-1), m.kit()];
await m.click({dataset: {wdxMkAdd: ''}}, null); out.used = [...used];
await go('skin'); out.fr0 = m.html(); const was = JSON.stringify(shown.at(-1)[1]); await m.show(P.skin[0]); out.fr1 = m.html(); out.same = was === JSON.stringify(shown.at(-1)[1]);
await m.click({dataset: {wdxMkAdd: ''}}, null); out.frAdd = used.at(-1); now = {staged: ['bb2a5baa', '66cea497', '70a73b32'], saved: []}; out.fr2 = m.html();
await m.click({dataset: {wdxMkOut: ''}}, null); out.frOut = used.at(-1);
now = {staged: [P.shadow[2], P.tattoo[3]], saved: [P.lips[1]]}; const n = M.create(ctx, list); n.start(); out.opened = n.kit();
console.log(JSON.stringify(out));''' % tuple(json.dumps((WD / f).as_uri()) for f in ('makeup.js', 'makeup-list.js'))], capture_output=True, text=True, timeout=90)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_six_kinds_that_the_engine_knows(self):
        o = self.out
        self.assertEqual(o['kinds'], ['look', 'blush', 'lips', 'liner', 'shadow', 'skin', 'tattoo'])
        for kind, ids in o['P'].items():
            self.assertEqual(len(ids), len(set(ids)))
            if kind == 'skin':
                self.assertEqual(ids, [MP.SKIN[0]])
                continue
            for k in ids:
                self.assertEqual('look' if k in makeups.KITS else MP.KIND.get(k), kind, k)
                for x in o['S'].get(k, '').split():
                    v, kit = x.split(':')
                    self.assertTrue(0 < int(v) < 255, x)
                    self.assertEqual('look' if kit in makeups.KITS else MP.KIND.get(kit), kind, kit)
        self.assertEqual(set(o['where']), set(o['P']['tattoo']))

    def test_all_kinds_show_together(self):
        o = self.out
        P = o['P']
        self.assertEqual([x[0] for x in o['together'][1]], [P['tattoo'][0], P['tattoo'][9], P['look'][3], P['lips'][5]])   # one lipstick, over the rest
        self.assertEqual([x[0] for x in o['one'][1]], [P['tattoo'][9], P['look'][3], P['lips'][5]], 'pressed again it comes off')
        self.assertIn('data-wdx-mk-where', o['tattoo'])
        self.assertNotIn('data-wdx-mk-where', o['lips'])
        self.assertIn('Use this tattoo', o['tfoot'])

    def test_how_strong(self):
        o = self.out
        self.assertIn('data-wdx-mk-v', o['slider'])
        self.assertTrue(o['took'])
        soft, shown, kit = o['soft']
        v, k = o['S'][soft].split()[0].split(':')
        self.assertIn([soft, int(v)], shown[1], 'the picture fades')
        self.assertIn(k, kit.split('+'), 'and the kit is the one of that strength')
        self.assertEqual(o['used'][-1][0], k)

    def test_the_page_stages_the_kind(self):
        used = self.out['used']
        self.assertEqual(used[0][1], 1, 'a tattoo takes only itself out')
        self.assertEqual(used[-1][1], len(MP.KINDS['liner']))

    def test_freckles(self):
        o = self.out
        self.assertIn('They can’t be shown on her face here yet.', o['fr0'])
        self.assertIn('/t/none.webp', o['fr0'])
        self.assertNotIn('/t/bb2a5baa.webp', o['fr0'], 'there is no such picture')
        self.assertIn('No picture yet', o['fr0'])
        self.assertIn('Use these freckles', o['fr1'])
        self.assertIn('0xBB2A5BAA 0x66CEA497 0x70A73B32', o['fr1'])
        self.assertTrue(o['same'], 'her face in the view stays as it is')
        self.assertEqual(o['frAdd'], [list(MP.SKIN), 3])
        self.assertIn('Take it off again', o['fr2'])
        self.assertEqual(o['frOut'], ['', 3], 'all three come out')

    def test_what_is_picked_shows_when_the_editor_opens(self):
        P = self.out['P']
        self.assertEqual(self.out['opened'], '+'.join([P['tattoo'][3], P['shadow'][2], P['lips'][1]]))


class Page(unittest.TestCase):
    def test_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in TEXTS if not i18nlook.look(d, t)], [], f.stem)

    def test_find(self):
        row = re.search(r"\['Make-up and freckles in 3D'.*", APP)[0]
        for w in ('lips', 'eyeliner', 'face tattoo', 'moles'):
            self.assertIn(w, row)


if __name__ == '__main__':
    unittest.main()
