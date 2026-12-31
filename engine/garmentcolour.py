# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Other colours and patterns for clothes (1.71.0, EXPERIMENTAL; players on Discord and the owner: "get stuff like this added").

WHAT IT WRITES
  A garment the shops don't sell is drawn from its entry of the wardrobe's drawing data (outfitdrawing.py). The game keeps
  one model with one set of textures and gives it its colour, or its pattern, with the entry's material preset ($0xe13ebaf8):
  hundreds of its own garments differ in nothing else. This writes another of the game's presets (garmentcolourdata.py)
  into the entry, with the three tints off (255), as 5,767 of the game's own entries with a preset have them, so that the
  colour is the preset's own. None puts the game's entry for that garment back.

WHICH CLOTHES
  takes(): the garment has an entry of ours (outfitdrawing.garment) and the game itself gives a preset to at least one
  garment made of exactly the same resources. 14,354 garments. A shop's clothes have no entry in a save, so there is
  nowhere to write a colour, and the garments of the other models are painted: their texture is the colour.

  An entry belongs to a garment and not to an outfit: every outfit of that character with this garment shows the colour.

ORDER  savedit.py runs it right after outfitdrawing.py, which gives the garments of the edit their entries. A garment
  without an entry inside the 23 the game keeps is left out and named in the log ('noRoom'); one that no outfit holds too.
  outfitdrawing._own keeps the colour through later edits.

