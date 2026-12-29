# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The outfits worn at the gym and at the beach (1.71.0, Experimental, gymbeach.py): a character's saved outfit is copied
into the game's workout or swimwear slot and nothing else in the save changes; the page offers it and counts it."""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import app  # noqa: E402
import featurelib as fl  # noqa: E402
import gymbeach as G  # noqa: E402
import i18nlook  # noqa: E402
import outfits as O  # noqa: E402
import savedit  # noqa: E402
import synth  # noqa: E402
import test_outfits as base  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
GYM, BEACH = 0x41e5e6b6, 0x44a72b72
BASE = 0x44e21c90
MINE = [(0x239be3cc, BASE), (0x3bd7493f, 0x1e2f0834)]
OLD = [(0x063f7dd9, BASE)]
SRC, EMPTY, ODD = 0xe251a9c6, 0xca6379ea, 0xfd375f91
SLOTS = {SRC: (MINE, O.OUTFIT_LABEL, 3), ODD: (MINE, 0, 0), GYM: (OLD, 0, 0), BEACH: (OLD, 0, 0)}


def save(lucia=SLOTS, **k):
    return synth.container([(O.SEC, base.appearance(lucia=lucia, **k))])


FULL = save()
PICK = {'experimental': True, 'lucia': {'beach': '%08x' % SRC}}


def refused(self, choice, code, b=FULL):
    with self.assertRaises(fl.FeatureError) as e:
        G.apply(b, choice)
    self.assertEqual(str(e.exception), code)


class Read(unittest.TestCase):
    def test_what_is_worn_there_and_what_can_be_picked(self):
        c = G.read(FULL)['characters']['lucia']
        self.assertEqual(c['gym'], {'kits': [{'id': '063f7dd9', 'state': '44e21c90'}], 'worn': False})
        self.assertEqual([(o['slot'], o['name'], len(o['kits'])) for o in c['from']], [('%08x' % SRC, 'Outfit', 2)])   # not the empty and unnamed ones
        self.assertEqual(c['from'][0]['number'], O.OUTFIT_ORDER.index(SRC) + 1)

    def test_no_outfits_in_the_save(self):
        self.assertEqual(G.read(synth.container([]))['problem'], 'outfits_layout')


class Apply(unittest.TestCase):
    def test_only_that_slot_changes(self):
        new, log = savedit.apply(FULL, {'gymBeach': PICK})
        self.assertEqual(fl.Save(new).secs, fl.Save(save({**SLOTS, BEACH: (MINE, 0, 0)})).secs)         # the clothes, without the name and number
        self.assertEqual([(x['character'], x['place'], x['from'], x['to']) for x in log if x.get('what') == 'gym_beach'], [('lucia', 'beach', 1, 2)])
        self.assertEqual(G.apply(new, PICK), (new, []))

    def test_both_places_and_both_characters(self):
        b = save(jason={SRC: (OLD, O.OUTFIT_LABEL, 0), GYM: (MINE, 0, 0), BEACH: (MINE, 0, 0)})
        k = '%08x' % SRC
        new, log = G.apply(b, {'experimental': True, 'lucia': {'gym': k, 'beach': k}, 'jason': {'gym': k}})
        want = save({**SLOTS, GYM: (MINE, 0, 0), BEACH: (MINE, 0, 0)}, jason={SRC: (OLD, O.OUTFIT_LABEL, 0), GYM: (OLD, 0, 0), BEACH: (MINE, 0, 0)})
        self.assertEqual((fl.Save(new).secs, len(log)), (fl.Save(want).secs, 3))

    def test_the_outfit_as_the_page_showed_it(self):
        """The same edit empties the slot: the clothes are copied first, as they were on the page."""
        new, _ = savedit.apply(FULL, {'gymBeach': PICK, 'outfits': {'lucia': {'clear': ['%08x' % SRC]}}})
        c = G.read(new)['characters']['lucia']
        self.assertEqual((len(c['beach']['kits']), c['from']), (2, []))

    def test_refused(self):
        k = '%08x' % SRC
        refused(self, {'lucia': {'gym': k}}, 'experimental_off')
        for c in ([k], {'experimental': True, 'vicki': {}}, {'experimental': True, 'lucia': {'pool': k}}, {'experimental': True, 'lucia': {'gym': '%08x' % GYM}},
                  {'experimental': True, 'lucia': {'gym': 5}}, {'experimental': True, 'lucia': [k]}):
            refused(self, c, 'bad_request')
        for slot in (EMPTY, ODD):
            refused(self, {'experimental': True, 'lucia': {'gym': '%08x' % slot}}, 'not_offered')
        self.assertEqual(G.apply(FULL, {'experimental': True, 'lucia': {}}), (FULL, []))

    def test_the_edit_request(self):
        self.assertEqual(app.patch_edits({'gymBeach': PICK}).get('gymBeach'), PICK)
        with self.assertRaises(ValueError):
            app.patch_edits({'gymBeach': ['lucia']})


