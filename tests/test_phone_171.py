"""1.71.0: wallpaper, ringtone and case of the two phones (engine/phonelook.py, #933), experimental, not tested on a
console. The wallpaper and the ringtone are one number each in the phone's own row, the case is the equipped row of the
phone's container in the inventory; nothing else changes. Synthetic saves always; on copies (read only) of the decrypted
saves on this computer too, skipped when they aren't here."""
import json
import os
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: E402  (puts engine on sys.path)

import copyedits  # noqa: E402
import featurelib as fl  # noqa: E402
import guns  # noqa: E402
import items  # noqa: E402
import money as M  # noqa: E402
import phonecontacts  # noqa: E402
import phonelook as PL  # noqa: E402
import savedit  # noqa: E402
from i18nlook import look  # noqa: E402
from test_guns_copy_recipes import HIGH, build_inventory  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
BK = '/home/helm/projects/gta-6-save/backups/20261124-052755_session-20261124-052644/decrypted-original/sdimg_SAVEDATASARC000%d/SARC000%d'
FIRST, LATE = BK % (0, 0), BK % (5, 5)
RING2, RING5 = 447518931, -1768451921                      # joaat of cellphone_ringtone_02 and _05, as the game writes them
SUNRISE, LUCKY, MAGENTA = 22, '867bf26e', '075e9cd4'


def sim(who, theme=1, ring=RING2):
    return (b'{"$0xdba48883":{"$data":"0x%08x"},"$0x13964c2c":7727,"$0x11b4931e":26,"$0xdc742dba":%s,"$0x056fb7e4":%s,'
            b'"$0x6db1bf25":{"$data":"0x00000000"},"$0x553929af":{"$data":"0xe0c06d9f"}}'
            % (who, *(b'%d' % x if isinstance(x, int) else x for x in (ring, theme))))


def sims(lucia=(), jason=()):
    return (b'{"$0x24d043f2":{"$0x96f1a1c3":{"$0x45a134ec":{"$0x30aa3b16":[%s],"$0x3c6eac0e":[]}}}}'
            % b','.join((sim(0x87435872, *jason), sim(0x1786051b, *lucia), sim(0x26a2b782))))


def inventory(who, cases, phone=True):
    """A character's inventory with the phone's container, its ringtone item and cases [(item, equipped)]."""
    inv, n = build_inventory(who), 0 if who == 'lucia' else 1
    if not phone:
        return inv
    main, parents = inv[M.K_MAIN], inv[M.K_PARENTS]['$data']
    box = (HIGH << 32) | (40 + n)
    rows = [(box, parents.index(((HIGH << 32) | (10 + n)) - (1 << 64) if HIGH >> 31 else (HIGH << 32) | (10 + n)), items.PHONE, items.PHONE_SLOT, False)]
    parents.append(box)
    rows += [((HIGH << 32) | (50 + 100 * n + i), len(parents) - 1, item, slot, on) for i, (item, slot, on) in enumerate(
        [(M.joaat('phone_mod_ringtone_03'), 0x02ce3956, False)] + [(int(c, 16), PL.CASE_SLOT, on) for c, on in cases])]
    for g, p, item, slot, on in rows:
        inv[M.K_ITEMS]['$data'].insert(0, len(main[M.K_FLAG]) << 4 | 1)
        for k, v in ((M.K_GUID, g), (M.K_PARENT, p), (M.K_ITEM, item), (M.K_SLOT, slot), (M.K_QTY, 1)):
            main[k]['$data'].append(v)
        main[M.K_FLAG].append(on)
    return inv


def save(lucia=(), jason=(), lcases=((MAGENTA, False),), jcases=(('840502d0', False),), phone=True):
    invs = [inventory('lucia', lcases, phone), inventory('jason', jcases)]
    return synth.container([(PL.SEC, sims(lucia, jason)), (M.SEC_INV, synth.code_section(M.SEC_INV, {guns.K_INVS: invs, '$0x3521b964': 1})),
                            (fl.STATS, synth.stats_section([('int32', 'numworkoutscompleted', 0, 'story000', 3)]))])


def now(b, who='lucia'):
    return next(c for c in PL.read(b)['characters'] if c['key'] == who)


