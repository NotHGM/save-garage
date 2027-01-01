"""No hunger, tiredness or fitness loss (levels.py HUNGER, SLEEP AND FITNESS LOSS, 1.70.0, GitHub #817): the four timers
beside each character's physique record far ahead, and back. On small synthetic saves shaped as the game writes them."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth
import featurelib as fl
import levels as L

NOW = 1568049065
LUCIA = [(NOW - 40000, 9), (NOW - 90000, 8), (NOW + 60000, 1), (NOW + 90000, 0), (NOW + 9000, 2)]
JASON = [(NOW - 40000, 9), (NOW - 90000, 8), (NOW + 20000, 3), (NOW + 30000, 4), (NOW - 1569466800, 6)]   # just trained
APP = (pathlib.Path(__file__).resolve().parents[1] / 'ui/app.js').read_text(encoding='utf8')


def rows(v):
    return [{L.T_TIME: t, L.T_TYPE: k} for t, k in v]


def save(lucia=rows(LUCIA), jason=rows(JASON), now=NOW):
    recs, stats = {}, []
    for who, tm in (('lucia', lucia), ('jason', jason)):
        recs[L.RECORD[who]] = {'$0xcd1245e5': 120274932, L.PROGRESS: 4, L.WEIGHT_LEVEL: 0, L.WEIGHT_POINTS: 0, '$0xd8540c1f': -22.0,
                               L.LEVEL['muscle']: 1, L.POINTS['muscle']: 0, '$0x9e5680ec': 2, L.LEVEL['cardio']: 1, L.POINTS['cardio']: 38,
                               '$0x62d12a89': 1, L.LEVEL['focus']: 0, L.POINTS['focus']: 0, L.UPDATED: now}
        if tm is not None:
            recs[L.TIMERS[who]] = tm
        for a, v in (('muscle', 1), ('cardio', 1), ('focus', 0), ('weight', 0)):
            stats += [('int32', 'currentlevel', a, L.OWNER[who], v), ('int32', 'numlevelups', a, L.OWNER[who], v),
                      ('int32', 'numleveldowns', a, L.OWNER[who], 0)]
    phys = json.dumps({'$0x24d043f2': {fl.key(L.SEC): {'$0x45a134ec': recs}}}, separators=(',', ':')).encode()
    return synth.container([(L.SEC, phys), (fl.STATS, synth.stats_section(stats))])


def timers(b, who):
    d = json.loads(synth.sections(b)[L.SEC])['$0x24d043f2'][fl.key(L.SEC)]['$0x45a134ec']
    return [(r[L.T_TIME], r[L.T_TYPE]) for r in d[L.TIMERS[who]]]


def shown(b):
    return {c['key']: c['freeze'] for c in L.read(b)['characters']}


class Freeze(unittest.TestCase):
    def test_on(self):
        b = save()
        self.assertEqual(shown(b), {'lucia': {'on': False, 'some': False, 'food': False}, 'jason': {'on': False, 'some': False, 'food': False}})
        out, log = L.apply(b, {'lucia': {'freeze': 1}, 'jason': {'freeze': 1}})
        far = NOW + L.FROZEN_FOR
        self.assertLess(far, 2 ** 31)
        self.assertEqual(timers(out, 'lucia'), [(far, 9), (far, 8), (far, 1), (far, 0), (NOW + 9000, 2)])
        # the waits after a workout go, the two losses they stood for come in, everything else stays
        self.assertEqual(timers(out, 'jason'), [(far, 9), (far, 8), (NOW - 1569466800, 6), (far, 1), (far, 0)])
        self.assertEqual([(x['label'], x['from'], x['to']) for x in log],
                         [('No hunger, tiredness or fitness loss (%s)' % n, 'off', 'on') for n in ('Lucia', 'Jason')])
        self.assertEqual(shown(out), {'lucia': {'on': True, 'some': True, 'food': False}, 'jason': {'on': True, 'some': True, 'food': False}})
        self.assertEqual(L.apply(out, {'lucia': {'freeze': 1}, 'jason': {'freeze': 1}}), (out, []))

    def test_one_character_and_nothing_else(self):
        b = save()
        out, _ = L.apply(b, {'lucia': {'freeze': 1}})
        self.assertEqual(timers(out, 'jason'), JASON)
        a, z = (json.loads(synth.sections(x)[L.SEC])['$0x24d043f2'][fl.key(L.SEC)]['$0x45a134ec'] for x in (b, out))
        a.pop(L.TIMERS['lucia']), z.pop(L.TIMERS['lucia'])
        self.assertEqual(a, z)
        self.assertEqual(synth.sections(b)[fl.STATS], synth.sections(out)[fl.STATS])

    def test_with_a_level(self):
        out, log = L.apply(save(), {'lucia': {'freeze': 1, 'cardio': 3, 'muscle': 2}})
        c = L.read(out)['characters'][0]
        self.assertEqual((c['freeze']['on'], c['levels']['cardio']['value'], c['levels']['muscle']['value']), (True, 3, 2))
        self.assertEqual(len(log), 3)

    def test_off(self):
        on, _ = L.apply(save(), {'lucia': {'freeze': 1}, 'jason': {'freeze': 1}})
        off, log = L.apply(on, {'lucia': {'freeze': 0}})
        self.assertEqual(timers(off, 'lucia'), [(NOW, 9), (NOW, 8), (NOW + L.DECAY_AFTER, 1), (NOW + L.DECAY_AFTER, 0), (NOW + 9000, 2)])
        self.assertEqual(shown(off), {'lucia': {'on': False, 'some': False, 'food': False}, 'jason': {'on': True, 'some': True, 'food': False}})
        self.assertEqual((log[0]['from'], log[0]['to']), ('on', 'off'))
        self.assertEqual(L.apply(save(), {'lucia': {'freeze': 0}})[1], [])

    def test_hunger_and_tiredness_alone(self):                 # 1.71.0 (jhovasugar on Discord: couldn't run with all four)
        far, food = NOW + L.FROZEN_FOR, {'on': False, 'some': True, 'food': True}
        out, log = L.apply(save(), {'lucia': {'freeze': 2}, 'jason': {'freeze': 2}})
        self.assertEqual(timers(out, 'lucia'), [(far, 9), (far, 8)] + LUCIA[2:])
        self.assertEqual(timers(out, 'jason'), [(far, 9), (far, 8)] + JASON[2:])      # the waits after a workout stay
        self.assertEqual(shown(out), {'lucia': food, 'jason': food})
        self.assertEqual((log[0]['from'], log[0]['to']), ('off', 'hunger and tiredness only'))
        self.assertEqual(L.apply(out, {'lucia': {'freeze': 2}})[1], [])
        on, _ = L.apply(save(), {'lucia': {'freeze': 1}})           # from all four: strength and cardio go back to normal
        back, _ = L.apply(on, {'lucia': {'freeze': 2}})
        self.assertEqual(timers(back, 'lucia'), [(far, 9), (far, 8), (NOW + L.DECAY_AFTER, 1), (NOW + L.DECAY_AFTER, 0), (NOW + 9000, 2)])
        self.assertEqual(shown(L.apply(back, {'lucia': {'freeze': 1}})[0])['lucia']['on'], True)

    def test_a_meal_later(self):
        far = NOW + L.FROZEN_FOR
        b = save(lucia=rows([(NOW, 9), (far + 500, 8), (far, 1), (far, 0)]))
        self.assertEqual(shown(b)['lucia'], {'on': False, 'some': True, 'food': False})
        out, _ = L.apply(b, {'lucia': {'freeze': 1}})
        self.assertEqual(timers(out, 'lucia'), [(far, 9), (far + 500, 8), (far, 1), (far, 0)])

    def test_another_shape_is_left_alone(self):
        for tm in (None, [], rows(LUCIA[1:]), rows(LUCIA + LUCIA[:1]), [{L.T_TIME: 1.5, L.T_TYPE: 9}, {L.T_TIME: 1, L.T_TYPE: 8}],
                   [dict(r, x=1) for r in rows(LUCIA)]):
            b = save(lucia=tm)
            self.assertIsNone(shown(b)['lucia'], tm)
            with self.assertRaises(fl.FeatureError) as e:
                L.apply(b, {'lucia': {'freeze': 1}})
            self.assertEqual(str(e.exception).split(':')[0], 'levels_layout')
        self.assertIsNone(shown(save(now=2 ** 31 - 1000))['lucia'])          # no room for ten more years

    def test_bad_values(self):
        for v in (3, -1, True, '1', None):
            with self.assertRaises(fl.FeatureError):
                L.apply(save(), {'lucia': {'freeze': v}})


class Page(unittest.TestCase):
    def test_the_switch(self):
        self.assertIn("+ freezeField(L, c.key, dl);", APP)
        self.assertIn("} else if (what === 'freeze') {", APP)
        self.assertIn("if (all[who]?.freeze != null) ch.freeze = all[who].freeze;", APP)      # Max all keeps it
        self.assertIn("{tab: 'world', find: 'No hunger, tiredness or fitness loss'}", APP)


if __name__ == '__main__':
    unittest.main()
