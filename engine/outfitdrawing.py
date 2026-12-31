# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Drawing data for the clothes in saved outfits (1.70.0; GitHub #822 telos77-afk, #439, #636; on Discord villevallu, ohb2503,
5godlink, sekcmf, spookypulses and more: "the Chrome Hearts jeans load for one outfit, the rest get the default shorts").

A garment the shops don't sell (another character's, or one of the game without a name) is drawn from an entry of the wardrobe's drawing data (charlooks.py, the render
cache). Save Garage wrote entries for the outfit the character has on and kept earlier ones when it could (1.69.0). A piece
the Outfit editor put into a saved outfit had none, and another character's look or a second outfit pushed the first one's
entries past the 23 the game keeps (charlooks.py, THE GAME KEEPS 23 ENTRIES). telos77-afk found that loading an old save with
the outfit on, twice, before the main one makes it show: the game has the entries in its memory then.

So, as the last step of an edit that touches outfits or looks: each such garment that is worn or in a saved outfit and has no
entry inside the 23 gets one, where an entry is empty. The clothes worn come first, then the outfits the edit changes, then
the other saved outfits in their order, as long as there is room. When the empty places run out, the entry of a garment that
no outfit of the character holds any more makes room, when it is byte for byte one Save Garage writes, and then that of a
mark of Vicki's look that players' working saves do without (charlooks.FIT_SPARE, 1.71.0). Nothing else is
overwritten and no other byte of the save changes.

CLOTHES BEFORE JEWELLERY (the owner, 28 Dec 2026: "save npc fits in game so you don't have to make 12 saves per outfit"). An
outfit of a character of the story is about nine garments, of which four or five need an entry, and one or two of those are
glasses, a watch, rings or a chain (small()). An outfit without its rings still looks like the outfit, one without its trousers
doesn't. So the small pieces of outfits that aren't worn come after every garment, and the entry Save Garage wrote for one
makes room for a garment when nothing else is left. What is worn right now keeps everything.

LUCIA'S CLOTHES IN JASON'S PLACES (1.71.0; dari.anis and more on Discord: "NPC swap consumes most of the drawing-data slots",
Vicki alone takes 20 of the 23). The game draws a garment of Lucia's when its entry is only in Jason's list: the owner wore
the Bravo Security uniform on the PC version that way (31 Dec 2026, six entries in his list, none in hers). His has 9 to
23 empty places in the game's own saves. So what finds no place in hers goes there (share()), as long as firstload.SPARE
places of his stay empty; Jason's own clothes come first. The other way round isn't known, so his clothes stay in his list.
Every edit takes hers out of his list first (firstload.strip) and share() puts them back at its end.

THE GAME'S OWN OUTFITS. A record under another name than the plain "Outfit" is one the game made (Dirt Bike, a heist's
gear). Their pieces have no entry in any of the 206 saves on hand (0 of 71 for the most common) and the game draws them, so
they get none here and leave the room to the player's, unless the edit changes that very outfit. A piece in there that had
an entry before the edit gets it back when the edit's look took it out.

Not tested on a console."""
import functools
import json
import re

import charlooks as L
import charlookshash as H
import featurelib as fl
import items
import makeuppieces
import npcpiecedata
import outfits as O

K_LABEL = '$0xce95106e'                                         # the name of an outfit, in its record
NAME = {'lucia': 'Lucia', 'jason': 'Jason'}


@functools.lru_cache(maxsize=None)
def garment(k):
    """Whether the game needs an entry for this piece and Save Garage has one: a piece of clothing the shops don't sell."""
    return k in L.CUSTOM_CACHE and int(k, 16) not in items.ITEMS \
        and (k in npcpiecedata.PIECES or (H.where_of(k) or {}).get('part') == 'piece')


# glasses, watch, bracelet, necklace, earrings (charlookshash.SLOTS), and the families of models without such a slot
SMALL_SLOTS = {'671df70d', '01add2ee', '0c065c44', 'a94cdcc3', '5f8d7725'}
SMALL_MODELS = ('rings', 'ear', 'specs', 'shades', 'watch', 'bracelet', 'necklace', 'headphones', 'piercing', 'anklets', 'bodychains',
                'bodypiercings', 'teethaccs', 'pins', 'tagname', 'badge', 'fingernails', 'toenails')


@functools.lru_cache(maxsize=None)
def small(k):
    """Whether this piece is jewellery, glasses or a watch (CLOTHES BEFORE JEWELLERY)."""
    return (H.where_of(k) or {}).get('slot') in SMALL_SLOTS or npcpiecedata.PIECES.get(k, ('',))[0].startswith(SMALL_MODELS)


_MODEL = re.compile(rb'"\$0xe7cb9e1b":\{"\$0x41acf8eb":\{"\$data":"0x([0-9a-f]{16})"')


