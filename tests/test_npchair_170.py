"""Hair colours and streaks of the game's own characters (1.70.0; dari.anis on Discord: "Please add Vicki's hair streak,
and Roxy's hair streak").

A hair colour is a kit with four colour ramps, one per kind of strand; Vicki's (2ad6cf0d) has a magenta one among three
black ones, Roxy's (44cdc064) a blonde one. Players' saves whose pictures show Vicki's streaks on a PS5 hold the colour in
every look record with hair, in the outfit worn when that holds a hairstyle, and with an entry of its own inside the 23 of
the render cache (engine/charlooks.py, A CHARACTER'S OWN HAIR COLOUR). Until 1.70.0 the outfit worn never got a hair
colour, two of the 232 colours no shop sells had an entry, Vicki's look brought Mandy's Light Blonde and Roxy's plain
black, and the Barber offered none of them."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import unittest

import synth  # noqa: F401  (puts engine/ on the path)
import barber as B
import charlooks as L
import featurelib as fl
import test_charlooks_157 as TC
import test_mandysave_157 as MS

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
LANGS = ('ar', 'cs', 'de', 'es', 'fr', 'hu', 'it', 'ja', 'ko', 'nl', 'pl', 'pt-BR', 'ru', 'tr', 'vi', 'zh-CN', 'zh-TW')
VICKI, ROXY, BAELUX, RAINA = '2ad6cf0d', '44cdc064', '7d779edb', '33b76c1a'
OWN = {'vicki': VICKI, 'nastydimez_roxyrashad': ROXY, 'nastydimez_baelux': BAELUX, 'raina_koleva': RAINA}
SHOP = 'afa8b4c2'                                              # Lucia's barber "Intense Dark Brown"
PLAYER = pathlib.Path('/home/helm/sandbox/untrusted/hair170/12-26T1514_adam.blaze_5280_SARC0000')


def look(b, who='lucia', **c):
    return L.apply(b, {'experimental': True, who: c})[0]


def colour(b, k, who='lucia'):
    return B.apply(b, {who: {'colour': k}})[0]


def heads(kits):
    return [k for k in kits if L.head_colour(k)]


def state(b, who='lucia'):
    """(the head hair colours of each look record with a hairstyle, those of the outfit worn, the cache's kits)."""
    t = fl.Save(b).text(L.LOOKS)
    st = L.worn_state(t, who)
    recs = [[k for k, _ in kits] for _, _, kits in L.records(t, who)]
    return ([heads(r) for r in recs if any(L.is_style_kit(who, k) for k in r)], heads(k for k, _ in st['kits'][1]),
            [L._kitid(e) for e in st['cache'][1]])


class Looks(unittest.TestCase):
    def test_their_own_colour(self):
        """Vicki, Roxy, Baelux and Raina: their colour in every look record and the outfit worn, once, with its entry
        inside the 23 the game keeps, behind the hairstyle's."""
        for pid, k in OWN.items():
            with self.subTest(look=pid):
                out = look(MS.save(), preset=pid)
                recs, worn, cache = state(out)
                self.assertTrue(recs)
                self.assertTrue(all(r == [k] for r in recs), recs)
                self.assertEqual(worn, [k])
                self.assertIn(k, cache[:L.CACHE_N])
                hair = next(x for x in cache if L.ROLES.get(x) == 'hair')
                self.assertEqual(cache.index(k), cache.index(hair) + 1)
                self.assertEqual(L.read(out)['characters']['lucia']['now'], pid)

    def test_roxys_braid(self):
        p, bob = L.PRESETS[('lucia', 'nastydimez_roxyrashad')], L.PRESETS[('lucia', 'nastydimez_roxyrashad_hair2')]
        self.assertIn(['b2d1cedf', L.BASE], p['worn'])
        self.assertIn('b2d1cedf', L.ALL_CACHE)
        self.assertEqual([k for k, _ in bob['worn'] if k in ('14544470', 'ab69479f')], ['14544470', 'ab69479f'])
        self.assertEqual(bob['name'], 'Roxy, Straight bob')
        out = look(MS.save(), preset=bob['id'])                         # and the two are told apart
        self.assertEqual(L.read(out)['characters']['lucia']['now'], bob['id'])

    def test_every_look_with_hair_of_its_own(self):
        """Hair of another character in the outfit worn: the look's colour with it (the working saves' looks apart, which
        stay as those saves hold them), and one no shop sells with an entry."""
        for (who, pid), p in L.PRESETS.items():
            if pid == 'own' or p.get('src') in ('story',) or p.get('community') or (p.get('confirmed') and pid != 'vicki'):
                continue
            worn = [k for k, _ in p.get('worn') or []]
            if not any(L.ROLES.get(k) == 'hair' for k in worn) or p.get('rawworn'):
                continue
            with self.subTest(who=who, look=pid):
                want = heads(k for k, _ in p['hair'])
                self.assertEqual(heads(worn), want)
                for k in want:
                    self.assertTrue(k in L.ALL_CACHE or k in L.NHC.SHOP or k in L.C.OWN[who], k)

    def test_the_collected_vicki_and_roxy_looks(self):
        """The looks players collected (npclibrary.py) of Vicki and Roxy bring the streaks as well: Roxy's braid came
        without any colour. Look 10 wears her plain black bob, and Vicki's look 8 a hairstyle the outfit worn never
        holds, so its colour stands in the look records alone."""
        import npclibrary
        ids = {pid: model for pid, _, _, model, _ in npclibrary.LOOKS if model in ('cs_vicki', 'cs_nastydimez_roxyrashad')}
        self.assertEqual(len(ids), 11)
        for pid, model in ids.items():
            with self.subTest(look=pid):
                recs, worn, cache = state(look(MS.save(), preset=pid))
                want = 'ab69479f' if pid == 'cm_k55' else VICKI if model == 'cs_vicki' else ROXY
                self.assertTrue(recs)
                self.assertTrue(all(r == [want] for r in recs), recs)
                self.assertEqual(worn, [] if pid == 'cm_k65' else [want])
                if worn:
                    self.assertIn(want, cache[:L.CACHE_N])

    def test_put_back_is_exact(self):
        b = MS.save()
        own = json.loads(json.dumps(L.read(b)['characters']['lucia']['own']))
        for pid in [*OWN, 'nastydimez_roxyrashad_hair2']:
            with self.subTest(look=pid):
                out = look(b, preset=pid)
                self.assertEqual(look(out, preset=pid), out)
                self.assertEqual(look(out, restore=own), b)

    @unittest.skipUnless(PLAYER.exists(), 'the player\'s save is not on this machine')
    def test_the_entry_is_the_games(self):
        t = fl.Save(PLAYER.read_bytes()).text(L.LOOKS)
        got = {L._kitid(e): bytes(e) for e in L.worn_state(t, 'lucia')['cache'][1]}
        self.assertEqual(L.ALL_CACHE[VICKI], got[VICKI])


class SameWriteAgain(unittest.TestCase):
    """The same look over what it wrote changes nothing (engine/charlooks.py checks this and refuses the write)."""
    CLOTHES = ('8c133a3a', '8844eded', '404d9e19', 'fae5fe18')          # pieces the game wrote for Jason's own outfit

    def run_look(self, clothes):
        entry = lambda k: L.EMPTY_ENTRY.replace(b'"$0x65121749":{"$data":"0x00000000"}', b'"$0x65121749":{"$data":"0x%s"}' % k.encode())  # noqa: E731
        cache = [L.EMPTY_ENTRY] * L.CACHE_A + [entry(k) for k in clothes]
        cache += [L.EMPTY_ENTRY] * (L.CACHE_N - len(cache))
        p = L.PRESETS[('jason', 'andres_deleon')]
        worn = [(k, s) for g in L.GROUPS for k, s in p[g]]
        once = L._fit(L.cache_for(cache, worn, 'jason', p), p, False, L.ALL_CACHE)
        bare = L._fit_clear(once, L.ALL_CACHE)
        again = L._fit(L.cache_for(bare, worn, 'jason', p), p, bare is not once, L.ALL_CACHE)
        self.assertEqual([L._kitid(e) for e in again], [L._kitid(e) for e in once], clothes)

    def test_over_any_number_of_clothes(self):
        for n in range(len(self.CLOTHES) + 1):
            with self.subTest(clothes=n):
                self.run_look(self.CLOTHES[:n])


class Barber(unittest.TestCase):
    def test_offer(self):
        """The 175 for both of them, the four made for one character first, streaks next; shades from the game."""
        for who in L.WHO:
            npc = [x for x in B.OFFER[who]['colour'] if x['source'] == 'npc']
            self.assertEqual(len(npc), len(L.NHC.COLOURS))
            self.assertEqual([x['name'] for x in npc[:4]], ['Vicki', 'Roxy', 'Baelux', 'Raina'])
            self.assertEqual([x['id'] for x in npc if x['tested']], [VICKI])
            self.assertFalse(any(x['row'] for x in npc))
            rest = [x['streaks'] for x in npc[4:]]
            self.assertEqual(rest, sorted(rest, reverse=True))
        self.assertEqual(B.swatch(VICKI), ('#141412', '#ad0562'))
        self.assertEqual(B.swatch(ROXY)[0], '#121212')
        self.assertTrue(all(B.swatch(k) for k in L.NHC.COLOURS))
        self.assertFalse(set(L.NHC.COLOURS) & {x['id'] for x in B.OFFER['lucia']['colour'] if x['source'] == 'barber'})

    def test_on_their_own_hair(self):
        """Vicki's colour on Lucia's and Jason's own hairstyle: in the looks, not in the outfit worn (no hair there), and
        its entry in the cache; a barber's colour picked next takes both out."""
        b = TC.save()
        for who in L.WHO:
            with self.subTest(who=who):
                out = colour(b, VICKI, who)
                recs, worn, cache = state(out, who)
                self.assertTrue(recs and all(r == [VICKI] for r in recs), recs)
                self.assertEqual(worn, [])
                self.assertIn(VICKI, cache[:L.CACHE_N])
                self.assertEqual(L.read(out)['characters'][who]['now'], 'own')
                self.assertEqual(B.apply(out, {who: {'colour': VICKI}}), (out, []))
                shop = B.OFFER[who]['colour'][0]['id']
                recs, worn, cache = state(colour(out, shop, who), who)
                self.assertTrue(all(r == [shop] for r in recs), recs)
                self.assertNotIn(VICKI, cache)

    def test_on_a_looks_hair(self):
        """A colour picked on another character's hair goes into the outfit worn too, where that hair is drawn from; a
        shop's colour needs no entry."""
        for pid in ('vicki', 'andrea', 'nastydimez_roxyrashad'):
            b = look(TC.save(), preset=pid)
            for k in (RAINA, SHOP):
                with self.subTest(look=pid, colour=k):
                    out, log = B.apply(b, {'lucia': {'colour': k}})
                    recs, worn, cache = state(out)
                    self.assertTrue(all(r == [k] for r in recs), recs)
                    self.assertEqual(worn, [k])
                    self.assertEqual(heads(cache), [k] if k == RAINA else [])
                    self.assertEqual(log[0]['skipped'], [])
                    self.assertEqual(L.read(out)['characters']['lucia']['now'], pid)

    def test_a_look_over_it_and_back(self):
        """Their own hair coloured, a look on top, and put back: the colour and its entry are there again."""
        b = colour(MS.save(), VICKI)
        own = json.loads(json.dumps(L.read(b)['characters']['lucia']['own']))
        out = look(b, preset='mandy')
        self.assertNotIn(VICKI, state(out)[2])
        self.assertEqual(state(look(out, restore=own)), state(b))

    def test_custom_hash(self):
        """A hair colour by its hash: into the outfit worn with a look's hair there, and with its entry."""
        b = look(MS.save(), preset='andrea')
        out = look(b, custom=[{'hash': ROXY, 'part': 'haircolour'}])
        recs, worn, cache = state(out)
        self.assertTrue(all(r == [ROXY] for r in recs), recs)
        self.assertEqual(worn, [ROXY])
        self.assertIn(ROXY, cache[:L.CACHE_N])


class Page(unittest.TestCase):
    def test_words(self):
        words = ['Colours other characters wear', 'No barber sells these. They go on any hairstyle, an NPC’s too.',
                 'Vicki’s magenta streaks show in players’ saves on a PS5. The others are written the same way, but nobody '
                 'has tried them in the game yet. Keep a backup of your save.', 'With streaks', 'Search by character']
        for w in words:
            self.assertIn(w, APP)
        words += [L.LOOK_NOTES[('lucia', p)]['note'] for p in ('vicki', 'nastydimez_roxyrashad')]
        for lang in LANGS:
            d = json.loads((ROOT / 'ui' / 'i18n' / f'{lang}.json').read_text(encoding='utf-8'))
            for w in words:
                self.assertTrue(d.get(w), (lang, w))
                self.assertFalse({chr(0x2013), chr(0x2014)} & set(d[w]), (lang, w))


class NamedAfterTheirOwnHair(unittest.TestCase):
    """1.71.0 (zennifr, GitHub #824): "Tattoo Artist OB (M), Wavy flow" was straight in the game, and the short curly hair of
    the same men was called "Straight bob": 58 of the 160 looks named after a hairstyle had another hair's name."""
    def test_every_look(self):
        import re
        import charlooksnpc
        import npchairs
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'tools'))
        import gen_charlooksnpc as N
        seen = 0
        for r in charlooksnpc.LOOKS:
            if not re.search(r'_hair\d+$', r[0]):
                continue
            kinds = npchairs.of(r[2])
            kit = next(k for k in (x.split('.')[0] for x in r[7].split()) if k in kinds)
            want = N.HAIR_NAMES.get(kit) or N.hair_label(kit, r[2])
            with self.subTest(look=r[0]):
                self.assertEqual(re.sub(r' \d$', '', r[4].rsplit(', ', 1)[1]), want)
            seen += 1
        self.assertEqual(seen, 160)
        names = {r[0]: r[4] for r in charlooksnpc.LOOKS}
        self.assertEqual(names['ped_5351367f_hair3'], 'Tattoo Artist OB (M), Curly pixie')
        self.assertEqual(names['ped_5351367f_hair6'], 'Tattoo Artist OB (M), Straight flow')

    def test_the_hair_colours_name_the_same_people(self):
        """The colours' cards say whose hair they are from: the looks' names as they are now."""
        import charlooksnpc
        import npchaircolours
        names = {r[4] for r in charlooksnpc.LOOKS}
        models = {n.rsplit(', ', 1)[0] for n in names if ', ' in n}
        said = {x for v in npchaircolours.COLOURS.values() for x in [v[1], *v[2]]}
        self.assertFalse([x for x in said if ', ' in x and x.rsplit(', ', 1)[0] in models and x not in names])


if __name__ == '__main__':
    unittest.main()
