# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""outfitdrawing-170 (GitHub #822, telos77-afk; many players on Discord: "you can only have one modded outfit, the second
one's jacket or pants replace the first one's"). The clothes only characters of the story wear are drawn from entries of the
wardrobe's drawing data, and Save Garage wrote none for saved outfits. engine/outfitdrawing.py gives them one where the 23
entries the game keeps have room."""
import pathlib
import sys
import unittest
import unittest.mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import featurelib as fl
import firstload
import npcpiecedata
import outfitdrawing as D
import savedit
import test_mandysave_157 as MS

BASE, LABEL = '%08x' % MS.BASE, 'cbe62f7c'
MANDY = {'charLooks': {'experimental': True, 'lucia': {'preset': 'mandy'}}}


def fam(who, part, n, skip=()):
    """n garments of the story's characters for this character: one part of the body, none of them in skip."""
    tag = {'lucia': '_fr', 'jason': '_mr'}[who]                 # (the models' names tell the body)
    return [k for k in sorted(npcpiecedata.PIECES) if D.garment(k) and npcpiecedata.PIECES[k][1] == part
            and tag in npcpiecedata.PIECES[k][0] and k not in skip][:n]


def state(b, who='lucia'):
    return L.worn_state(fl.Save(b).text(L.LOOKS), who)


def ids(b, who='lucia'):
    return [L._kitid(e) for e in state(b, who)['cache'][1]]


def slots(b, who='lucia'):
    return {'%08x' % s: [k for k, _ in kits or []] for s, (_, kits) in L._slots(fl.Save(b).text(L.LOOKS), who).items()
            if s in L.OUTFIT_SLOTS}


def edit(outfits, who='lucia'):
    """The Outfit editor's edit for {slot: [pieces]}."""
    return {'outfitEditor': {who: {'slots': {s: {'kits': [[k, BASE] for k in ks], 'label': LABEL, 'flag': 0,
                                                 'allowUnwritten': True} for s, ks in outfits.items()},
                                    'allowUntested': True, 'acknowledgeUnverified': True}}}


def two(b, who='lucia'):
    """Two saved outfits, each with a top and trousers of its own."""
    at = sorted(slots(b, who))[:2]
    tops, legs = fam(who, 'tops', 2), fam(who, 'bottoms', 2)
    return {at[0]: [tops[0], legs[0]], at[1]: [tops[1], legs[1]]}


