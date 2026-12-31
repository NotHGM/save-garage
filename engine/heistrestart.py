# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The airport heist stuck after Restart Mission ('heistRestart'), shown by storyfixes.py in the Completion tab.
Experimental.

WHAT IT IS FOR (GitHub #853, xPiwi)
  VCIA Takedown (Chapter 4) played almost to the end, then Restart Mission picked in the pause menu. The game takes the
  mission back but not its list of dead characters, so a character the start of the mission needs never appears. A save
  made then holds it for good.

WHERE IT LIVES
  PersChars (56e4cf96) / DeathInfos (24447d1b): one record {PersCharName d8469403, 1f9173b0 true} for each character who
  has died. The mission's completion record is 360a9f27.

WHAT OUR SAVES SHOW (27 Dec 2026)
  Every distinct save on disk before the end of Chapter 4 (3 of them in Chapter 4) has none of the five characters
  below in the list. Every one with the mission done has all five (one edited save has an empty list). So one of them in
  the list without the mission's completion record is something the game doesn't leave behind in normal play.

WHAT WAS TESTED (xPiwi, PS5, game 1.003.001)
  He took exactly these five records out and sent the save back: the character was there, and he played the mission to its
  end and the story on from there. One save on one console. What this module writes for that save is byte for byte the
  file he had made by hand (he checked with 1.70.0, 31 Dec 2026).

WHAT IT WRITES
  The records of the five leave the list. Every other record stays as it is, and so does the rest of the save.

WHEN IT IS OFFERED
  Chapter 4 in progress, no completion record of the mission, and one or more of the five in the list.
"""
import json

import featurelib as fl
import socialposts

KEY = 'heistRestart'
NAME = 'VCIA Takedown is stuck after Restart Mission (Chapter 4)'
SEC = 0x56e4cf96                                   # PersChars
K_DEATHS = '$0x24447d1b'                           # DeathInfos
K_NAME, K_DEAD = '$0xd8469403', '$0x1f9173b0'
MISSION = 0x360a9f27                               # air_final, VCIA Takedown
WHO = (0x0c5b75fb, 0x24fb352a, 0xdb158746, 0x3a5a51d5, 0x873c07c8)


def _list(t):
    """(the list's start, [(character, (start, end))]) of the PersChars text."""
    at = bytes(t).find(b'"%s":' % K_DEATHS.encode())
    if at < 0 or bytes(t).count(b'"%s":' % K_DEATHS.encode()) != 1:
        raise fl.FeatureError('layout_changed')
    arr = at + len(K_DEATHS) + 3
    if t[arr:arr + 1] != b'[':
        raise fl.FeatureError('layout_changed')
    out = []
    for a, z in fl.elements(t, arr):
        d = json.loads(bytes(t[a:z]))
        if not isinstance(d, dict) or sorted(d) != sorted((K_NAME, K_DEAD)):
            raise fl.FeatureError('layout_changed')
        out.append((int(d[K_NAME]['$data'], 16), (a, z)))
    return arr, out


def _look(s):
    """(state, how many of the five are in the list) or None when the save can't be read for it."""
    try:
        _, dead = _list(s.text(SEC))
    except (fl.money.SaveError, fl.FeatureError, ValueError, KeyError, IndexError, TypeError):
        return None
    n = sum(1 for who, _ in dead if who in WHO)
    ch, records = socialposts.chapter(s), socialposts._records(s)
    if ch is None or records is None:
        return 'unknown', n
    if MISSION in records:
        return 'done', n
    if (ch[0] or 0) < 4 and ch[1] < 4:
        return 'not_reached', n
    if ch[0] != 4 or ch[1] >= 4:
        return 'unknown', n                        # past Chapter 4 without the mission: no save of ours has that
    return ('stuck' if n else 'clear'), n


def read_fix(s):
    """This entry of storyfixes.read(), or None when the save can't be read for it."""
    got = _look(s)
    if got is None:
        return None
    return {'key': KEY, 'name': NAME, 'state': got[0], 'canFix': got[0] == 'stuck', 'status': 'reported'}


def apply(b):
    """-> (new bytes, log). Takes the five out of the list of dead characters; no change when the save isn't stuck any
    more ('clear'). 'fix_not_applicable' (detail: the state) otherwise, 'verify_failed' if the read-back finds anything
    else changed."""
    s = fl.Save(b)
    got = _look(s)
    if got is None:
        raise fl.FeatureError('layout_changed')
    if got[0] == 'clear':
        return b, []
    if got[0] != 'stuck':
        raise fl.FeatureError('fix_not_applicable', detail=got[0])
    t = s.text(SEC)
    arr, dead = _list(t)
    keep = [bytes(t[a:z]) for who, (a, z) in dead if who not in WHO]
    end = fl.value_end(t, arr)
    new = fl.splice(t, arr, end, b'[' + b','.join(keep) + b']')
    # the list is the old one without the five, in its order, and every byte around it is the same
    arr2, left = _list(new)
    if arr2 != arr or [who for who, _ in left] != [who for who, _ in dead if who not in WHO] \
            or new[:arr] != t[:arr] or new[fl.value_end(new, arr):] != t[end:]:
        raise fl.FeatureError('verify_failed')
    json.loads(bytes(new))
    s.set_text(SEC, new)
    out = s.build()
    s0, s2 = fl.Save(b), fl.Save(out)
    at = s0.index(SEC)
    if [e[0] for e in s0.ents] != [e[0] for e in s2.ents] or len(s0.secs) != len(s2.secs) \
            or any(y != (new if n == at else x) for n, (x, y) in enumerate(zip(s0.secs, s2.secs))) or _look(s2)[0] != 'clear':
        raise fl.FeatureError('verify_failed')
    return out, [{'what': 'story_fix', 'fix': KEY, 'label': 'Story fix: ' + NAME, 'name': NAME, 'from': 'stuck', 'to': 'clear'}]
