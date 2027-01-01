"""Optional, local-only Garlic SaveMgr bridge (pull request #1041 by earthonion, EXPERIMENTAL): a jailbroken PS5's own save
manager opens a GTA VI save for the editor and takes it back. SaveMgr owns all image and second-layer work.

What an Error says is for the player: one of the page's translated texts, and after a new line, where there is more to
say, the console's own words (app.js managerAction)."""
import hashlib
import http.client
import ipaddress
import json
import re
from contextlib import contextmanager
from urllib.parse import urlencode

import gtatitles

MAX_FILE = 16 * 1024 * 1024
ODD = 'Garlic SaveMgr answered with an error.'
OPEN = 'A save is open in SaveMgr already. Close it there first.'
STUCK = 'SaveMgr couldn’t close the save on the PS5. Look at the PS5, then press Retry cleanup.'
NETWORKS = tuple(ipaddress.ip_network(s) for s in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))


class Error(Exception):
    pass


class NoReply(Error):
    """The console may have received the request even though no reply arrived."""


def address(host):
    try:
        ip = ipaddress.IPv4Address(host) if isinstance(host, str) else None
    except ValueError:
        ip = None
    if not ip or not any(ip in net for net in NETWORKS):
        raise Error('Type the PS5’s IP address in your home network, four numbers with dots.')
    return str(ip)


def inner(name):
    if name == 'sdimg_sce_sdmemory':
        return 'memory.dat'
    match = re.fullmatch(r'sdimg_SAVEDATA(SARC[0-9]{4})', name)
    return match.group(1) if match else None


class Client:
    def __init__(self, host):
        self.host = address(host)
        self.transfer = None
        self.mount_path = None

    def request(self, path, body=None, binary=False):
        headers = {'Origin': 'http://%s:8082' % self.host, 'X-Garlic-Local': '1',
                   'Connection': 'close'}
        if self.transfer:
            headers['X-Garlic-Transfer'] = self.transfer
        if body is not None:
            headers['Content-Type'] = 'application/octet-stream'
        conn = http.client.HTTPConnection(self.host, 8082, timeout=18)
        try:
            conn.request('GET' if body is None else 'POST', '/api/' + path, body, headers)
            reply = conn.getresponse()
            if reply.status != 200:
                raise Error(ODD + '\nHTTP %d' % reply.status)
            data = reply.read(MAX_FILE + 1)
            if not data or len(data) > MAX_FILE:
                raise Error(ODD + '\nempty or too big')
            if binary and reply.headers.get_content_type() == 'application/octet-stream':
                return data
            result = json.loads(data)
            if not isinstance(result, dict):
                raise Error(ODD)
            if 'error' in result or result.get('ok') is False:
                raise Error(ODD + ('\n' + str(result['error'])[:200] if result.get('error') else ''))
            if binary:
                raise Error(ODD)
            return result
        except (OSError, http.client.HTTPException) as exc:
            raise NoReply('Garlic SaveMgr didn’t answer. Check the PS5’s address, and that SaveMgr is running.') from exc
        except (ValueError, RecursionError) as exc:
            raise Error(ODD) from exc
        finally:
            conn.close()

    def slots(self):
        users = self.request('users').get('users')
        saves = self.request('saves').get('saves')
        if not isinstance(users, list) or not isinstance(saves, list):
            raise Error(ODD)
        profiles = {u.get('id'): u.get('name') for u in users
                    if isinstance(u, dict) and isinstance(u.get('id'), str)}
        slots = {}
        for index, save in enumerate(saves):
            if not isinstance(save, dict) or save.get('type') != 'ps5':
                continue
            if save.get('usb') is not False or save.get('backup') is not False:
                continue
            title, uid, name, path = (save.get(k) for k in ('title_id', 'uid', 'save_name', 'path'))
            if title not in gtatitles.KNOWN or not all(isinstance(x, str) and x for x in (uid, name, path)):
                continue
            file = inner(name)
            if not file or uid not in profiles or not re.fullmatch(r'[a-fA-F0-9]{1,16}', uid):
                continue
            identity = json.dumps([self.host, uid, title, name, path]).encode()
            key = hashlib.sha256(identity).hexdigest()
            if key in slots:
                raise Error(ODD)
            profile = profiles[uid]
            label = profile[:80] if isinstance(profile, str) and profile else 'PS5 profile'
            slots[key] = {'index': index, 'path': path, 'title': title, 'uid': uid, 'slot': name,
                          'name': file, 'profile': label, 'id': key}
        return slots

    def catalog(self):
        slots = sorted(self.slots().values(), key=lambda s: (s['profile'].casefold(), s['title'], s['name']))
        return [{k: slot[k] for k in ('id', 'profile', 'title', 'name')} for slot in slots]

    def finish(self, cancel=False):
        if self.mount_path:
            status = self.request('status')
            if status.get('mounted') is True:
                if status.get('save_path') != self.mount_path:
                    raise Error(OPEN)
                if self.request('unmount').get('ok') is not True:
                    raise Error(ODD)
            elif status.get('mounted') is not False:
                raise Error(ODD)
            self.mount_path = None
        endpoint = 'transfer_cancel' if cancel else 'transfer_end'
        result = self.request(endpoint, b'')
        if result.get('ok') is not True or (cancel and result.get('cancelled') is not True):
            raise Error(ODD)
        self.transfer = None

    @contextmanager
    def mounted(self, key):
        slot = self.slots().get(key)
        if not slot:
            raise Error('That save isn’t in the list any more. List the saves again.')
        if self.request('status').get('mounted') is not False:
            raise Error(OPEN)
        start = self.request('transfer_begin', b'')
        token = start.get('id')
        if start.get('ok') is not True or not isinstance(token, str) or not re.fullmatch(r'[0-9a-fA-F]{16}', token):
            raise Error(ODD)
        self.transfer = token
        query = {k: slot[k] for k in ('title', 'uid', 'slot', 'name')}
        completed = False
        try:
            # The slot arguments make SaveMgr itself reject an index that changed after /saves.
            try:
                mounted = self.request('mount?' + urlencode(dict(idx=slot['index'], **query)))
            except NoReply:
                self.mount_path = slot['path']
                raise
            self.mount_path = slot['path']
            if mounted.get('title_id') != slot['title'] or mounted.get('save_name') != slot['slot']:
                raise Error(ODD)
            yield slot, query
            completed = True
        finally:
            try:
                self.finish(cancel=not completed)
            except Error as exc:
                raise Error(STUCK + '\n' + str(exc).replace('\n', ' ')) from exc

    def pull(self, key):
        with self.mounted(key) as (slot, query):
            data = self.request('plugins/read?' + urlencode(query), b'', binary=True)
        return slot, data

    def push(self, key, original_hash, edited):
        if not 0 < len(edited) <= MAX_FILE:
            raise Error('SaveMgr takes files up to 16 MB.')
        with self.mounted(key) as (_, query):
            original = self.request('plugins/read?' + urlencode(query), b'', binary=True)
            if hashlib.sha256(original).hexdigest() != original_hash:
                raise Error('The save on the PS5 has changed since you opened it. Export your file, then open the save again.')
            # SaveMgr compares these original bytes again at the moment of replacement.
            try:
                result = self.request('plugins/apply?' + urlencode(dict(query, size=len(original))), original + edited)
            except NoReply as exc:
                raise Error('The PS5 may have the edited save already. Look at it there before you try again.') from exc
            if result.get('ok') is not True:
                raise Error(ODD)
