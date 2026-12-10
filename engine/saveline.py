# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Save Garage line: the client half of Save Garage's own waiting line for GarlicSaves (the service is sgqueue/ in
the site repo, at savegarage.dev/queue/v1; dev_scratch/research/queue/01-design.md).

When GarlicSaves is overloaded or coming back from an outage, every Save Garage asking it at once (and asking again on
each failure) only makes it worse. With the line on, the app takes a ticket before a GarlicSaves job, sends a small
heartbeat while it waits ("You're #12, about 4 min"), and talks to GarlicSaves itself only once it is its turn. It then
says how the job went (ok, busy, down ...), which is what lets the line open up or slow down for everyone. Nothing about
a save, a key request, an account or the GarlicSaves sign-in goes to the line: an install id, a lane, an operation name
and times. The line never carries a job.

Lanes: 'transfer' (keys for a PS5 Data Transfer: reserved BEFORE the player starts it on the PS5, which gives up on
keys after about 30 s), 'normal' (decrypt, encrypt, re-sign) and 'low' (bulk checks).

Fail-open is the rule: a line that is off, old, full, slow, refusing or unreachable never holds anyone up. The app then
goes to GarlicSaves directly, exactly as before the line, and doesn't ask the line again for a while (OPEN_FOR).

Off by default: config.json "saveLine": true, or SAVEGARAGE_QUEUE=1 (SAVEGARAGE_QUEUE=0 forces it off)."""
import hashlib
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import garlic

URL = (os.environ.get('SAVEGARAGE_QUEUE_URL') or 'https://savegarage.dev/queue/v1').rstrip('/')
ENV = 'SAVEGARAGE_QUEUE'
CANON = b'sg-queue-v1\n'
LANES = ('transfer', 'normal', 'low')
OPEN_FOR = 300              # seconds the app goes direct after the line failed to answer (no retry storm on our side)
BEAT_ADMITTED = 30          # seconds between heartbeats while admitted (the line gives the slot back after 120 s quiet)
POLL_MIN, POLL_MAX = 2, 60
MISSES = 2                  # heartbeats in a row with no answer before going direct
RESUME_FOR = 300            # seconds a stored ticket is offered back after an app restart (the line keeps the place 5 min)
TICKET_FILE = 'line-ticket.json'
CONNECT_TIMEOUT, TIMEOUT = 4, 8
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


class LineSkipped(garlic.Unavailable):
    """The player chose not to wait in the line ("Use the backup now"). An Unavailable, so FailoverGarlic hands the job
    to the fallback the player allowed, and OracleRelay asks its fallback at once. Nothing was sent to GarlicSaves."""

    def __init__(self):
        garlic.GarlicError.__init__(self, 'not waiting in the Save Garage line')
        self.status = 0


class LineDown(Exception):
    """The line didn't answer usefully (no answer, a 4xx/5xx, a malformed answer): go direct (fail-open)."""


def env_setting():
    """True / False when SAVEGARAGE_QUEUE forces it, None when it isn't set."""
    v = (os.environ.get(ENV) or '').strip().lower()
    if v in ('1', 'true', 'on', 'yes'):
        return True
    if v in ('0', 'false', 'off', 'no'):
        return False
    return None


def outcome_of(e):
    """What a GarlicSaves job's ending means for the line (sgqueue line.SIGNALS). A per-key 429 is 'rate_limited': the
    player's own limit, which must never slow the line for everyone else."""
    if e is None:
        return 'ok'
    if isinstance(e, garlic.Cancelled):
        return 'cancelled'
    if isinstance(e, LineSkipped):
        return 'fallback'
    if isinstance(e, garlic.RateLimited):
        return 'rate_limited'
    if isinstance(e, garlic.GarlicRefused):
        return 'refused'
    if isinstance(e, garlic.JobTimedOut):
        return 'timeout'
    if isinstance(e, garlic.Unavailable):
        return 'busy' if getattr(e, 'status', None) == 503 else 'down'
    if isinstance(e, garlic.NetworkError):
        return 'down'
    return 'failed'


