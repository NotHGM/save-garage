# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Wallpaper, ringtone and case of Lucia's and Jason's phones (Save Garage feature module, the World tab, 1.71.0; asked
for in #933). Experimental, not tested on a console. The contacts are phonecontacts.py's.

WHERE IT LIVES
  ScriptCellphoneSim (24d043f2 / 96f1a1c3 / 45a134ec), SimStateSaveData 30aa3b16, one row per phone (SimId dba48883:
  Jason 87435872, Lucia 1786051b, and Nate's, never touched):
    ThemeId    056fb7e4   the wallpaper, a whole number, 1 to 25
    RingtoneId dc742dba   the ringtone, joaat of cellphone_ringtone_01 to _10 as a signed number, 0 for Silent
  Inventory (d3f59a5e): the phone's container (phone_mod_container a211d786 at slotid_phone_mods 4eb83e68, under the
  character) holds the cases the character owns, a main-list row each at slotid_phone_case 851847c4. The case on the
  phone is the one with EquippedFlags true, at most one.

WHAT THE GAME WRITES (187 distinct decrypted saves, 1.71.0)
  * ThemeId: 1 in a new game; 7, 12, 21, 24 and 25 on phones players changed. RingtoneId: ringtone 2 in a new game; 0, 1,
    3, 5 and 10 on Jason's phone in others. The two change on their own and together, and nothing else follows them.
  * The game's own Settings app on the phone lists exactly WALLPAPERS and RINGTONES, in this order and with these names
    (its script holds both lists and its text table the names), and writes the pick into these two fields. Wallpaper 25 is
    each character's own: "Tomás" on Lucia's phone, "Family" on Jason's.
  * The container also holds ringtone, tint and wallpaper items (slots 02ce3956, d22a3d23, 848f6ebb). They are the same in
    every save the game wrote (Jason ringtone 2, Lucia ringtone 3), never equipped, and don't follow the two fields:
    Jason's stays "ringtone 2" while his phone rings with 1, 3, 5 or 10. So they aren't the choice and are left alone.
  * Cases: all 44 of the game's item database are in saves the game kept, 22 for each character and never the other's. A
    new game has the first of CASES and none equipped, and 278 of 371 inventories have none equipped; a case that is on is
    a row of the same shape with the flag true, holding 1, and the ones before it stay owned with the flag off. No other section names a case or its GUID, and
    no case is in an unlock list.

WHAT IT WRITES ({'lucia': {'wallpaper': 1 to 25, 'ringtone': 0 to 10, 'case': item id or 'none'}, 'jason': {...}})
  wallpaper, ringtone: that one number, in place. case: the flags of the character's own case rows, and for a case the
  character doesn't own a row as a bought one has, with a fresh GUID (items.py). What is there already is left as it is, so
  the same edit again changes nothing. Everything is read back; no other byte of the two sections or of the save changes.

