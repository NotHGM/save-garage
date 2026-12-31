# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A character as one code (Save Garage 1.71.0, EXPERIMENTAL; ghost066238, 1kvellz and horizon.7 on Discord, 31 Dec 2026:
"is it possible to turn my character into a code with all the body sliders, face and tattoos already there, so I don't
have to redo anything for another save"). Outfits, bodies and cars had codes; a look with its hair, sliders and tattoos
had to be picked again part by part in every save.

WHAT A CODE HOLDS. Not the look records' kits: the picks that make them, so a code goes into another save by the same
writes as the picks themselves (charlooks.apply, tattoos.apply) and nothing new is written. read(b, who) works them out:
  preset, parts   the look the records hold (charlooks.now), the character's own one too, and the parts of it that are
                  there; a hairstyle or hair colour that isn't the look's goes in as a custom hash of that part
  flags           the boxes: own skin kept, tattoos, make-up, skin marks, scars or hand marks left out (what the look
                  brings and the records don't hold)
  sliders         the kit of every body slider that is set. Going in, every slider is written: these, and the others back
                  to 0, whatever the other save's character or the look itself had (as a pasted body code does)
  custom          every other piece Custom hash knows the part of: hair, colour, beard, brows, make-up, tattoos of
                  other characters, nails
  tattoos         the tattoos of the character's own parlours (tattoos.py)
  added           a look the player added (charlooksadd): its kits, so the code works where it wasn't added yet
Clothes are no part of it: outfits have their own code. A kit we know but can't write is listed ('left'); the few every own look has aren't.

THE CODE. 'SGCHAR1-' and base64url of a CRC32 (4 bytes) and the zlib stream of the JSON. The text is untrusted: decode()
caps its length and the unpacked size, checks the CRC, and lets every part through the checks a pick from the page goes
through (charlooks._choice, charlookshash.entries, tattoos.OFFER). Refused (FeatureError): code_bad, code_cut (the CRC or
the stream), code_newer (a look this version doesn't know), char_mixed (read: a character whose look can't be told)."""
import base64
import json
import re
import zlib

import charlooks as L
import charlooksadd
import charlookshash as AH
import featurelib as fl
import firstload
import npckitkinds
import tattoos

PREFIX = 'SGCHAR1-'
MAX_CODE = 12000
MAX_JSON = 40000
CODE = re.compile(r'SGCHAR1\s*-\s*([A-Za-z0-9_\-\s]+)', re.I)
FLAGS = ('ownSkin', 'omitTattoos', 'omitMakeup', 'omitMarks', 'omitScars', 'omitMandyDecals')
# the parts a leftover kit can be, the ones a character has one of first
PARTS = ('hair', 'haircolour', 'beard', 'brows', 'skin', 'overlay', 'tattoo')
HEX8 = re.compile(r'[0-9a-f]{8}')
BASE_LOOK = tattoos.BASE_RECORD
TOES = '70dae552'                                          # Lucia's own bare toenails, in every record of hers


def _records(b, who):
    t = fl.Save(firstload.strip(b)[0]).text(L.LOOKS)
    recs = [(s, kits) for s, _, kits in L.records(t, who) if kits]
    if not recs:
        raise fl.FeatureError('no_look')
    return t, recs


def _part_of(who, kit):
    """The part a kit is as Custom hash writes it, or None."""
    for part in (*PARTS, *AH.NA.PARTS):
        if part in AH.WHO_PARTS[who] and AH.verdict(who, part, kit)[0] == 'ok':
            return part
    return None


def _flags(who, p, have):
    """The boxes of a look: what it brings, less what the records hold."""
    out = {}
    kits = {k for g in L.GROUPS for k, _ in p.get(g) or []}
    own = L.C.OWN[who]
    gone = lambda ks: bool(ks) and not (set(ks) & have)                       # noqa: E731
    if p.get('whole'):
        return out
    if L.own_skin_strips(p) and gone({k for k in kits if L.ROLES.get(k) in L.SKIN_ROLES and k not in own}):
        out['ownSkin'] = True
    if gone({k for k in kits if L.ROLES.get(k) == 'tattoo' or k in L.LOOK_TATTOOS}):
        out['omitTattoos'] = True
    if gone(L.look_makeup(p)):
        out['omitMakeup'] = True
    marks = L.skin_marks(p)
    if marks and gone(marks) != L.marks_out(p):
        out['omitMarks'] = gone(marks)
    if p.get('body') and gone(kits & L.SCAR_DECALS):
        out['omitScars'] = True
    return out


def read(b, who):
    """The picks that make the character `who` of a save (WHAT A CODE HOLDS): {'who', 'look': a charlooks pick, 'sliders': [kit],
    'tattoos': [item], 'added': an entry or None, 'name', 'left': [kit]}. Read only."""
    if who not in L.WHO:
        raise fl.FeatureError('bad_request')
    t, recs = _records(b, who)
    pid = L.now(who, [(s, None, k) for s, k in recs])
    if pid == 'mixed' or pid is None:
        heads = [k for k, _ in recs[0][1] if L.is_head(who, k)]
        if not heads:
            raise fl.FeatureError('char_mixed')
        pid = 'own' if heads[0] in L.C.OWN[who] else None
    p = L._preset(who, pid) if pid else None
    if p is None:
        raise fl.FeatureError('char_mixed')
    kits = dict(dict(recs).get(BASE_LOOK) or recs[0][1])      # the base look has every tattoo (tattoos.py)
    have = {k for _, ks in recs for k, _ in ks}
    parts = [g for g in L.GROUPS if p.get(g) and any(k in have for k, _ in p[g] if pid == 'own' or k not in L.C.OWN[who])] or ['face']
    style = next((k for k in kits if L.is_style_kit(who, k)), None)
    if 'hair' in parts and style and style not in {k for k, _ in p['hair']} and pid != 'own' and not p.get('whole'):
        parts.remove('hair')                                # another hairstyle: it goes in on its own below
    look = {'preset': pid, 'parts': parts, **_flags(who, p, have)}
    its = {k for g in L.GROUPS for k, _ in p.get(g) or []} | {k for k, _ in p.get('worn') or []}
    shop = {h for h, x in (tattoos.read(b)['characters'].get(who) or {}).get('have', {}).items() if x['worn']}
    custom, left, once = [], [], set()
    for kit, state in kits.items():
        if kit in its or kit in L.C.OWN[who] or kit == TOES or kit in L.SLIDER_KITS or kit in shop or L.SHAPE_LAYER.get(kit):
            continue
        part = _part_of(who, kit)
        if part is None:
            if AH.verdict(who, 'piece', kit)[0] != 'ok' and (AH.known(who, kit) or npckitkinds.kind(kit) in ('tattoo', 'skin', 'mark')):
                left.append(kit)
            continue
        if part not in AH.ADD_PARTS and part in once or len(custom) >= AH.MAX:
            left.append(kit)
            continue
        once.add(part)
        custom.append({'part': part, 'hash': kit, **({'state': state} if state != L.BASE and state in AH.states_of(kit) else {})})
    if custom:
        look['custom'] = custom
    added = None
    if p.get('imported'):
        added = {'name': p.get('name') or '', 'model': p.get('model') or '', 'look': None,
                 'items': [list(x) for g in L.GROUPS for x in p[g]] + [list(x) for x in p.get('npcOutfit') or []]}
    return {'who': who, 'look': look, 'sliders': sorted(k for k in kits if k in L.SLIDER_KITS), 'tattoos': sorted(shop), 'added': added, 'name': p.get('name') or pid, 'left': left}


def encode(got):
    """The code of what read() gives."""
    doc = {'w': got['who'][0], 'l': got['look'], **({'s': ''.join(got['sliders'])} if got['sliders'] else {}), **({'t': ''.join(got['tattoos'])} if got['tattoos'] else {}), **({'a': got['added']} if got['added'] else {})}
    raw = json.dumps(doc, separators=(',', ':'), sort_keys=True).encode()
    z = zlib.compress(raw, 9)
    return PREFIX + base64.urlsafe_b64encode((zlib.crc32(raw) & 0xffffffff).to_bytes(4, 'big') + z).decode().rstrip('=')


def _unpack(text):
    m = CODE.search(text) if isinstance(text, str) and len(text) <= MAX_CODE else None
    if not m:
        raise fl.FeatureError('code_bad')
    s = re.sub(r'\s+', '', m[1])
    try:
        x = base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
        d = zlib.decompressobj()
        raw = d.decompress(x[4:], MAX_JSON)
        if not d.eof or zlib.crc32(raw) & 0xffffffff != int.from_bytes(x[:4], 'big'):
            raise ValueError
        doc = json.loads(raw)
    except (ValueError, zlib.error, RecursionError):
        raise fl.FeatureError('code_cut') from None
    return doc


def _ids(x):
    if not isinstance(x, str) or len(x) % 8 or len(x) > 8 * 400 or (x and not re.fullmatch('[0-9a-f]+', x)):
        raise fl.FeatureError('code_bad')
    return [x[i:i + 8] for i in range(0, len(x), 8)]


def decode(text, customs=None):
    """A code as read() gave it, every part checked. customs: {(who, id): look} the player added (session_scope); a look
    the code brings itself is built from its kits and given back as 'preset' for the caller to keep."""
    doc = _unpack(text)
    who = {'l': 'lucia', 'j': 'jason'}.get(doc.get('w')) if isinstance(doc, dict) else None
    look = doc.get('l') if who else None
    if not isinstance(look, dict) or set(doc) - {'w', 'l', 's', 't', 'a'} or set(look) - {'preset', 'parts', 'custom', *FLAGS} or not isinstance(look.get('preset'), str):
        raise fl.FeatureError('code_bad')
    customs, built = dict(customs or {}), None
    if doc.get('a') is not None:
        a = doc['a']
        if not isinstance(a, dict) or not isinstance(a.get('items'), list) or len(a['items']) > charlooksadd.MAX_ITEMS or \
                not all(isinstance(x, list) and len(x) == 2 and all(isinstance(v, str) and HEX8.fullmatch(v) for v in x) for x in a['items']):
            raise fl.FeatureError('code_bad')
        built, _ = charlooksadd.build_entry(who, {'name': str(a.get('name') or '')[:charlooksadd.MAX_NAME], 'look': None, 'items': a['items'],
                                                  'model': charlooksadd._model(a.get('model')) or ''})
        look = {**look, 'preset': built['id']}
        customs[(who, built['id'])] = built
    inks, slid = _ids(doc.get('t', '')), _ids(doc.get('s', ''))
    if any(k not in L.SLIDER_KITS for k in slid) or len({L.SLIDER_KITS[k] for k in slid}) != len(slid):
        raise fl.FeatureError('code_bad')
    look = {**look, 'shape': {**{x['id']: '' for x in L.SLIDERS}, **{L.SLIDER_KITS[k]: k for k in slid}}}
    if any((tattoos.OFFER.get(int(h, 16)) or {}).get('who') != who for h in inks):
        raise fl.FeatureError('code_newer')
    with L.session_scope(customs):
        p = L._preset(who, look['preset'])
        if p is None:
            raise fl.FeatureError('code_newer')
        try:
            L._choice(who, {k: v for k, v in look.items() if k != 'custom'})
            if 'custom' in look:
                AH.entries(who, look['custom'])
        except (fl.FeatureError, TypeError, KeyError, AttributeError):
            raise fl.FeatureError('code_bad') from None
    return {'who': who, 'look': look, 'sliders': len(slid), 'tattoos': inks, 'preset': built, 'name': p.get('name') or look['preset']}
