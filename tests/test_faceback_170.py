# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""faceback-170 (GitHub #574; airainchoc on Discord: "changed Lucia for Vicki, played for 2/3 hours, saved, and the next day no
texture for Lucia"). The game had taken the other character's head out of her look records, and Save Garage only pointed to an
earlier download. Her own look is the same kits in every save, so it can go back into those records (charlooks.faceless)."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import test_mandysave_157 as MS

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
OWN = {'preset': 'own', 'parts': ['face', 'hair', 'body']}


def go(b, who='lucia', **c):
    return L.apply(b, {'experimental': True, who: c})[0]


def faceless(b, who='lucia', keep=lambda k: True):
    """The save as the game leaves it: every kit of the other look out of the look records, hers it always keeps still in."""
    s = fl.Save(b)
    t = s.text(L.LOOKS)
    own = L.C.OWN[who]
    cuts = []
    for slot, (span, kits) in L._slots(t, who).items():
        if slot in L.LOOK_SLOTS:
            cuts.append((span, L._text([(k, x) for k, x in kits if (k in own or k not in L._PRESET_KITS)
                                        and not L.is_head(who, k) and keep(k)])))
    for span, new in sorted(cuts, key=lambda c: -c[0][0]):
        t = t[:span[0]] + new + t[span[1]:]
    s.set_text(L.LOOKS, bytes(t))
    return s.build()


class FaceBack(unittest.TestCase):
    def test_her_own_look_goes_back_in(self):
        for who, pid in (('lucia', 'vicki'), ('lucia', 'mandy'), ('jason', 'cal')):
            with self.subTest(who=who, look=pid):
                b = MS.save()
                gone = faceless(go(b, who, preset=pid), who)
                c = L.read(gone)['characters'][who]
                self.assertEqual((c['problem'], c['faceBack']), ('no_look', True))
                out = go(gone, who, **OWN)
                r = L.read(out)['characters'][who]
                self.assertEqual((r['problem'], r['now']), (None, 'own'))
                own = {k for g in L.GROUPS for k, _ in L._preset(who, 'own')[g]}
                for _, _, kits in L.records(fl.Save(out).text(L.LOOKS), who):
                    ks = [k for k, _ in kits]
                    self.assertLessEqual(own, set(ks))
                    self.assertEqual(len(ks), len(set(ks)))
                self.assertEqual(L.apply(out, {'experimental': True, who: OWN}), (out, []))
                self.assertEqual(L.read(go(out, who, preset=pid))['characters'][who]['now'], pid)     # and another look again

    def test_only_her_whole_own_look(self):
        gone = faceless(go(MS.save(), preset='vicki'))
        for c in ({'preset': 'vicki'}, {'preset': 'own', 'parts': ['face']}, {'preset': 'own', 'parts': ['hair', 'body']}):
            with self.assertRaises(fl.FeatureError) as e:
                go(gone, **c)
            self.assertEqual(str(e.exception), 'no_look')

    def test_a_save_that_may_be_from_before_the_prologues_end_is_left(self):
        """Too few of her own kits to know the records: no offer, and nothing is written."""
        gone = faceless(go(MS.save(), preset='vicki'), keep=lambda k: k == '9a20772d')
        c = L.read(gone)['characters']['lucia']
        self.assertEqual((c['problem'], c['faceBack']), ('no_look', False))
        with self.assertRaises(fl.FeatureError):
            go(gone, **OWN)

    def test_a_save_with_a_face_is_not_offered_it(self):
        self.assertNotIn('faceBack', L.read(MS.save())['characters']['lucia'])
        self.assertEqual(L.faceless(fl.Save(MS.save()).text(L.LOOKS), 'lucia'), [])


class Page(unittest.TestCase):
    def test_card(self):
        for s in ('data-act="cl-own" data-who="${who}">${ic(\'user\')}<span>${esc(CL_FACE_GO[who])}', "['cl-own', 'cl-unpick'].includes(a)",
                  "mend = noLook && c.faceBack === true && !!file"):
            self.assertIn(s, JS)
        self.assertEqual(JS.count('clProblemCard(who, c, s.file)'), 3)

    def test_languages(self):
        for w, p in (('Lucia', 'her'), ('Jason', 'his')):
            for k in (f'Give {w} {p} own face back', f'{w} gets {p} own face back when you save your edits.'):
                self.assertIn(k, JS)
                for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
                    v = json.loads(f.read_text(encoding='utf-8')).get(k)
                    self.assertTrue(v and w[:4] in v and chr(0x2014) not in v, (f.name, k))   # Czech: Lucii


if __name__ == '__main__':
    unittest.main()
