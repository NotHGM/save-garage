# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Buffalo Skull Chain was lost before Yasmani bought it ('yasmaniChain'), shown by storyfixes.py in the Completion
tab. Experimental: tried on one PS5.

WHAT IT IS FOR (GitHub #910, Saintrickyy; ids mapped by StackTheFennec)
  Yasmani wants three pieces of jewelry in Chapter 4. If the chain is gone before it is sold to him, his job stays open
  for good and Raul never calls Lucia, so the story stops.

WHERE IT LIVES
  ScriptAmbientObjective (86572177, laid out as moseslist.py says): SALE is 'sell the chain', LIST is Yasmani's list. The
  ring and the necklace have their own sales. Discovery (940e954d, see moseslost.py) lists LIST as a place on offer.
  ContentTags (8496351d) gets TAG once the list is finished. The chain itself is the item CHAIN in a pocket.

WHAT THE SAVES SHOW (29 Dec 2026, 119 different saves read)
  * All 96 saves with the list finished: LIST is Flags 1089 / State 3, SALE is State 3, both are off the active list, LIST
    isn't in DiscoveryOrder and TAG is there with both values 0. StateFlags of LIST is 448 (83 saves) or 384 (13).
  * One save made between the theft and the sale: SALE and LIST are Flags 1024 / State 2 and on the active list, TAG is
    missing, and Jason carries CHAIN. No other save carries it, except one that was given every item.
  * Saintrickyy's stuck save (described in the report, not seen by us): the same, with SALE at Flags 0.

WHAT IT WRITES (the edit from the report, after which Raul called)
  SALE and LIST become Flags 1089 / State 3 and leave the active list, LIST gets StateFlags 448 and leaves Discovered and
  DiscoveryOrder, and TAG is added. No money, item or mission changes.

WHEN IT IS OFFERED
  Both are open and active, the ring and the necklace are sold, TAG is missing and nobody carries the chain. While
  somebody does ('held') it can still be sold.
"""
import json

import featurelib as fl
import items
import moseslist as ML
import moseslost as M

KEY = 'yasmaniChain'
NAME = 'Yasmani’s Buffalo Skull Chain is lost (Chapter 4)'
SALE, LIST = 0x65a2b791, 0xced3fece
SOLD = (0xd0cc1095, 0x190fe06e)                    # the ring's and the necklace's sale
TAG, CHAIN = 0x9bdfcf6a, 0xc1b6e209
DONE = (1089, 3)                                   # Flags, State
SF_DONE, SF_OFFERED = 448, 0x100

SEC_TAGS = 0x8496351d                              # ContentTags
K_TAGS, K_TAG = '$0x87fcfc4b', '$0x964561c1'
TAG_REST = ('$0xc4a17a2d', '$0x75ccd129')          # 0 in every save with TAG
SECTIONS = (ML.SEC, M.SEC_DISC, SEC_TAGS)


def _payload(doc, sec):
    return doc[fl.CODE][fl.key(sec)] if sec == SEC_TAGS else M._payload(doc, sec)


def _array(t, sec, k):
    return fl.walk(t, fl.CODE, fl.key(sec), k)[0] if sec == SEC_TAGS else M._array(t, sec, k)


def _docs(s):
    return {x: json.loads(bytes(s.text(x))) for x in SECTIONS}


def _look(s):
    """The state, or None when the save can't be read for it."""
    try:
        d = _docs(s)
        ao, disc, tags = (_payload(d[x], x) for x in SECTIONS)
        rows = [(ML._id(e[ML.K_ID]), (e[ML.K_FLAGS], e[ML.K_STATE])) for e in ao[ML.K_ALL]]
        active = [ML._id(e[ML.K_ID]) for e in ao[ML.K_ACTIVE]]
        flags = [e[M.K_SF] for e in disc[M.K_FLAGSTATE] if ML._id(e[M.K_LOC]) == LIST]
        listed = [[ML._id(e) for e in disc[k]].count(LIST) for k in (M.K_DISCOVERED, M.K_ORDER)]
        tagged = [ML._id(e[K_TAG]) for e in tags[K_TAGS]].count(TAG)
    except (fl.money.SaveError, fl.FeatureError, ValueError, KeyError, IndexError, TypeError):
        return None
    seen = {i: [v for j, v in rows if j == i] for i in (SALE, LIST) + SOLD}
    if any(len(v) > 1 for v in seen.values()):
        return 'unknown'
    if seen[LIST] and seen[LIST][0][1] == 3:
        return 'done'
    if not seen[SALE]:
        return 'clear'
    if not (all(seen[i] and seen[i][0][1] == 2 and seen[i][0][0] & 1 == 0 and active.count(i) == 1 for i in (SALE, LIST))
            and all(seen[i] and seen[i][0][1] == 3 for i in SOLD)
            and len(flags) == 1 and flags[0] & SF_OFFERED and max(listed) <= 1 and not tagged):
        return 'unknown'
    try:
        return 'held' if items.held_items(s.build(), (CHAIN,)) else 'stuck'
    except (fl.money.SaveError, fl.FeatureError, ValueError, KeyError, IndexError, TypeError):
        return 'unknown'


def read_fix(s):
    """This entry of storyfixes.read(), or None when the save can't be read for it."""
    state = _look(s)
    if state is None:
        return None
    return {'key': KEY, 'name': NAME, 'state': state, 'canFix': state == 'stuck', 'status': 'experimental'}


def _drop(t, arr, id_of, h):
    """t without the element h of the array at arr (it may be missing)."""
    els = fl.elements(t, arr)
    n = next((n for n, (a, z) in enumerate(els) if id_of(json.loads(bytes(t[a:z]))) == h), None)
    if n is None:
        return t
    if n < len(els) - 1:
        return fl.splice(t, els[n][0], els[n + 1][0], b'')
    return fl.splice(t, els[n - 1][1] if n else els[n][0], els[n][1], b'')


def _edit(s):
    """{section: new text}, spliced into the game's own text."""
    t = s.text(ML.SEC)
    for h in (SALE, LIST):
        n, _ = M._find(t, _array(t, ML.SEC, ML.K_ALL), ML.K_ID, h)
        for k, v in ((ML.K_FLAGS, DONE[0]), (ML.K_STATE, DONE[1])):
            t = M._set(t, fl.elements(t, _array(t, ML.SEC, ML.K_ALL))[n][0], k, v)
        t = _drop(t, _array(t, ML.SEC, ML.K_ACTIVE), lambda e: ML._id(e[ML.K_ID]), h)
    d = s.text(M.SEC_DISC)
    n, els = M._find(d, _array(d, M.SEC_DISC, M.K_FLAGSTATE), M.K_LOC, LIST)
    d = M._set(d, els[n][0], M.K_SF, SF_DONE)
    for k in (M.K_DISCOVERED, M.K_ORDER):
        d = _drop(d, _array(d, M.SEC_DISC, k), ML._id, LIST)
    g = s.text(SEC_TAGS)
    g = M._append(g, _array(g, SEC_TAGS, K_TAGS),
                  b'{"%s":{"$data":"0x%08x"},"%s":0,"%s":0}' % ((K_TAG.encode(), TAG) + tuple(k.encode() for k in TAG_REST)))
    return {ML.SEC: t, M.SEC_DISC: d, SEC_TAGS: g}


def _expected(s):
    """{section: the parsed document the edit must give}, worked out apart from the splicing."""
    docs = _docs(s)
    ao, disc, tags = (_payload(docs[x], x) for x in SECTIONS)
    for e in ao[ML.K_ALL]:
        if ML._id(e[ML.K_ID]) in (SALE, LIST):
            e[ML.K_FLAGS], e[ML.K_STATE] = DONE
    ao[ML.K_ACTIVE] = [e for e in ao[ML.K_ACTIVE] if ML._id(e[ML.K_ID]) not in (SALE, LIST)]
    for e in disc[M.K_FLAGSTATE]:
        if ML._id(e[M.K_LOC]) == LIST:
            e[M.K_SF] = SF_DONE
    for k in (M.K_DISCOVERED, M.K_ORDER):
        disc[k] = [e for e in disc[k] if ML._id(e) != LIST]
    tags[K_TAGS].append({K_TAG: {'$data': '0x%08x' % TAG}, TAG_REST[0]: 0, TAG_REST[1]: 0})
    return docs


def apply(b):
    """-> (new bytes, log). No change when the list is finished already. 'fix_not_applicable' (detail: the state)
    otherwise, 'verify_failed' if the read-back finds anything else changed."""
    s = fl.Save(b)
    state = _look(s)
    if state is None:
        raise fl.FeatureError('layout_changed')
    if state == 'done':
        return b, []
    if state != 'stuck':
        raise fl.FeatureError('fix_not_applicable', detail=state)
    want, new = _expected(s), _edit(s)
    if any(json.loads(bytes(new[x])) != want[x] for x in SECTIONS):
        raise fl.FeatureError('verify_failed')
    for sec, t in new.items():
        s.set_text(sec, t)
    out = s.build()
    s0, s2 = fl.Save(b), fl.Save(out)
    changed = {s0.index(x): t for x, t in new.items()}
    if [e[0] for e in s0.ents] != [e[0] for e in s2.ents] or len(s0.secs) != len(s2.secs) \
            or any(y != changed.get(n, x) for n, (x, y) in enumerate(zip(s0.secs, s2.secs))) or _look(s2) != 'done':
        raise fl.FeatureError('verify_failed')
    return out, [{'what': 'story_fix', 'fix': KEY, 'label': 'Story fix: ' + NAME, 'name': NAME, 'from': 'stuck', 'to': 'done'}]