def cases(b, who='lucia'):
    """[(item, equipped, quantity, GUID)] of the case rows, in the order of the list."""
    inv = guns._inventories(fl.Save(b).text(M.SEC_INV))[1][items.NTH[who]]
    m = inv[M.K_MAIN]
    return [(fl.hexid(i), on, q, g) for i, s, on, q, g in zip(m[M.K_ITEM]['$data'], m[M.K_SLOT]['$data'], m[M.K_FLAG], m[M.K_QTY]['$data'], m[M.K_GUID]['$data'])
            if s & fl.M32 == PL.CASE_SLOT]


class Lists(unittest.TestCase):
    def test_the_games_own_lists(self):
        self.assertEqual((len(PL.WALLPAPERS), len(PL.RINGTONES), len(PL.RING_IDS)), (24, 11, 11))
        self.assertEqual([len(PL.CASES[w]) for w in ('lucia', 'jason')], [22, 22])
        self.assertFalse(set(PL.CASES['lucia']) & set(PL.CASES['jason']))
        self.assertEqual((PL.wallpapers('lucia')[-1], PL.wallpapers('jason')[-1]), ('Tomás', 'Family'))
        self.assertEqual((PL.RING_IDS[2], phonecontacts._s32(PL.RING_IDS[5])), (RING2, RING5))
        self.assertEqual(fl.joaat('phone_mod_case_f_default'), 0x075e9cd4)
        self.assertEqual(fl.joaat('phone_mod_case_m_pattern_004'), 0x6bb8a2bb)


class Settings(unittest.TestCase):
    def test_only_these_two_numbers_change(self):
        b = save()
        self.assertEqual([now(b)[k] for k in PL.PARTS], [1, 2, 'none'])
        out, log = PL.apply(b, {'lucia': {'wallpaper': SUNRISE, 'ringtone': 5}})
        self.assertEqual(bytes(fl.Save(out).text(PL.SEC)), sims((SUNRISE, RING5)))
        self.assertEqual([bytes(x) for x in fl.Save(out).secs[1:]], [bytes(x) for x in fl.Save(b).secs[1:]])
        self.assertEqual([(x['label'], x['from'], x['to']) for x in log],
                         [('Phone wallpaper (Lucia)', 'Livid Circles', 'Palm Tree Sunrise'), ('Phone ringtone (Lucia)', 'Dreamy', 'Beam Me Up')])
        self.assertEqual(PL.apply(out, {'lucia': {'wallpaper': SUNRISE, 'ringtone': 5}}), (out, []))      # again: nothing changes
        self.assertEqual(bytes(fl.Save(PL.apply(out, {'lucia': {'wallpaper': 1, 'ringtone': 2}})[0]).text(PL.SEC)), sims())

    def test_every_pick_reads_back(self):
        for who in PL.SIMS:
            for i in range(1, 26):
                self.assertEqual(now(PL.apply(save(), {who: {'wallpaper': i}})[0], who)['wallpaper'], i)
            for i in range(11):
                self.assertEqual(now(PL.apply(save(), {who: {'ringtone': i}})[0], who)['ringtone'], i)

    def test_a_value_the_game_has_no_name_for(self):
        b = save(lucia=(77, 5))
        self.assertEqual((now(b)['wallpaper'], now(b)['ringtone']), (None, None))
        out, log = PL.apply(b, {'lucia': {'wallpaper': 3}})
        self.assertEqual((now(out)['wallpaper'], log[0]['from']), (3, 'not known'))
        self.assertEqual(bytes(fl.Save(out).text(PL.SEC)), sims((3, 5)))