class Page(unittest.TestCase):
    def card(self, draft, applied=None):
        a, e = JS.index('  function ofGymBeach(s, who) {'), JS.index('  const gbEdit = c =>')
        src = ("const T = x => x, esc = x => String(x), nf = {format: String}, riskTag = () => '', wd3Mosaic = () => '', WDX = null, ofGarmentName = g => g.id,"
               "S = {items: {f: {gymBeach: %s}}}, draftOf = () => (%s);\n" % (json.dumps(G.read(FULL)), json.dumps(draft))
               + JS[e:JS.index('  const toKey', e)] + JS[a:JS.index('\n  }\n', a) + 5]
               + "console.log(ofGymBeach({file: 'f', applied: %s}, 'lucia')); console.log('N' + gbCount(draftOf().gymBeach));" % json.dumps(applied or {}))
        r = subprocess.run(['node', '-e', src], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    @unittest.skipUnless(shutil.which('node'), 'node')
    def test_card(self):
        html = self.card({})
        for x in ('At the gym', 'At the beach', 'data-gb="lucia|gym"', 'data-gb="lucia|beach"', '239be3cc, 3bd7493f', 'N0'):
            self.assertIn(x, html)
        self.assertNotIn(' selected', html)
        d = {'gymBeach': {'lucia': {'beach': '%08x' % SRC}, 'jason': {}}}
        picked = self.card(d)
        self.assertEqual((picked.count(' selected'), 'Changed when you save' in picked, 'N1' in picked), (1, True, True))
        self.assertNotIn('Changed when you save', self.card(d, d))                      # saved already

    def test_the_pick_counts_as_an_edit(self):
        for x in ('onGymBeach(el)', 'gymBeach: {experimental: true, ...gbEdit(d.gymBeach)}', '&& !d.gymBeach', "'/gb:' + stable(gbEdit(e.gymBeach))",
                  'gbReview(d.gymBeach, s.file)', 'ofGymBeach(s, who)', "gymBeach: 'Saved outfits'", 'if (gbCount(a.gymBeach)) d.gymBeach'):
            self.assertIn(x, JS)
        self.assertEqual(JS.count('toCount(d.trunkOutfits) + gbCount(d.gymBeach)'), 2)

    def test_translated(self):
        a = JS.index('  function ofGymBeach(s, who) {')
        texts = {x.replace("\\'", "'") for x in re.findall(r"T\('([^']+)'\)", JS[a:JS.index('\n  }\n', a)])}
        texts |= {'Gym outfit (Jason)', 'Gym outfit (Lucia)', 'Beach outfit (Jason)', 'Beach outfit (Lucia)',
                  'Save Garage can change those two: search for Gym and beach outfits in Find a feature.'}
        self.assertGreater(len(texts), 12)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for x in texts:
                self.assertTrue(i18nlook.look(d, x), (f.stem, x))


if __name__ == '__main__':
    unittest.main()
