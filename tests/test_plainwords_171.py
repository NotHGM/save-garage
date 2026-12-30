"""1.71.0: two texts players asked about on Discord. The switch over the characters' clothes said "Take off Jason's own
clothes where the outfit has its own", and an outfit with one top could say it has none; the Rancher's giant apple."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'engine')]
import i18nlook                                                            # noqa: E402
import standout                                                            # noqa: E402

JS = open(os.path.join(HERE, '..', 'ui', 'app.js'), encoding='utf-8').read()
LANGS = 'ar de es fr hu it ja ko nl pl pt-BR ru tr vi zh-CN zh-TW'.split()


class PlainWords(unittest.TestCase):
    def test_the_clothes_switch(self):
        self.assertIn("lucia: 'Take off what Lucia is wearing first', jason: 'Take off what Jason is wearing first'", JS)
        self.assertNotIn('own clothes where the outfit has its own', JS)
        self.assertNotIn('Not included, Save Garage has no drawing data for it', JS)

    def test_a_second_top_is_called_one_more(self):
        tops = re.search(r"NSW_TOPS = new Set\(\[([^\]]+)\]", JS).group(1)
        slots = dict(re.findall(r"\['([0-9a-f]{8})', '([^']+)'\]", re.search(r'AH_SLOTS = (\[.*?\]\]);', JS, re.S).group(1)))
        self.assertEqual({slots[h] for h in re.findall('[0-9a-f]{8}', tops)}, {'Top', 'Shirt', 'Jacket', 'Sweater or hoodie'})
        self.assertIn("k === 'top' && o.custom.some(e => NSW_TOPS.has(e.slot)) ? 'one more top'", JS)

    def test_the_apple_is_said_on_the_right_truck(self):
        key = re.search(r"GA_NOT_ITS_PART = \{'([0-9a-f]{8}):([0-9a-f]{8})'", JS)
        self.assertEqual(standout.GAME[int(key[1], 16), int(key[2], 16)]['name'], 'Red Apple Orchard Rancher')

    def test_every_language_has_them(self):
        for lang in LANGS:
            d = i18nlook.load(lang) if hasattr(i18nlook, 'load') else __import__('json').load(open(
                os.path.join(HERE, '..', 'ui', 'i18n', lang + '.json'), encoding='utf-8'))
            for text in ('Take off what Lucia is wearing first', 'one more top', 'Left out, because it may not show in the game:',
                         'The giant apple isn’t one of the truck’s parts in the game, so it doesn’t come with it.'):
                self.assertTrue(i18nlook.look(d, text), (lang, text))


if __name__ == '__main__':
    unittest.main()
