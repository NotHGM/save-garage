# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""trunkworth-171: what the loot in a stash bag is worth, as a range with a star where the reports differ, added up for a
bag and a trunk, and what each buyer pays of it."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'engine')]
import garage  # noqa: E402
import nodescript  # noqa: E402

JS = (HERE.parent / 'ui' / 'app.js').read_text('utf-8')
C = {c['label']: c for c in garage.TRUNK_COMMODITIES}


def func(name):
    i = JS.index('  function %s(' % name)
    return JS[i:JS.index('\n  }\n', i) + 5]


def line(start):
    i = JS.index(start)
    return JS[i:JS.index('\n', i) + 1]


def part(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i)]


class Values(unittest.TestCase):
    def test_only_what_was_seen_paid_is_sure(self):
        self.assertEqual([k for k, c in C.items() if c.get('sure')], ['Marked Bills T%d' % n for n in (5, 4, 3, 2, 1)] + ['Jewelry', 'Imitation Jewelry'])
        for paid in (89100, 14940, 10800, 1440):                    # marked bills sold at Yasmani's: whole bills every time
            self.assertEqual(paid % C['Marked Bills T5']['unitValue'], 0)

    def test_the_marked_bills_are_whole_multiples_of_the_smallest(self):
        # T1 to T4: a player's own on a PS5 in chapter 4
        self.assertEqual([C['Marked Bills T%d' % n]['unitValue'] for n in (1, 2, 3, 4)], [1800, 3600, 900, 360])
        self.assertEqual([C['Marked Bills T%d' % n]['unitValue'] / 180 for n in (5, 4, 3, 1, 2)], [1, 2, 5, 10, 20])

    def test_ranges_run_upwards(self):
        for c in C.values():
            if c.get('unitHigh'):
                self.assertGreater(c['unitHigh'], c['unitValue'], c['label'])

    def test_every_loot_has_a_value(self):
        self.assertEqual([k for k, c in C.items() if not c['unitValue']], [])
        # one of each, alone in a bag, sold on a PS5 (1 Jan 2027)
        self.assertEqual((C['Jewelry']['unitValue'], C['Imitation Jewelry']['unitValue']), (1050, 50))

    def test_the_same_bags_at_several_buyers(self):
        b = {x['name']: x for x in garage.TRUNK_CATALOG['buyers']}
        for buyer, kind, paid, full in (('Tyrone', 'narcotics', 15690, 15690), ('Yasmani', 'narcotics', 10450, 15690), ('Dunk', 'narcotics', 5240, 15690),
                                        ('Yasmani', 'narcotics', 1500, 2250), ('Dunk', 'narcotics', 750, 2250), ('Tyrone', 'jewelry', 4710, 6600),
                                        ('Dunk', 'jewelry', 1890, 6600), ('Tyrone', 'bills', 1120, 1440)):
            self.assertAlmostEqual(b[buyer][kind], 100 * paid / full, delta=1, msg=(buyer, kind))


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = ("const T = s => s, nf = new Intl.NumberFormat('en'), esc = s => String(s), ic = () => '', S = {keep: {}};\n"
               + func('gaLootWorth') + line('  const gaWorthText =') + part('  const gaWorthHtml =', '  const gaTrunkWorth =') + line('  const gaTrunkWorth =') + func('gaLootTables')
               + 'const cat = %s;\n' % json.dumps(garage.TRUNK_CATALOG)
               + """const id = l => cat.commodities.find(c => c.label === l).id, by = new Map(cat.commodities.map(c => [c.id, c]));
const w = (...x) => gaLootWorth(by, x.map(([l, qty]) => ({item: id(l), qty}))), t = (...x) => gaWorthText(w(...x));
const slots = [{contents: [{item: id('Marked Bills T5'), qty: 99}]}, {contents: [{item: id('Weed'), qty: 10}, {item: '12345678', qty: 5}]}, {}];
console.log(JSON.stringify({t5: t(['Marked Bills T5', 99]), weed: t(['Weed', 99]), one: t(['Jewelry High', 1]), fake: t(['Imitation Jewelry', 5]), none: gaWorthText(gaLootWorth(by, [{item: '12345678', qty: 5}])), t2: t(['Marked Bills T2', 99]),
  unknown: [w(['Marked Bills T5', 1]).unknown, gaLootWorth(by, [{item: '12345678', qty: 5}]).unknown, gaLootWorth(by, [{item: '12345678', qty: 0}]).unknown], stranger: gaLootWorth(by, [{item: '12345678', qty: 1}]).unknown,
  trunk: gaWorthText(gaTrunkWorth({trunkCatalog: cat}, slots)), empty: gaWorthText(gaTrunkWorth({}, [])), tables: gaLootTables(cat),
  html: gaWorthHtml(w(['Weed', 99])), sure: gaWorthHtml(w(['Marked Bills T5', 99])), star: gaWorthHtml(w(['Jewelry High', 1])), nothing: gaWorthHtml(w()), cls: cat.commodities.map(c => gaLootCls(c.id))}));""")
        r = nodescript.run(['node', '-e', src], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-1500:])
        cls.out = json.loads(r.stdout)

    def test_a_bags_worth(self):
        o = self.out
        self.assertEqual((o['t5'], o['t2']), ('$17,820', '$356,400'))
        self.assertEqual(o['weed'], 'from $44,550 to $59,400\u00a0*')
        self.assertEqual(o['one'], '$210\u00a0*')
        self.assertEqual(o['fake'], '$250')
        self.assertEqual((o['none'], o['empty']), ('', ''))
        self.assertEqual(o['unknown'], [False, True, False])
        self.assertTrue(o['stranger'])

    def test_the_low_and_the_high_end_have_their_own_colour(self):
        o = self.out
        self.assertEqual(o['html'], '<span class="wv">from <span class="wv-lo">$44,550</span> to <span class="wv-hi">$59,400</span>\u00a0*</span>')
        self.assertEqual(o['sure'], '<span class="wv"><span class="wv-hi">$17,820</span></span>')
        self.assertEqual(o['star'], '<span class="wv"><span class="wv-hi">$210</span>\u00a0*</span>')
        self.assertEqual(o['nothing'], '')

    def test_every_loot_has_a_colour(self):
        css = (HERE.parent / 'ui' / 'styles.css').read_text('utf-8')
        self.assertEqual(len(self.out['cls']), len(C))
        for c in self.out['cls']:
            self.assertRegex(c, r'^ lt lt-\w+$')
            self.assertEqual(css.count('.%s { --lc:' % c.split()[1]), 1, c)
            self.assertEqual(css.count('--%s: #' % c.split()[1]), 2, c)          # the dark themes and the light one
        bills = sorted((c for c in C.values() if c['label'].startswith('Marked Bills')), key=lambda c: -c['unitValue'])
        self.assertEqual([c['label'][-2:] for c in bills], ['T2', 'T1', 'T3', 'T4', 'T5'])      # how the greens fade

    def test_a_trunks_worth_leaves_out_what_isnt_known(self):
        self.assertEqual(self.out['trunk'], 'from $22,320 to $23,820\u00a0*')          # 17,820 and ten weed; an item without a value isn't counted

    def test_all_the_loot_of_the_list_in_one_bag(self):
        self.assertIn('data-preset="all"', JS)
        self.assertIn("contents: pres.flatMap(p => p.contents || [])}", JS)
        texts = ('All {0} in one bag', 'Or a bag with only one of them:', 'Or pick an item and how many:', 'Commodities')
        for p in (HERE.parent / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(p.read_text('utf-8'))
            self.assertEqual([k for k in texts if not d.get(k)], [], p.name)

    def test_loot_put_in_a_slot_comes_in_its_bag(self):
        i = JS.index("if (a === 'ga-tr-putitem') {")
        self.assertIn('{slotIndex: slot, item: loot.bag, qty: 1, contents: [{item: itemId, qty: q}]}', JS[i:i + 1400])
        self.assertIn("const itemGroups = ['Commodities', 'Stash Bags'];", JS)      # a weapon in a slot can't be seen or taken in the game
        bags = {b['id'] for b in garage.TRUNK_BAGS}
        self.assertEqual([c['label'] for c in C.values() if c['bag'] not in bags], [])

    def test_only_a_weapon_or_a_consumable_gets_the_note(self):
        # the game itself puts a beer 6-pack in a trunk slot without a bag (Logger, Pindayho and Patriot 6-Pack in real saves)
        i = JS.index("gtr-noval")
        self.assertIn("!['Weapons', 'Consumables'].includes(itemById.get(sl.item)?.group) ? ''", JS[i - 200:i])
        src = (HERE.parent / 'engine' / 'garage.py').read_text('utf-8')
        self.assertIn('gamelabels.QUALIFIER_LABELS.get(int(chx, 16))', src)

    def test_the_tables_have_every_loot_and_buyer(self):
        for c in C:
            self.assertIn('<th scope="row" data-no-i18n>%s</th>' % c, self.out['tables'])
        self.assertEqual(self.out['tables'].count('data-no-i18n'), len(garage.TRUNK_BUYERS) + len(C))
        self.assertIn('~67%', self.out['tables'])

    def test_every_language(self):
        words = re.findall(r"T\('((?:[^'\\\\])+)'\)", func('gaLootTables')) + ['from {0} to {1}', 'What the loot is worth', 'A bag of 99',
            'Some of the loot here has no known value, so it isn’t counted.']
        self.assertEqual(len(words), 8)
        for p in (HERE.parent / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(p.read_text('utf-8'))
            self.assertEqual([k for k in words if not d.get(k)], [], p.name)


if __name__ == '__main__':
    unittest.main()
