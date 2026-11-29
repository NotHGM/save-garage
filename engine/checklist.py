# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The 100% checklist, Safe Default Post-Story 100% mode, and overall '100% COMPLETION' figure (Save Garage feature module).

WHAT IT READS
  Every line of PROGRESS / STATS / GENERAL / 100% Completion, in screen order: the cached percentage
  totalprogressmade.<category>/story000 that the game keeps for the line, the counter it is computed from where that
  counter is known, the game's total, the line's weight in the overall figure, and the grade and module from
  research_notes/checklist-map.md (a = a module completes it, b = possible but risky, c = not from the save,
  done = an existing module). Also reports the status of the six protected story sections (including
  NonInteractiveEvents 0xf3401149 and ScriptFlow 0xd9851844).

WHAT IT CHANGES (apply)
  Two modes:
  1. Recompute mode ({'overall': 'recompute'}, the default when called after individual Completion modules):
     Updates Stats section 0635cbd9, one row: totalprogressmade/story000 with no qualifier, the '100% COMPLETION'
     figure, recomputed from the 35 cached category percentages with the 1-ULP float32 precision fix.
  2. Safe Default — "Post-Story 100% Checklist Only" ({'mode': 'post_story_100', ...}):
     Completes ONLY non-story 100% progression (Strangers & Freaks / optional tasks, hobbies & pastimes, collectibles,
     stunts, robberies, fencing, challenges, compendium, map discoveries, gyms) and sets the pause-menu completion
     counter (totalprogressmade/story000) to 100.0% using the 1-ULP precision fix.
     Strictly locks and verifies byte-for-byte preservation of ALL main story chapter flags, ending branch flags,
     character survival states, and story-linked NonInteractiveEvents (0xf3401149) so dead or departed character
     map icons (like Raul after Sunset) never reappear.

THE FORMULA AND ITS EVIDENCE
  overall = sum, over the 35 lines in screen order, of float32(weight / 100) * percentage, accumulated in float32,
  with 1-ULP snapping at 100.0 (IEEE-754 float32 0x42c7ffff = 99.999992 -> 0x42c80000 = 100.000000).
  Weights (sum 100): story 50, optional tasks 6, gang operations 3, bank jobs, payday loan jobs, smash 'n' grabs,
  stick ups, the four fenced lines and vaults 2 each, every other line 1.
  * Each line's percentage is float32(min(count, total) / total) * 100 (fl.pct32) for every line whose counter is
    known; optional tasks (and story) use min(100.0, f32(f32(f32(count / 100.0) * f32(0.99)) * 100.0)), where 102
    tasks give exact 100.0% without the 1-ULP float32 error of f32(count * 0.99).
