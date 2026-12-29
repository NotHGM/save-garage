# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Saving and sharing in the new Wardrobe (1.70.0; the owner, 28 Dec 2026: "make it easier to find ways to export and
import share codes and also save the outfits you make"): Save outfit, Copy code and Import code in the footer, a code pasted
anywhere, and one list with the page's My outfits (ui/wardrobe/looks.js sync, toPage; app.js nw3Host myOutfits)."""
import json
import re
import unittest

import test_wardrobe3d_looks as T

ROOT, WD, NODE = T.ROOT, T.WD, T.NODE
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
INDEX = (WD / 'index.js').read_text('utf-8')

LIB = '''
const lib = [], log = [];
const withPage = (ctx, on = true) => { if (on) ctx.host.myOutfits = {
  list: async () => { log.push('list'); return JSON.parse(JSON.stringify(lib)); },
  add: async os => os.map(o => { const id = String(lib.length + 1).padStart(12, '0'); lib.push({...o, id, at: 5}); log.push('add'); return id; }),
  rename: async (id, name) => { lib.find(o => o.id === id).name = name; log.push('rename'); return true; },
  remove: async id => { lib.splice(lib.findIndex(o => o.id === id), 1); log.push('remove'); return true; }}; return ctx; };
const tick = () => new Promise(r => setTimeout(r, 30));
const names = async c => (await c.looks.list('mine', 'lucia')).map(l => l.name);
'''


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Library(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        T.Looks.setUpClass()
        cls.path = T.Looks.path

    @classmethod
    def tearDownClass(cls):
        T.Looks.tearDownClass()

    run_js = T.Looks.run_js

    def test_saved_here_is_on_the_page_and_back(self):
        out = self.run_js(LIB + '''
const a = withPage(make());
const id = a.looks.saveLook('Beach fit', {outfit: {who: 'lucia', pieces: [{id: '0008a1ae'}, {id: '11111111'}]}});
await a.looks.settled?.(); await tick();
out.lib = lib.map(o => [o.name, o.character, o.kits.map(k => k[0])]);
out.app = JSON.parse(mem.get('sg-wdx-looks')).looks.map(l => l.app);
a.looks.renameLook(id, 'Pool fit'); await tick(); out.renamed = lib[0].name;
// one saved on the page shows here when the editor opens; the one already in both isn't doubled
lib.push({id: 'aaaaaaaaaaaa', character: 'lucia', label: 'cbe62f7c', flag: 0, name: 'From the page', kits: [['22222222', '44e21c90']], at: 9});
const b = make(); withPage(b); await b.looks.sync(); await tick(); out.both = (await names(b)).sort();
// deleted on the page: gone here too
lib.splice(0, 1); await b.looks.sync(); await tick(); out.gone = await names(b);
// the page's file lost: what is here goes back into it
lib.length = 0; await b.looks.sync(); await tick(); out.back = lib.map(o => o.name);''')
        self.assertEqual(out['lib'], [['Beach fit', 'lucia', ['0008a1ae', '11111111']]])
        self.assertEqual(out['app'], ['000000000001'])
        self.assertEqual(out['renamed'], 'Pool fit')
        self.assertEqual(out['both'], ['From the page', 'Pool fit'])
        self.assertEqual(out['gone'], ['From the page'])
        self.assertEqual(out['back'], ['From the page'])

    def test_a_file_with_several_is_kept_once(self):
        out = self.run_js(LIB + '''
const a = withPage(make());
const o = (n, k) => ({character: 'lucia', label: 'cbe62f7c', flag: 0, name: n, kits: [[k, '44e21c90']]});
out.n = [a.looks.keepAll([o('One', '0008a1ae'), o('', '11111111'), o('One again', '0008a1ae')]), a.looks.keepAll([o('One', '0008a1ae')])];
await tick(); out.names = (await names(a)).sort(); out.lib = lib.length;''')
        self.assertEqual(out['n'], [2, 1], 'the ones in the list already count as done, so the sheet closes')
        self.assertEqual(out['names'], ['Lucia 1', 'One'])
        self.assertEqual(out['lib'], 2)

    def test_without_the_page_they_stay_in_the_browser(self):
        out = self.run_js(LIB + '''
const a = make(); a.looks.saveLook('Alone', {outfit: {who: 'lucia', pieces: [{id: '0008a1ae'}]}}); await a.looks.sync(); await tick();
out.names = await names(a); out.lib = lib.length;''')
        self.assertEqual(out, {'names': ['Alone'], 'lib': 0})


class Studio(unittest.TestCase):
    @unittest.skipUnless(NODE, 'Node.js is not installed')
    def test_what_counts_as_a_pasted_code(self):
        out = T.nodescript.run([NODE, '--input-type=module', '-e', '''
const {PASTED} = await import(%s);
console.log(JSON.stringify(['SG2-L-QHXP7-G0R00', 'Try this fit: sg2-j-qhxp7-g0r00 its fire', 'https://x.dev/demo#wdx=SG2-L-QHXP7', 'SG1-L-AAAA', 'red dress', 'SGV2-83NSEHwSy0CG', 'USSG2-L-QHXP7'].map(s => PASTED.test(s))));''' % json.dumps((WD / 'index.js').as_uri())],
                               capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(out.stdout), [True, True, True, True, False, False, False], out.stderr)

    def test_the_buttons(self):
        for k, label in (('save', 'Keep outfit'), ('code', 'Copy code'), ('import', 'Paste a code')):
            self.assertRegex(INDEX, r'data-wdx-keep="%s"|keepBtn\(\'%s\'|\[\'%s\', \'%s\'' % (k, k, k, label))
            self.assertIn(label, INDEX)
        self.assertIn("addEventListener('paste'", INDEX)
        share = (WD / 'share.js').read_text('utf-8')
        self.assertIn("${tab === 'import' ? esc(W.importH) :", share, 'the import sheet is not titled "Share this look"')
        body = APP[APP.index('      myOutfits: {'):]
        for k in ('list', 'add', 'rename', 'remove'):
            self.assertRegex(body[:900], r'\b%s: ' % k)

    def test_the_page_drops_the_studios_copy(self):
        self.assertTrue(re.search(r'function myoStudioDrop\(', APP))


if __name__ == '__main__':
    unittest.main()
