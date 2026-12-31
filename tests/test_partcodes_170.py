# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Car Editor Studio, More: PART CODE (a part added, removed or replaced by its 8-character code, in a box that also searches
the car's slots, parts and codes) and PARTS WITH NO KNOWN SLOT (the record's parts no data gives a slot, folded).

The case it was made for: a '19 Buffalo whose police bull bar showed 2 lights on top instead of 6. The two kits are parts
no list on the page has, so one could not be changed for the other.

Checked here:
- in Node.js, on the page's own code (the rest of the page stubbed as tests/test_garage_studioparity_157.py does): where
  the sections are; what the search finds; a code whose slot is known is the same edit as picking it in its list (the Mod
  shop's pick, the car's list saved as words, a merge) and takes the slot's old part out; a code nothing names goes on or
  off by itself; what is refused; one Undo step; nothing written with Experimental off;
- on the shipped data: no part is in two slots, and the bull bar kits are still in no list;
- in the engine: the page's edit changes that one word of the record."""
import json
import pathlib
import re
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine'))
import garage  # noqa: E402
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)
import test_garage_studiolists_157 as SL  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = ROOT / 'ui' / 'app.js'
BUFFALO = '36f2d2cf'

PREFIX = SL.SCRIPT[:SL.SCRIPT.index('eval(take("  // ---- EXPCODES\' FORK: CAR EDITOR STUDIO"')]


def _swap(a, b):
    global PREFIX
    assert PREFIX.count(a) == 1, a
    PREFIX = PREFIX.replace(a, b)


# the '19 Buffalo, with made-up parts but for the kits: a bull bar, the 2-light kit, a part only another car's list has
# (suspension), one nothing names and the tracker's
_swap("const pmGarage = () => ({aabbccdd: {}, '11223344': {}, '55667788': {}});", """const GV = {mods: {'0000ab01': {slot: 'ab00ab00'}}, configs: {0: {parts: ['0000ab02'], slots: {ab00ab00: '0000ab02'}}}, slotNames: {}};
const G0 = {'36f2d2cf': GV, '11223344': {mods: {'000000f1': {slot: '7057084c'}}, configs: {}, slotNames: {'7057084c': 'bullbars'}}}, pmGarage = () => G0;
const mmDonors = () => new Map([['000000f1', '11223344']]), PM_NEVER = new Set(['499debec']);
const GE_REAR_NONE = 'ef849027', stLightKind = () => null, pmWords = (c, src, m) => ({put: [m.part], drop: c.v.mods.words.filter(w => w === '000000e1')});""")
_swap("const geSource = () => ({gv: null});", "const geSource = c => (c.model === '36f2d2cf' ? {gv: GV} : {gv: null});")
_swap("const geCars = () => { const out = [car, car2];", """SLOTS['36f2d2cf'] = [{slot: 'bullbars', label: 'Bull bar', options: ['000000e1', '000000e2'], stock: [], nullable: true}];
const buf = {id: 'v:00000009', kind: 'car', model: '36f2d2cf', label: "'19 Buffalo", where: 'Garage', v: {key: '00000009', modEdit: true,
  mods: {words: ['000000E1', '6f5e90cb', '5a5a0001', 'deadbe01', '499debec'], slots: {bullbars: {part: '000000e1'}}}}};
const geCars = () => { const out = [car, car2, buf];""")
# a '19 Buffalo being added: its edits are kept with the add (a.mm), as the page's own pmStore keeps them
_swap("const geCars = () => { const out = [car, car2, buf];", """const ADD = {model: '36f2d2cf', record: 'donor'};
draft.add = {n1: ADD};
const addc = {id: 'a:n1', kind: 'add', ak: 'n1', a: ADD, model: '36f2d2cf', label: "'19 Buffalo", where: 'To add'};
const geCars = () => { const out = [car, car2, buf, addc];""")
_swap("const gePicks = (file, c) => c.kind", "const gePicks = (file, c) => c.kind === 'add' ? c.a.mods || {} : c.kind")
_swap("const pmStore = (file, c, make) => { if", "const pmStore = (file, c, make) => { if (c.kind === 'add') { if (make) c.a.mm ||= {}; return c.a.mm || {}; } if")
_swap("const pmWrites = (f, c) => c.kind", "const pmWrites = (f, c) => c.kind === 'add' || c.kind")
_swap("const stBuildOf = car => (car.kind", "const stBuildOf = car => (car.kind === 'add' ? ['000000e1', '6f5e90cb'] : car.kind")
_swap("const joaat = t =>", "eval(take('  function mmFlat(set) {', \"  // EXPCODES' FORK: an added car's Mod-shop picks\").replace('function mmFlat', 'globalThis.mmFlat = function'));\nconst joaat = t =>")

