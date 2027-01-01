"""1.70.0: the season and colours on the World tab (engine/season.py, #695), experimental, not tested on a console.

Only the pairs of season and weather list from the game's own table are ever written, both numbers together, and
the clock, the date and every other byte stay as they were. Synthetic saves always; on copies (read only) of the
decrypted saves on this computer too, skipped when they aren't here."""
import json
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: E402  (puts engine on sys.path)

import featurelib as fl  # noqa: E402
import savedit  # noqa: E402
import season as SE  # noqa: E402
import world  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
GTA = '/home/helm/projects/gta-6-save'
BK = GTA + '/backups/20261124-052755_session-20261124-052644/decrypted-original/sdimg_SAVEDATASARC000%d/SARC000%d'
FIRST, LATE = BK % (0, 0), BK % (5, 5)
HERE = os.path.exists(FIRST) and os.path.exists(LATE)


FIRST_B = pathlib.Path(FIRST).read_bytes() if HERE else b''


def section(s=SE.AUTUMN, c=0xb0f34e0c):
    return (b'{"$0x7a47cb05":{"$0x765fb4e3":{"$0xc8893d05":21,"$0xd0186cd3":%s,"$0xab38329c":7,"$0x48981adb":%s,'
            b'"$0x8cccf0f3":0.25}}}' % tuple(b'%d' % x if isinstance(x, int) else x for x in (s, c)))


def save(*a):
    return synth.container([(SE.SEC, section(*a)), (fl.STATS, synth.stats_section([('int32', 'numworkoutscompleted', 0, 'story000', 3)]))])


class Season(unittest.TestCase):
    def test_every_season_and_nothing_else(self):
        b = save()
        self.assertEqual(SE.read(b)['now'], 'ch5')
        for k, (s, c) in SE.SEASONS.items():
            out, log = SE.apply(b, k)
            self.assertEqual(SE.read(out)['now'], k)
            self.assertEqual(bytes(fl.Save(out).text(SE.SEC)), section(s, c))
            self.assertEqual(fl.Save(out).text(fl.STATS), fl.Save(b).text(fl.STATS))
            self.assertEqual(SE.apply(out, k), (out, []))                 # again: nothing changes
            self.assertEqual(len(log), 0 if k == 'ch5' else 1)
            self.assertEqual(bytes(fl.Save(SE.apply(out, 'ch5')[0]).text(SE.SEC)), section())     # and back again

    def test_the_two_the_story_never_uses(self):                    # 1.71.0: two lists for each season in the game's table
        for k, pair in (('winterEarly', (0x3eac282a, 0xb0dcb669)), ('autumnLate', (0x6c51f409, 0x2f8a57a0))):
            out, log = SE.apply(save(), k)
            self.assertEqual(bytes(fl.Save(out).text(SE.SEC)), section(*pair))
            self.assertIn('not used by the story', log[0]['to'])
        by = {}
        for s, c in SE.SEASONS.values():
            by.setdefault(s, set()).add(c)
        self.assertEqual([len(x) for x in by.values()], [2, 2, 2, 2])

    def test_keep_is_for_a_finished_story(self):                    # 1.71.0: {'season', 'keep'}
        b = save()                                                  # no story lists in this save at all
        self.assertIsNone(SE.read(b)['keep'])
        with self.assertRaises(fl.FeatureError) as e:
            SE.apply(b, {'season': 'ch1', 'keep': True})
        self.assertEqual(str(e.exception), 'season_story')
        for bad in ({'season': 'ch5', 'keep': True}, {'season': 'ch1'}, {'season': 'ch1', 'keep': False}, {'keep': True},
                    {'season': 'x', 'keep': True}, {'season': 'ch1', 'keep': True, 'more': 1}):
            with self.assertRaises(fl.FeatureError) as e:
                SE.apply(b, bad)
            self.assertEqual(str(e.exception), 'bad_request')

    def test_a_pair_not_seen_yet(self):
        b = save(SE.WINTER, 1)
        self.assertIsNone(SE.read(b)['now'])
        out, log = SE.apply(b, 'ch3')
        self.assertEqual((SE.read(out)['now'], log[0]['from']), ('ch3', 'not known'))

    def test_refused(self):
        for bad in ('winter', '', None, True, 3, {'season': 'ch3'}, ['ch3']):
            with self.assertRaises(fl.FeatureError):
                SE.apply(save(), bad)
        for s in (b'-5', b'1.5', b'"x"', b'null'):
            b = save(s)
            self.assertEqual(SE.read(b)['problem'], 'layout_changed')
            with self.assertRaises(fl.FeatureError):
                SE.apply(b, 'ch3')


