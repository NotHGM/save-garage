"""Transfer a game-written story state into an existing local save."""
import json
import checklist
import featurelib as fl
import missionorder
import missions
import safehouse
import socialposts as sp
import storyfixes as flow
import tasks

SPAWN = 0xec2a7ce9
HEIST = 0xe9bcf3c7
RESUME = 0xc99f0815
PED = 0xe528fe31
PRISON_IDS = (b'707a0de9-7d7c-457e-b074-5c54b3437213', b'e95f442d-9d00-41b4-ad4b-a4af46cf6e27')
ZERO_ID = b'00000000-0000-0000-0000-000000000000'
DIRECT = (flow.SEC, SPAWN, HEIST)
PRESET_SECTIONS = (*DIRECT, RESUME, PED)


def transition(old, donor):
    # Only the observed prison pair. Never erase unknown resume identifiers.
    resume = old.text(RESUME)
    if not all(resume.count(k) == 1 for k in PRISON_IDS):
        return
    blank = resume.replace(PRISON_IDS[0], ZERO_ID).replace(PRISON_IDS[1], ZERO_ID)
    require(json.loads(blank) == json.loads(donor.text(RESUME)), 'Unrecognized checkpoint identifiers')
    old.set_text(RESUME, blank)
    ped = old.text(PED)
    for field in ('$0x4e97df33', '$0x0c928991', '$0x1ab99a0d'):
        path = ('$0x7a47cb05', fl.key(PED), field)
        i, j = fl.walk(ped, *path)
        a, b = fl.walk(donor.text(PED), *path)
        ped = fl.splice(ped, i, j, donor.text(PED)[a:b])
    old.set_text(PED, ped)

ALLOWED = {*PRESET_SECTIONS, tasks.SEC_COMPLETION, sp.SEC_TAGS, fl.STATS}
TAGS = set(sp.CHAPTER_TAGS) | set(sp.CHAPTER_DONE_TAGS) | set(missionorder.FLAGS.values()) | {
    0xa4529593, 0xe5e7785f,  # checkpoint evidence only, not inferred from order
    0xd748126d, 0x56bddf05, 0xfb432672, 0x0c5a17bb, 0x2f801260, 0x0f5867bb,
    0xca077eeb, 0x4ab0cc3b, 0xc95e7e5e,
}


def require(ok, detail):
    if not ok:
        raise fl.FeatureError('verify_failed', detail)


def records(save):
    t = save.text(tasks.SEC_COMPLETION)
    a, z = fl.walk(t, tasks.SCRIPT, fl.key(tasks.SEC_COMPLETION), tasks.SCRIPT_INNER, tasks.K_RECORDS)
    pairs = tasks.records(save)
    raw = {h: (typ, t[x:y]) for (h, typ), (x, y) in zip(pairs, fl.elements(t, a))}
    require(len(raw) == len(pairs) and all(t in (1, 2, 3) for _, t in pairs), 'Unexpected mission records')
    return raw, a, z


def merge(source, checkpoint):
    old, donor = fl.Save(source), fl.Save(checkpoint)
    require(source[:8] == checkpoint[:8], 'Different save versions')
    for s in (old, donor):
        flow._lists(s.text(flow.SEC))
    def version(s):
        return json.loads(s.text(flow.SEC))[flow.SCRIPT][fl.key(flow.SEC)][flow.INNER][flow.K_FLOW][flow.K_STATE]['$0x53149a19']
    require(version(old) == version(donor), 'Different story flow versions')
    original = list(old.secs)
    transition(old, donor)
    old_stats, new_stats = missions._stats(old), missions._stats(donor)
    for section in DIRECT:
        old.set_text(section, donor.text(section))

    # Type 3 counts toward both totals. Keep it with the player's side tasks.
    current, a, z = records(old)
    incoming = records(donor)[0]
    kept = {h: v for h, v in current.items() if v[0] != 1}
    main = {h: v for h, v in incoming.items() if v[0] == 1}
    require(not kept.keys() & main.keys(), 'Conflicting story and side task IDs')
    combined = {**kept, **main}
    body = b','.join(combined[h][1] for h in sorted(combined, key=tasks._s32))
    old.set_text(tasks.SEC_COMPLETION, fl.splice(old.text(tasks.SEC_COMPLETION), a, z, b'[' + body + b']'))

    # Change only identified story tags. Preserve unclassified flags and their values.
    def tags(s):
        return set(safehouse._tag_list(s.text(sp.SEC_TAGS), list(TAGS))[2])
    left, right = tags(old), tags(donor)
    plan = {'tagsOut': sorted((left - right) & TAGS), 'tagsIn': sorted((right - left) & TAGS)}
    old.set_text(sp.SEC_TAGS, safehouse._tags_text(old.text(sp.SEC_TAGS), plan))
    st = fl.Stats(old.text(fl.STATS))
    for m in missionorder.MAIN:
        for part in m['parts']:
            owner = part['owner']
            passed = missions._part_state(part, incoming, new_stats)[0]
            medal = old_stats.get(owner, (0, 0))[0]
            if not passed and medal:
                require(st.set(missions.B_MEDAL, 0, 0, m['title'], owner), m['title'])
            elif passed and not medal and not any(h in main for h in part['records']):
                require(st.set(missions.B_MEDAL, 0, new_stats[owner][0], m['title'], owner), m['title'])
    pct = tasks.percent_for(sum(t in (1, 3) for t, _ in combined.values()))
    require(st.set('totalprogressmade', 'story', pct, 'Story') and checklist.refresh_overall(st) is not None, 'Missing progress stats')
    old.set_text(fl.STATS, st.apply()[0])
    result = old.build()
    check = fl.Save(result)
    require(len(check.secs) == len(original) and all(check.secs[i] == sec or old.ents[i][0] in ALLOWED
            for i, sec in enumerate(original)), 'An unrelated save section changed')
    require(all(check.text(h) == donor.text(h) for h in DIRECT), 'Story state did not transfer')
    require(records(check)[0] == combined and tags(check) == (left - TAGS) | (right & TAGS), 'Record mismatch')
    def progress(data):
        d = missions.read(data)
        return d['chapter'], [(m['id'], m['partsDone']) for m in d['missions'] if not m['optional']]
    require(progress(result) == progress(checkpoint), 'Main mission progress mismatch')
    require(abs(missions._percent(check) - pct) < .001, 'Story percentage mismatch')
    return result

