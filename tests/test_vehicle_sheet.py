# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Garage's Vehicle sheets: a vehicle's version and its handling set's numbers (garage.py _variant_view, _specs_view), and
the list the page builds from them (ui/app.js gaSheetData). Read only."""
import json
import re
import shutil
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import garage
import garagedrive
import nodescript  # noqa: E402
import standout

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


class Engine(unittest.TestCase):
    def test_a_known_version(self):
        (mh, preset), recipe = standout.offered()[0]
        parts = list(recipe['parts'])
        full = garage._variant_view(mh, preset, parts)
        self.assertEqual((full['name'], full['same'], full['id']), (recipe['name'], 100, '%08x' % preset))
        self.assertEqual(garage._variant_view(mh, preset, [])['same'], None)                 # no record: not known
        self.assertLess(garage._variant_view(mh, preset, parts[:len(parts) // 2])['same'], 100)

    def test_no_version_and_an_unknown_one(self):
        (mh, _), _r = standout.offered()[0]
        self.assertIsNone(garage._variant_view(mh, 0, [1]))
        self.assertIsNone(garage._variant_view(None, 5, [1]))
        self.assertEqual(garage._variant_view(mh, 0x12345678, [1]), {'id': '12345678', 'name': None, 'kind': None, 'same': None})

    def test_the_numbers_are_the_set_the_vehicle_is_on(self):
        a, b = list(garagedrive.SETS)[:2]
        hx = '%08x'
        got = garage._specs_view([{'model': hx % a, 'driveSet': hx % b}, {'model': hx % 1, 'driveSet': None}, {'model': None, 'driveSet': None}])
        self.assertEqual(set(got), {hx % a, hx % b})                                        # one it doesn't cover is left out
        self.assertEqual(got[hx % b]['top'], garagedrive.info(b)['top'])
        self.assertIn('G.specs?.[v.driveSet] || G.specs?.[v.model]', JS)


class Page(unittest.TestCase):
    def test_the_tab_is_wired(self):
        self.assertIn(": sub === 'sheet' ? gaSheets(s)", JS)
        self.assertIn("if (a.startsWith('ga-sheet-')) { gaSheetAct(a, b); return; }", JS)
        self.assertIn("if (a === 'ga-sheet-fold')", JS)
        self.assertIn('return stSheetUi(s, car) + (h ', JS[JS.index('  function stStatsUi('):])       # the studio's Car tab
        hq = JS[JS.index('  function stHandUiHq('):]
        hq = hq[:hq.index('\n  }\n')]
        self.assertIn('    return stSheetUi(s, car) + (rows ', hq)                                    # and the high-quality one's
        self.assertEqual(hq.count('stSheetUi('), 1)                                                  # once, not on every row

    def test_the_titles_are_translated(self):
        titles = re.findall(r"\['\w+', '([A-Z][^']+)'\]", JS[JS.index('const GA_SHEET_GROUPS'):JS.index('const GA_SHEET_SKIP')])
        self.assertGreaterEqual(len(titles), 8)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in [*titles, 'Vehicle sheets', 'Model and version', 'Protection and resistance', 'Level {0}, stacked ({1} parts)']:
                self.assertTrue(d.get(t), (f.stem, t))

    @unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
    def test_power_and_filled_numbers(self):
        grab = lambda a: JS[JS.index(a):JS.index('\n', JS.index(a))]
        js = 'const T = x => x;\n' + grab('  const gaFill =') + '\n' + grab('  const gaSheetHp =') + """
          console.log(JSON.stringify([gaFill('Stage {0} of {1}', 3, 4), gaSheetHp({torque: 900, rpm: 6500}), gaSheetHp({torque: 0, rpm: 1}), gaSheetHp(null)]));"""
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(r.stdout), ['Stage 3 of 4', 821, None, None], r.stderr)


GRAB = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const fn = n => { const i = src.indexOf('  function ' + n + '('); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); return src.slice(i, src.indexOf('\n', i) + 1).replace(/^\s*const /, 'var '); };
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class PicturesAndPicks(unittest.TestCase):
    def run_js(self, js):
        r = nodescript.run(['node', '-e', GRAB + js, str(ROOT / 'ui' / 'app.js')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_best_picture_and_the_configuration_of_a_version(self):
        out = self.run_js("""
          var S = {outfitArt: {items: {}}, models3d: {manifest: {carpics: {dir: 'D/', standouts: {'aa:01': 'aa/19', 'aa:02': 'aa/s02'}}}}}, gaCarKey = () => 'aa/4';
          eval(line('  const gaPhotoKey =') + line('  const gaPhotoId =') + line('  const gaPhotoOf =') + fn('gaVerPic') + fn('gaVerConfig'));
          const how = so => gaVerPic('aa', so, {variant: null})?.how, out = [how({preset: '01', image: 'p.webp'}), how({preset: '01'}), how({preset: '09'}), how(null)];
          S.outfitArt.items['carweb-aa-01'] = '/api/outfit-art/carweb-aa-01.webp?m=1'; out.push(how({preset: '01', image: 'p.webp'}));
          S.outfitArt.items['car-aa-01'] = '/api/outfit-art/car-aa-01.jpg?m=1'; out.push(how({preset: '01', image: 'p.webp'}));
          S.outfitArt.items['car-aa-01'] = 'javascript:alert(1)'; out.push(how({preset: '01', image: 'p.webp'}));
          out.push(gaVerConfig('aa', {preset: '01'}), gaVerConfig('aa', {preset: '02', config: null}), gaVerConfig('aa', null, {}));
          console.log(JSON.stringify(out));""")
        self.assertEqual(out, ['ps5', 'render', None, 'render', 'web', 'own', 'web', 19, None, 4])

    def test_two_vehicles_of_one_model_never_share_a_photo(self):
        out = self.run_js("""
          var S = {outfitArt: {items: {'car-68a5d1ef-13d7a18d': '/api/outfit-art/a.jpg', 'car-68a5d1ef-k00000001': '/api/outfit-art/b.jpg'}}};
          eval(line('  const gaPhotoKey =') + line('  const gaPhotoId =') + line('  const gaPhotoOf ='));
          const of = v => gaPhotoOf('68a5d1ef', gaPhotoId(v));
          console.log(JSON.stringify([of({key: '8b29fdc6', variant: {id: '13d7a18d', name: 'Burning Cypher'}}), of({key: '3b4a055e', variant: {id: '01cbdef4', name: 'Bareback Cypher'}}),
            of({key: '00000001', variant: null}), of({key: '00000002', variant: null}), of({key: '00000001'})]));""")
        self.assertEqual(out, ['/api/outfit-art/a.jpg', '', '/api/outfit-art/b.jpg', '', ''])   # the last: an older engine, version not known

    def test_the_catalogue_lists_every_vehicle_once_and_reads_its_own_parts(self):
        out = self.run_js("""
          var T = x => x, nf = {format: String}, gaClass = x => x, slotOf = () => null, GA_SHEET_PAGE = 100;
          var models = [{model: 'aa', label: 'Alpha', class: 'Coupes', trunk: 6, text: 'alpha'}, {model: 'bb', label: 'Tank', class: 'Military', text: 'tank'}], byId = new Map(models.map(m => [m.model, m]));
          var so = {model: 'aa', preset: '01', name: 'Pop Alpha', mmParts: '0000000100000002'};
          var G = {vehicles: [{guid: 'g1', model: 'aa', label: 'Alpha', where: 'garage', plate: 'X 1'}, {guid: 'g2', model: 'aa', label: 'Alpha', where: 'impound', variant: {id: '01', name: 'Pop Alpha'}}],
            editionCars: [], special: [{model: 'bb'}], policeLooks: [{id: 'p1', model: 'aa', label: 'Police Alpha', modelLabel: 'Alpha', config: 3}], perfWords: {'00000002': ['engine', 4]}};
          var S = {garage: {f: G}, ga: {}, models3d: {manifest: {carpics: {models: {aa: 'aa/5'}}, garage: {aa: {configs: {0: {parts: ['0a']}, 3: {parts: ['0b']}, 5: {parts: ['0c']}}}}}}};
          var art = [], gaArt16 = () => art, gaIndex = () => ({models, byId, standouts: new Map([['aa:01', so]])}), gpLooks = g => g.policeLooks, gpRowOf = () => ({policeRow: true}),
            D0 = {add: {}, replace: {}, remove: {}}, gaDraft = () => D0, gaStandout = () => null, gaLooseId = v => 'guid:' + v.guid, gaGoing = () => new Set();
          eval(line('  const WR_DERBY =') + line('  const gaArtName =') + line('  const gaHexes =') + line('  const gaSheetCars =') + line('  const gaSheetSet =') + fn('gaSheetAll') + fn('gaSheetPicks') + fn('gaSheetOut') + line('  const gaSheetEvery =') + fn('gaSheetCar') + fn('gaSheetList'));
          const s = {file: 'f'}, ids = set => { S.ga.sheetSet = set; return gaSheetList(s).map(x => x.id); }, out = {first: gaSheetSet(s)};
          for (const k of ['', 'mine', 'garage', 'add', 'police', 'special']) out[k || 'all'] = ids(k);
          S.ga.sheetQ = 'pop alpha'; out.found = ids(''); S.ga.sheetQ = '';
          const car = id => { const v = gaSheetCar(s, gaSheetAll(s).find(x => x.id === id)); return [v.cfg, v.mods.words, v.variant?.name ?? null, v.perf?.engine ?? null, !!v.key, !!v.modEdit]; };
          out.cars = [car('cat:add:aa'), car('cat:police:p1'), car('cat:special:aa:01'), car('cat:add:bb')];
          S.ga.sheetCfg = {'cat:add:aa': '0'}; out.picked = car('cat:add:aa')[1];
          art = [{model: 'aa', preset: 'art-07', name: 'Artist Some One', wrap: ['00000007']}]; delete G._sheets; S.ga.sheetCfg = {}; out.special2 = ids('special'); out.art = car('cat:art:aa:art-07');
          G.vehicles[0].spotId = 'a:0'; D0.remove = {'a:0': {}}; D0.add = {'s:a:0': {uid: 3, model: 'bb', spot: 'a:0'}}; out.edit = ids('mine'); out.takes = gaSheetOut(s, G.vehicles[0]).by.id; out.stays = gaSheetOut(s, G.vehicles[1]);
          D0.remove = {}; D0.add = {}; D0.replace = {'a:0': {spot: 'a:0', model: 'bb'}}; out.repl = [ids('garage'), gaSheetOut(s, G.vehicles[0]).by.id];
          console.log(JSON.stringify(out));""")
        # the vehicle that takes a spot in this edit is in the list, and the one it takes it from is last
        self.assertEqual((out['edit'], out['takes'], out['stays']), (['pick:3', 'g2', 'g1'], 'pick:3', None))
        self.assertEqual(out['repl'], [['rep:a:0', 'g1'], 'rep:a:0'])
        self.assertEqual(out['special2'], ['cat:add:bb', 'cat:special:aa:01', 'cat:art:aa:art-07'])       # an artist's wrap is a version too
        self.assertEqual(out['art'], ['5', ['0c', '00000007'], 'Some One Alpha', 0, False, False])        # its model as it comes, and the wrap
        self.assertEqual(out['first'], 'mine')
        self.assertEqual((out['mine'], out['garage'], out['add']), (['g1', 'g2'], ['g1'], ['cat:add:aa', 'cat:add:bb']))
        self.assertEqual((out['police'], out['special']), (['cat:police:p1'], ['cat:add:bb', 'cat:special:aa:01']))
        self.assertEqual(out['all'], ['g1', 'g2', 'cat:add:aa', 'cat:add:bb', 'cat:police:p1', 'cat:special:aa:01'])     # the tank once
        self.assertEqual(out['found'], ['g2', 'cat:special:aa:01'])
        self.assertEqual(out['cars'], [['5', ['0c'], None, 0, False, False], [3, ['0b'], None, 0, False, False],
                                       [None, ['00000001', '00000002'], 'Pop Alpha', 4, False, False], [None, [], None, None, False, False]])
        self.assertEqual(out['picked'], ['0a'])

    def test_add_to_my_garage_takes_the_first_spot_the_vehicle_may_have(self):
        out = self.run_js("""
          var spot = (id, index, car) => ({id, index, car: car ? {} : null, open: !car}), exp = true, max = 9;
          var garages = [{kind: 'safehouse', cap: 1, prop: {}, spots: [spot('s0', 0)]}, {kind: 'garage', cap: 2, prop: {inGame: false}, spots: [spot('n0', 0), spot('n1', 1)]}, {kind: 'garage', cap: 3, prop: {}, spots: [spot('g0', 0, true), spot('g1', 1), spot('g2', 2)]}];
          for (const q of garages) for (const o of q.spots) o.garage = q;
          var byId = new Map([['aa', {model: 'aa'}], ['sp', {model: 'sp', special: true}]]), g = {add: {}, seq: 0}, S = {ga: {}, garage: {f: {}}}, gaIndex = () => ({byId}), gaExpOn = () => exp, gaDraft = () => g, gaTidy = () => {};
          var gaPlan = () => ({garages}), gaVehicles = () => 0, gaStandoutGarage = q => q.kind === 'garage', gaSpotOrder = q => [...Array(q.cap).keys()], gaSpotFor = () => garages[0].spots[0], gaClassSpecial = () => false, gaPickable = () => true;
          var gaPut = (g, a) => { a.uid = ++g.seq; g.add['s:' + a.spot] = a; return a; }, gaAdd = (f, model) => !!gaPut(g, {model, spot: 's0'});
          eval(fn('gaSheetSoSpot')); eval(fn('gaSheetPut')); eval(fn('gaSheetAddWhy')); var T = x => x, nf = {format: String}; Object.assign(S.garage.f, {maxVehicles: 40});
          const s = {file: 'f'}, why = () => [gaSheetAddWhy(s, {so: true}), gaSheetAddWhy(s, {art: true})].map(x => x.slice(0, 22)), so = {model: 'aa', so: {model: 'aa', preset: '01'}}, art = {model: 'aa', art: {preset: 'art-07', wrap: ['07']}}, put = x => { g = {add: {}, seq: 5}; const p = gaSheetPut(s, x); return p && [p.spot, p.standout || p.mods?.livery || '']; };
          const out = {so: put(so), art: put(art), plain: put({model: 'aa'}), special: put({model: 'sp'}), look: put({model: 'aa', look: {}}), called: put({...so, so: {...so.so, called: true}})};
          S.ga.replaceFor = {}; out.replacing = put(so); S.ga.replaceFor = null; exp = false; out.noExp = [put(so), put(art), put({model: 'aa'})]; out.whyExp = why(); exp = true; out.whyOk = why();
          for (const o of garages[2].spots) { o.car = {}; o.open = false; } out.full = put(so); out.whyFull = why(); gaVehicles = () => 40; out.whyLimit = why(); console.log(JSON.stringify(out));""")
        self.assertEqual((out['so'], out['art'], out['plain']), (['g1', '01'], ['s0', '07'], ['s0', '']))   # a standout only in a standard garage the game has
        self.assertEqual([out[k] for k in ('special', 'look', 'called', 'replacing', 'full')], [None] * 5)    # its own section says what to choose or do
        self.assertEqual(out['noExp'], [None, None, ['s0', '']])
        # the button's own check agrees: it goes where the add would give nothing, and says why
        self.assertEqual(out['whyOk'], ['', ''])
        self.assertEqual(out['whyFull'], ['No free spot in a stan', ''])
        self.assertEqual(out['whyExp'], ['Standout vehicles are '] * 2)
        self.assertEqual(out['whyLimit'], ['The phone lists at mos'] * 2)

    def test_a_pick_goes_through_the_mod_shops_own_functions(self):
        out = self.run_js("""
          var S = {ga: {ge: {}}}, exp = false, calls = [], gaExpOn = () => exp, T = x => x, toast = m => calls.push(m), geCar = () => ({id: S.ga.ge.sel});
          var geSelect = e => calls.push(['slot', e.dataset.geSlot, e.value]), stLightPick = (s, c, k, w) => calls.push(['kind', c.id, k, w]);
          eval(fn('gaSheetPick'));
          const v = {key: 'k1', modEdit: true}, s = {file: 'f'};
          gaSheetPick(s, v, 's:spoiler', 'ab'); exp = true; gaSheetPick(s, {...v, modEdit: false}, 's:spoiler', 'ab');
          gaSheetPick(s, v, 's:spoiler', 'ab'); gaSheetPick(s, v, 'k:pPc', '7'); gaSheetPick(s, v, 'k:nf', '');
          console.log(JSON.stringify(calls));""")
        self.assertEqual(out, [['slot', 'spoiler', 'ab'], ['kind', 'v:k1', 'pPc', 7], ['kind', 'v:k1', 'nf', None]])   # nothing without Experimental


class ActiveVehicles(unittest.TestCase):
    def test_a_vehicle_that_leaves_is_read_only(self):
        act = JS[JS.index('  async function gaSheetAct('):JS.index('  // ---- COLOURS OF SPECIAL VEHICLES')]
        self.assertRegex(act, r"gaSheetOut\(s, v\) && \['ga-sheet-ed', 'ga-sheet-pick', 'ga-sheet-ver'\]")
        self.assertIn('gaSheetHtml(s, v, !v.cat && !out && !v.rep)', JS)

    def test_a_pick_closes_its_list_and_can_be_undone(self):
        act = JS[JS.index("if (a === 'ga-sheet-pick') {"):]
        act = act[:act.index('\n    }\n')]
        self.assertIn("S.ga.sheetEd = '';", act)
        self.assertIn("act: 'ga-sheet-undo'", act)


if __name__ == '__main__':
    unittest.main()