EDIT SHAPE (savedit 'garmentColour'): {'experimental': True, 'lucia': {kit: preset | None}, 'jason': {...}}.
Refused: experimental_off, bad_request, no_colour (a garment that can't take one), looks_layout, verify_failed.
Not tested on a console by us; players recoloured garments this way and saw them in the game."""
import base64
import functools
import json
import re

import charlooks as L
import featurelib as fl
import garmentcolourdata as data
import outfitdrawing as D

FEATURE = 'garmentColour'
WHO = ('lucia', 'jason')
MOST = 80                                                      # garments of one character in one edit
_PRESET = re.compile(rb'("\$0xe13ebaf8":\{"\$data":"0x)([0-9a-f]{8})(")')
_TINTS = re.compile(rb'"\$0xc4d75d79":\d+,"\$0xf4fb3dec":\d+,"\$0xab5d2a85":\d+,')
_RES = re.compile(rb'"\$0xe7cb9e1b":(\{.*?"\$0xb70a22c1":\[[^\]]*\]\})')
_OFF = b'"$0xc4d75d79":255,"$0xf4fb3dec":255,"$0xab5d2a85":255,'
NONE = '00000000'


def preset_of(entry):
    """The preset of an entry, or None when it isn't written the game's way."""
    m = _PRESET.findall(entry)
    return m[0][1].decode() if len(m) == 1 else None


def work_out():
    """The garments that can take another colour, from the entries themselves (WHICH CLOTHES). Seconds of work, so
    garmentcolourdata.KITS keeps the answer; the test compares the two."""
    groups = {}
    for k, e in L.CUSTOM_CACHE.items():
        if D.garment(k) and preset_of(e) is not None and len(_TINTS.findall(e)) == 1:
            g = groups.setdefault(tuple(_RES.findall(e)), [False, []])
            g[0] = g[0] or preset_of(e) != NONE
            g[1].append(k)
    return frozenset(k for res, (yes, ks) in groups.items() if yes and res for k in ks)


@functools.lru_cache(maxsize=None)
def _takers():
    b = base64.b64decode(data.KITS)
    return frozenset(b[i:i + 4].hex() for i in range(0, len(b), 4))


def takes(kit):
    """Whether this garment can get another colour or pattern."""
    return kit in _takers()


def kits():
    """Every garment that can, as one string of 8 letters each (the page's list)."""
    return ''.join(sorted(_takers()))


def coloured(kit, preset):
    """The garment's entry with a preset; None: as the game has it."""
    e = L.CUSTOM_CACHE[kit]
    if preset is None:
        return e
    e, n = _PRESET.subn(lambda m: m.group(1) + preset.encode() + m.group(3), e)
    e, m = _TINTS.subn(lambda _m: _OFF, e)
    if (n, m) != (1, 1):
        raise fl.FeatureError('looks_layout', 'cache')
    return e


def ours(kit, entry):
    """Whether this very entry is one Save Garage writes for a colour (outfitdrawing.py may take its place then)."""
    p = preset_of(entry)
    return p in data.PRESETS and takes(kit) and entry == coloured(kit, p)


def read(b):
    """{character: {kit: preset}}: the garments whose entry in the save holds another preset than the game gives them."""
    t, out = fl.Save(b).text(L.LOOKS), {}
    for w in WHO:
        st, got = L.worn_state(t, w), {}
        for e in st['cache'][1][:L.CACHE_N] if st['cache'] else ():
            k = L._kitid(e)
            if k in got or not takes(k):
                continue
            p = preset_of(e)
            if p and p != preset_of(L.CUSTOM_CACHE[k]):
                got[k] = p
        for k, e in D.shared(t).items() if w == 'lucia' else ():      # her clothes in Jason's places
            if takes(k) and preset_of(e) != preset_of(L.CUSTOM_CACHE[k]):
                got[k] = preset_of(e)
        out[w] = got
    return out


def _norm(edit):
    if not isinstance(edit, dict):
        raise fl.FeatureError('bad_request')
    if edit.get('experimental') is not True:
        raise fl.FeatureError('experimental_off')
    if set(edit) - {'experimental', *WHO} or not any(edit.get(w) for w in WHO):
        raise fl.FeatureError('bad_request')
    out = {}
    for w in WHO:
        c = edit.get(w)
        if c is None:
            continue
        if not isinstance(c, dict) or len(c) > MOST:
            raise fl.FeatureError('bad_request', w)
        for k, p in c.items():
            if not (isinstance(k, str) and L.HEX.match(k)) or not (p is None or isinstance(p, str) and p in data.PRESETS):
                raise fl.FeatureError('bad_request', w)
            if not takes(k):
                raise fl.FeatureError('no_colour', k)
        if c:
            out[w] = dict(c)
    return out


def _plan(t, who, want):
    """((start, end), entries as they are, entries with the colours, garments without an entry the game keeps)"""
    st = L.worn_state(t, who)
    if not st['cache']:
        raise fl.FeatureError('looks_layout', who)
    span, old = st['cache']
    ids = [L._kitid(e) for e in old]
    new = [coloured(k, want[k]) if k in want else e for k, e in zip(ids, old)]
    return span, old, new, [k for k in want if k not in ids[:L.CACHE_N]]


def apply(b, edit):
    """-> (bytes, log). The same edit twice does nothing the second time."""
    log = []
    for w, want in _norm(edit).items():
        s = fl.Save(b)
        try:
            t = bytes(s.text(L.LOOKS))
            span, old, new, left = _plan(t, w, want)
        except (KeyError, ValueError, IndexError, TypeError, StopIteration) as e:
            raise fl.FeatureError('looks_layout', w) from e
        if new != old:
            t2 = t[:span[0]] + b'[' + b','.join(new) + b']' + t[span[1]:]
            exp, got = json.loads(t), json.loads(t2)
            e = next(x for x in exp[fl.CODE][fl.key(L.LOOKS)][L.K_OUTFITS] if x.get('$key') == '0x%08x' % L.P.OUTFIT_KEY[w])
            e[L.K_CACHE] = [json.loads(x) for x in new]
            if exp != got:
                raise fl.FeatureError('verify_failed', w)
            s.set_text(L.LOOKS, t2)
            b = s.build()
            if _plan(bytes(fl.Save(b).text(L.LOOKS)), w, want)[1] != new:
                raise fl.FeatureError('verify_failed', w)
        elif not left:
            continue
        held = D._outfits(t, w)[1]
        done = [k for k in want if k not in left]
        log.append({'what': 'outfits', 'feature': FEATURE, 'step': 'colour', 'character': w, 'experimental': True, 'from': '',
                    'to': len(done), 'pieces': done, 'noRoom': [k for k in left if k in held],
                    'notWorn': [k for k in left if k not in held],
                    'label': 'Colours and patterns of clothes (%s)' % D.NAME[w]})
    return b, log
