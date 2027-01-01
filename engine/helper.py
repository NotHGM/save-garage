# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Save Garage helper (1.71.0; POST /api/helper, ui/helper.js): the chat window that answers questions about Save
Garage and prepares edits the player confirms.

The answers come from savegarage.dev (POST /helper/ask), which looks the question up in Save Garage's own guides and asks
an AI model. It is for official releases: a request is signed with the release's relay token, as a key request is
(relayworker.sign over the body and the time). A build from source or a fork has no token, asks nothing, and the page
doesn't show the chat.

What is sent: the chat's last messages, the page the player is on, the language, the platform, and a few plain facts
(facts() below: is a save open, its slot's name, how many changes wait, the last problem's code). Never the save, a path,
an account, an address or a code pasted into the chat (scrub). The install is named by a number made for this one use, so
the limit per day can be counted; it can't be matched with the one the key service sees.

The helper changes nothing itself: an answer may name actions of the page's own list (ui/helper-catalog.json), the page
shows them as buttons, and a button does what the player could press on that page.

SAVEGARAGE_HELPER_URL overrides the address, for tests; "off" turns the helper off. Never raises to the page: a failure is
a state the page words."""
import hashlib
import json
import os
import re
import subprocess
import threading
import time

URL = os.environ.get('SAVEGARAGE_HELPER_URL') or 'https://savegarage.dev/helper/ask'
TIMEOUT, CONNECT_TIMEOUT = 40, 8
MAX_MESSAGES, MAX_TEXT, MAX_BODY = 10, 1500, 24000
LANG_RE = re.compile(r'[a-zA-Z]{2}(?:-[a-zA-Z]{2,4})?\Z')
PAGE_RE = re.compile(r'[a-z0-9/_-]{0,60}\Z')
ID_RE = re.compile(r'[a-z0-9][a-z0-9_-]{0,79}\Z')
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
FACTS = {'saveOpen': bool, 'slot': str, 'unsaved': int, 'experimental': bool, 'error': str}
# what a failure is told as (ui/helper.js WHY)
STATES = ('no_token', 'refused', 'clock', 'limit', 'busy', 'off', 'network', 'unavailable')

# never sent: share codes, addresses, e-mail addresses, sign-in codes and long numbers, home folders with a user name
_SCRUB = ((re.compile(r'\bSG(?:CHAR|BODY|V|T)?\d?\s*-\s*[0-9A-Za-z+/=._-]{12,}'), '[share code]'),
          (re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '[e-mail]'),
          (re.compile(r'\b\d{1,3}(?:\.\d{1,3}){3}\b'), '[address]'),
          (re.compile(r'\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{0,4}\b'), '[address]'),
          (re.compile(r'(?i)([a-z]:\\users\\|/users/|/home/)[^\\/\s"\']+'), r'\1[name]'),
          (re.compile(r'\b(?:0x)?[0-9a-fA-F]{16,}\b'), '[code]'),
          (re.compile(r'\b\d{9,}\b'), '[number]'))


class HelperError(Exception):
    def __init__(self, state, **more):
        super().__init__(state)
        self.state, self.more = state if state in STATES else 'unavailable', more


def off():
    return URL.strip().lower() == 'off'


def scrub(text):
    """text without what never leaves this computer (_SCRUB), without control characters, at most MAX_TEXT long."""
    t = ''.join(c for c in str(text) if c in '\n\t' or ord(c) >= 32)
    for rx, to in _SCRUB:
        t = rx.sub(to, t)
    return t.strip()[:MAX_TEXT]


def facts(d):
    """The plain facts of the page's own dict that may be sent; everything else is left out."""
    out = {}
    for k, kind in FACTS.items():
        v = d.get(k) if isinstance(d, dict) else None
        if kind is bool and isinstance(v, bool):
            out[k] = v
        elif kind is int and isinstance(v, int) and not isinstance(v, bool):
            out[k] = max(0, min(v, 9999))
        elif kind is str and isinstance(v, str):
            out[k] = scrub(v)[:60]
    return out


def request(body):
    """The request's bytes for the page's {'messages', 'lang', 'page', 'platform', 'facts'}. ValueError when it asks nothing."""
    if not isinstance(body, dict) or not isinstance(body.get('messages'), list):
        raise ValueError('messages')
    msgs = [{'role': m['role'], 'text': scrub(m.get('text') or '')} for m in body['messages'][-MAX_MESSAGES:]
            if isinstance(m, dict) and m.get('role') in ('user', 'helper')]
    msgs = [m for m in msgs if m['text']]
    if not msgs or msgs[-1]['role'] != 'user':
        raise ValueError('no question')
    lang, page, platform = body.get('lang'), body.get('page'), body.get('platform')
    out = {'v': 1, 'lang': lang if isinstance(lang, str) and LANG_RE.match(lang) else 'en', 'platform': platform if platform in ('ps5', 'xbox', 'pc') else '',
           'os': 'win32' if os.name == 'nt' else 'darwin' if os.uname().sysname == 'Darwin' else 'linux',
           'page': page if isinstance(page, str) and PAGE_RE.match(page) else '', 'facts': facts(body.get('facts')),
           'messages': msgs}
    raw = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode()
    while len(raw) > MAX_BODY and len(msgs) > 1:                # the oldest of a long chat first
        del msgs[0]
        raw = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode()
    return raw