def curl_transport(url, body, headers, timeout=TIMEOUT):
    """POST body to url with curl (as the rest of the app: Cloudflare turns Python's own HTTP fingerprint away).
    Returns (status, answer bytes); raises LineDown when curl can't."""
    curl = (os.path.join(os.environ.get('SystemRoot') or r'C:\Windows', 'System32', 'curl.exe') if os.name == 'nt'
            else shutil.which('curl') or 'curl')
    cmd = [curl, '-q', '-sS'] + garlic.revoke_args(curl) + ['-m', str(timeout), '--connect-timeout', str(CONNECT_TIMEOUT),
                                                            '-X', 'POST', '-H', 'Content-Type: application/json']
    for k, v in headers.items():
        cmd += ['-H', '%s: %s' % (k, v)]
    cmd += ['--data-binary', '@-', '-o', '-', '-w', r'\n%{http_code}', url]
    try:
        r = subprocess.run(cmd, input=body, capture_output=True, timeout=timeout + 5, creationflags=NOWIN)
    except (subprocess.SubprocessError, OSError) as e:
        raise LineDown(type(e).__name__)
    if r.returncode != 0:
        raise LineDown('curl %d' % r.returncode)
    out, _, code = r.stdout.rpartition(b'\n')
    return (int(code) if code.strip().isdigit() else 0), out


class Pass:
    """A turn: what wait_turn returns. real False: go direct (the line is off or failed open). While a real pass is
    held, the app beats in the background so the line keeps the slot; done() reports the outcome and lets it go."""

    def __init__(self, line, lane, ticket=None, go=None, start_in=None):
        self.line, self.lane, self.ticket, self.go = line, lane, ticket, go
        self.real = ticket is not None
        self.start_in = start_in
        self.started = False
        self.t0 = time.monotonic()
        self.queued = None
        self._ended = threading.Event()
        self._thread = None

    def beat_in_background(self):
        if not self.real or self._thread is not None:
            return

        def run():
            while not self._ended.wait(BEAT_ADMITTED):
                try:
                    self.line._call('beat', {'ticket': self.ticket, 'started': self.started})
                except LineDown:
                    pass                        # the job goes on; the line gives the slot back if it never hears
        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def mark_started(self):
        """A transfer turn's Data Transfer began (its first key request): tell the line once, so it keeps the slot."""
        if self.real and not self.started:
            self.started = True
            threading.Thread(target=self._say_started, daemon=True).start()

    def _say_started(self):
        try:
            self.line._call('beat', {'ticket': self.ticket, 'started': True})
        except LineDown:
            pass

    def progress(self, info):
        """FailoverGarlic/Garlic on_progress: when the job left GarlicSaves' queue, how long it had waited there."""
        if self.queued is None and isinstance(info, dict) and info.get('status') in ('running', 'done'):
            w = info.get('waited')
            self.queued = float(w) if isinstance(w, (int, float)) else time.monotonic() - self.t0

    def done(self, outcome, retry_after=None, again=False):
        """Report how the GarlicSaves job went and give the slot back (again: keep the place and wait once more; the
        next wait_turn takes the same ticket back). Never raises; a lost report only means the line frees the slot a
        little later."""
        self._ended.set()
        self.line._end(self, keep=again)
        if not self.real:
            return None
        body = {'ticket': self.ticket, 'outcome': outcome}
        if self.queued is not None:
            body['queued'] = round(self.queued, 1)
        if retry_after:
            body['retryAfter'] = int(retry_after)
        if again:
            body['again'] = True
        try:
            return self.line._call('done', body)
        except LineDown:
            return None


