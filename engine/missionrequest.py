"""Single-save experiment for build 1.0.2.1. No donor files are read.

Targets identified by VISE sdk/include/vise_story.hpp and independently checked
against active command rows in the user's saves. A runtime jump target alone
is insufficient. Only (activation=1, results=0) was observed for these rows.
"""
import json
import featurelib as fl
import missions
import storyfixes as flow

TARGETS = {
    'ft_amuco': (0x941ff956,), 'ft_kmodshp': (0x1f918674,),
    'com_kbos_shop': (0xaa6777d0,), 'com_kbos_colat': (0xbe16ef50,),
    'bil_pick': (0x57992dcc, 0xc86b8cd3),  # both active together
    'mtl_ambul': (0x4d0dd718,), 'ft_motel_shop': (0x2ed28e2c,),
    'up_mlspm': (0x65bff777,), 'bil_motel': (0x54204c4d,),
    'clb_deal': (0xb2150f00,), 'ban_final': (0xb90dd244,),
    'mny_party': (0xa898e844,), 'air_gang': (0xa6757bd6,),
    'air_final': (0xd734a81d,), 'rob_death': (0x905fcffc,),
    'bil_preg': (0xd737bf42,), 'coa_dog': (0x531d79bb,),
    'bil_preci': (0xf729f426,),
}


def inspect_flow(t):
    cs, ns, commands, nodes = flow._lists(t)
    state = json.loads(t)[flow.SCRIPT][fl.key(flow.SEC)][flow.INNER][flow.K_FLOW][flow.K_STATE]
    active = [r[0] for r in commands]
    finished = [r[0] for r in nodes]
    if (state.get('$0x53149a19') != 4099 or not commands or ns <= cs
            or not flow._sorted_unique(active) or not flow._sorted_unique(finished)
            or set(active).intersection(finished) or len({tuple(c[4]) for c in commands}) != 1):
        raise fl.FeatureError('layout_changed')
    return cs, ns, commands, nodes


def options(data):
    try:
        _, _, commands, _ = inspect_flow(fl.Save(data).text(flow.SEC))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, fl.money.SaveError):
        return {}
    active = {r[0] for r in commands}
    return {mid: all(flow._s32(h) in active for h in hashes) for mid, hashes in TARGETS.items()}


def apply(data, mid):
    if not isinstance(mid, str) or mid not in TARGETS:
        raise fl.FeatureError('bad_request')
    save = fl.Save(data)
    before = t = save.text(flow.SEC)
    _, _, cmds, nodes = inspect_flow(t)
    expected = {r[0]: r[1:3] for r in cmds}
    remaining = {r[0] for r in nodes}
    for h in TARGETS[mid]:
        fid = flow._s32(h)
        if fid in expected:
            continue
        cs, ns, _, current = inspect_flow(t)
        if fid in remaining:
            span = next(span for i, span in current if i == fid)
            t = flow._array_without(t, ns, span)
            remaining.remove(fid)
        row = flow._record(cmds[0][4], dict(flow=h, activationCount=1, triggeredResults=0))
        t = flow._array_insert(t, cs, sum(i < fid for i in expected), row)
        expected[fid] = (1, 0)
    if t == before:
        return data, []
    _, _, new, done = inspect_flow(t)
    if {r[0]: r[1:3] for r in new} != expected or {r[0] for r in done} != remaining:
        raise fl.FeatureError('verify_failed')
    def outside(text):
        c, n, _ = flow._spans(text)
        return text[:c], text[fl.value_end(text,c):n], text[fl.value_end(text,n):]
    if outside(before) != outside(t):
        raise fl.FeatureError('verify_failed')
    save.set_text(flow.SEC, t)
    out = save.build()
    if fl.Save(out).secs != save.secs:
        raise fl.FeatureError('verify_failed')
    return out, [dict(what='missionCheckpoint', label='Added active story command',
                      to=missions.BY_ID[mid]['title'])]
