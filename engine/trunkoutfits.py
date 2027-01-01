# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The five outfits a character keeps in the car trunk: how many of the five places are taken and by what, and a
cleanup that empties them (Save Garage feature module, the Wardrobe's Saved outfits, 1.70.0; GitHub #645, jaymoneyz23).
EXPERIMENTAL: one player did it by hand (VODKA save, loaded in the game); not tested on a PS5.

THE REPORT (GitHub #645)
  Lucia's wardrobe said 5/5 outfits in the trunk, but only three could be seen. With those three taken out it still said
  2/5, with nothing to take out. He compared saves from before and after single changes in the game, found the five
  places, set the last two to 0 by hand, and the wardrobe said ADD TO TRUNK (0/5) with his six saved outfits all there.

WHERE THEY ARE (section e20d2759, ScriptSaveBlock)
  A list 49c1a68a of {character 3e226822, category 91e5dfe8, reference 063fa3f2}. The category TRUNK (0x857a36bb) has five
  records for a character, in every one of the 98 distinct decrypted saves here that has it for that character; the other
  categories (3, 3, 3, 10 and 10 records) aren't outfits in a trunk and are not touched. The characters are c0000002
  (Lucia) and c0000003 (Jason): only that way round do the references fit the outfits each has saved (22 of 22 for the
  first one).
  A reference is 0 for a free place, or the item hash of an outfit row in the wardrobe:
    * character_player_outfit_saved_001 to _010, an outfit the player saved;
    * one of the game's own outfits (Workout Wear, a mission's clothes, ...). New saves start with one of those.
  WHICH SAVED OUTFIT IS WHICH (SAVED): the ten listed slots of PlayerSavedOutfits in the order the game fills them. It
  shows in the number the game gives each "Outfit" a player saves (d690d968): 0 in e251a9c6, 1 in fd375f91, ... 9 in
  6d89bedc; in the saves here that is the most frequent number of each slot (100 of 119 records, the others renumbered
  after an outfit was removed). And 001, 002 and 003 are only ever in a trunk while exactly those slots are in use (52
  of 52).

WHAT IT WRITES (choice {'experimental': True, 'clear': ['lucia', 'jason']})
  The five references of each character named go to 0. No record is added or removed, and the saved outfits, the clothes
  and every other section stay byte for byte as they were.
ONE PLACE AT A TIME ('set': {'lucia': {'2': '<8 hex>' | ''}}, places 0 to 4; not together with 'clear' for a character)
  '' frees the place, as the game leaves one (a free place between two taken ones is in saves the game wrote). A
  reference puts an outfit there. It has to be one of: a saved outfit whose slot holds clothes; a whole outfit the
  character has as a wardrobe row (WHOLE: Workout Wear, Nightwear, Underwear, Swimwear, Bathrobe; read()'s 'ready'); one
  that is in the character's trunk now; or one named in 'seen', which the page sends for the game's own outfits it saw
  in that character's trunk in another save. An outfit is never in two places (none of 94 trunks has one twice).
  Only the trunk names the other outfits of the game (bought in a shop, given by the story): no other section of a save
  holds their ids, so which of them a character has can't be read, and the game's text has no name for them either.
REFUSED (FeatureError, nothing written): bad_request, experimental_off, not_offered, layout_changed, verify_failed.
"""
import json
import re

import featurelib as fl
import itemnames
import outfits

FEATURE = 'trunkOutfits'
SEC = 0xe20d2759
SCRIPT, INNER, K_LIST = '$0x24d043f2', '$0x45a134ec', '$0x49c1a68a'
K_WHO, K_CAT, K_REF = '$0x3e226822', '$0x91e5dfe8', '$0x063fa3f2'
TRUNK = 0x857a36bb
PLACES = 5
WHO = {'lucia': 0xc0000002, 'jason': 0xc0000003}
# character_player_outfit_saved_NNN -> the slot of PlayerSavedOutfits it stands for (WHICH SAVED OUTFIT IS WHICH)
SAVED = {fl.joaat('character_player_outfit_saved_%03d' % n): slot for n, slot in enumerate(
    (0xe251a9c6, 0xfd375f91, 0xfefd631d, 0x9c0b9d3b, 0x9dc7a0b3, 0xb8a05664, 0xca6379ea, 0x880274e1, 0x563e915a, 0x6d89bedc), 1)}

# the game's own whole outfits that are a wardrobe row (list 4, the swimsuit slot), by their internal name
WHOLE_SLOT = 0x2d09b655
WHOLE = (fl.joaat('character_player_outfit_workout'), 0x65750fb3, fl.joaat('character_player_outfit_sleepwear_01'),
         fl.joaat('character_player_outfit_swimwear'), 0xe3c07ceb)


def _spans(t):
    """{who: [(reference start, end, value)]} of the trunk's records in the section text t, five or none a character.
    Raises layout_changed for anything else."""
    out = {who: [] for who in WHO}
    lst, _ = fl.walk(t, SCRIPT, fl.key(SEC), INNER, K_LIST)
    for es, _ in fl.elements(t, lst):
        m = {k: (vs, ve) for k, vs, ve in fl.members(t, es)}
        if set(m) != {K_WHO, K_CAT, K_REF}:
            raise fl.FeatureError('layout_changed')
        try:
            owner, cat, ref = (int(t[slice(*m[k])]) & fl.M32 for k in (K_WHO, K_CAT, K_REF))
        except ValueError:
            raise fl.FeatureError('layout_changed')
        if cat != TRUNK:
            continue
        who = next((w for w, h in WHO.items() if h == owner), None)
        if who is None:
            raise fl.FeatureError('layout_changed')
        out[who].append((*m[K_REF], ref))
    if any(len(v) not in (0, PLACES) for v in out.values()):
        raise fl.FeatureError('layout_changed')
    return out


def _records(s):
    """{who: {slot: record text}} of the saved outfits, or {} when they can't be read (then no slot is named)."""
    try:
        t = s.text(outfits.SEC)
        return {who: outfits._slots(t, spans) for who, spans in outfits._layout(t).items()}
    except (fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {}


def _place(ref, recs):
    """One trunk place for the page: 'free'; 'saved' with the outfit slot's number and label; 'empty', a saved outfit
    whose slot holds no clothes (nothing to see in the game, but it takes a place); or 'game', one of the game's own outfits, with its name when it has one."""
    if not ref:
        return {'kind': 'free'}
    p = {'ref': fl.hexid(ref)}
    if ref not in SAVED:
        return {**p, 'kind': 'game', 'name': itemnames.ITEM_LABELS.get(ref)}
    slot = SAVED[ref]
    p.update(kind='saved', slot=fl.hexid(slot), number=outfits.OUTFIT_ORDER.index(slot) + 1, name=None)
    rec = recs.get(slot)
    if rec is not None:
        label, _, kits = outfits._what(rec)
        if not kits:
            p['kind'] = 'empty'
        else:
            p['name'] = outfits.label_name(label) if label else None
    return p


def _ready(s):
    """{who: [reference]} of the WHOLE outfits each character has as a wardrobe row; none when the inventory can't be read."""
    import guns
    out = {w: [] for w in WHO}
    try:
        _, invs = guns._inventories(s.text(guns.SEC))
        for who, _, nth in guns.CHARACTERS:
            have = {r['item'] for r in guns._view(invs[nth], who)['rows'] if r['list'] == 4 and r['slot'] == WHOLE_SLOT}
            out[who] = [h for h in WHOLE if h in have]
    except (fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        pass
    return out


def read(b):
    """The trunk's five places a character (GET /api/items' 'trunkOutfits'): {'characters': {who: {'places': [...],
    'used': how many are taken, 'empty': how many of those point at an empty outfit slot, 'canClear'}}}. 'places' is [] and
    'canClear' False while the save has no trunk records for the character yet."""
    s = fl.Save(b)
    try:
        spans = _spans(s.text(SEC))
    except (fl.money.SaveError, ValueError, KeyError, IndexError):
        return {'feature': FEATURE, 'characters': {}, 'problem': 'layout_changed', 'risk': 'experimental'}
    recs, chars, ready = _records(s), {}, _ready(s)
    for who, rows in spans.items():
        places = [_place(ref, recs.get(who, {})) for _, _, ref in rows]
        used = sum(1 for p in places if p['kind'] != 'free')
        chars[who] = {'places': places, 'used': used, 'empty': sum(1 for p in places if p['kind'] == 'empty'),
                      'canClear': used > 0,
                      'saved': [p for p in (_place(h, recs.get(who, {})) for h in SAVED) if p['kind'] == 'saved' and SAVED[int(p['ref'], 16)] in recs.get(who, {})],
                      'ready': [{'ref': fl.hexid(h), 'name': itemnames.ITEM_LABELS.get(h)} for h in ready[who]]}
    return {'feature': FEATURE, 'characters': chars, 'risk': 'experimental'}


def _choice(choice):
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'clear', 'set', 'seen'}:
        raise fl.FeatureError('bad_request')
    clear = choice.get('clear') or []
    if not isinstance(clear, list) or not all(isinstance(w, str) and w in WHO for w in clear):
        raise fl.FeatureError('bad_request')
    if clear and choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'emptying the trunk is experimental')
    put, seen = choice.get('set') or {}, choice.get('seen') or []
    if not isinstance(put, dict) or not isinstance(seen, list) or set(put) - set(WHO) or set(put) & set(clear):
        raise fl.FeatureError('bad_request')
    want = {}
    for who, places in put.items():
        if not isinstance(places, dict) or set(places) - {str(i) for i in range(PLACES)}:
            raise fl.FeatureError('bad_request')
        want[who] = {int(i): _ref(x) for i, x in places.items()}
    if any(want.values()) and choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'changing the trunk is experimental')
    return [w for w in WHO if w in clear], want, {_ref(x) for x in seen} - {0}


def _ref(x):
    """'' (a free place) or 8 hex digits -> the number."""
    if not isinstance(x, str) or (x and not re.fullmatch('[0-9a-f]{8}', x)):
        raise fl.FeatureError('bad_request')
    return int(x or '0', 16)


def _check(s, who, now, new, seen):
    """The five references a character gets: each new one is an outfit it can have (ONE PLACE AT A TIME), none twice."""
    recs, ready = _records(s).get(who, {}), set(_ready(s)[who])
    for ref in new:
        if ref and ref not in now and not (_place(ref, recs)['kind'] == 'saved' and recs.get(SAVED[ref]) is not None if ref in SAVED else ref in ready or ref in seen):
            raise fl.FeatureError('not_offered')
    taken = [r for r in new if r]
    if len(set(taken)) != len(taken):
        raise fl.FeatureError('bad_request', 'an outfit is in two places')


def apply(b, choice):
    """-> (new bytes, log): a log line per character whose trunk changes. What is asked for already changes nothing."""
    clear, put, seen = _choice(choice)
    if not clear and not any(put.values()):
        return b, []
    s = fl.Save(b)
    before = s.text(SEC)
    spans = _spans(before)
    plan = {}                                                    # who -> (the references now, the new ones)
    for w in WHO:
        now = [r[2] for r in spans[w]]
        if w in clear:
            plan[w] = (now, [0] * len(now))
        elif put.get(w):
            if not now:
                raise fl.FeatureError('layout_changed')          # no trunk records for the character yet
            new = [put[w].get(i, r) for i, r in enumerate(now)]
            _check(s, w, now, new, seen)
            plan[w] = (now, new)
    todo = [(w, *spans[w][i][:2], new[i]) for w, (now, new) in plan.items() for i in range(len(now)) if now[i] != new[i]]
    if not todo:
        return b, []
    signed = lambda h: h - (1 << 32) if h >> 31 else h            # as the game writes the references
    t = before
    for _, vs, ve, ref in sorted(todo, key=lambda r: -r[1]):
        t = fl.splice(t, vs, ve, b'%d' % signed(ref))
    want, at = json.loads(before), dict.fromkeys(WHO, 0)
    for e in want[SCRIPT][fl.key(SEC)][INNER][K_LIST]:
        w = next((w for w, h in WHO.items() if h == e[K_WHO] & fl.M32), None)
        if e[K_CAT] & fl.M32 == TRUNK:
            if w in plan and plan[w][0][at[w]] != plan[w][1][at[w]]:
                e[K_REF] = signed(plan[w][1][at[w]])
            at[w] += 1
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    s0, s2 = fl.Save(b), fl.Save(out)
    n = s0.index(SEC)
    if [e[0] for e in s0.ents] != [e[0] for e in s2.ents] or len(s0.secs) != len(s2.secs) \
            or any(y != (t if i == n else x) for i, (x, y) in enumerate(zip(s0.secs, s2.secs))):
        raise fl.FeatureError('verify_failed')
    log = []
    for w, (now, new) in plan.items():
        if now == new:
            continue
        full, left = sum(1 for r in now if r), sum(1 for r in new if r)
        if w in clear:
            log.append({'what': 'trunk_outfits', 'who': w, 'label': 'Outfits in %s’s car trunk taken out (experimental)' % w.capitalize(),
                        'from': full, 'to': 0, 'experimental': True})
        else:
            log.append({'what': 'trunk_outfits', 'who': w, 'label': 'Outfits in %s’s car trunk changed (experimental)' % w.capitalize(),
                        'from': full, 'to': left, 'places': [i for i in range(len(now)) if now[i] != new[i]], 'experimental': True})
    return out, log
