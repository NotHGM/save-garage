# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Save Garage in the browser (savegarage.dev/edit): the engine (engine/app.py and the modules it imports, unchanged)
answering the page's /api/* requests inside Pyodide, in a Web Worker (web/worker.js), with no HTTP server and no socket.
Nothing here runs in the app on a computer. What it puts under the engine, and nothing else:

- psutil, which Pyodide doesn't have (only process and memory housekeeping uses it), is a stub.
- WebAssembly Python has no threads: a job's thread runs there and then (Thread.start), so /api/patch answers once the job
  has ended and the page's next poll sees it done. Loops and the services' background work (RUNS says what runs) are left
  out: run in place they would never come back.
- The big tables a first visit doesn't need are not in the engine's bundle. Python asks for such a module when something
  imports it, and it is fetched then (Packs), once.
- A folder of the PC game (Tequila or VODKA, engine/vodka.py) that the player opened is copied into memory under /PC, so
  the engine lists, opens and writes its saves as on a computer. What a write made there goes back to the page (pc_new),
  which puts it into the real folder, or into a zip where the browser lets no page write.
- Each request goes to app.H, the engine's own handler, with an in-memory request and answer, from 127.0.0.1, so every
  check the engine makes on a request runs.
"""
import builtins
import collections.abc
import functools
import importlib.abc
import importlib.machinery
import importlib.util
import io
import json
import marshal
import os
import re
import shutil
import struct
import sys
import threading
import time
import types
import zipfile
import zlib
from pathlib import Path

ROOT = Path(os.environ.get('SG_WEB_ROOT') or '/sg')
PC = Path(os.environ.get('SG_WEB_PC') or '/PC')
if str(ROOT / 'engine') not in sys.path:
    sys.path.insert(0, str(ROOT / 'engine'))
os.environ.setdefault('SAVEGARAGE_PORT', '7283')
os.environ.setdefault('SAVEGARAGE_ASSET_GRANT_URL', 'off')      # the 3D models are on the page's own site


# ---------------------------------------------------------------- psutil
def _psutil():
    m = types.ModuleType('psutil')

    class NoSuchProcess(Exception):
        pass

    def no(*a, **k):
        raise NoSuchProcess('not in the browser')
    m.NoSuchProcess = m.AccessDenied = m.ZombieProcess = m.TimeoutExpired = NoSuchProcess
    m.Error = Exception
    m.Process, m.pid_exists, m.process_iter = no, lambda pid: False, lambda *a, **k: iter(())
    m.virtual_memory = lambda: types.SimpleNamespace(total=0, available=0, percent=0.0)
    m.net_if_addrs = dict
    return m


# ---------------------------------------------------------------- threads
# app.py's own threads that end by themselves: a job's (start_job's run) and saving several saves (worker). Everything
# else a thread is asked for here waits for something a browser has not got: GarlicSaves, a PS5, a window to close.
RUNS = {('app', 'run'), ('app', 'worker')}


def _start(self):
    target = getattr(self, '_target', None)
    self._sg_ran = True
    if (getattr(target, '__module__', None), getattr(target, '__name__', None)) in RUNS:
        try:
            target(*self._args, **self._kwargs)
        except Exception as e:                  # as in a thread of its own: said, never the caller's problem
            print('thread %r: %r' % (getattr(target, '__name__', target), e), file=sys.stderr, flush=True)


def _join(self, timeout=None):
    return None                                 # it ran when it was started, or it never will


def _disk_usage(path):
    """The engine refuses to write with under 100 MB free; the file system in memory says 0."""
    return shutil._ntuple_diskusage(1 << 40, 0, 1 << 40)


# ---------------------------------------------------------------- the big tables, fetched when they are imported
class Packs(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """names: modules of engine/ that are not in the bundle. fetch(name) -> the bytes of the .pyc, or an error.
    wheels: packages of Pyodide's own, {package: [wheel, ...]}, fetched the same way and unpacked before the import (the
    Xbox format's AES needs cryptography, 2.4 MB that a PS5 save never asks for)."""

    def __init__(self, names, fetch, wheels=None):
        self.names, self.fetch, self.wheels, self.got = set(names), fetch, dict(wheels or {}), []

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.wheels:
            import site
            to = site.getsitepackages()[0]
            for w in self.wheels[fullname]:
                zipfile.ZipFile(io.BytesIO(self.fetch(w))).extractall(to)
                self.got.append(w)
            del self.wheels[fullname]
            importlib.invalidate_caches()
            return None                         # Python's own finders have it now
        if fullname not in self.names:
            return None
        return importlib.machinery.ModuleSpec(fullname, self, origin=str(ROOT / 'engine' / (fullname + '.pyc')))

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        name = module.__name__
        raw = self.fetch(name)
        if raw[:4] != importlib.util.MAGIC_NUMBER:
            raise ImportError('%s is from another Python' % name, name=name)
        module.__file__ = module.__spec__.origin
        self.got.append(name)
        exec(marshal.loads(memoryview(raw)[16:]), module.__dict__)


