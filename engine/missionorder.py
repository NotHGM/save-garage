"""Experimental story order editing. Never synthesize ScriptFlow commands."""
import json
import checklist
import featurelib as fl
import missions
import safehouse
import socialposts as sp
import tasks

# Only infer tags consistent with completion across the local reference saves.
# Party Hard's tag is absent in 15 of 17 completed samples. The cargo ship
# tag never appears, even in the 11 samples with Operation Savage Glory done.
# Only copy those flags from a real checkpoint, never derive them from order.
FLAGS = {
    'int_chase': 0xd5ca3351, 'int_bank': 0xa33185e6, 'bil_fun': 0xbdcf1f58,
    'int_plnsh': 0x17ea551d, 'int_priso': 0x89f544f8, 'mtl_wake': 0xc69b1aa7,
    'mtl_ambul': 0x4955d40c, 'mtl_pain': 0xe5acee13, 'mtl_mont': 0xfe86c6b5,
    'clb_meet': 0xa78e2e2a, 'rob_bank': 0x91b32020, 'ban_final': 0xbd58c8d0,
    'mny_hotel': 0x8f7df0dd, 'mny_kidnp': 0xa4a6b781,
    'air_final': 0x8bc45883, 'bil_confr': 0x69a0a34b,
}
MAIN = [m for m in missions.MISSIONS if not m['optional']]


def apply(data, target):
    if not isinstance(target, str) or target not in [m['id'] for m in MAIN]:
        raise fl.FeatureError('bad_request')
    before = missions.read(data)
    if not before['known']:
        raise fl.FeatureError('layout_changed')
    if before['upNext'] == target:
        return data, []
    save = fl.Save(data)
    st = fl.Stats(save.text(fl.STATS))
    txt = save.text(tasks.SEC_COMPLETION)
    a, z = fl.walk(txt, tasks.SCRIPT, fl.key(tasks.SEC_COMPLETION), tasks.SCRIPT_INNER, tasks.K_RECORDS)
    records = tasks.records(save)
    raw = {h: txt[x:y] for (h, _), (x, y) in zip(records, fl.elements(txt, a))}
    if len(raw) != len(records) or any(t != 1 and h in missions.RECORDS and
            not missions.BY_ID[missions.RECORDS[h]]['optional'] for h, t in records):
        raise fl.FeatureError('layout_changed')
    chapter = missions.BY_ID[target]['chapter']
    desired = {h: c == chapter for h, c in sp.CHAPTER_TAGS.items()}
    desired.update({h: c < chapter for h, c in sp.CHAPTER_DONE_TAGS.items()})
    passed = True
    stats = missions._stats(save)
    for m in MAIN:
        mid = m['id']
        if mid == target:
            passed = False
        if mid in FLAGS:
            desired[FLAGS[mid]] = passed
        for part in m['parts']:
            ids, owner = part['records'], part['owner']
            if passed:
                if missions._part_state(part, raw, stats)[0]:
                    continue
                if ids:
                    h = ids[0]
                    raw[h] = b'{"%s":{"$data":"0x%08x"},"%s":1}' % (tasks.K_ID.encode(), h, tasks.K_TYPE.encode())
                elif not st.set(missions.B_MEDAL, 0, 1, m['title'], owner):
                    raise fl.FeatureError('layout_changed', m['title'])
            else:
                for h in ids:
                    raw.pop(h, None)
                if stats.get(owner, (0, 0))[0]:
                    st.set(missions.B_MEDAL, 0, 0, m['title'], owner)
    rows = b','.join(raw[h] for h in sorted(raw, key=tasks._s32))
    save.set_text(tasks.SEC_COMPLETION, fl.splice(txt, a, z, b'[' + rows + b']'))
    tags = save.text(sp.SEC_TAGS)
    active = set(safehouse._tag_list(tags, list(desired))[2])
    plan = {'tagsOut': [h for h in desired if not desired[h] and h in active],
            'tagsIn': [h for h in desired if desired[h] and h not in active]}
    save.set_text(sp.SEC_TAGS, safehouse._tags_text(tags, plan))
    count = sum(t in (1, 3) for _, t in tasks.records(save))
    if not st.set('totalprogressmade', 'story', tasks.percent_for(count), 'Story') or checklist.refresh_overall(st) is None:
        raise fl.FeatureError('layout_changed')
    save.set_text(fl.STATS, st.apply()[0])
    result = save.build()
    after = missions.read(result)
    if after['upNext'] != target or after['chapter'] != chapter or after['records'] != count:
        raise fl.FeatureError('verify_failed')
    return result, [{'what': 'missionCheckpoint', 'label': 'Experimental story order',
                     'from': missions.BY_ID.get(before['upNext'], {}).get('title', 'Finished'),
                     'to': missions.BY_ID[target]['title']}]
