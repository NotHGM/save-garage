# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Character looks (Save Garage 1.57.0, the Wardrobe's Barber & salon part, experimental): put another character's
face, hair and body (Vicki, Mandy and more) on Lucia, or a man's on Jason, in their look records, and put Lucia's or
Jason's own look back. Asked for by the owner from two community outfit files of a PS5 mod menu that dress a character
live in memory (dev_scratch/research/npcreskin/01-decode.md has the decode; the files and their author aren't named in
the product). NOT TESTED ON A PS5: the game may not show these pieces on the player, or may show them wrongly.

WHAT THE COMMUNITY FILES ARE (decoded 10 Dec 2026; every hash resolved)
  An outfit file is a model key and a list of (item, variant) pairs. The model keys are the menu's 64-bit model keys
  (MurmurHash3 of the model name: cs_vicki 63073d1ee4a0783a, cs_mandy 95460bfdb3907738; its favourites hold
  player_story000_00, Lucia's model, and a frog). Every item is a kit of the character's own ped wardrobe data (SixNG
  ped-variations of cs_vicki and cs_mandy), and every variant is that kit's StateName (44e21c90 'base'; 0ca9532a
  'no_belt' on Mandy's shorts): the same (KitName, StateName) pair a save's IncludedKits holds. 'base' c9754acf on
  Vicki's file is the outfit type of her listed outfit eff6b078. Three entries (f0f10001, f0f10200, f0f10201 with
  5c6a2490, 'true' and the float 1.0) are the menu's own settings, no game kit.
  A file is a WHOLE look: the head set (head, eyes, eye caps, teeth), the grooming set (brows, lashes, the face and skin
  overlays, the hair colour), the hands and feet, the build and body-shape controls, the hair, and the clothes. Lucia's
  base look record 3db5f65a holds exactly that kind of list for her own head set, grooming set and body (her head kit
  9b098d4e, lookrepair.HEADS, among them): the record shape is the game's own.
  The files dress the NPC's own model, not Lucia's: the menu loads a preset as "the model, then the outfit", and the
  "Mandy as Lucia" file's model is cs_mandy (a runtime patch of that menu maps Lucia's model to Mandy's; research_scratch
  /player-model/NOTES.md). So they show that the pieces work on Mandy's and Vicki's own models, not on Lucia's.

