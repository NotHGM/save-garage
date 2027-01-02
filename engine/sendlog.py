# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The sends to the PS5, kept on this computer : one file each in <data>/send-history, with
what the page showed when the send ended (its steps with their times, its log, its error), what was sent and the transfer
keys it used. The page lists them and draws each one with the same report as right after a send.

A send must never fail because of its record, and a record must never be lost because of the send:
  * the file is written when the send starts ('running'), again at each of its steps and when it ends, each time whole, to
    another file that then takes its name (fsync first), so a crash or a power cut leaves the last whole one;
  * one left 'running' by a run that is over (the program closed, the computer off) is 'interrupted' at the next start;
  * an unreadable file is left where it is and counted, never deleted, and the others are still listed;
  * nothing here raises: what couldn't be written is said (`problem`), and the send goes on.
Nothing leaves this computer. The log is the job's own, without keys or the sign-in."""
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

MOST = 300                      # sends kept; the oldest go first
LOG_MOST, SENT_MOST = 400, 600  # lines of a send's log, and changes of one save, kept
ID = re.compile(r'\d{8}-\d{6}-[0-9a-f]{6}')
STATES = ('running', 'done', 'error', 'cancelled', 'interrupted')


def write_whole(path, text):
    """text in place of the file at path, never half of it, readable by its owner only. Raises OSError."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name('%s.%s.tmp' % (path.name, secrets.token_hex(3)))
    try:
        with os.fdopen(os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', encoding='utf-8') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(str(tmp), str(path))
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


class SendLog:
    def __init__(self, folder, wall=time.time):
        self.folder, self.wall = Path(folder), wall
        self._lock = threading.RLock()
        self._rows = {}                 # id -> summary
        self.unreadable = 0
        self.problem = False            # the newest write failed: the page says so
        self.rev = 0
        self._load()

    # ------------------------------------------------------------ reading
    @staticmethod
    def _summary(r):
        keys = r.get('keys') if isinstance(r.get('keys'), list) else []
        job = r.get('job') if isinstance(r.get('job'), dict) else {}
        progress = job.get('progress') if isinstance(job.get('progress'), dict) else {}
        return {'id': r['id'], 'at': r['at'], 'end': r.get('end'), 'status': r['status'], 'code': r.get('code'), 'stage': job.get('stage'),
                'keys': len(keys), 'files': progress.get('files'), 'total': progress.get('total'),
                'saves': [x.get('subtitle') or x.get('file') for x in (r.get('sent') or []) if isinstance(x, dict)][:4], 'version': r.get('version')}

    @staticmethod
    def _good(r):
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        return isinstance(r, dict) and isinstance(r.get('id'), str) and ID.fullmatch(r['id']) and num(r.get('at')) \
            and (r.get('end') is None or num(r['end'])) and r.get('status') in STATES

    def _read(self, path):
        r = json.loads(path.read_text('utf-8'))
        if not self._good(r) or r['id'] != path.stem:
            raise ValueError('not a send')
        return r

    def _load(self):
        try:
            files = sorted(self.folder.glob('*.json'))
        except OSError:
            files = []
        for p in files:
            try:
                r = self._read(p)
                if r['status'] == 'running':            # its run is over: this one has only just started
                    steps = (r.get('job') or {}).get('steps') or []
                    last = [s['at'] + s['seconds'] for s in steps if isinstance(s, dict) and 'at' in s and 'seconds' in s]
                    r.update(status='interrupted', code='interrupted', end=max(last, default=r['at']))
                    if isinstance(r.get('job'), dict):
                        r['job']['status'] = 'error'
                    self._put(r)
                self._rows[r['id']] = self._summary(r)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                self.unreadable += 1

    def list(self, most=None):
        """The sends, newest first."""
        with self._lock:
            rows = sorted(self._rows.values(), key=lambda r: (r['at'], r['id']), reverse=True)
        return rows[:most] if most else rows

    def get(self, id_):
        """One send whole, or None."""
        if not isinstance(id_, str) or not ID.fullmatch(id_):
            return None
        with self._lock:
            try:
                return self._read(self.folder / (id_ + '.json'))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return None

    def totals(self):
        rows = self.list()
        n = lambda *s: sum(r['status'] in s for r in rows)
        return {'sends': len(rows), 'done': n('done'), 'failed': n('error', 'interrupted'), 'cancelled': n('cancelled'),
                'since': rows[-1]['at'] if rows else None}

    # ------------------------------------------------------------ writing
    def _put(self, r):
        try:
            write_whole(self.folder / (r['id'] + '.json'), json.dumps(r, ensure_ascii=False))
            self.problem = False
        except (OSError, ValueError, TypeError):
            self.problem = True

    @staticmethod
    def _cut(r):
        job = r.get('job')
        if isinstance(job, dict) and isinstance(job.get('log'), list):
            job['log'] = job['log'][-LOG_MOST:]
        for x in r.get('sent') or []:
            if isinstance(x.get('changes'), list):
                x['changes'] = x['changes'][:SENT_MOST]
        return r

    def begin(self, job, sent, version):
        """A send starts -> its id."""
        now = round(self.wall(), 3)             # as it is kept, so the order below is the order read back
        newest = max((x['at'] for x in self.list(1)), default=0)
        if now <= newest < now + 1:             # two in the same moment stay in their order
            now = round(newest + .001, 3)
        r = self._cut({'v': 1, 'id': '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(3)), 'at': now,
                       'end': None, 'status': 'running', 'code': None, 'version': version, 'job': job, 'sent': sent, 'keys': []})
        with self._lock:
            self._put(r)
            self._rows[r['id']] = self._summary(r)
            self._now = r
            self.rev += 1
            self._prune()
        return r['id']

    def update(self, id_, job, keys=None, status='running', code=None):
        """What the send is at, or, with a status that isn't 'running', how it ended. One that ended stays as it is."""
        with self._lock:
            r = getattr(self, '_now', None)
            if not r or r['id'] != id_ or r['status'] != 'running':
                return False
            r.update(job=job, keys=list(keys or r['keys']), status=status if status in STATES else 'error', code=code)
            if r['status'] != 'running':
                r['end'] = round(self.wall(), 3)
                self.rev += 1
            self._put(self._cut(r))
            self._rows[id_] = self._summary(r)
            return True

    def _prune(self):
        for row in self.list()[MOST:]:
            try:
                (self.folder / (row['id'] + '.json')).unlink()
            except FileNotFoundError:
                pass
            except OSError:
                continue
            self._rows.pop(row['id'], None)