@unittest.skipUnless(HERE, 'no decrypted saves on this computer')
class Real(unittest.TestCase):
    def test_keep_closes_the_story_step_and_undo_opens_it_again(self):       # 1.71.0
        import safehouse as sh
        import socialposts as sp
        done = None
        for x in (FIRST, LATE, BK % (8, 8), '/tmp/cc/fin/SARC0008', GTA + '/saves/SARC0007', GTA + '/saves/SARC0001'):
            if os.path.exists(x) and SE.read(pathlib.Path(x).read_bytes()).get('keep') == 'offer':
                done = pathlib.Path(x).read_bytes()
                break
        if done is None:
            self.skipTest('no finished save on this computer')
        out, log = savedit.apply(done, {'world': {'season': {'season': 'winterEarly', 'keep': True}}})
        self.assertEqual((SE.read(out)['now'], SE.read(out)['keep']), ('winterEarly', 'kept'))
        self.assertTrue(any(x['label'] == SE.KEPT for x in log))
        s = fl.Save(out)
        self.assertEqual(sh._step5(s.text(sp.SEC_FLOW)), 'finished')
        before, after = (sh._tag_list(fl.Save(b).text(sp.SEC_TAGS))[2] for b in (done, out))
        self.assertEqual([h for h in before if h != 0x98175b29], after)               # that one tag and no other
        x = fl.Save(done)
        self.assertEqual({e[0] for e, a, b in zip(x.ents, x.secs, s.secs) if a != b}, {SE.SEC, sp.SEC_FLOW, sp.SEC_TAGS})
        self.assertEqual(SE.apply(out, {'season': 'winterEarly', 'keep': True}), (out, []))
        self.assertTrue(sh.undoable(out)['offer'])                                   # the way back the page names
        back, _ = savedit.apply(out, {'restoreSafehouse': {'experimental': True, 'undo': True}})
        self.assertEqual(SE.read(back)['keep'], 'offer')
        self.assertEqual(fl.Save(back).text(sp.SEC_FLOW), x.text(sp.SEC_FLOW))
        if SE.read(FIRST_B)['keep'] is None:                                         # before the end of the story: refused
            with self.assertRaises(savedit.SaveError):
                savedit.apply(FIRST_B, {'world': {'season': {'season': 'ch3', 'keep': True}}})

    def test_through_savedit(self):
        first, late = (pathlib.Path(p).read_bytes() for p in (FIRST, LATE))
        self.assertEqual(SE.read(late)['now'], 'ch5')
        self.assertIsNotNone(SE.read(first)['now'])
        out, _ = savedit.apply(late, {'world': {'season': 'ch3'}})
        self.assertEqual(SE.read(out)['now'], 'ch3')
        self.assertEqual(world.read(out), world.read(late))
        x, y = fl.Save(late), fl.Save(out)
        self.assertEqual(savedit.apply(out, {'world': {'season': 'ch5'}})[0], late)      # and back, byte for byte
        self.assertEqual({e[0] for e, s, t in zip(x.ents, x.secs, y.secs) if s != t}, {SE.SEC})
        both, _ = savedit.apply(late, {'world': {'season': 'ch2', 'time': {'hour': 9, 'minute': 5}}})
        self.assertEqual((SE.read(both)['now'], world.read(both)['clock']['hour']), ('ch2', 9))
        with self.assertRaises(savedit.SaveError):
            savedit.apply(late, {'world': {'season': 'summer'}})


class Page(unittest.TestCase):
    def test_wired_in_and_translated(self):
        js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        for s in ('${mapGroup(s, time + seasonField(s))}', 'data-what="season"', "what === 'season'", "'world.season': 'Season and colours'",
                  "{tab: 'world', find: 'Season and colours'}"):
            self.assertIn(s, js)
        app = (ROOT / 'engine' / 'app.py').read_text(encoding='utf-8')
        self.assertIn("'news', 'season'", app)
        self.assertIn("('season', season)", app)
        en = ['Season and colours', 'Season in this save:', 'Season picked:', 'Season to use', 'Use this season', 'not known']
        en += [''.join('{0}' if c.isdigit() else c for c in v) for v in SE.LABELS.values()]
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for s in en:
                self.assertTrue(d.get(s) and d[s] != s and '—' not in d[s], (f.name, s))


if __name__ == '__main__':
    unittest.main()
