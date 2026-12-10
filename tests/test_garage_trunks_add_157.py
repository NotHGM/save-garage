# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.57.0, TRUNKS OF ADDED CARS (garage.py; Discord, lurannh, PS5: a heist bag wouldn't go in the trunk of a car Save
Garage added). An added car gets the trunk row the game gives its model (garagetrunks.py, from game-written saves and
the model's game layout), in the shape the 13 models always had; a model with no evidence gets nothing new; the Trunks
tab's edit of a car added in the same edit is written ("trunkEdit"); the loot values and names come from the game and
from what testers were paid."""
import json
import os
import pathlib
import re
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: E402
import featurelib as fl  # noqa: E402
import garage as g  # noqa: E402
import garagedata as gd  # noqa: E402
import garagetrunks as gtr  # noqa: E402
import money  # noqa: E402
from test_garage_upgrades import _make_garage_save  # noqa: E402
from test_vehicles_all_discovered import veh_save  # noqa: E402
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = pathlib.Path(__file__).resolve().parent.parent
J = money.joaat
THRAX, TEMPESTA, GROWLER, KAMACHO, YOUGA2 = (J(n) for n in ('thrax', 'tempesta', 'growler', 'kamacho', 'youga2'))
BUFFALO6, COMET7 = J('buffalo6'), J('comet7')
# a game-written save of the owner's with a game-made Tempesta (trunk 2) and a free garage spot
GAME = '/home/helm/projects/gta-6-save/research_scratch/player-model/saves-1737/dec/sdimg_SAVEDATASARC0001/SARC0001'
BAG, BILLS, COKE = '0f8b3aa4', 'faef2a6a', 'e60d02f5'
LANGS = ('ar', 'de', 'es', 'fr', 'it', 'ja', 'ko', 'nl', 'pl', 'pt-BR', 'ru', 'zh-CN')


def base_save(cars=()):
    """A synthetic save with a 2-spot and a 1-spot garage, and the compendium sections an add updates."""
    gs, comp = fl.Save(_make_garage_save(list(cars))), fl.Save(veh_save())
    return synth.container([(h, gs.text(h)) for h in (g.SEC_INV, g.SEC_VEH)] + [(e[0], d) for e, d in zip(comp.ents, comp.secs)])


def added(out, before, mh):
    """(the new vehicle row, its child rows in GUID order) of the one car of model mh not in `before`."""
    v = g._view(fl.Save(out).text(money.SEC_INV))
    row, = [r for r in v['vehicles'] if r['guid'] not in before and r['item'] == g.MODELS[mh]['item']]
    return row, sorted(v['kids'].get(row['guid'], ()), key=lambda k: k['guid']), v


def guids(b):
    return {r['guid'] for r in g._view(fl.Save(b).text(money.SEC_INV))['vehicles']}


def tokens(b, row):
    """The JSON tokens (bytes) of a main-list row's ItemId, SlotId, Quantity and flag columns, as written."""
    t = fl.Save(b).text(money.SEC_INV)
    a, _ = fl.walk(t, fl.CODE, fl.key(money.SEC_INV), g.K_INVS)
    inv0 = fl.elements(t, a)[0][0]
    mem = {k: vs for k, vs, _ve in fl.members(t, inv0)}
    cols = {k: (vs, ve) for k, vs, ve in fl.members(t, mem[money.K_MAIN])}

    def tok(k):                                         # a typed array {"$content", "$data"}, or a plain one (the flags)
        vs, ve = cols[k]
        if t[vs] == ord('['):
            return t[vs + 1:ve - 1].split(b',')[row['pos']]
        return fl.typed_values(t, vs)[1][row['pos']]
    return tuple(tok(k) for k in (g.I, g.S, g.Q, g.F))


class TheTable(unittest.TestCase):
    def test_sizes_and_sources(self):
        for name, x in list(gtr.SEEN.items()) + list(gtr.LAYOUT.items()):
            self.assertIn(x[0], (2, 4, 6), name)
            self.assertIn(J(name), g.MODELS, name)
        self.assertFalse(set(gtr.SEEN) & set(gtr.LAYOUT))
        self.assertEqual(gtr.CONFLICTS, {})
        for name, (size, saves, cars, owners) in gtr.SEEN.items():
            self.assertTrue(saves >= 1 and cars >= 1 and owners >= 1, name)
        for name, (size, layout, seen) in gtr.LAYOUT.items():
            self.assertGreaterEqual(seen, gtr.LAYOUT_MIN, name)
            self.assertIn(g.MODELS[J(name)]['class'], g.WEAR_CLASSES, name)
        # the models of the report: game-written rows for each
        for mh, size in ((THRAX, 2), (TEMPESTA, 2), (GROWLER, 2), (KAMACHO, 6)):
            self.assertEqual((g.MODELS[mh]['trunk'], g.TRUNK_FROM[mh]), (size, 'saves'))
        self.assertEqual((g.MODELS[BUFFALO6]['trunk'], g.TRUNK_FROM[BUFFALO6]), (4, 'layout'))
        self.assertIsNone(g.MODELS[YOUGA2]['trunk'])            # a van no save shows, its layout seen once: nothing
        self.assertNotIn(YOUGA2, g.TRUNK_FROM)

    def test_the_13_keep_their_size(self):
        known = {m[1]: m[8] for m in gd.MODELS if m[8]}
        self.assertEqual(len(known), 13)
        for mh, size in known.items():
            self.assertEqual((g.MODELS[mh]['trunk'], g.TRUNK_FROM[mh]), (size, 'garagedata'))
        self.assertEqual(sum(1 for x in g.TRUNK_FROM.values() if x == 'garagedata'), 13)
        self.assertEqual(g.MODELS[J('sanchez')]['trunk'], 0)    # a bike: no trunk, as before

    def test_generator_classes_are_the_wear_classes(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        try:
            import gen_garagetrunks as gen
        finally:
            sys.path.pop(0)
        self.assertEqual(gen.CAR_CLASSES, g.WEAR_CLASSES)
        self.assertEqual(gen.LAYOUT_MIN, gtr.LAYOUT_MIN)

    def test_police_looks_keep_the_tested_rows(self):
        # a police look keeps garagedata's trunk only (the PS5-tested 1.45.0 Police Buffalo had none)
        self.assertFalse(any(s == g.S_TRUNK for _i, s, _e in g._vehicle_child_rows(BUFFALO6, True)))
        self.assertIn((g.TRUNK_ITEM[4], g.S_TRUNK, False), g._vehicle_child_rows(BUFFALO6))


class TheAdd(unittest.TestCase):
    def setUp(self):
        self.base = base_save()

    def test_an_added_thrax_gets_the_games_trunk(self):
        out, log = g.apply(self.base, {'add': [{'model': fl.hexid(THRAX)}]})
        row, kids, _v = added(out, guids(self.base), THRAX)
        tr = [k for k in kids if k['slot'] == g.S_TRUNK]
        self.assertEqual(len(tr), 1)
        self.assertEqual((tr[0]['list'], tr[0]['item'], tr[0]['qty'], tr[0]['eq']), (1, J('vehicle_trunk_storage_2'), 1, False))
        self.assertEqual([(k['item'], k['slot'], k['eq']) for k in kids], g._written_child_rows(THRAX))
        line, = [x for x in log if x.get('step') == 'vehicle']
        self.assertEqual(line['trunk'], 2)
        car, = [c for c in g.read(out)['vehicles'] if c['model'] == fl.hexid(THRAX)]
        self.assertEqual((car['trunk']['size'], car['trunk']['slots']), (2, []))

    def test_same_shape_as_the_13(self):
        # the Thrax's rows are the Comet S2's (one of the 13, also size 2) model for model: wear rows, then the trunk
        out, _ = g.apply(self.base, {'add': [{'model': fl.hexid(THRAX)}, {'model': fl.hexid(COMET7)}]})
        _r1, k1, _v = added(out, guids(self.base), THRAX)
        _r2, k2, _v = added(out, guids(self.base), COMET7)
        shape = lambda kids, name: [('wear' if k['slot'] != g.S_TRUNK else k['item'], k['qty'], k['eq'], k['list'], k['guid'] - kids[0]['guid'])
                                    for k in kids]
        self.assertEqual(shape(k1, 'thrax'), shape(k2, 'comet7'))
        self.assertEqual(tokens(out, k1[-1]), tokens(out, k2[-1]))

    def test_no_evidence_no_new_row(self):
        out, _ = g.apply(self.base, {'add': [{'model': fl.hexid(YOUGA2)}]})
        _row, kids, _v = added(out, guids(self.base), YOUGA2)
        self.assertFalse(any(k['slot'] == g.S_TRUNK for k in kids))
        self.assertEqual([k['slot'] for k in kids], [J('slotid_vmod_youga2_base_wear_%s' % w) for w, _ in g.WEAR_ROWS])

    def test_only_the_models_own_size(self):
        with self.assertRaises(fl.FeatureError) as ctx:
            g._choice({'add': [{'model': fl.hexid(THRAX), 'trunk': 6}]})
        self.assertEqual(ctx.exception.args[0], 'not_supported_yet')
        self.assertEqual(g._choice({'add': [{'model': fl.hexid(THRAX), 'trunk': 2}]})['add'][0]['model'], THRAX)


@unittest.skipUnless(os.path.isfile(GAME), "the owner's game-written save is not on this computer")
class AgainstTheGame(unittest.TestCase):
    def test_byte_for_byte_with_the_games_tempesta(self):
        b = open(GAME, 'rb').read()                     # read only, never written
        v = g._view(fl.Save(b).text(money.SEC_INV))
        game_car, = [r for r in v['vehicles'] if r['item'] == g.MODELS[TEMPESTA]['item']]
        game_tr, = [k for k in v['kids'][game_car['guid']] if k['slot'] == g.S_TRUNK]
        self.assertEqual(game_tr['guid'], game_car['guid'] + 1)          # the game's own row (WHAT COUNTS)
        out, _ = g.apply(b, {'add': [{'model': fl.hexid(TEMPESTA), 'spot': '72254fb4:0'}]})
        _row, kids, _v = added(out, guids(b), TEMPESTA)
        ours, = [k for k in kids if k['slot'] == g.S_TRUNK]
        self.assertEqual(tokens(out, ours), tokens(b, game_tr))         # ItemId, SlotId, Quantity, flag: the same bytes
        self.assertEqual((ours['list'], ours['item'], ours['slot'], ours['qty'], ours['eq']),
                         (game_tr['list'], game_tr['item'], game_tr['slot'], game_tr['qty'], game_tr['eq']))
        self.assertEqual(_v['kids'].get(ours['guid'], []), [])           # empty, as the game's is


class SameSessionTrunkEdit(unittest.TestCase):
    def setUp(self):
        self.base = base_save([{'model': 'chavosxs', 'spot': 0, 'key': 0x1001}])

    def edit(self, **x):
        return dict({'size': 10, 'slots': [{'slotIndex': 0, 'item': BAG, 'qty': 1, 'contents': [{'item': BILLS, 'qty': 99}]}]}, **x)

    def test_the_trunk_of_a_car_added_in_the_same_edit_is_written(self):
        out, log = g.apply(self.base, {'add': [{'model': fl.hexid(THRAX), 'trunkEdit': self.edit()}]})
        car, = [c for c in g.read(out)['vehicles'] if c['model'] == fl.hexid(THRAX)]
        self.assertEqual(car['trunk']['size'], 10)
        slot, = car['trunk']['slots']
        self.assertEqual((slot['slotIndex'], slot['item'], [(c['item'], c['qty']) for c in slot['contents']]), (0, BAG, [(BILLS, 99)]))
        steps = [x['label'] for x in log if x.get('step') == 'trunk']
        self.assertEqual(steps, ['Trunk resized (10-slot): Thrax', 'Trunk contents updated (1 items): Thrax'])
        # a model with no trunk of its own gets one from the edit
        out2, _ = g.apply(self.base, {'add': [{'model': fl.hexid(YOUGA2), 'trunkEdit': {'slots': self.edit()['slots']}}]})
        car2, = [c for c in g.read(out2)['vehicles'] if c['model'] == fl.hexid(YOUGA2)]
        self.assertEqual((car2['trunk']['size'], len(car2['trunk']['slots'])), (6, 1))

    def test_a_trunks_entry_for_a_car_added_earlier_in_the_session(self):
        out, _ = g.apply(self.base, {'add': [{'model': fl.hexid(THRAX)}]})
        car, = [c for c in g.read(out)['vehicles'] if c['model'] == fl.hexid(THRAX)]
        out2, log = g.apply(out, {'trunks': [dict(self.edit(), guid=car['guid'])]})
        car2, = [c for c in g.read(out2)['vehicles'] if c['guid'] == car['guid']]
        self.assertEqual((car2['trunk']['size'], len(car2['trunk']['slots'])), (10, 1))

    def test_rules(self):
        with self.assertRaises(fl.FeatureError) as ctx:             # loose loot in a slot: experimental, as for "trunks"
            g._choice({'add': [{'model': fl.hexid(THRAX), 'trunkEdit': {'slots': [{'slotIndex': 0, 'item': COKE}]}}]})
        self.assertEqual(ctx.exception.args[0], 'experimental_only')
        g._choice({'add': [{'model': fl.hexid(THRAX), 'trunkEdit': {'slots': [{'slotIndex': 0, 'item': COKE}]}}], 'experimental': True})
        for bad in ({'size': 8}, {'slots': 'x'}, {'other': 1}, []):
            with self.assertRaises(fl.FeatureError) as ctx:
                g._choice({'add': [{'model': fl.hexid(THRAX), 'trunkEdit': bad}]})
            self.assertEqual(ctx.exception.args[0], 'bad_request', bad)
        with self.assertRaises(fl.FeatureError) as ctx:             # an edition car's trunk is the game's equipped row
            g._choice({'add': [{'model': fl.hexid(J('dominatorbuggy')), 'edition': True, 'trunkEdit': {'size': 4}}]})
        self.assertEqual(ctx.exception.args[0], 'bad_request')

    def test_a_car_the_save_doesnt_hold_is_refused_not_dropped(self):
        with self.assertRaises(fl.FeatureError) as ctx:
            g.apply(self.base, {'trunks': [dict(self.edit(), guid='%016x' % 0x123456789)]})
        self.assertEqual(ctx.exception.args[0], 'stale_item')

    def test_a_car_taken_out_in_the_same_edit_is_said(self):
        car, = g.read(self.base)['vehicles']
        out, log = g.apply(self.base, {'remove': ['guid:' + car['guid']], 'trunks': [dict(self.edit(), guid=car['guid'])]})
        self.assertEqual(g.read(out)['vehicles'], [])
        self.assertIn('Trunk edit skipped: the car is taken out in this edit', [x['label'] for x in log])


class ValuesAndNames(unittest.TestCase):
    def test_the_values_testers_were_paid(self):
        c = {x['id']: x for x in g.TRUNK_COMMODITIES}
        self.assertEqual(c[BILLS]['unitValue'] * 99, 17820)
        self.assertEqual(c[COKE]['unitValue'], 1200)
        for t in ('4d394efd', '0e75d177', '20b875fc', '38aa25df'):    # T4 to T1: nobody has been paid for them yet
            self.assertIsNone(c[t]['unitValue'])
        p = {x['id']: x for x in g.TRUNK_PRESETS}
        self.assertEqual(p['marked_t5_99']['label'], 'Marked Bills T5 Bag (×99, $17,820)')
        self.assertEqual(p['cocaine_99']['label'], 'Cocaine Bag (×99, $118,800)')
        self.assertEqual(p['weed_99']['label'], 'Weed Bag (×99)')
        for x in list(g.TRUNK_PRESETS) + list(g.TRUNK_COMMODITIES):
            self.assertNotIn('—', x['label'])

    def test_the_view_adds_known_values_only(self):
        veh = {'guid': 10, 'slot': 0}
        view = {'kids': {10: [{'guid': 20, 'slot': g.S_TRUNK, 'item': g.TRUNK_SIZES[6], 'qty': 1}],
                         20: [{'guid': 30, 'slot': g.TRUNK_SLOTS[0], 'item': int(BAG, 16), 'qty': 1}],
                         30: [{'guid': 40, 'slot': g.S_STASH_CONTENT, 'item': int(BILLS, 16), 'qty': 99},
                              {'guid': 41, 'slot': g.S_STASH_CONTENT, 'item': 0x4d394efd, 'qty': 50},
                              {'guid': 42, 'slot': g.S_STASH_CONTENT, 'item': int(COKE, 16), 'qty': 2}]}}
        res = g._trunk_view(view, veh)
        self.assertEqual(res['value'], 17820 + 2400)
        self.assertEqual([c['unitValue'] for c in res['slots'][0]['contents']], [180, None, 1200])

    def test_the_four_unnamed_items(self):
        names = {x['id']: x['label'] for x in g.TRUNK_COMMODITIES}
        self.assertEqual({k: names[k] for k in ('c4068de5', '8f07f1c7', '1447376b', 'c7e59bac')},
                         {'c4068de5': 'Half Brick Cocaine', '8f07f1c7': 'Imitation Jewelry', '1447376b': 'Acid', 'c7e59bac': 'Jewelry'})
        self.assertEqual(names['849efa14'], 'Shrooms')
        veh = {'guid': 10, 'slot': 0}
        view = {'kids': {10: [{'guid': 20, 'slot': g.S_TRUNK, 'item': g.TRUNK_SIZES[2], 'qty': 1}],
                         20: [{'guid': 30, 'slot': g.TRUNK_SLOTS[0], 'item': 0x970d49ae, 'qty': 1}],
                         30: [{'guid': 40, 'slot': g.S_STASH_CONTENT, 'item': 0xc4068de5, 'qty': 32}]}}
        self.assertEqual(g._trunk_view(view, veh)['slots'][0]['contents'][0]['label'], 'Half Brick Cocaine')

    def test_fill_to_dollars(self):
        # the page's "Fill all to $": the most Marked Bills T5 within the target, 1 to 99, at the catalogue's unit
        js = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertIn('const GA_TR_T5 = 180;', js)
        body = js[js.index("if (a === 'ga-tr-fillval') {"):]
        body = body[:body.index('return; }')]
        self.assertIn("c.id === 'faef2a6a')?.unitValue || GA_TR_T5", body)
        self.assertIn('Math.floor(dollars / unit)', body)
        self.assertNotRegex(js[js.index('function gaTrunks('):js.index('function gaTrunkRender(')], r'\b3600\b|356\.4k|158\.4k')
        node = 'const unit=180,qtyMax=99,f=d=>Math.max(1,Math.min(qtyMax,Math.floor(Math.max(unit,d)/unit)));' \
               'console.log(JSON.stringify([f(17820),f(10000),f(1),f(1e9)]))'
        r = nodescript.run(['node', '-e', node], capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(r.stdout), [99, 55, 1, 99])


class ThePage(unittest.TestCase):
    def test_the_trunks_tab_lists_cars_being_added(self):
        js = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertIn('const vehs = [...(G.vehicles || []), ...gaTrunkNew(s.file)]', js)
        self.assertIn("...(a.trunkEdit && !a.edition ? {trunkEdit: gaTrunkOut(a.trunkEdit)} : {})", js)        # gaEdit
        self.assertIn("{trunkEdit: gaTrunkOut(a.trunkEdit)} : {})});", js)                                      # gaMerge
        self.assertIn('a?.trunkEdit && gaTrunkExp(G, a.trunkEdit)', js)                                          # gaNeedsExp
        self.assertIn("w === 'new' ? 'Being added'", js)
        for code in LANGS:
            d = json.loads((ROOT / 'ui' / 'i18n' / ('%s.json' % code)).read_text('utf-8'))
            self.assertTrue(d.get('Being added'), code)
            self.assertNotIn('—', d['Being added'])


if __name__ == '__main__':
    unittest.main()