WHY IT MIGHT WORK, AND WHY IT MIGHT NOT
  For: Vicki and Mandy are on Lucia's body (fit fr1), every head of that body is the same base head with per-head vertex
  offsets (SixNG head-deltas), Lucia's own ped data already holds another fr1 head (head_fr1_cau_076_o, abc637da)
  beside hers, the hands and feet are the same drawables retextured, and the body-shape controls are the same rig
  controls her own presets use (gcweight*, gcmuscle*, gcbreasts...). Nothing is tied to another skeleton.
  Against: every face, skin and body kit of theirs is in their own ped data only (not Lucia's, not the item database),
  and kits from other characters' wardrobes have not stayed on a player when written into a save: other characters'
  waist bags didn't show and neck gaiter colours didn't stay (owner's PS5, 8 Dec 2026, tryonpieces.py), and Vicki's,
  Andy's and Valentina's pieces in a PC player's saved outfits were swapped for Lucia's own after a reload
  (dev_notes/npc_clothing.md). Those were outfit records; nothing has tested a look record (the body layer) yet. Kits of
  her own data that no shop sells did stay in her looks (storyhair.py, PS5-tested). So it is offered behind
  Experimental, with her own look kept for one-click restore.

WHERE IT WRITES (PlayerAppearance 9653b39d, the character's entry, like storyhair and lookrepair)
  Every record of the character that holds a head (a kit with the role 'head' or 'eyes' in OWN or ROLES): her base look
  3db5f65a and the other looks the game keeps with her face (2750d0b2, 13cbed55, a714bf1a in 16 of 27 game-written
  saves; an outfit she has on that holds her face, 9d26590d, in one). The 11 saved-outfit slots never.
  In each, by group (face, hair, body; the page picks which): every kit of that group (her own, from her ped data, or
  her barber and story hair, or a preset's) comes out, and the preset's kits of that group go in at the place of the
  first one. A group the record has no kit of isn't added. Everything else in the record stays where it was, byte for
  byte (garments, piercings, tattoos and make-up she bought, nails, first-person hands, body hair). The outfit part is
  not written here: the page puts the character's outfit into a free saved-outfit slot through the Outfit editor (with
  "Allow pieces the game hasn't written", as the costume looks), so all its checks apply.
  RESTORE: read() gives the character's look records as they are when no preset kit is in them ('own': the records and
  the file's size); the page keeps that copy (this browser) before the first look is written, and {'restore':
  {'records': {slot: [[kit, state]]}, 'size': n}} writes it back, kit for kit, and gives the file the copy's length
  again (a look can make the file longer, and an edit never makes it shorter: money._rebuild pads it with zeros; the
  restore keeps every byte of content and only drops or adds trailing zeros, money.repad). It is refused (restore_mismatch) unless each record is still there with every kit
  outside the three groups exactly as in the copy (so it is this save, and the game hasn't changed what she wears
  since), and every kit in the copy is either such a kept kit or one of the groups'. The result is the copy, byte for
  byte (the whole file, when nothing else in the edit changed it). Without a copy, the preset 'own' puts back the look the game gives the character (OWN_LOOK).

WHAT IT CHANGES ({'experimental': True, 'lucia': {'preset': id, 'parts': ['face', 'hair', 'body']} |
                  {'restore': {'records': {...}}}, 'jason': {...}})
  The kit lists of the records above, nothing else. Checked before writing: the section parses to the old one with
  exactly the planned kit lists, every other section is byte for byte the same, and the same edit again changes
  nothing. A save whose records already hold the chosen look is left as it is.

REFUSED (FeatureError, nothing written)
  experimental_off (the edit doesn't carry 'experimental': true), bad_request, not_offered (an unknown preset, or one
  for the other body: "that look is Jason's"), looks_layout (the character's entry or looks can't be read, or a record to
  change holds a kit not written the game's way; the record as the detail), no_look (no record of theirs holds a head),
  restore_mismatch, verify_failed.
"""
import json
import re

import barber as BB
import barberdata as BD
import charlooksdata as C
import featurelib as fl
import hairdata
import items
import money
import outfitdata as D
import player as P
import storyhair as SH

FEATURE = 'charlooks'
LOOKS, K_OUTFITS, K_SAVED, K_KITS, K_KIT, K_STATE = P.LOOKS, P.K_OUTFITS, P.K_SAVED, P.K_KITS, P.K_KIT, P.K_KIT_STATE
BASE = '%08x' % P.KIT_BASE
WHO = ('lucia', 'jason')
GROUPS = ('face', 'hair', 'body')
OUTFIT_SLOTS = frozenset(int(x, 16) for x in D.OUTFIT_SLOTS)
GROUP = {'head': 'face', 'eyes': 'face', 'eyecaps': 'face', 'teeth': 'face', 'brows': 'face', 'lashes': 'face',
         'overlay': 'face', 'complexion': 'face', 'decal': 'face',
         'hair': 'hair', 'haircolour': 'hair',
         'hands': 'body', 'feet': 'body', 'build': 'body', 'shape': 'body', 'tattoo': 'body'}
HEAD_ROLES = ('head', 'eyes')
KIT = SH.KIT                                              # {"$0x65121749":{"$data":"0x<kit>"},"$0x3eaddcd7":{"$data":"0x<state>"}}
HEX = re.compile(r'^[0-9a-f]{8}$')
# The look the game gives each character, for 'own' (no copy kept): the role kits of the base look 3db5f65a that 21 of
# the 27 game-written saves of research_scratch/player-model/saves.txt hold (Lucia: the same 17 face and 4 body kits in
# all 21; Jason: the same 17 face and 2 body kits, hairstyle cce8414e and five colour kits in 21). Lucia's hairstyle in
# those saves is one she bought (a barber item), so hers is her default story ponytail c3705dc9 in the story colour
# b9691420 (storyhair.py), with the two strand colour kits all 21 hold.
OWN_LOOK = {
    'lucia': {'face': ['adb206b7', '9b098d4e', '144e6ee3', '9a20772d', '2e50b2e8', '5305781b', '9df06b83', '446b58a5',
                       '57a44e85', '6b138f66', '568c336a', '311dcee0', '20b0fcc8', '117d2b10', '09ee558b', '3556a951',
                       'c59b1098'],
              'hair': ['c3705dc9', 'b9691420', '776b20b8', '72c83830'],
              'body': ['07d27af3', '492eee75', 'c4a50ff5', '5ba5864b']},
    'jason': {'face': ['bf43d9dd', '90355d25', '1ffa54dc', '9bb292b4', '025f155a', '1f9f4954', '0a10293e', '404369b4',
                       '4763f298', '879757f2', '97cea2b6', '9b355f82', 'af03009b', 'af85056d', '55a08b23', '32fe9e34',
                       'b543c553'],
              'hair': ['cce8414e', '1aa4451f', '38c92bd2', 'bb795106', 'bdbfef4d', 'ca00e972'],
              'body': ['b9bab173', '25789079']}}
# Outfit pieces are written by the Outfit editor, which refuses a StateName the game writes for no garment of hers
# (bad_state); a piece in such a state (Vicki's shorts 3b8f741e, her nose piercing 9dbbfb97) is left out of the outfit
# the page adds, and the page says so.
OUTFIT_STATES = frozenset({BASE, '0ca9532a', '1e2f0834', '9ed83011', 'a03cdd16', 'cf0f312f', '7374b376', 'f8a80346'})


def _presets():
    out = {}
    for p in C.PRESETS:
        out[(p['who'], p['id'])] = p
    for who in WHO:
        out[(who, 'own')] = {'id': 'own', 'who': who, 'name': P.NAME[who], 'model': ('player_story000_00' if who == 'lucia'
                                                                                     else 'player_story000_01'),
                             'src': 'own', **{g: [[k, BASE] for k in OWN_LOOK[who][g]] for g in GROUPS}, 'outfit': []}
    return out


PRESETS = _presets()
_PRESET_KITS = {}                                          # kit -> group, for every preset's look kits
for _p in PRESETS.values():
    for _g in GROUPS:
        for _k, _s in _p[_g]:
            _PRESET_KITS.setdefault(_k, _g)
_HAIR = (SH.STORY_STYLE_IDS | hairdata.STYLES | hairdata.COLOURS | {SH.STORY_COLOUR}
         | {int(x, 16) for x in BD.ALL_STYLES} | {int(x, 16) for x in BD.ALL_COLOURS})
_FACE = BB.BROW_IDS | BB.LASH_IDS
_BEARD = BB.BEARD_KITS | set(BB.BC_ITEMS) | set(BB.BC_SUBS) | {int(x, 16) for x in BD.ALL_BEARD_COLOURS}


def group_of(who, kit):
    """The group a kit of this character's look records is in ('face', 'hair', 'body'), or None (kept as it is)."""
    r = C.OWN[who].get(kit) or C.ROLES.get(kit)
    if r:
        return GROUP[r]
    if kit in _PRESET_KITS:
        return _PRESET_KITS[kit]
    h = int(kit, 16)
    e = items.ITEMS.get(h)
    if e and e['k'] == 'hair':
        return 'face' if who == 'jason' and int(e['s'], 16) in (BB.SLOT['beard'], BB.SLOT['beardColour']) else 'hair'
    if h in _HAIR:
        return 'hair'
    if h in _FACE or (who == 'jason' and h in _BEARD):
        return 'face'
    return None


def is_head(who, kit):
    return (C.OWN[who].get(kit) or C.ROLES.get(kit)) in HEAD_ROLES


def _entry(t, who):
    try:
        s, _ = fl.walk(t, fl.CODE, fl.key(LOOKS), K_OUTFITS)
        mine = []
        for a, _ in fl.elements(t, s):
            if t[a] != ord('{'):
                continue
            m = {k: (vs, ve) for k, vs, ve in fl.members(t, a)}
            if '$key' in m and t[slice(*m['$key'])] == b'"0x%08x"' % P.OUTFIT_KEY[who]:
                mine.append(m)
    except (fl.FeatureError, KeyError, IndexError, ValueError) as e:
        raise fl.FeatureError('looks_layout', 'entry') from e
    if len(mine) != 1:
        raise fl.FeatureError('looks_layout', 'entry_missing' if not mine else 'entry_twice')
    m = mine[0]
    if K_SAVED not in m or t[m[K_SAVED][0]] != ord('['):
        raise fl.FeatureError('looks_layout', 'records')
    return m


def records(t, who):
    """[(slot, (start, end) of its kits list, [(kit, state)] or None when a kit isn't in the game's form)] of every
    record of `who` that holds a head, saved-outfit slots left out."""
    m = _entry(t, who)
    out = []
    for ra, _ in fl.elements(t, m[K_SAVED][0]):
        if t[ra] != ord('{'):
            continue
        rm = {k: (vs, ve) for k, vs, ve in fl.members(t, ra)}
        key = re.fullmatch(rb'"0x([0-9a-f]{8})"', t[slice(*rm.get('$key', (0, 0)))])
        if not key or K_KITS not in rm or t[rm[K_KITS][0]] != ord('['):
            continue
        slot = int(key.group(1), 16)
        if slot in OUTFIT_SLOTS:
            continue
        kits, odd = [], False
        for ka, kz in fl.elements(t, rm[K_KITS][0]):
            k = KIT.fullmatch(t[ka:kz])
            if k:
                kits.append((k.group(1).decode(), k.group(2).decode()))
            else:
                odd = True
                hx = re.search(rb'"0x([0-9a-f]{8})"', t[ka:kz])      # a head written another way still counts
                kits.append((hx.group(1).decode() if hx else '', None))
        if any(is_head(who, k) for k, _ in kits):
            out.append((slot, rm[K_KITS], None if odd else kits))
    return out


def kept(who, kits):
    return [(k, s) for k, s in kits if group_of(who, k) is None]


def reskin(who, kits, preset, parts):
    """The record's kits with the preset's groups in `parts` put in (module docstring)."""
    out, done = [], set()
    for k, s in kits:
        g = group_of(who, k)
        if g in parts:
            if g not in done:
                done.add(g)
                out += [(x, y) for x, y in preset[g]]
            continue
        out.append((k, s))
    return out


def now(who, recs):
    """Which look the records hold: a preset id, 'own' (no preset kit and her own head), 'mixed', or None."""
    heads = {k for _, _, kits in recs if kits for k, _ in kits if is_head(who, k)}
    if not heads:
        return None
    found = set()
    for (w, pid), p in PRESETS.items():
        if w == who and any(k in heads for k, _ in p['face'] if (C.OWN[who].get(k) or C.ROLES.get(k)) == 'head'):
            found.add(pid)
    if len(found) == 1:
        return found.pop()
    return 'mixed' if found else None


def _text(kits):
    return b'[' + b','.join(b'{"$0x65121749":{"$data":"0x%s"},"$0x3eaddcd7":{"$data":"0x%s"}}' % (k.encode(), s.encode())
                            for k, s in kits) + b']'


def _choice(who, c):
    if not isinstance(c, dict) or set(c) - {'preset', 'parts', 'restore'} or (('preset' in c) == ('restore' in c)):
        raise fl.FeatureError('bad_request', who)
    if 'restore' in c:
        r = c['restore']
        if not isinstance(r, dict) or set(r) - {'records', 'size'} or not isinstance(r.get('records'), dict) or not r['records']:
            raise fl.FeatureError('bad_request', who)
        size = r.get('size')
        if size is not None and (not isinstance(size, int) or isinstance(size, bool) or not 0 < size < 1 << 31):
            raise fl.FeatureError('bad_request', who)
        recs = {}
        for slot, kits in r['records'].items():
            if not isinstance(slot, str) or not HEX.match(slot) or not isinstance(kits, list):
                raise fl.FeatureError('bad_request', who)
            if not all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) and HEX.match(y) for y in x) for x in kits):
                raise fl.FeatureError('bad_request', who)
            recs[int(slot, 16)] = [tuple(x) for x in kits]
        return ('restore', recs, size)
    pid = c['preset']
    parts = c.get('parts', list(GROUPS))
    if not isinstance(pid, str) or not isinstance(parts, list) or not parts or set(parts) - set(GROUPS):
        raise fl.FeatureError('bad_request', who)
    if (who, pid) not in PRESETS:
        other = next((w for w in WHO if (w, pid) in PRESETS), None)
        raise fl.FeatureError('not_offered', other)
    p = PRESETS[(who, pid)]
    parts = [g for g in GROUPS if g in parts and p[g]]           # a story face has no body: her own stays
    if not parts:
        raise fl.FeatureError('bad_request', who)
    return ('preset', (p, parts), None)


