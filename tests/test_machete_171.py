# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0: the Machete can be added like the other melee weapons (it was the only one of them the catalogue left out)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine')); sys.path.insert(0, str(ROOT / 'tests'))
import synth  # noqa: E402,F401
import compendium  # noqa: E402
import guns  # noqa: E402
import items  # noqa: E402
import savedit  # noqa: E402
import test_outfits as T  # noqa: E402
import weapontypes  # noqa: E402

MACHETE, BAT = 0xed6e6008, 0x29e48687


class Machete(unittest.TestCase):
    def test_every_melee_weapon_is_offered(self):
        kinds = next(d for d in vars(weapontypes).values() if isinstance(d, dict) and MACHETE in d)
        melee = {h for h, v in kinds.items() if v[0] == 'melee'}
        self.assertGreater(len(melee), 30)
        self.assertEqual([hex(h) for h in sorted(melee) if h not in items.ITEMS], [])

    def test_it_is_added_as_the_bat_is(self):
        b = T.save(lucia=T.own_outfit(), lucia_owned=T.OWN)
        with patch.object(compendium, 'CANDIDATES', {compendium.T_WEAPONS: []}):       # the small save has no discovery counters
            out, _ = savedit.apply(b, {'items': {'add': [{'owner': 'lucia', 'item': 'ed6e6008'},
                                                         {'owner': 'lucia', 'item': '29e48687'}]}})
        self.assertEqual(items.held_items(out, {MACHETE, BAT}), {MACHETE, BAT})
        _, invs = guns._inventories(items.fl.Save(out).text(items.SEC))
        rows = {}
        for inv in invs:
            for name in items.LISTS:
                table = inv.get(name) or {}
                if items.I not in table:
                    continue
                ids = items._column(table[items.I])
                for i, x in enumerate(ids):
                    if x & items.M32 in (MACHETE, BAT):
                        row = {k: items._column(v)[i] for k, v in table.items()
                               if k not in (items.I,) and len(items._column(v)) == len(ids)}
                        rows.setdefault(x & items.M32, []).append((name, row))
        self.assertEqual({k: len(v) for k, v in rows.items()}, {MACHETE: 1, BAT: 1})
        (la, a), (lb, b2) = rows[MACHETE][0], rows[BAT][0]
        self.assertEqual(la, lb)
        self.assertEqual(sorted(k for k in a if a[k] != b2[k]), ['$0xb4bfeab1'])       # only the row's own number differs


if __name__ == '__main__':
    unittest.main()