# ---------------------------------------------------------------- the drawing data of the Custom hash pieces, a part at a time
class Drawings(collections.abc.Mapping):
    """charlooks.CUSTOM_CACHE in the browser: base (ALL_CACHE, which wins), then the 49,000 entries web/pack.py cut into
    parts, each fetched when a kit of it is asked for. Reads as the dict it stands for; the dict takes some 500 MB."""
    KEEP = 12                                   # parts held at once

    def __init__(self, fetch, base=None):
        self.fetch, self.base, self.at, self.parts = fetch, {} if base is None else base, {}, {}
        raw, p = zlib.decompress(fetch('index.bin')), 2
        for i in range(struct.unpack_from('<H', raw)[0]):
            n = struct.unpack_from('<I', raw, p)[0]
            kits, sizes, o = raw[p + 4:p + 4 + 4 * n].hex(), struct.unpack_from('<%dI' % n, raw, p + 4 + 4 * n), 0
            for j in range(n):
                self.at[kits[8 * j:8 * j + 8]] = (i, o, sizes[j])
                o += sizes[j]
            p += 4 + 8 * n

    def _part(self, i):
        if i not in self.parts:
            self.parts[i] = zlib.decompress(self.fetch('%03d.bin' % i))
            if len(self.parts) > self.KEEP:
                del self.parts[next(iter(self.parts))]
        else:
            self.parts[i] = self.parts.pop(i)   # used now: the last to go
        return self.parts[i]

    def __getitem__(self, k):
        if k in self.base:
            return self.base[k]
        i, o, n = self.at[k]
        return self._part(i)[o:o + n]

    def __contains__(self, k):                  # known without fetching anything
        return k in self.base or k in self.at

    def __iter__(self):
        return iter([*(k for k in self.at if k not in self.base), *self.base])

    def __len__(self):
        return len(self.at) + sum(k not in self.at for k in self.base)


class Facts:
    """charlookshash.where_of, states_of and is_version, and customnails.part_of, from the answers web/pack.py wrote down for every entry: asked by
    the thousand for one tab, the engine's own would fetch every part. The file is fetched when one is first asked."""
    def __init__(self, fetch, at):
        self.fetch, self.at = fetch, at         # at: Drawings.at, whose order is index.bin's

    @functools.cached_property
    def all(self):
        head, _, rows = zlib.decompress(self.fetch('facts.bin')).partition(b'\n')
        where, states, extra = json.loads(head)
        kits = [*self.at, *extra]
        n = struct.unpack('<%dH' % (2 * len(kits)), rows)
        return where, states, {k: (n[i], n[len(kits) + i]) for i, k in enumerate(kits)}

    def where_of(self, kit):
        where, _, kits = self.all
        got = where[kits[kit][0]] if kit in kits else None
        return dict(got) if got else None

    def states_of(self, kit):
        _, states, kits = self.all
        return list(states[kits[kit][1]]) if kit in kits else []

    def is_version(self, kit):
        _, states, kits = self.all
        return kit not in kits and any(kit in s for s in states)

    def part_of(self, kit):
        import customnails as N
        cat = (self.where_of(kit) or {}).get('category')
        if cat in N.CATEGORIES:
            return N.CATEGORIES[cat]
        try:
            return N.SALON.get((N.items.ITEMS.get(int(kit, 16)) or {}).get('k'))
        except ValueError:
            return None


