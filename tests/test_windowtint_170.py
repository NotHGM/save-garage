"""1.70.0 (haze6671 on Discord: "i dont have the option?"): underglow, window tint and indicator tint for a player without
imported car files, and the windscreen's and the rear windows' tint each under its own name (they were swapped)."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

import nodescript

APP_JS = Path(__file__).resolve().parents[1] / 'ui' / 'app.js'
VIEWER_JS = APP_JS.with_name('viewer3d.js')
NODE = shutil.which('node')

PAGE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); assert.ok(i > 0 && j > i, a); return js.slice(i, j); };
const T = x => x, esc = String, PM_BADGE = '', ic = () => '', MMHQ = {game: null}, stPaintKind = () => '', stDoorKind = () => '', stDoorIs = () => false;
const mmHex = c => c, GE_FINISH_LAY = [], gaTidy = () => {}, stBuildOf = car => car.words || null, geSlots = () => SLOTS;
let SLOTS = [];
const PM = {}, pmStore = (f, car, make) => (make ? (PM[car.id] ||= {}) : PM[car.id] || {}), pmDropEmpty = () => {}, pmWrites = (f, car) => car.writes !== false;
const out = {};
eval(take('  const ST_LIGHT = [', '  function stLightList(s, car, M) {').replace(/^  const /gm, '  var ') + take('  function stLightM(s, car) {', '  // what the 3D view draws of them (look.tints)')
  + take('  function mmHqTints(words) {', "  // EXPCODES' FORK: BODY PAINT AS THE SAVE KEEPS IT"));
const W = h => parseInt(h, 16) >>> 0, label = Object.fromEntries(ST_LIGHT.flatMap(g => g[2]));
out.label = {gA: label.gA, gB: label.gB, gC: label.gC};
const by = {};
for (const x of Object.values(ST_BASIC.tint)) (by[x[0]] ||= []).push(x[2]);
out.counts = Object.fromEntries(Object.entries(by).map(([k, v]) => [k, v.length]));
out.neon = Object.keys(ST_BASIC.neon).length; out.kit = Object.keys(ST_BASIC.kit).length;
out.uniq = new Set([...Object.keys(ST_BASIC.tint), ...Object.keys(ST_BASIC.neon), ...Object.keys(ST_BASIC.kit)]).size;
out.kinds = ['19f49b7b', '01bc9c32', '256fe791', '7ea2cfd7', 'ca30c7b9', '12345678'].map(h => stLightKind(W(h)) || null);
out.names = [['gA', '19f49b7b'], ['gB', '01bc9c32'], ['gC', '256fe791'], ['ns', '7ea2cfd7'], ['gk', 'ca30c7b9'], ['gk', 'd8194106']].map(([k, h]) => stLightOpts(k).find(o => o[0] === W(h))?.[1]);
// the tints of a real car: 5% on the windscreen, 70% in front, 90% behind
out.car = mmHqTints(['19f49b7b', '01bc9c32', '256fe791'].map(W));
out.set = mmHqTints([W('d8194106')]);
// the game's own file, where a player has it, goes first
MMHQ.game = {tint: {1: ['gA', '010203', 'Own']}}; out.own = [stLightKind(1), stLightKind(W('19f49b7b')) || null, stLightOpts('gA').length]; MMHQ.game = null;
// a car of the plain studio: a pick goes on the record's words, a set takes the three tints' place
const s = {file: 'f'}, car = {id: 'v:1', kind: 'car', model: 'm', v: {key: '1'}, words: ['19f49b7b', '01bc9c32', '256fe791', 'aaaaaaaa']};
const hex = M => M.words.map(w => w.toString(16).padStart(8, '0'));
out.before = [hex(stLightM(s, car)), stGlass(s, car)];
stLightPick(s, car, 'gB', W('7e701807')); out.pick = [hex(stLightM(s, car)), stGlass(s, car), PM['v:1']['mg:lt:gB'].put, PM['v:1']['mg:lt:gB'].drop];
stLightPick(s, car, 'gk', W('ca30c7b9')); out.kitPick = [hex(stLightM(s, car)), stGlass(s, car)];
const rows = () => stLightUi(s, car, stLightM(s, car), sl => `[shop ${sl.slot}]`);
let h = rows();
out.rows = [...h.matchAll(/data-k="(\w+)"/g)].map(m => m[1]); out.fromSet = (h.match(/from the set/g) || []).length; out.bulbs = /Headlight bulbs: it sets/.test(h);
SLOTS = [{slot: 'light_tint_front'}, {slot: 'light_tint_rear'}]; h = rows();
out.shopRows = [...h.matchAll(/data-k="(\w+)"/g)].map(m => m[1]).filter(k => 'lf lr'.includes(k)).length + (h.match(/\[shop/g) || []).length;
SLOTS = [];
// a car without lamp tints of its own (GitHub #899): a pick from another car not saved yet goes, a saved one is swapped
const w = {file: 'f'}, wd = {id: 'v:2', kind: 'car', model: 'w', v: {key: '2'}, words: ['758f0146', 'aaaaaaaa']};
pmStore('f', wd, true)['mg:light_tint_rear'] = {from: 'pmp', slot: 'light_tint_rear', put: ['24de9186'], drop: ['758f0146'], mg: true};
stLightPick(w, wd, 'lr', W('ee04746f'));
out.lamp = [Object.keys(PM['v:2']), PM['v:2']['mg:lt:lr'].put, PM['v:2']['mg:lt:lr'].drop, hex(stLightM(w, wd))];
stLightPick(w, wd, 'lr', null);
out.lampOff = [PM['v:2']['mg:lt:lr'].put, hex(stLightM(w, wd))];
out.lampNames = [['lf', '23ec9125'], ['lf', '094b7189'], ['lr', '758f0146'], ['lr', '6d956233']].map(([k, h]) => stLightOpts(k).find(o => o[0] === W(h))?.[1]);
// headlight bulbs (15 for each of five lamp layouts): by the model, by the bulb the car has, none known
const c1 = {id: 'v:3', kind: 'car', model: 'afca1a4f', v: {key: '3'}, words: ['aaaaaaaa']}, c2 = {id: 'v:4', kind: 'car', model: 'x', v: {key: '4'}, words: ['9cce7afb']}, h1 = stLightUi(w, c1, stLightM(w, c1), () => '');
out.bulb = [stLightFor(stLightM(w, c1), 'hb').map(o => o[1]), /data-k="hb"/.test(h1), /Headlight bulbs: it sets/.test(h1), stLightFor(stLightM(w, c2), 'hb').map(o => o[3]), stLightNow(w, c2, stLightM(w, c2), 'hb').w === W('9cce7afb')];
const red = stLightFor(stLightM(w, c1), 'hb').find(o => o[1] === 'Red LEDs')[0]; stLightPick(w, c1, 'hb', red); out.bulbPick = [PM['v:3']['mg:lt:hb'].put, hex(stLightM(w, c1)), mmHqTints([red]).bulb];
out.bulbs15 = [Object.keys(ST_BASIC.bulb).length, Object.keys(ST_BASIC.fit).length, new Set(Object.values(ST_BASIC.fit)).size, Object.values(ST_BASIC.fit).every(f => f.size === 15), Object.keys(ST_BASIC.fit).every(m => /^[0-9a-f]{8}$/.test(m))];
out.locked = [stLightM(s, {...car, writes: false}), stGlass(s, {...car, writes: false})];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Tints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([NODE, '-e', PAGE, str(APP_JS)], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-3000:]
        cls.o = json.loads(r.stdout)

    def test_each_window_under_its_own_name(self):
        """The first tint is the windscreen's and the third the rear windows' (the game's sets name them in that order)."""
        self.assertEqual(self.o['label'], {'gA': 'Windscreen tint', 'gB': 'Front window tint', 'gC': 'Rear window tint'})
        self.assertEqual(self.o['car'], {'ws': 'f7f7f7', 'fs': '424242', 'rs': '0f0f0f', 'rw': '0f0f0f'})
        self.assertEqual(self.o['set'], {'ws': 'd6d6d6', 'fs': '424242', 'rs': '0f0f0f', 'rw': '0f0f0f'})
        self.assertEqual(self.o['names'][5], 'Windscreen 20%, front 70%, rear 90%')

    def test_the_words_without_imported_files(self):
        self.assertEqual(self.o['counts'], {'gA': 19, 'gB': 19, 'gC': 19, 'if': 14, 'ir': 13, 'lf': 14, 'lr': 13})
        self.assertEqual((self.o['neon'], self.o['kit']), (33, 20))
        self.assertEqual(self.o['uniq'], 111 + 33 + 20, 'no word twice')
        self.assertEqual(self.o['kinds'], ['gA', 'gB', 'gC', 'ns', 'gk', None])
        self.assertEqual(self.o['names'][:5], ['5% black', '70% black', '90% black', 'Hot Pink', 'Windscreen 5%, front 70%, rear 70%'])
        self.assertEqual(self.o['own'], ['gA', None, 1], 'imported files go first')

    def test_a_pick_in_the_plain_studio(self):
        self.assertEqual(self.o['before'], [['19f49b7b', '01bc9c32', '256fe791', 'aaaaaaaa'], '424242'])
        self.assertEqual(self.o['pick'], [['19f49b7b', '256fe791', 'aaaaaaaa', '7e701807'], '0f0f0f', ['7e701807'], ['01bc9c32']])
        self.assertEqual(self.o['kitPick'], [['aaaaaaaa', 'ca30c7b9'], '424242'])
        self.assertEqual(self.o['fromSet'], 3, 'the three tints say they come from the set')
        self.assertEqual(self.o['locked'], [None, ''], 'nothing for a car that can\'t be written')

    def test_lamp_tints_on_a_car_without_its_own(self):
        """GitHub #899: the Mod shop's lamp tints for a car that has no list of them, and off again."""
        self.assertEqual(self.o['lamp'], [['mg:lt:lr'], ['ee04746f'], ['758f0146'], ['aaaaaaaa', 'ee04746f']])
        self.assertEqual(self.o['lampOff'], [[], ['aaaaaaaa']])
        self.assertEqual(self.o['lampNames'], ['No tint', '90% black', '70% black', 'Red'])

    def test_headlight_bulbs(self):
        """The game's own bulbs for a player without imported car files: only those of the car's lamp layout."""
        names, row, intro, own, now = self.o['bulb']
        self.assertEqual(len(names), 15)
        self.assertEqual(names[:5] + names[-2:], ['Warm Halogen bulbs', 'Halogen bulbs', 'White Halogen bulbs', 'White LEDs', 'Cool White LEDs', 'Red LEDs', 'Yellow LEDs'])
        self.assertEqual((row, intro, now), (True, True, True))
        self.assertEqual(sorted(own), [0, 1, 2, 3, 14, 45, 48, 51, 54, 57, 60, 63, 66, 69, 72], 'the layout of the bulb the car has')
        put, words, colour = self.o['bulbPick']
        self.assertEqual((len(put), words, colour), (1, ['aaaaaaaa'] + put, 'ff1a1a'))
        self.assertEqual(self.o['bulbs15'], [75, 176, 5, True, True])

    def test_the_words_are_the_mod_shops(self):
        sys.path.insert(0, str(APP_JS.parents[1] / 'engine'))
        import garagemods as gm
        js = APP_JS.read_text(encoding='utf-8')
        for k, slot in (('lf', 'light_tint_front'), ('lr', 'light_tint_rear')):
            mine = re.search(r"put\('%s', LAMP[^,]*, '([0-9a-f ]+)'\)" % k, js).group(1).split()
            shop = {'%08x' % w for w in gm.words(gm.LISTS[slot])} - {'ef849027'}
            self.assertEqual(set(mine), shop, slot)
            order = ['No tint', '10%', '30%', '50%', '70%', '90%', 'Blue', 'Cyan', 'Green', 'Orange', 'Pink', 'Purple', 'Red', 'Yellow'][k == 'lr':]
            for w, n in zip(mine, order):
                self.assertIn(n.lower(), gm.NAME[int(w, 16)].lower(), w)

    def test_the_rows(self):
        self.assertEqual(self.o['rows'], ['nf', 'ns', 'nb', 'lf', 'lr', 'if', 'ir', 'gk', 'gA', 'gB', 'gC'])
        self.assertFalse(self.o['bulbs'], 'no word about a list that isn\'t there')
        self.assertEqual(self.o['shopRows'], 0, 'the Mod shop lists the lamp tints already')

    def test_the_plain_studio_has_the_lists(self):
        js = APP_JS.read_text(encoding='utf-8')
        ed = js[js.index('  function stEditor(s, plan) {'):js.index('  function geEditor(s, plan) {')]
        self.assertIn('else if (LM && ST.light) panel = stLightList(s, car, LM);', ed)
        self.assertIn('${LM ? stLightUi(s, car, LM, row)', ed)
        act = js[js.index('  function stAct(b) {'):]
        way = act[:act.index('stActHq(b); return; }')]
        self.assertNotIn("'st-light", way, 'its clicks stay in the plain studio, with its own Undo')
        self.assertIn("stChange(s, car, () => stLightPick(", act)

    def test_the_glass_takes_the_tint_over_its_own_picture(self):
        v = VIEWER_JS.read_text(encoding='utf-8')
        self.assertIn('diffuseColor = mix(diffuseColor, vec4(sgTintTo, 0.97), sgTint);', v)
        body = v[v.index('  setWindowTint(level = 0'):]
        body = body[:body.index('  setPaint(rgb')]
        self.assertTrue(re.search(r'g\.k\.value = k', body))
        self.assertIn('< low) return;', body, 'the lamps stay clear')


if __name__ == '__main__':
    unittest.main()
