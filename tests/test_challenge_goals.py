# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Names and goals of the 80 menu challenges (engine/challengetext.py)."""
import json
import unittest
from collections import Counter

import synth
import challenges
import challengetext
import featurelib as fl

FULL = ('combat', 'fitness', 'survival', 'vehicle', 'criminal', 'exploration', 'shopping', 'sports')    # the module's order
IDS = list(challengetext.TEXT)


def save():
    """The eight categories, ten challenges each in the module's order (the menu's)."""
    sets, rows = [], [('int32', 'challengescompleted', 0, 'story000', 0), ('float', 'totalprogressmade', 'challengescompleted', 'story000', 0.0)]
    for n, key in enumerate(FULL):
        sid = next(s for s, k, _ in challenges.CATEGORIES if k == key)
        recs = [{'$type': 1423554252, fl.key('pSaveParam'): {'$type': '0x209f39e2'}, fl.key('challengeId'): {'$data': '0x%08x' % i},
                 fl.key('isComplete'): False} for i in IDS[n * 10:n * 10 + 10]]
        sets.append({fl.key('challengeSetId'): {'$data': '0x%08x' % sid}, fl.key('savedChallenges'): recs})
        rows.append(('int32', 'challengescompleted', sid, 'story000', 0))
    return synth.container([(fl.STATS, synth.stats_section(rows)),
                            (challenges.SEC, synth.code_section(challenges.SEC, {fl.key('savedChallengeSets'): sets}))])


class Text(unittest.TestCase):
    def test_all_eighty(self):
        self.assertEqual(len(IDS), challenges.TOTAL)
        self.assertEqual([n for n, c in Counter(t[0] for t in challengetext.TEXT.values()).items() if c > 1], [])
        for title, en, pt in challengetext.TEXT.values():
            self.assertTrue(title and en.endswith('.') and pt.endswith('.'), title)
            self.assertNotIn('—', en + pt)

    def test_every_challenge_has_its_name_and_goal(self):
        cats = {c['key']: c for c in challenges.read(save())['categories']}
        for key in FULL:
            self.assertEqual([c['n'] for c in cats[key]['challenges'] if c['description'] and c['goals']['pt-BR']], list(range(1, 11)), key)
        self.assertEqual(cats['combat']['challenges'][9]['title'], 'High Explosive')
        self.assertEqual(cats['vehicle']['challenges'][1]['title'], 'Wheelie')
        self.assertEqual(cats['survival']['challenges'][4]['title'], 'Zoologist')
        self.assertEqual(cats['exploration']['challenges'][2]['title'], 'Collectible Cards')
        self.assertEqual(cats['shopping']['challenges'][9]['title'], 'Nest Egg')
        self.assertEqual(cats['sports']['challenges'][7]['title'], 'Basketball Pro')
        json.dumps(cats)

    def test_the_name_changes_nothing_that_is_written(self):
        out, log = challenges.apply(save(), {'challenges': ['726a4cf5']})
        self.assertEqual([x['title'] for x in log if x.get('what') == 'challenge'], ['Melee Combat'])
        self.assertEqual([c['id'] for x in challenges.read(out)['categories'] for c in x['challenges'] if c['done']], ['726a4cf5'])


if __name__ == '__main__':
    unittest.main()
