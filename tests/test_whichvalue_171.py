# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, ieth0n: "A value can't be used", "how i change the value"): save_out_of_range and save_bad_value said
that a value was wrong and never which. The engine now says which part of the edit it was, whatever the refusal
(savedit.named), and the card names the page to open. Synthetic saves only."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: F401,E402  (puts engine/ on the path)
import money  # noqa: E402
import nodescript  # noqa: E402
import savedit  # noqa: E402
import test_problem_cards as PC  # noqa: E402

JS = PC.JS


class Engine(unittest.TestCase):
    def step(self, code, detail=None):
        def fn(*_):
            e = money.SaveError(code)
            if detail:
                e.detail = detail
            raise e
        with self.assertRaises(money.SaveError) as c:
            savedit._step('world.levels', fn)
        return c.exception

    def test_every_refusal_says_which_part(self):
        e = self.step('out_of_range')
        self.assertEqual((str(e), e.part, getattr(e, 'detail', None)), ('out_of_range', 'world.levels', None))
        e = self.step('item_limit', 'lucia')
        self.assertEqual((str(e), e.part, e.detail), ('item_limit', 'world.levels', 'lucia'), 'a detail stays as it is')
        e = self.step('bad_request')
        self.assertEqual(e.part, 'world.levels')
        self.assertTrue(e.detail.startswith('world.levels: '))
        inner = money.SaveError('out_of_range'); inner.part = 'garage'
        self.assertEqual(savedit.named(inner, 'items').part, 'garage', 'the first name counts')

    def test_ammo_money_stats_and_health(self):
        src = (ROOT / 'engine' / 'savedit.py').read_text('utf-8')
        self.assertIn("x = named(SaveError(str(e)), 'money')", src)
        self.assertRegex(src, r"except money\.SaveError as e:\n        raise named\(e, part\)\n    except \(KeyError, ValueError, IndexError, TypeError\)")
        self.assertIn("raise named(SaveError(str(e)), 'world.' + ", src)
        self.assertIn("raise named(SaveError(str(e)), 'raw') from e", src)


@unittest.skipUnless(PC.shutil.which('node'), 'Node.js is not installed')
class Card(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        i = JS.index('  const BAD_PART = {')
        names = JS[i:JS.index('  function badRequestMessage', i)]
        cls.out = PC.node(names + """
console.log(JSON.stringify([problemOf({code: 'save_out_of_range', part: 'world.health'}), problemOf({code: 'save_bad_value', part: 'garage'}),
  problemOf({code: 'save_out_of_range'})].map(p => ({why: p.why, steps: p.steps, raw: p.raw}))));""")

    def test_names_the_page(self):
        a, b, c = self.out
        self.assertIn('under Lucia and Jason can’t be saved like this', a['why'])
        self.assertEqual(a['steps'][0], 'Open Lucia and Jason and take back or change what you set there.')
        self.assertIn('Part: world.health', a['raw'])
        self.assertIn('under Garage', b['why'])
        self.assertEqual(c['steps'], ['Change the value.', 'Save again.'], 'nothing known: as before')

    def test_every_language(self):
        body = JS[JS.index('if (/^save_(out_of_range|bad_value)$/.test(raw) && e.part) {'):]
        t = re.findall(r'`([^`]+)`', body[:700])[:2]
        words = [x.replace('${at}', '{0}') for x in t]
        words = [s for w in words for s in re.split(r'(?<=\.) (?=[A-Z])', w)]
        self.assertEqual(len(words), 3, words)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            for w in words:
                self.assertTrue(d.get(w), (f.stem, w))


if __name__ == '__main__':
    unittest.main()
