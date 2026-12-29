# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Reset the world (Save Garage feature module, the World tab, 1.71.0): street events that make the player wait can turn up
again soon, and the "new" marks on clothes are gone. EXPERIMENTAL: only with choice {'experimental': True}. Not tested on a
console. The third switch of that card, robbed places full again, is restock.py's own edit ('completion.restock').

STREET EVENTS (Cooldowns 749dffa7, FamilyCooldowns: encounters.py says how it is laid out)
  ExpireTimes is neither a date nor a time of the game's clock: it is the play time LEFT, in milliseconds. Between two saves
  of one playthrough it goes down by what totalplayingtimems went up: so in 713 of 832 records that went down (81 different
  saves, 29 Dec 2026); 104 went down by less, so they had started again, and 15 are from one pair of saves that don't follow
  each other. Of 1,187 records gone in the next save, 1,171 had run out by then. 0xFFFFFFFF is an event the player has
  finished: none of 9,186 such records ever turned into a time.
  An event passed by or left half way waits for minutes up to 80 hours of play. Written: in each kind of event with a wait of
  MIN or more and nothing finished, every time longer than SOON becomes SOON. So the game ends the wait itself, a second
  after loading, as it would have done later. Times that short are in most saves (49 ms is the shortest). A kind with
  something finished is left alone, whole. So are the counters, the spawn points and CooldownGroups (gang hideouts are in it).

"NEW" MARKS (148e710f, its only list UnlocksMarkedNew)
  The unlocks still marked as new. 24 of the 81 saves hold one to four, all of them clothes; the other 57 hold the empty list
  [], also a later save of a playthrough that had two before. Written: that empty list. The clothes stay unlocked.

LOOKED AT AND LEFT OUT
  * Fences (ScriptFence dd2f5bec): its times are on the game's clock and nearly all in the past: when something last happened.
    How long a fence makes the player wait isn't in the save, and nothing in it says that a wait is running.
  * Arcade machines (ScriptArcadeGames 8f773abc): the scores and levels of games played. No machine is locked in it.
  * Podcasts (ScriptPodcastEpisode 658093ff): the same 20 episodes in every save, with how far each was heard. Nothing in it
    says locked.

  Refused (FeatureError, nothing written): bad_request, experimental_off, layout_changed, verify_failed.
"""
import json

import encounters
import featurelib as fl
import heistprep
import restock

FEATURE = 'worldreset'
PARTS = ('events', 'marks')
MIN, SOON = 600000, 1000                           # ms of play: the shortest wait worth ending, and what is left of it
SEC_MARKS, K_MARKS = 0x148e710f, '$0x3d41a182'


def _waiting(names, expires):
    """{kind of event: its longest wait in ms} of those a reset is for."""
    out, done = {}, set()
    for n, e in zip(names, expires):
        if e == encounters.NEVER:
            done.add(n)
        elif e >= MIN:
            out[n] = max(e, out.get(n, 0))
    return {n: e for n, e in out.items() if n not in done}


def _marks(t):
    """(start, end, how many) of the list of unlocks marked new."""
    a, z = fl.walk(t, fl.CODE, fl.key(SEC_MARKS), K_MARKS)
    return a, z, len(fl.elements(t, a))


def _part(fn):
    try:
        return fn()
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {'problem': 'layout_changed'}


def read(b):
    """GET /api/world's 'reset': what each switch of the card would find in this save."""
    s = fl.Save(b)

    def events():
        _, names, expires, *_ = encounters._table(s.text(encounters.SEC))
        w = _waiting(names, expires)
        return {'waiting': len(w), 'longestMinutes': max(w.values(), default=0) // 60000}

    return {'feature': FEATURE, 'risk': 'experimental', 'shops': restock.read(b), 'events': _part(events),
            'marks': _part(lambda: {'count': _marks(s.text(SEC_MARKS))[2]})}


def _put(b, sec, t, want):
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    s = fl.Save(b)
    s.set_text(sec, t)
    out = s.build()
    heistprep._others_unchanged(b, out, sec, t)
    return out


def _events(b):
    t = fl.Save(b).text(encounters.SEC)
    at, names, expires, *_ = encounters._table(t)
    kinds = _waiting(names, expires)
    if not kinds:
        return b, []
    want = json.loads(t)
    left = want[fl.CODE][fl.key(encounters.SEC)][encounters.K_FC][encounters.K_EXPIRE]['$data']
    span, toks = fl.typed_values(t, at)
    for i, n in enumerate(names):
        if n in kinds and expires[i] > SOON:
            toks[i], left[i] = b'%d' % SOON, SOON
    out = _put(b, encounters.SEC, fl.splice(t, *span, b','.join(toks)), want)
    return out, [{'what': 'world', 'step': 'worldReset', 'label': 'Street events that make you wait (experimental)', 'from': len(kinds), 'to': 0, 'experimental': True}]


def _clear_marks(b):
    t = fl.Save(b).text(SEC_MARKS)
    a, z, n = _marks(t)
    if not n:
        return b, []
    want = json.loads(t)
    want[fl.CODE][fl.key(SEC_MARKS)][K_MARKS] = []
    out = _put(b, SEC_MARKS, fl.splice(t, a, z, b'[]'), want)
    return out, [{'what': 'world', 'step': 'worldReset', 'label': 'Clothes marked as new (experimental)', 'from': n, 'to': 0, 'experimental': True}]


def apply(b, choice):
    """choice: {'experimental': True, 'events': True, 'marks': True}, either or both -> (new bytes, log)."""
    if not choice:
        return b, []
    if not isinstance(choice, dict) or set(choice) - {'experimental', *PARTS} or any(choice[k] is not True for k in PARTS if k in choice):
        raise fl.FeatureError('bad_request')
    if not any(k in choice for k in PARTS):
        raise fl.FeatureError('bad_request')
    if choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'resetting the world is experimental')
    log = []
    for k, fn in (('events', _events), ('marks', _clear_marks)):
        if k in choice:
            try:
                b, more = fn(b)
            except (ValueError, KeyError, IndexError, TypeError) as e:
                raise fl.FeatureError('layout_changed') from e
            log += more
    return b, log
