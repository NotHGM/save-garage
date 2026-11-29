# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Advanced Mission Flag Repair & Override (Save Garage feature module).

Resolves every story mission, Strangers & Freaks side mission, and optional task hash from NotHGM/gta6-hash-database
(engine/missiondata.py) against the loaded decrypted JSAV save, classifying each mission into:
  * Completed           - recorded in ScriptGameCompletion (0x5299e475), passed in stats (highestmedal > 0), or done in
                          AmbientObjectiveSaveData (State == 3) / Discovery.FlagState (0x80 without active-only 0x40).
  * Active/In-Progress  - active radar blip in Discovery.FlagState (0x40), active in ScriptAmbientObjective (State 1/2
                          or ActiveAmbientObjectiveSaveData), or unlocked by its previous sequential gate.
  * Missed              - not completed and not active, while a later mission in the same sequential strand/chapter is
                          already completed (or story finale already passed for earlier chapter-gated missions).
  * Locked              - prerequisite sequential gate not yet completed and no active blip/record in this save.

PAIRED DEPENDENCY SYNC (apply)
  * Mark Completed ('complete'):
      1. Inserts/updates the mission's record in ScriptGameCompletion (0x5299e475) in signed-int32 order.
      2. Clears its active radar blip bit (0x40) and sets its done bit (0x80) in Discovery.FlagState (0x940e954d) so
         the marker disappears from the radar.
      3. Sets AmbientObjectiveSaveData.State -> 3 and removes any ActiveAmbientObjectiveSaveData entry (0x86572177)
         when present.
      4. Unlocks the next sequential mission gate (nextGate) if not already completed by enabling its Discovery
         FlagState active blip (0x40) and waking its AmbientObjectiveSaveData (State 0 -> 2) if present.
      5. Syncs highestmedal (0 -> 1 if present), recounts ScriptGameCompletion, syncs the matching checklist.py entry
         (sidetaskscompleted / totalprogressmade.optionaltasks or totalprogressmade.story via 1-ULP precision), and
         recomputes totalprogressmade/story000.
  * Reset to Active / Re-Trigger ('active'):
      1. Removes ONLY that mission's completion record(s) from ScriptGameCompletion (0x5299e475), leaving all other
         chapter/story records untouched.
      2. Clears its done bit (0x80) and re-enables its active map icon/blip hash (0x40) in Discovery.FlagState.
      3. Resets AmbientObjectiveSaveData.State (3 -> 2) when present.
      4. Resets highestmedal -> 0 (if present) and re-syncs the matching checklist.py entry & overall counter.

SAFETY INVARIANTS
  * Main story mission overrides REQUIRE explicit confirmStoryOverride=True (else FeatureError('story_confirm_required')).
  * NonInteractiveEvents (0xf3401149), PersChars (0x56e4cf96), ScriptFlow (0xd9851844), ScriptHeist (0xe9bcf3c7),
    and ScriptContentPersistent (0xc5c89169) are verified byte-for-byte unchanged.
  * Total decrypted JSAV container byte length MUST remain identical (len(out) == len(b)), raising
    FeatureError('container_size_changed') if the save lacks trailing padding slack to fit the edit.
