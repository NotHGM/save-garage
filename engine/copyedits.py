# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Copy the edits made on one save to other saves (GitHub issue #27).

An edit names a place in its own save: a money row, an ammo row, a stat's row and table indices. The same thing sits
somewhere else in another save, so each edit is matched by what it is, not where it was:

  * money: the same account, wallet or bed stash (bank, Family Savings, a character's cash, bed stash), set to the same
    amount, at most what that save allows. The bank's extra stacks and the BuckMe limit fix go along only where that
    save has them. Read-only items (such as an uncorroborated bed stash) are skipped.
  * ammo & pocket meds: the same ammo or med type for the same character, at most its full load/max in that save.
    Missing-ammo additions map to the target's existing row if carried, else its missing-ammo option if eligible.
  * stats: the same stat (its base, qualifier and owner hashes), set to the same value.
  * World and Completion choices ("12:00", "full", "all", a level) and guns the other save can still take (by id,
    'all', or cloned from the other protagonist) are copied as they are; relationship scores clamp to the target's
    story caps. Already-owned guns are quietly omitted instead of marked skipped.
  * Save data browser edits (raw) and vehicle edits/additions (vehicles) are not copied: they name one save's own
    structure and record IDs/CRCs.

Before returning, each save's edits are applied to a copy of it (savedit.apply, nothing written). If that fails, every
sub-edit is tried on its own and then combined cumulatively so valid sibling edits survive and only conflicting or
refused parts are left out, each with the reason.
"""
import copy

import money
import savedit

PARTS = ('money', 'ammo', 'meds', 'stats', 'world', 'completion', 'guns')
_COMP_PARTS = ('compendium', 'discovery', 'challenges', 'gyms', 'activities',
               'robberies', 'fencing', 'activities2', 'hoops', 'vehicles', 'collectibles', 'postStory100')


def _stat_index(b):
    groups, tables = savedit.stat_rows(savedit.section(b, money.SEC_STAT))
    where = {}
    for g, G in groups.items():
        for r in range(len(G['value'])):
            key = (g, tables['base'][G['base'][r]], tables['qual'][G['qual'][r]], tables['owner'][G['owner'][r]])
            where[key] = r
    return groups, tables, where


def _label(ch, fallback):
    return (ch.get('label') if isinstance(ch, dict) else None) or fallback


def _money(src, dst, changes, skipped):
    if not changes:
        return []
    s_items, d_items = money.scan(src)['items'], money.scan(dst)['items']
    out = []
    for ch in changes or []:
        if not isinstance(ch, dict):
            continue
        it = next((x for x in s_items if x['inv'] == ch.get('inv') and x['idx'] == ch.get('idx')), None)
        if not it or it['kind'] == 'other':
            skipped.append({'part': 'money', 'label': _label(ch, 'Money'), 'why': 'not_found'})
            continue
        dt = next((x for x in d_items if x['kind'] == it['kind'] and x['inv'] == it['inv']), None)
        if not dt:
            skipped.append({'part': 'money', 'label': _label(ch, 'Money'), 'why': 'not_in_save'})
            continue
        if dt.get('readOnly'):
            skipped.append({'part': 'money', 'label': _label(ch, 'Money'), 'why': 'read_only'})
            continue
        nv = ch.get('newValue')
        if isinstance(nv, bool) or not isinstance(nv, (int, float)):
            skipped.append({'part': 'money', 'label': _label(ch, 'Money'), 'why': 'bad_value'})
            continue
        nc = {'inv': dt['inv'], 'idx': dt['idx'], 'value': dt['value'], 'newValue': int(round(nv)),
              'label': _label(ch, '')}
        if ch.get('stacks') and dt.get('maxStacks', 0) > dt.get('max', 0):
            nc['stacks'] = True
        if ch.get('repair') and dt.get('foreignBoxes'):
            nc['repair'] = True
        lim = dt.get('maxStacks') if nc.get('stacks') else dt.get('max')
        if lim is not None:
            nc['newValue'] = min(nc['newValue'], lim)
        if nc['newValue'] == dt['value'] and not nc.get('repair') and not dt.get('stuck'):
            continue                                            # that save already has this amount
        out.append(nc)
    return out


def _ammo(src, dst, changes, skipped):
    if not changes:
        return []
    s_inv = savedit.section(src, money.SEC_INV)
    d_inv = savedit.section(dst, money.SEC_INV)
    s_rows = savedit.ammo(s_inv)
    d_rows = savedit.ammo(d_inv)
    s_miss = None
    d_miss = None
    out = []
    for ch in changes:
        if not isinstance(ch, dict):
            continue
        idx = ch.get('idx')
        nv_raw = ch.get('newValue')
        if isinstance(nv_raw, bool) or not isinstance(nv_raw, (int, float)):
            skipped.append({'part': 'ammo', 'label': _label(ch, 'Ammo'), 'why': 'bad_value'})
            continue
        if isinstance(idx, int) and idx < 0:
            if s_miss is None:
                s_miss = savedit.missing_ammo(s_inv)
            a = next((x for x in s_miss if x['inv'] == ch.get('inv') and x['idx'] == idx), None)
            if not a:
                # Fallback: infer ammo type from -idx hash directly
                kind = savedit.AMMO_ITEMS.get(-idx)
                a = {'inv': ch.get('inv'), 'type': kind, 'label': savedit.AMMO_LABELS.get(kind, 'Ammo')} if kind else None
            d = a and next((x for x in d_rows if x['inv'] == a['inv'] and x['type'] == a['type']), None)
            if not d and a:
                if d_miss is None:
                    d_miss = savedit.missing_ammo(d_inv)
                d = next((x for x in d_miss if x['inv'] == a['inv'] and x['type'] == a['type']), None)
        else:
            a = next((x for x in s_rows if x['inv'] == ch.get('inv') and x['idx'] == idx), None)
            d = a and next((x for x in d_rows if x['inv'] == a['inv'] and x['type'] == a['type']), None)
        if not d:
            skipped.append({'part': 'ammo', 'label': _label(ch, 'Ammo'), 'why': 'not_carried'})
            continue
        nv = min(int(round(nv_raw)), d['max'])
        if nv == d['value'] or nv <= 0:
            continue
        out.append({'inv': d['inv'], 'idx': d['idx'], 'value': d['value'], 'newValue': nv, 'label': _label(ch, d['label'])})
    return out


def _meds(src, dst, changes, skipped):
    if not changes:
        return []
    s_rows = savedit.meds(savedit.section(src, money.SEC_INV))
    d_rows = savedit.meds(savedit.section(dst, money.SEC_INV))
    out = []
    for ch in changes:
        if not isinstance(ch, dict):
            continue
        nv_raw = ch.get('newValue')
        if isinstance(nv_raw, bool) or not isinstance(nv_raw, (int, float)):
            skipped.append({'part': 'meds', 'label': _label(ch, 'Med'), 'why': 'bad_value'})
            continue
        a = next((x for x in s_rows if x['inv'] == ch.get('inv') and x['idx'] == ch.get('idx')), None)
        d = a and next((x for x in d_rows if x['inv'] == a['inv'] and x['type'] == a['type']), None)
        if not d:
            skipped.append({'part': 'meds', 'label': _label(ch, 'Med'), 'why': 'not_carried'})
            continue
        nv = max(0, min(int(round(nv_raw)), d['max']))
        if nv == d['value']:
            continue
        out.append({'inv': d['inv'], 'idx': d['idx'], 'value': d['value'], 'newValue': nv, 'label': _label(ch, d['label'])})
    return out


def _stats(src, dst, changes, skipped):
    if not changes:
        return []
    sg, st, _ = _stat_index(src)
    dg, dt, dw = _stat_index(dst)
    out = []
    for ch in changes:
        if not isinstance(ch, dict):
            continue
        g = ch.get('group')
        try:
            r = int(ch.get('row', -1))
        except (TypeError, ValueError):
            skipped.append({'part': 'stats', 'label': _label(ch, 'Stat'), 'why': 'not_found'})
            continue
        G = sg.get(g)
        if not G or not 0 <= r < len(G['value']):
            skipped.append({'part': 'stats', 'label': _label(ch, 'Stat'), 'why': 'not_found'})
            continue
        key = (g, st['base'][G['base'][r]], st['qual'][G['qual'][r]], st['owner'][G['owner'][r]])
        dr = dw.get(key)
        if dr is None:
            skipped.append({'part': 'stats', 'label': _label(ch, 'Stat'), 'why': 'not_in_save'})
            continue
        D = dg[g]
        if savedit.is_protected(g, D['base'][dr], dt['base']):
            continue
        try:
            coerced = savedit.coerce(D['type'], ch['newValue'])
        except (money.SaveError, ValueError, TypeError, KeyError):
            skipped.append({'part': 'stats', 'label': _label(ch, 'Stat'), 'why': 'bad_value'})
            continue
        if savedit._same(D['type'], D['value'][dr], coerced):
            continue
        out.append({'group': g, 'row': dr, 'base': D['base'][dr], 'qual': D['qual'][dr], 'owner': D['owner'][dr],
                    'value': D['value'][dr], 'newValue': ch['newValue'], 'label': _label(ch, '')})
    return out


def _guns(dst, choice, skipped):
    if not choice or not isinstance(choice, dict):
        return {}
    import guns
    info = guns.read(dst)
    by_who = {c['key']: c for c in (info.get('characters') or [])}
    out = {}
    for who in ('lucia', 'jason'):
        ids = choice.get(who)
        if not ids:
            continue
        c = by_who.get(who) or {}
        offered = {g['id'] for g in c.get('offered') or []}
        offered_verified = {g['id'] for g in c.get('offered') or [] if not g.get('experimental')}
        owned = {g['id'] for g in c.get('owned') or []}
        if ids == 'all':
            if offered_verified:
                out[who] = 'all'
            elif c.get('problem'):
                skipped.append({'part': 'guns', 'label': 'Guns (%s)' % who.capitalize(), 'why': c['problem']})
            continue
        if not isinstance(ids, list):
            skipped.append({'part': 'guns', 'label': 'Guns (%s)' % who.capitalize(), 'why': 'bad_request'})
            continue
        keep = [i for i in ids if i in offered]
        # Guns already owned in the target save are quietly satisfied; only truly unavailable ones are skipped
        missing = [i for i in ids if i not in offered and i not in owned]
        if missing:
            skipped.append({'part': 'guns', 'label': 'Guns (%s)' % who.capitalize(), 'why': 'not_offered',
                            'count': len(missing)})
        if keep:
            out[who] = keep
    raw_clone = choice.get('clone')
    if isinstance(raw_clone, dict):
        clone_out = {}
        for who in ('lucia', 'jason'):
            ids = raw_clone.get(who)
            if not ids or not isinstance(ids, list):
                continue
            c = by_who.get(who) or {}
            cloneable = {g['id'] for g in c.get('cloneable') or []}
            owned = {g['id'] for g in c.get('owned') or []}
            keep = [i for i in ids if i in cloneable]
            missing = [i for i in ids if i not in cloneable and i not in owned]
            if missing:
                skipped.append({'part': 'guns', 'label': 'Cloned guns (%s)' % who.capitalize(), 'why': 'not_offered',
                                'count': len(missing)})
            if keep:
                clone_out[who] = keep
        if clone_out:
            out['clone'] = clone_out
    return out


def _clamp_world(dst, world_edits):
    """Clamp target-dependent World values (relationship score to the target save's story caps)."""
    if not isinstance(world_edits, dict) or world_edits.get('relationship') is None:
        return world_edits
    val = world_edits['relationship']
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return world_edits
    try:
        import player
        rel = player.read(dst).get('relationship') or {}
    except Exception:
        return world_edits
    if rel.get('problem') or rel.get('lowerCap') is None or rel.get('cap') is None:
        return world_edits
    clamped = max(rel['lowerCap'], min(rel['cap'], int(round(val))))
    if clamped == rel.get('value'):
        world_edits.pop('relationship', None)
    else:
        world_edits['relationship'] = clamped
    return world_edits


def _try(dst, edits):
    """None when savedit.apply takes these edits on that save, else the refusal's code."""
    try:
        savedit.apply(dst, edits)
        return None
    except money.SaveError as e:
        return str(e) or 'refused'
    except Exception as e:                                   # anything else: the part is left out, never the save broken
        return type(e).__name__


def _pieces(out):
    """Fine-grained (part, label, single-edit dict, merge-into fn) tuples for graceful fallback."""
    pcs = []
    for part in ('money', 'ammo', 'meds', 'stats'):
        for ch in out.get(part) or []:
            pcs.append((part, _label(ch, part.capitalize()), {part: [ch]},
                        lambda acc, p=part, item=ch: acc.setdefault(p, []).append(item)))
    w = out.get('world') or {}
    for k, v in w.items():
        if k in ('lucia', 'jason') and isinstance(v, dict):
            for f, fv in v.items():
                pcs.append(('world', '%s.%s' % (k, f), {'world': {k: {f: fv}}},
                            lambda acc, who=k, fld=f, val=fv: acc.setdefault('world', {}).setdefault(who, {}).__setitem__(fld, val)))
        elif k in ('levels', 'growth') and isinstance(v, dict):
            for who, sub in v.items():
                if not isinstance(sub, dict):
                    continue
                for f, fv in sub.items():
                    pcs.append(('world', '%s.%s.%s' % (k, who, f), {'world': {k: {who: {f: fv}}}},
                                lambda acc, sec=k, w2=who, fld=f, val=fv: acc.setdefault('world', {}).setdefault(sec, {}).setdefault(w2, {}).__setitem__(fld, val)))
        else:
            pcs.append(('world', k, {'world': {k: v}},
                        lambda acc, key=k, val=v: acc.setdefault('world', {}).__setitem__(key, val)))
    for k, v in (out.get('completion') or {}).items():
        pcs.append(('completion', k, {'completion': {k: v}},
                    lambda acc, key=k, val=v: acc.setdefault('completion', {}).__setitem__(key, val)))
    g = out.get('guns') or {}
    for who in ('lucia', 'jason'):
        v = g.get(who)
        if v == 'all':
            pcs.append(('guns', 'Guns (%s)' % who.capitalize(), {'guns': {who: 'all'}},
                        lambda acc, w2=who: acc.setdefault('guns', {}).__setitem__(w2, 'all')))
        elif isinstance(v, list):
            for gid in v:
                pcs.append(('guns', 'Gun %s (%s)' % (gid, who.capitalize()), {'guns': {who: [gid]}},
                            lambda acc, w2=who, i=gid: acc.setdefault('guns', {}).setdefault(w2, []).append(i)))
    if isinstance(g.get('clone'), dict):
        for who, ids in g['clone'].items():
            for gid in ids or []:
                pcs.append(('guns', 'Cloned gun %s (%s)' % (gid, who.capitalize()), {'guns': {'clone': {who: [gid]}}},
                            lambda acc, w2=who, i=gid: acc.setdefault('guns', {}).setdefault('clone', {}).setdefault(w2, []).append(i)))
    return pcs


def translate(src, dst, edits):
    """edits as /api/patch takes them, made on the save `src` (bytes) -> (the same edits for the save `dst`, skipped).
    skipped: [{part, label, why}] for each edit or part left out."""
    skipped = []
    out = {'money': _money(src, dst, edits.get('money'), skipped),
           'ammo': _ammo(src, dst, edits.get('ammo'), skipped),
           'meds': _meds(src, dst, edits.get('meds'), skipped),
           'stats': _stats(src, dst, edits.get('stats'), skipped)}
    if not out['meds']:
        out.pop('meds')
    if edits.get('world'):
        w = _clamp_world(dst, copy.deepcopy(edits['world']))
        if w:
            out['world'] = w
    if edits.get('completion'):
        out['completion'] = copy.deepcopy(edits['completion'])
    g = _guns(dst, edits.get('guns'), skipped)
    if g:
        out['guns'] = g
    for c in edits.get('raw') or []:
        skipped.append({'part': 'raw', 'label': _label(c, 'Save data'), 'why': 'raw'})
    veh = edits.get('vehicles')
    if isinstance(veh, list):
        for c in veh:
            skipped.append({'part': 'vehicles', 'label': _label(c, 'Vehicle'), 'why': 'save_specific'})
    elif isinstance(veh, dict):
        for c in veh.get('edits') or []:
            skipped.append({'part': 'vehicles', 'label': _label(c, 'Vehicle'), 'why': 'save_specific'})
        for name in veh.get('add') or []:
            skipped.append({'part': 'vehicles', 'label': 'Vehicle (%s)' % name, 'why': 'save_specific'})
    mis = edits.get('missions')
    if isinstance(mis, dict):
        for o in mis.get('overrides') or []:
            skipped.append({'part': 'missions', 'label': _label(o, 'Mission %s' % o.get('id', '')), 'why': 'save_specific'})
    if _try(dst, out) is None:
        return out, skipped
    # Something doesn't fit that save: validate fine-grained sub-edits individually, then merge cumulatively so
    # cross-part limits (e.g. inventory slot budget) drop only the conflicting piece instead of failing the whole copy.
    acc = {'money': [], 'ammo': [], 'stats': []}
    for part, label, single, merge in _pieces(out):
        why = _try(dst, single)
        if why:
            skipped.append({'part': part, 'label': label, 'why': why})
            continue
        trial = copy.deepcopy(acc)
        merge(trial)
        why = _try(dst, trial)
        if why:
            skipped.append({'part': part, 'label': label, 'why': why})
            continue
        acc = trial
    if _try(dst, acc) is not None:
        raise money.SaveError('copy_failed')
    return acc, skipped


def count(edits):
    """How many changes an edits dict holds, counted the way the page counts them."""
    n = (len(edits.get('money') or []) + len(edits.get('ammo') or [])
         + len(edits.get('meds') or []) + len(edits.get('stats') or []))
    for k, v in (edits.get('world') or {}).items():
        n += sum(len(c or {}) for c in v.values()) if k in ('levels', 'growth') and isinstance(v, dict) else \
            len(v or {}) if k in ('lucia', 'jason') and isinstance(v, dict) else 1
    comp = edits.get('completion') or {}
    if isinstance(comp, dict):
        n += sum(1 for k in _COMP_PARTS if comp.get(k))
        ch = comp.get('cheats')
        if isinstance(ch, dict):
            if ch.get('trackers'):
                n += 1
            else:
                if ch.get('cheats') == 'all' or (isinstance(ch.get('cheats'), list) and ch.get('cheats')):
                    n += 1
                if ch.get('story_flag'):
                    n += 1
    guns = edits.get('guns') or {}
    if isinstance(guns, dict):
        for k, v in guns.items():
            if k == 'clone' and isinstance(v, dict):
                n += sum(len(ids or []) for ids in v.values() if isinstance(ids, list))
            elif v == 'all':
                n += 1
            elif isinstance(v, list):
                n += len(v)
    veh = edits.get('vehicles')
    if isinstance(veh, list):
        n += len(veh)
    elif isinstance(veh, dict):
        n += len(veh.get('edits') or []) + len(veh.get('add') or [])
    mis = edits.get('missions')
    if isinstance(mis, dict):
        n += len(mis.get('overrides') or [])
    return n
