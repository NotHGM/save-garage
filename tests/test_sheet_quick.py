# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Quick set-up on a vehicle's sheet: a button offers only an option of the vehicle's own lists, the highest stage where
there are several, and a part an earlier save wrote is known again (ui/app.js QK, qkPicks, qkSaved, qkUnsave)."""
import json
import re
import shutil
import unittest
from pathlib import Path

import nodescript
import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import garagemods

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CODE = JS[JS.index('  const QK_TYRE = {'):JS.index('  const qkCur = (s, car, info, sl) =>')]
STUDIO = ROOT / 'ui' / 'studio' / 'studio-cars.json'


@unittest.skipUnless(shutil.which('node') and STUDIO.exists(), 'needs Node.js and the studio data')
class Picks(unittest.TestCase):
    def run_js(self, body, **data):
        js = '''const SD = {d: JSON.parse(require('fs').readFileSync(process.argv[1], 'utf8'))}, D = %s, S = {garage: D.garage || {f: {}}};
const byId = new Map(Object.entries(D.cls || {}).map(([k, c]) => [k, {class: c}])), gaIndex = () => ({byId}), geName = (f, w) => (D.names || {})[w] ?? null;
const geSlots = (f, m) => (D.slots || {})[m] || [], stExtraSlots = (s, car) => { const own = new Set(geSlots('f', car.model).map(x => x.slot)); return Object.entries(SD.d.cars[car.model]?.o || {}).filter(([k]) => !own.has(k)).map(([slot, options]) => ({slot, options, extra: true})); };
const stHmvData = () => D.hand ? D.hand : null, stHmvKinds = () => Object.keys(D.hand?.kinds || {}), pmWrites = () => true, stHmvName = w => D.hand?.words[w]?.[2] || null;
let store = D.store || {}; const pmStore = () => store, pmDropEmpty = () => {};
%s
console.log(JSON.stringify((() => {%s})()));''' % (json.dumps(data), CODE, body)
        r = nodescript.run(['node', '-e', js, str(STUDIO)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_every_model_gets_only_its_own_options(self):
        slots, names, cls = {}, {}, {}
        for mh, m in garage.MODELS.items():
            h = garage.fl.hexid(mh); cls[h] = m.get('class') or ''
            rows = garagemods.slots(mh)
            if rows:
                slots[h] = [{'slot': k, 'options': [garage.fl.hexid(w) for w in d['options']]} for k, d in rows.items()]
                names.update({garage.fl.hexid(w): garagemods.NAME[w] for d in rows.values() for w in d['options'] if w in garagemods.NAME})
        got = self.run_js('''const out = {bad: [], n: 0, cars: 0, kinds: {}};
for (const m of Object.keys(D.cls)) { const car = {model: m, kind: 'add'}; out.cars++;
  for (const q of QK) for (const p of qkPicks({file: 'f'}, car, q[4])) { if (p.sl.hand) { out.bad.push([m, 'hand']); continue; } out.n++; (out.kinds[q[0]] ||= new Set()).add(m);
    const own = [...geSlots('f', m), ...stExtraSlots({}, car)].filter(x => x.slot === p.sl.slot);
    if (own.length !== 1 || !own[0].options.includes(p.w) || !(q[4].tyre ? /^tyres/.test(p.sl.slot) : q[4].some(w => w[0] === p.sl.slot))) out.bad.push([m, q[0], p.w]); } }
for (const k in out.kinds) out.kinds[k] = out.kinds[k].size; return out;''', slots=slots, names=names, cls=cls)
        self.assertEqual(got['bad'], [])
        self.assertGreater(got['n'], 1000)
        self.assertLess(got['kinds']['winch'], got['cars'] // 4)             # few vehicles take one, and only those show it
        # torque, intake, ride height and brakes are on parked cars only: none for a vehicle being added
        self.assertLessEqual(set(got['kinds']), set(re.findall(r"^    \['(\w+)', '(?:fast|tough|tyre|use)'", CODE, re.M)))

    def test_a_tyre_brings_the_grip_the_game_pairs_it_with(self):
        hand = json.loads((ROOT / 'ui' / 'studio' / 'studio-handling.json').read_text('utf-8'))
        pairs = re.findall(r"\['([0-9a-f]{8})', '([0-9a-f]{8})'\]", CODE[CODE.index('const QK_TYRE = {'):CODE.index('const QK_REAR')])
        self.assertGreater(len(pairs), 20)
        self.assertEqual([g for _, g in pairs if hand['words'][g][0] != 'traction'], [])
        slots = {'m': [{'slot': 'tyres', 'options': ['e00aa295', '56544852']}]}
        garage = {'f': {'vehicles': [{'model': 'm', 'mods': {'words': ['ff4219f8', '390a5705', '11111111']}}]}}
        run = lambda car, k: self.run_js("return qkPicks({file: 'f'}, %s, {tyre: '%s'}).map(p => p.w)" % (car, k), slots=slots, hand=hand, garage=garage)
        self.assertEqual([hand['words'][w][2][:8] for w in run("{model: 'm', kind: 'car'}", 'race')[1:]], ['Track 3A'])
        self.assertEqual(run("{model: 'm', kind: 'car'}", 'sport'), [])                 # the game never gives this model that grip
        level = lambda k: self.run_js("return qkPicks({file: 'f'}, {model: 'm', kind: 'car'}, QK.find(q => q[0] === '%s')[4]).map(p => p.w)" % k, slots=slots, hand=hand, garage=garage)
        self.assertEqual((level('t160'), level('t120')), (['390a5705'], []))             # only the torque the model takes
        self.assertEqual(run("{model: 'm', kind: 'add'}", 'race'), ['e00aa295'])        # a grip type only on a parked car
        self.assertEqual(run("{model: 'm', kind: 'car'}", 'dirt'), [])                  # none of its own: nothing, never a tyre of another car

    def test_the_strongest_bumpers(self):
        slots = {'m': [{'slot': 'bumper_f', 'options': ['b', 't', 'a']}, {'slot': 'bumper_r', 'options': ['o', 'w']}]}
        names = {'b': 'Double Bash Bar', 't': 'Tall Off-Road Bumper', 'a': 'Aggressive Off-Road Bumper', 'o': 'Off-Road Bumper', 'w': 'Welded Off-Road Bumper'}
        self.assertEqual(self.run_js("return qkPicks({file: 'f'}, {model: 'm'}, QK.find(q => q[0] === 'bump')[4]).map(p => p.w)", slots=slots, names=names), ['a', 'w'])

    def test_the_highest_stage(self):
        slots = {'m': [{'slot': 'engine', 'options': ['a', 'b', 'c']}]}
        self.assertEqual(self.run_js("return qkPicks({file: 'f'}, {model: 'm'}, QK[0][4]).map(p => p.w)", slots=slots,
                                     names={'a': 'Engine Upgrade Stage 2', 'b': 'Engine Upgrade Stage 4', 'c': 'Engine Upgrade Stage 1'}), ['b'])

    def test_a_locked_slot_is_left_alone(self):
        slots = {'m': [{'slot': 'towing', 'options': ['w']}]}
        car = "{model: 'm', kind: 'car', v: {mods: {slots: {towing: {locked: true}}}}}"
        self.assertEqual(self.run_js("return qkPicks({file: 'f'}, %s, [['towing', /Winch/]])" % car, slots=slots, names={'w': 'Winch'}), [])

    def test_a_part_saved_before(self):
        sl = "{slot: 'tyres', options: ['t1', 't2'], extra: true}"
        store = {'saved': {'saved': True, 'put': ['t2', 'x'], 'drop': ['t1']}}
        self.assertEqual(self.run_js('return qkSaved({}, {}, %s)' % sl, store=store), 't2')
        self.assertEqual(self.run_js('qkUnsave({}, {}, %s); return store' % sl, store=store), {'saved': {'saved': True, 'put': ['x'], 'drop': []}})


class From(unittest.TestCase):
    def test_a_look_is_named_only_when_it_is_known(self):
        code = JS[JS.index('  function gaLookFrom(s, v) {'):JS.index('  function gaLookCard(s, v) {')]
        self.assertIn('!xs.some(x => x.model === v.model)', code)              # a design made for this model too is no copy
        self.assertIn("paintFrom()[paintSig(s, car)]", code)                   # the note, never a guess from the colours
        act = JS[JS.index('  function gcAct(a, b) {'):]
        self.assertIn("if (on('p')) paintNote(s, car, so);", act[:act.index('\n  }\n')])


class CleanLook(unittest.TestCase):
    def test_every_way_to_put_a_look_on_clears_the_one_before(self):
        part = lambda a, b: JS[JS.index(a):JS.index(b, JS.index(a))]
        self.assertIn("lookClear(s, car);\n", part("  function wrGive(s, car, x, w, what = 'all') {", "\n  }\n"))
        act = part('  function gcAct(a, b) {', '\n  }\n')
        self.assertLess(act.index("what !== 'r' && lookClear(s, car)"), act.index('lookPaint(s, car'))
        self.assertLess(act.index('lookPaint(s, car'), act.index("gcWrap(s, car, so)"))
        self.assertIn('if (!on) lookClear(s, car); wrWear(', JS)

    def test_only_the_finishes_that_cover_the_paint(self):
        rx = re.search(r'const LOOK_PANEL = /(.+?)/;', JS)[1]
        names = {k for m in garage.MODELS for k in (garagemods.slots(m) or {}) if k.startswith('respray_')}
        on = {n for n in names if re.search(rx, n)}
        self.assertLessEqual({'respray_ext_bonnet', 'respray_ext_bumper_f', 'respray_ext_bumper_r', 'respray_ext_roof'}, on)
        self.assertEqual({n for n in on if not n.startswith('respray_ext_') or 'trim' in n}, set())


class WayBack(unittest.TestCase):
    def test_every_panel_can_be_taken_back(self):
        back = JS[JS.index('  function qkBack(s, v, k, how, go'):]
        back = back[:back.index('\n  }\n')]
        self.assertIn('QK_ALL[i.slice(1)][1]', back)                           # Undo takes back what an "all" button put on
        self.assertIn("/^tyres/.test(sl.slot) || sl.hand === 'traction') continue;", back)      # never a vehicle without tyres
        act = JS[JS.index("    if (a.startsWith('ga-sheet-qk')) {"):]
        self.assertIn("a === 'ga-sheet-qk-undo' || a === 'ga-sheet-qk-factory'", act[:act.index("    if (a === 'ga-sheet-wraps')")])

    def test_the_other_arrow_takes_a_ride_height_back(self):
        pairs = re.search(r'const QK_PAIRS = (\[.+\]);', JS)[1]
        self.assertEqual(json.loads(pairs.replace("'", '"')), [['low', 'high'], ['lowFront', 'highFront'], ['lowRear', 'highRear']])
        self.assertIn('if (q?.no && o?.on && !o.fixed)', JS)


class Texts(unittest.TestCase):
    def test_every_language(self):
        block = JS[JS.index('  // ---- QUICK SET-UP'):JS.index('  // the studio\'s own cards: the bars of the game')]
        texts = {'Quick set-up', 'Care', 'Toughness', 'Equipment', 'Underglow', 'Rear', 'Full performance', 'Full toughness', 'Repair', 'Wash', 'Fill up', 'Wrap copied from', 'Paint copied from', 'The old wrap and part finishes came off first.', 'Back to what the save has.', 'Takes off the parts of this category.', 'Takes it back to the normal height.', 'Essentials', 'Accordion', 'Tabs'} | set(re.findall(r"^    \['\w+', '(?:fast|tough|tyre|use)', '[\w-]+', '([^']+)'", block, re.M)) | set(re.findall(r"'([A-Z][^']{28,})'", block))
        self.assertGreater(len(texts), 26)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if not d.get(t)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