SCRIPT = PREFIX + r"""
eval(take("  // ---- EXPCODES' FORK: CAR EDITOR STUDIO", '  function geEditor(s, plan) {') + `
  const s = {file: 'f'};
  SD.state = 'ok';
  SD.d = {format: 'save-garage-studio-cars/1', slots: {'7057084c': 'bullbars'}, names: {'000000e3': 'Police bar', '000000f1': 'Hellfire bar', '5a5a0002': 'Low springs'}, fit: {},
    cars: {'36f2d2cf': {o: {bullbars: ['000000e1', '000000e2', '000000e3'], doors: ['0000000d']}, n: []},
      '11223344': {o: {bullbars: ['000000f1'], suspension: ['5a5a0001', '5a5a0002']}, n: []}}};
  EXP = true;
  S.ga.ge.sel = 'v:00000009';
  stAct({dataset: {act: 'st-enter', car: 'v:00000009'}});
  const act = (a, d = {}) => stAct({dataset: {act: a, ...d}, querySelector: () => null}), add = t => { ST.code = t; act('st-code-add'); }, del = t => { ST.code = t; act('st-code-del'); };
  const said = () => ST.codeMsg.lines.map(x => x[0]).join(' | '), refused = () => ST.codeMsg.lines.map(x => x[1]);
  const mm = () => draft.mm['00000009'] || {}, sent = () => mmFlat(mm()), undo = () => act('st-undo');
  const more = () => { ST.cat = 'more'; ST.slot = ''; return stEditor(s, {}); };
  const rows = h => Object.fromEntries([...h.matchAll(/data-act="st-part-open" data-id="([^"]+)" class="([^"]*)"><span class="st-row-n">([^]*?)<\\/span>\\s*<span class="st-row-v" data-no-i18n>([^]*?)<\\/span>/g)].map(m => [m[1], [m[3], m[4].replace(/<[^>]+>/g, ''), m[2].includes('is-changed')]]));

  // PLACES: Other parts, the parts with no known slot folded under it, Part code, then More tools. No example code
  const find = q => { ST.code = q; const x = more(); ST.code = ''; return x; };
  let h = more(), at = ['Other parts', 'data-act="st-loose"', 'data-st-code', 'More tools'].map(x => h.indexOf(x));
  assert.ok(at.every((x, i) => x > (at[i - 1] ?? 0)), String(at));
  assert.ok(!/2a49069d/i.test(h)); assert.ok(!h.includes('All parts')); assert.deepEqual(rows(h), {});
  ST.cat = 'body'; assert.ok(!/data-st-code|data-act="st-loose"/.test(stEditor(s, {})));
  // the fold: closed, it only says how many; open, each code has Remove, but for the tracker's
  assert.match(h, /data-act="st-loose" aria-expanded="false">[^]*?Parts with no known slot<\\/span><span class="st-only">2 · Experimental/); assert.ok(!h.includes('deadbe01'));
  act('st-loose'); h = more(); assert.match(h, /data-act="st-loose" aria-expanded="true"/);
  assert.match(h, /<code data-no-i18n>deadbe01<\\/code>[^]*?data-act="st-code-del" data-w="deadbe01"/);
  assert.match(h, /<code data-no-i18n>499debec<\\/code>/); assert.ok(!h.includes('data-w="499debec"'));
  act('st-loose'); assert.ok(!more().includes('deadbe01'));
  // not before the lists are read: every part would have no known slot
  { const d = SD.d; SD.d = null; SD.state = 'wait'; h = find('bull'); assert.ok(!h.includes('data-act="st-loose"')); assert.match(h, /Looking up this car/); SD.d = d; SD.state = 'ok'; }

  // BULL BAR LIGHTS has a row in Other parts, right after Bull bar, and only on a car that can have them
  const own = h => [...h.matchAll(/data-act="st-open" data-slot="([^"]+)"/g)].map(m => m[1]);
  assert.deepEqual(own(h = more()), ['bullbars', 'lights_bullbar']);
  assert.match(h, /data-slot="lights_bullbar">[^]*?Bull bar lights[^]*?Experimental · Not shown in 3D[^]*?2 lights on top/);
  S.ga.ge.sel = car.id; assert.ok(!own(more()).includes('lights_bullbar')); S.ga.ge.sel = 'v:00000009';

  // THE SEARCH: by slot, part or code, every slot the car has: the Mod shop's, the car's lists, the 3D data's, the kits, and
  // a slot only the record has a part in; and the parts with no known slot
  assert.deepEqual(stParts(s, buf).map(x => x.sl.slot).sort(), ['ab00ab00', 'bullbars', 'doors', 'lights_bullbar', 'suspension']);
  let r = rows(find('bull bar')); assert.deepEqual(r, {bullbars: ['Bull bar', 'Option 1 000000e1', false], lights_bullbar: ['Bull bar lights', '2 lights on top 6f5e90cb', false]});
  assert.deepEqual(rows(find('door')).doors, ['Doors', 'Factory', false]); assert.deepEqual(rows(find('6F5E')), {lights_bullbar: r.lights_bullbar});
  r = rows(find('suspens')); assert.equal(r.suspension[0], 'Suspension'); assert.match(r.suspension[1], /5a5a0001$/);
  assert.match(find('deadbe'), /data-act="st-code-del" data-w="deadbe01"/); assert.match(find('zzz'), /No part matches/);
  // whole codes: the slots they go in, with the part there now, also for parts that are not on the car
  assert.deepEqual(rows(find('2a49069d, 0x000000E3')), {bullbars: ['Bull bar', 'Option 1 000000e1', false], lights_bullbar: ['Bull bar lights', '2 lights on top 6f5e90cb', false]});
  assert.match(find('deadbe09'), /deadbe09: not on this car, and no slot is known for it/);

  // THE CASE: the 6-light kit in, the 2-light one out, one Undo step
  add('2a49069d');
  assert.deepEqual(sent(), {put: ['2a49069d'], drop: ['6f5e90cb']});
  assert.equal(said(), 'Added: 2a49069d (Bull bar lights), in place of 6f5e90cb.'); assert.equal(ST.code, '');
  assert.deepEqual(rows(h = more()), {}); assert.match(h, /class="st-row st-row-2 is-changed" data-act="st-open" data-slot="lights_bullbar">[^]*?6 lights on top/);
  const byCode = JSON.stringify(mm());
  undo(); assert.deepEqual(mm(), {}); assert.equal(ST.codeMsg, null);
  // the same from its list, which also has None
  act('st-open', {slot: 'lights_bullbar'}); ST.cat = 'more'; h = stEditor(s, {});
  for (const n of ['None', '2 lights on top', '4 lights on top', '6 lights on top']) assert.ok(h.includes('>' + n + '<'), n);
  act('st-chpick', {slot: 'lights_bullbar', p: '2a49069d'}); assert.equal(JSON.stringify(mm()), byCode);
  act('st-close-list'); undo(); assert.deepEqual(mm(), {});
  // Remove takes an unsaved code back, then the saved one off
  add('2a49069d'); del('2A49069D'); assert.deepEqual(mm(), {}); assert.match(said(), /back to 6f5e90cb/);
  del('0x6f5e90cb'); assert.deepEqual(sent(), {put: [], drop: ['6f5e90cb']});
  assert.deepEqual(rows(find('bull bar lights')).lights_bullbar, ['Bull bar lights', 'None', true]);
  add('6f5e90cb'); assert.deepEqual(mm(), {});

  // a part the Mod shop sells is the shop's own pick; one only the car's full list has is saved as words, and takes the
  // pick's place; another car's is a merge. Each time the slot ends with one part
  add('000000e2'); assert.deepEqual(draft.mods['00000009'], {bullbars: '000000e2'}); assert.deepEqual(mm(), {});
  add('000000e3'); assert.equal(draft.mods['00000009'], undefined); assert.deepEqual(sent(), {put: ['000000e3'], drop: ['000000e1']});
  add('000000f1'); assert.deepEqual(sent(), {put: ['000000f1'], drop: ['000000e1']}); assert.equal(Object.values(mm())[0].from, '11223344');
  assert.deepEqual(rows(find('hellfire')).bullbars, ['Bull bar', 'Hellfire bar 000000f1', true]);
  add('000000e1'); assert.deepEqual(mm(), {}); assert.equal(draft.mods['00000009'], undefined);
  // out of a look with several parts only the slot's own part goes
  draft.mm['00000009'] = {'kit:x:1': {from: 'x', kit: '1', put: ['000000f1', 'deadbe05'], drop: []}};
  add('000000e3'); assert.deepEqual(sent(), {put: ['deadbe05', '000000e3'], drop: ['000000e1']});
  draft.mm = {};
  // a slot the car has no list of its own for: the other cars' parts, and the saved one comes off
  act('st-part-open', {id: 'suspension'}); h = stEditor(s, {}); assert.match(h, /These are the parts other cars have in it/); assert.match(h, /Low springs/);
  act('st-chpick', {slot: 'suspension', p: '5a5a0002'}); assert.deepEqual(sent(), {put: ['5a5a0002'], drop: ['5a5a0001']});
  // with nothing typed, the edit waiting in a slot no section shows is in sight under the box
  act('st-close-list'); assert.deepEqual(rows(more()), {suspension: ['Suspension', 'Low springs 5a5a0002', true]}); draft.mm = {};
  // another car's part saved in one of the car's own lists comes off for a pick of that list
  buf.v.mods.words[0] = '000000f1'; buf.v.mods.slots.bullbars.part = '000000f1';
  act('st-chpick', {slot: 'bullbars', p: '000000e3'}); assert.deepEqual(sent(), {put: ['000000e3'], drop: ['000000f1']});
  buf.v.mods.words[0] = '000000E1'; buf.v.mods.slots.bullbars.part = '000000e1'; draft.mm = {};

  // codes nothing names: on or off by themselves, several at once in one Undo step
  let n = ST.hist.length;
  add('deadbe02, 0xDEADBE03'); assert.deepEqual(sent(), {put: ['deadbe02', 'deadbe03'], drop: []}); assert.equal(ST.hist.length, n + 1); assert.match(said(), /No slot is known/);
  h = more(); assert.match(h, /deadbe02<\\/code><small>Added, not saved yet/);
  del('deadbe02'); act('st-code-del', {w: 'deadbe01'}); assert.deepEqual(sent(), {put: ['deadbe03'], drop: ['deadbe01']});
  h = more(); assert.match(h, /deadbe01<\\/code><small>Comes off when you save<\\/small><\\/span><button type="button" class="st-chip" data-act="st-code-add" data-w="deadbe01">/);
  act('st-code-add', {w: 'deadbe01'}); assert.deepEqual(sent(), {put: ['deadbe03'], drop: []}); draft.mm = {};

  // refused, with nothing changed: not a code (all of them), on already, not there, the tracker, nothing typed
  n = ST.hist.length;
  for (const [t, f, why] of [['deadbe02 bullbar', add, /Not a part code: bullbar/], ['6f5e90cb', add, /already on this car/], ['deadbe09', del, /not on this car/], ['499debec', del, /tracker/], ['499debec', add, /tracker/], ['  ', add, /Type a part code first/]]) {
    f(t); assert.match(said(), why); assert.deepEqual(refused(), [true]); assert.deepEqual(draft.mm['00000009'] || {}, {}, t);
  }
  assert.equal(ST.hist.length, n);
  // Experimental off, or a car that is only tried on: the box is greyed out and says why, and a click does nothing
  // (the search still works)
  EXP = false; h = find('bull bar'); assert.match(h, /data-act="st-code-add" disabled/); assert.match(h, /Turn on Experimental/); assert.equal(Object.keys(rows(h)).length, 2); assert.ok(!/data-st-code[^>]*disabled/.test(h));
  add('2a49069d'); assert.deepEqual(draft.mm['00000009'] || {}, {}); EXP = true;
  buf.v.modEdit = false; h = more(); assert.match(h, /data-act="st-code-del" disabled/); add('2a49069d'); assert.deepEqual(draft.mm['00000009'] || {}, {});
  buf.v.modEdit = true;

  // a car being added: the same box, its codes kept with the add, and Undo and Redo take them off and put them back
  S.ga.ge.sel = 'a:n1'; ST.hist = []; ST.fut = [];
  add('2a49069d'); const kept = JSON.stringify(ADD.mm); assert.deepEqual(mmFlat(ADD.mm), {put: ['2a49069d'], drop: ['6f5e90cb']}); assert.equal(ST.hist.length, 1);
  assert.deepEqual(rows(find('bull bar lights')).lights_bullbar, ['Bull bar lights', '6 lights on top 2a49069d', true]);
  undo(); assert.equal(ADD.mm, undefined); act('st-redo'); assert.equal(JSON.stringify(ADD.mm), kept);
  console.log('ok');
`);
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Behaviour(unittest.TestCase):
    def test_in_node(self):
        r = nodescript.run(['node', '-e', SCRIPT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:] + r.stdout[-2000:])
        self.assertIn('ok', r.stdout)


class Names(unittest.TestCase):
    def test_no_name_is_taken(self):
        """app.js is one scope: a second function of the same name replaces the first without an error, all over the page."""
        app = UI.read_text('utf-8')
        start = app.index('  // ---- PART CODE (More).')
        names = re.findall(r'^  (?:function|const) (\w+)', app[start:app.index('  // borrowed fitment of the same kind', start)], re.M)
        self.assertIn('stCodeUi', names)
        for n in names:
            self.assertEqual(len(re.findall(r'^  (?:async )?(?:function|const|let) %s\b' % n, app, re.M)), 1, n)


class Data(unittest.TestCase):
    KITS = {'6f5e90cb', '4ecdcfa6', '2a49069d'}

    @classmethod
    def setUpClass(cls):
        cls.app = UI.read_text('utf-8')
        cls.cars = json.loads((ROOT / 'ui' / 'studio' / 'studio-cars.json').read_text('utf-8'))['cars']

    def test_a_part_has_one_slot(self):
        slot = {}
        for c in self.cars.values():
            for sl, words in c['o'].items():
                for w in words:
                    self.assertEqual(slot.setdefault(w, sl), sl, w)
        # with a list of their own in the data the hand-made one can go
        self.assertFalse(self.KITS & set(slot))

    def test_kits_name_known_cars(self):
        block = self.app[self.app.index('const ST_KIT_NAMES'):self.app.index('function stG3Slots')]
        for model in ('36f2d2cf', '57a536c6', '734c5e50', 'e1b7c320', '17b17bf8'):
            self.assertIn(model, block)
            self.assertIn(model, self.cars)

    def test_the_engine_swaps_the_one_word(self):
        words = [0x81f4a060, 0x6f5e90cb, 0xbae6a806]
        sw = garage._swap_spec({'put': ['2a49069d'], 'drop': ['6f5e90cb']})
        got, rows = garage._swap_changes({'model': BUFFALO, 'words': words, 'slots': {}}, sw)
        self.assertEqual((got, rows), ([0x81f4a060, 0x2a49069d, 0xbae6a806], []))


if __name__ == '__main__':
    unittest.main()
