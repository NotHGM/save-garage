"""Magazine and poster scans set by set (engine/stylescans.py)."""
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import unittest

import synth
import collectibles2 as K
import featurelib as fl
import magstyleunlocks as MU
import money
import savedit
import stylescans as T
import weaponunlocks as W
import test_collectibles2_kenton as base
import test_magstyles_157 as mag

KEYS = [k for x in T.SETS.values() for k in x['keys']]
ITEMS = [k for x in T.SETS.values() for k in x['items']]
OWN = 1795700000


def save(found=(), items=None, styles=0, drop=(), odd=None):
    """The Kenton tests' save with every key of the sets in the table and every item in two unlock lists."""
    tabs = base.tables({**{k: (OWN, K.DONE) for k in found}, **(odd or {})})
    col = tabs[K.K_U]
    have = set(col[K.K_KEYS]['$data'])
    free = [i for i, k in enumerate(col[K.K_KEYS]['$data']) if 0x10000000 <= k < 0x10000000 + K.N_ENTRIES['U']]
    for i, k in zip(free, [k for k in KEYS if k not in have]):
        col[K.K_KEYS]['$data'][i] = k
        if k in found:
            col[K.K_TIME]['$data'][i], col[K.K_FLAGS]['$data'][i] = OWN, K.DONE
    s = fl.Save(base.save())
    out = [(e[0], t) for e, t in zip(s.ents, s.secs)]
    st = fl.Stats(s.text(fl.STATS))
    st.set('totalprogressmade', 'styles', fl.pct32(styles, 70), 'styles')
    out = [(h, synth.code_section(K.SEC, tabs) if h == K.SEC else st.apply()[0] if h == fl.STATS else t) for h, t in out]
    pairs = [(0x11110010, 15), (0x22221000, 0)] + [(k, (items or {}).get(k, 0)) for k in ITEMS if k not in drop]
    out = [(mag.B0, synth.code_section(mag.B0, mag._list(0, pairs[::2]))), (mag.B1, synth.code_section(mag.B1, mag._list(1, pairs[1::2])))] + out
    return money.repad(synth.container(out))


def pick(*ids):
    return {'experimental': True, 'sets': list(ids)}


def entry(b, k):
    tabs = K._tables(fl.Save(b).text(K.SEC))
    return K._entry(tabs, 'U', tabs['U']['pos'][k & K.M32][0])


def states(b):
    f, _ = W._lists(fl.Save(b))
    return {k: f[k][2] for k in ITEMS}


def sets(b):
    return {x['id']: x for x in T.read(b)['sets']}


