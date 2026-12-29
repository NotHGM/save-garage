# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""yasmaniChain (Story fixes, Experimental, GitHub #910): the Buffalo Skull Chain was lost before Yasmani bought it. The
sale and his list look finished afterwards, in three sections; nothing else changes. Refused while somebody has the chain."""
import json
import pathlib
import re
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import moseslist as ML  # noqa: E402
import moseslost as M  # noqa: E402
import storyfixes as F  # noqa: E402
import test_storyfixes as base  # noqa: E402
import yasmanichain as Y  # noqa: E402

OTHER, OTHER_TAG = 0xc2019d83, 0x9086bff6
SOLD = {i: (1089, 3) for i in Y.SOLD}
OPEN = {**SOLD, **{Y.SALE: (0, 2), Y.LIST: (1024, 2)}}
FINISHED = {**SOLD, **{Y.SALE: Y.DONE, Y.LIST: Y.DONE}}


def rows(k, r):
    return '"%s":[%s]' % (k, ','.join(r))


def ref(i):
    return '{"$data":"0x%08x"}' % i


def ao(jobs, active):
    return '{"%s":{"%s":{"%s":{%s,%s}}}}' % (
        ML.SCRIPT, fl.key(ML.SEC), ML.INNER,
        rows(ML.K_ALL, ['{"%s":%s,"%s":57119,"%s":%d,"%s":%d}' % (ML.K_ID, ref(i), ML.K_TIME, ML.K_FLAGS, f, ML.K_STATE, s)
                        for i, (f, s) in [(OTHER, (0, 2))] + list(jobs.items())]),
        rows(ML.K_ACTIVE, ['{"%s":%s,"%s":0}' % (ML.K_ID, ref(i), M.K_SINCE) for i in active]))


def disc(flag, found, order):
    return '{"%s":{"%s":{%s,%s,%s}}}' % (
        fl.CODE, fl.key(M.SEC_DISC), rows(M.K_DISCOVERED, map(ref, found)),
        rows(M.K_FLAGSTATE, ['{"%s":%s,"%s":%d}' % (M.K_LOC, ref(i), M.K_SF, f) for i, f in ((OTHER, 128), (Y.LIST, flag))]),
        rows(M.K_ORDER, map(ref, order)))


def tags(ids):
    return '{"%s":{"%s":{%s}}}' % (fl.CODE, fl.key(Y.SEC_TAGS), rows(Y.K_TAGS, [
        '{"%s":%s,"%s":0,"%s":0}' % ((Y.K_TAG, ref(i)) + Y.TAG_REST) for i in ids]))


def save(jobs=OPEN, active=(Y.SALE, OTHER, Y.LIST), flag=256, found=(OTHER, Y.LIST), order=(Y.LIST, OTHER), tag=(OTHER_TAG,)):
    s = fl.Save(base.save())
    secs = [(e[0], t) for e, t in zip(s.ents, s.secs) if e[0] not in Y.SECTIONS]
    return synth.container(secs + [(ML.SEC, ao(jobs, active).encode()), (M.SEC_DISC, disc(flag, found, order).encode()),
                                   (Y.SEC_TAGS, tags(tag).encode())])


STUCK = save()
FIXED = save(FINISHED, (OTHER,), 448, (OTHER,), (OTHER,), (OTHER_TAG, Y.TAG))


def holding(on):
    return mock.patch.object(Y.items, 'held_items', lambda b, ids: {Y.CHAIN} if on else set())


class Fix(unittest.TestCase):
    def state(self, b):
        return [f for f in F.read(b)['fixes'] if f['key'] == Y.KEY][0]

    def test_states(self):
        with holding(False):
            for name, b, want in (
                    ('stuck', STUCK, 'stuck'), ('tracked on the map', save(flag=320), 'stuck'),
                    ('sale at 1024', save({**OPEN, **{Y.SALE: (1024, 2)}}), 'stuck'),
                    ('finished', FIXED, 'done'), ('chain not stolen', save({**SOLD, **{Y.LIST: (1024, 2)}}, (OTHER, Y.LIST)), 'clear'),
                    ('ring not sold', save({**OPEN, **{Y.SOLD[0]: (0, 2)}}), 'unknown'),
                    ('sale not active', save(active=(OTHER, Y.LIST)), 'unknown'), ('tag there', save(tag=(Y.TAG,)), 'unknown'),
                    ('not on offer', save(flag=64), 'unknown')):
                with self.subTest(name):
                    f = self.state(b)
                    self.assertEqual((f['state'], f['canFix'], f['status']), (want, want == 'stuck', 'experimental'))

    def test_the_edit(self):
        with holding(False):
            new, log = F.apply(STUCK, {Y.KEY: True})
            self.assertEqual(log[0]['fix'], Y.KEY)
            a, b = fl.Save(new), fl.Save(FIXED)
            self.assertEqual([e[0] for e in a.ents], [e[0] for e in b.ents])
            self.assertEqual(list(a.secs), list(b.secs))    # byte for byte, every section
            self.assertEqual(len(new), len(STUCK))
            self.assertEqual(F.apply(new, {Y.KEY: True}), (new, []))

    def test_not_while_somebody_has_the_chain(self):
        with holding(True):
            self.assertEqual((self.state(STUCK)['state'], self.state(STUCK)['canFix']), ('held', False))
            with self.assertRaises(fl.FeatureError) as e:
                F.apply(STUCK, {Y.KEY: True})
            self.assertEqual((str(e.exception), e.exception.detail), ('fix_not_applicable', 'held'))

    def test_a_pocket_that_cannot_be_read(self):
        with mock.patch.object(Y.items, 'held_items', side_effect=fl.FeatureError('layout_changed')):
            self.assertEqual(self.state(STUCK)['state'], 'unknown')

    def test_the_ids(self):
        self.assertEqual((Y.SALE, Y.LIST, Y.TAG, Y.CHAIN), (0x65a2b791, 0xced3fece, 0x9bdfcf6a, 0xc1b6e209))


class Page(unittest.TestCase):
    def test_experimental_and_in_every_language(self):
        ui = pathlib.Path(F.__file__).resolve().parents[1] / 'ui'
        js = (ui / 'app.js').read_text(encoding='utf-8')
        self.assertTrue('yasmaniChain: SF_YASMANI' in js)
        a = js.index('const SF_YASMANI = ')
        texts = [Y.NAME, F.BY_KEY['raulCall']['name']] + re.findall(r"'([^']{30,})'", js[a:js.index("SF_EXP.push('yasmaniChain')")])
        self.assertEqual(len(texts), 10)
        for f in sorted((ui / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in texts:
                self.assertTrue(t in d, (f.name, t))


if __name__ == '__main__':
    unittest.main()
