# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (a test on a PC, 1 January 2027): three outfits added by Save Garage were all "Outfit 1" in the game's wardrobe. The
number after "Outfit" is the record's flag plus one, and every one was written with 0. Saving now gives each "Outfit" an edit
writes a number of its own; the others stay as they are. Synthetic saves only."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: F401,E402  (puts engine/ on the path)
import outfiteditor as X  # noqa: E402
import outfits as O  # noqa: E402
import savedit  # noqa: E402
import test_outfits as T  # noqa: E402

BASE = '44e21c90'
LISTED = [s for s in O.OUTFIT_ORDER if s != O.HIDDEN]
KITS = [(int(T.OWN[0], 16), int(BASE, 16))]


def flags(b, who='lucia'):
    c = next(c for c in X.read(b)['characters'] if c['key'] == who)
    return {int(s['slot'], 16): s['flag'] for s in c['slots'] if s['kits'] and s['label'] == 'cbe62f7c'}


def target(flag=0, label='cbe62f7c', g=T.OWN[0]):
    return {'kits': [[g, BASE]], 'label': label, 'flag': flag}


def save(numbers):
    return T.save(app=T.appearance(lucia={s: (KITS, T.OUTFIT, n) for s, n in zip(LISTED, numbers)}), lucia_owned=T.OWN)


def edit(b, slots):
    return savedit.apply(b, {'outfitEditor': {'lucia': {'slots': {'%08x' % s: t for s, t in slots.items()}}}})[0]


class Numbers(unittest.TestCase):
    def test_added_outfits_get_the_next_free_numbers(self):
        b = save([0, 1, 3])
        out = edit(b, {LISTED[3]: target(), LISTED[4]: target(), LISTED[5]: target()})
        self.assertEqual([flags(out)[s] for s in LISTED[:6]], [0, 1, 3, 2, 4, 5])

    def test_a_free_number_is_kept(self):
        b = save([5])
        self.assertEqual(flags(edit(b, {LISTED[1]: target()}))[LISTED[1]], 0)        # Outfit 1
        self.assertEqual(flags(edit(b, {LISTED[1]: target(6)}))[LISTED[1]], 6)

    def test_a_changed_outfit_keeps_its_number(self):
        b = save([0, 1, 2])
        out = edit(b, {LISTED[1]: target(1, g=T.OWN[1])})
        self.assertEqual([flags(out)[s] for s in LISTED[:3]], [0, 1, 2])
        # picked by hand and taken already: the next free one
        self.assertEqual(flags(edit(b, {LISTED[1]: target(2)}))[LISTED[1]], 1)

    def test_the_numbers_of_the_others_are_left_alone(self):
        b = save([0, 0, 0])                                  # as an older Save Garage wrote them
        out = edit(b, {LISTED[3]: target()})
        self.assertEqual([flags(out)[s] for s in LISTED[:4]], [0, 0, 0, 1])
        self.assertEqual(O.number(b, b), b)

    def test_a_ready_made_outfit_is_still_known_with_another_number(self):
        o = next(o for o in O.BY_ID.values() if o['who'] == 'lucia' and o['label'] == 'cbe62f7c' and not o.get('story'))
        b = save([0])
        out = savedit.apply(b, {'outfits': {'lucia': [o['id']]}})[0]
        row = next(x for c in O.read(out)['characters'] if c['key'] == 'lucia' for x in c['outfits'] if x['id'] == o['id'])
        self.assertEqual(row['state'], 'has')
        self.assertEqual(flags(out)[int(row['at'], 16)], 1)


class Words(unittest.TestCase):
    def test_the_app_says_the_number_the_game_shows(self):
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertEqual(app.count('T(`In the game: Outfit ${('), 2)
        self.assertIn('value="${(t.flag || 0) + 1}" aria-describedby="oe-flag-help"', app)
        self.assertIn('oeSet(s.file, who, sel, {...t, flag: n - 1})', app)


if __name__ == '__main__':
    unittest.main()
