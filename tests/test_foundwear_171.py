# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Found hats and glasses (1.71.0, experimental, foundwear.py; asked for on Discord): the wardrobe's Found Headwear and
Found Eyewear are read, take other characters' hats and glasses, and nothing else of the save changes."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import nodescript  # noqa: E402
import synth  # noqa: E402
import app  # noqa: E402
import featurelib as fl  # noqa: E402
import foundwear as F  # noqa: E402
import i18nlook  # noqa: E402
import savedit  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
LUCIA, JASON = 3221225474, 3221225475
HATS, GLASSES, RECENT, TRUNK = 0x7f201a24, 0x8a5f032a, 0x851ebbd3, 0x59ae9b2a
NICOLE, COWBOY, ANDRES = 'eac31894', '097046ae', '02faf2ab'      # her glasses; a hat for Lucia; a hat for Jason
OWN = '12345678'                                                  # one no list of this app knows


def signed(h):
    return h - (1 << 32) if h >> 31 else h


def ten(who, cat, *kits):
    return [(who, cat, int(k, 16)) for k in kits] + [(who, cat, 0)] * (10 - len(kits))


def save(rows, key='$0x49c1a68a'):
    recs = [{'$0x3e226822': w, '$0x91e5dfe8': signed(c), '$0x063fa3f2': signed(k)} for w, c, k in rows]
    sec = {'$0x24d043f2': {'$0xe20d2759': {'$0x45a134ec': {key: recs, '$0x3614fa8b': []}}}}
    return synth.container([(F.SEC, json.dumps(sec, separators=(',', ':')).encode()), (0x11111111, b'{"a":1}')])


def rows(b):
    return [tuple(r[:3]) for r in F._rows(fl.Save(b).text(F.SEC))[1]]


RECENTS = [(LUCIA, RECENT, 0x0faf09fa), (LUCIA, RECENT, 0), (LUCIA, RECENT, 0)]
HERS = ten(LUCIA, GLASSES, OWN)
HIS = [(JASON, TRUNK, 0x90000001)] * 5
SAVE = save(RECENTS + HERS + HIS)


def pick(**who):
    return {'experimental': True, **who}


class Engine(unittest.TestCase):
    def refused(self, edit, code, b=SAVE):
        with self.assertRaises(fl.FeatureError) as e:
            F.apply(b, edit)
        self.assertEqual(str(e.exception), code)
        return e.exception

    def test_read(self):
        c = F.read(SAVE)
        self.assertEqual(c['characters'], {'lucia': {'hats': [], 'glasses': [OWN]}, 'jason': {'hats': [], 'glasses': []}})
        self.assertEqual(c['places'], 10)

    def test_a_list_that_is_there(self):
        out, log = F.apply(SAVE, pick(lucia={'glasses': [OWN, NICOLE]}))
        self.assertEqual(F.read(out)['characters']['lucia']['glasses'], [OWN, NICOLE])
        self.assertEqual(rows(out), rows(save(RECENTS + ten(LUCIA, GLASSES, OWN, NICOLE) + HIS)))
        self.assertEqual(fl.Save(out).secs[1], fl.Save(SAVE).secs[1])
        self.assertEqual([(x['character'], x['part'], x['from'], x['to']) for x in log], [('lucia', 'glasses', 1, 2)])
        self.assertEqual(F.apply(out, pick(lucia={'glasses': [OWN, NICOLE]})), (out, []))
        back, _ = F.apply(out, pick(lucia={'glasses': [OWN]}))
        self.assertEqual(fl.Save(back).secs, fl.Save(SAVE).secs)

    def test_lists_the_character_has_not_got_yet(self):
        out, _ = F.apply(SAVE, pick(lucia={'hats': [COWBOY]}, jason={'hats': [ANDRES]}))
        self.assertEqual(rows(out), rows(save(RECENTS + HERS + ten(LUCIA, HATS, COWBOY) + HIS + ten(JASON, HATS, ANDRES))))
        out, _ = F.apply(save(HIS), pick(lucia={'hats': [COWBOY]}))                      # nothing of hers: before his
        self.assertEqual(rows(out), rows(save(ten(LUCIA, HATS, COWBOY) + HIS)))
        out, _ = F.apply(save([]), pick(jason={'hats': [ANDRES]}))
        self.assertEqual(F.read(out)['characters']['jason']['hats'], [ANDRES])

    def test_emptied(self):
        out, _ = F.apply(SAVE, pick(lucia={'glasses': []}))
        self.assertEqual(rows(out), rows(save(RECENTS + ten(LUCIA, GLASSES) + HIS)))

    def test_refusals(self):
        self.assertEqual(self.refused(pick(jason={'hats': [COWBOY]}), 'not_offered').detail, COWBOY)     # made for Lucia
        self.refused(pick(lucia={'hats': [NICOLE]}), 'not_offered')                                       # glasses, no hat
        self.refused(pick(lucia={'hats': [OWN]}), 'not_offered')                                          # in her other list
        self.refused({'lucia': {'hats': [COWBOY]}}, 'experimental_off')
        many = [k for k, _ in F.catalogue()['lucia']['hats'][:11]]
        for bad in (many, [COWBOY, COWBOY], ['00000000'], [COWBOY.upper()], COWBOY, [7]):
            self.refused(pick(lucia={'hats': bad}), 'bad_request')
        for edit in (pick(), pick(lucia={'masks': []}), pick(lucia=[]), pick(roxy={'hats': []}), []):
            self.refused(edit, 'bad_request')

    def test_another_layout(self):
        for b in (save(HERS[:9]), save(HERS[:5] + HIS + HERS[5:]), save(HERS, key='$0x49c1a68b')):
            self.refused(pick(lucia={'glasses': [NICOLE]}), 'layout_changed', b)
            with self.assertRaises(fl.FeatureError):
                F.read(b)

    def test_catalogue(self):
        c = F.catalogue()
        self.assertIn([NICOLE, 'Square glasses (worn by Nicole)'], c['lucia']['glasses'])
        for who in c:
            for part, least in (('hats', 90), ('glasses', 150)):
                self.assertGreater(len(c[who][part]), least)
                self.assertTrue(all(name for _, name in c[who][part]))

    def test_the_save_button(self):
        edit = pick(lucia={'glasses': [OWN, NICOLE]})
        self.assertEqual(app.patch_edits({'foundWear': edit})['foundWear'], edit)
        with self.assertRaises(ValueError):
            app.patch_edits({'foundWear': ['lucia']})
        out, log = savedit.apply(SAVE, {'foundWear': edit})
        self.assertEqual(F.read(out)['characters']['lucia']['glasses'], [OWN, NICOLE])
        self.assertTrue(any(x.get('feature') == 'foundwear' for x in log))

    def test_the_browser_editor_may_ask(self):
        self.assertTrue({'/api/found-wear', '/api/garment-colours'} <= app.WEBEDIT_ALLOW)