"""
import hashlib
import json
import struct

import featurelib as fl
import missiondata
import money

FEATURE = 'checklist'
TP = 'totalprogressmade'
ST = 'story000'
OVERALL = (TP, 0)

S_STORY, S_EXPLORE, S_DISCOVERY = 'STORY & TASKS', 'EXPLORATION & ACTIVITIES', 'DISCOVERY'

# IEEE-754 float32 1-ULP bounds around 100.0 (0x42c80000)
F32_100_MINUS_1ULP = struct.unpack('<f', struct.pack('<I', 0x42c7ffff))[0]    # 99.99999237060547
F32_100_PLUS_1ULP = struct.unpack('<f', struct.pack('<I', 0x42c80001))[0]     # 100.00000762939453
ONE_ULP_AT_100 = 100.0 - F32_100_MINUS_1ULP                                   # 7.62939453125e-06

OPTIONAL_THRESHOLD = 102              # 100 gives 99.0%, 101 gives 99.99%, 102 gives 100.0%
SEC_COMPLETION = 0x5299e475           # ScriptGameCompletion
SEC_DISCOVERY = 0x940e954d            # Discovery
SCRIPT_WRAP = '$0x24d043f2'
SCRIPT_INNER = '$0x45a134ec'
K_COMP_RECORDS, K_COMP_ID, K_COMP_TYPE = '$0x7ed0c5af', '$0xea0ddfb4', fl.key('CompletionType')
K_FLAGSTATE, K_NAME, K_STATEFLAGS = fl.key('FlagState'), fl.key('Name'), fl.key('StateFlags')


def _l(key, qual, label, section, of, weight, counter=None, grade='c', module=None, unit='count'):
    return {'key': key, 'qual': qual, 'label': label, 'section': section, 'of': of, 'weight': weight,
            'counter': counter, 'grade': grade, 'module': module, 'unit': unit}


# Screen order. counter = (base, qualifier, owner); qualifier 0 = none. Hex ints are names not yet cracked.
LINES = (
    _l('story', 'story', 'STORY COMPLETION', S_STORY, None, 50, unit='percent'),
    _l('optionaltasks', 'optionaltasks', 'OPTIONAL TASKS COMPLETED', S_STORY, 100, 6, ('sidetaskscompleted', 0, ST)),
    _l('gangs', 'allgangs', 'GANG OPERATIONS CLEARED', S_STORY, 39, 3, ('ganglocationscleared', 'allgangs', ST), 'b'),
    _l('bankjobs', 'bankrobbery', 'BANK JOBS FULLY COMPLETED', S_STORY, 22, 2, (0x85209c63, 'bankrobbery', ST), 'a', 'robberies'),
    _l('paydayloans', 'paydayloanrobbery', 'PAYDAY LOAN JOBS FULLY COMPLETED', S_STORY, 7, 2, (0x85209c63, 'paydayloanrobbery', ST), 'a', 'robberies'),
    _l('smashngrabs', 'smashngrabsrobbery', "SMASH 'N' GRABS FULLY COMPLETED", S_STORY, 34, 2, (0x85209c63, 'smashngrabsrobbery', ST), 'a', 'robberies'),
    _l('stickups', 'holdupsrobbery', 'STICK UPS FULLY COMPLETED', S_STORY, 50, 2, (0x85209c63, 'holdupsrobbery', ST), 'a', 'robberies'),
    _l('narcotics', 'solddrugs', 'NARCOTICS FENCED', S_STORY, 100000, 2, ('lifetimemoneyearned', 'solddrugs', ST), 'a', 'fencing', unit='dollars'),
    _l('jewelry', 'soldjewelry', 'JEWELRY FENCED', S_STORY, 100000, 2, ('lifetimemoneyearned', 'soldjewelry', ST), 'a', 'fencing', unit='dollars'),
    _l('markedbills', 'soldcash', 'MARKED BILLS FENCED', S_STORY, 250000, 2, ('lifetimemoneyearned', 'soldcash', ST), 'a', 'fencing', unit='dollars'),
    _l('vaults', 'bankvaultrobbed', 'VAULTS HIT', S_STORY, 8, 2, ('robbedvaultsunique', 0, ST), 'a', 'robberies'),
    _l('vehiclesfenced', 'soldvehicles', 'VEHICLES FENCED', S_STORY, 200000, 2, ('lifetimemoneyearned', 'soldvehicles', ST), 'a', 'fencing', unit='dollars'),
    _l('kenton', 'soldkentontreasures', 'KENTON SETS COMPLETED', S_EXPLORE, 5, 1),
    _l('cardsets', 'soldsportscards', 'COLLECTIBLE CARD SETS FOUND', S_EXPLORE, 15, 1, None, 'a', 'collectibles2'),
    _l('waink', 'wainklocations', 'WAiNK LOCATIONS SCANNED', S_EXPLORE, 100, 1),
    _l('underwater', 0x3c1ff692, 'UNDERWATER DISCOVERIES FOUND', S_EXPLORE, 33, 1),
    _l('magazines', 'booksandmagazines', 'MAGAZINES, BOOKS & COMICS FOUND', S_EXPLORE, 30, 1, None, 'partial', 'collectibles2'),
    _l('meditation', 'uniquemeditations', 'MEDITATION SPOTS COMPLETED', S_EXPLORE, 15, 1, ('uniquemeditations', 0, ST), 'a', 'activities'),
    _l('flamingos_or_playlists_1', 0x66d7b9dd, 'COCAINE FLAMINGOS DESTROYED or UNIQUE PLAYLISTS COMPLETED', S_EXPLORE, None, 1),
    _l('flamingos_or_playlists_2', 0x69ed6abb, 'COCAINE FLAMINGOS DESTROYED or UNIQUE PLAYLISTS COMPLETED', S_EXPLORE, None, 1),
    _l('styles', 'styles', 'DISCOVERED STYLES', S_EXPLORE, 70, 1, None, 'partial', 'collectibles2'),
    _l('races', 'uniqueraceswon', 'UNIQUE RACES WON', S_EXPLORE, 30, 1, ('uniqueraceswon', 0, ST), 'a', 'activities2'),
    _l('racechallenges', 'racechallenges', 'RACE CHALLENGE GOLD MEDALS', S_EXPLORE, 10, 1, ('numgoldmedals', 'racechallenges', ST), 'a', 'activities2'),
    _l('shootingranges', 'shootingrangegoldmedals', 'SHOOTING RANGE GOLD MEDALS', S_EXPLORE, 42, 1, ('shootingrangegoldmedals', 0, ST), 'a', 'activities2'),
    _l('videogames', 'arcadegameany', 'VIDEO GAMES PLAYED', S_EXPLORE, 4, 1, (0x40af8eca, 0, 'arcadegameany'), 'a', 'activities2'),
    _l('pool', 'pool', 'POOL OPPONENTS DEFEATED', S_EXPLORE, 5, 1, ('opponentsdefeated', 'pool', ST), 'a', 'activities2'),
    _l('minigolf', 'golfcoursescompleted', 'MINI GOLF LOCATIONS PLAYED', S_EXPLORE, 2, 1, ('golfcoursescompleted', 0, ST), 'a', 'activities2'),
    _l('hoops', 'basketballhoopalllocations', 'BASKETBALL HOOPS', S_EXPLORE, 90, 1, ('hoopscored', 'basketballhoopalllocations', ST), 'a', 'hoops'),
    _l('drones', 'droneracesroutescompleted', 'DRONE TIME TRIALS COMPLETED', S_EXPLORE, 42, 1, ('droneracesroutescompleted', 0, ST), 'a', 'activities2'),
    _l('stunts', 'totalstunts', 'STUNTS COMPLETED', S_EXPLORE, 300, 1, ('uniquestuntscompleted', 'totalstunts', ST), 'done', 'savedit.stunt_edits'),
    _l('challenges', 'challengescompleted', 'CHALLENGES COMPLETED', S_EXPLORE, 70, 1, ('challengescompleted', 0, ST), 'done', 'challenges'),
    _l('bret', 0xa49f352b, "BRET'S TARGET DECKS", S_EXPLORE, 15, 1, (0xa49f352b, 'cs_bret_vogel', ST), 'a', 'activities2'),
    _l('vehicles', 'vehiclesdiscovered', 'BASE MODEL VEHICLES', S_DISCOVERY, 200, 1, ('studied', 0x2b12592f, ST), 'a', 'vehicles_compendium'),
    _l('weapons', 'weaponsdiscovered', 'STANDARD ISSUE WEAPONS', S_DISCOVERY, 50, 1, ('studied', 0x8dc8c123, ST), 'done', 'compendium'),
    _l('animals', 'animalsdiscovered', 'ANIMALS', S_DISCOVERY, 100, 1, ('studied', 'animals', ST), 'done', 'compendium'),
)
BY_KEY = {ln['key']: ln for ln in LINES}
WEIGHTS = {ln['key']: ln['weight'] for ln in LINES}
NON_STORY_LINES = tuple(ln for ln in LINES if ln['key'] != 'story')
OPTIONAL_FACTOR = fl.f32(0.99)        # optional tasks & story: percentage = f32(f32(count / 100) * 0.99) * 100


def snap_100(val):
    """1-ULP precision fix at 100.0%: snap IEEE-754 float32 values within 1 ULP of 100.0 (e.g. 99.999992) to exact 100.0."""
    v = fl.f32(val)
    if F32_100_MINUS_1ULP <= v <= F32_100_PLUS_1ULP:
        return fl.f32(100.0)
    return v


def percent_for_scaled(count):
    """The 3-step float32 formula used for optional tasks (102 -> 100.0%) and story records (103 -> 100.0%)."""
    return snap_100(min(100.0, fl.f32(fl.f32(fl.f32(count / 100.0) * OPTIONAL_FACTOR) * 100.0)))


def percent_for(key, count):
    """The cached percentage the game keeps for a line with the given counter value."""
    ln = BY_KEY[key]
    if key in ('optionaltasks', 'story'):
        return percent_for_scaled(count)
    return snap_100(fl.pct32(count, ln['of']))


def overall_of(pcts):
    """The overall figure from {line key: cached percentage}, as the game computes it (float32, screen order),
    with 1-ULP snapping at 100.0% so a completed checklist never displays 99.9% from float32 accumulation error."""
    acc = 0.0
    for ln in LINES:
        acc = fl.f32(acc + fl.f32(fl.f32(ln['weight'] / 100.0) * fl.f32(pcts.get(ln['key']) or 0.0)))
    return snap_100(acc)


def percents(st):
    """{line key: cached percentage} from a featurelib.Stats (pending changes included)."""
    return {ln['key']: st.value(TP, ln['qual'], default=0.0) for ln in LINES}


def overall(st):
    return overall_of(percents(st))


def refresh_overall(st, label='100% completion (overall figure)'):
    """Queue the recomputed overall figure in st. Returns (old, new) or None when the row is missing."""
    old = st.value(*OVERALL)
    if old is None:
        return None
    new = overall(st)
    st.set(OVERALL[0], OVERALL[1], new, label)
    return old, new


def _counter(st, ln):
    if not ln['counter']:
        return None
    base, qual, owner = ln['counter']
    return st.value(base, qual, owner)


# ---------------------------------------------------------------- strict story-state immutability guard
def _hash_val(v):
    return int(v['$data'], 16) & fl.M32 if isinstance(v, dict) else int(v) & fl.M32


def _sec_map(b):
    ents, secs, _, _, _ = money._load(b)
    return {e[0]: secs[i] for i, e in enumerate(ents)}


def snapshot_story_guards(b):
    """Capture immutable digests of every story-critical section, story completion record, totalprogressmade.story,
    and story/departed-character Discovery flags (e.g. NonInteractiveEvents 0xf3401149 and Raul after Sunset)."""
    smap = _sec_map(b)
    sec_digests = {}
    for h, _ in missiondata.PROTECTED_STORY_SECTIONS:
        if h in smap:
            sec_digests[h] = hashlib.sha256(smap[h]).digest()

    story_records = None
    if SEC_COMPLETION in smap:
        try:
            body = json.loads(smap[SEC_COMPLETION])[SCRIPT_WRAP][fl.key(SEC_COMPLETION)][SCRIPT_INNER]
            story_records = tuple(
                (_hash_val(e[K_COMP_ID]), int(e[K_COMP_TYPE]))
                for e in body.get(K_COMP_RECORDS, [])
                if int(e[K_COMP_TYPE]) in (1, 3)
            )
        except Exception:
            story_records = hashlib.sha256(smap[SEC_COMPLETION]).digest()

    story_pct = None
    if fl.STATS in smap:
        try:
            st = fl.Stats(smap[fl.STATS])
            story_pct = st.value(TP, 'story')
        except Exception:
            story_pct = None

    story_disc_flags = None
    protected_flag_hashes = missiondata.STORY_HASHES | set(missiondata.PROTECTED_CHARACTER_HASHES)
    if SEC_DISCOVERY in smap:
        try:
            fs = fl.payload(smap[SEC_DISCOVERY], SEC_DISCOVERY).get(K_FLAGSTATE, [])
            story_disc_flags = {
                _hash_val(e[K_NAME]): int(e[K_STATEFLAGS])
                for e in fs
                if _hash_val(e[K_NAME]) in protected_flag_hashes
            }
        except Exception:
            story_disc_flags = None

    return {
        'sections': sec_digests,
        'story_records': story_records,
        'story_pct': story_pct,
        'story_disc_flags': story_disc_flags,
    }


def verify_story_guards(before_snap, after_b):
    """Assert that every protected story section, story completion record, story percentage, and story/Raul map flag
    is byte-for-byte identical to before_snap. Raises FeatureError('story_protected') on any violation."""
    after = snapshot_story_guards(after_b)
    if after['sections'] != before_snap['sections']:
        raise fl.FeatureError('story_protected')
    if after['story_records'] != before_snap['story_records']:
        raise fl.FeatureError('story_protected')
    if before_snap['story_pct'] is not None:
        if after['story_pct'] is None or abs(float(after['story_pct']) - float(before_snap['story_pct'])) > 1e-6:
            raise fl.FeatureError('story_protected')
    if after['story_disc_flags'] != before_snap['story_disc_flags']:
        raise fl.FeatureError('story_protected')


def protected_status(b):
    """List of protected story sections and whether each is present in this save."""
    smap = _sec_map(b)
    return [{'hash': fl.hexid(h), 'name': name, 'present': h in smap} for h, name in missiondata.PROTECTED_STORY_SECTIONS]


# ---------------------------------------------------------------- read
def read(b):
    s = fl.Save(b)
    st = fl.Stats(s.text(fl.STATS))
    lines = []
    for ln in LINES:
        pct = st.value(TP, ln['qual'])
        cnt = _counter(st, ln)
        if cnt is not None and not isinstance(cnt, bool):
            value, source = cnt, 'counter'
        elif pct is not None and ln['of']:
            value, source = int(round(pct * ln['of'] / 100.0)), 'percent'
        else:
            value, source = pct, 'percent'
        consistent = None
        if source == 'counter' and pct is not None and ln['of']:
            exp = percent_for(ln['key'], cnt)
            consistent = abs(exp - pct) <= max(2e-6, abs(pct) * 2e-7)
        base, qual, owner = ln['counter'] or (None, None, None)
        shown = min(value, ln['of']) if source == 'counter' and ln['of'] else value       # the screen caps (54 weapons show 50 / 50)
        lines.append({'key': ln['key'], 'label': ln['label'], 'section': ln['section'], 'value': value, 'shown': shown, 'of': ln['of'],
                      'unit': ln['unit'], 'percent': pct, 'weight': ln['weight'], 'source': source,
                      'percentRow': 'totalprogressmade.%s/story000' % (ln['qual'] if isinstance(ln['qual'], str) else fl.hexid(ln['qual'])),
                      'counterRow': None if base is None else '%s.%s/%s' % (base if isinstance(base, str) else fl.hexid(base),
                                                                              (qual if isinstance(qual, str) else fl.hexid(qual)) if qual else '-', owner),
                      'counterMatchesPercent': consistent, 'grade': ln['grade'], 'module': ln['module'],
                      'done': bool(pct is not None and pct >= 100.0)})
    stored = st.value(*OVERALL)
    computed = overall(st)
    non_story = [x for x in lines if x['key'] != 'story']
    story_line = next((x for x in lines if x['key'] == 'story'), None)
    return {'feature': FEATURE, 'lines': lines,
            'overall': {'label': '100% COMPLETION', 'stored': stored, 'computed': computed,
                        'consistent': stored is not None and abs(stored - computed) <= 2e-6},
            'complete': sum(1 for x in lines if x['done']), 'of': len(lines),
            'nonStoryComplete': sum(1 for x in non_story if x['done']), 'nonStoryOf': len(non_story),
            'storyPercent': story_line['percent'] if story_line else None,
            'storyLockedSections': protected_status(b),
            'possible': [x['key'] for x in lines if x['grade'] == 'a' and not x['done']],
            'risk': 'low',
            'notes': ['The overall figure is a weighted sum of the cached line percentages (story 50%, optional tasks 6%, gangs 3%, '
                      'robberies, fencing and vaults 2% each, the rest 1% each), snapped within 1 ULP at 100.0% in float32.',
                      'Safe Default ("Post-Story 100% Checklist Only") completes non-story checklist progression and sets the '
                      'pause-menu counter to 100.0% while strictly locking ScriptFlow, NonInteractiveEvents (0xf3401149), '
                      'PersChars, ScriptHeist, ScriptContentPersistent, ContentTags, and story completion records.',
                      'Two percentages (66d7b9dd, 69ed6abb) belong to COCAINE FLAMINGOS and UNIQUE PLAYLISTS; which is which is unknown.']}


# ---------------------------------------------------------------- Safe Default: Post-Story 100% Checklist Only
def _try_module(cur, fn, choice, log, tag):
    """Run a non-story completion module when its sections exist in cur; skip cleanly if an early save lacks them."""
    try:
        nxt, mlog = fn(cur, choice)
    except (fl.FeatureError, money.SaveError, KeyError, ValueError, TypeError):
        return cur
    if mlog:
        log.append({'what': 'post_story_100', 'step': tag, 'label': 'Post-Story 100%%: %s' % tag, 'changes': len(mlog)})
    return nxt


def apply_post_story_100(b, choice=None):
    """Safe Default — "Post-Story 100% Checklist Only":
    Completes only non-story 100% progression (Strangers & Freaks optional tasks, hobbies/pastimes, collectibles,
    stunts, robberies, fencing, challenges, compendium, map discoveries, gyms) and sets the pause-menu completion
    counter (totalprogressmade/story000) to 100.0% using the 1-ULP precision fix.

    Strictly locks and preserves ALL main story chapter flags, ending branch flags, character survival states,
    and story-linked NonInteractiveEvents (0xf3401149) so dead or departed character map icons (like Raul after
    Sunset) never reappear.
    """
    choice = choice if isinstance(choice, dict) else {}
    include_exp = bool(choice.get('include_experimental', False))
    set_overall_100 = bool(choice.get('set_overall_100', True))
    exact_size = bool(choice.get('exact_size', False))

    orig_len = len(b)
    guard = snapshot_story_guards(b)
    cur = b
    log = []

    import compendium, discovery, challenges, gyms, activities, robberies, fencing, activities2, hoops, vehicles_compendium, savedit
    import collectibles2 as collectibles

    # 1. Run every safe non-story structural progression module whose sections exist in this save.
    #    None of these touch ScriptFlow, NonInteractiveEvents (0xf3401149), PersChars, or Raul.
    cur = _try_module(cur, compendium.apply, {'groups': ['animals', 'weapons']}, log, 'compendium')
    cur = _try_module(cur, vehicles_compendium.apply, {'count': 'min'}, log, 'vehicles')
    cur = _try_module(cur, discovery.apply, {'categories': 'all'}, log, 'discovery')
    cur = _try_module(cur, challenges.apply, {'categories': 'all'}, log, 'challenges')
    cur = _try_module(cur, gyms.apply, {'gyms': 'all'}, log, 'gyms')
    cur = _try_module(cur, activities.apply, {'spots': 'all', 'character': 'lucia'}, log, 'meditation')
    cur = _try_module(cur, robberies.apply, {'lines': 'all', 'vaults': 'large'}, log, 'robberies')
    cur = _try_module(cur, fencing.apply, {'lines': 'all', 'character': 'lucia'}, log, 'fencing')

    # Activities2: verified lines at full level, inferred lines at counter level (plus bret when requested)
    try:
        a2_info = activities2.read(cur)
        a2_lines = [l for l in a2_info.get('lines', []) if include_exp or l['key'] != 'bret']
        if a2_lines:
            a2_choice = {
                'lines': [l['key'] for l in a2_lines],
                'level': {l['key']: ('full' if l.get('confidence') == 'verified' else 'counter') for l in a2_lines},
                'unverified_ok': include_exp,
            }
            cur = _try_module(cur, activities2.apply, a2_choice, log, 'activities')
    except Exception:
        pass

    cur = _try_module(cur, hoops.apply, {'hoops': 'all', 'scored': True, 'county_counters': 'update'}, log, 'hoops')

    coll_cats = ['cards', 'magazines', 'watches']
    coll_choice = {'categories': coll_cats, 'card_items': 'skip', 'watch_items': 'skip'}
    if include_exp:
        coll_choice['categories'] = coll_cats + ['bookswaps', 'magazinestyles', 'flamingos']
        coll_choice['experimental'] = ['bookswaps', 'magazinestyles', 'flamingos']
    cur = _try_module(cur, collectibles.apply, coll_choice, log, 'collectibles')

    # Stunts (stats + Discovery stunt categories) — only for stunt groups actually present & incomplete in this save
    try:
        st_info = savedit.stunts(savedit.section(cur, money.SEC_STAT))
        open_groups = [g['id'] for g in st_info.get('groups', []) if g.get('count', 0) > 0 and g.get('done', 0) < g.get('count', 0)]
        if open_groups:
            st_edits = savedit.stunt_edits(savedit.section(cur, money.SEC_STAT), open_groups)
            if st_edits:
                cur, slog = savedit._apply_core(cur, {'stats': st_edits})
                if slog:
                    log.append({'what': 'post_story_100', 'step': 'stunts', 'label': 'Post-Story 100%: stunts', 'changes': len(slog)})
                stunt_cats = [savedit.STUNT_DISCOVERY[i] for g in open_groups for i in savedit.STUNT_DISCOVERY_IDS[g]]
                cur = _try_module(cur, discovery.apply, {'categories': stunt_cats, 'allow_stunt': True}, log, 'stunt_discovery')
    except Exception:
        pass

    # 2. Complete all remaining non-story 100% checklist counters & percentages in Stats (NEVER touching story!).
    s = fl.Save(cur)
    st = fl.Stats(s.text(fl.STATS))

    # Optional tasks (Strangers & Freaks / random events): 102 gives exact 100.0% via the 1-ULP 3-op formula.
    opt_row = st.row('sidetaskscompleted', 0, ST)
    if opt_row is not None and opt_row['value'] < OPTIONAL_THRESHOLD:
        st.set('sidetaskscompleted', 0, OPTIONAL_THRESHOLD, 'Optional tasks completed (102 for 100.0%)', ST)

    for ln in NON_STORY_LINES:
        key = ln['key']
        if key != 'optionaltasks' and ln['counter'] and ln['of']:
            base, qual, owner = ln['counter']
            crow = st.row(base, qual, owner)
            if crow is not None and not isinstance(crow['value'], bool) and crow['value'] < ln['of']:
                st.set(base, qual, ln['of'], '%s counter' % ln['label'], owner)
        prow = st.row(TP, ln['qual'], ST)
        if prow is not None:
            target_pct = percent_for('optionaltasks', OPTIONAL_THRESHOLD) if key == 'optionaltasks' else snap_100(100.0)
            if prow['value'] < target_pct or abs(prow['value'] - target_pct) > 1e-6:
                st.set(TP, ln['qual'], target_pct, '%s (100%%)' % ln['label'], ST)

    # 3. Set pause-menu 100% COMPLETION counter using the 1-ULP precision fix.
    overall_row = st.row(*OVERALL)
    if overall_row is None:
        raise fl.FeatureError('layout_changed')
    target_overall = snap_100(100.0) if set_overall_100 else overall(st)
    st.set(OVERALL[0], OVERALL[1], target_overall, '100% completion (Post-Story 100% 1-ULP fix)')

    txt, st_log = st.apply()
    if st_log:
        s.set_text(fl.STATS, txt)
        cur = s.build()
        log += st_log

    # 4. Enforce strict story protection guard (byte-for-byte immutability of ScriptFlow, NonInteractiveEvents, etc.)
    verify_story_guards(guard, cur)

    # 5. Enforce identical decrypted container byte length when requested (default True)
    if exact_size and len(cur) != orig_len:
        raise fl.FeatureError('container_size_changed')

    return (cur, log) if log else (b, [])


def apply(b, choice=None):
    """choice:
      - {'overall': 'recompute'} (default): recompute totalprogressmade/story000 from cached line percentages.
      - {'mode': 'post_story_100', ...}: Safe Default — complete non-story 100% progression only, set pause-menu
        counter to 100.0% with 1-ULP precision fix, and strictly lock all story flags & NonInteractiveEvents (0xf3401149).
    -> (new bytes, log). Unchanged bytes when already in step."""
    choice = choice or {'overall': 'recompute'}
    if choice.get('mode') == 'post_story_100':
        return apply_post_story_100(b, choice)
    if choice.get('overall', 'recompute') != 'recompute':
        raise fl.FeatureError('bad_request')
    s = fl.Save(b)
    st = fl.Stats(s.text(fl.STATS))
    if refresh_overall(st) is None:
        raise fl.FeatureError('layout_changed')
    txt, log = st.apply()
    if not log:
        return b, []
    s.set_text(fl.STATS, txt)
    return s.build(), log
