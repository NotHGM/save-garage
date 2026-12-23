"""1.69.0's second round of small fixes, each with what a player saw:

  * GitHub #705: a Priority account's job ended on the first dropped connection, although it was told GarlicSaves' queue
    is waited out; it is sent again within that wait, and Show details has each try;
  * GitHub #503: the community pool's jobs were logged as the backup service's;
  * GitHub #278: the red LED headlights come with gold on every race challenge;
  * GitHub #526: a car driving in the world was called Impounded;
  * the standout search said "No vehicles match" while a list below had the car, and left the configuration looks out;
  * a firewall whose rules Windows won't show is said, not kept quiet."""
import json
import math
import pathlib
import re
import shutil
import sys
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import synth  # noqa: F401  (puts engine/ on the path)
import activities2 as act
import featurelib as fl
import garage
import garlic
import relayworker
import nodescript
from test_activity_unlocks import ALL, save
from test_variant_unlock_states import states

UI = HERE.parent / 'ui' / 'app.js'
CUT = garlic.NetworkError('network: curl: (92) stream not closed cleanly', exit=92)


class PriorityKeepsTrying(unittest.TestCase):
    def job(self, drops, priority=True, wait=60, error=CUT):
        g = garlic.Garlic('https://garlic.invalid', 'k' * 32, '')
        g.queue_wait, g.priority = wait, lambda: priority
        self.now, self.sent, self.said, self.waits = 0.0, 0, [], []

        def curl(*a, **kw):
            self.sent += 1
            if self.sent <= drops:
                raise error
            return {'job_id': 'j1'}

        def pause(s, stop=None):
            self.waits.append(s)
            self.now += s
        g._json, g._pause = curl, pause
        with mock.patch.object(garlic.time, 'monotonic', side_effect=lambda: self.now):
            return g._submit({'operation': 'decrypt'}, __file__, 'f', on_status=self.said.append)

    def test_a_dropped_connection_is_sent_again_within_the_wait(self):
        self.assertEqual(self.job(6, wait=600), 'j1')
        self.assertEqual(self.sent, 7)
        self.assertEqual(self.waits, [3, 6, 9, 9, 18, 27])
        self.assertEqual(len(self.said), 6)
        self.assertEqual(self.said[0], 'no answer from GarlicSaves (curl 92), sending again in 3 s (try 2)')

    def test_it_ends_with_the_wait(self):
        with self.assertRaises(garlic.NetworkError):
            self.job(math.inf, wait=60)
        self.assertLessEqual(self.now, 60)
        self.assertGreater(self.sent, garlic.DOWN_TRIES)

    def test_no_limit_still_ends(self):
        with self.assertRaises(garlic.NetworkError):
            self.job(math.inf, wait=None)
        self.assertLessEqual(self.now, garlic.Garlic.NO_ANSWER_LIMIT)

    def test_everyone_else_as_before(self):
        for kw in ({'priority': False}, {'wait': 0}, {'error': garlic.Unavailable(502)}):
            with self.assertRaises((garlic.NetworkError, garlic.Unavailable)):
                self.job(math.inf, **kw)
            self.assertEqual((self.sent, self.waits), (garlic.DOWN_TRIES, [3, 6, 9]), kw)
        self.assertEqual(self.said[0], 'GarlicSaves answered HTTP 502, sending again in 3 s (try 2)')


class TheServicesOwnName(unittest.TestCase):
    def test_the_words_and_who_reads_them(self):
        src = pathlib.Path(relayworker.__file__).read_text('utf-8')
        self.assertNotIn("on_status(\"sent to Save Garage's backup service\")", src)
        for cls, said in ((relayworker.RelayCrypto, "Save Garage's backup service"), (relayworker.PoolCrypto, 'A community console in the Save Garage pool')):
            name = cls._said(cls)
            self.assertEqual(name, said)
            self.assertEqual(garlic.FRONT_SAID.search("%s couldn't be reached (HTTP 502 from the web server), trying again in 3 s" % name)[1], '502')


class RedHeadlights(unittest.TestCase):
    def ids(self, pick):
        """The unlock ids an edit asks for (the rest of the write needs a whole save)."""
        asked = []
        with mock.patch.object(act, '_raise_unlocks', side_effect=lambda b, ids: (asked.extend(ids), (b, []))[1]), \
                mock.patch.dict(act.WRITERS, racechallenges=lambda ed, level: (13, 0)):
            act.apply(save([(act.RED_HEADLIGHTS, 13)]), pick)
        return asked

    def test_only_with_gold_on_every_challenge(self):
        red = act.RED_HEADLIGHTS
        self.assertIn(red, self.ids({'lines': ['racechallenges'], 'level': 'full', 'unverified_ok': True}))
        self.assertNotIn(red, self.ids({'lines': ['racechallenges'], 'level': 'counter', 'unverified_ok': True}))
        self.assertNotIn(red, self.ids({'lines': [], 'extras': ['unlocks']}))

    def test_one_bit_and_nothing_else(self):
        red = act.RED_HEADLIGHTS
        for old, new in ((13, 15), (14, 14)):                 # 14: how the game keeps it once it is unlocked
            out, log = act._raise_unlocks(save([(red, old), (ALL[0], 0)]), [red])
            self.assertEqual((states(out)[red], states(out)[ALL[0]]), (new, 0))
        out, log = act._raise_unlocks(save([(red, 13)]), [red])
        self.assertEqual(list(log[0]['ids'].values()), ['red_led_headlights'])
        self.assertEqual(act._raise_unlocks(save([(ALL[0], 0)]), [red])[1], [])      # a save without the entry


