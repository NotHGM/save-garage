# Save Garage - GNU GPL v3; see LICENSE.
"""Session-only, user-supplied decrypted story checkpoints."""
import secrets
import threading
import json
import struct
from collections import OrderedDict

import featurelib as fl
import missions

MAX_BYTES = 32 * 1024 * 1024
_lock = threading.Lock()
_kept = OrderedDict()


def inspect(data):
    """Validate a decrypted save and report its inferred next story mission."""
    if not isinstance(data, bytes) or not 16 <= len(data) <= MAX_BYTES or data[:4] != b'JSAV':
        raise fl.FeatureError('invalid_checkpoint')
    try:
        count = sum(struct.unpack_from('<II', data, 8))
        if not 0 < count <= (len(data) - 16) // 20:
            raise ValueError('invalid section table')
        end = 16 + count * 20
        hashes = set()
        for i in range(count):
            h, _, _, offset, size = struct.unpack_from('<IIIII', data, 16 + i * 20)
            if h in hashes or offset < end or size == 0 or offset + size > len(data):
                raise ValueError('invalid section')
            json.loads(data[offset:offset + size])
            hashes.add(h)
            end = offset + size
        if 0xd9851844 not in hashes or fl.STATS not in hashes:
            raise ValueError('missing story sections')
        save = fl.Save(data)
        # Reading records and stats also checks the relevant section layout.
        if missions._records(save) is None:
            raise ValueError('unreadable mission records')
        result = missions.read(data)
        if not result['known']:
            raise ValueError('unreadable missions')
    except Exception as exc:
        raise fl.FeatureError('invalid_checkpoint') from exc
    nxt = missions.BY_ID.get(result['upNext'])
    return {'mission': nxt['id'] if nxt else None,
            'title': nxt['title'] if nxt else None,
            'chapter': result['chapter']}


def keep(data, session, header=None):
    info = inspect(data)
    if not session:
        raise fl.FeatureError('selection_changed')
    token = secrets.token_urlsafe(24)
    with _lock:
        _kept[token] = (session, data, header)
        while len(_kept) > 4:
            _kept.popitem(last=False)
    return dict(info, token=token)


def get(token, session, with_header=False):
    if not isinstance(token, str):
        raise fl.FeatureError('invalid_checkpoint')
    with _lock:
        entry = _kept.get(token)
        if not entry or not session or entry[0] != session:
            raise fl.FeatureError('checkpoint_expired')
        return entry[1:] if with_header else entry[1]

# Only the pre-indexed local library is addressable by the page.
def library_dir():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    return root / 'data' / 'mission-planner' / 'library'


def library():
    try:
        return json.loads((library_dir() / 'index.json').read_text('utf8'))
    except (OSError, ValueError):
        return []


def load_entry(key, keys):
    import hashlib
    import re
    import xboxsave
    import storyfixes
    if not re.fullmatch('[a-f0-9]{64}', key):
        raise fl.FeatureError('invalid_checkpoint')
    row = next((r for r in library() if r['id'] == key), None)
    if not row:
        raise fl.FeatureError('invalid_checkpoint')
    try:
        raw = (library_dir() / (key + '.asav')).read_bytes()
        if hashlib.sha256(raw).hexdigest() != key:
            raise fl.FeatureError('invalid_checkpoint')
        data, h = xboxsave.decode(raw, keys)
        flow = fl.Save(data).text(storyfixes.SEC)
        if hashlib.sha256(flow).hexdigest() != row['flow']:
            raise fl.FeatureError('verify_failed')
        return data, {'title': h.title, 'list': h.list_param, 'percent': h.percent}
    except (OSError, xboxsave.XboxSaveError) as exc:
        raise fl.FeatureError('invalid_checkpoint', 'Could not open the library save. Check the file and PC save settings.') from exc


def carry_cash(source, target):
    """Only wallet balances. Do not mix inventory rows or story-dependent accounts."""
    import money
    def wallets(data):
        rows = [r for r in money.scan(data)['items'] if r['kind'] == 'cash']
        if len(rows) != len({r['inv'] for r in rows}) or not rows:
            raise fl.FeatureError('layout_changed', 'Wallets could not be matched.')
        return {r['inv']: r for r in rows}
    old, new = wallets(source), wallets(target)
    if not old.keys() <= new.keys():
        raise fl.FeatureError('layout_changed', 'This checkpoint lacks a matching wallet.')
    changes = [dict(inv=i, idx=new[i]['idx'], value=new[i]['value'], newValue=r['value'])
               for i, r in old.items() if new[i]['value'] != r['value']]
    out = money.patch(target, changes)[0] if changes else target
    after = wallets(out)
    if any(after[i]['value'] != r['value'] for i, r in old.items()):
        raise fl.FeatureError('verify_failed', 'The checkpoint cannot hold the original cash amount.')
    return out
