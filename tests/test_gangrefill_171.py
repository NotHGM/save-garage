"""Gang hideouts full again (engine/gangrefill.py, 1.71.0; geek_x on Discord did it by hand on a PS5): the key valuables of
a cleared operation can be taken once more, and it stays cleared."""
import json
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  the engine's folder on the path
import app
import featurelib as fl
import gangrefill as R
import gangs as G
import hideoutwatches as HW
import savedit
from i18nlook import look
from test_gang_clear import CLEARED, FOUND, LOOT, build, o

ROOT = pathlib.Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
ID = fl.hexid(o(CLEARED))
PICK = {'experimental': True, 'locations': [ID]}


def records(b):
    return {fl.hexid(r[G.K_ID] & fl.M32): r for r in fl.payload(fl.Save(b).text(R.SEC), R.SEC)[G.K_DATA]}


class Refill(unittest.TestCase):
    def setUp(self):
        self.b, owned = build()
        p = mock.patch.object(HW, '_owned', return_value=(owned, {'lucia': set(), 'jason': set()}))
        p.start()
        self.addCleanup(p.stop)

    def test_only_a_cleared_one_is_offered(self):
        got = R.read(self.b)['locations']
        self.assertEqual([x['id'] for x in got], [ID])
        self.assertEqual((got[0]['taken'], got[0]['of'], got[0]['gang']), (1, 1, 'Kolt & Associates'))
        self.assertTrue(records(self.b)[fl.hexid(o(FOUND))][G.K_TASKS][0][G.K_TASK_RESOLVED])     # taken there, not cleared

    def test_only_its_tasks_change(self):
        out, log = savedit.apply(self.b, {'completion': {'gangRefill': PICK}})
        was, now = records(self.b), records(out)
        self.assertEqual([(t[G.K_TASK_PROGRESS], t[G.K_TASK_RESOLVED]) for t in now[ID][G.K_TASKS]], [(0, False)])
        for t in now[ID][G.K_TASKS]:
            t[G.K_TASK_PROGRESS], t[G.K_TASK_RESOLVED] = 1, True
        self.assertEqual(was, now)
        self.assertEqual([(x['label'], x['from'], x['to']) for x in log if x.get('step') == 'gangRefill'], [('Gang hideout full again: June Warehouse', 1, 0)])
        a, z = G.read(self.b), G.read(out)
        self.assertEqual([x['cleared'] for x in a['locations']], [x['cleared'] for x in z['locations']])
        self.assertEqual([x['inSync'] for x in a['locations']], [x['inSync'] for x in z['locations']])
        self.assertEqual(a['clearFound'], z['clearFound'])                 # it isn't offered to be cleared once more
        s0, s1 = fl.Save(self.b), fl.Save(out)
        self.assertEqual([s0.ents[i][0] for i in range(len(s0.secs)) if s0.secs[i] != s1.secs[i]], [R.SEC])

    def test_all_and_twice(self):
        out, _ = R.apply(self.b, dict(PICK, locations='all'))
        self.assertEqual(out, R.apply(self.b, PICK)[0])
        self.assertEqual(R.apply(out, PICK), (out, []))
        self.assertEqual(R.read(out)['locations'], [])

    def test_refused(self):
        for choice, code in (({'locations': [ID]}, 'experimental_off'), ({'experimental': True}, 'bad_request'), (dict(PICK, x=1), 'bad_request'),
                             (dict(PICK, locations=[3]), 'bad_request'), ([ID], 'bad_request'),
                             (dict(PICK, locations=[fl.hexid(o(FOUND))]), 'refill_not_offered'),
                             (dict(PICK, locations=[ID, fl.hexid(o(LOOT))]), 'refill_not_offered'), (dict(PICK, locations=['00000000']), 'refill_not_offered')):
            with self.assertRaises(fl.FeatureError) as e:
                R.apply(self.b, choice)
            self.assertEqual(str(e.exception), code, choice)
        self.assertEqual(R.read(b'')['problem'], 'layout_changed')


class Page(unittest.TestCase):
    def test_wired(self):
        self.assertIn('gangRefill', savedit.COMPLETION_KEYS)
        self.assertIn('gangRefill', [k for k, _ in app.completion_readers(b'')])
        for s in ("k !== 'gangRefill'", "(c?.gangRefill?.locations?.length || 0)", "'completion.gangRefill': ", 'c?.gangRefill?.experimental', 'data-gr-loc=',
                  "a === 'gr-all' || a === 'gr-none'", 'el.dataset.grLoc !== undefined', 'delete draftOf(S.slot).completion.gangRefill', 'save_refill_not_offered: '):
            self.assertIn(s, JS)

    def test_every_language(self):
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            for t in ('Fill gang hideouts again', 'Gang hideouts full again (experimental)', 'You haven’t cleared a gang hideout in this save yet.',
                      'Puts the key valuables back into gang hideouts you’ve already cleared: safes, custom guns, watches and vehicles, so you can rob them again.',
                      'The hideouts stay cleared, and your 100% checklist stays as it is.',
                      'One player did this with a hideout on a PS5, and all three valuables were back.',
                      'That gang hideout can’t be filled again: it isn’t cleared in this save.'):
                self.assertIn(t, JS)
                self.assertTrue(look(d, t), (f.name, t))


if __name__ == '__main__':
    unittest.main()
