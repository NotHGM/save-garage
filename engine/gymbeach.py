# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The outfits a character wears at the gym and at the beach: which clothes they are, and one of the character's own saved
outfits put there instead (Save Garage feature module, the Wardrobe's Saved outfits, 1.71.0). EXPERIMENTAL: built from
what the game's saves hold, not tested on a console yet.

THE REPORT (Discord, 28 and 29 Dec 2026: menezesphc, drunkbynoon, konigtomi)
  With Jason's house restored, the wardrobe in the game no longer lets a player change the Workout Wear and the Swimwear.

WHERE THEY ARE (PlayerAppearance section 9653b39d, PlayerSavedOutfits; the records are described in outfits.py)
  Two of the 20 slots a character that aren't the player's own: 41e5e6b6 holds the workout wear and 44a72b72 the swimwear.
  In 98 distinct decrypted saves both hold garments for both characters, no name (WardrobeName 0) and flag 0. They differ
  from save to save the way a player changes them (another swimsuit, the glasses left out, earbuds or a watch added), and
  no other section holds the garments of the two together, so this is where the game keeps the choice. The slots with the
  scuba gear (1d58649e, 687cb981) hold a swimwear piece too; they are left as they are.

WHAT IT WRITES (choice {'experimental': True, 'lucia': {'gym': '<slot>', 'beach': '<slot>'}, 'jason': {...}})
  The garments and states of the saved outfit in <slot> (one of the character's outfit slots, as it is before the other
  outfit changes of the same edit) go into the gym or beach slot. Its name stays 0 and its flag as it was; the saved outfit
  stays too, and every other section is byte for byte as before.
REFUSED (FeatureError, nothing written): bad_request, experimental_off, outfits_layout, not_offered (the outfit slot holds no
clothes, or the character wears the gym or beach outfit right now), verify_failed.
"""
import json

import featurelib as fl
import outfits

FEATURE = 'gymBeach'
SEC = outfits.SEC
PLACES = {'gym': 0x41e5e6b6, 'beach': 0x44a72b72}
WORDS = {'gym': 'Gym outfit', 'beach': 'Beach outfit'}
WHO = tuple(who for who, _, _ in outfits.guns.CHARACTERS)


def _can_copy(slot, rec):
    """Whether an outfit slot holds clothes to copy: garments under a name (outfits.py UNKNOWN SLOTS are left alone)."""
    label, _, kits = outfits._what(rec)
    return bool(kits) and bool(label)


def read(b):
    """GET /api/items' 'gymBeach': {'characters': {who: {'gym' and 'beach': {'kits': [{'id', 'state'}], 'worn'}, 'from': the outfit
    slots that hold clothes, [{'slot', 'number', 'name', 'kits'}]}}}, or 'problem' when the outfits can't be read."""
    out = {'feature': FEATURE, 'risk': 'experimental', 'characters': {}}
    try:
        t = fl.Save(b).text(SEC)
        spans, worn = outfits._layout(t), outfits._worn(t)
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {**out, 'problem': 'outfits_layout'}
    for who in WHO:
        c = {}
        for place, slot in PLACES.items():
            _, _, kits = outfits._what(t[slice(*spans[who][slot])])
            c[place] = {'kits': [{'id': g, 'state': st} for g, st in kits], 'worn': worn.get(who) == slot}
        c['from'] = []
        for slot, rec in outfits._slots(t, spans[who]).items():
            if _can_copy(slot, rec):
                label, _, kits = outfits._what(rec)
                c['from'].append({'slot': '%08x' % slot, 'number': outfits.OUTFIT_ORDER.index(slot) + 1,
                                  'name': outfits.label_name(label), 'kits': [{'id': g, 'state': st} for g, st in kits]})
        out['characters'][who] = c
    return out


def _choice(choice):
    """-> [(who, place, source slot int)] in a fixed order."""
    if not isinstance(choice, dict) or set(choice) - {'experimental', *WHO}:
        raise fl.FeatureError('bad_request')
    own, picks = {'%08x' % s: s for s in outfits.OUTFIT_ORDER}, []
    for who in WHO:
        c = choice.get(who) or {}
        if not isinstance(c, dict) or set(c) - set(PLACES):
            raise fl.FeatureError('bad_request')
        for place in PLACES:
            v = c.get(place)
            if v is None:
                continue
            if not isinstance(v, str) or v not in own:
                raise fl.FeatureError('bad_request')
            picks.append((who, place, own[v]))
    if picks and choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'the gym and beach outfits are experimental')
    return picks


def apply(b, choice):
    """-> (new bytes, log): a log line per outfit changed. A place that holds the same clothes already changes nothing."""
    picks = _choice(choice)
    if not picks:
        return b, []
    s = fl.Save(b)
    before = s.text(SEC)
    spans, worn = outfits._layout(before), outfits._worn(before)
    writes, log = [], []
    for who, place, src in picks:
        slot = PLACES[place]
        rec, old = (before[slice(*spans[who][x])] for x in (src, slot))
        if not _can_copy(src, rec) or worn.get(who) == slot:
            raise fl.FeatureError('not_offered')
        kits, (label, flag, had) = outfits._what(rec)[2], outfits._what(old)
        new = outfits.record_text(slot, [(int(g, 16), int(st, 16)) for g, st in kits], label, flag)
        if new == old:
            continue
        writes.append((who, slot, new))
        log.append({'what': 'gym_beach', 'character': who, 'place': place, 'slot': '%08x' % slot, 'source': '%08x' % src,
                    'label': '%s changed (%s, experimental)' % (WORDS[place], who.capitalize()),
                    'from': len(had), 'to': len(kits), 'experimental': True})
    if not writes:
        return b, []
    t, want = before, json.loads(before)
    for who, slot, new in sorted(writes, key=lambda w: -spans[w[0]][w[1]][0]):
        t = fl.splice(t, *spans[who][slot], new)
        entry = next(e for e in want[fl.CODE][fl.key(SEC)][outfits.K_PLAYERS] if e['$key'] == '0x%08x' % dict(outfits.ENTRIES)[who])
        entry[outfits.K_OUTFITS][outfits.SLOTS.index(slot)] = json.loads(new)
    outfits._layout(t)
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    s0, s2 = fl.Save(b), fl.Save(out)
    n = s0.index(SEC)
    if [e[0] for e in s0.ents] != [e[0] for e in s2.ents] or len(s0.secs) != len(s2.secs) \
            or any(y != (t if i == n else x) for i, (x, y) in enumerate(zip(s0.secs, s2.secs))):
        raise fl.FeatureError('verify_failed')
    return out, log
