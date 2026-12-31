"""The merge list says which parts this car's own list has too (bloodymane5 on Discord merged the Sandking XL's rims onto an
Impaler, whose own list has both), and the PS5's address box says which of its two addresses is meant."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'engine')]
import nodescript                                                                                     # noqa: E402
from i18nlook import look                                                                             # noqa: E402

UI = os.path.join(HERE, '..', 'ui')
APP = open(os.path.join(UI, 'app.js'), encoding='utf-8').read()


class MergeOwn(unittest.TestCase):
    def own(self, model, cat):
        fn = re.search(r'  const stMgOwnOpts = .*;\n', APP).group(0)
        src = fn + 'console.log(JSON.stringify([...stMgOwnOpts(%s, %d)]))' % (json.dumps(model), cat)
        return json.loads(nodescript.run(['node', '-e', src], capture_output=True, text=True, check=True).stdout)

    def test_the_cars_own_list_of_that_kind(self):
        m = {'cats': [{'id': 1606258253, 'opts': [0x384f468c, 0x42335b50]}, {'id': 5, 'opts': [7]}]}
        self.assertEqual(self.own(m, 1606258253), [0x384f468c, 0x42335b50])
        self.assertEqual(self.own(m, 5), [7])
        self.assertEqual(self.own(m, 6), [])          # no such list on this car
        self.assertEqual(self.own(None, 5), [])       # the car's lists aren't read yet

    def test_the_lists_mark_them(self):
        # both lists: on the studio's own data and on the high quality car files
        for fn, end in (('  function stMergeHq(', '  function stMgKey('), ('  function stMerge(', '  function stFitMove(')):
            body = APP[APP.index(fn):]
            body = body[:body.index(end)]
            self.assertIn('stMgOwnNote(', body, fn)
            self.assertGreaterEqual(body.count('stMgOwnTag()'), 2, fn)       # on a whole list, and on single parts

    def test_lists_without_a_name_come_last(self):
        body = APP[APP.index('  function stMerge('):APP.index('  function stFitMove(')]
        src = body[body.index('    for (const sls of by.values())'):]
        src = src[:src.index("    const head2 =")]
        js = ("const known = sl => ({bullbars: 'Bull bar', rims: 'Rims', a90bda68: 'Whip lights'})[sl] || '';"
              "const by = new Map([['other', ['45080836', 'bullbars', '050257b2', 'a90bda68']], ['wheels', ['rims']]]);"
              + src + "console.log(JSON.stringify([...by]))")
        got = json.loads(nodescript.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [['wheels', ['rims']], ['other', ['bullbars', 'a90bda68', '45080836', '050257b2']]])

    def test_a_car_card_keeps_its_height(self):
        # a car with the Standout mark has three lines: the list's rows may not shrink to the smallest card
        css = open(os.path.join(UI, 'mm-studio.css'), encoding='utf-8').read()
        self.assertIn('grid-auto-rows: max-content', re.search(r'^\.st-cars \{ flex: 1;.*$', css, re.M).group(0))

    def test_the_address_box_names_ipv4(self):
        box = APP[APP.index('data-keep="ipFold"'):]
        self.assertIn('Take the IPv4 one', box[:box.index('</details>')])

    def test_every_language(self):
        texts = ['Own list', 'This car’s own list has all of these too. Pick them there, without a merge.', 'Two addresses there? Take the IPv4 one: four numbers with dots between them.',
                 'Parts marked “Own list” are in this car’s own list too. Pick them there, without a merge.']
        for f in sorted(os.listdir(os.path.join(UI, 'i18n'))):
            if not f.endswith('.json'):
                continue
            d = json.load(open(os.path.join(UI, 'i18n', f), encoding='utf-8'))
            if len(d) < 1000:
                continue
            for t in texts:
                self.assertTrue(look(d, t), (f, t))
            self.assertIn(d['Own list'], d[texts[-1]], f)      # the note names the mark as it stands on the part


if __name__ == '__main__':
    unittest.main()