@functools.lru_cache(maxsize=None)
def model(k):
    """The first resource of the kit's entry: the garment's model, which its colours and textures share."""
    m = _MODEL.search(L.CUSTOM_CACHE.get(k, b''))
    return m and m.group(1)


def _drawn(t, who):
    """The kits with an entry inside the 23."""
    st = L.worn_state(t, who)
    return {L._kitid(e) for e in st['cache'][1][:L.CACHE_N]} if st['cache'] else set()


def _own(t, who, picked=()):
    """{kit: entry}: what the save itself holds for garments of this kind where it isn't Save Garage's entry (A GARMENT IN
    ANOTHER COLOUR) and for an eye colour (eyecolour.py EYEBALL), without those the edit picks by hash. The first entry of a kit counts."""
    st, seen = L.worn_state(t, who), {}
    for e in st['cache'][1] if st['cache'] else ():
        seen.setdefault(L._kitid(e), e)
    return {k: e for k, e in seen.items() if (garment(k) or k in L.EYE_COLOUR_KITS) and e != L.CUSTOM_CACHE[k] and k not in picked}


def _ours(k, e):
    """Whether Save Garage wrote this entry: the garment's own, or the one with a colour picked in the app (garmentcolour.py)."""
    if e == L.CUSTOM_CACHE[k]:
        return True
    import garmentcolour
    return garmentcolour.ours(k, e)


def _outfits(t, who, first=(), had=()):
    """(the pieces that need drawing data, in the order they get it; every piece an outfit of the character holds). Of the
    outfits the edit doesn't change, one piece of each model comes before the others of that model: players on Discord
    wear one garment in several textures across their outfits and lose it for a garment of another model."""
    st = L.worn_state(t, who)
    worn = [k for k, _ in (st['kits'][1] or [])] if st['kits'] else []
    want = [int(x, 16) for x in first if L.HEX.match(str(x))]
    front, kept, rest, games, held = [], [], [], set(), set(worn)
    for r in json.loads(bytes(t[slice(*L._entry(t, who)[L.K_SAVED])])):
        slot = int(r['$key'], 16)
        if slot not in L.OUTFIT_SLOTS:
            continue
        kits, label = [x[L.K_KIT]['$data'][2:].lower() for x in r[L.K_KITS]], int(r[K_LABEL]['$data'], 16)
        held |= set(kits)
        if slot in want:
            front.append((want.index(slot), kits))
        elif label == O.OUTFIT_LABEL:
            rest += kits
        else:                                       # THE GAME'S OWN OUTFITS
            games |= set(kits)
            kept += [k for k in kits if k in had]
    mine = [k for _, ks in sorted(front) for k in ks]
    mine = [k for k in worn if k not in games or k in mine + kept + rest] + mine
    seen, again = {model(k) for k in mine if garment(k)}, []
    for k in dict.fromkeys(kept + rest):
        if not garment(k) or (model(k) and model(k) in seen):
            again.append(k)
        else:
            seen.add(model(k))
            mine.append(k)
    order = list(dict.fromkeys(mine + again))
    return [k for k in order if k in worn or not small(k)] + [k for k in order if k not in worn and small(k)], held


def _plan(t, who, first=(), had=(), own=None):
    """((start, end), new entries, pieces placed, pieces without room) or None when every piece has its entry. own: the
    save's own entries of garments (_own), which go in place of Save Garage's."""
    own = own or {}
    st = L.worn_state(t, who)
    if st['cache'] is None or len(st['cache'][1]) < L.CACHE_N:
        return None
    span, entries = st['cache']
    ids = [L._kitid(e) for e in entries]
    mine, held = _outfits(t, who, first, had)
    worn = {k for k, _ in (st['kits'][1] or [])} if st['kits'] else set()
    need = [k for k in mine if garment(k) and k not in ids[:L.CACHE_N]]
    recolour = [i for i, k in enumerate(ids) if k in own and entries[i] == L.CUSTOM_CACHE[k]]
    if not need and not recolour:
        return None
    end = L.CACHE_A
    while end and entries[end - 1] == L.EMPTY_ENTRY:
        end -= 1                                             # the first zone's empty places after the last entry there
    room = [i for i in range(L.CACHE_A, L.CACHE_A + L.CACHE_B) if entries[i] == L.EMPTY_ENTRY] + list(range(end, L.CACHE_A))
    room += [i for i in range(end) if garment(ids[i]) and ids[i] not in held and _ours(ids[i], entries[i])]
    spare = [i for i in range(L.CACHE_A + L.CACHE_B - 1, -1, -1) if ids[i] in L.FIT_SPARE and entries[i] == L.ALL_CACHE.get(ids[i])]
    room += sorted(spare, key=lambda i: makeuppieces.KIND.get(ids[i]) in L.MAKEUP_KINDS)      # the marks of the body before her make-up
    big = sum(k in worn or not small(k) for k in need)        # these come first in need; a small piece's entry makes room
    if big > len(room):                                       # for them (the last outfit's first), and is reported as left out
        give = [i for i in [*range(end), *range(L.CACHE_A, L.CACHE_A + L.CACHE_B)] if garment(ids[i]) and small(ids[i]) and i not in room and ids[i] not in worn
                and entries[i] == L.CUSTOM_CACHE[ids[i]]]
        give = sorted(give, key=lambda i: -mine.index(ids[i]) if ids[i] in mine else -len(mine))[:big - len(room)]
        room += give
        need += [ids[i] for i in give]
    got = list(entries)
    for i in recolour:
        got[i] = own[ids[i]]
    for i, k in zip(room, need):
        got[i] = own.get(k, L.CUSTOM_CACHE[k])
    return span, got, need[:len(room)], need[len(room):]