class Charlooks(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """charlooks, imported with Drawings in the place of the two modules it would unpack: it gets their skin tones while
    it is imported (all it reads of them then), and all of them as CUSTOM_CACHE after. charlookshash gets Facts."""
    BIG = ('charlookscachem', 'charlookscachex')

    def __init__(self, fetch):
        self.fetch, self.plain, self.facts = fetch, {}, None

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in ('charlooks', 'charlookshash', *self.BIG):
            return None
        if fullname in self.BIG:
            return importlib.machinery.ModuleSpec(fullname, self)
        spec = PACKS.find_spec(fullname) if PACKS else None         # the module itself: one of the fetched ones, or a file
        spec = spec or importlib.machinery.PathFinder.find_spec(fullname, sys.path)
        self.plain[fullname], spec.loader = spec.loader, self
        return spec

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        name = module.__name__
        if name in self.BIG:
            module.entries = dict               # charlooks reads its tones below
            return
        if name == 'charlookshash':
            self.plain[name].exec_module(module)            # it imports charlooks, which makes the facts below
            module.where_of, module.states_of, module.is_version = self.facts.where_of, self.facts.states_of, self.facts.is_version
            module.NA.part_of = self.facts.part_of
            return
        import skintones
        d = Drawings(self.fetch)
        tones = {k: d[k].decode() for k in skintones.TONES if k in d.at}
        importlib.import_module('charlookscachex').entries = lambda: tones
        self.facts = Facts(self.fetch, d.at)
        self.plain[name].exec_module(module)
        d.base = module.ALL_CACHE
        module.CUSTOM_CACHE = d


# ---------------------------------------------------------------- the same answers, faster
def _faster():
    """value_end (featurelib) and skip (jsonedit) find where a JSON value ends, tens of thousands of times for one tab.
    WebAssembly Python takes seconds for that. One regular expression finds the same end without coming back to Python for
    each bracket; whatever it doesn't match (deeper than it knows, or not whole) goes to the engine's own function.
    It takes the text for JSON, as a save's is. joaat
    (money), the game's name hash, runs over 34,000 names for the Garage: the part two names share is hashed once."""
    import money
    M = 0xffffffff

    def run(h, text):
        for c in text.encode():
            h = (h + c) & M
            h = (h + (h << 10)) & M
            h ^= h >> 6
        return h

    @functools.lru_cache(maxsize=None)
    def begun(text):                            # the names hashed here mostly differ in their last word
        at = text.rfind('_', 0, -1) + 1
        return run(begun(text[:at]), text[at:]) if at else run(0, text)

    def joaat(name):
        at = name.rfind('_') + 1
        h = run(begun(name[:at]) if at else 0, name[at:])
        h = (h + (h << 3)) & M
        h ^= h >> 11
        return (h + (h << 15)) & M
    money.joaat = joaat                         # first: the other modules take it from there
    import featurelib
    import jsonedit
    string = rb'"[^"\\]*+(?:\\.[^"\\]*+)*+"'
    plain = rb'[^{}\[\]"]*+(?:' + string + rb'[^{}\[\]"]*+)*+'
    value = rb'[{\[]' + plain + rb'[}\]]'
    for _ in range(9):
        value = rb'[{\[]' + plain + rb'(?:' + value + plain + rb')*+[}\]]'
    whole = re.compile(value, re.S).match
    ends, skips = featurelib.value_end, jsonedit.skip

    def value_end(t, i):
        m = whole(t, i)
        return m.end() if m else ends(t, i)

    def skip(txt, i):
        i = jsonedit._ws(txt, i)
        m = whole(txt, i)
        return m.end() if m else skips(txt, i)
    featurelib.value_end, jsonedit.skip = value_end, skip


class Files:
    """Data files of the engine that are not in the bundle: the first read of one (open, Path.read_bytes) fetches it."""

    def __init__(self, names, fetch):
        self.names, self.fetch = {str(ROOT / n): n for n in names}, fetch

    def bring(self, path):
        name = self.names.get(str(path)) if isinstance(path, (str, Path)) else None
        if name and not os.path.exists(path):
            data = self.fetch(name)
            os.makedirs(os.path.dirname(str(path)), exist_ok=True)
            with io.open(str(path), 'wb') as f:
                f.write(data)

    def watch(self):
        read, plain = Path.read_bytes, builtins.open

        def read_bytes(path):
            self.bring(path)
            return read(path)

        def opens(file, *a, **k):
            self.bring(file)
            return plain(file, *a, **k)
        Path.read_bytes, builtins.open = read_bytes, opens


# ---------------------------------------------------------------- start
app = vodka = PACKS = None
PC_RUNS = {'v': False}                          # the page saw that the game holds its folder (its file "playing")
SESSION_FILE = 'web-session.json'               # in the data folder: the file open here, for the next visit


def start(lazy=(), fetch=None, files=(), fetch_file=None, wheels=None, drawings=None, data=None):
    """Bring the engine up. lazy, fetch: see Packs. files, fetch_file: see Files. wheels:
    see Packs. drawings(name) -> a file of web/pack.py's: see Charlooks. data: another data folder (the tests)."""
    global app, vodka, PACKS
    sys.modules.setdefault('psutil', _psutil())
    threading.Thread.start, threading.Thread.join = _start, _join
    shutil.disk_usage = _disk_usage
    if lazy or wheels:
        PACKS = Packs(lazy, fetch, wheels)
        sys.meta_path.insert(0, PACKS)
    if drawings:
        sys.meta_path.insert(0, Charlooks(drawings))
    if files:
        Files(files, fetch_file).watch()
    if sys.version_info >= (3, 12):             # the regular expression needs a Python with whole possessive groups
        _faster()
    import app as a
    import vodka as v
    app, vodka = a, v
    # the PC game's folder is only ever the one the player opened here; whether the game runs, a page can't see
    v.system_name = lambda: 'linux'
    v.candidates = lambda *a, **k: []
    v.here = lambda *a, **k: []
    v.running_port = lambda *a, **k: False
    v.in_use = lambda root: PC_RUNS['v']
    if data:
        a.DATA = Path(data)
    a.DATA.mkdir(parents=True, exist_ok=True)
    a.pagecheck.known = lambda *a, **k: []       # the page's files are on the site, not here


# ---------------------------------------------------------------- one request
def _request_class():
    from http.client import HTTPMessage
    from email.parser import Parser

    class Request(app.H):
        def __init__(self, method, target, headers, body):
            self.command, self.path, self.request_version = method, target, 'HTTP/1.1'
            self.requestline = '%s %s HTTP/1.1' % (method, target)
            self.client_address, self.server, self.close_connection = ('127.0.0.1', 0), None, True
            h = {'Host': '127.0.0.1:7283'}
            h.update({k: v for k, v in headers.items() if k.lower() not in ('host', 'origin', 'content-length')})
            h['Content-Length'] = str(len(body))
            self.headers = Parser(_class=HTTPMessage).parsestr(''.join('%s: %s\r\n' % kv for kv in h.items()) + '\r\n')
            self.rfile, self.wfile = io.BytesIO(body), io.BytesIO()
    return Request


_REQ = {}


def _bytes(body):
    if body is None or type(body).__name__ in ('JsNull', 'JsUndefined'):
        return b''
    if isinstance(body, (bytes, bytearray)):
        return bytes(body)
    return body.to_bytes() if hasattr(body, 'to_bytes') else bytes(body.to_py())


def answer(method, target, headers=None, body=b''):
    """(status, [[header, value], ...], body bytes) of one /api/* request."""
    cls = _REQ.get('c') or _REQ.setdefault('c', _request_class())
    r = cls(method, target, headers or {}, body)
    if method == 'GET':
        r.do_GET()
    elif method == 'POST':
        r.do_POST()
    else:
        return 405, [['Content-Type', 'application/json']], b'{"error": "method"}'
    head, _, payload = r.wfile.getvalue().partition(b'\r\n\r\n')
    lines = head.decode('latin-1').split('\r\n')
    return int(lines[0].split(' ')[1]), [l.split(': ', 1) for l in lines[1:] if ': ' in l], payload


def handle(method, target, headers_json, body):
    """What worker.js calls: answer(), and after a POST the state too, so the page's polls always have the newest one."""
    method = method.upper()
    status, hdrs, payload = answer(method, target, json.loads(headers_json or '{}'), _bytes(body))
    state = None
    if method == 'POST':
        _keep_session()
        state = answer('GET', '/api/state')[2]
    return status, hdrs, payload, state


# ---------------------------------------------------------------- the file open here, back after a reload
SESSION_KEYS = ('localEdit', 'session', 'slots', 'user', 'users', 'title', 'fileCount', 'selectionId', 'entryId', 'readyToUpload',
                'skipped', 'reuseSummary', 'platform', 'encrypted', 'titleCopy', 'removedSaves', 'localFrom')


def _keep_session():
    """What is open on the page now (app.STATE's part of it), kept in the data folder, which the page keeps in this browser.
    All of it, not only which file: the edits not saved yet belong to that very state (draftKey)."""
    f = app.DATA / SESSION_FILE
    is_open = app.STATE.get('localEdit') and app.STATE.get('session')
    now = json.dumps({'version': app.VERSION, 'folder': Path(app.STATE['session']).name, 'state': {k: app.STATE.get(k) for k in SESSION_KEYS}}) if is_open else ''
    try:
        if (f.read_text('utf-8') if f.is_file() else '') != now:
            f.write_text(now, 'utf-8') if now else f.unlink(missing_ok=True)
    except OSError as e:
        print('session not kept: %r' % e, file=sys.stderr, flush=True)


def resume():
    """Open the file that was open at the last visit again, with the edits saved into it. True when there was one. Folders
    of files that were only looked at (nothing saved into them) are cleared: no list shows them."""
    root = app.DATA / 'decrypted-edits'
    try:
        kept = json.loads((app.DATA / SESSION_FILE).read_text('utf-8'))
        last = kept['folder']
    except (OSError, ValueError, KeyError, TypeError):
        last = ''
    done = False
    if re.fullmatch('[0-9a-f]{24}', last) and (root / last).is_dir():
        try:
            done = _as_it_was(root / last, kept) or _reopen(root / last)
        except Exception as e:                  # what is there doesn't read any more: the page starts as on a first visit
            print('not opened again: %r' % e, file=sys.stderr, flush=True)
            answer('POST', '/api/local-close', {'Content-Type': 'application/json'}, b'{}')
    now = Path(app.STATE['session']).name if done else ''
    for d in root.glob('*') if root.is_dir() else ():
        if d.name != now and re.fullmatch('[0-9a-f]{24}', d.name) and not any((d / 'edited').glob('*')):
            shutil.rmtree(d, ignore_errors=True)
    _keep_session()
    return done


def _as_it_was(folder, kept):
    """The state of the last visit back in its place. Not with one another version of Save Garage kept, whose slots may
    say other things: _reopen reads the file again then."""
    state = kept.get('state')
    if kept.get('version') != app.VERSION or not isinstance(state, dict) or state.get('session') != str(folder) or not state.get('slots'):
        return False
    before = dict(app.STATE)
    app.STATE.update({k: state.get(k) for k in SESSION_KEYS})
    app.CACHE.clear()
    if answer('GET', '/api/slot?file=' + state['slots'][0]['file'])[0] == 200:
        return True
    app.STATE.clear()
    app.STATE.update(before)
    app.CACHE.clear()
    return False


def _reopen(folder):
    entry = next((e for e in app.local_edit_files() if e['id'] == folder.name), None)
    if entry:                                   # edits saved into it: as the page's own list opens it
        st, _, out = answer('POST', '/api/local-reopen', {'Content-Type': 'application/json'}, json.dumps({'id': folder.name}).encode())
        if st != 200:
            raise OSError(out[:200])
        return True
    f = next(p for p in (folder / 'dec').glob('*/*') if re.fullmatch(r'SARC[0-9]{4}|memory\.dat', p.name))
    kept = app.platform_reload(folder)
    app.open_decrypted(f.name, f.read_bytes(), ((kept or {}).get('info') or {}).get('title') or '', kept)
    return True


# ---------------------------------------------------------------- a folder of the PC game
PC_SEEN = {}                                    # {folder: {path in it: (size, mtime_ns)}} as last handed to the page


def _pc_files(base):
    return {p.relative_to(base).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in base.rglob('*') if p.is_file()}


def pc_open(name, files, dirs=()):
    """Put a folder the player opened under /PC (files: [[path, bytes], ...] with the folder's own name first in each path,
    dirs: folders that were there and are empty here) and make it the one the engine uses. The engine's answer."""
    shutil.rmtree(PC, ignore_errors=True)
    PC_SEEN.clear()
    base = PC / _safe(name)
    base.mkdir(parents=True)
    for d in dirs:
        base.joinpath(*map(_safe, d.split('/'))).mkdir(parents=True, exist_ok=True)
    for path, data in files:
        p = base.joinpath(*map(_safe, path.split('/')))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(_bytes(data))
    PC_SEEN[str(base)] = _pc_files(base)
    return answer('POST', '/api/vodka/folder', {'Content-Type': 'application/json'}, json.dumps({'path': str(base)}).encode())


def _safe(part):
    if part in ('', '.', '..') or '/' in part or '\\' in part or '\0' in part:
        raise ValueError('a folder name a page never sends: %r' % part)
    return part


def pc_runs(on):
    PC_RUNS['v'] = bool(on)


def pc_new():
    """[[path in the folder, bytes], ...]: what the engine wrote into the folder since the page last had it, the manifest
    of a version last (the game skips a version without one, so an interrupted copy is never read as a save)."""
    out = []
    for base, seen in PC_SEEN.items():
        now = _pc_files(Path(base))
        new = [p for p, v in now.items() if seen.get(p) != v]
        out += [[p, (Path(base) / p).read_bytes()] for p in sorted(new, key=lambda p: (p.endswith('/manifest'), p))]
        PC_SEEN[base] = now
    return out


def pc_drop(paths):
    """The real folder didn't take what pc_new gave: out of the copy here too, so both say the same."""
    for base, seen in PC_SEEN.items():
        for d in {str(Path(p).parent) for p in paths}:
            shutil.rmtree(Path(base) / d, ignore_errors=True)
        PC_SEEN[base] = _pc_files(Path(base))


def pc_zip(files, readme):
    """The new version's files as a zip that unpacks over the folder holding 7952987A."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for path, data in files:
            parts = path.split('/')
            at = next((i for i, p in enumerate(parts) if p.upper() == vodka.TITLE), 0)
            z.writestr('/'.join(parts[at:]), _bytes(data))
        z.writestr('README - Save Garage.txt', readme)
    return buf.getvalue()
