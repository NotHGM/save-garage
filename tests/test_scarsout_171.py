"""1.71.0 (GitHub #1039, GeorgeBored: "blood marks that won't go away"; jeejeee., armadillojohn, darkknighttazze and
m7girlie on Discord before): a fresh pick of Nicole starts with "Leave out Nicole's scars and bruises" ticked. Edits saved
without the flag stay as they are, and the box unticked is remembered for the next pick."""
import json
import subprocess
import unittest
from pathlib import Path

APP = (Path(__file__).resolve().parents[1] / 'ui/app.js').read_text('utf-8')


def between(a, b):
    i = APP.index(a)
    return APP[i:APP.index(b, i)]


class ScarsOut(unittest.TestCase):
    def run_js(self, tail):
        src = between('  const clScarsOut = ', '\n') + '\n' + between('  function clMandyOnly(', '\n  }\n') + '\n  }\n'
        r = subprocess.run(['node', '-e', 'const S = {wd: {}};\n' + src + tail], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_a_fresh_pick(self):
        got = self.run_js("""
          const f = (...a) => clScarsOut(...a);
          const first = [f('lucia', 'nicole', ['face', 'body']), f('lucia', 'nicole', ['face']), f('lucia', 'vicki', ['body']), f('jason', 'nicole', ['body'])];
          S.wd.clScars = false; const off = f('lucia', 'nicole', ['body']);
          S.wd.clScars = true; const on = f('lucia', 'nicole', ['body']);
          console.log(JSON.stringify({first, off, on}));""")
        self.assertEqual(got, {'first': [{'omitScars': True}, {}, {}, {}], 'off': {}, 'on': {'omitScars': True}})

    def test_an_older_edit_stays(self):
        got = self.run_js("""console.log(JSON.stringify([clMandyOnly('lucia', {preset: 'nicole'}, ['body']),
          clMandyOnly('lucia', {preset: 'nicole', omitScars: true}, ['body'])]));""")
        self.assertEqual(got, [{}, {'omitScars': True}])

    def test_every_way_to_pick_her(self):
        self.assertIn('set({preset: b.dataset.id, parts, ...clScarsOut(who, b.dataset.id, parts),', APP)
        self.assertIn('{preset: p.id, parts: wanted, ...clScarsOut(who, p.id, wanted), ...from}', APP)
        self.assertIn("...(p === 'body' && el.checked ? clScarsOut(who, pick.preset, send) : {})", between('  function onCharLooksPart(el) {', '\n  }\n'))
        self.assertIn('S.wd.clScars = el.checked;', APP)


if __name__ == '__main__':
    unittest.main()
