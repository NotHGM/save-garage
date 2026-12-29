# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Street encounters that won't come back (Save Garage feature module, the Completion tab's Experiments, 1.58.0;
GitHub #193): put the cooldown records of one kind of street encounter back to 0, so the game can start it again.
EXPERIMENTAL: the Dumpster Lawyer was tested on an Xbox by a player, the VR guy at the Key Lento house (1.61.0, GitHub
#412) on a PS5 by a player; only with choice {'experimental': True}.

THE REPORT (GitHub #193, AnthonyDB90, Xbox, 11 Dec 2026)
  After the Dumpster Lawyer's three variations (refused drugs, the cigarette, hiding in his dumpster) he never came back.
  In the raw parameter editor, Cooldowns > FamilyCooldowns held six records for his family (FamilyNames 977476081,
  0x3a4319f1, VariationIndices 0 to 2 by Categories 1 and 2), each with ExpireTimes 4294967295 (0xFFFFFFFF). He set the
  six ExpireTimes to 0, deleted nothing and left FamilyEngagement as it was. On the Xbox the lawyer came up again at
  once when approaching a dumpster, and hiding in his dumpster worked again. Not known yet: whether the weapon reward
  (the Dumpster K17 MCD) comes again.

THE PS5 REPORT (GitHub #412, luezoid, PS5, 13 Dec 2026)
  The VR guy at the Key Lento house (family 0x8cb946ac = joaat('vrsexsession')) never came back. His FamilyCooldowns
  records (VariationIndices 0 / Categories 1 and VariationIndices 4 / Categories 2) held ExpireTimes 4294967295. He set
  both to 0 by hand, nothing else, in all his manual saves; on the PS5 the VR guy came back on the second visit, and the
  safe and its watch were obtained. That is exactly the write below, and the first PS5 test of it.

WHERE IT LIVES (section Cooldowns 749dffa7, CodeSaveBlock wrapper)
  CooldownGroups c7328abf {Names, ExpireTimes}: not read or written here (gangs.py: a gang location joins it after a
  visit).
  FamilyCooldowns 4eaa5ba8: four parallel typed arrays, one record per index:
    FamilyNames 126c38b0 (int_array): the encounter family, joaat of its script name (dumpsterped = 0x3a4319f1);
    ExpireTimes 3fe7456c (int_array): the play time left until the record's cooldown ends, in milliseconds (worldreset.py);
    0xFFFFFFFF never ends, 0 is free;
    VariationIndices 2db5fcdb (char_array) and Categories 3e37b632 (char_array): which record of the family it is.
  FamilyEngagement 4355c489 {FamilyNames, AttractCounts 781a1d67, EngageCounts da3b659a, ExhaustCounts 144f6d73}: how
  often each family drew the player in; read for the page only, never written.
  In the 20 game-written saves of the owner's playthroughs (research_scratch/features/saves) the four arrays always have
  the same length (26 to 301 records), every family has one to four records, and 0xFFFFFFFF holds for whole families
  (the Dumpster Lawyer's two records from A5 on, nervousclerk, mistakenvalet, ...), while others hold running times.

THE SPAWN POINTS (1.70.0; GitHub #193, jabi825, PS5, 19 Dec 2026)
  With the ExpireTimes at 0 (and later the FamilyEngagement counters too) the Dumpster Lawyer still didn't come back in
  jabi825's save. Cooldowns' 948aee30 (an
  int64_array of 600 to 1,200 different values, not sorted: the spawn points the game has used up) had gained four entries
  between the last save without him and the first with him. jabi825 took those four out and changed nothing else: carrying
  a stash bag and aiming at the dumpster by the old North Beach Bay hideout, the lawyer came out at once, the weapon
  scene played, and the Dumpster K17 MCD kit 9e7557a0 went from 0 to 15. The game then put 8786136c93fdf5c6 back.
  In 98 different saves (44 with records of his family, 54 without):
    f67392587b6511a8  in 43 of the 44, in none of the 54: his
    03857c94ccabcd40  in 42 of the 44, in none of the 54: his
    8786136c93fdf5c6  in 8 of the 44, in 2 of the 54; the game wrote it when he came at that dumpster: his dumpster
    bcaa834b9feff546  in 14 of the 44, in 3 of the 54: nothing ties it to him, so it is NOT touched. jabi825 took it
                      out too, and the game didn't put it back
  SPAWN_POINTS holds the first three. They are taken out only for a picked Dumpster Lawyer the save has records of. The VR
  guy came back without this (#412), so he has none.

THE FAMILIES OFFERED (FAMILIES: the Dumpster Lawyer since 1.58.0, the VR guy since 1.61.0)
  Only a family someone has tested is offered: the Dumpster Lawyer (Xbox) and the VR guy (PS5). Every other family in the save is counted on the
  page as 'other encounter families' (how many, their records, how many never end), read only, with no names and
  nothing to pick. 18 of them have script names in the community GTA 6 hash database whose joaat matches the save's
  hash (nervousclerk 0xdea69078, mistakenvalet 0xab4596f9, armoredcarrobbery 0x6a20753b, ...); they stay out until one
  is tested.

WHAT IT WRITES ({'experimental': True, 'families': ['3a4319f1', ...]})
  For each family picked, every FamilyCooldowns record of it whose ExpireTimes is 0xFFFFFFFF gets ExpireTimes 0, and its
  SPAWN_POINTS leave 948aee30 (the other entries keep their order). That is all: no record is added, removed or moved, a record on a running cooldown keeps its time (the game ends it), and
  FamilyNames, VariationIndices, Categories, FamilyEngagement, CooldownGroups and every other section stay byte for byte.
  The read-back checks that the parsed section is the old one with exactly those ExpireTimes and entries changed, every other
  section is unchanged, and a second run changes nothing. A family with nothing blocked and no spawn point held back changes nothing.
  Refused (FeatureError, nothing written): bad_request, experimental_off, not_offered (any family but those in FAMILIES),
  layout_changed (the arrays aren't the shape above), verify_failed.
"""
import json

import featurelib as fl
import heistprep

FEATURE = 'encounters'
SEC = 0x749dffa7                                   # Cooldowns
K_FC, K_FE = '$0x4eaa5ba8', '$0x4355c489'          # FamilyCooldowns, FamilyEngagement
K_NAMES, K_EXPIRE = '$0x126c38b0', '$0x3fe7456c'   # FamilyNames, ExpireTimes
K_VAR, K_CAT = '$0x2db5fcdb', '$0x3e37b632'        # VariationIndices, Categories
K_ATTRACT, K_ENGAGE, K_EXHAUST = '$0x781a1d67', '$0xda3b659a', '$0x144f6d73'
NEVER = 0xffffffff                                 # ExpireTimes that never ends
# family hash -> (script name, name on the page, tested on: 'xbox' or 'ps5'). The page translates a name that has a
# translation (the VR guy's) and shows the others as they are (the Dumpster Lawyer).
FAMILIES = {
    0x3a4319f1: ('dumpsterped', 'Dumpster Lawyer', 'xbox'),        # GitHub #193, AnthonyDB90 on an Xbox
    0x8cb946ac: ('vrsexsession', 'The VR guy (Key Lento)', 'ps5'),  # GitHub #412, luezoid on a PS5
}
DUMPSTER = 0x3a4319f1
VRGUY = 0x8cb946ac
K_SPAWNS = '$0x948aee30'                           # the spawn points the game has used up (int64_array)
SPAWN_POINTS = {DUMPSTER: (0x03857c94ccabcd40, 0xf67392587b6511a8, 0x8786136c93fdf5c6)}   # GitHub #193, jabi825 on a PS5
M64 = (1 << 64) - 1


def _ints(t, obj, k, signed=False):
    """(object start, [int]) of the typed array k in the object at obj; layout_changed for anything else."""
    s, _ = fl.member(t, obj, k)
    _, toks = fl.typed_values(t, s)
    try:
        vals = [int(x) for x in toks]
    except ValueError:
        raise fl.FeatureError('layout_changed')
    if any(not (-0x80000000 if signed else 0) <= v <= NEVER for v in vals):
        raise fl.FeatureError('layout_changed')
    return s, vals


def _table(t):
    """The FamilyCooldowns records and the FamilyEngagement counters of a Cooldowns section text:
    (ExpireTimes object start, names, expires, variations, categories, {family: (attract, engage, exhaust)})."""
    fc, _ = fl.walk(t, fl.CODE, fl.key(SEC), K_FC)
    _, names = _ints(t, fc, K_NAMES)
    es, expires = _ints(t, fc, K_EXPIRE)
    _, var = _ints(t, fc, K_VAR, True)
    _, cat = _ints(t, fc, K_CAT, True)
    if not len(names) == len(expires) == len(var) == len(cat):
        raise fl.FeatureError('layout_changed')
    eng = {}
    try:
        fe, _ = fl.walk(t, fl.CODE, fl.key(SEC), K_FE)
        _, fn = _ints(t, fe, K_NAMES)
        cols = [_ints(t, fe, k, True)[1] for k in (K_ATTRACT, K_ENGAGE, K_EXHAUST)]
        if all(len(c) == len(fn) for c in cols):
            eng = {h: tuple(c[i] for c in cols) for i, h in enumerate(fn)}
    except (fl.FeatureError, IndexError, KeyError):
        eng = {}                                    # the counters are only shown; the reset doesn't need them
    return es, names, expires, var, cat, eng


def _spawns(t):
    """(object start, end, [value token], [value as an unsigned 64-bit number]) of the used spawn points; a save without
    the list, or with one that isn't a list of numbers, has none to free: (None, None, [], [])."""
    try:
        o, e = fl.walk(t, fl.CODE, fl.key(SEC), K_SPAWNS)
        _, toks = fl.typed_values(t, o)
        return o, e, toks, [int(x) & M64 for x in toks]
    except (fl.FeatureError, ValueError, IndexError, KeyError):
        return None, None, [], []


def _held(h, names, spawns):
    """The spawn points of family h that the game has used up, in a save that has records of the family."""
    return [x for x in SPAWN_POINTS.get(h, ()) if x in spawns] if h in names else []


def _state(e):
    return 'never' if e == NEVER else 'free' if e == 0 else 'timed'


def _family(h, names, expires, var, cat, eng, spawns=()):
    script, name, tested = FAMILIES[h]
    rows = [{'index': i, 'variation': var[i], 'category': cat[i], 'expires': expires[i], 'state': _state(expires[i])}
            for i, n in enumerate(names) if n == h]
    count = {k: sum(1 for r in rows if r['state'] == k) for k in ('never', 'timed', 'free')}
    e = eng.get(h)
    held = _held(h, names, spawns)
    return {'id': fl.hexid(h), 'script': script, 'name': name, 'tested': tested, 'records': len(rows), **count,
            'canReset': count['never'] > 0 or bool(held), 'rows': rows, 'spawns': ['%016x' % x for x in held],
            'engagement': {'attract': e[0], 'engage': e[1], 'exhaust': e[2]} if e else None}


def read(b):
    """The street encounters of this save (GET /api/completion's 'encounters'): the families offered (the Dumpster Lawyer
    and the VR guy, each listed even with no records yet) with its records and how many never end ('never'), are on a running cooldown
    ('timed') or are free, and which of its spawn points the game has used up ('spawns'); and the other encounter families, counted only ('others': families, records, never)."""
    try:
        t = fl.Save(b).text(SEC)
        _, names, expires, var, cat, eng = _table(t)
        spawns = set(_spawns(t)[3])
    except (fl.money.SaveError, ValueError, KeyError, IndexError):
        return {'feature': FEATURE, 'families': [], 'problem': 'layout_changed', 'risk': 'experimental'}
    fams = [_family(h, names, expires, var, cat, eng, spawns) for h in FAMILIES]
    other = [i for i, n in enumerate(names) if n not in FAMILIES]
    return {'feature': FEATURE, 'families': fams, 'records': len(names),
            'others': {'families': len({names[i] for i in other}), 'records': len(other),
                       'never': sum(1 for i in other if expires[i] == NEVER)},
            'risk': 'experimental'}


def kept(t, h):
    """True when the Cooldowns text t still holds something of family h that forget() would take out: a FamilyCooldowns
    record, or FamilyEngagement counters that say the player took part or used it up."""
    _, names, _, _, _, eng = _table(t)
    return h in names or any(eng.get(h, (0, 0, 0))[1:])


def forget(t, h):
    """The Cooldowns text with family h as in a save that never played it: its records out of the four FamilyCooldowns
    arrays, and its counters at 1, 0, 0 (drawn in once, never took part, never used up). socialposts.py uses it for No
    Paws Clause (magvlas, GitHub #862). Read back: the parsed section is the old one with exactly that changed."""
    exp = json.loads(t)
    box = exp[fl.CODE][fl.key(SEC)]
    _, names, _, _, _, eng = _table(t)
    out = {i for i, n in enumerate(names) if n == h}
    if out:
        for k in (K_NAMES, K_EXPIRE, K_VAR, K_CAT):
            o, _ = fl.member(t, fl.walk(t, fl.CODE, fl.key(SEC), K_FC)[0], k)
            (s, e), toks = fl.typed_values(t, o)
            t = fl.splice(t, s, e, b','.join(x for i, x in enumerate(toks) if i not in out))
            box[K_FC][k]['$data'] = [x for i, x in enumerate(box[K_FC][k]['$data']) if i not in out]
        if len(out) == len(names):                  # how the game writes four empty arrays is unknown
            raise fl.FeatureError('layout_changed')
    if any(eng.get(h, (0, 0, 0))[1:]):
        i = box[K_FE][K_NAMES]['$data'].index(h)
        for k, v in ((K_ATTRACT, 1), (K_ENGAGE, 0), (K_EXHAUST, 0)):
            o, _ = fl.member(t, fl.walk(t, fl.CODE, fl.key(SEC), K_FE)[0], k)
            t = fl.typed_set(t, o, i, fl.typed_values(t, o)[1][i], b'%d' % v)
            box[K_FE][k]['$data'][i] = v
    if json.loads(t) != exp or kept(t, h):
        raise fl.FeatureError('verify_failed')
    return t


def _choice(choice):
    if choice is None:
        return []
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'families'}:
        raise fl.FeatureError('bad_request')
    fams = choice.get('families') or []
    if not isinstance(fams, list) or not all(isinstance(x, str) for x in fams):
        raise fl.FeatureError('bad_request')
    out = []
    for x in fams:
        try:
            h = int(x, 16)
        except ValueError:
            raise fl.FeatureError('bad_request')
        if h not in FAMILIES:
            raise fl.FeatureError('not_offered', x)
        if h not in out:
            out.append(h)
    if out and choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'street encounter resets are experimental')
    return out


def apply(b, choice):
    """choice: {'experimental': True, 'families': [family hash as 8 hex digits]}. -> (new bytes, log): one log line per
    family with a record changed, listing each record, and one per family with spawn points freed. Refusals: see the module docstring."""
    fams = _choice(choice)
    if not fams:
        return b, []
    s = fl.Save(b)
    before = s.text(SEC)
    es, names, expires, var, cat, eng = _table(before)
    change = [i for i, n in enumerate(names) if n in fams and expires[i] == NEVER]
    o, e, toks, spawns = _spawns(before)
    held = {h: _held(h, names, set(spawns)) for h in fams}
    gone = {x for v in held.values() for x in v}
    if not change and not gone:
        return b, []
    t = before
    if gone:                                        # the list comes after FamilyCooldowns or before it: es is found again
        keep = [x for x, v in zip(toks, spawns) if v not in gone]
        (s0, e0), _ = fl.typed_values(t, o)
        t = fl.splice(t, s0, e0, b','.join(keep))
        es = _table(t)[0]
    for i in change:
        t = fl.typed_set(t, es, i, b'%d' % NEVER, b'0')
    # read back: the parsed section is the old one with exactly those ExpireTimes at 0 and those spawn points out, every
    # other byte where it was
    d0, d1 = json.loads(before), json.loads(t)
    if gone:
        old = d0[fl.CODE][fl.key(SEC)][K_SPAWNS]
        old['$data'] = [v for v in old['$data'] if v & M64 not in gone]
    arr = d0[fl.CODE][fl.key(SEC)][K_FC][K_EXPIRE]['$data']
    for i in change:
        arr[i] = 0
    _, names2, expires2, var2, cat2, eng2 = _table(t)
    if d0 != d1 or (names2, var2, cat2, eng2) != (names, var, cat, eng) or any(expires2[i] for i in change):
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    heistprep._others_unchanged(b, out, SEC, t)
    log = []
    for h in fams:
        rows = [i for i in change if names[i] == h]
        if rows:
            log.append({'what': 'encounters', 'label': 'Street encounter reset: %s (experimental)' % FAMILIES[h][1],
                        'family': fl.hexid(h), 'from': len(rows), 'to': 0, 'experimental': True,
                        'records': [{'index': i, 'variation': var[i], 'category': cat[i], 'from': NEVER, 'to': 0} for i in rows]})
        if held[h]:
            log.append({'what': 'encounters', 'label': 'Street encounter spawn points freed: %s (experimental)' % FAMILIES[h][1],
                        'family': fl.hexid(h), 'from': len(held[h]), 'to': 0, 'experimental': True,
                        'spawns': ['%016x' % x for x in held[h]]})
    return out, log