LEFT OUT: the bitset 13964c2c (it grows with the story in every playthrough, so it is what the story has unlocked), the
flags 11b4931e, the two ids 6db1bf25 and 553929af (not known), and the gallery's albums (the story's photos).
"""
import copy
import json

import featurelib as fl
import guns
import heistprep
import items
import money
import phonecontacts

FEATURE = 'phone'
SEC = 0x96f1a1c3                                   # ScriptCellphoneSim
SCRIPT, INNER, K_SIMS = '$0x24d043f2', '$0x45a134ec', '$0x30aa3b16'
K_SIMID, K_THEME, K_RING = '$0xdba48883', '$0x056fb7e4', '$0xdc742dba'
SIMS = {'lucia': 0x1786051b, 'jason': 0x87435872}
CASE_SLOT = 0x851847c4                             # slotid_phone_case
NONE = 'none'                                      # no case equipped
NONE_LABEL = 'No case picked'
# the game's own lists, in its order: wallpaper 1 is the first, ringtone 0 is Silent
WALLPAPERS = ('Livid Circles', 'Green Circles', 'Teal Circles', 'Cyan Circles', 'Orange Circles', 'Rose Circles',
              'iFruit Glow', 'Rainbow Strip', 'Rainbow Rings', 'Rainbow Spiral', 'Rose Bokeh', 'Blue Bokeh', 'Green Bokeh',
              'Orange Bokeh', 'Wet Rose Gradient', 'Wet Blue Gradient', 'Wet Green Gradient', 'Wet Orange Gradient',
              'Hilltop', 'Lookout Tower', 'Boardwalk', 'Palm Tree Sunrise', 'Desert Tree', 'Beach Sunset')
OWN_WALLPAPER = {'lucia': 'Tomás', 'jason': 'Family'}       # wallpaper 25
RINGTONES = ('Silent', 'Wind Chimes', 'Dreamy', 'Beeps', 'Retro', 'Beam Me Up', 'Bugging', 'Echo', 'Samba Nights',
             'Digital Raindrops', 'Eerie')
RING_IDS = (0,) + tuple(fl.h('cellphone_ringtone_%02d' % i) for i in range(1, 11))
PLAIN, PATTERNED, CAMO, BRANDED = 'Plain Color Phone Case', 'Patterned Phone Case', 'Camo Phone Case', 'Branded Phone Case'
# item id: (kind, name), both the game's own text; the first of each is the one a new game has
CASES = {
    'lucia': {
        0x075e9cd4: (PLAIN, 'Magenta'), 0x129d682d: (PLAIN, 'Black'), 0x8ee560b3: (PLAIN, 'Cool Blue'),
        0x64270b37: (PLAIN, 'Light Sage'), 0xbd913e1a: (PLAIN, 'Orange'), 0x7fc1c26c: (PLAIN, 'Neon Red'),
        0x27cb9281: (PLAIN, 'White'), 0x3999361c: (PLAIN, 'Rich Yellow'),
        0x6aef3b55: (PATTERNED, 'Botanical Garden'), 0x5d409ff8: (PATTERNED, 'Retro Groovy'),
        0x867bf26e: (PATTERNED, 'Lucky Charms'), 0x78865683: (PATTERNED, 'Spot On'), 0xa1c6a903: (PATTERNED, 'Juicy'),
        0x95a3d1ee: (CAMO, 'Tropical Camo'), 0x8ba43def: (CAMO, 'Classic Urban Camo'),
        0xe16b697c: (CAMO, 'Two-Tone Urban Camo'), 0xd38ecdc3: (CAMO, 'Pink Classic Camo'),
        0x7e1ee04e: (BRANDED, 'KOD'), 0x53a18b54: (BRANDED, 'Sessanta Nove'), 0xab91bb3b: (BRANDED, 'Vice Beach'),
        0xfd1ade4c: (BRANDED, 'Vava Voom'), 0xc76472e0: (BRANDED, 'Eris')},
    'jason': {
        0x840502d0: (PLAIN, 'Dark Olive'), 0x7a74a5aa: (PLAIN, 'Black'), 0xb5971bf2: (PLAIN, 'Deep Blue'),
        0xa75b7f77: (PLAIN, 'Light Aqua'), 0xded56e6e: (PLAIN, 'Pewter'), 0xc19c33fc: (PLAIN, 'Orange'),
        0xfc8aa9d8: (PLAIN, 'Red'), 0xecf90ab5: (PLAIN, 'White'),
        0xee012746: (PATTERNED, 'The OG'), 0x48c7dcd2: (PATTERNED, 'Welcome to Leonida'),
        0x5285f04e: (PATTERNED, 'Dragon Skin'), 0x6bb8a2bb: (PATTERNED, 'Keep Clear'),
        0x61fe8f47: (PATTERNED, 'Crystal Clear'),
        0x41c95c15: (CAMO, 'Camo Splinter'), 0x4c8a7197: (CAMO, 'Urban Camo'), 0x3e19d4ba: (CAMO, 'Battle Storm'),
        0xdb490f1a: (CAMO, 'Blue Classic Camo'),
        0xc42897ff: (BRANDED, 'Gill Joy'), 0x88c2a130: (BRANDED, 'Brewski'), 0x9e9fccea: (BRANDED, 'Narcos'),
        0x6742de31: (BRANDED, 'Manatees'), 0x7af30591: (BRANDED, 'Marauder')},
}
PARTS = ('wallpaper', 'ringtone', 'case')
UNKNOWN = 'not known'


def wallpapers(who):
    return WALLPAPERS + (OWN_WALLPAPER[who],)


# ---------------------------------------------------------------- the phone's settings
def _sims(t):
    """{who: {K_THEME: (value, span), K_RING: (value, span)}}; layout_changed unless each phone has one row holding both
    as whole numbers."""
    inner, _ = fl.walk(t, SCRIPT, fl.key(SEC), INNER)
    out = {}
    for s, _ in fl.elements(t, fl.member(t, inner, K_SIMS)[0]):
        sim = heistprep._id(t, fl.member(t, s, K_SIMID)[0])
        who = next((w for w, x in SIMS.items() if x == sim), None)
        if who is None:
            continue
        if who in out:
            raise fl.FeatureError('layout_changed')
        out[who] = {}
        for k in (K_THEME, K_RING):
            a, z = fl.member(t, s, k)
            if not t[a:z].lstrip(b'-').isdigit():
                raise fl.FeatureError('layout_changed')
            out[who][k] = (int(t[a:z]), (a, z))
    if set(out) != set(SIMS):
        raise fl.FeatureError('layout_changed')
    return out


def _settings(cur):
    """(wallpaper 1 to 25 or None, ringtone 0 to 10 or None) of one phone."""
    theme, ring = cur[K_THEME][0], cur[K_RING][0] & fl.M32
    return theme if 1 <= theme <= len(WALLPAPERS) + 1 else None, RING_IDS.index(ring) if ring in RING_IDS else None


def _set_settings(t, picks):
    cur, edits, want = _sims(t), [], json.loads(t)
    for who, p in picks.items():
        row = next(r for r in want[SCRIPT][fl.key(SEC)][INNER][K_SIMS] if int(r[K_SIMID]['$data'], 16) == SIMS[who])
        for part, k in (('wallpaper', K_THEME), ('ringtone', K_RING)):
            if part in p:
                v = p[part] if part == 'wallpaper' else phonecontacts._s32(RING_IDS[p[part]])
                row[k] = v
                if v != cur[who][k][0]:
                    edits.append((cur[who][k][1], b'%d' % v))
    for (a, z), v in sorted(edits, reverse=True):               # from the end, so every span found stays put
        t = t[:a] + v + t[z:]
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    return t


# ---------------------------------------------------------------- the case
def _cases(inv, who):
    """(the character's checked inventory, the phone's container, [(row, equipped)] of its case rows)."""
    st = items._State(inv, who)
    if st.phone is None:
        raise fl.FeatureError('items_layout')
    rows = [(r, st.eq[r['guid']] is True) for r in st.kids[st.phone] if r['slot'] == CASE_SLOT]
    if any(r['list'] != 1 for r, _ in rows) or sum(on for _, on in rows) > 1:
        raise fl.FeatureError('items_layout')
    return st, st.phone, rows


class _NewCase:
    """One case row as buying one leaves it, in the form items._layout takes."""

    def __init__(self, item, phone):
        self.rows = [{'list': 1, 'item': item, 'slot': CASE_SLOT, 'parent': ('old', phone), 'qty': 1, 'eq': True, 'extra': {}}]


def _put_flags(t, nth, flags):
    """EquippedFlags of the nth inventory's main-list rows in flags ({row: bool}), in place."""
    s, _ = fl.walk(t, fl.CODE, fl.key(items.SEC), items.K_INVS)
    a, _ = fl.elements(t, s)[nth]
    col, _ = fl.member(t, fl.member(t, a, items.LISTS[0])[0], items.F)
    toks = items._array_tokens(t, col)
    for pos, on in flags.items():
        toks[pos] = items._token(on)
    return items._rewrite_array(t, col, toks)


