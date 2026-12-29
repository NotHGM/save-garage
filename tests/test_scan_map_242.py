"""The WAiNK locations and underwater discoveries on the in-game map (1.71.0, engine/wainkmap.py; GitHub #906
Data-Spirit, #505 Chockfreak, #635 yny909, #242 real-geekfan).

A scan is an entry in the 146-key family, which the statistics count, and a bit of the map category 0xa452f0bf in the
Discovery section, which puts its marker on the map. Marking the family found wrote only the first, so everything counted
and the markers were missing. Now both are written, and a repair puts the markers of an older edit on the map."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # synth.py, when run on its own

import json
import unittest

import synth
import checklist
import collectibles2 as K
import discovery as D
import featurelib as fl
import savedit
import test_collectibles2_kenton as base
import wainkmap as W
from i18nlook import look

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALL5 = {k: (1795833664, K.DONE) for k in K.WYMAN.values()}
REPAIR = {'categories': [], 'repair': ['waink_map'], 'experimental': ['wainkmap']}
OTHER = 0x2cddda1c                       # another category of the map, never touched


def record(hh, bits, on):
    words = ['0x%08X' % sum(1 << (i % 32) for i in on if i // 32 == w) for w in range((bits + 31) // 32)]
    return {D.K_NAME: {'$data': '0x%08x' % hh}, D.K_HASH: 0,
            D.K_BITS: {'$bits': bits, '$content': 'int_array', '$data': words}}


def save(scans=(), on=None, story_pct=100.0, names=(), width=122):
    """A collectibles save with these scan numbers found and, unless on is None, the map record with these bits."""
    unique = {**ALL5, **{K.SCAN146[n - 1]: (1795833664, K.DONE) for n in scans}}
    secs = synth.sections(base.save(unique=unique, story_pct=story_pct))
    recs = [record(OTHER, 287, {3})] + ([] if on is None else [record(W.MAP, width, on)])
    disc = synth.code_section(D.SEC, {D.K_DISCOVERED: [{'$data': '0x%08x' % n} for n in names], D.K_RECORDS: recs})
    b = synth.container(list(secs.items()) + [(D.SEC, disc)])
    s = fl.Save(b)                       # the 100% figure as every collectibles edit works it out, so it doesn't show below
    st = fl.Stats(s.text(fl.STATS))
    checklist.refresh_overall(st)
    s.set_text(fl.STATS, st.apply()[0])
    return s.build()


def bits(b, hh=W.MAP):
    """The bits that are on, 'complete', or None without a record."""
    names, recs = D._state(fl.Save(b).text(D.SEC))
    if hh in names:
        return 'complete'
    return None if hh not in recs else {i for i in range(recs[hh]['bits']) if recs[hh]['words'][i // 32] >> (i % 32) & 1}


def scan_flags(b):
    tabs = K._tables(fl.Save(b).text(K.SEC))
    return [K._entry(tabs, 'U', tabs['U']['pos'][k][0]) for k in K.SCAN146]


class Table(unittest.TestCase):
    def test_every_bit_belongs_to_one_scan(self):
        self.assertEqual(sorted(W.BITS.values()), list(range(122)))
        self.assertEqual({k: len(v) for k, v in W.PLACES.items()}, {'sculpture': 23, 'landmark': 31, 'curiosity': 35})
        self.assertEqual(len(W.UNDERWATER), 33)
        # the ones players confirmed one by one: 134 is an underwater discovery, 119 a tag without a bit
        self.assertEqual((W.BITS[25], W.BITS[52], W.BITS[134], W.BITS[145]), (89, 96, 116, 121))
        self.assertEqual(set(range(1, 147)) - set(W.BITS), {*range(15, 19), *range(99, 104), *range(119, 134)})

    def test_the_category_follows_the_scans(self):
        _, n, label, kind = D.CATEGORIES[W.MAP]
        self.assertEqual((n, kind), (122, 'collectible'))
        self.assertNotIn('?', label)
        src = save([25], {89})
        with self.assertRaises(fl.FeatureError) as e:                 # not from the map's own page, which would hide it all
            D.apply(src, {'categories': [W.MAP], 'allow_unknown': True})
        self.assertEqual(str(e.exception), 'blocked_collectible')
        self.assertEqual(bits(D.apply(src, {'categories': 'all', 'allow_unknown': True})[0]), {89})


class Repair(unittest.TestCase):
    def test_marked_places_come_on_the_map(self):
        src = save([1, 2, 25, 134, 15, 119], {W.BITS[1]})
        r = K.read(src)['repairs']['wainkMap']
        self.assertEqual((r['missing'], r['shown'], r['of'], r['canShow']), (3, 1, 122, True))
        self.assertEqual(r['names'], [W.NAMES[2]])                    # the underwater ones have no name here
        out, log = K.apply(src, REPAIR)
        self.assertEqual(bits(out), {W.BITS[1], W.BITS[2], 89, 116})
        self.assertEqual([(x['what'], x['from'], x['to']) for x in log], [('waink_map', 1, 4)])
        self.assertEqual(K.read(out)['repairs']['wainkMap']['missing'], 0)
        # nothing but that record: the scans, the statistics and the other categories as they were
        a, b = synth.sections(src), synth.sections(out)
        self.assertEqual([h for h in a if a[h] != b[h]], [D.SEC])
        self.assertEqual(bits(out, OTHER), {3})
        self.assertEqual(K.apply(out, REPAIR), (out, []))             # a second time there is nothing left

    def test_all_122_get_the_form_the_game_ends_the_category_in(self):
        out, log = K.apply(save(W.BITS, {0, 5, 89}), REPAIR)
        self.assertEqual(bits(out), 'complete')
        self.assertEqual((log[0]['from'], log[0]['to']), (3, 122))
        self.assertEqual(bits(K.apply(save(W.BITS), REPAIR)[0]), 'complete')      # also when the save has no record

    def test_a_save_without_the_record_waits_for_one_scan_in_the_game(self):
        src = save([1, 2])
        r = K.read(src)['repairs']['wainkMap']
        self.assertEqual((r['missing'], r['canShow']), (2, False))
        self.assertEqual(K.apply(src, REPAIR), (src, []))

    def test_a_finished_map_and_a_save_without_the_section(self):
        src = save(W.BITS, None, names=[W.MAP])
        self.assertEqual(K.read(src)['repairs']['wainkMap']['missing'], 0)
        self.assertEqual(K.apply(src, REPAIR), (src, []))
        self.assertIsNone(K.read(base.save(unique=ALL5))['repairs']['wainkMap'])

    def test_another_size_is_refused(self):
        src = save([1], set(), width=130)
        self.assertIsNone(K.read(src)['repairs']['wainkMap'])
        with self.assertRaises(fl.FeatureError):
            K.apply(src, REPAIR)

    def test_it_is_an_experiment(self):
        with self.assertRaises(fl.FeatureError) as e:
            K.apply(save([1], set()), {'categories': [], 'repair': ['waink_map']})
        self.assertEqual(str(e.exception), 'unproven_format')

    def test_through_the_editor(self):
        out, _ = savedit.apply(save([25], set()), {'completion': {'collectibles': REPAIR}})
        self.assertEqual(bits(out), {89})


class Sweep(unittest.TestCase):
    def test_marking_the_family_puts_it_on_the_map(self):
        out, log = K.apply(save([25], {89}), {'categories': ['scantargets'], 'experimental': ['scantargets']})
        self.assertTrue(all(e[1] == K.DONE for e in scan_flags(out)))
        self.assertEqual(bits(out), 'complete')
        self.assertIn('waink_map', [x['what'] for x in log])

    def test_everything_too(self):
        out, _ = K.apply(save([25], {89}), {'categories': ['everything'], 'card_items': 'skip', 'watch_items': 'skip'})
        self.assertEqual(bits(out), 'complete')

    def test_held_back_by_the_story_it_stays(self):
        out, _ = K.apply(save([25], {89}, story_pct=50.0), {'categories': ['everything'], 'card_items': 'skip', 'watch_items': 'skip'})
        self.assertEqual(bits(out), {89})

    def test_an_unknown_layout_does_not_stop_the_scans(self):
        out, log = K.apply(save([], set(), width=130), {'categories': ['scantargets'], 'experimental': ['scantargets']})
        self.assertTrue(all(e[1] == K.DONE for e in scan_flags(out)))
        self.assertIn('waink_map_skipped', [x['what'] for x in log])


class Page(unittest.TestCase):
    APP = (ROOT / 'ui/app.js').read_text(encoding='utf-8')

    def test_offered_on_the_completion_page(self):
        for x in ("cp3Fold('compWaink'", 'data-act="coll-repair" data-value="waink_map"', "repair.includes('waink_map') ? ['wainkmap']",
                  "rep.includes('waink_map') && {label: "):
            self.assertIn(x, self.APP)
        self.assertNotIn('Save Garage can’t set that per scan', self.APP)

    def test_in_every_language(self):
        texts = ['Scanned places missing from the map', 'Put scanned places on the map', 'Put them on the map', 'Which places',
                 '1 place counts as scanned, but doesn’t show on your in-game map. That happens when they were marked found here, not scanned in the game.',
                 '94 places count as scanned, but don’t show on your in-game map. That happens when they were marked found here, not scanned in the game.',
                 'This puts the WAiNK locations and underwater discoveries on the map. Nothing else changes.',
                 'Tested by a player on an Xbox: the markers came back and stayed after saving in the game. Not tested on a PS5 yet. Keep a copy of your save.',
                 'Your map has no scanned places yet. Scan one place in the game, save there, then open the save here again.',
                 '27 underwater discoveries without a name', 'Will be put on the map. Save edits to apply it.',
                 'Scanned places put on the map (experimental)', 'on the map',
                 'WAiNK locations and underwater discoveries are put on the in-game map too. Billboards, murals and tags can’t be, so they can still show as unscanned there.']
        for f in sorted((ROOT / 'ui/i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                with self.subTest(lang=f.stem, text=t):
                    self.assertTrue(look(d, t))


if __name__ == '__main__':
    unittest.main()