def plan(t, who, choice):
    """[(slot, (start, end), old kits, new kits)] of the records that change."""
    kind, arg, _size = choice
    recs = records(t, who)
    if kind == 'restore':
        by = {s: (span, kits) for s, span, kits in recs}
        out = []
        for slot, back in arg.items():
            if slot not in by:
                raise fl.FeatureError('restore_mismatch', '%08x' % slot)
            span, kits = by[slot]
            if kits is None:
                raise fl.FeatureError('looks_layout', '%08x' % slot)
            if kept(who, kits) != kept(who, back):
                raise fl.FeatureError('restore_mismatch', '%08x' % slot)
            if not any(is_head(who, k) for k, _ in back):
                raise fl.FeatureError('restore_mismatch', '%08x' % slot)
            if back != kits:
                out.append((slot, span, kits, list(back)))
        return out
    if not recs:
        raise fl.FeatureError('no_look')
    preset, parts = arg
    out = []
    for slot, span, kits in recs:
        if kits is None:
            raise fl.FeatureError('looks_layout', '%08x' % slot)
        new = reskin(who, kits, preset, parts)
        if new != kits:
            out.append((slot, span, kits, new))
    return out


def read(b):
    """{'presets': {who: [{'id', 'name', 'about', 'model', 'src', 'outfits', 'kits': {group: n}, 'outfit': {'kits',
    'label', 'flag', 'allowUnwritten'} | None, 'left': [[kit, state]] (outfit pieces left out)}]}, 'characters': {who:
    {'problem', 'detail', 'records': [slot], 'now': preset id | 'own' | 'mixed' | None, 'own': {slot: [[kit, state]]}
    (the records as they are, when 'own': the copy the page keeps for a restore)}}}"""
    out = {'presets': {w: [] for w in WHO}, 'characters': {}}
    for (who, pid), p in PRESETS.items():
        kits = [k for k in p['outfit'] if k[1] in OUTFIT_STATES]
        out['presets'][who].append({'id': pid, 'name': p['name'], 'about': p.get('about', ''), 'model': p['model'],
                                    'src': p['src'], 'outfits': p.get('outfits', 0),
                                    'kits': {g: len(p[g]) for g in GROUPS},
                                    'outfit': {'kits': kits, 'label': 'cbe62f7c', 'flag': 0, 'allowUnwritten': True} if kits else None,
                                    'left': [k for k in p['outfit'] if k[1] not in OUTFIT_STATES]})
    try:
        t = fl.Save(b).text(LOOKS)
    except Exception:
        t = None
    for who in WHO:
        c = {'problem': None, 'detail': None, 'records': [], 'now': None, 'own': None}
        try:
            if t is None:
                raise fl.FeatureError('looks_layout', 'section')
            recs = records(t, who)
            c['records'] = ['%08x' % s for s, _, _ in recs]
            odd = next(('%08x' % s for s, _, k in recs if k is None), None)
            if odd:
                c['problem'], c['detail'] = 'looks_layout', odd
            elif not recs:
                c['problem'] = 'no_look'
            else:
                c['now'] = now(who, recs) or ('own' if not any(_PRESET_KITS.get(k) and k not in C.OWN[who]
                                                               for _, _, kits in recs for k, _ in kits) else 'mixed')
                if c['now'] == 'own':
                    c['own'] = {'records': {'%08x' % s: [list(x) for x in kits] for s, _, kits in recs}, 'size': len(b)}
        except fl.FeatureError as e:
            c['problem'], c['detail'] = str(e), getattr(e, 'detail', None)
        out['characters'][who] = c
    return out