class BackFromTheImpound(unittest.TestCase):
    def test_a_car_out_in_the_world_is_not_called_impounded(self):
        src = pathlib.Path(garage.__file__).read_text('utf-8')
        self.assertIn("'inWorld': where == 'impound'", src)
        doc = {garage.K_TRACK_WORLD: [{garage.K_TRACK_SERIAL: 5}], garage.K_TRACK_IMPOUND: [{garage.K_TRACK_SERIAL: 7}]}
        self.assertEqual(garage._tracked_serials(doc[garage.K_TRACK_WORLD]), {5})
        js = UI.read_text('utf-8')
        i = js.index('  function gaLooseWhere(')
        out = nodescript.run(['node', '-e', js[i:js.index('\n', i)] + """
          console.log(JSON.stringify([{where: 'impound'}, {where: 'impound', inWorld: true}, {where: 'storage', storage: 'pool'}].map(gaLooseWhere)));"""],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), ['Impounded', 'Personal vehicle', 'Phone list'])


NODE = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const grab = n => { const i = src.indexOf('  function ' + n + '('); if (i < 0) throw Error(n); return src.slice(i, src.indexOf('\n  }\n', i) + 4); };
const line = a => { const i = src.indexOf(a); if (i < 0) throw Error(a); return src.slice(i, src.indexOf('\n', i) + 1); };
const body = src.slice(src.indexOf('  const gaListBody ='), src.indexOf('  function gaCalledStandouts('));
const esc = s => String(s), T = s => s, riskTag = () => '', nf = {format: String}, gaClass = c => c, GA_CALL_NOTE = '', GA_FROM_SAVE = '';
const cars = [['a:1', {name: 'Plain One', model: 'm'}], ['a:2', {name: 'Wide Look', model: 'm', look: 1}], ['a:3', {name: 'Game One', model: 'm', game: 1}],
  ['a:4', {name: 'Shamal', model: 'm', called: 1}], ['a:5', {name: 'Rally', model: 'm', mission: 1}]];
const gaIndex = () => ({standouts: new Map(cars), byId: new Map()}), gaDraft = () => ({add: {}}), S = {garage: {}}, gaStandoutPicked = () => ({});
const gaStandoutCard = (X, id, v) => '[' + v.name + ']';
eval(grab('gaStandoutCards') + line('  const gaNoLooks =') + grab('gaConfigLooks') + grab('gaGameStandouts') + grab('gaStandoutList') + body + grab('gaCalledStandouts') + grab('gaMissionLooks')
 + 'const s = {file: "f"}; const all = q => [gaStandoutCards(s, null, q, true), gaConfigLooks(s, q, true), gaGameStandouts(s, q, true), gaCalledStandouts(s, q, true), gaMissionLooks(s, q, true)];'
 + 'console.log(JSON.stringify(["", "wide", "shamal", "plain", "zzz"].map(all)));');
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class StandoutSearch(unittest.TestCase):
    def test_every_list_follows_it_and_the_empty_note_is_true(self):
        none = 'No vehicles match'
        every, wide, shamal, plain, zzz = json.loads(nodescript.run(['node', '-e', NODE, str(UI)], capture_output=True, text=True, check=True).stdout)
        self.assertEqual([re.findall(r'\[([^\]]+)\]', x) for x in every], [['Plain One'], ['Wide Look'], ['Game One'], ['Shamal'], ['Rally']])
        for got, i in ((wide, 1), (shamal, 3), (plain, 0)):
            self.assertEqual([k for k, x in enumerate(got) if re.search(r'\[\w', x)], [i])
            self.assertNotIn(none, ''.join(got))
        self.assertEqual(''.join(zzz).count(none), 1)
        for x, i in zip(zzz[1:], ('ga-config-looks', 'ga-game-standouts', 'ga-called-standouts', 'ga-mission-looks')):
            self.assertEqual(x, '<div class="ga-looks" id="%s" hidden></div>' % i)      # its place stays for the next search


if __name__ == '__main__':
    unittest.main()