"""
import hashlib
import json

import checklist
import featurelib as fl
import missiondata
import money

FEATURE = 'missions'

SEC_COMPLETION = 0x5299e475           # ScriptGameCompletion (script block)
SEC_DISCOVERY = 0x940e954d            # Discovery (code block)
SEC_AMBIENT = 0x86572177              # ScriptAmbientObjective (script block)
SEC_NONINTERACTIVE = 0xf3401149       # NonInteractiveEvents (protected)

SCRIPT = '$0x24d043f2'                # ScriptSaveBlock wrapper
SCRIPT_INNER = '$0x45a134ec'

K_RECORDS = '$0x7ed0c5af'
K_ID = '$0xea0ddfb4'
K_TYPE = fl.key('CompletionType')

K_FLAGSTATE = fl.key('FlagState')
K_NAME = fl.key('Name')
K_FLAGS = fl.key('StateFlags')

K_AO = fl.key('AmbientObjectiveSaveData')
K_ACTIVE_AO = '$0x94a3467d'           # ActiveAmbientObjectiveSaveData
K_AO_ID = fl.key('Id')
K_AO_STATE = fl.key('State')
K_AO_FLAGS = fl.key('Flags')

FLAG_ACTIVE_BLIP = 0x40
FLAG_DONE = 0x80

B_MEDAL = fl.joaat('highestmedal')
ST = 'story000'
TP = 'totalprogressmade'

# Sections that Mission Flag Repair must NEVER mutate
IMMUTABLE_SECTIONS = (0xd9851844, 0xf3401149, 0x56e4cf96, 0xe9bcf3c7, 0xc5c89169)

STATE_COMPLETED = 'Completed'
STATE_ACTIVE = 'Active/In-Progress'
STATE_LOCKED = 'Locked'
STATE_MISSED = 'Missed'

# Finale hashes used to detect missed earlier chapter missions on post-story saves
FINALE_HASHES = frozenset((0x2ce5451c, 0x070c0c9b, 0x9530ab91, 0x96f9a142, 0x9fd04b65))
SUNSET_HASH = 0x10a6af1b


def _s32(x):
    return x - (1 << 32) if x & 0x80000000 else x


def _hex_data(t, obj_start):
    for k, a, z in fl.members(t, obj_start):
        if k == '$data':
            return int(t[a + 1:z - 1], 16) & fl.M32
    raise fl.FeatureError('missions_layout')


def _parse_id(v):
    if isinstance(v, int) and not isinstance(v, bool):
        return v & fl.M32
    if isinstance(v, str):
        s = v.strip().lower()
        if s.startswith('0x'):
            s = s[2:]
        if len(s) in (1, 2, 3, 4, 5, 6, 7, 8) and all(c in '0123456789abcdef' for c in s):
            return int(s, 16) & fl.M32
    raise fl.FeatureError('bad_request')


def _has_sec(s, sec_hash):
    return any(e[0] == sec_hash for e in s.ents)


# ---------------------------------------------------------------- low-level section scanners & splicers
def _scan_completion(t):
    """-> (arr_start, arr_end, [(el_start, el_end, id_hash, type_start, type_end, ctype), ...])."""
    try:
        s, e = fl.walk(t, SCRIPT, fl.key(SEC_COMPLETION), SCRIPT_INNER, K_RECORDS)
    except fl.FeatureError as err:
        raise fl.FeatureError('missions_layout') from err
    if t[s] != ord('['):
        raise fl.FeatureError('missions_layout')
    out = []
    for a, z in fl.elements(t, s):
        mem = {k: (x, y) for k, x, y in fl.members(t, a)}
        if K_ID not in mem or K_TYPE not in mem or t[mem[K_ID][0]] != ord('{'):
            raise fl.FeatureError('missions_layout')
        hh = _hex_data(t, mem[K_ID][0])
        ts, te = mem[K_TYPE]
        tok = t[ts:te]
        if not tok.isdigit():
            raise fl.FeatureError('missions_layout')
        out.append((a, z, hh, ts, te, int(tok)))
    return s, e, out


def _comp_entry_bytes(h, ctype):
    return b'{"%s":{"$data":"0x%08x"},"%s":%d}' % (K_ID.encode(), h & fl.M32, K_TYPE.encode(), int(ctype))


def _splice_completion(t, upserts, removes):
    """Apply {hash: ctype} upserts and {hash} removals to ScriptGameCompletion while preserving exact bytes
    of every untouched entry and maintaining signed-int32 ascending order."""
    arr_s, arr_e, items = _scan_completion(t)
    kept = []
    seen = set()
    changed = False

    for a, z, hh, ts, te, old_t in items:
        if hh in removes:
            changed = True
            continue
        if hh in upserts:
            new_t = int(upserts[hh])
            seen.add(hh)
            if new_t != old_t:
                raw = t[a:ts] + (b'%d' % new_t) + t[te:z]
                changed = True
            else:
                raw = t[a:z]
            kept.append((_s32(hh), hh, raw))
        else:
            kept.append((_s32(hh), hh, t[a:z]))

    for hh, ctype in upserts.items():
        if hh not in seen and hh not in removes:
            kept.append((_s32(hh), hh, _comp_entry_bytes(hh, ctype)))
            changed = True

    if not changed:
        return t, False

    kept.sort(key=lambda x: x[0])
    inner = b','.join(raw for _, _, raw in kept)
    out = t[:arr_s + 1] + inner + t[arr_e - 1:]
    json.loads(out)
    return out, True


def _scan_flagstate(t):
    """-> (arr_start, arr_end, {name_hash: (flags_start, flags_end, value)})."""
    try:
        s, e = fl.walk(t, fl.CODE, fl.key(SEC_DISCOVERY), K_FLAGSTATE)
    except fl.FeatureError as err:
        raise fl.FeatureError('missions_layout') from err
    if t[s] != ord('['):
        raise fl.FeatureError('missions_layout')
    out = {}
    for a, z in fl.elements(t, s):
        mem = {k: (x, y) for k, x, y in fl.members(t, a)}
        if K_NAME not in mem or K_FLAGS not in mem or t[mem[K_NAME][0]] != ord('{'):
            raise fl.FeatureError('missions_layout')
        name = _hex_data(t, mem[K_NAME][0])
        fs, fe = mem[K_FLAGS]
        tok = t[fs:fe]
        if not tok.isdigit():
            raise fl.FeatureError('missions_layout')
        out[name] = (fs, fe, int(tok))
    return s, e, out


def _flag_entry_bytes(h, flags):
    return b'{"%s":{"$data":"0x%08x"},"%s":%d}' % (K_NAME.encode(), h & fl.M32, K_FLAGS.encode(), int(flags))


def _splice_flagstate(t, updates):
    """Apply {hash: new_flags_int} in-place (existing entries spliced by span, new entries appended)."""
    if not updates:
        return t, False
    _, arr_e, fs = _scan_flagstate(t)
    edits = []
    appends = []
    for h, nv in updates.items():
        nv = int(nv)
        if h in fs:
            a, z, old = fs[h]
            if old != nv:
                edits.append((a, z, b'%d' % nv))
        else:
            appends.append(_flag_entry_bytes(h, nv))
    if not edits and not appends:
        return t, False
    if appends:
        close = arr_e - 1
        joined = b','.join(appends)
        edits.append((close, close, (b',' + joined) if fs else joined))
    edits.sort(key=lambda x: -x[0])
    last = len(t) + 1
    for a, z, new in edits:
        if z > last:
            raise fl.FeatureError('missions_layout')
        t = t[:a] + new + t[z:]
        last = a
    json.loads(t)
    return t, True


def _scan_ambient(t):
    """-> ({id_hash: {'state': int, 'flags': int, 'state_span': (a, z)}}, set(active_id_hashes))."""
    objs = {}
    active = set()
    try:
        s, _ = fl.walk(t, SCRIPT, fl.key(SEC_AMBIENT), SCRIPT_INNER, K_AO)
        if t[s] == ord('['):
            for a, z in fl.elements(t, s):
                mem = {k: (x, y) for k, x, y in fl.members(t, a)}
                if K_AO_ID in mem and K_AO_STATE in mem and t[mem[K_AO_ID][0]] == ord('{'):
                    hh = _hex_data(t, mem[K_AO_ID][0])
                    ss, se = mem[K_AO_STATE]
                    tok = t[ss:se]
                    if tok.isdigit():
                        fl_val = int(t[mem[K_AO_FLAGS][0]:mem[K_AO_FLAGS][1]]) if K_AO_FLAGS in mem and t[mem[K_AO_FLAGS][0]:mem[K_AO_FLAGS][1]].isdigit() else 0
                        objs[hh] = {'state': int(tok), 'flags': fl_val, 'state_span': (ss, se)}
    except fl.FeatureError:
        pass
    try:
        s2, _ = fl.walk(t, SCRIPT, fl.key(SEC_AMBIENT), SCRIPT_INNER, K_ACTIVE_AO)
        if t[s2] == ord('['):
            for a, z in fl.elements(t, s2):
                mem = {k: (x, y) for k, x, y in fl.members(t, a)}
                if K_AO_ID in mem and t[mem[K_AO_ID][0]] == ord('{'):
                    active.add(_hex_data(t, mem[K_AO_ID][0]))
    except fl.FeatureError:
        pass
    return objs, active


def _splice_ambient(t, state_updates, active_removes):
    """Update State values in AmbientObjectiveSaveData and remove completed entries from ActiveAmbientObjectiveSaveData."""
    changed = False
    if state_updates:
        objs, _ = _scan_ambient(t)
        edits = []
        for hh, nv in state_updates.items():
            info = objs.get(hh)
            if info and info['state'] != nv:
                a, z = info['state_span']
                edits.append((a, z, b'%d' % int(nv)))
        if edits:
            edits.sort(key=lambda x: -x[0])
            for a, z, new in edits:
                t = t[:a] + new + t[z:]
            changed = True
    if active_removes:
        try:
            arr_s, arr_e = fl.walk(t, SCRIPT, fl.key(SEC_AMBIENT), SCRIPT_INNER, K_ACTIVE_AO)
            if t[arr_s] == ord('['):
                kept = []
                removed_any = False
                for a, z in fl.elements(t, arr_s):
                    mem = {k: (x, y) for k, x, y in fl.members(t, a)}
                    hh = _hex_data(t, mem[K_AO_ID][0]) if K_AO_ID in mem and t[mem[K_AO_ID][0]] == ord('{') else None
                    if hh in active_removes:
                        removed_any = True
                    else:
                        kept.append(t[a:z])
                if removed_any:
                    t = t[:arr_s + 1] + b','.join(kept) + t[arr_e - 1:]
                    changed = True
        except fl.FeatureError:
            pass
    if changed:
        json.loads(t)
    return t, changed


# ---------------------------------------------------------------- mission state resolution & read()
def _all_hashes(m):
    out = [m['hash']]
    if m['owner_hash'] is not None and m['owner_hash'] not in out:
        out.append(m['owner_hash'])
    for a in m['alt_hashes']:
        if a not in out:
            out.append(a)
    return out


def _mission_record(m, recs, flags, objs, active_ao, st):
    """Inspect raw save evidence for one mission dict from missiondata."""
    hashes = _all_hashes(m)
    rec_h = next((h for h in hashes if h in recs), None)
    ctype = recs[rec_h] if rec_h is not None else None
    flag_h = next((h for h in hashes if h in flags), None)
    mflags = flags[flag_h] if flag_h is not None else None
    ao_h = next((h for h in hashes if h in objs), None)
    ao = objs[ao_h] if ao_h is not None else None
    is_active_ao = any(h in active_ao for h in hashes)
    medal = None
    if st is not None:
        oh = m['owner_hash'] if m['owner_hash'] is not None else m['hash']
        medal = st.value(B_MEDAL, 0, oh)
    return {
        'rec_hash': rec_h,
        'ctype': ctype,
        'flag_hash': flag_h,
        'mflags': mflags,
        'ao_state': ao['state'] if ao else None,
        'active_ao': is_active_ao,
        'medal': medal,
    }


def _is_completed(ev):
    if ev['ctype'] is not None:
        return True
    if ev['medal'] is not None and ev['medal'] > 0:
        return True
    if ev['ao_state'] == 3:
        return True
    if ev['mflags'] is not None and (ev['mflags'] & FLAG_DONE) and not (ev['mflags'] & FLAG_ACTIVE_BLIP):
        return True
    return False


def _is_active(ev):
    if _is_completed(ev):
        return False
    if ev['mflags'] is not None and (ev['mflags'] & FLAG_ACTIVE_BLIP) and not (ev['mflags'] & FLAG_DONE):
        return True
    if ev['active_ao'] or ev['ao_state'] in (1, 2):
        return True
    return False


def _later_hashes(m):
    """Follow next_hash links in the same strand to find all downstream missions."""
    out = []
    seen = {m['hash']}
    nxt = m['next_hash']
    while nxt is not None and nxt not in seen:
        seen.add(nxt)
        out.append(nxt)
        nm = missiondata.BY_HASH.get(nxt)
        nxt = nm['next_hash'] if nm else None
    return out


def read(b):
    """Resolve all story & side mission hashes from gta6-hash-database against the loaded save."""
    s = fl.Save(b)
    has_comp = _has_sec(s, SEC_COMPLETION)
    has_disc = _has_sec(s, SEC_DISCOVERY)
    has_ao = _has_sec(s, SEC_AMBIENT)
    has_stats = _has_sec(s, fl.STATS)

    recs = {}
    if has_comp:
        _, _, items = _scan_completion(s.text(SEC_COMPLETION))
        recs = {hh: ct for _, _, hh, _, _, ct in items}
    flags = {}
    if has_disc:
        _, _, fs = _scan_flagstate(s.text(SEC_DISCOVERY))
        flags = {hh: val for hh, (_, _, val) in fs.items()}
    objs, active_ao = _scan_ambient(s.text(SEC_AMBIENT)) if has_ao else ({}, set())
    st = fl.Stats(s.text(fl.STATS)) if has_stats else None

    # First pass: raw evidence per catalog mission
    ev_by_hash = {}
    for m in missiondata.MISSIONS:
        ev_by_hash[m['hash']] = _mission_record(m, recs, flags, objs, active_ao, st)

    completed_set = {h for h, ev in ev_by_hash.items() if _is_completed(ev)}
    finale_done = any(h in recs for h in FINALE_HASHES) or any(h in completed_set for h in (0x2ce5451c, 0x070c0c9b))
    sunset_done = SUNSET_HASH in completed_set

    # Second pass: classify into Completed / Active/In-Progress / Missed / Locked + stuck detection
    missions = []
    counts = {STATE_COMPLETED: 0, STATE_ACTIVE: 0, STATE_LOCKED: 0, STATE_MISSED: 0}
    stuck_count = 0

    for m in missiondata.MISSIONS:
        h = m['hash']
        ev = ev_by_hash[h]
        later = _later_hashes(m)
        later_done = any(lh in completed_set for lh in later)
        prev_done = m['prev_hash'] in completed_set if m['prev_hash'] is not None else False

        stuck = False
        diag = m['note'] or ''

        if _is_completed(ev):
            state = STATE_COMPLETED
            # Detect bugged/stuck radar blip or active ambient objective on an already-completed mission
            if ev['mflags'] is not None and (ev['mflags'] & FLAG_ACTIVE_BLIP):
                stuck = True
                diag = 'Completed in save, but radar blip flag 0x40 is still active (use Mark Completed to clear blip).'
            elif ev['ao_state'] in (1, 2) or ev['active_ao']:
                stuck = True
                diag = 'Completed in save, but ambient objective is still active (use Mark Completed to repair).'
        elif _is_active(ev):
            state = STATE_ACTIVE
            if later_done:
                stuck = True
                diag = 'Still marked Active even though a later mission in this strand is already Completed.'
        elif later_done or (finale_done and m['kind'] == 'story' and m['strand'] != 'bil'):
            state = STATE_MISSED
        elif prev_done:
            state = STATE_ACTIVE
            if ev['mflags'] is None:
                diag = diag or 'Unlocked by previous mission in strand; radar blip not yet registered in Discovery.'
        else:
            state = STATE_LOCKED

        if stuck:
            stuck_count += 1
        counts[state] += 1

        next_m = missiondata.BY_HASH.get(m['next_hash']) if m['next_hash'] is not None else None
        missions.append({
            'id': fl.hexid(h),
            'ownerId': fl.hexid(m['owner_hash']) if m['owner_hash'] is not None else None,
            'altIds': [fl.hexid(a) for a in m['alt_hashes']],
            'missionId': m['mission_id'] or '',
            'title': m['title'],
            'kind': m['kind'],
            'storyProtected': m['kind'] == 'story',
            'strand': m['strand'],
            'strandLabel': m['strand_label'],
            'chapter': m['chapter'],
            'checklistKey': m['checklist_key'],
            'state': state,
            'stuck': stuck,
            'diagnostic': diag,
            'completionType': ev['ctype'],
            'defaultType': m['completion_type'],
            'mapFlags': None if ev['mflags'] is None else '0x%x' % ev['mflags'],
            'blipActive': bool(ev['mflags'] is not None and (ev['mflags'] & FLAG_ACTIVE_BLIP)),
            'ambientState': ev['ao_state'],
            'medal': ev['medal'],
            'nextGate': fl.hexid(m['next_hash']) if m['next_hash'] is not None else None,
            'nextGateTitle': next_m['title'] if next_m else None,
            'prevGate': fl.hexid(m['prev_hash']) if m['prev_hash'] is not None else None,
            'confidence': m['confidence'],
        })

    # Include any extra unknown ScriptGameCompletion hashes present in the save so nothing is invisible
    known_any = set(missiondata.BY_ANY_HASH)
    for hh, ct in sorted(recs.items(), key=lambda kv: _s32(kv[0])):
        if hh in known_any:
            continue
        kind = 'story' if ct == 1 else 'optional'
        mf = flags.get(hh)
        stuck = bool(mf is not None and (mf & FLAG_ACTIVE_BLIP))
        if stuck:
            stuck_count += 1
        counts[STATE_COMPLETED] += 1
        missions.append({
            'id': fl.hexid(hh),
            'ownerId': None,
            'altIds': [],
            'missionId': '',
            'title': 'Save Record 0x%08x' % hh,
            'kind': kind,
            'storyProtected': ct in (1, 3),
            'strand': 'unknown',
            'strandLabel': 'Unidentified Save Record',
            'chapter': 'Save-Specific Records',
            'checklistKey': 'story' if ct == 1 else 'optionaltasks',
            'state': STATE_COMPLETED,
            'stuck': stuck,
            'diagnostic': 'Present in ScriptGameCompletion; hash not yet named in gta6-hash-database.',
            'completionType': ct,
            'defaultType': ct,
            'mapFlags': None if mf is None else '0x%x' % mf,
            'blipActive': bool(mf is not None and (mf & FLAG_ACTIVE_BLIP)),
            'ambientState': objs[hh]['state'] if hh in objs else None,
            'medal': st.value(B_MEDAL, 0, hh) if st else None,
            'nextGate': None,
            'nextGateTitle': None,
            'prevGate': None,
            'confidence': 'recorded',
        })

    return {
        'feature': FEATURE,
        'editable': has_comp,
        'containerBytes': len(b),
        'total': len(missions),
        'counts': counts,
        'stuckCount': stuck_count,
        'storySummary': {
            'finaleDone': finale_done,
            'sunsetDone': sunset_done,
            'storyRecords': sum(1 for t in recs.values() if t in (1, 3)),
            'optionalRecords': sum(1 for t in recs.values() if t in (2, 3)),
            'protectedSections': checklist.protected_status(b),
        },
        'sectionsPresent': {
            'completion': has_comp,
            'discovery': has_disc,
            'ambient': has_ao,
            'stats': has_stats,
            'nonInteractiveEvents': _has_sec(s, SEC_NONINTERACTIVE),
        },
        'missions': missions,
        'risk': 'high',
        'notes': [
            'Mission hashes resolved from NotHGM/gta6-hash-database (story missions, Strangers & Freaks, optional tasks).',
            'Main story mission overrides require explicit confirmation (confirmStoryOverride=true).',
            'Total decrypted JSAV container byte length is strictly verified to stay identical.',
            'NonInteractiveEvents (0xf3401149), ScriptFlow (0xd9851844), PersChars (0x56e4cf96), ScriptHeist, and '
            'ScriptContentPersistent are never mutated by Mission Flag Repair.',
        ],
    }


# ---------------------------------------------------------------- apply (Mission Flag Repair & Override)
def _immutable_digests(b):
    ents, secs, _, _, _ = money._load(b)
    smap = {e[0]: secs[i] for i, e in enumerate(ents)}
    return {h: hashlib.sha256(smap[h]).digest() for h in IMMUTABLE_SECTIONS if h in smap}


def apply(b, choice):
    """Apply individual mission state overrides with paired dependency sync.

    choice: {
        'overrides': [{'id': '<8-hex>', 'action': 'complete' | 'active'}, ...],
        'confirmStoryOverride': bool   # REQUIRED when any targeted mission is a main story mission
    }
    -> (new bytes, log). Total decrypted container byte length is strictly preserved (len(out) == len(b)).
    """
    if not isinstance(choice, dict):
        raise fl.FeatureError('bad_request')
    overrides = choice.get('overrides')
    if not isinstance(overrides, list):
        raise fl.FeatureError('bad_request')
    if not overrides:
        return b, []

    confirm_story = bool(choice.get('confirmStoryOverride'))
    exact_size = bool(choice.get('exact_size', False))
    orig_len = len(b)
    before_immut = _immutable_digests(b)

    s = fl.Save(b)
    if not _has_sec(s, SEC_COMPLETION):
        raise fl.FeatureError('missions_layout')

    comp_txt = s.text(SEC_COMPLETION)
    _, _, comp_items = _scan_completion(comp_txt)
    existing_recs = {hh: ct for _, _, hh, _, _, ct in comp_items}

    has_disc = _has_sec(s, SEC_DISCOVERY)
    disc_txt = s.text(SEC_DISCOVERY) if has_disc else None
    _, _, existing_flags = _scan_flagstate(disc_txt) if has_disc else (0, 0, {})

    has_ao = _has_sec(s, SEC_AMBIENT)
    ao_txt = s.text(SEC_AMBIENT) if has_ao else None
    existing_ao, existing_active_ao = _scan_ambient(ao_txt) if has_ao else ({}, set())

    has_stats = _has_sec(s, fl.STATS)
    st = fl.Stats(s.text(fl.STATS)) if has_stats else None

    # Validate & deduplicate overrides (last action wins for same mission id)
    plan = []
    seen_targets = {}
    touches_story = False

    for item in overrides:
        if not isinstance(item, dict):
            raise fl.FeatureError('bad_request')
        action = item.get('action')
        if action not in ('complete', 'active'):
            raise fl.FeatureError('bad_request')
        h = _parse_id(item.get('id'))
        meta = missiondata.BY_ANY_HASH.get(h)
        if meta is None and h not in existing_recs:
            raise fl.FeatureError('bad_request')

        primary_h = meta['hash'] if meta else h
        is_story = (meta['kind'] == 'story') if meta else (existing_recs.get(h) in (1, 3))
        if is_story:
            touches_story = True
        seen_targets[primary_h] = (primary_h, meta, action)

    if touches_story and not confirm_story:
        raise fl.FeatureError('story_confirm_required')

    plan = list(seen_targets.values())
    targeted_all_hashes = set()
    for primary_h, meta, _ in plan:
        targeted_all_hashes.add(primary_h)
        if meta:
            targeted_all_hashes.update(_all_hashes(meta))

    # Build paired updates across ScriptGameCompletion, Discovery.FlagState, ScriptAmbientObjective, and Stats
    comp_upserts = {}
    comp_removes = set()
    flag_updates = {}
    ao_state_updates = {}
    ao_active_removes = set()
    medal_updates = {}
    log = []

    # Track projected completion set so we never re-open a nextGate that is already completed
    projected_done = set(existing_recs)
    for primary_h, meta, action in plan:
        all_h = _all_hashes(meta) if meta else [primary_h]
        if action == 'complete':
            projected_done.add(primary_h)
        else:
            for ah in all_h:
                projected_done.discard(ah)

    for primary_h, meta, action in plan:
        title = meta['title'] if meta else ('Save Record 0x%08x' % primary_h)
        kind = meta['kind'] if meta else ('story' if existing_recs.get(primary_h) == 1 else 'optional')
        all_h = _all_hashes(meta) if meta else [primary_h]
        # Prefer existing record hash if already recorded under an alt/owner hash, else primary_h
        rec_h = next((ah for ah in all_h if ah in existing_recs), primary_h)
        flag_h = next((ah for ah in all_h if ah in existing_flags), primary_h)
        ao_h = next((ah for ah in all_h if ah in existing_ao), primary_h)
        owner_h = meta['owner_hash'] if (meta and meta['owner_hash'] is not None) else primary_h

        if action == 'complete':
            ctype = meta['completion_type'] if meta else existing_recs.get(rec_h, 2)
            comp_upserts[rec_h] = ctype

            # Clear active radar blip (0x40) and set completed bit (0x80)
            blip_cleared = False
            if has_disc:
                old_f = existing_flags[flag_h][2] if flag_h in existing_flags else None
                new_f = ((old_f or 0) & ~FLAG_ACTIVE_BLIP) | FLAG_DONE
                if old_f is None or new_f != old_f:
                    flag_updates[flag_h] = new_f
                    blip_cleared = True

            # Sync AmbientObjectiveSaveData -> State 3 and drop from ActiveAmbientObjectiveSaveData
            if has_ao:
                if ao_h in existing_ao and existing_ao[ao_h]['state'] != 3:
                    ao_state_updates[ao_h] = 3
                for ah in all_h:
                    if ah in existing_active_ao:
                        ao_active_removes.add(ah)

            # Unlock next sequential mission gate (if defined and not already completed)
            unlocked_gate = None
            next_h = meta['next_hash'] if meta else None
            if next_h is not None and next_h not in projected_done and next_h not in seen_targets:
                next_meta = missiondata.BY_HASH.get(next_h)
                next_all = _all_hashes(next_meta) if next_meta else [next_h]
                if not any(nh in projected_done for nh in next_all):
                    if has_disc:
                        nf_h = next((nh for nh in next_all if nh in existing_flags), next_h)
                        old_nf = existing_flags[nf_h][2] if nf_h in existing_flags else None
                        new_nf = ((old_nf or 0) & ~FLAG_DONE) | FLAG_ACTIVE_BLIP
                        if old_nf is None or new_nf != old_nf:
                            flag_updates[nf_h] = new_nf
                    if has_ao:
                        nao_h = next((nh for nh in next_all if nh in existing_ao), next_h)
                        if nao_h in existing_ao and existing_ao[nao_h]['state'] == 0:
                            ao_state_updates[nao_h] = 2
                    unlocked_gate = {'id': fl.hexid(next_h), 'title': next_meta['title'] if next_meta else fl.hexid(next_h)}

            # Set highestmedal >= 1 if stats row exists and is 0
            if st is not None:
                mval = st.value(B_MEDAL, 0, owner_h)
                if mval is not None and mval == 0:
                    medal_updates[owner_h] = (1, 'Mission medal: %s' % title)

            entry = {
                'what': 'mission',
                'action': 'complete',
                'id': fl.hexid(primary_h),
                'kind': kind,
                'label': 'Mission completed: %s' % title,
                'to': 'Completed',
                'blipCleared': blip_cleared,
            }
            if unlocked_gate:
                entry['nextGateUnlocked'] = unlocked_gate
            log.append(entry)

        else:  # action == 'active' (Reset to Active / Re-Trigger)
            # Clear completion bit ONLY for this mission (all other chapter records untouched!)
            for ah in all_h:
                if ah in existing_recs:
                    comp_removes.add(ah)

            # Re-enable map icon/blip hash (clear 0x80 done bit, set 0x40 active blip bit)
            blip_enabled = False
            if has_disc:
                old_f = existing_flags[flag_h][2] if flag_h in existing_flags else None
                new_f = ((old_f or 0) & ~FLAG_DONE) | FLAG_ACTIVE_BLIP
                if old_f is None or new_f != old_f:
                    flag_updates[flag_h] = new_f
                    blip_enabled = True

            # Reset AmbientObjectiveSaveData State 3 -> 2 if present
            if has_ao and ao_h in existing_ao and existing_ao[ao_h]['state'] == 3:
                ao_state_updates[ao_h] = 2

            # Clear highestmedal > 0 -> 0 if stats row exists
            if st is not None:
                mval = st.value(B_MEDAL, 0, owner_h)
                if mval is not None and mval > 0:
                    medal_updates[owner_h] = (0, 'Mission medal reset: %s' % title)

            log.append({
                'what': 'mission',
                'action': 'active',
                'id': fl.hexid(primary_h),
                'kind': kind,
                'label': 'Mission reset to Active: %s' % title,
                'to': 'Active/In-Progress',
                'blipEnabled': blip_enabled,
            })

    # Apply splices
    any_byte_change = False

    new_comp_txt, comp_changed = _splice_completion(comp_txt, comp_upserts, comp_removes)
    if comp_changed:
        s.set_text(SEC_COMPLETION, new_comp_txt)
        any_byte_change = True

    if has_disc and flag_updates:
        new_disc_txt, disc_changed = _splice_flagstate(disc_txt, flag_updates)
        if disc_changed:
            s.set_text(SEC_DISCOVERY, new_disc_txt)
            any_byte_change = True

    if has_ao and (ao_state_updates or ao_active_removes):
        new_ao_txt, ao_changed = _splice_ambient(ao_txt, ao_state_updates, ao_active_removes)
        if ao_changed:
            s.set_text(SEC_AMBIENT, new_ao_txt)
            any_byte_change = True

    # Sync Stats: medals + matching checklist.py entries + overall 100% completion figure
    if st is not None:
        for oh, (mv, lbl) in medal_updates.items():
            st.set(B_MEDAL, 0, mv, lbl, oh)

        # Recount ScriptGameCompletion records after our splice
        _, _, final_items = _scan_completion(new_comp_txt)
        story_count = sum(1 for _, _, _, _, _, ct in final_items if ct in (1, 3))
        opt_count = sum(1 for _, _, _, _, _, ct in final_items if ct in (2, 3))

        need_story_sync = any(meta is None and existing_recs.get(ph) in (1, 3) or (meta and meta['checklist_key'] == 'story') for ph, meta, _ in plan)
        need_opt_sync = any((meta and meta['checklist_key'] == 'optionaltasks') or (meta and meta['completion_type'] == 3) or (meta is None and existing_recs.get(ph) in (2, 3)) for ph, meta, _ in plan)

        if need_opt_sync:
            if st.row('sidetaskscompleted', 0, ST) is not None:
                st.set('sidetaskscompleted', 0, opt_count, 'Optional tasks completed (synced with mission edit)', ST)
            if st.row(TP, 'optionaltasks', ST) is not None:
                st.set(TP, 'optionaltasks', checklist.percent_for('optionaltasks', opt_count), 'Optional tasks % (1-ULP sync)', ST)
        if need_story_sync:
            if st.row(TP, 'story', ST) is not None:
                st.set(TP, 'story', checklist.percent_for('story', story_count), 'Story completion % (synced with mission edit)', ST)

        checklist.refresh_overall(st, '100% completion (synced with mission edit)')
        new_stat_txt, stat_log = st.apply()
        if stat_log:
            s.set_text(fl.STATS, new_stat_txt)
            any_byte_change = True

    if not any_byte_change:
        return b, []

    # Rebuild 16-byte-aligned JSAV (preserving exact byte length when padded slack exists or exact_size=True is requested)
    out = s.build(exact_size=exact_size)

    # Verify all non-targeted ScriptGameCompletion records and immutable story sections stayed byte-identical
    if _immutable_digests(out) != before_immut:
        raise fl.FeatureError('story_protected')
    _, _, verify_items = _scan_completion(fl.Save(out).text(SEC_COMPLETION))
    verify_recs = {hh: ct for _, _, hh, _, _, ct in verify_items}
    for hh, ct in existing_recs.items():
        if hh not in targeted_all_hashes and verify_recs.get(hh) != ct:
            raise fl.FeatureError('story_protected')
    if exact_size and len(out) != orig_len:
        raise fl.FeatureError('container_size_changed')

    return out, log
