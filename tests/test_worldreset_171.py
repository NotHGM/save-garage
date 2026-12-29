"""1.71.0: Reset the world, the card in the World options (engine/worldreset.py and engine/restock.py). Synthetic saves only."""
import json
import pathlib
import re
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import synth  # noqa: E402  (puts engine on sys.path)

import copyedits  # noqa: E402
import encounters as E  # noqa: E402
import featurelib as fl  # noqa: E402
import restock as R  # noqa: E402
import savedit  # noqa: E402
import test_restock_170 as T  # noqa: E402
import world as W  # noqa: E402
import worldreset as WR  # noqa: E402
from i18nlook import look  # noqa: E402

HOUR = 3600000
N = E.NEVER
# (kind, time left, variation, category): one that waits, one short, one finished in part, one finished, one on both sides
ROWS = [(11, 20 * HOUR, 0, 0), (22, 30000, 0, 0), (33, 5 * HOUR, 0, 0), (33, N, 0, 1), (44, N, 0, 1),
        (11, 700, 0, 1), (11, 45000, -1, 2), (55, WR.MIN, 0, 1), (66, WR.MIN - 1, 0, 1)]
BOTH = {'experimental': True, 'events': True, 'marks': True}


def arr(kind, v):
    return {'$content': kind, '$data': v} if v else {'$content': kind}


def cooldowns(rows=ROWS):
    names, exp, var, cat = ([r[i] for r in rows] for i in range(4))
    kinds = sorted(set(names))
    return synth.code_section(E.SEC, {
        '$0xc7328abf': {'$0x98874c72': arr('int_array', [5]), E.K_EXPIRE: arr('int_array', [9 * HOUR])},
        E.K_FC: {E.K_NAMES: arr('int_array', names), E.K_EXPIRE: arr('int_array', exp), E.K_VAR: arr('char_array', var),
                 E.K_CAT: arr('char_array', cat)},
        E.K_FE: {E.K_NAMES: arr('int_array', kinds), **{k: arr('char_array', [1] * len(kinds)) for k in (E.K_ATTRACT, E.K_ENGAGE, E.K_EXHAUST)}},
        E.K_SPAWNS: arr('int64_array', [1, 2, 3])})


def marks(n=2):
    return synth.code_section(WR.SEC_MARKS, {WR.K_MARKS: [{'$data': '0x2be6afc%d' % i} for i in range(n)]})


def save(rows=ROWS, n=2, now=T.NOW, robbed=()):
    """robbed: [(key, the times of its hits, the time in the first list or None)]"""
    clock = {W.K['hour']: 20, W.K['minute']: 30, W.K['second']: 0, W.K['day']: 28, W.K['month']: 8, W.K['year']: 2019}
    first = [{'$key': k, R.K_TIME: at, '$0xd05327ee': [{'$0x53261866': 3}]} for k, _, at in robbed if at is not None]
    hits = [{'$key': k, '$0x018b370f': 0, R.K_HITS: [{R.K_TIME: t, '$0xd7a98cee': 2} for t in ts]} for k, ts, _ in robbed]
    return synth.container([
        (W.SIMPLE, synth.code_section(W.SIMPLE, clock)), (W.PERSIST, synth.code_section(W.PERSIST, clock)),
        (E.SEC, cooldowns(rows)), (WR.SEC_MARKS, marks(n)),
        (R.SEC, synth.code_section(R.SEC, {'$0x3521b964': 0, R.K_LOCS: {R.K_LIST: first, R.K_PLACES: hits}, '$0x68a2234a': {'$0x1f408c3a': 7}})),
        (W.SPAWN, json.dumps({W.SCRIPT: {'$0x%08x' % W.SPAWN: T._nest(W._spawn()[2:] + [W.LAST_TIME], now)}}, separators=(',', ':')).encode())])


def left(b):
    return fl.payload(fl.Save(b).text(E.SEC), E.SEC)[E.K_FC][E.K_EXPIRE]['$data']