# World state is opt-in for bundled presets only. The lower transfer stays unchanged.
WORLD = (*PRESET_SECTIONS, sp.SEC_TAGS,
         0x765fb4e3, 0x56e4cf96, 0x227edfca, 0x5399d3f4, 0xb86613ff,
         0xba7a26ca, 0xe576e2f2, 0xc5c89169, 0xf74954e3, 0x82d20a80,
         0x4d0260c2, 0xd7bab5ff, 0xa59a2a6d, 0xf0e30b1d, 0x1ed95b5e,
         0x56115c7a, 0x20c37cf5, 0x94038a79, 0x96f1a1c3)


def apply_world(source, checkpoint):
    """Use the checkpoint world with the player's remaining sections and merged records."""
    import money
    before, world = fl.Save(source), fl.Save(checkpoint)
    merged = fl.Save(merge(source, checkpoint))
    for section in WORLD:
        merged.set_text(section, world.text(section))
    # A rewind must not retain completion times for future main missions.
    stats = fl.Stats(merged.text(fl.STATS))
    target_records = records(world)[0]
    target_stats = missions._stats(world)
    reset = set()
    for mission in missionorder.MAIN:
        for part in mission['parts']:
            owner = part['owner']
            if not missions._part_state(part, target_records, target_stats)[0] and stats.value(missions.B_TIME, 0, owner):
                require(stats.set(missions.B_TIME, 0, 0, mission['title'], owner), 'Missing completion time')
                reset.add(owner)
    merged.set_text(fl.STATS, stats.apply()[0])
    result = merged.build()
    times = missions._stats(fl.Save(result))
    require(all(times[o][1] == 0 for o in reset), 'Stale mission times')
    after = fl.Save(result)
    for section, *_ in before.ents:
        if section in (fl.STATS, tasks.SEC_COMPLETION):
            continue
        expected = world if section in WORLD else before
        require(after.text(section) == expected.text(section), 'Unexpected world transfer')
    require(money.scan(source)['items'] == money.scan(result)['items'], 'Balance mismatch')
    require(missions.read(result)['upNext'] == missions.read(checkpoint)['upNext'], 'Mission mismatch')
    return result


def carry_inventory(source, checkpoint):
    """Complete a bundled checkpoint with the open save's inventory and balance mirrors."""
    import money
    before, target = fl.Save(source), fl.Save(checkpoint)
    require(source[:8] == checkpoint[:8] and
            [e[:3] for e in before.ents] == [e[:3] for e in target.ents],
            'The save and checkpoint layouts differ')
    personal = (fl.INVENTORY, money.SEC_LEDGER)
    for section in personal:
        require(target.text(section) == b'{}', 'Expected a stripped checkpoint')
        target.set_text(section, before.text(section))
    old, new = money.scan(source), money.scan(target.build())
    for key in ('statBases', 'statStashBase', 'statIds', 'statChars'):
        require(old[key] == new[key], 'The balance tables differ')
    bases = set(old['statBases'].values()) | {old['statStashBase']}
    require(None not in bases and len(bases) == len(money.MONEY_STATS) + 1, 'Missing money statistics')
    rows = [i for i, base in enumerate(old['statIds']) if base in bases]
    require({old['statIds'][i] for i in rows} == bases, 'Missing money rows')
    text = target.text(fl.STATS)
    for i in rows:
        if old['stats'][i] != new['stats'][i]:
            text = money._set(text, money._stat_span(text), i, new['stats'][i], old['stats'][i])
    target.set_text(fl.STATS, text)
    result = money.repad(target.build())
    after, template = fl.Save(result), fl.Save(checkpoint)
    for section, *_ in after.ents:
        if section != fl.STATS:
            expected = before if section in personal else template
            require(after.text(section) == expected.text(section), 'Checkpoint section mismatch')
    final = money.scan(result)
    require(old['items'] == final['items'] and all(old['stats'][i] == final['stats'][i] for i in rows),
            'Money verification failed')
    require(missions.read(result)['upNext'] == missions.read(checkpoint)['upNext'], 'Mission mismatch')
    return result


def presets(mid=None, *, titles=False):
    """Local game checkpoints with inventory and bank ledger removed."""
    import hashlib
    import zipfile
    from pathlib import Path
    try:
        with zipfile.ZipFile(Path(__file__).resolve().parents[1] / 'data' / 'mission-planner' / 'storypresets.zip') as z:
            rows = json.loads(z.read('index.json'))
            if mid is None:
                if titles:
                    return {r['id']: r['menu']['title'] for r in rows if r['id'] in missions.BY_ID}
                return [r['id'] for r in rows if r['id'] in missions.BY_ID]
            row = next(r for r in rows if r['id'] == mid)
            data = z.read(mid + '.bin')
            require(hashlib.sha256(data).hexdigest() == row['sha'] and
                    missions.read(data)['upNext'] == mid, 'Unexpected story preset')
            return data, row['menu']
    except (OSError, ValueError, KeyError, TypeError, StopIteration, zipfile.BadZipFile) as exc:
        if mid is None:
            return []
        raise fl.FeatureError('bad_request', 'Missing story preset') from exc
