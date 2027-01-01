# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A new look shows on the first load (1.71.0).

WHY. The game draws another character's head, hair, hands and most special clothes only from their drawing data (the
render cache 0xcabbe057 of a character's outfits, entries 0 to 22: charlooks.py CACHE_N). A look just written was
invisible on the first load and there on the second: the game shows a piece only when its entry was loaded before the
person wearing it is drawn. Every player had to load an edited save twice after each start of the game.

WHAT SHOWED THE WAY OUT (the owner, on the PC version, 30 December 2026). Five women nobody had loaded in that session, each
with 9 or 10 entries that were new, written five ways:
  Lori    as before ......................................... invisible on the first load, there on the second
  Viper   Lucia's drawing data in front of her outfits ...... the same
  Ali     her new entries in Jason's list as well ........... there on the first load
  Cassie  the same, and Lucia before Jason in the section ... there on the first load
  Jada    her entries in a save loaded before ............... there on the first load
So Lucia's entries go into Jason's list too, into places that are empty. The game's own saves leave
Jason 9 to 23 of them and Lucia 0 to 22 (median 19 and 16, 414 saves), and in none of them do the two lists share an entry, so
an entry of one character that the other one has nowhere in his looks is always one of ours: lent() finds them, and
every edit takes them out first (strip) and puts them back at its end (lend), so they never use up a place somebody needs.

JASON'S LOOKS STILL NEED THE SECOND LOAD (the owner, 31 December 2026). Three men with all or half of their entries in Lucia's
list as well (Kodak in a save that starts as Jason, Raymond in one that starts as Lucia, in the places Lucia's worked in
Jason's list, and Big Mike with Lucia first in the section) were invisible on the first load and right on the second. So
nothing of his is lent any more; what an earlier 1.71.0 lent is taken out.

When there isn't room for all of hers, the head, eyes, hair, hands and feet go first, then what covers the body, then
brows, glasses, badges and the like; what is left out needs the second load, as before (Vicki with Raymond as Jason: his own
look fills his list, and she was invisible once). The owner's PC test of 1 January 2027: Kat in a police uniform lacked
only the shirt on the first load, the one entry there was no room for, while her earpiece and sunglasses had a place.

A GARMENT ONLY JASON'S LIST HAS (the same test: Lucia in the Bravo Security uniform, its six entries in his list and none in
hers, had all of it on): outfitdrawing.py shared() and share() keep her clothes there when her own list is full. strip()
takes those out too, share() puts them in again before lend() uses the places that are left."""
import json

import charlooks as L
import featurelib as fl

ORDER = ('head', 'eyes', 'hair', 'hands', 'feet', 'haircolour', 'clothes', 'brows', 'lashes', 'complexion', None)
# what covers the body, before brows and the small things: Top, Shirt, Jacket, Sweater, Trousers, Shoes, Bra, Swimsuit
CLOTHES = {'025dd593', 'f3c4b861', '022bd537', '106d71ba', '7b3af719', '85fc2386', '3edc3c10', '2d09b655'}
SPARE = 3                                       # places left empty in the list that lends, for what the game adds itself
OTHER = {'lucia': 'jason', 'jason': 'lucia'}


def _lists(t):
    """{who: [entry bytes]} of the two render caches, or None when a save has none or one of another shape."""
    out = {}
    try:
        for who in L.WHO:
            st = L.worn_state(t, who)
            if not st['cache'] or len(st['cache'][1]) < L.CACHE_N:
                return None
            out[who] = st['cache'][1]
            for e in out[who]:
                L._kitid(e)
    except (fl.FeatureError, KeyError, ValueError, IndexError):
        return None
    return out


def _held(t, who):
    """The kits the character has anywhere: in the look records and in the outfits, the worn one among them."""
    held = {k for _, _, kits in L.records(t, who) for k, _ in kits or []}
    a, z = L._entry(t, who)[L.K_SAVED]
    return held | {m.group(1).decode() for m in L.KIT.finditer(t, a, z)}


def lent(t):
    """{who: [kit]}: the entries in a character's list that are there for the other one."""
    es = _lists(t)
    if not es:
        return {}
    ids = {w: [L._kitid(e) for e in es[w][:L.CACHE_N]] for w in es}
    both = set(ids['lucia']) & set(ids['jason']) - {'00000000'}
    if not both:
        return {}
    held = {w: _held(t, w) for w in es}
    out = {who: [k for k in ids[who] if k in both and k not in held[who] and k in held[OTHER[who]]] for who in es}
    return {w: k for w, k in out.items() if k}


def _put(t, who, es):
    a, z = L.worn_state(t, who)['cache'][0]
    return t[:a] + b'[' + b','.join(es) + b']' + t[z:]


