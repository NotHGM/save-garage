# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Found hats and glasses (1.71.0, experimental, not tested in the game yet; asked for by red.john666, jusknowyarole and
haroldyuhhh on Discord: another character's glasses and caps in the wardrobe, without an outfit for them).

A hat or a pair of glasses picked up in the world goes into the game's wardrobe under Found Headwear or Found Eyewear, ten
of each for each character, until it is saved there or lost. The save keeps them in one list of rows (section e20d2759):

    {"$0x3e226822": whose row, "$0x91e5dfe8": which list, "$0x063fa3f2": the garment, or 0 for an empty place}

Lucia is 3221225474 and Jason 3221225475. Which list is a signed number, and so is the garment. The menu reads the rows of
LISTS, leaves out the empty places, and a new find takes the first empty one. A character who never found anything has no
rows for it; the game puts the list's ten in together the first time, and so does this. The other lists of the same rows
(what was worn last) stay as they are.

What may go in: the hats and glasses of this app's own garment lists that belong to the character, by the category the
game's own check looks at (HATS, GLASSES). That is what the 56 saves with such rows hold, other characters' clothes
included. What is in a list already may stay, known here or not.

EDIT (savedit 'foundWear'): {'experimental': True, 'lucia': {'hats': [hash, ...], 'glasses': [...]}, 'jason': {...}}, each
list as it shall be afterwards. Refused with nothing written: experimental_off, bad_request (more than ten too),
not_offered (the garment is named), layout_changed, verify_failed.
"""
import json
import re

import featurelib as fl

FEATURE = 'foundwear'
SEC = 0xe20d2759
WHO = {'lucia': 3221225474, 'jason': 3221225475}
LISTS = {'hats': 0x7f201a24, 'glasses': 0x8a5f032a - (1 << 32)}
PLACES = 10
HATS = {'9925c067'}
GLASSES = {'d49a5421', 'aa762282', '7a4cdfc3'}
PATH = ('$0x24d043f2', '$0xe20d2759', '$0x45a134ec', '$0x49c1a68a')
ROW = re.compile(rb'\{"\$0x3e226822":(\d+),"\$0x91e5dfe8":(-?\d+),"\$0x063fa3f2":(-?\d+)\}')
HEX8 = re.compile(r'[0-9a-f]{8}')
_cat = None


def catalogue():
    """{who: {'hats': [[hash, name], ...], 'glasses': [...]}}, by name."""
    global _cat
    if _cat is None:
        import charlooks
        import garmentnames
        import garments
        import npcweardata
        where = charlooks.AH().where_of
        names = {}
        for g in garments.build()['garments']:
            for who in g.get('who') or []:
                names[who, g['id']] = g.get('readable') or g.get('label') or ''
        for k, e in npcweardata.WEAR_PIECES.items():
            name = e.get('label') or ''
            names.setdefault((e['who'], k), name if '(worn by ' in name else garmentnames.label(k) or name)
        out = {who: {part: [] for part in LISTS} for who in WHO}
        for (who, k), name in names.items():
            cat = (where(k) or {}).get('category')
            part = 'hats' if cat in HATS else 'glasses' if cat in GLASSES else None
            if who in out and part:
                out[who][part].append([k, name])
        for parts in out.values():
            for rows in parts.values():
                rows.sort(key=lambda r: (r[1].lower(), r[0]))
        _cat = out
    return _cat


def _rows(t):
    """(span of the array, [[owner, list, garment as written, start, end], ...]), or a FeatureError."""
    a, z = fl.walk(t, *PATH)
    if t[a] != ord('['):
        raise fl.FeatureError('layout_changed')
    out = []
    for s, e in fl.elements(t, a):
        m = ROW.fullmatch(t, s, e)
        if not m:
            raise fl.FeatureError('layout_changed')
        out.append([int(m[1]), int(m[2]), int(m[3]), s, e])
    return (a, z), out


def _group(rows, who, part):
    """The places of one list: their indices, which stand together, or [] when the character has none."""
    at = [i for i, r in enumerate(rows) if r[0] == WHO[who] and r[1] == LISTS[part]]
    if at and (len(at) != PLACES or at[-1] - at[0] != PLACES - 1):
        raise fl.FeatureError('layout_changed')
    return at


def _held(rows, at):
    return [fl.hexid(rows[i][2]) for i in at if rows[i][2]]


def read(b):
    """{'places': 10, 'characters': {who: {'hats': [hash, ...], 'glasses': [...]}}, 'names': {hash: name}} (the names of
    what is in there, where there is one); raises when a save keeps them another way."""
    import garmentnames
    rows = _rows(fl.Save(b).text(SEC))[1]
    chars = {who: {part: _held(rows, _group(rows, who, part)) for part in LISTS} for who in WHO}
    names = {k: garmentnames.label(k) for c in chars.values() for kits in c.values() for k in kits}
    return {'places': PLACES, 'characters': chars, 'names': {k: n for k, n in names.items() if n}}


def _norm(edit):
    if not isinstance(edit, dict):
        raise fl.FeatureError('bad_request')
    if edit.get('experimental') is not True:
        raise fl.FeatureError('experimental_off')
    if set(edit) - {'experimental', *WHO}:
        raise fl.FeatureError('bad_request')
    want = {}
    for who in WHO:
        c = edit.get(who)
        if c is None:
            continue
        if not isinstance(c, dict) or set(c) - set(LISTS):
            raise fl.FeatureError('bad_request', who)
        for part, kits in c.items():
            if not isinstance(kits, list) or any(not isinstance(k, str) or not HEX8.fullmatch(k) or not int(k, 16) for k in kits) \
                    or len(set(kits)) != len(kits) or len(kits) > PLACES:
                raise fl.FeatureError('bad_request', who)
            want[who, part] = kits
    if not want:
        raise fl.FeatureError('bad_request')
    return want


def _new_at(rows, who):
    """Where a list the character hasn't got goes in: behind the character's last row; Lucia's first ones before
    everybody's, Jason's behind."""
    own = [i for i, r in enumerate(rows) if r[0] == WHO[who]]
    return own[-1] + 1 if own else 0 if who == 'lucia' else len(rows)


def apply(b, edit):
    """-> (bytes, log)."""
    want = _norm(edit)
    s = fl.Save(b)
    t = s.text(SEC)
    (a, z), rows = _rows(t)
    new, done = [r[:3] for r in rows], []
    for (who, part), kits in want.items():
        at = _group(new, who, part)
        had = _held(new, at)
        if set(kits) == set(had):
            continue
        known = {k for k, _ in catalogue()[who][part]}
        for k in kits:
            if k not in known and k not in had:
                raise fl.FeatureError('not_offered', k)
        put = [int(k, 16) for k in kits] + [0] * (PLACES - len(kits))
        group = [[WHO[who], LISTS[part], v - (1 << 32) if v >> 31 else v] for v in put]
        if at:
            new[at[0]:at[-1] + 1] = group
        else:
            i = _new_at(new, who)
            new[i:i] = group
        done.append((who, part, had, kits))
    if not done:
        return b, []
    text = b','.join(b'{"$0x3e226822":%d,"$0x91e5dfe8":%d,"$0x063fa3f2":%d}' % tuple(r) for r in new)
    s.set_text(SEC, fl.splice(t, a, z, b'[' + text + b']'))
    out = s.build()
    # the read-back: the lists hold what was asked for, every other row and every other section is as it was
    after = fl.Save(out)
    at = after.index(SEC)
    if len(after.secs) != len(s.secs) or any(x != y for i, (x, y) in enumerate(zip(fl.Save(b).secs, after.secs)) if i != at):
        raise fl.FeatureError('verify_failed')
    json.loads(after.secs[at])
    got = _rows(after.secs[at])[1]
    touched = {(WHO[w], LISTS[p]) for w, p, *_ in done}
    if [r[:3] for r in got if (r[0], r[1]) not in touched] != [r[:3] for r in rows if (r[0], r[1]) not in touched] \
            or any(_held(got, _group(got, w, p)) != kits for w, p, _, kits in done):
        raise fl.FeatureError('verify_failed')
    return out, [{'what': FEATURE, 'feature': FEATURE, 'step': FEATURE, 'character': who, 'part': part, 'experimental': True,
                  'from': len(had), 'to': len(kits),
                  'label': '%s (%s): %d in the wardrobe. Experimental, not tested in the game yet; keep a backup.'
                           % ('Found hats' if part == 'hats' else 'Found glasses', who.capitalize(), len(kits))}
                 for who, part, had, kits in done]
