# Save Garage - Copyright (C) 2026 Save Garage contributors - GNU GPL v3; see LICENSE.
"""Robbed places full again (Save Garage feature module, the Completion tab's Experiments, 1.70.0; GitHub #662,
gabriele-gaudissard; since 1.71.0 also a switch in the World options, with the same edit). EXPERIMENTAL: only with choice
{'experimental': True}. Not tested on a console.

WHERE IT LIVES
  Section 3a4cbf5d (Robbery), LocationRecords b4475960 / 205b6247: one record for each place robbed so far, sorted by its
  key, with 52f97399 = the game's clock (ScriptInitialSpawn LastTimeOfDay, seconds) at the last robbery there, and lists of
  the tills, cases and safes taken then. c97144d3 next to it: every place ever hit, by the same key, with b90290fe = the
  list of its hits (52f97399 the clock, d7a98cee how bad it was), the latest last.

EVIDENCE (six game-written PS5 saves from the request: a liquor store and a jewellery store, each before the robbery, right
after it, and the next day in the game with the shelves full again)
  The robbery adds the store's record with the clock of that moment. When the store has its goods back a day later, its
  record is still exactly the same, taken cases included, and no other section names the store. So the game fills a place
  by comparing that time with its clock, and doesn't write anything when it does. In 81 different saves (29 Dec 2026) the
  time in the first list is the time of the place's latest hit in the second one, 3,171 of 3,171, so the two are kept equal
  here (1.71.0; before, only the first was written). The game drops places from the first list in the end: a shop or a bank
  that is only in the second one was hit 270 hours of the game's clock ago or more. Which list a closed door looks at isn't
  known. Guides give 4 or 12 hours for a shop to open again after an alarm and 2 to 12 days for the full take, which RECENT
  covers.

WHAT IT WRITES ({'experimental': True, 'all': True})
  Every record whose time is less than RECENT before the clock (or after it, as a clock set back leaves it) gets the time
  the clock had OLD ago, or FIRST in a save whose clock hasn't run that long, and so do the hits of that place later than
  that. Nothing else: the lists of the record, the 100% checklist, the counters and the cash stay, so a place already
  counted as fully hit stays counted. The read-back checks exactly that.
  Refused (FeatureError, nothing written): bad_request, experimental_off, layout_changed, verify_failed.
"""
import json

import featurelib as fl
import heistprep
import jsonedit as je
import world

FEATURE = 'restock'
SEC = 0x3a4cbf5d
K_LOCS, K_LIST, K_TIME = '$0xb4475960', '$0x205b6247', '$0x52f97399'
K_PLACES, K_HITS, K_KEY = '$0xc97144d3', '$0xb90290fe', '$key'
DAY = 86400
RECENT, OLD = 14 * DAY, 30 * DAY
FIRST = 60300                                      # the earliest time of a robbery in a save the game wrote


def _clock(s):
    return int(world._num(je.get(s.text(world.SPAWN), world._spawn() + [world.LAST_TIME])))


def _times(t):
    """[(start, end, time, key)] of each location record's last robbery, in the save's order."""
    i, _ = fl.walk(t, fl.CODE, fl.key(SEC), K_LOCS, K_LIST)
    out = []
    for vs, _ in fl.elements(t, i):
        a, z = fl.member(t, vs, K_TIME)
        k = fl.member(t, vs, K_KEY)
        out.append((a, z, int(t[a:z]), t[k[0]:k[1]]))
    return out


def _hits(t, places, new):
    """[(start, end)] of the times later than new among the hits of these places ({key: time of the last robbery}). A place
    whose latest hit isn't that robbery is left alone."""
    top, _ = fl.walk(t, fl.CODE, fl.key(SEC), K_LOCS)
    i = next((vs for k, vs, _ in fl.members(t, top) if k == K_PLACES), None)
    out = []
    for vs, _ in fl.elements(t, i) if i is not None else []:
        k = fl.member(t, vs, K_KEY)
        if t[k[0]:k[1]] not in places:
            continue
        spans = [fl.member(t, h, K_TIME) for h, _ in fl.elements(t, fl.member(t, vs, K_HITS)[0])]
        if spans and int(t[slice(*spans[-1])]) == places[t[k[0]:k[1]]]:
            out += [x for x in spans if int(t[slice(*x)]) > new]
    return out


def _new(now):
    return max(now - OLD, FIRST)


def _recent(times, now):
    return [x for x in times if x[2] > max(now - RECENT, _new(now))]


def read(b):
    """GET /api/completion's 'restock': places robbed so far, and those robbed in the last RECENT of the game's clock."""
    try:
        s = fl.Save(b)
        times = _times(s.text(SEC))
        n = len(_recent(times, _clock(s)))
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {'feature': FEATURE, 'problem': 'layout_changed', 'risk': 'experimental'}
    return {'feature': FEATURE, 'places': len(times), 'recent': n, 'days': RECENT // DAY, 'risk': 'experimental'}


def apply(b, choice):
    """choice: {'experimental': True, 'all': True} -> (new bytes, log)."""
    if not choice:
        return b, []
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'all'} or choice.get('all') is not True:
        raise fl.FeatureError('bad_request')
    if choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'filling robbed places again is experimental')
    s = fl.Save(b)
    before = s.text(SEC)
    now = _clock(s)
    change = _recent(_times(before), now)
    if not change:
        return b, []
    new, t = _new(now), before
    places = {k: time for _, _, time, k in change}
    for a, z in sorted([x[:2] for x in change] + _hits(before, places, new), reverse=True):   # from the end, so earlier spans stay valid
        t = t[:a] + b'%d' % new + t[z:]
    want = json.loads(before)
    locs = want[fl.CODE][fl.key(SEC)][K_LOCS]
    moved = {}
    for rec in locs[K_LIST]:
        if rec[K_TIME] > max(now - RECENT, new):
            moved[rec[K_KEY]], rec[K_TIME] = rec[K_TIME], new
    for rec in locs.get(K_PLACES) or []:
        if rec[K_HITS] and rec[K_HITS][-1][K_TIME] == moved.get(rec[K_KEY]):
            for hit in rec[K_HITS]:
                hit[K_TIME] = min(hit[K_TIME], new)
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    heistprep._others_unchanged(b, out, SEC, t)
    return out, [{'what': FEATURE, 'label': 'Robbed places full again (experimental)', 'from': len(change), 'to': 0, 'experimental': True}]
