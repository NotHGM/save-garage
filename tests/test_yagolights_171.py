"""The lights of Yago's '90 Elegy on another car (Discord): in both studios, on and off, written as one word each, in
every language."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]

import garage  # noqa: E402
import i18nlook  # noqa: E402
import nodescript  # noqa: E402

APP = (ROOT / 'ui/app.js').read_text('utf-8')

PAGE = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const i = js.indexOf("  const ST_YAGO = '"), j = js.indexOf('  function stLightList(s, car, M) {');
const T = x => x, esc = String, ic = () => '', PM = {}, pmStore = (f, car) => PM[car.id] || {}, pmWrites = (f, car) => car.writes !== false;
const stBulbFits = M => M.fits, stRecWords = car => car.words;
eval(js.slice(i, j).replace(/^  const /gm, '  var '));
const s = {file: 'f'}, car = {id: 'v:1', words: ['aaaaaaaa']}, M = {d: null, fits: new Set([1])}, HQ = {d: {}, fits: new Set([1])};
const rows = (c, m) => [...stYagoUi(s, c, m).matchAll(/data-act="([\w-]+)" data-m="(\w+)" data-slot="(\w+)" data-cat="(\d+)" data-w="(\w+)".*?aria-pressed="(\w+)"/g)].map(x => x.slice(1));
const out = {off: rows(car, M), hq: rows(car, HQ)[0]};
PM['v:1'] = {x: {mg: true, from: '0bba2261', part: '67d607c6', put: ['67d607c6'], drop: []}}; out.on = rows(car, M)[0];
PM['v:1'] = {}; car.words.push('67d607c6'); out.saved = rows(car, HQ)[0];
PM['v:1'] = {y: {mg: true, put: [], drop: ['67d607c6']}}; out.gone = rows(car, M)[0];
out.none = [stYagoUi(s, {...car, writes: false}, M), stYagoUi(s, car, {d: null, fits: null})];
console.log(JSON.stringify(out));
"""


class YagoLights(unittest.TestCase):
    def test_on_and_off(self):
        r = nodescript.run(['node', '-e', PAGE, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        o = json.loads(r.stdout)
        self.assertEqual(len(o['off']), 6)
        self.assertEqual({x[0] for x in o['off']}, {'st-mg-pick'})
        self.assertEqual({x[5] for x in o['off']}, {'false'})
        self.assertEqual(o['off'][0][1:5], ['0bba2261', '04060f02', str(0x04060f02), '67d607c6'])
        self.assertEqual(o['hq'][4], str(0x67d607c6))                  # the studio with imported models takes numbers
        self.assertEqual((o['on'][0], o['on'][5]), ('st-mg-pick', 'true'))      # again: taken off
        self.assertEqual((o['saved'][0], o['saved'][4], o['saved'][5]), ('st-mg-off', '67d607c6', 'true'))
        self.assertEqual((o['gone'][0], o['gone'][5]), ('st-mg-pick', 'false'))
        self.assertEqual(o['none'], ['', ''])

    def test_both_studios_have_it(self):
        self.assertIn('stYagoUi(s, car, LM)', APP)
        self.assertIn('stYagoUi(s, car, CH)', APP)

    def test_the_words_are_the_games_own(self):
        text = APP.split("const ST_YAGO = '", 1)[1].split(']];', 1)[0]
        for name, slot in (('ext_accentlights', 'ext_accentlights'), ('taillights',) * 2, ('brakelights',) * 2, ('platelights',) * 2,
                           ('overheadlights',) * 2, ('int_accentlights',) * 2):
            self.assertIn("'%08x'" % garage.J('lightmod_b_elegy_yago_' + name), text, name)
            if name != 'ext_accentlights':
                self.assertIn("'%08x'" % garage.J('lightmod_' + slot), text, slot)

    def test_in_every_language(self):
        part = APP.split('function stYagoUi(', 1)[1].split('\n  }\n', 1)[0]
        texts = [part.split("esc(T('The lit front", 1)[1].split("')", 1)[0]]
        texts = ['The lit front' + texts[0], 'Lights of Yago’s Elegy', 'Front accent light', 'Tail lights', 'Brake lights', 'Number plate lights', 'Cabin lamps', 'Cabin accent lights']
        for p in sorted((ROOT / 'ui/i18n').glob('*.json')):
            d = json.loads(p.read_text('utf-8'))
            for t in texts:
                got = i18nlook.look(d, t)
                self.assertTrue(got and got != t, (p.stem, t))


if __name__ == '__main__':
    unittest.main()