class Cases(unittest.TestCase):
    def test_a_case_bought(self):
        b = save(lcases=((MAGENTA, False), ('78865683', True)))
        out, log = PL.apply(b, {'lucia': {'case': LUCKY}})
        self.assertEqual([x[:3] for x in cases(out)], [(MAGENTA, False, 1), ('78865683', False, 1), (LUCKY, True, 1)])
        self.assertEqual((log[0]['label'], log[0]['from'], log[0]['to']),
                         ('Phone case (Lucia)', 'Spot On', 'Lucky Charms'))
        a, z = (guns._inventories(fl.Save(x).text(M.SEC_INV))[1] for x in (b, out))
        guid = cases(out)[-1][3]
        every = {g for inv in a for L in items.LISTS for g in items._column(inv[L][M.K_GUID])}
        self.assertTrue(guid not in every and guid >> 32 == HIGH and guid > max(g for g in every if g > 0))
        self.assertEqual(a[1], z[1])                                         # Jason's inventory isn't touched
        self.assertEqual(z[0][M.K_ITEMS]['$data'][:-1], a[0][M.K_ITEMS]['$data'])
        items._State(z[0], 'lucia')                                          # and hers keeps every rule of the game's
        self.assertEqual([bytes(fl.Save(out).secs[i]) for i in (0, 2)], [bytes(fl.Save(b).secs[i]) for i in (0, 2)])
        self.assertEqual(PL.apply(out, {'lucia': {'case': LUCKY}}), (out, []))

    def test_a_case_owned_and_none(self):
        b = save(lcases=((MAGENTA, True), (LUCKY, False)))
        out, _ = PL.apply(b, {'lucia': {'case': LUCKY}})
        self.assertEqual([x[:2] for x in cases(out)], [(MAGENTA, False), (LUCKY, True)])
        off, log = PL.apply(out, {'lucia': {'case': 'none'}})
        self.assertEqual(([x[1] for x in cases(off)], log[0]['to']), ([False, False], 'No case picked'))
        self.assertEqual([bytes(x) for x in fl.Save(PL.apply(off, {'lucia': {'case': MAGENTA}})[0]).secs], [bytes(x) for x in fl.Save(b).secs])   # taken back

    def test_both_characters_and_everything_at_once(self):
        out, log = PL.apply(save(), {'jason': {'case': '6bb8a2bb', 'ringtone': 0, 'wallpaper': 25}, 'lucia': {'case': LUCKY, 'wallpaper': 25}})
        self.assertEqual([now(out, 'jason')[k] for k in PL.PARTS], [25, 0, '6bb8a2bb'])
        self.assertEqual([now(out)[k] for k in PL.PARTS], [25, 2, LUCKY])
        self.assertEqual([x['to'] for x in log if 'wallpaper' in x['label']], ['Tomás', 'Family'])
        self.assertNotEqual(cases(out)[-1][3], cases(out, 'jason')[-1][3])


class Refused(unittest.TestCase):
    def test_bad_picks(self):
        b = save()
        for bad in ([], 'x', {'nate': {'wallpaper': 1}}, {'lucia': 3}, {'lucia': {'theme': 1}}, {'lucia': {'wallpaper': 0}}, {'lucia': {'wallpaper': 26}},
                    {'lucia': {'wallpaper': True}}, {'lucia': {'ringtone': 11}}, {'lucia': {'ringtone': '2'}}, {'lucia': {'case': None}},
                    {'lucia': {'case': '6bb8a2bb'}}, {'jason': {'case': LUCKY}}):          # each character's cases are their own
            with self.assertRaises(fl.FeatureError) as e:
                PL.apply(b, bad)
            self.assertEqual(str(e.exception), 'bad_request')
        self.assertEqual(PL.apply(b, {}), (b, []))
        self.assertEqual(PL.apply(b, {'lucia': {}}), (b, []))

    def test_a_save_laid_out_otherwise(self):
        for bad in (b'"1"', b'1.5', b'null'):
            b = save(lucia=(bad,))
            self.assertEqual((now(b)['problem'], now(b)['caseProblem']), ('layout_changed', None))
            with self.assertRaises(fl.FeatureError):
                PL.apply(b, {'lucia': {'wallpaper': 3}})
            self.assertEqual(now(PL.apply(b, {'lucia': {'case': LUCKY}})[0])['case'], LUCKY)      # the case still can be
        for b in (save(phone=False), save(lcases=((MAGENTA, True), (LUCKY, True)))):
            self.assertEqual((now(b)['caseProblem'], now(b, 'jason')['caseProblem']), ('items_layout', None))
            with self.assertRaises(fl.FeatureError) as e:
                PL.apply(b, {'lucia': {'case': 'none'}})
            self.assertEqual(str(e.exception), 'items_layout')
            self.assertEqual(now(PL.apply(b, {'lucia': {'wallpaper': 3}})[0])['wallpaper'], 3)

    def test_one_case_left_out_of_a_full_inventory(self):
        was, items.ITEM_MAX = items.ITEM_MAX, 1
        head, items.ITEM_HEADROOM = items.ITEM_HEADROOM, False
        try:
            with self.assertRaises(fl.FeatureError):
                PL.apply(save(), {'lucia': {'case': LUCKY}})
        finally:
            items.ITEM_MAX, items.ITEM_HEADROOM = was, head