class Line:
    """The line client. signer() gives an installtoken.Signer (or None: no release token, a source build or fork, which
    is never in the line); install_id() the install id; enabled() the setting. transport(url, body, headers) is
    curl_transport unless a test gives its own. Thread-safe: the page reads public() while a job waits."""

    def __init__(self, signer, install_id, data_dir=None, enabled=lambda: False, version='', transport=None,
                 per_install=None, url=None, clock=time.monotonic, wall=time.time):
        self.signer, self.install_id, self.enabled = signer, install_id, enabled
        self.per_install = per_install         # a per-install Signer once the line says it verifies them, else None
        self.data_dir = Path(data_dir) if data_dir else None
        self.version = version
        self.transport = transport or curl_transport
        self.url = (url or URL).rstrip('/')
        self.clock, self.wall = clock, wall
        self.lock = threading.Lock()
        self.open_until = 0.0                   # clock() until which the app goes direct (fail-open)
        self.install_ok = False                 # the line verifies per-install signatures (its answers say)
        self.skip = threading.Event()           # the player chose "Use the backup now" / "Start now anyway"
        self.view = None                        # what the page shows (public())
        self.held = None                        # the Pass in use, if any (a transfer reservation spans many key requests)
        self.counts = {'joined': 0, 'direct': 0, 'skipped': 0}

    outcome_of = staticmethod(outcome_of)     # garlic.Garlic._job asks the line what an error means for it

    # ---- the setting and fail-open
    def usable(self):
        if not self.enabled():
            return False
        s = self.signer()
        if s is None or not s.available():
            return False
        return self.clock() >= self.open_until

    def _go_direct(self, seconds=OPEN_FOR):
        with self.lock:
            self.open_until = self.clock() + max(0, seconds)
            self.view = None
            self.counts['direct'] += 1

    # ---- transport
    def _call(self, what, obj):
        body = json.dumps(obj, separators=(',', ':'), sort_keys=True).encode('ascii')
        path = '/queue/v1/' + what
        when = str(int(self.wall()))
        signer = self.per_install() if (self.install_ok and self.per_install is not None) else None
        signer = signer if signer is not None and signer.available() else self.signer()
        if signer is None or not signer.available():
            raise LineDown('no token')
        canon = CANON + path.encode('ascii') + b'\n' + when.encode('ascii') + b'\n' + \
            hashlib.sha256(body).hexdigest().encode('ascii')
        headers = {'X-SG-Time': when, 'X-SG-Auth': signer.sign(canon), 'X-SG-Ver': (self.version or '')[:16]}
        headers.update(signer.headers())
        status, out = self.transport(self.url + '/' + what, body, headers)
        if status != 200:
            raise LineDown('HTTP %d' % status)
        try:
            ans = json.loads(out[:16384])
        except ValueError:
            raise LineDown('not json')
        if not isinstance(ans, dict):
            raise LineDown('not an object')
        self.install_ok = ans.get('install') is True
        return ans

    # ---- a place kept across an app restart (the line keeps it for 5 minutes)
    def _stored(self, lane):
        if self.data_dir is None:
            return None
        try:
            got = json.loads((self.data_dir / TICKET_FILE).read_text('utf-8'))
        except (OSError, ValueError):
            return None
        if (isinstance(got, dict) and got.get('lane') == lane and isinstance(got.get('ticket'), str)
                and 0 <= self.wall() - float(got.get('at') or 0) <= RESUME_FOR and len(got['ticket']) < 600):
            return got['ticket']
        return None

    def _store(self, lane, ticket):
        if self.data_dir is None:
            return
        p = self.data_dir / TICKET_FILE
        try:
            if ticket is None:
                p.unlink()
                return
            tmp = p.with_suffix('.tmp')
            tmp.write_text(json.dumps({'lane': lane, 'ticket': ticket, 'at': int(self.wall())}), 'utf-8')
            if os.name != 'nt':
                os.chmod(str(tmp), 0o600)
            os.replace(str(tmp), str(p))
        except OSError:
            pass

    # ---- waiting
    def current(self, lane):
        """The pass held for this lane (a transfer reservation), if any."""
        with self.lock:
            p = self.held
        return p if p is not None and p.lane == lane else None

    def wait_turn(self, lane, op, stop=None, on_wait=None, limit=None):
        """Wait for this install's turn in `lane` for `op` ('keys', 'decrypt', 'encrypt', 'resign', 'check'). Returns a
        Pass (real False: go direct). Raises garlic.Cancelled when stop is set (Cancel), LineSkipped when the player
        chose not to wait. limit: the most seconds to wait in the line (the queue-wait setting); past it the app goes
        direct, as it would without the line. on_wait(public()) hears each answer while waiting."""
        if lane not in LANES:
            raise ValueError('lane')
        if not self.usable():
            return Pass(self, lane)
        self.skip.clear()
        body = {'install': self.install_id(), 'lane': lane, 'op': op}
        resume = self._stored(lane)
        if resume:
            body['ticket'] = resume
        try:
            ans = self._call('join', body)
        except LineDown:
            self._go_direct()
            return Pass(self, lane)
        self.counts['joined'] += 1
        t0 = self.clock()
        misses = 0
        while True:
            mode, state, ticket = ans.get('mode'), ans.get('state'), ans.get('ticket')
            if mode not in ('on', 'shadow') or not isinstance(ticket, str):
                self._store(lane, None)
                self._go_direct(ans.get('recheck') if isinstance(ans.get('recheck'), int) else OPEN_FOR)
                return Pass(self, lane)
            self._store(lane, ticket)
            self._show(lane, ans, t0)
            if state == 'admitted':
                p = Pass(self, lane, ticket, ans.get('go'), ans.get('startIn'))
                with self.lock:
                    self.held = p
                p.beat_in_background()
                return p
            if on_wait is not None:
                try:
                    on_wait(self.public())
                except Exception:
                    pass
            poll = ans.get('poll') if isinstance(ans.get('poll'), (int, float)) else 5
            end = self.clock() + max(POLL_MIN, min(POLL_MAX, poll))
            while self.clock() < end:
                if stop is not None and stop.is_set():
                    self._leave(ticket, lane)
                    raise garlic.Cancelled()
                if self.skip.is_set():
                    self.skip.clear()
                    self.counts['skipped'] += 1
                    self._leave(ticket, lane)
                    raise LineSkipped()
                time.sleep(0.25)
            if limit is not None and self.clock() - t0 >= limit:
                self._leave(ticket, lane)       # waited as long as the player lets Save Garage wait: as without the line
                self._go_direct(0)
                return Pass(self, lane)
            try:
                ans = self._call('beat', {'ticket': ticket})
                misses = 0
            except LineDown:
                misses += 1
                if misses >= MISSES:
                    self._go_direct()           # the place stays on the line for 5 min; this app goes direct now
                    return Pass(self, lane)

    def _leave(self, ticket, lane):
        self._store(lane, None)
        with self.lock:
            self.view = None
        try:
            self._call('leave', {'ticket': ticket})
        except LineDown:
            pass

    def _end(self, p, keep=False):
        with self.lock:
            if self.held is p:
                self.held = None
            self.view = None
        if p.real:
            self._store(p.lane, p.ticket if keep else None)   # kept: the next wait_turn takes the same place back

    def _show(self, lane, ans, t0):
        def num(k):
            v = ans.get(k)
            return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None
        g = ans.get('garlic')
        with self.lock:
            self.view = {'lane': lane, 'state': ans.get('state') if ans.get('state') in ('waiting', 'next', 'admitted') else 'waiting',
                         'position': num('position'), 'eta': num('eta'), 'startIn': num('startIn'),
                         'garlic': g if g in ('ok', 'slow', 'busy', 'down', 'unknown') else None,
                         'since': t0}

    def public(self):
        """state.job.line for the page: {lane, state ('waiting', 'next', 'admitted'), position, eta (seconds, None when
        nobody can say), startIn (seconds left to start Data Transfer on the PS5), garlic (its health as the line sees
        it), waited (seconds)}, or None when not waiting."""
        with self.lock:
            v = dict(self.view) if self.view else None
        if v is None:
            return None
        v['waited'] = int(max(0, self.clock() - v.pop('since')))
        return v
