"""A piece's versions by their own names (1.71.0). Custom hash, Add any item and the Outfit editor listed the versions a
piece is drawn in as "Unnamed version (0x6FA34840)": nobody could know that this one is "left", one boot only. The
names are plain words, and each version is the joaat of its word."""
import json
import os
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  the engine's folder on the path
import charlooks as L
import nodescript
from money import joaat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = open(os.path.join(ROOT, 'ui', 'app.js'), encoding='utf-8').read()


def words():
    block = APP[APP.index('const AH_STATE_WORDS = ('):]
    return ''.join(re.findall(r"'([^']*)'", block[:block.index(").split(' ')")])).split(' ')


def cut(start, end):
    i = APP.index(start)
    return APP[i:APP.index(end, i)]


class VersionNames(unittest.TestCase):
    def test_every_word_is_a_version_the_game_draws(self):
        drawn = set()
        for entry in L.CUSTOM_CACHE.values():
            drawn.update(re.findall(rb'"\$0x3eaddcd7":\{"\$data":"0x([0-9a-f]{8})"', entry))
        import equip                                                       # names known before, from the bundled outfits
        ws = words()
        self.assertEqual(len(ws), len(set(ws)))
        for w in ws:
            h = joaat(w)
            self.assertTrue(('%08x' % h).encode() in drawn or h in equip.STATES, w)

    def test_what_the_player_reads(self):
        js = ("const T = s => s, AH_BASE = '44e21c90';\n" + cut('  const joaat = t => {', '  // a mods set')
              + cut("  const AH_STATE_NAMES = {'809a989f'", '  const AHN = {}')
              + "\nconst say = st => ahStateName('5fbc5b9f', st);\n"
              + "console.log(JSON.stringify([say('44e21c90'), say('6fa34840'), say('b8ccc339'), say('0ca9532a'), say('0134d91d'), say('12345678'),"
              + " ahStateName('809a989f', 'f3fd1eff')]));")
        self.assertEqual(json.loads(nodescript.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout), [
            'Base (0x44E21C90)', 'Left one only (0x6FA34840)', 'Right one only (0xB8CCC339)', 'Without a belt (0x0CA9532A)',
            'ripped knees (0x0134D91D)', 'Unnamed version (0x12345678)', 'Nipple Rings Only #1 (0xF3FD1EFF)'])

    def test_most_versions_have_a_name(self):
        named, total, know = 0, 0, {('%08x' % joaat(w)).encode() for w in words()} | {b'44e21c90'}
        for entry in L.CUSTOM_CACHE.values():
            st = re.findall(rb'"\$0x3eaddcd7":\{"\$data":"0x([0-9a-f]{8})"', entry)
            if len(st) > 1:
                total, named = total + len(st), named + sum(s in know for s in st)
        self.assertGreater(named / total, 0.55)            # (the NPC clothes of charlookscachem.py have rarer ones)


if __name__ == '__main__':
    unittest.main()
