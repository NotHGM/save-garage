"""Missions that wait for the player to buy one of two outfits (1.71.0; GitHub #358; Discord, shadowdreams_: Watch It
stuck at "Buy one of the outfits"; engine/storyblock.py OUTFITS A MISSION SELLS).

- Watch It (Chapter 4) and Unwanted Attention (Chapter 1) are missions of storyblock: the bulk adds leave the garments of
  their outfits out until the mission is done.
- They count as stuck only with one outfit owned whole; the way out then takes the garments of both out, except worn ones
  and those a saved outfit uses.
The save tests read a copy (in memory) of a save on the development machine and are skipped where it isn't."""
import json
import re
import unittest
from pathlib import Path
from unittest import mock

import synth  # noqa: F401  (puts engine on sys.path)

import gamelabels
import removeclothes
import savedit
import storyblock as SB

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
SARC2 = Path('/home/helm/projects/gta-6-save/saves/SARC0002')      # Chapter 3: Watch It still to come
REFINED, RELAXED = SB.BY_ID['watchit']['outfits'] if 'watchit' in SB.BY_ID else ((), ())
NEW = ('This mission waits until you buy one of its outfits, but every piece of one is owned already.',
       'Takes out {0} of these clothes, so the shop has an outfit to sell again.',
       '{0} of them stay: a saved outfit uses them.',
       'Give that saved outfit other clothes in the game, save, then download the save again.',
       'A shop has nothing left to buy in a mission',
       'Stuck story missions takes the clothes or guns this mission sells out again, so the shop has something to sell.')


def _read(have, worn=(), saved=(), done=()):
    hold = {'lucia': (set(), set(), {}), 'jason': (set(have), set(worn), {})}
    with mock.patch.object(SB, '_holdings', return_value=hold), mock.patch.object(SB, '_marked', return_value={}), \
            mock.patch.object(SB, '_done', return_value=set(done)), \
            mock.patch.object(removeclothes, '_outfit_garments', return_value={'lucia': set(), 'jason': set(saved)}):
        return {m['id']: m for m in SB.read(b'')['missions']}


class Data(unittest.TestCase):
    def test_the_outfits_are_jasons_clothes(self):
        for mid, rec, sizes in (('watchit', 0xd39f75a7, (3, 4)), ('unwanted', 0x5ae70594, (3, 4))):
            m = SB.BY_ID[mid]
            self.assertEqual(m['title'], gamelabels.OWNER_LABELS[rec])
            self.assertEqual(m['done'], (rec,))
            self.assertEqual(tuple(len(o) for o in m['outfits']), sizes)
            self.assertEqual(SB.ITEMS[mid]['lucia'], [])
            self.assertEqual(sorted(SB.ITEMS[mid]['jason']), sorted(h for o in m['outfits'] for h in o))
            for h in SB.ITEMS[mid]['jason']:
                self.assertTrue(removeclothes._clothing(h, 'jason'), '%08x' % h)
                self.assertFalse(removeclothes.story_kept(h))


class Stuck(unittest.TestCase):
    def test_left_out_of_bulk_adds_until_done(self):
        self.assertEqual(len(_read(())['watchit']['items']['jason']), 7)
        hold = {w: (set(), set(), {}) for w in SB.CHARACTERS}
        for done, there in ((set(), True), ({0xd39f75a7}, False)):
            with mock.patch.object(SB, '_holdings', return_value=hold), mock.patch.object(SB, '_marked', return_value={}), \
                    mock.patch.object(SB, '_done', return_value=done), \
                    mock.patch.object(removeclothes, '_outfit_garments', return_value={}):
                self.assertEqual('%08x' % REFINED[0] in SB.read(b'')['pending']['jason'], there)

    def test_a_few_pieces_are_not_stuck(self):
        m = _read(REFINED[:2] + RELAXED[:3])['watchit']
        self.assertEqual((m['owned']['jason'], m['canFix']), ([], False))

    def test_a_whole_outfit_is(self):
        m = _read(REFINED + RELAXED[:1])['watchit']
        self.assertEqual(len(m['owned']['jason']), 4)
        self.assertTrue(m['canFix'])
        self.assertTrue(m['outfits'])
        self.assertEqual(_read(REFINED, done={0xd39f75a7})['watchit']['owned']['jason'], [])

    def test_worn_and_saved_outfit_pieces_stay(self):
        m = _read(REFINED, worn=REFINED[:1], saved=REFINED[1:])['watchit']
        self.assertFalse(m['canFix'])
        self.assertEqual([(o['worn'], o.get('outfit', False)) for o in m['owned']['jason']], [(True, False), (False, True), (False, True)])


@unittest.skipUnless(SARC2.exists(), 'development save not here')
class Save(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = SARC2.read_bytes()
        have = SB._holdings(cls.b)['jason'][0]
        cls.full = savedit.apply(cls.b, {'items': {'add': [{'owner': 'jason', 'item': '%08x' % h}
                                                           for h in REFINED + RELAXED if h not in have]}})[0]

    def test_the_way_out(self):
        m = {x['id']: x for x in SB.read(self.full)['missions']}['watchit']
        self.assertTrue(m['canFix'])
        out, log = savedit.apply(self.full, {'completion': {'storyBlock': {'missions': ['watchit']}}})
        self.assertFalse({x['id']: x for x in SB.read(out)['missions']}['watchit']['canFix'])
        left = SB._holdings(out)['jason'][0]
        self.assertFalse(any(left.issuperset(o) for o in (REFINED, RELAXED)))
        self.assertEqual(SB._holdings(self.full)['jason'][0] - left, set(REFINED + RELAXED) - left)

    def test_a_saved_outfit_keeps_its_pieces(self):
        keep = {'lucia': set(), 'jason': {REFINED[0], RELAXED[0]}}
        with mock.patch.object(removeclothes, '_outfit_garments', return_value=keep):
            out, log = SB.apply(self.full, {'missions': ['watchit']})
        left = SB._holdings(out)['jason'][0]
        self.assertTrue(keep['jason'] <= left)
        self.assertEqual(left & set(REFINED + RELAXED), keep['jason'])
        self.assertTrue(any(x.get('kept') == 'outfit' for x in log))


class Page(unittest.TestCase):
    def test_the_card(self):
        fix = APP[APP.index('const SB_WHAT = '):]
        fix = fix[:fix.index('const list = sbStuck(C);')]
        self.assertIn("m.outfits ? 'outfits'", fix)
        self.assertIn('!o.outfit', fix)
        self.assertIn('a saved outfit uses them', fix)

    def test_strings_in_every_language(self):
        files = sorted((ROOT / 'ui' / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 16)
        for f in files:
            d = json.loads(f.read_text('utf-8'))
            for k in NEW:
                self.assertTrue(d.get(k), (f.name, k))
                self.assertEqual(re.findall(r'\{\d\}', k), re.findall(r'\{\d\}', d[k]), (f.name, k))
                self.assertNotRegex(d[k], '[—–]')


if __name__ == '__main__':
    unittest.main()