def answer(status, body):
    """The service's answer in the shape the page takes, or HelperError(state)."""
    try:
        j = json.loads(body[:65536])
    except ValueError:
        j = None
    j = j if isinstance(j, dict) else {}
    if status == 403:
        raise HelperError('refused')
    if status == 401:
        raise HelperError('clock')
    if status == 429:
        retry = j.get('retry')
        raise HelperError('limit', retry=max(0, min(retry, 86400)) if isinstance(retry, int) else None)
    if status == 503:
        raise HelperError('busy' if j.get('error') == 'busy' else 'off')
    if status != 200 or not isinstance(j.get('answer'), str) or not j['answer'].strip():
        raise HelperError('unavailable')

    def ids(v, n):
        return [x for x in v if isinstance(x, str) and ID_RE.match(x)][:n] if isinstance(v, list) else []
    acts = []
    for a in (j.get('actions') if isinstance(j.get('actions'), list) else [])[:3]:
        if isinstance(a, dict) and isinstance(a.get('id'), str) and ID_RE.match(a['id']):
            args = a.get('args') if isinstance(a.get('args'), dict) else {}
            acts.append({'id': a['id'], 'args': {k[:20]: v if isinstance(v, int) else str(v)[:60] for k, v in list(args.items())[:4]
                                                 if isinstance(v, (int, str))}})
    left = j.get('left')
    return {'answer': j['answer'].strip()[:4000], 'actions': acts, 'places': ids(j.get('places'), 3),
            'suggest': [x.strip()[:120] for x in j.get('suggest') or [] if isinstance(x, str) and x.strip()][:2]
            if isinstance(j.get('suggest'), list) else [], 'left': left if isinstance(left, int) else None}


def post(raw, token, install='', version='', url=None, curl=None):
    """One request, signed, through curl on stdin (Cloudflare blocks Python's own HTTP): (status, body)."""
    import garlic
    import relayworker
    curl = curl or (
        os.path.join(os.environ.get('SystemRoot') or r'C:\Windows', 'System32', 'curl.exe') if os.name == 'nt'
        else __import__('shutil').which('curl') or 'curl')
    when = int(time.time())
    ver = ''.join(c for c in (version or '')[:16] if c.isalnum() or c in '.-')
    cmd = [curl, '-q', '-sS'] + garlic.revoke_args(curl) + [
           '-m', str(TIMEOUT), '--connect-timeout', str(CONNECT_TIMEOUT), '-X', 'POST',
           '-H', 'Content-Type: application/json', '-H', 'X-SG-Time: %d' % when,
           '-H', 'X-SG-Auth: ' + relayworker.sign(token, raw, when), '-H', 'X-SG-Ver: ' + ver,
           '-H', 'X-SG-Install: ' + install, '--data-binary', '@-', '-o', '-'] + list(garlic.ANSWER_ARGS) + [url or URL]
    try:
        r = subprocess.run(cmd, input=raw, capture_output=True, timeout=TIMEOUT + 10, creationflags=NOWIN,
                           env=garlic.curl_env())
    except (subprocess.SubprocessError, OSError):
        raise HelperError('network')
    if garlic.curl_exit(r.returncode, r.stdout, cmd) != 0:
        raise HelperError('network')
    status, _headers, out = garlic.parse_response(r.stdout)
    return status, out


class Helper:
    """The page's way to the service: whether this build has it, and one question at a time."""

    def __init__(self, data_dir, version='', token=None, poster=None):
        self.data_dir, self.version, self._token, self.poster = data_dir, version, token, poster or post
        self.lock = threading.Lock()

    def token(self):
        if self._token is None:
            import relayworker
            self._token = relayworker.load_token() or ''
        return self._token

    def available(self):
        return bool(not off() and self.token())

    def install(self):
        """32 hex digits for the limit per install, of this use only: a hash of the install id, never the id itself."""
        import installtoken
        try:
            iid = installtoken.install_id(self.data_dir() if callable(self.data_dir) else self.data_dir)
        except OSError:
            return ''
        return hashlib.sha256(b'sg-helper-install-v1' + iid.encode()).hexdigest()[:32] if iid else ''

    def ask(self, body):
        """{'answer', ...} or {'state', ...}. ValueError for a request that asks nothing."""
        raw = request(body)
        if not self.available():
            return {'state': 'no_token'}
        if not self.lock.acquire(blocking=False):
            return {'state': 'busy'}
        try:
            return answer(*self.poster(raw, self.token(), self.install(), self.version))
        except HelperError as e:
            return {'state': e.state, **e.more}
        finally:
            self.lock.release()