def apply(b, who=L.WHO, before=None, picked=None):
    """who: the characters, or {character: the saved-outfit slots the edit changes}; before: the save before the edit;
    picked: {character: the hashes the edit picks}.
    The save with the entries in, and the log. A save it can't read or change safely is given back as it is."""
    log = []
    for w in who:
        try:
            s = fl.Save(b)
            t = s.text(L.LOOKS)
            was = fl.Save(before).text(L.LOOKS) if before else None
            had = _drawn(was, w) if before else ()
            own = _own(was, w, (picked or {}).get(w, ())) if before else {}
            plan = _plan(t, w, who[w] if isinstance(who, dict) else (), had, own)
        except (fl.FeatureError, KeyError, ValueError, IndexError, TypeError, StopIteration):
            continue
        if plan is None:
            continue
        span, got, placed, left = plan
        if got != L.worn_state(t, w)['cache'][1]:
            t2 = bytes(t[:span[0]]) + b'[' + b','.join(got) + b']' + bytes(t[span[1]:])
            want, now = json.loads(bytes(t)), json.loads(t2)
            e = next(x for x in want[fl.CODE][fl.key(L.LOOKS)][L.K_OUTFITS] if x.get('$key') == '0x%08x' % L.P.OUTFIT_KEY[w])
            e[L.K_CACHE] = [json.loads(x) for x in got]
            if want != now:
                raise fl.FeatureError('verify_failed', '%s, outfit drawing data' % w)
            s.set_text(L.LOOKS, t2)
            b = s.build()
        if not placed and not left:                      # only the save's own colours put back: nothing to report
            continue
        log.append({'what': 'outfits', 'step': 'drawn', 'character': w, 'from': '', 'to': len(placed), 'pieces': placed,
                    'label': 'Drawing data for clothes in saved outfits (%s)' % NAME[w], 'noRoom': left, 'experimental': True})
    return b, log


def shared(t):
    """{kit: entry}: Lucia's garments whose drawing data is only in Jason's list (LUCIA'S CLOTHES IN JASON'S PLACES)."""
    import firstload
    try:
        st = L.worn_state(t, 'jason')
        if not st['cache'] or len(st['cache'][1]) < L.CACHE_N:
            return {}
        es = {L._kitid(e): bytes(e) for e in st['cache'][1][:L.CACHE_N]}
        es = {k: e for k, e in es.items() if garment(k) and _ours(k, e)}
        if not es:
            return {}
        his, hers, drawn = firstload._held(t, 'jason'), firstload._held(t, 'lucia'), _drawn(t, 'lucia')
    except (fl.FeatureError, KeyError, ValueError, IndexError, TypeError, StopIteration):
        return {}
    return {k: e for k, e in es.items() if k in hers and k not in his and k not in drawn}