def changed(a, b):
    x, y = fl.Save(a), fl.Save(b)
    return {e[0] for e, s, t in zip(x.ents, x.secs, y.secs) if s != t}


class Reset(unittest.TestCase):
    def test_read(self):
        r = WR.read(save(robbed=[(1, [T.NOW - 60], T.NOW - 60)]))
        self.assertEqual(r['events'], {'waiting': 2, 'longestMinutes': 1200})
        self.assertEqual((r['marks'], r['shops']['recent']), ({'count': 2}, 1))

    def test_events(self):
        b = save()
        out, log = savedit.apply(b, {'world': {'reset': {'experimental': True, 'events': True}}})
        self.assertEqual(left(out), [WR.SOON, 30000, 5 * HOUR, N, N, 700, WR.SOON, WR.SOON, WR.MIN - 1])
        self.assertEqual(changed(b, out), {E.SEC})
        want = json.loads(fl.Save(b).text(E.SEC))
        want[fl.CODE][fl.key(E.SEC)][E.K_FC][E.K_EXPIRE]['$data'] = left(out)
        self.assertEqual(json.loads(fl.Save(out).text(E.SEC)), want)
        self.assertEqual([(x['from'], x['to'], x['experimental']) for x in log], [(2, 0, True)])
        self.assertEqual(WR.read(out)['events'], {'waiting': 0, 'longestMinutes': 0})
        self.assertEqual(WR.apply(out, BOTH)[0], WR.apply(out, {'experimental': True, 'marks': True})[0])

    def test_marks(self):
        b = save()
        out, log = WR.apply(b, {'experimental': True, 'marks': True})
        self.assertEqual(bytes(fl.Save(out).text(WR.SEC_MARKS)), marks(0))        # as the game writes a list with nothing in it
        self.assertEqual((changed(b, out), log[0]['from']), ({WR.SEC_MARKS}, 2))

    def test_again_and_nothing_to_do(self):
        out, log = WR.apply(save(), BOTH)
        self.assertEqual(len(log), 2)
        self.assertEqual(WR.apply(out, BOTH), (out, []))
        b = save([(22, 30000, 0, 0), (44, N, 0, 1)], 0)
        self.assertEqual(WR.apply(b, BOTH), (b, []))
        self.assertEqual(savedit.apply(b, {'world': {'reset': BOTH}}), (b, []))
        self.assertEqual(WR.apply(b, None), (b, []))

    def test_refused(self):
        b = save()
        for bad, code in (({'events': True}, 'experimental_off'), ({'experimental': 1, 'events': True}, 'experimental_off'),
                          ({'experimental': True}, 'bad_request'), ({'experimental': True, 'events': 1}, 'bad_request'),
                          ({'experimental': True, 'events': False}, 'bad_request'), ({**BOTH, 'fences': True}, 'bad_request'), (['events'], 'bad_request')):
            with self.assertRaises(fl.FeatureError) as e:
                WR.apply(b, bad)
            self.assertEqual(str(e.exception), code, bad)
        odd = synth.container([(E.SEC, synth.code_section(E.SEC, {E.K_FC: {E.K_NAMES: arr('int_array', [1, 2]), E.K_EXPIRE: arr('int_array', [HOUR]),
                                                                          E.K_VAR: arr('char_array', [0, 0]), E.K_CAT: arr('char_array', [0, 0])}})),
                               (WR.SEC_MARKS, synth.code_section(WR.SEC_MARKS, {WR.K_MARKS: 3}))])
        r = WR.read(odd)
        self.assertEqual({r[k].get('problem') for k in ('shops', 'events', 'marks')}, {'layout_changed'})
        for k in WR.PARTS:
            with self.assertRaises(fl.FeatureError) as e:
                WR.apply(odd, {'experimental': True, k: True})
            self.assertEqual(str(e.exception), 'layout_changed')

    def test_copied_to_another_save(self):
        edits = {'world': {'reset': BOTH}}
        with mock.patch.object(copyedits, '_money', return_value=[]), mock.patch.object(copyedits, '_ammo', return_value=[]), \
                mock.patch.object(copyedits, '_stats', return_value=[]):                   # these saves have no inventory
            out, skipped = copyedits.translate(save(), save([(22, 30000, 0, 0)], 0), edits)
        self.assertEqual((out['world'], skipped, copyedits.count(edits)), ({'reset': BOTH}, [], 2))