class Scans(unittest.TestCase):
    def test_the_tables(self):
        self.assertEqual((len(KEYS), len(ITEMS)), (len(set(KEYS)), len(set(ITEMS))))
        kinds = lambda k: [x for x in T.SETS.values() if x['kind'] == k]                          # noqa: E731
        self.assertEqual(sum(len(x['keys']) for x in kinds('style')), 28)
        for x in kinds('style'):
            self.assertEqual(len(x['keys']), len(x['items']))
        self.assertEqual(sum(len(x['keys']) for x in kinds('tattoo')), 17)
        for x in kinds('tattoo'):
            self.assertEqual(2 * len(x['keys']), len(x['items']))
        self.assertTrue(set(K.MAGSTYLES.values()) <= set(KEYS))                # every named magazine, and the beards
        import tattoodata as TD
        for x in kinds('tattoo'):                                              # one tattoo for each of them
            who = [TD.TATTOOS['%08x' % k][0] for k in x['items']]
            self.assertEqual((who.count('jason'), who.count('lucia')), (len(x['keys']),) * 2)

    def test_each_tattoo_magazine_is_one_design(self):                         # its two tattoos carry the names on its label
        import tattoonames_extra as TN
        plain = lambda t: t.replace('’', "'")                                                     # noqa: E731
        for i, x in T.SETS.items():
            if x['kind'] == 'tattoo':
                self.assertEqual((len(x['keys']), len(x['items'])), (1, 2))
                for k in x['items']:
                    self.assertIn(TN.EXTRA['%08x' % k].split(' (')[0].removesuffix(' 2'), plain(x['label']), i)

    def test_one_tattoo_magazine_alone(self):
        b = save()
        out, _ = T.apply(b, pick('tattoo015'))
        self.assertEqual([i for i, x in sets(out).items() if x['done']], ['tattoo015'])
        self.assertEqual({k for k, v in states(out).items() if v == 15}, {0xf95b8c2f, 0xbf2b17c7})

    def test_the_beards_are_the_barbers_own(self):
        import barberdata as BD
        self.assertTrue(set(T.SETS['beards']['items']) <= {int(x, 16) for x in BD.ALL_BEARDS})

    def test_one_set(self):
        own = T.SETS['beards']['keys'][1]
        b = save(found=[own], items={0x4f7220bc: 15}, styles=1)
        self.assertEqual({k: sets(b)['beards'][k] for k in ('available', 'done', 'scanned', 'unlocked')},
                         {'available': True, 'done': False, 'scanned': 1, 'unlocked': 1})
        out, log = T.apply(b, pick('beards'))
        self.assertTrue(sets(out)['beards']['done'])
        self.assertEqual(entry(out, own), (OWN, K.DONE))                        # the player's own scan keeps its time
        self.assertEqual({entry(out, k) for k in T.SETS['beards']['keys']} - {(OWN, K.DONE)}, {(base.SAVE_TIME, K.DONE)})
        self.assertEqual({k for k, v in states(out).items() if v == 15}, set(T.SETS['beards']['items']))
        st = synth.stats_of(out)
        self.assertAlmostEqual(st.value('totalprogressmade', 'styles'), fl.pct32(6, 70), places=4)
        self.assertEqual(st.value('numcollected', 'collectibles'), 0)           # the game doesn't count them there
        self.assertEqual(st.value('totalprogressmade', T.PLAYLISTS), 0.0)
        a, z = synth.sections(b), synth.sections(out)
        self.assertEqual({h for h in a if a[h] != z[h]}, {K.SEC, fl.STATS, mag.B0, mag.B1})
        self.assertTrue(all(x['experimental'] for x in log))
        self.assertEqual(T.apply(out, pick('beards')), (out, []))

    def test_everything(self):
        out, _ = T.apply(save(), pick(*T.SETS))
        self.assertTrue(all(x['done'] for x in sets(out).values()))
        self.assertEqual(set(states(out).values()), {15})
        st = synth.stats_of(out)
        self.assertAlmostEqual(st.value('totalprogressmade', 'styles'), fl.pct32(45, 70), places=4)
        self.assertEqual(st.value('totalprogressmade', T.PLAYLISTS), 100.0)
        self.assertEqual({entry(out, k) for k in KEYS}, {(base.SAVE_TIME, K.DONE)})

    def test_playlists_alone(self):
        b = save()
        out, _ = T.apply(b, pick(*T.LISTS))
        st = synth.stats_of(out)
        self.assertEqual((st.value('totalprogressmade', T.PLAYLISTS), st.value('totalprogressmade', 'styles')), (100.0, 0.0))
        self.assertEqual(states(out), states(b))

    def test_one_playlist_counts_half(self):
        for first, second in (T.LISTS, T.LISTS[::-1]):
            out, _ = T.apply(save(), pick(first))
            self.assertEqual(synth.stats_of(out).value('totalprogressmade', T.PLAYLISTS), 50.0)
            self.assertEqual((sets(out)[first]['done'], sets(out)[second]['done'], sets(out)[second]['scanned']), (True, False, 0))
            self.assertEqual(T.apply(out, pick(first)), (out, []))
            both, _ = T.apply(out, pick(second))
            self.assertEqual(synth.stats_of(both).value('totalprogressmade', T.PLAYLISTS), 100.0)

    def test_marked_before_but_never_unlocked(self):                            # what the magazine styles pick leaves for tattoos
        x = T.SETS['tattoo008']
        b = save(found=x['keys'], styles=1)
        self.assertFalse(sets(b)['tattoo008']['done'])
        out, _ = T.apply(b, pick('tattoo008'))
        self.assertTrue(sets(out)['tattoo008']['done'])
        self.assertAlmostEqual(synth.stats_of(out).value('totalprogressmade', 'styles'), fl.pct32(1, 70), places=4)

    def test_not_offered(self):
        for b in (save(drop=[0x9c1fba16]), save(odd={T.SETS['beards']['keys'][0]: (0, 0), T.SETS['makeup']['keys'][0]: (7, 1)})):
            bad = [i for i, x in sets(b).items() if not x['available']]
            self.assertEqual(len(bad), 1)
            with self.assertRaises(fl.FeatureError) as e:
                T.apply(b, pick(*bad))
            self.assertEqual(str(e.exception), 'not_offered')

    def test_refused(self):
        b = save()
        for c in (None, [], {}, pick(), pick('nope'), pick(3), {'experimental': True, 'sets': 'all'}, dict(pick('beards'), more=1)):
            with self.assertRaises(fl.FeatureError) as e:
                T.apply(b, c)
            self.assertEqual(str(e.exception), 'bad_request')
        with self.assertRaises(fl.FeatureError) as e:
            T.apply(b, {'sets': ['beards']})
        self.assertEqual(str(e.exception), 'unverified')

    def test_through_the_save_edit(self):
        out, log = savedit.apply(save(), {'completion': {'styleScans': pick('makeup')}})[:2]
        self.assertTrue(sets(out)['makeup']['done'])
        self.assertIn('styleScans', savedit.COMPLETION_PARTS)

    def test_the_page(self):
        js = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')
        for part in ("'styleScans'", '+ styleScans(s) +', "a === 'ss-pick' || a === 'ss-undo'", "'completion.styleScans': "):
            self.assertIn(part, js)


if __name__ == '__main__':
    unittest.main()
