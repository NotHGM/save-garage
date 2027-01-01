"""The weapon locker (ui/app.js arMain, ui/weaponspecs.js) and the Trunk section: what is shown about each weapon, and that a
part added in the same edit is put in use (savedit's gunFit, gungear.py 'use')."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import app
import gungear
import savedit
import weapontypes

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
CSS = (ROOT / 'ui' / 'styles.css').read_text(encoding='utf-8')
SPEC = (ROOT / 'ui' / 'weaponspecs.js').read_text(encoding='utf-8')


def block(name):
    """One of the file's three tables as JSON."""
    i = SPEC.index('\n%s: {' % name) + len(name) + 3
    return json.JSONDecoder().raw_decode(SPEC[i:])[0]


class Specs(unittest.TestCase):
    def test_every_weapon_and_version_is_one_the_app_knows(self):
        guns, kits = block('guns'), block('kits')
        self.assertFalse([h for h in guns if int(h, 16) not in weapontypes.WEAPONS])
        self.assertFalse([h for h in kits if int(h, 16) not in weapontypes.KITS])
        self.assertGreater(len(guns), 60)
        self.assertGreater(len(kits), 100)

    def test_ratings_are_out_of_ten_and_firearms_say_their_calibre(self):
        for table in (block('guns'), block('kits')):
            for h, s in table.items():
                for k in ('dr', 'a', 'h', 'r'):
                    if k in s:
                        self.assertTrue(0 < s[k] <= 10, (h, k, s[k]))
        fire = {'pistol', 'revolver', 'smg', 'assault_rifle', 'tactical_rifle', 'sniper_rifle', 'shotgun', 'machine_gun'}
        lack = [h for h, s in block('guns').items() if weapontypes.WEAPONS[int(h, 16)][0] in fire and s.get('m') and not (s.get('c') and s.get('f'))]
        self.assertEqual(lack, [])

    def test_loaded_before_the_page(self):
        html = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
        self.assertLess(html.index('src="weaponspecs.js"'), html.index('src="app.js"'))


class Page(unittest.TestCase):
    def test_a_colour_for_every_type_in_both_themes(self):
        types = set(weapontypes.TYPES)
        self.assertEqual(set(re.findall(r'\[data-wt="(\w+)"\] \{ --wc', CSS)), types)
        for name in set(re.findall(r'--wc: var\((--w-\w+)\)', CSS)):
            self.assertEqual(len(re.findall(re.escape(name) + r': #', CSS)), 2, name)        # dark and light

    def test_in_both_places_and_the_old_way_in_leads_there(self):
        self.assertIn("['trunk', 'Trunk', 'trunk']", JS)
        self.assertIn('wd3Who(s, S.wd.who) + arMain(s, S.wd.who)', JS)                        # Guns and ammo
        self.assertIn("sub === 'locker' ? arMain(s, who) : ofTrunkAll(s, c, sub)", JS)        # Trunk
        self.assertIn("if (b.dataset.v === 'trunk') { S.tab = 'trunk'; S.tkSub = 'outfits';", JS)

    def test_what_is_sent(self):
        self.assertIn('.map(({fit, fitKit, ...p}) => p)', JS)                                 # the page's own marks stay in the page
        self.assertIn('{gunFit: fitEdit(d.items)}', JS)

    def test_texts_in_every_language(self):
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            for s in ('Weapon locker', 'Calibre', 'Effective range', 'Paint and finish', '{0} rounds', 'Shoulder stock', 'Gun handling', 'Full Auto'):
                self.assertTrue(d.get(s), (f.name, s))


class Fit(unittest.TestCase):
    def test_passed_on_only_as_an_object(self):
        use = {'use': [{'owner': 'lucia', 'gun': '5dd5e66d', 'item': '18c1b17b', 'kit': '74890579'}]}
        self.assertEqual(app.patch_edits({'gunFit': use})['gunFit'], use)
        with self.assertRaises(ValueError):
            app.patch_edits({'gunFit': ['x']})

    def test_runs_after_the_parts_are_added_and_only_puts_in_use(self):
        seen, real = [], gungear.apply
        import items
        import guns
        import npcdress
        keep = (items.apply, savedit._apply_core, guns.held_weapons, guns.check_kept, npcdress.hold)
        try:
            items.apply = lambda b, c, **k: (seen.append('items'), (b, []))[1]
            gungear.apply = lambda b, c: (seen.append('fit'), (b, []))[1]
            savedit._apply_core = lambda b, e: (b, [])
            guns.held_weapons, guns.check_kept, npcdress.hold = (lambda b: {}), (lambda *a, **k: None), (lambda b: None)
            try:
                savedit.apply(b'', {'items': {'add': [1]}, 'gunFit': {'use': [1]}})
            except Exception:                        # the checks at the end read a real save; the order is what matters here
                pass
            self.assertEqual(seen, ['items', 'fit'])
            with self.assertRaises(savedit.SaveError):
                savedit.apply(b'', {'gunFit': {'remove': [1]}})
        finally:
            items.apply, savedit._apply_core, guns.held_weapons, guns.check_kept, npcdress.hold = keep
            gungear.apply = real


if __name__ == '__main__':
    unittest.main()