def apply(b, choice):
    """-> (bytes, log). See the module docstring."""
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'lucia', 'jason'}:
        raise fl.FeatureError('bad_request')
    if choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off')
    s = fl.Save(b)
    try:
        t = s.text(LOOKS)
    except Exception as e:
        raise fl.FeatureError('looks_layout', 'section') from e
    t2, log, size = t, [], None
    for who in WHO:
        if who not in choice:
            continue
        ch = _choice(who, choice[who])
        found = plan(t2, who, ch)
        if not found:
            continue
        for slot, (x, y), _old, new in sorted(found, key=lambda f: -f[1][0]):
            t2 = t2[:x] + _text(new) + t2[y:]
        # the read-back: the section parses to the old one with exactly these kit lists, and the same edit again
        # changes nothing
        try:
            exp, got = json.loads(t), json.loads(t2)          # t: the section before this character's change
        except ValueError as e:
            raise fl.FeatureError('verify_failed') from e
        want = {sl: new for sl, _, _, new in found}
        e = next(x for x in exp[fl.CODE][fl.key(LOOKS)][K_OUTFITS] if x.get('$key') == '0x%08x' % P.OUTFIT_KEY[who])
        for r in e[K_SAVED]:
            if isinstance(r, dict) and r.get('$key') and int(r['$key'], 16) in want:
                r[K_KITS] = [{K_KIT: {'$data': '0x' + k}, K_STATE: {'$data': '0x' + st}} for k, st in want[int(r['$key'], 16)]]
        if exp != got or plan(t2, who, ch):
            raise fl.FeatureError('verify_failed')
        t = t2
        kind, arg, sz = ch
        size = sz or size
        if kind == 'restore':
            label, what = 'Own look put back (%s)' % P.NAME[who], 'restore'
        else:
            label, what = '%s look (%s)' % (arg[0]['name'], P.NAME[who]), arg[0]['id']
        log.append({'what': FEATURE, 'feature': FEATURE, 'character': who, 'label': label, 'look': what,
                    'parts': [] if kind == 'restore' else arg[1], 'records': sorted('%08x' % sl for sl, _, _, _ in found),
                    'from': sum(len(o) for _, _, o, _ in found), 'to': sum(len(n) for _, _, _, n in found),
                    'experimental': True})
    if not log:
        return b, []
    s.set_text(LOOKS, t2)
    out = s.build()
    if size:                                       # a restore: the file as long as the one the copy was kept from (the
        bare = money.repad(out)                    # build never makes it shorter than this one; only zero padding moves)
        if len(bare) <= size:
            out = bare + b'\0' * (size - len(bare))
    s2, s0 = fl.Save(out), fl.Save(b)
    if len(s0.secs) != len(s2.secs) or any(x != y for i, (x, y) in enumerate(zip(s0.secs, s2.secs)) if i != s0.index(LOOKS)):
        raise fl.FeatureError('verify_failed')
    if fl.Save(out).text(LOOKS) != t2:
        raise fl.FeatureError('verify_failed')
    return out, log