def _write(b, t):
    s = fl.Save(b)
    s.set_text(L.LOOKS, t)
    out = s.build()
    if bytes(fl.Save(out).text(L.LOOKS)) != t:
        raise fl.FeatureError('verify_failed')
    return out


def _text(b):
    try:
        return bytes(fl.Save(b).text(L.LOOKS))
    except Exception:                                       # not a story save, or one without the section
        return None


def strip(b):
    """(bytes without the lent and the shared entries, {who: [kit]} of the lent ones that were taken out, with 'shared':
    {kit: entry} when there are some). The bytes themselves when there are none."""
    import outfitdrawing
    t = _text(b)
    out = lent(t) if t else {}
    kept = outfitdrawing.shared(t) if t else {}
    if not out and not kept:
        return b, {}
    gone = {**out, 'jason': [*out.get('jason', ()), *kept]}
    if kept:
        out['shared'] = kept
    for who, kits in gone.items():
        es = L.worn_state(t, who)['cache'][1]
        t = _put(t, who, [L.EMPTY_ENTRY if i < L.CACHE_N and L._kitid(e) in kits else e for i, e in enumerate(es)])
    return _write(b, t), out


def _want(t, who, es):
    """The entries of a character's 23 that need lending, the ones a player misses first in front: of what he has in his
    looks or outfits (a save can hold entries of things long gone) and the game doesn't draw without one (his own)."""
    held = _held(t, who) - set(L.C.OWN[who])
    out = [e for e in es[:L.CACHE_N] if L._kitid(e) in held]
    rank, where = {r: i for i, r in enumerate(ORDER)}, L.AH().where_of

    def at(e):
        k = L._kitid(e)
        r = L.ROLES.get(k)
        if r is None and (where(k) or {}).get('slot') in CLOTHES:
            r = 'clothes'
        return rank.get(r, len(ORDER))
    return sorted(out, key=at)


def lend(before, b, had):
    """b with the drawing data of a look this edit changed in the other character's list too. before: the save the edit
    began with, without its lent entries; had: what strip() took out of it. An edit that gives nobody a new entry leaves
    the save as it is, but for the lent ones it had."""
    t = _text(b)
    t0 = _text(before)
    es, es0 = _lists(t) if t else None, _lists(t0) if t0 else None
    if not es or not es0:
        return b
    new = t
    for who in ('lucia',):                                  # JASON'S LOOKS STILL NEED THE SECOND LOAD
        o = OTHER[who]
        was = {L._kitid(e) for e in es0[who][:L.CACHE_N]}
        want = _want(t, who, es[who])
        if any(L._kitid(e) not in was for e in want):           # the new ones first, with those of an earlier edit
            want.sort(key=lambda e: L._kitid(e) in was and L._kitid(e) not in had.get(o, ()))
        else:
            want = [e for e in want if L._kitid(e) in had.get(o, ())]
        got = list(es[o])
        there = {L._kitid(e) for e in got}
        put(got, [e for e in want if L._kitid(e) not in there])
        if got != es[o]:
            new = _put(new, o, got)
    return write(b, t, new)


def same(b, new, had):
    """Whether new, which has no lent entries, holds the same drawing data as b apart from those (had): its places aside."""
    x, y = _lists(_text(b)), _lists(_text(new))
    left = {w: sorted(e for e in x[w] if L._kitid(e) not in ('00000000', *had.get(w, ()))) for w in x}
    return left == {w: sorted(e for e in y[w] if L._kitid(e) != '00000000') for w in y}


def put(got, es):
    """The entries es into the empty places of the list got, as many as fit beside SPARE; how many went in."""
    free = [i for i in range(L.CACHE_N) if L._kitid(got[i]) == '00000000']
    for n, e in enumerate(es):
        if len(free) <= SPARE:
            return n
        zone = L.ROLES.get(L._kitid(e)) in L.ZONE_ROLES           # head, eyes, hair, hands, feet, lashes: from entry 12
        at = next((i for i in free if (L.CACHE_A <= i < L.CACHE_A + L.CACHE_B) == zone), free[0])
        got[at] = bytes(e)
        free.remove(at)
    return len(es)


def write(b, t, new):
    """b with the Looks section new in place of t: nothing but the two lists may differ."""
    if new == t:
        return b
    x, y = json.loads(t), json.loads(new)
    for j in (x, y):
        for c in j[fl.CODE][fl.key(L.LOOKS)][L.K_OUTFITS]:
            c.pop(L.K_CACHE, None)
    if x != y:
        raise fl.FeatureError('verify_failed')
    return _write(b, new)
