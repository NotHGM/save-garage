# CloudSix - Bitcoin payment verification - GNU GPL v3; see LICENSE.
"""Checks a Bitcoin transaction hash on the public blockchain (mempool.space) for the Send to Xbox/PS5 unlock: the
$4.99 payment to PAY_ADDRESS must be confirmed and pay at least the USD-equivalent (with a small tolerance for price
drift). Reads and writes only DATA/payment.json; no account, no key, nothing about the player is sent anywhere except
the hash to the public explorer."""
import json, re, math, urllib.request, urllib.error

PAY_ADDRESS = 'bc1q7audnw6v6uvlkkulygs8725h96s9zd4nt4stcl'
PRICE_USD = 4.99
MEMPOOL = 'https://mempool.space/api'
UA = 'CloudSix-pay-check'
_STATE = None


def _get_json(url, timeout=12):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _load(data_dir):
    global _STATE
    if _STATE is None:
        try:
            _STATE = json.loads((data_dir / 'payment.json').read_text('utf-8'))
        except Exception:
            _STATE = {}
        if not isinstance(_STATE, dict):
            _STATE = {}
    return _STATE


def _save(data_dir, doc):
    global _STATE
    _STATE = doc
    try:
        (data_dir / 'payment.json').write_text(json.dumps(doc), 'utf-8')
    except Exception:
        pass


def price_usd():
    try:
        v = float((_get_json(MEMPOOL + '/v1/prices') or {}).get('USD') or 0)
        return v if v > 0 else None
    except Exception:
        return None


def status(data_dir):
    d = _load(data_dir)
    return {'paid': bool(d.get('paid')), 'txid': d.get('txid'), 'sats': d.get('sats'),
            'usd': d.get('usd'), 'address': PAY_ADDRESS, 'priceUsd': PRICE_USD}


def paid(data_dir):
    return bool(_load(data_dir).get('paid'))


def verify(data_dir, txid):
    txid = (txid or '').strip().lower()
    if not re.fullmatch(r'[0-9a-f]{64}', txid):
        return {'ok': False, 'reason': 'bad_hash',
                'message': 'That is not a Bitcoin transaction hash. It is 64 letters and numbers (0-9, a-f).'}
    try:
        tx = _get_json(MEMPOOL + '/tx/' + txid)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {'ok': False, 'reason': 'not_found',
                    'message': 'No Bitcoin transaction has that hash yet. Give it a minute after sending, then try again.'}
        return {'ok': False, 'reason': 'network', 'message': 'Could not reach the Bitcoin network to verify. Try again.'}
    except Exception:
        return {'ok': False, 'reason': 'network', 'message': 'Could not reach the Bitcoin network to verify. Try again.'}
    if not (tx.get('status') or {}).get('confirmed'):
        return {'ok': False, 'reason': 'unconfirmed',
                'message': 'That payment is not confirmed on the blockchain yet. Wait for one confirmation, then try again.'}
    sats = 0
    for o in (tx.get('vout') or []):
        if o.get('scriptpubkey_address') == PAY_ADDRESS:
            sats += int(o.get('value') or 0)
    if sats <= 0:
        return {'ok': False, 'reason': 'wrong_address',
                'message': 'That transaction did not pay the CloudSix address. Send $4.99 in Bitcoin to the address above.'}
    price = price_usd()
    usd = round((sats / 1e8) * price, 2) if price else None
    if price:
        need = int(math.ceil(PRICE_USD / price * 1e8))
        if sats < need * 0.9:
            return {'ok': False, 'reason': 'underpaid', 'sats': sats, 'usd': usd,
                    'message': 'That payment is less than $%.2f (%d sats paid, %d sats needed at the current price). '
                               'Send the rest and verify again.' % (PRICE_USD, sats, need)}
    doc = {'paid': True, 'txid': txid, 'sats': sats, 'usd': usd, 'address': PAY_ADDRESS, 'confirmed': True}
    _save(data_dir, doc)
    return {'ok': True, 'txid': txid, 'sats': sats, 'usd': usd,
            'message': 'Payment verified on the Bitcoin blockchain. Sending is unlocked.'}