def share(b, log, kept=None, before=None, colours=None):
    """The last step but one of an edit: the garments of Lucia's that found no place in her list (log: apply's) into the
    empty places of Jason's. kept: those firstload.strip took out of it; an edit that leaves her clothes alone only puts
    these back. before: the save before the edit, for a colour of its own; colours: {kit: preset or None} the edit picks
    (garmentcolour.py). -> (bytes, log), with the pieces that got a place taken out of the log's 'noRoom'."""
    import firstload
    kept = kept or {}
    note = next((x for x in log if x.get('step') == 'drawn' and x.get('character') == 'lucia'), None)
    t = firstload._text(b) if note and note['noRoom'] or kept else None
    es = firstload._lists(t) if t else None
    if not es:
        return b, log
    drawn = {L._kitid(e) for e in es['lucia'][:L.CACHE_N]}
    want = list(note['noRoom']) if note else []
    if not want:                                             # her clothes weren't touched, or all of them fit
        held = _outfits(t, 'lucia')[1]
        want = [k for k in kept if k in held and k not in drawn]
    was = firstload._text(before) if before else None
    own = {**(_own(was, 'lucia') if was else {}), **kept}
    if colours:
        import garmentcolour
        own.update({k: L.CUSTOM_CACHE[k] if p is None else garmentcolour.coloured(k, p) for k, p in colours.items() if k in want})
    there = {L._kitid(e) for e in es['jason'][:L.CACHE_N]}   # his own garment too: one entry does for both
    todo, got = [k for k in want if k not in there], list(es['jason'])
    n = firstload.put(got, [own.get(k, L.CUSTOM_CACHE[k]) for k in todo])
    lost, placed = todo[n:], [k for k in want if k not in todo[n:]]
    b = firstload.write(b, t, firstload._put(t, 'jason', got))
    log = list(log)
    new = [k for k in placed if k not in kept]
    if note:
        log[log.index(note)] = {**note, 'to': note['to'] + len(new), 'pieces': note['pieces'] + new, 'noRoom': lost, 'shared': placed}
    elif lost:                                               # Jason's own look or clothes needed the places
        log.append({'what': 'outfits', 'step': 'drawn', 'character': 'lucia', 'from': '', 'to': 0, 'pieces': [], 'shared': placed,
                    'label': 'Drawing data for clothes in saved outfits (%s)' % NAME['lucia'], 'noRoom': lost, 'experimental': True})
    for i, x in enumerate(log):
        if x.get('step') == 'colour' and x.get('character') == 'lucia' and set(x['noRoom']) & set(placed):
            done = [k for k in x['noRoom'] if k in placed]
            log[i] = {**x, 'to': x['to'] + len(done), 'pieces': x['pieces'] + done, 'noRoom': [k for k in x['noRoom'] if k not in placed]}
    return b, log


def room(b, before, edit, looks=None):
    """For the Outfit editor before anything is saved: {character: {'left': [[piece, its slot (charlookshash.SLOTS)
    or None, whether it is small()]]}}: the pieces without room for their drawing data, of the characters the edit changes, in
    the save as the edit leaves it. looks: the Character looks picked in the same edit (1.71.0: Vicki takes most of the
    places, and until then nothing said so before the save was written)."""
    import firstload
    b, had = firstload.strip(b)                              # 1.71.0: lent places are free places
    before, had0 = firstload.strip(before)
    if isinstance(looks, dict) and looks:
        try:
            b = L.apply(b, looks)[0]
        except (fl.FeatureError, KeyError, ValueError, IndexError, TypeError, AttributeError, StopIteration):
            pass                                             # Save edits says what is wrong with the look
    who = {w: list(edit[w]['slots']) for w in ('lucia', 'jason') if isinstance(edit.get(w), dict) and edit[w].get('slots')}
    if not who:
        return {}
    b, log = apply(b, who, before)
    log = share(b, log, had.get('shared') or had0.get('shared'), before)[1]
    return {w: {'left': [[k, (H.where_of(k) or {}).get('slot'), small(k)] for x in log if x['character'] == w for k in x['noRoom']]} for w in who}


def missing(b):
    """For an opened save (the page's Outfit editor): {character: {'add': [...], 'left': [...]}} with, as in room(), the
    pieces of the outfits this save has without their drawing data: those with room for it, which an edit of any outfit or
    the 'outfitDraw' edit (savedit.py) puts in, and those without. A save another editor wrote is the usual case. A
    character with nothing missing isn't in it."""
    import firstload
    b, had = firstload.strip(b)
    out, t, kept = {}, fl.Save(b).text(L.LOOKS), had.get('shared', {})
    for w in ('lucia', 'jason'):
        try:
            plan = _plan(t, w, own=_own(t, w))
        except (fl.FeatureError, KeyError, ValueError, IndexError, TypeError, StopIteration):
            continue
        if not plan:
            continue
        add, left = plan[2], plan[3]
        if w == 'lucia' and left:                            # what fits into Jason's places (share)
            st = L.worn_state(t, 'jason')
            there = {L._kitid(e) for e in st['cache'][1][:L.CACHE_N]} if st['cache'] else set()
            add, left = ([k for k in ks if k not in there] for ks in (add, left))      # his own garment: one entry does
            empty = sum(L._kitid(e) == '00000000' for e in st['cache'][1][:L.CACHE_N]) if st['cache'] else 0
            n = max(0, empty - firstload.SPARE)
            add, left = add + left[:n], left[n:]
        add, left = ([k for k in ks if w != 'lucia' or k not in kept] for ks in (add, left))
        if add or left:
            out[w] = {n: [[k, (H.where_of(k) or {}).get('slot'), small(k)] for k in ks] for n, ks in (('add', add), ('left', left))}
    return out