@unittest.skipUnless(os.path.exists(FIRST) and os.path.exists(LATE), 'no decrypted saves on this computer')
class Real(unittest.TestCase):
    def test_through_savedit_and_onto_another_save(self):
        first, late = (pathlib.Path(p).read_bytes() for p in (FIRST, LATE))
        self.assertTrue(all(c['problem'] is None and c['caseProblem'] is None for c in PL.read(first)['characters'] + PL.read(late)['characters']))
        pick = {'world': {'phone': {'lucia': {'wallpaper': SUNRISE, 'ringtone': 7, 'case': 'e16b697c'}, 'jason': {'ringtone': 0}}}}
        out, log = savedit.apply(late, pick)
        self.assertEqual([now(out)[k] for k in PL.PARTS] + [now(out, 'jason')['ringtone']], [SUNRISE, 7, 'e16b697c', 0])
        self.assertEqual([x['what'] for x in log], ['phone'] * 4)
        self.assertEqual(phonecontacts.read(out), phonecontacts.read(late))
        x, y = fl.Save(late), fl.Save(out)
        self.assertEqual([e[0] for e, a, z in zip(x.ents, x.secs, y.secs) if a != z], [e[0] for e in x.ents if e[0] in (PL.SEC, M.SEC_INV)])
        self.assertEqual(savedit.apply(out, pick), (out, []))
        with self.assertRaises(savedit.SaveError):
            savedit.apply(late, {'world': {'phone': {'lucia': {'case': '840502d0'}}}})
        self.assertEqual(copyedits.count(pick), 4)


class Page(unittest.TestCase):
    def test_wired_in(self):
        js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        for s in ('${phoneLook(s)}${phone}${news}', 'esc(T(x.name))', "select[data-ph]", 'data-what="phone"', "what === 'phone'", "'world.phone': 'Phone wallpaper, ringtone and case'",
                  "{tab: 'world', find: 'Phone'}", 'id="pp3-phone-h">Phone</h3>', "k === 'growth' || k === 'phone'"):
            self.assertIn(s, js)
        find = next(x for x in js.splitlines() if x.lstrip().startswith("['Phone wallpaper, ringtone and case'"))
        for word in ('phone mods', 'ringtone', 'wallpaper', 'phone case'):
            self.assertIn(word, find)
        app = (ROOT / 'engine' / 'app.py').read_text(encoding='utf-8')
        self.assertIn("'fog', 'phone', 'radio',", app)
        self.assertIn("('phone', phonelook)", app)
        self.assertIn('`phone` (experimental', (ROOT / 'docs' / 'API.md').read_text(encoding='utf-8'))

    def test_translated(self):
        js = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        en = ['Phone', 'Radio', 'Phone wallpaper, ringtone and case', 'Wallpaper', 'Ringtone', 'Phone case', 'As it was', 'Before:', 'Lucia’s phone', 'Jason’s phone',
              'Pick what the phone looks and sounds like.', 'This hasn’t been tried in the game yet.',
              'The cases in this save can’t be read, so they are left as they are.']
        en += [js.split("const help = 'The wallpapers and ringtones", 1)[1].split("';", 1)[0].join(['The wallpapers and ringtones', ''])]
        en += ['Phone %s (%s)' % (p, w) for p in PL.PARTS for w in ('Lucia', 'Jason')]
        en += [*PL.WALLPAPERS, *PL.OWN_WALLPAPER.values(), *PL.RINGTONES, PL.NONE_LABEL, PL.UNKNOWN]
        en += [x for c in PL.CASES.values() for kn in c.values() for x in kn]
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text(encoding='utf-8'))
            missing = [t for t in en if not look(d, t)]
            self.assertEqual(missing, [], f.name)

    def test_the_page_still_parses(self):
        self.assertEqual(subprocess.run(['node', '--check', str(ROOT / 'ui' / 'app.js')], capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