class Page(unittest.TestCase):
    def run_js(self, body):
        a = JS.index('  const FWR = {list')
        js = '''const S = {items: {f: {foundWear: {places: 10, names: {}, characters: {lucia: {hats: [], glasses: ['%s']}, jason: {hats: [], glasses: []}}}}}, wd: {who: 'lucia'}, slot: 1, tab: 'x'};
const D = {}, slotOf = () => ({file: 'f'}), draftOf = () => D, wdRender = () => {}, $ = () => null, gnLocal = () => '', T = x => x, whoName = w => w;
%s
const press = (act, part, id) => onFoundWear(act, {dataset: {part, id}});
%s''' % (OWN, JS[a:JS.index("  // ---- EXPCODES' FORK: CHARACTER GLITCHES")], body)
        p = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_add_remove_undo(self):
        got = self.run_js('''const out = [], note = () => out.push(JSON.parse(JSON.stringify(D)));
press('fw-add', 'glasses', '%s'); note(); press('fw-add', 'glasses', '%s'); out.push(fwCount(D.foundWear));
press('fw-del', 'glasses', '%s'); note();
press('fw-del', 'glasses', '%s'); note(); press('fw-undo', 'glasses'); note();
for (let i = 0; i < 12; i++) press('fw-add', 'hats', String(10000000 + i));
out.push(D.foundWear.lucia.hats.length, fwReview({lucia: {glasses: []}}, 'f'));
console.log(JSON.stringify(out));''' % (NICOLE, NICOLE, NICOLE, OWN))
        self.assertEqual(got, [{'foundWear': {'lucia': {'glasses': [OWN, NICOLE]}}}, 1, {}, {'foundWear': {'lucia': {'glasses': []}}}, {}, 10,
                               [{'label': 'Found Eyewear (lucia)', 'value': '0x' + OWN, 'newValue': 'Empty'}]])

    def test_the_draft_goes_out_with_the_edits(self):
        self.assertIn('{foundWear: {experimental: true, ...fwEdit(d.foundWear)}}', JS)
        self.assertIn("'eyeColour', 'foundWear', 'garmentColour'", JS)
        self.assertIn('!d.foundWear &&', JS)

    def test_words(self):
        a = JS.index('  function fwBlock(')
        part = JS[a:JS.index('  function onFoundWear(')]
        for text in ('Found Headwear', 'Found Eyewear', 'Nothing in this list yet.', 'All ten places are taken. Remove one to add another.',
                     'In the list', 'These lists can’t be read in this save.'):
            self.assertTrue(text in part or text in JS, text)
            for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
                self.assertNotEqual(i18nlook.look(json.loads(f.read_text(encoding='utf-8')), text), None, (f.name, text))


if __name__ == '__main__':
    unittest.main()
