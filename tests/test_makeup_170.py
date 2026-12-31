# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0: the Make-up panel of the 3D Wardrobe (asked for on Discord: "I wanna know what it looks like before applying
it") and the HD textures button. The engine's list (makeups.py) and the page's (ui/wardrobe/makeup-list.js) hold the same
kits, each with its two pictures and the game's drawing data; one make-up takes another's place in the look and Put back
gives the file back byte for byte; the overlay is drawn on the head only, in the part of the face the pictures cover."""
import json
import pathlib
import re
import shutil
import struct
import unittest

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import charlookshash as AH
import makeups
import nodescript
import test_charlooks_157 as CL

ROOT = pathlib.Path(__file__).resolve().parents[1]
WD = ROOT / 'ui' / 'wardrobe'
ART = ROOT / 'ui' / 'art' / 'makeup'
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
NODE = shutil.which('node')

LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json'))}
# the English of the two panels, sentence by sentence
STRINGS = [
    'HD textures', 'Make-up', 'Light and fast, for phones and older computers.', 'Good pictures that load quickly.',
    'HD textures and the full models.', 'Takes longer to load.', 'The sharpest skin, fabric and hair there is.',
    'Loads the most.', 'HD textures are off.', 'Pick High to turn them on.', 'HD textures are on.', 'Make-up {0}',
    'No make-up', 'Salon', 'Take it off again', 'Make-up {0} is picked for your save.',
    'Pick a make-up to see it on Lucia’s face.', 'This make-up couldn’t be shown.', 'Pick it again.', 'Use this make-up',
    'Picked. It goes into your save with Save edits.',
    'This make-up is in your save.', 'Not fully tested yet. Players saw it in the game, but it can go away after sleeping.',
    'See each make-up of the game on Lucia, from soft to bold.', 'Make-up picked.', 'It is written when you save.', 'Masks and glasses are hidden while you look.',
]


def js_list():
    s = (WD / 'makeup-list.js').read_text('utf-8')
    ids = lambda name: re.findall(r'\b[0-9a-f]{8}\b', re.search(name + r'[ :=]+(?:Object\.freeze|list)\((.*?)\)', s, re.S)[1])  # noqa: E731
    return ids('look'), ids('SALON')


def pieces():
    """1.71.0: every piece the panel shows, {kind: ids}."""
    s = (WD / 'makeup-list.js').read_text('utf-8')
    s = s[s.index('PIECES'):s.index('MAKEUPS')]
    return {k: re.findall(r'\b[0-9a-f]{8}\b', b) for k, b in re.findall(r'^  (\w+): list\((.*?)\),?$', s, re.S | re.M) if k != 'skin'}   # the skin marks have no picture


def webp(p):
    """(width, height, has alpha) of a WebP file."""
    b = p.read_bytes()
    kind = b[12:16]
    if kind == b'VP8X':
        return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little'), bool(b[20] & 16)
    if kind == b'VP8L':
        v = struct.unpack('<I', b[21:25])[0]
        return 1 + (v & 0x3fff), 1 + (v >> 14 & 0x3fff), bool(v >> 28 & 1)
    return struct.unpack('<HH', b[26:30]) + (False,)


def node(script):
    r = nodescript.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=90)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])


class Lists(unittest.TestCase):
    def test_same_kits(self):
        ks, salon = js_list()
        self.assertEqual(len(ks), len(set(ks)))
        self.assertLessEqual(set(makeups.KITS), set(ks))       # 1.71.0: with the three camouflage ones
        self.assertEqual(set(ks) - set(makeups.KITS), {'789290fc', '860e5f28', '9f36917c'})
        self.assertLessEqual(set(salon), set(ks))

    def test_every_kit_is_a_make_up_with_drawing_data(self):
        for k in makeups.KITS:
            self.assertEqual(AH.verdict('lucia', 'overlay', k)[0], 'ok', k)
            self.assertEqual(AH.verdict('jason', 'overlay', k)[0], 'other_body', k)
            self.assertEqual(AH.verdict('lucia', 'tattoo', k)[0], 'wrong_part', k)
            self.assertIn(k, L.CUSTOM_CACHE)
            self.assertEqual(AH.where_of(k)['category'], makeups.CATEGORY)

    def test_pictures(self):
        ps = pieces()
        ks = [k for l in ps.values() for k in l]
        for k in ks:
            n = 640 if k in ps['tattoo'] else 896
            self.assertEqual(webp(ART / f'{k}.webp'), (n, n, True), k)
            self.assertEqual(webp(ART / 't' / f'{k}.webp')[:2], (160, 160), k)
        self.assertEqual(webp(ART / 't' / 'none.webp')[:2], (160, 160))
        self.assertEqual({p.stem for p in ART.glob('*.webp')}, set(ks), 'no picture without a card')
        self.assertLess(sum(p.stat().st_size for p in ART.rglob('*.webp')), 15 << 20)


class InTheLook(unittest.TestCase):
    def test_one_at_a_time_and_back(self):
        b = CL.save()
        first, second = sorted(makeups.KITS)[:2]
        own = L.read(b)['characters']['lucia']['own']
        put = lambda b, k: L.apply(b, {'experimental': True, 'lucia': {'custom': [{'part': 'overlay', 'hash': k}]}})[0]  # noqa: E731
        held = lambda b: {k for k, _ in CL.kits(b, 'lucia', CL.LOOK)} & makeups.KITS                                     # noqa: E731
        x = put(b, first)
        self.assertEqual(held(x), {first})
        y = put(x, second)
        self.assertEqual(held(y), {second}, 'the game draws one make-up')
        self.assertIn(second, {L._kitid(e) for e in L.worn_state(L.fl.Save(y).text(L.LOOKS), 'lucia')['cache'][1]})
        back = {k: v for k, v in own.items() if k in ('records', 'size', 'worn', 'barber', 'barberColour', 'whole') and v is not None}
        back['hashes'] = [[first, 'overlay'], [second, 'overlay']]
        self.assertEqual(L.apply(y, {'experimental': True, 'lucia': {'restore': back}})[0], b)


@unittest.skipUnless(NODE, 'needs Node')
class OnTheFace(unittest.TestCase):
    def test_overlay_on_the_head_only(self):
        out = node('''
const L = await import(%s), THREE = await import(%s);
const face = L.faceUniforms(THREE), U = L.pieceUniforms(THREE), out = {};
for (const [k, name] of [['head', 'x/shader00_379efcef'], ['body', 'x/shader00_210fbc6a']]) {
  const m = new THREE.MeshStandardMaterial({name}); const root = new THREE.Group(); root.add(new THREE.Mesh(new THREE.BufferGeometry(), m));
  L.patchTree(THREE, root, U, {base: true, face});
  const sh = {uniforms: {}, vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader};
  m.onBeforeCompile(sh);
  out[k] = {has: sh.fragmentShader.includes('sgMakeup'), map: sh.fragmentShader.includes('#include <map_fragment>'), same: sh.uniforms.sgMakeupOn === face.sgMakeupOn, key: m.customProgramCacheKey()};
}
out.box = L.FACE_BOX; out.off = face.sgMakeupOn.value;
console.log(JSON.stringify(out));''' % (json.dumps((WD / 'viewer-look.js').as_uri()), json.dumps((ROOT / 'ui/vendor/three/build/three.module.min.js').as_uri())))
        self.assertTrue(out['head']['has'] and out['head']['map'] and out['head']['same'])
        self.assertFalse(out['body']['has'])
        self.assertNotEqual(out['head']['key'], out['body']['key'], 'the two shaders are compiled apart')
        self.assertEqual(out['box'], [64 / 1024, 0, 896 / 1024], 'the pictures cover this part of the 1024 px face')
        self.assertEqual(out['off'], 0)

    def test_panel(self):
        out = node('''
const M = await import(%s), list = await import(%s);
let used = [], shown = [], exp = false, now = {staged: '', saved: ''};
const ctx = {bus: {emit() {}}, viewer: {camera() {}, makeup: async (k, o) => { shown.push([k, o.url]); return !!k; }},
  host: {experimental: () => exp, makeupNow: () => now, makeupUse: async (k, all) => { used.push([k, all.length]); now = {staged: k, saved: ''}; }, goTo() {}}};
const m = M.create(ctx, list), out = {};
out.empty = m.html();
await m.show('9f50f269'); out.off = m.html();
await m.click({dataset: {wdxMkAdd: ''}}, null); out.refused = [...used];
exp = true; out.on = m.html();
await m.click({dataset: {wdxMkAdd: ''}}, null); out.picked = m.html();
await m.click({dataset: {wdxMkOut: ''}}, null);
await m.show('nonsense'); out.none = m.kit(); out.used = used; out.shown = shown;
console.log(JSON.stringify(out));''' % tuple(json.dumps((WD / f).as_uri()) for f in ('makeup.js', 'makeup-list.js')))
        n = 77 + 212                               # 1.71.0: with their softer strengths
        self.assertEqual(out['empty'].count('data-wdx-mk="'), 77 + 1)
        self.assertIn('Pick a make-up to see it on Lucia’s face.', out['empty'])
        self.assertIn('data-wdx-mk-add', out['off'])           # 1.71.0: pressed with the options off, it asks once by itself
        self.assertNotIn('data-wdx-mk-exp', out['off'])
        self.assertEqual(out['refused'], [], 'No to the question: nothing goes into the save')
        self.assertIn('data-wdx-mk-add', out['on'])
        self.assertIn('Not fully tested yet.', out['on'])
        self.assertIn('data-wdx-mk-out', out['picked'])
        self.assertEqual(out['used'], [['9f50f269', n], ['', n]])
        self.assertTrue(out['shown'][0][1].endswith('art/makeup/9f50f269.webp'))
        self.assertEqual(out['none'], '')


class OnThePage(unittest.TestCase):
    def test_buttons_beside_lighting(self):
        s = (WD / 'lighting.js').read_text('utf-8')
        self.assertIn('data-wdx-lt-own="hd"', s)
        self.assertIn('<span class="wdx-lt-t">HD textures</span>', s)
        self.assertIn('data-wdx-lt-own="makeup"', s)
        self.assertIn('ctx.setQuality?.(t.dataset.wdxLtQ)', s)
        self.assertIn('ctx.setQuality = choice =>', (WD / 'index.js').read_text('utf-8'))

    def test_staged_through_custom_hash(self):
        self.assertIn("makeupUse: (kit, all, tattoo) => onCharLooks('cl-ah-add'", APP)
        self.assertIn("y.part === (b.ahMakeup ? 'overlay' : 'piece')", APP)

    def test_every_word_in_every_language(self):
        self.assertEqual(len(LANGS), 16)
        for lang, d in LANGS.items():
            self.assertEqual([x for x in STRINGS if not d.get('strings', d).get(x)], [], lang)
        src = ''.join((WD / f).read_text('utf-8') for f in ('lighting.js', 'makeup.js')) + APP
        for x in STRINGS:
            self.assertIn(x.split('{0}')[0], src, x)


class Freckles(unittest.TestCase):
    """sir_galahad172 and others on Discord: "we need the hash for the freckles". Three of the make-ups have them."""
    def test_marked_in_the_panel(self):
        s = (WD / 'makeup-list.js').read_text('utf-8')
        ids = re.findall(r"'([0-9a-f]{8})'", s[s.index('export const FRECKLES'):])
        self.assertEqual(len(ids), 3)
        self.assertTrue(set(ids) <= set(js_list()[0]))
        self.assertIn('<span class="wdx-mk-s">Freckles</span>', (WD / 'makeup.js').read_text('utf-8'))
        self.assertIn('.wdx .wdx-mk-s + .wdx-mk-s {', (WD / 'lighting.css').read_text('utf-8'))

    def test_find_leads_there(self):
        self.assertIn("['Make-up and freckles in 3D', [W_EDIT, W_WD, 'Outfit editor'], 'freckles", APP)
        for lang, d in LANGS.items():
            for k in ('Freckles', 'Make-up and freckles in 3D', 'Open the Wardrobe, then press Make-up.'):
                self.assertTrue(d.get(k), (lang, k))


@unittest.skipUnless(NODE, 'node is not installed')
class NothingOverTheFace(unittest.TestCase):
    """28 Dec 2026: with the panel opened while the clothes still loaded, a bandana came back over the face, under the line
    "Masks and glasses are hidden while you look". What the panel hides stays hidden when the outfit is dressed again."""
    def test_a_later_dress_keeps_it_hidden(self):
        v = (WD / 'viewer.js').read_text('utf-8')
        dress = v[v.index('  async function dress(pieces = []) {'):]
        want = dress[dress.index('    want = '):dress.index('    if (!base')]
        veil = v[v.index('  function veil(id, on) {'):v.index('  function setHidden(id, hidden) {')]
        out = node("""
const HEX8 = /^[0-9a-f]{8}$/, veiled = new Set(); let want = [];
const setHidden = (id, h) => { const p = want.find(x => x.id === id); if (p) p.hidden = !!h; };
%s
const dress = pieces => { const seen = new Set(); %s return want.map(p => p.hidden); };
const outfit = [{id: 'cb02bf1c'}, {id: '4fd5cabd', hidden: true}, {id: '2b2a5e7a'}], out = [];
veil('cb02bf1c', true); out.push(dress(outfit)); veil('cb02bf1c', false); out.push(want.map(p => p.hidden), dress(outfit));
console.log(JSON.stringify(out));""" % (veil, want))
        self.assertEqual(out, [[True, True, False], [False, True, False], [False, True, False]])

    def test_both_panels_use_it(self):
        for f in ('makeup.js', 'hairs.js'):
            s = (WD / f).read_text('utf-8')
            self.assertIn('v?.veil?.(p.id, true)', s, f)
            self.assertIn('v?.veil?.(id, false)', s, f)


if __name__ == '__main__':
    unittest.main()