class Robbed(unittest.TestCase):
    def times(self, b):
        x = fl.payload(fl.Save(b).text(R.SEC), R.SEC)[R.K_LOCS]
        return ({r['$key']: r[R.K_TIME] for r in x[R.K_LIST]}, {r['$key']: [h[R.K_TIME] for h in r[R.K_HITS]] for r in x[R.K_PLACES]})

    def test_both_lists_stay_equal(self):
        now, day = T.NOW, T.DAY
        b = save(robbed=[(1, [now - 90 * day, now - 3 * day, now - 60], now - 60), (2, [now - 40 * day], now - 40 * day), (3, [now - 60], None),
                         (4, [now - 9 * day], now - 60)])
        out, _ = R.apply(b, T.PICK)
        old = now - R.OLD
        first, hits = self.times(out)
        self.assertEqual(first, {1: old, 2: now - 40 * day, 4: old})
        self.assertEqual(hits, {1: [now - 90 * day, old, old], 2: [now - 40 * day], 3: [now - 60], 4: [now - 9 * day]})
        self.assertEqual(changed(b, out), {R.SEC})
        self.assertEqual(R.apply(out, T.PICK), (out, []))

    def test_a_young_clock(self):
        """Chapter 1 or 2 with a clock that hasn't run 30 days: offered before 1.71.0 and then refused."""
        now = 12 * T.DAY
        b = save(now=now, robbed=[(1, [now - 60], now - 60)])
        out, log = R.apply(b, T.PICK)
        self.assertEqual((self.times(out), log[0]['from']), (({1: R.FIRST}, {1: [R.FIRST]}), 1))
        self.assertEqual((R.read(out)['recent'], R.apply(out, T.PICK)), (0, (out, [])))


class Page(unittest.TestCase):
    js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')

    def test_wired_in(self):
        for s in ('${resetGroup(s)}', "a === 'world-reset'", "'world.reset': 'Reset the world'", "{tab: 'world', find: 'Reset the world'}",
                  'w.reset?.events &&', 'w.reset?.marks &&', "k === 'reset' ?", 'now?.reset?.shops?.recent'):
            self.assertIn(s, self.js)
        app = (ROOT / 'engine' / 'app.py').read_text(encoding='utf-8')
        self.assertIn("'season', 'reset'", app)
        self.assertIn("('reset', worldreset)", app)

    def test_translated(self):
        block = self.js[self.js.index('function resetGroup'):self.js.index('// ---- Teleport (teleport.py')]
        texts = ['Reset the world', 'Robbed places', 'Street events', 'New marks on clothes', 'Open and fill them again', 'End the wait', 'Remove the marks',
                 'Shops and banks you robbed should be open and full again right away.',
                 'Events on the street that you passed by or left can turn up again soon, not only after hours of play.',
                 'Clothes you haven’t looked at yet no longer show as new.', 'Robbed in the last two weeks of game time: 12.',
                 'Kinds of events making you wait: 7.', 'Longest wait: about 58 hours of play.', 'Longest wait: about 58 minutes of play.', 'Marked as new: 2.',
                 'Nothing to reset: no place was robbed in the last two weeks of game time.', 'Nothing to reset: no street event makes you wait long in this save.',
                 'Nothing to reset: nothing is marked as new in this save.', 'Street events that make you wait (experimental)', 'Clothes marked as new (experimental)']
        texts += re.findall(r'<span>([A-Z][^<$]*)</span>', block)
        self.assertGreater(len(texts), 26)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            self.assertEqual([t for t in texts if not look(d, t)], [], f.name)


if __name__ == '__main__':
    unittest.main()
