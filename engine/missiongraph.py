"""Direct story flow editing. Only local JSAV blocks cross the subprocess boundary."""
import json
from pathlib import Path
import subprocess
import shutil
import featurelib as fl
import missions
import money
import storyfixes as flow
import tasks

ROOT = Path(__file__).resolve().with_name('storygraph')
LOCAL = ROOT.parents[1] / 'data' / 'mission-planner'
NODE = Path(shutil.which('node') or '')
BLOCKS = (flow.SEC, tasks.SEC_COMPLETION, 0x8496351d, 0xc5c89169, 0x940e954d, fl.STATS)


def catalog():
    if not NODE.is_file() or not (LOCAL / 'storyflow.json').is_file():
        return {}
    return json.loads((ROOT / 'targets.json').read_text('utf8'))


def offers(data):
    try:
        active = {r[0] & 0xffffffff for r in flow._lists(fl.Save(data).text(flow.SEC))[2]}
        return [mid for mid, ids in catalog().items() if any(int(h, 16) in active for h in ids)]
    except (ValueError, KeyError, TypeError, IndexError, money.SaveError):
        return []


# Menu IDs from the game's list word (bits 8..15), not walkthrough positions.
# The built-in graph covers 16 record hashes. Additional pairs were read from
# the same checkpoint's header and last-completed stat in the supplied library.
EXTRA_INDEX = {
    'f7fabd00': 31, '02a29f45': 41, '0044803f': 67, '125aa80e': 83,
    'c78679a8': 71, '766ee092': 82, '360a9f27': 113, '050f6e37': 95,
    'b55619a6': 100,
}


def menu_label(data, mid=None):
    """Choose a verified label, falling back only to a recorded milestone."""
    if not catalog():
        return None
    table = json.loads((LOCAL / 'storyflow.json').read_text('utf8'))['menuIndex']
    table.update(EXTRA_INDEX)
    index = {}
    for m in missions.MISSIONS:
        for part in m['parts']:
            for record in part['records']:
                key = '%08x' % record
                if key in table:
                    index.setdefault(m['id'], table[key])
    save = fl.Save(data)
    last = fl.Stats(save.text(fl.STATS)).value(0x702d5a0c)
    last_mid = missions.RECORDS.get(last & 0xffffffff) if isinstance(last, int) else None
    if mid is None:
        available = offers(data)
        if 'int_prolo' in available or not available:
            return None
        if len(available) == 1:
            mid = available[0]
    done = {missions.RECORDS.get(k) for k, kind in tasks.records(save) if kind == 1}
    choices = [mid, last_mid] + [m['id'] for m in reversed(missions.MISSIONS) if m['id'] in done]
    for key in choices:
        if key in index and (key != 'int_prolo' or mid == 'int_prolo'):
            return index[key], missions.BY_ID[key]['title']
    return None


def set_index(word, index):
    return (word & ~0xff00) | (index << 8)


def apply(source, mid):
    targets = catalog().get(mid)
    if not targets or mid not in missions.BY_ID:
        raise fl.FeatureError('bad_request', 'This mission has no verified story target.')
    save = fl.Save(source)
    allowed = BLOCKS + ((0xe528fe31, 0xec2a7ce9) if mid == 'mtl_wake' else ())
    texts = {'%08x' % k: save.text(k).decode('utf8') for k in allowed}
    payload = json.dumps(dict(texts=texts, mid=mid)).encode()
    try:
        job = subprocess.run([str(NODE), str(ROOT / 'runner.js')], cwd=ROOT, input=payload,
                             capture_output=True, timeout=60, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        result = json.loads(job.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise fl.FeatureError('bad_request', 'The local story planner could not complete this edit.') from exc
    if 'error' in result:
        raise fl.FeatureError('bad_request', result['error'][:280])
    if result['node'] not in targets or not result['changed'].keys() <= texts.keys():
        raise fl.FeatureError('verify_failed')
    original = list(save.secs)
    for key, text in result['changed'].items():
        save.set_text(int(key, 16), text.encode('utf8'))
    data = money.repad(save.build())
    after = fl.Save(data)
    node = flow._s32(int(result['node'], 16))
    _, _, active, ended = flow._lists(after.text(flow.SEC))
    if node not in {r[0] for r in active} or node in {r[0] for r in ended}:
        raise fl.FeatureError('verify_failed', 'The target did not become available.')
    if any(sec != original[i] and after.ents[i][0] not in allowed for i, sec in enumerate(after.secs)):
        raise fl.FeatureError('verify_failed', 'Unexpected changes outside the story.')
    def side(s):
        return sorted((k, t) for k, t in tasks.records(s) if t != 1)
    if side(fl.Save(source)) != side(after) or money.scan(source)['items'] != money.scan(data)['items']:
        raise fl.FeatureError('verify_failed', 'Side records or balances changed.')
    menu = dict(title=result['label'], percent=result['percent'], list=result['word']['word'],
                preserveIndex=not result['word']['known'], graph=True)
    label = menu_label(data, mid)
    if label:
        index, title = label
        menu.update(title=title, list=set_index(menu['list'], index), preserveIndex=False, selectorTitle=title)
    return data, menu, result['action']

def prison_source(data):
    """Recognize empty prison worlds even after previous spawn edits."""
    import storytransfer as st
    try:
        save = fl.Save(data)
        def block(k):
            return json.loads(save.text(k))[fl.CODE][fl.key(k)]
        empty_characters = block(0x56e4cf96) == {'$0xcb9a5ac1': [], '$0x11aa129d': [], '$0x24447d1b': []}
        empty_cars = block(0x7e56d644) == {'$0x74b31be3': []}
        prison = all(k in save.text(st.RESUME) for k in st.PRISON_IDS)
        no_wallet = not any(item['kind'] in ('cash', 'bank') for item in money.scan(data)['items'])
        return empty_characters and empty_cars and (prison or no_wallet) and all(t == 1 for _, t in tasks.records(save))
    except (ValueError, KeyError, TypeError, IndexError, money.SaveError):
        return False


def recover(source, mid):
    """Rebuild a prison-based copy before planning. Never use on a populated save."""
    import storytransfer as st
    if not prison_source(source) or mid in ('int_prolo', 'int_chase'):
        raise fl.FeatureError('bad_request', 'This save or mission does not need prison recovery.')
    if 'ft_amuco' not in st.presets():
        raise fl.FeatureError('bad_request', 'Import your Gone Fishing recovery data in the local setup tool first.')
    checkpoint, header = st.presets('ft_amuco')
    base = st.carry_inventory(source, checkpoint)
    if any(t != 1 for _, t in tasks.records(fl.Save(base))):
        raise fl.FeatureError('verify_failed', 'Unexpected side progress in recovery checkpoint.')
    result, menu, action = apply(base, mid)
    before, after = fl.Save(source), fl.Save(result)
    if (prison_source(result) or mid not in offers(result) or
            any(after.text(k) != before.text(k) for k in (fl.INVENTORY, money.SEC_LEDGER)) or
            any(k in after.text(st.RESUME) for k in st.PRISON_IDS)):
        raise fl.FeatureError('verify_failed', 'Prison recovery did not pass validation.')
    # Never reuse a prison menu index when no index is known for the new mission.
    menu['list'] |= header['list'] & (0x3ffff if menu['preserveIndex'] else 0x300ff)
    menu.update(preserveIndex=False, recovered=True, title=menu.get('selectorTitle', header['title']))
    return result, menu, action