def _set_case(t, who, want):
    """The case want (item id, or None for no case) on who's phone. The section's text, unchanged when it is on already."""
    nth = items.NTH[who]
    top, invs = guns._inventories(t)
    old = invs[nth]
    st, phone, rows = _cases(old, who)
    now = next((r for r, on in rows if on), None)
    if (now['item'] if now else None) == want:
        return t
    have = next((r for r, _ in rows if r['item'] == want), None)
    exp = copy.deepcopy(old)
    flags = items._column(exp[items.LISTS[0]][items.F])
    change = {r['pos']: r is have for r in (now, have) if r}
    for pos, on in change.items():
        flags[pos] = on
    if change:
        t = _put_flags(t, nth, change)
    if want is not None and have is None:
        n = len(st.view['items'])
        if items.item_over(n, 1, who):
            raise items.item_limit(who, n, 1)
        high, used, low = items._console(invs)

        def next_guid():
            nonlocal low
            low += 1
            while (high << 32 | low) in used:
                low += 1
            if low > fl.M32:
                raise fl.FeatureError('guid_overflow')
            return items._signed(high << 32 | low)
        values, parents, entries, _ = items._layout(_NewCase(want, phone), old, next_guid)
        t = items._edit(t, nth, old, values, parents, entries, [])
        top2, invs2 = guns._inventories(t)
        items._verify(exp, invs2[nth], who, values, parents, entries, [], None)
    else:
        top2, invs2 = guns._inventories(t)
        if invs2[nth] != exp:
            raise fl.FeatureError('verify_failed')
    if {k: v for k, v in top.items() if k != items.K_INVS} != {k: v for k, v in top2.items() if k != items.K_INVS} \
            or [x for i, x in enumerate(invs) if i != nth] != [x for i, x in enumerate(invs2) if i != nth]:
        raise fl.FeatureError('verify_failed')
    if [r['item'] for r, on in _cases(invs2[nth], who)[2] if on] != ([want] if want is not None else []):
        raise fl.FeatureError('verify_failed')
    return t


