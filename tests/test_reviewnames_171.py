"""The list of changes names what was picked the way the Completion tab does, in the chosen language, not with the save's
own keys ("Collectibles: scantargets", "Unique stunts completed: underthebridge"; 1.71.0)."""
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import collectibles2                                              # noqa: E402
import savedit                                                    # noqa: E402
from i18nlook import look                                         # noqa: E402

APP = (ROOT / 'ui/app.js').read_text(encoding='utf-8')


class ReviewNames(unittest.TestCase):
    def test_no_row_is_made_of_the_saves_own_keys(self):
        for x in ("'Collectibles: ' + c.categories", "'Robberies: ' + cp.", "'Fencing: ' + cp.", "'Activities: ' + cp.", "'Compendium: ' + cp."):
            self.assertNotIn(x, APP)

    def test_every_collectible_has_a_name(self):
        body = APP[APP.index('  const COLL = {'):]
        named = set(re.findall(r"^    ([a-z]+): \['", body[:body.index('\n  };')], re.M))
        extra = APP[APP.index('  const COLL_NAME = '):]
        named |= set(re.findall(r"(\w+): '", extra[:extra.index('};')]))
        picks = {k for k, _, state, _ in collectibles2.CATEGORIES if state in ('proven', 'experimental')} | {'flamingoplaylists'}
        self.assertEqual(picks - named, set())

    def test_the_names_are_translated(self):
        extra = APP[APP.index('  const COLL_NAME = '):]
        names = re.findall(r"\w+: '([^']+)'", extra[:extra.index('};')])
        self.assertEqual(len(names), 5)
        names += ['1 single challenge', '3 single challenges', '1 shooting range course', '9 shooting range courses',
                  'Every card but one player per set (experimental)', 'Animals', 'Weapons', 'Challenges', 'Robberies', 'Fencing',
                  'Activities', 'Collectibles', 'Compendium', 'All', '1,300 changes']
        for f in sorted((ROOT / 'ui/i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for t in names:
                with self.subTest(lang=f.stem, text=t):
                    self.assertTrue(look(d, t))

    def test_rows_of_one_name_are_one_row(self):
        i = APP.index('  function sameLines(rows) {')
        body = APP[i:APP.index('\n  }', i) + 4]
        js = '''const nf = new Intl.NumberFormat('en'), T = x => x;
%s
const jump = {label: 'Stunt jumps: found', value: 'no', newValue: 'yes'}, one = {label: 'Fish caught', value: 1, newValue: 2};
console.log(JSON.stringify(sameLines([jump, one, ...Array(1299).fill(jump), {label: ''}, {label: ''}, {label: ''}])));''' % body
        r = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True)
        self.assertEqual([(c['label'], c.get('plain')) for c in json.loads(r.stdout)],
                         [('Stunt jumps: found', '1,300 changes'), ('Fish caught', None), ('', None), ('', None), ('', None)])
        self.assertIn('...sameLines(Object.values(d.stats))', APP)

    def test_the_stunt_counters_have_words(self):
        self.assertEqual(set(savedit.STUNT_WORDS), set(savedit.STUNT_KINDS))
        self.assertEqual(savedit.STUNT_WORDS['underthebridge'], 'under the bridge')


if __name__ == '__main__':
    unittest.main()
