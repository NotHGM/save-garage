# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Gang hideouts full again (Save Garage feature module, the Completion tab's Experiments, 1.71.0): the key valuables of a
cleared gang operation can be taken once more. EXPERIMENTAL: only with choice {'experimental': True}.

EVIDENCE
  geek_x on Discord, PS5, 31 Dec 2026: in Save data he set Progress 0 and IsResolved false in every Task of Kingpin
  Bowling's record (Enterprises), loaded the save, and all three valuables were back in the hideout. The map still said
  'All key valuables found'. He took the custom shotgun, saved, and that one Task was resolved again (Progress 1), the other
  two were open.
  Later that night (03:25 UTC) he did the same to every operation of that save: "it does work as a blanket reset".
  A Task is one key valuable: in 107 saves (31 Dec 2026) a location always has the same few Task ids, and its record has as
  many Tasks as the stats hold items seen there once everything is taken (Kingpin Bowling 3: a watch, a gun and a safe). 102 of 986 cleared operations in those saves have a Task still open next to the
  resolved ones, so a cleared operation with open Tasks is nothing new to the game.

WHAT IT WRITES ({'experimental': True, 'locations': [ids]} or 'all')
  Every Task of the picked operations: Progress 0 and IsResolved false. Nothing else: the record's Status, its times, the
  map, the stats and the 100% checklist stay, so the operation stays cleared.
  Offered: operations cleared in the stats and in their record, with a Task resolved. One not cleared yet isn't: its
  resolved Tasks are what clears it.
  Not known: whether the stats count the same valuable a second time, and whether a watch the player already owns registers
  (gangs.py, issue #116; the operation is cleared already, so nothing depends on it).
  Refused (FeatureError, nothing written): bad_request, experimental_off, refill_not_offered, layout_changed, verify_failed.
"""
import json

import featurelib as fl
import gangs
import heistprep

FEATURE = 'gangRefill'
SEC = gangs.SEC_ENTERPRISES
RECORDS = (fl.CODE, fl.key(SEC), gangs.K_DATA)


def _records(d):
    """{operation id: its record} of the parsed section."""
    return {fl.hexid(r[gangs.K_ID] & fl.M32): r for r in d[RECORDS[0]][RECORDS[1]][RECORDS[2]]}


def _offered(b):
    recs = _records(json.loads(fl.Save(b).text(SEC)))
    r = gangs.read(b)
    names = {g['key']: g['name'] for g in r['gangs']}
    out = []
    for x in r['locations']:
        tasks = (recs.get(x['id']) or {}).get(gangs.K_TASKS) or []
        n = sum(t[gangs.K_TASK_RESOLVED] is True for t in tasks)
        if x['cleared'] and x['enterprise'] and x['enterprise']['cleared'] and n:
            out.append({'id': x['id'], 'label': x['label'], 'gang': names.get(x['gang'], ''), 'taken': n, 'of': len(tasks)})
    return out


def read(b):
    """GET /api/completion's 'gangRefill': the cleared operations whose valuables can come back."""
    try:
        return {'feature': FEATURE, 'locations': _offered(b), 'risk': 'experimental'}
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {'feature': FEATURE, 'problem': 'layout_changed', 'risk': 'experimental'}


def apply(b, choice):
    """choice: {'experimental': True, 'locations': [ids] | 'all'} -> (new bytes, log)."""
    if not choice:
        return b, []
    want = choice.get('locations') if isinstance(choice, dict) else None
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'locations'} \
            or not (want == 'all' or isinstance(want, list) and all(isinstance(x, str) for x in want)):
        raise fl.FeatureError('bad_request')
    if choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'filling gang hideouts again is experimental')
    offered = {x['id']: x for x in _offered(b)}
    ids = sorted(offered) if want == 'all' else list(dict.fromkeys(want))
    recs = _records(json.loads(fl.Save(b).text(SEC)))
    for i in ids:
        if i not in offered and not (i in recs and any(x['id'] == i and x['cleared'] for x in gangs.read(b)['locations'])):
            raise fl.FeatureError('refill_not_offered', i)
    ids = [i for i in ids if i in offered]                    # the others are full already
    if not ids:
        return b, []
    s = fl.Save(b)
    t = s.text(SEC)
    exp = json.loads(t)
    edits = []
    try:
        for (at, _), rec in zip(fl.elements(t, fl.walk(t, *RECORDS)[0]), exp[RECORDS[0]][RECORDS[1]][RECORDS[2]]):
            if fl.hexid(rec[gangs.K_ID] & fl.M32) not in ids:
                continue
            for (y, _), task in zip(fl.elements(t, fl.member(t, at, gangs.K_TASKS)[0]), rec[gangs.K_TASKS]):
                for k, v, tok in ((gangs.K_TASK_PROGRESS, 0, b'0'), (gangs.K_TASK_RESOLVED, False, b'false')):
                    if task[k] != v:
                        edits.append((*fl.member(t, y, k), tok))
                        task[k] = v
    except (KeyError, IndexError, TypeError, ValueError):
        raise fl.FeatureError('layout_changed')
    for a, z, tok in sorted(edits, reverse=True):             # from the end, so earlier spans stay valid
        t = t[:a] + tok + t[z:]
    if json.loads(t) != exp:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    heistprep._others_unchanged(b, out, SEC, t)
    if set(ids) & {x['id'] for x in _offered(out)}:
        raise fl.FeatureError('verify_failed')
    return out, [{'what': FEATURE, 'label': 'Gang hideout full again: ' + offered[i]['label'], 'from': offered[i]['taken'], 'to': 0,
                  'id': i, 'experimental': True} for i in ids]
