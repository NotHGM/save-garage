# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The outfits in a character's car trunk (1.70.0, Experimental, GitHub #645, trunkoutfits.py): the five places are read,
each saved outfit under its own slot, and emptying them changes nothing else in the save."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import synth  # noqa: E402
import app  # noqa: E402
import featurelib as fl  # noqa: E402
import outfits as O  # noqa: E402
import savedit  # noqa: E402
import test_outfits as base  # noqa: E402
import trunkoutfits as T  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
LUCIA, JASON = 3221225474, 3221225475
SAVED = {n: fl.joaat('character_player_outfit_saved_%03d' % n) for n in range(1, 11)}
WORKOUT, STORY = 0x5a9a00a4, 0x525c5035
OTHER = [(LUCIA, 0x7f201a24, SAVED[1]), (JASON, 0x8a5f032a, SAVED[2])]          # other categories of the same list
KITS = [(0x239be3cc, 0x44e21c90)]
SLOTS = {0xe251a9c6: (KITS, O.OUTFIT_LABEL, 0), 0xca6379ea: ((), O.OUTFIT_LABEL, 6)}


def signed(h):
    return h - (1 << 32) if h >> 31 else h


def rows(who, refs, cat=T.TRUNK):
    return [(who, cat, r) for r in refs]


def save(lucia=(0,) * 5, jason=(0,) * 5, extra=(), **k):
    recs = [{T.K_WHO: w, T.K_CAT: signed(c), T.K_REF: signed(r)} for w, c, r in rows(LUCIA, lucia) + OTHER + rows(JASON, jason) + list(extra)]
    sec = json.dumps({T.SCRIPT: {fl.key(T.SEC): {T.INNER: {T.K_LIST: recs}}}}, separators=(',', ':')).encode()
    return synth.container([(T.SEC, sec), (O.SEC, base.appearance(lucia=SLOTS, **k))])


FULL = save((SAVED[7], 0, WORKOUT, SAVED[1], STORY), (SAVED[1], 0, 0, 0, 0))
PICK = {'experimental': True, 'clear': ['lucia']}


class OnePlace(unittest.TestCase):
    put = staticmethod(lambda b, places, seen=(), **k: T.apply(b, {'experimental': True, 'set': {'lucia': places}, 'seen': list(seen), **k}))

    def refs(self, b, who='lucia'):
        return [p.get('ref', '') for p in T.read(b)['characters'][who]['places']]

    def test_take_out_and_put_back(self):
        out, log = self.put(FULL, {'3': ''})
        self.assertEqual(self.refs(out), [fl.hexid(SAVED[7]), '', fl.hexid(WORKOUT), '', fl.hexid(STORY)])
        self.assertEqual((log[0]['from'], log[0]['to'], log[0]['places']), (4, 3, [3]))
        self.assertEqual(self.refs(out, 'jason'), self.refs(FULL, 'jason'))
        self.assertEqual(self.put(out, {'3': fl.hexid(SAVED[1])})[0], FULL)           # byte for byte
        self.assertEqual(self.put(FULL, {'1': ''}), (FULL, []))                       # free already

    def test_what_may_go_in(self):
        shop = 'd24ffd45'
        for places, seen in (({'1': shop}, ()), ({'1': fl.hexid(SAVED[2])}, ())):     # one no save names, a saved slot with no clothes
            with self.assertRaises(fl.FeatureError) as e:
                self.put(FULL, places, seen)
            self.assertEqual(str(e.exception).split(':')[0], 'not_offered')
        self.assertEqual(self.refs(self.put(FULL, {'1': shop}, (shop,))[0])[1], shop)
        for places in ({'1': fl.hexid(WORKOUT)}, {'5': ''}, {'1': 'zz'}):               # twice, no such place, not a reference
            with self.assertRaises(fl.FeatureError):
                self.put(FULL, places)
        with self.assertRaises(fl.FeatureError):
            self.put(FULL, {'1': ''}, clear=['lucia'])
        self.assertEqual(self.refs(self.put(FULL, {'2': fl.hexid(STORY), '4': fl.hexid(WORKOUT)})[0])[2:], [fl.hexid(STORY), fl.hexid(SAVED[1]), fl.hexid(WORKOUT)])