# ---------------------------------------------------------------- read and apply
def _name(who, part, v):
    if v is None:
        return UNKNOWN
    if part == 'wallpaper':
        return wallpapers(who)[v - 1]
    if part == 'ringtone':
        return RINGTONES[v]
    if v == NONE:
        return NONE_LABEL
    x = CASES[who].get(int(v, 16))
    return x[1] if x else UNKNOWN


def _now(s):
    """{who: {'wallpaper', 'ringtone', 'case', 'owned', 'problem', 'caseProblem'}}: what each phone has."""
    out = {w: {'wallpaper': None, 'ringtone': None, 'case': None, 'owned': [], 'problem': None, 'caseProblem': None} for w in SIMS}
    try:
        cur = _sims(s.text(SEC))
        for w in SIMS:
            out[w]['wallpaper'], out[w]['ringtone'] = _settings(cur[w])
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        for w in SIMS:
            out[w]['problem'] = 'layout_changed'
    try:
        invs = guns._inventories(s.text(items.SEC))[1]
    except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
        invs = []
    for w in SIMS:
        try:
            rows = _cases(invs[items.NTH[w]], w)[2]
            out[w]['case'] = next((fl.hexid(r['item']) for r, on in rows if on), NONE)
            out[w]['owned'] = [fl.hexid(r['item']) for r, _ in rows]
        except (money.SaveError, ValueError, KeyError, IndexError, TypeError) as e:
            out[w]['caseProblem'] = str(e) if isinstance(e, fl.FeatureError) else 'items_layout'
    return out


def read(b):
    """The two phones (GET /api/world's 'phone'): per character what the phone has now, and what it can have."""
    now = _now(fl.Save(b))
    return {'feature': FEATURE, 'risk': 'experimental', 'ringtones': [{'id': i, 'name': n} for i, n in enumerate(RINGTONES)],
            'characters': [{'key': w, 'name': items.NAME[w], **now[w],
                            'wallpapers': [{'id': i, 'name': n} for i, n in enumerate(wallpapers(w), 1)],
                            'cases': [{'id': fl.hexid(h), 'kind': k, 'name': n} for h, (k, n) in CASES[w].items()]}
                           for w in SIMS]}


def _picks(choice):
    if not isinstance(choice, dict) or set(choice) - set(SIMS):
        raise fl.FeatureError('bad_request')
    out = {}
    for who, p in choice.items():
        if not isinstance(p, dict) or set(p) - set(PARTS):
            raise fl.FeatureError('bad_request')
        for part, top in (('wallpaper', range(1, len(WALLPAPERS) + 2)), ('ringtone', range(len(RINGTONES)))):
            if part in p and (type(p[part]) is not int or p[part] not in top):
                raise fl.FeatureError('bad_request')
        if 'case' in p and p['case'] not in [NONE] + [fl.hexid(h) for h in CASES[who]]:
            raise fl.FeatureError('bad_request')
        if p:
            out[who] = p
    return out


def apply(b, choice):
    """choice: {'lucia': {'wallpaper', 'ringtone', 'case'}, 'jason': {...}}, any of them. -> (new bytes, log).
    Refusals: bad_request, layout_changed, items_layout, inventory_damaged, item_limit, guid_overflow, verify_failed."""
    picks = _picks(choice)
    s = fl.Save(b)
    was, texts = _now(s), {}
    if any('wallpaper' in p or 'ringtone' in p for p in picks.values()):
        texts[SEC] = _set_settings(s.text(SEC), picks)
    if any('case' in p for p in picks.values()):
        t = s.text(items.SEC)
        for who, p in picks.items():
            if 'case' in p:
                t = _set_case(t, who, None if p['case'] == NONE else int(p['case'], 16))
        texts[items.SEC] = t
    texts = {k: t for k, t in texts.items() if t != s.text(k)}
    if not texts:
        return b, []
    for k, t in texts.items():
        s.set_text(k, t)
    out = s.build()
    a, z = fl.Save(b), fl.Save(out)
    at = {a.index(k): t for k, t in texts.items()}
    if [e[0] for e in a.ents] != [e[0] for e in z.ents] or any(y != at.get(i, x) for i, (x, y) in enumerate(zip(a.secs, z.secs))):
        raise fl.FeatureError('verify_failed')
    now = _now(z)
    if any(now[w][part] != v for w, p in picks.items() for part, v in p.items()):
        raise fl.FeatureError('verify_failed')
    return out, [{'what': 'phone', 'label': 'Phone %s (%s)' % (part, items.NAME[w]), 'from': _name(w, part, was[w][part]),
                  'to': _name(w, part, now[w][part]), 'character': w}
                 for w in SIMS for part in PARTS if now[w][part] != was[w][part]]