class SavedOutfits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = MS.save()

    def test_two_outfits_get_their_drawing_data(self):
        for who in L.WHO:
            with self.subTest(who):
                want = two(self.b, who)
                out, log = savedit.apply(self.b, edit(want, who))
                pieces = {k for ks in want.values() for k in ks}
                self.assertEqual(len(pieces), 4)
                self.assertLessEqual(pieces, set(ids(out, who)[:L.CACHE_N]))
                for e in state(out, who)['cache'][1]:
                    if L._kitid(e) in pieces:
                        self.assertEqual(e, L.CUSTOM_CACHE[L._kitid(e)])
                note = [x for x in log if 'noRoom' in x]
                self.assertEqual([(x['to'], x['noRoom']) for x in note], [(4, [])])
                self.assertIn(D.NAME[who], note[0]['label'])
                self.assertEqual(savedit.apply(out, edit(want, who))[0], out)                     # twice is once
                other = next(w for w in L.WHO if w != who)
                for k in ('kits', 'cache'):
                    self.assertEqual(state(firstload.strip(out)[0], other)[k][1], state(self.b, other)[k][1])

    def test_only_empty_places_are_used(self):
        out = savedit.apply(self.b, edit(two(self.b)))[0]
        for i, (x, y) in enumerate(zip(state(self.b)['cache'][1], state(out)['cache'][1])):
            if x != L.EMPTY_ENTRY:
                self.assertEqual(x, y, i)
        self.assertEqual(len(ids(self.b)), len(ids(out)))

    def test_a_look_over_the_outfits_keeps_them(self):
        """Mandy put on over two outfits, and the outfits put in over Mandy: her own entries stay where they are."""
        want = two(self.b)
        first = savedit.apply(savedit.apply(self.b, edit(want))[0], MANDY)[0]
        after = savedit.apply(savedit.apply(self.b, MANDY)[0], edit(want))[0]
        alone = savedit.apply(self.b, MANDY)[0]
        for out in (first, after):
            self.assertEqual(ids(out)[L.CACHE_A:L.CACHE_N], ids(alone)[L.CACHE_A:L.CACHE_N])
            free = ids(alone)[:L.CACHE_A].count('00000000')
            got = [k for ks in want.values() for k in ks if k in ids(out)[:L.CACHE_N]]
            self.assertEqual(len(got), min(4, free), ids(out)[:L.CACHE_N])

    @unittest.mock.patch.object(firstload, 'SPARE', L.CACHE_N)                 # none of Jason's places (test_sharedplaces_171.py)
    def test_no_room(self):
        """More pieces than places: the outfits the edit changes come before the others, the rest is named in the log."""
        at = sorted(slots(self.b))
        parts = [fam('lucia', p, 8) for p in ('tops', 'bottoms', 'feet', 'acc')]
        full = {at[i]: [p[i] for p in parts] for i in range(6)}
        out, log = savedit.apply(self.b, edit(full))
        note = next(x for x in log if 'noRoom' in x)
        self.assertTrue(note['noRoom'])
        self.assertNotIn('00000000', ids(out)[:L.CACHE_A])
        new = [p[7] for p in parts]                                  # another outfit in the last slot: its pieces take the
        out2 = savedit.apply(out, edit({at[5]: new}))[0]             # places of the pieces no outfit holds any more
        gone = [k for k in full[at[5]] if k in ids(out)[:L.CACHE_N]]
        self.assertEqual(len([k for k in new if k in ids(out2)[:L.CACHE_N]]), len(gone))
        kept = {k for s in at[:5] for k in full[s]} & set(ids(out)[:L.CACHE_N])
        self.assertLessEqual(kept, set(ids(out2)[:L.CACHE_N]))

    def test_the_edited_outfit_comes_first(self):
        at = sorted(slots(self.b))
        parts = [fam('lucia', p, 8) for p in ('tops', 'bottoms', 'feet', 'acc')]
        t = fl.Save(savedit.apply(self.b, edit({at[i]: [p[i] for p in parts] for i in range(6)}))[0]).text(L.LOOKS)
        got = [k for k in D._outfits(t, 'lucia', [at[5]])[0] if D.garment(k)]
        mine = [p[5] for p in parts]
        self.assertEqual([k for k in got if not D.small(k)][:3], mine[:3])
        self.assertEqual([k for k in got if D.small(k)][0], mine[3])                     # an accessory (jewellery)
        self.assertNotEqual([k for k in D._outfits(t, 'lucia')[0] if D.garment(k)][:3], got[:3])

    @unittest.mock.patch.object(firstload, 'SPARE', L.CACHE_N)                 # none of Jason's places (test_sharedplaces_171.py)
    def test_clothes_before_jewellery(self):
        """The owner, 28 Dec 2026: NPC outfits without a save for each. Seven outfits of three clothes and two small pieces: the
        clothes get the places, the jewellery what is left, and an outfit put in later gets the place of jewellery."""
        for who in L.WHO:
            with self.subTest(who):
                tag = {'lucia': '_fr', 'jason': '_mr'}[who]
                gems = [k for k in sorted(npcpiecedata.PIECES) if D.garment(k) and D.small(k) and tag in npcpiecedata.PIECES[k][0]]
                self.assertGreater(len(gems), 20)
                parts = [fam(who, p, 9) for p in ('tops', 'bottoms', 'feet')]
                self.assertFalse(any(D.small(k) for p in parts for k in p))
                at = [s for s, _ in sorted(slots(self.b, who).items())]
                have = lambda b: set(ids(b, who)[:L.CACHE_N])
                n = ids(self.b, who)[:L.CACHE_N - 1].count('00000000')
                fits = {at[i]: [p[i] for p in parts] + gems[2 * i:2 * i + 2] for i in range(7)}
                clothes = lambda i: {p[i] for p in parts}
                b, log = savedit.apply(self.b, edit(fits, who))                               # all at once
                self.assertGreaterEqual(sum(clothes(i) <= have(b) for i in range(7)), min(7, n // 3))
                self.assertTrue(all(D.small(k) for x in log for k in x.get('noRoom', [])) or n < 21)
                one = self.b                                                                  # one save after the other
                for s in at[:7]:
                    one, log = savedit.apply(one, edit({s: fits[s]}, who))
                self.assertGreaterEqual(sum(clothes(i) <= have(one) for i in range(7)), min(7, n // 3))
                self.assertEqual(have(one) >= clothes(0), True)                               # the first one still whole
                left = next(x['noRoom'] for x in log if 'noRoom' in x)
                self.assertTrue(left)
                self.assertFalse(set(left) & have(one))                                       # what gave way is named too

    def test_what_is_worn_keeps_its_jewellery(self):
        who = 'lucia'
        gem = next(k for k in sorted(npcpiecedata.PIECES) if D.garment(k) and D.small(k) and '_fr' in npcpiecedata.PIECES[k][0])
        s = fl.Save(self.b)
        t = s.text(L.LOOKS)
        parts = [fam(who, p, 9) for p in ('tops', 'bottoms', 'feet')]
        at = sorted(slots(self.b, who))
        full = savedit.apply(self.b, edit({at[i]: [p[i] for p in parts] for i in range(8)}))[0]
        t = fl.Save(full).text(L.LOOKS)
        real = L.worn_state
        def worn(t, w):                                                                       # as if she had the piece on
            st = dict(real(t, w))
            if w == who:
                st['kits'] = (st['kits'][0], list(st['kits'][1]) + [(gem, BASE)])
            return st
        with unittest.mock.patch.object(L, 'worn_state', worn):
            order = [k for k in D._outfits(t, who, [at[0]])[0] if D.garment(k)]
        self.assertIn(gem, order[:1 + sum(1 for k, _ in real(t, who)['kits'][1] if D.garment(k))])

    @unittest.mock.patch.object(firstload, 'SPARE', L.CACHE_N)                 # none of Jason's places (test_sharedplaces_171.py)
    def test_room_for_the_editor(self):
        """The Outfit editor says before saving which pieces have no room (/api/outfit-editor/check 'room')."""
        at = sorted(slots(self.b))
        parts = [fam('lucia', p, 9) for p in ('tops', 'bottoms', 'feet')]
        few, many = ({at[i]: [p[i] for p in parts] for i in range(n)} for n in (2, 9))
        for want, some in ((few, False), (many, True)):
            e = edit(want)['outfitEditor']
            import outfiteditor
            after = outfiteditor.apply(self.b, e)[0]
            room = D.room(after, self.b, e)
            self.assertEqual(bool(room['lucia']['left']), some)
            self.assertNotIn('jason', room)
            _, log = savedit.apply(self.b, edit(want))
            self.assertEqual([x[0] for x in room['lucia']['left']], next(x['noRoom'] for x in log if 'noRoom' in x))
        self.assertTrue(all(len(x) == 3 for x in room['lucia']['left']))

    def test_clothes_go_before_vickis_spare_marks(self):
        """1.71.0 (the owner, 29 Dec 2026: "saving outfits to vicki didnt work"): five marks of her look make room for a saved
        outfit; her tattoos, make-up, skin tone and hair colour stay, and the same edits again change nothing."""
        import test_vicki23_170 as V
        want = two(self.b)
        for parts in (V.PARTS, V.PARTS + ['outfit']):
            with self.subTest(parts=parts):
                look = {'charLooks': {'experimental': True, 'lucia': {'preset': 'vicki', 'parts': parts}}}
                alone = savedit.apply(self.b, look)[0]
                out, log = savedit.apply(self.b, {**look, **edit(want)})
                have, was = set(ids(out)[:L.CACHE_N]), set(ids(alone)[:L.CACHE_N])
                spare = was & L.FIT_SPARE
                pieces = {k for ks in want.values() for k in ks}
                self.assertGreaterEqual(len(spare), 2)
                self.assertGreaterEqual(len(pieces & have), min(4, len(spare)))
                self.assertLessEqual(was - L.FIT_SPARE - {'00000000'}, have)
                self.assertEqual(savedit.apply(out, {**look, **edit(want)})[0], out)

    @unittest.mock.patch.object(firstload, 'SPARE', L.CACHE_N)                 # none of Jason's places (test_sharedplaces_171.py)
    def test_room_counts_the_look_in_the_same_edit(self):
        import outfiteditor
        import test_vicki23_170 as V
        at = sorted(slots(self.b))
        parts = [fam('lucia', p, 9) for p in ('tops', 'bottoms', 'feet')]
        want = {at[i]: [p[i] for p in parts] for i in range(2)}
        e = edit(want)['outfitEditor']
        looks = {'experimental': True, 'lucia': {'preset': 'vicki', 'parts': V.PARTS + ['outfit']}}
        after = outfiteditor.apply(self.b, e)[0]
        self.assertEqual(D.room(after, self.b, e)['lucia']['left'], [])
        left = [x[0] for x in D.room(after, self.b, e, looks)['lucia']['left']]
        self.assertTrue(left)
        _, log = savedit.apply(self.b, {**edit(want), 'charLooks': looks})
        self.assertEqual(left, next(x['noRoom'] for x in log if 'noRoom' in x))
        self.assertEqual(D.room(after, self.b, e, {'lucia': {'preset': 'nobody'}})['lucia']['left'], [])   # a look it can't read

    def test_one_piece_of_each_model_first(self):
        by = {}
        for k in fam('lucia', 'bottoms', 400):
            by.setdefault(D.model(k), []).append(k)
        same = next(ks for m, ks in by.items() if m and len(ks) > 2)[:3]
        other = next(ks for m, ks in by.items() if m and ks[0] not in same)[0]
        at = sorted(slots(self.b))
        t = fl.Save(savedit.apply(self.b, edit(dict(zip(at, [[k] for k in same + [other]]))))[0]).text(L.LOOKS)
        got = [k for k in D._outfits(t, 'lucia')[0] if k in same + [other]]
        self.assertEqual(len(got), 4)
        self.assertEqual({D.model(k) for k in got[:2]}, {D.model(same[0]), D.model(other)})

    def test_the_games_own_outfits_are_left_alone(self):
        """A record under a name of the game's: no entries, unless the edit changes it; what had one keeps it."""
        want = two(self.b)
        s = fl.Save(savedit.apply(self.b, edit(want))[0])
        t = s.text(L.LOOKS)
        name = b'"$0xce95106e":{"$data":"0x%s"}'
        i = t.index(b'"$key":"0x%s"' % sorted(want)[0].encode())
        j = t.index(name % LABEL.encode(), i)
        t = bytes(t[:j]) + name % b'c0d82033' + bytes(t[j + len(name % LABEL.encode()):])
        mine, held = D._outfits(t, 'lucia')
        a, b = (want[x] for x in sorted(want))
        self.assertFalse(set(a) & set(mine))
        self.assertLessEqual(set(b), set(mine))
        self.assertLessEqual(set(a + b), held)
        self.assertLessEqual(set(a), set(D._outfits(t, 'lucia', [sorted(want)[0]])[0]))
        self.assertLessEqual(set(a), set(D._outfits(t, 'lucia', (), set(a))[0]))

    def test_nothing_else_brings_it_on(self):
        self.assertIsNone(savedit._draws({'money': [1]}, 'lucia'))
        self.assertIsNone(savedit._draws(MANDY, 'jason'))
        self.assertIsNone(savedit._draws(edit(two(self.b)), 'jason'))
        self.assertEqual(savedit._draws({'outfits': 'all'}, 'jason'), [])
        self.assertEqual(savedit._draws({'outfits': {'lucia': 'all'}}, 'jason'), None)
        self.assertEqual(savedit._draws(MANDY, 'lucia'), [])

    def test_shop_clothes_are_left_out(self):
        import items
        shop = next('%08x' % i for i in items.ITEMS if '%08x' % i in npcpiecedata.PIECES) \
            if any('%08x' % i in npcpiecedata.PIECES for i in items.ITEMS) else '%08x' % next(iter(items.ITEMS))
        self.assertFalse(D.garment(shop))
        self.assertFalse(D.garment('00000000'))

    def test_the_page_says_so_when_there_was_no_room(self):
        import app
        got = app.summarize([{'what': 'outfits', 'step': 'drawn', 'character': 'lucia', 'label': 'x', 'from': '', 'to': 3, 'noRoom': ['a']}])
        self.assertEqual((got[0]['step'], got[0]['character'], got[0]['noRoom']), ('drawn', 'lucia', ['a']))
        page = (pathlib.Path(__file__).resolve().parent.parent / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn("c?.step === 'drawn' && c.character === w && (c.noRoom || []).length", page)
        self.assertIn('ahAfterNote(changes) + outfitRoomNote(changes)', page)


if __name__ == '__main__':
    unittest.main()