class Read(unittest.TestCase):
    def test_the_places(self):
        c = T.read(FULL)['characters']
        self.assertEqual([p['kind'] for p in c['lucia']['places']], ['empty', 'free', 'game', 'saved', 'game'])
        self.assertEqual((c['lucia']['used'], c['lucia']['empty'], c['lucia']['canClear']), (4, 1, True))
        self.assertEqual([p.get('name') for p in c['lucia']['places']], [None, None, 'Workout Wear', 'Outfit', None])
        self.assertEqual((c['lucia']['places'][3]['slot'], c['lucia']['places'][3]['number']), ('e251a9c6', 9))
        self.assertEqual((c['jason']['used'], c['jason']['places'][0]['kind']), (1, 'empty'))      # his own slot, not hers

    def test_every_listed_slot_has_one_number(self):
        self.assertEqual(set(T.SAVED), set(SAVED.values()))
        self.assertEqual(sorted(T.SAVED.values()), sorted(O.LISTED))
        self.assertEqual([T.SAVED[SAVED[i]] for i in (1, 7, 10)], [0xe251a9c6, 0xca6379ea, 0x6d89bedc])

    def test_no_trunk_yet_and_odd_layouts(self):
        c = T.read(save(lucia=()))['characters']['lucia']
        self.assertEqual((c['places'], c['canClear']), ([], False))
        for b in (save(lucia=(0,) * 4), save(extra=[(0xc0000009, T.TRUNK, 0)])):
            self.assertEqual(T.read(b)['problem'], 'layout_changed')
            with self.assertRaises(fl.FeatureError) as e:
                T.apply(b, PICK)
            self.assertEqual(str(e.exception), 'layout_changed')


class Apply(unittest.TestCase):
    def test_only_the_picked_trunk_is_emptied(self):
        new, log = savedit.apply(FULL, {'trunkOutfits': PICK})
        self.assertEqual(fl.Save(new).secs, fl.Save(save((0,) * 5, (SAVED[1], 0, 0, 0, 0))).secs)       # byte for byte
        self.assertEqual([(x['who'], x['from'], x['to']) for x in log if x.get('what') == 'trunk_outfits'], [('lucia', 4, 0)])
        self.assertEqual(T.apply(new, PICK), (new, []))

    def test_refused(self):
        for choice, code in (({'clear': ['lucia']}, 'experimental_off'), ({'experimental': True, 'clear': ['mandy']}, 'bad_request'),
                             ({'experimental': True, 'clear': 'lucia'}, 'bad_request'), ({'all': True}, 'bad_request')):
            with self.assertRaises(fl.FeatureError) as e:
                T.apply(FULL, choice)
            self.assertEqual(str(e.exception), code)

    def test_the_server_passes_it_on(self):
        self.assertEqual(app.patch_edits({'trunkOutfits': PICK}).get('trunkOutfits'), PICK)
        with self.assertRaises(ValueError):
            app.patch_edits({'trunkOutfits': ['lucia']})


@unittest.skipUnless(shutil.which('node'), 'node is not on this computer')
class Page(unittest.TestCase):
    def card(self, draft):
        a = JS.index('  function ofTrunk(s, who) {')
        src = "const T = x => x, esc = x => String(x), nf = {format: String}, riskTag = () => '', ic = () => '', S = {items: {f: {trunkOutfits: %s}}}, draftOf = () => (%s);\n" % (
            json.dumps(T.read(FULL)), json.dumps(draft)) + JS[a:JS.index('\n  }\n', a) + 5] + "console.log(ofTrunk({file: 'f'}, 'lucia'));"
        r = subprocess.run(['node', '-e', src], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_card(self):
        html = self.card({})
        for x in ('4/5', 'Outfit slot 9', 'Outfit slot 8', 'no clothes in it', 'Workout Wear', 'Empty the trunk', 'aria-pressed="false"'):
            self.assertIn(x, html)
        self.assertIn('Keep them in the trunk', self.card({'trunkOutfits': {'clear': ['lucia']}}))

    def test_the_pick_counts_as_an_edit(self):
        for x in ("if (a === 'to-clear') { onTrunk(b); return; }", 'toCount(d.trunkOutfits)', '&& !d.trunkOutfits', 'toKey(e?.trunkOutfits)',
                  'toReview(d.trunkOutfits, s.file)', 'ofTrunk(s, who)', "trunkOutfits: 'Saved outfits'"):
            self.assertIn(x, JS)


if __name__ == '__main__':
    unittest.main()
