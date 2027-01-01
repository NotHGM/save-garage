"""webedit-171 (1.71.0, the owner: "dont forget to be working on the browser editor"): Save Garage in the browser. The
engine is the app's own, run by web/sgweb.py inside the visitor's browser (Pyodide) in place of the server; web/shim.js
sends it the page's requests, web/folder.js reads and writes the PC game's folder, web/worker.js keeps the data folder in
the browser. Here the same bridge runs in a Python of its own (it changes how threads start), next to the app's server:
the edited files must be the same bytes.

Every save and folder is synthetic (test_platforms, test_vodka_161), no game data. The proof with real saves in a real
browser is the site repo's (deploy/edit.md there says how)."""
import base64
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import nodescript
import test_vodka_161 as T161
from test_vodka_161 import ROOT, app, make_vodka, money, money_jsav, snapshot, xbox_save
from test_webedit_168 import request

WEB = ROOT / 'web'
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
HAVE_NODE = shutil.which('node')

# what each test's own Python starts with: sgweb as web/worker.js starts it, with a data folder that is there again at the
# next start, like the browser's
HEAD = r"""
import base64, json, os, sys, threading, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path[:0] = [%(web)r, %(tests)r, %(engine)r]
os.environ['SG_WEB_ROOT'] = %(root)r
os.environ['SG_WEB_PC'] = %(pc)r
import sgweb
OCT, out = 'application/octet-stream', {}
def call(method, path, body=None):
    raw = body if isinstance(body, bytes) else b'' if body is None else json.dumps(body).encode()
    st, hd, payload, state = sgweb.handle(method, path, json.dumps({'Content-Type': OCT if isinstance(body, bytes) else 'application/json'}), raw)
    if dict(map(tuple, hd)).get('Content-Type', '').startswith('application/json'):
        payload = json.loads(payload)
    return st, payload
def edit(slot, sel, **more):
    st, r = call('POST', '/api/patch', {'slot': slot, 'selectionId': sel, **more})
    assert st == 200, r
    return call('GET', '/api/state')[1]['job']
"""


class Web(unittest.TestCase):
    """run(code): the code in a Python of its own, with sgweb imported (HEAD); what it leaves in `out`."""
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = pathlib.Path(t.name)

    def run_web(self, code, start='sgweb.start(data=%r)'):
        head = HEAD % {'web': str(WEB), 'tests': str(ROOT / 'tests'), 'engine': str(ROOT / 'engine'), 'root': str(ROOT), 'pc': str(self.dir / 'PC')}
        data = str(self.dir / 'data')
        f = self.dir / 'run.py'
        f.write_text(head + (start % data if '%r' in start else start) + '\n' + code + '\nprint("OUT" + json.dumps(out))\n', 'utf-8')
        r = subprocess.run([sys.executable, '-W', 'ignore', str(f)], capture_output=True, text=True, timeout=240)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        self.stderr = r.stderr
        return json.loads(r.stdout.rsplit('OUT', 1)[1])


OPEN = r"""
save = Path(%r).read_bytes()
i = call('POST', '/api/platform/inspect?name=SARC0003', save)[1]
st = call('POST', '/api/platform/open', {'id': i['id'], 'save': i['saves'][0]['id']})[1]
slot, sel = st['slots'][0]['file'], st['selectionId']
"""
CASH = [{'inv': 0, 'idx': 4, 'kind': 'cash', 'value': 500, 'newValue': 12345}]


class SameAsTheApp(Web):
    def desk(self, name, save, edits, target=None):
        """The same requests to the app's own server handler."""
        with patch.object(app, 'DATA', self.dir / 'desk'), patch.dict(app.STATE, dict(app.STATE)):
            (self.dir / 'desk').mkdir()
            i = request('POST', '/api/platform/inspect?name=' + name, raw=save)[1]
            st = request('POST', '/api/platform/open', {'id': i['id'], 'save': i['saves'][0]['id']})[1]
            slot, sel = st['slots'][0]['file'], st['selectionId']
            job = request('POST', '/api/patch', {'slot': slot, 'selectionId': sel, **edits})[1]['job']
            for _ in range(600):
                j = request('GET', '/api/state')[1]['job']
                if j['id'] == job and j['status'] in ('done', 'error'):
                    break
                app.time.sleep(0.05)
            self.assertEqual(j['status'], 'done', j)
            return request('GET', '/api/local-file?selectionId=' + sel)[1]

    def test_a_ps5_save_comes_out_with_the_same_bytes(self):
        save = self.dir / 'save'
        save.write_bytes(money_jsav())
        got = self.run_web(OPEN % str(save) + 'j = edit(slot, sel, money=%r)\n' % CASH
                           + "out['job'] = j['status']\nb = call('GET', '/api/local-file?selectionId=' + sel)[1]\nout['file'] = base64.b64encode(b).decode()\n"
                           + "out['original'] = base64.b64encode(save).decode() == base64.b64encode(Path(%r).read_bytes()).decode()\n" % str(save))
        web = base64.b64decode(got['file'])
        self.assertEqual(got['job'], 'done')
        self.assertNotEqual(web, money_jsav())
        self.assertEqual([i['value'] for i in money.scan(web)['items'] if i['kind'] == 'cash'], [12345])
        self.assertEqual(hashlib.sha256(web).hexdigest(), hashlib.sha256(self.desk('SARC0003', money_jsav(), {'money': CASH})).hexdigest())


class Reload(Web):
    def test_the_open_file_its_edits_and_drafts_are_there_after_a_reload(self):
        save = self.dir / 'save'
        save.write_bytes(money_jsav())
        a = self.run_web("out['none'] = sgweb.resume()\n" + OPEN % str(save) + 'j = edit(slot, sel, money=%r)\n' % CASH
                         + "key = call('GET', '/api/state')[1]['slots'][0]['draftKey']\ncall('POST', '/api/drafts', {'key': key, 'file': slot, 'count': 1, 'stunts': [], 'draft': {'money': {'x': '1'}}})\n"
                         + "import hashlib\nout.update(job=j['status'], slot=slot, sha=hashlib.sha256(call('GET', '/api/local-file?selectionId=' + sel)[1]).hexdigest(), key=key, drafts=call('GET', '/api/drafts?keys=' + key)[1])\n")
        self.assertFalse(a['none'], 'a first visit has nothing to open')
        b = self.run_web("out['back'] = sgweb.resume()\nst = call('GET', '/api/state')[1]\nimport hashlib\n"
                         "out.update(slot=st['slots'][0]['file'], sha=hashlib.sha256(call('GET', '/api/local-file?selectionId=' + st['selectionId'])[1]).hexdigest(), key=st['slots'][0]['draftKey'], drafts=call('GET', '/api/drafts?keys=' + st['slots'][0]['draftKey'])[1])\n")
        self.assertTrue(b['back'])
        self.assertEqual((a['job'], a['slot'], a['sha'], a['key']), ('done', b['slot'], b['sha'], b['key']))
        self.assertEqual((list(a['drafts']['drafts']), b['drafts']), ([a['key']], a['drafts']), 'the edits not saved yet')
        kept = self.dir / 'data' / 'web-session.json'
        kept.write_text(kept.read_text('utf-8').replace('"version": "', '"version": "0.'), 'utf-8')         # Save Garage updated since
        c = self.run_web("out['back'] = sgweb.resume()\nst = call('GET', '/api/state')[1]\nimport hashlib\n"
                         "out['sha'] = hashlib.sha256(call('GET', '/api/local-file?selectionId=' + st['selectionId'])[1]).hexdigest()\n")
        self.assertEqual(c, {'back': True, 'sha': a['sha']})

    def test_a_file_only_looked_at_comes_back_too_and_older_ones_are_cleared(self):
        save = self.dir / 'save'
        for n, cash in enumerate((1, 2)):
            save.write_bytes(money_jsav(cash=cash))
            self.run_web(OPEN % str(save) + "out['ok'] = 1")
        folders = lambda: [p for p in (self.dir / 'data' / 'decrypted-edits').iterdir() if p.is_dir()]
        self.assertEqual(len(folders()), 2)
        r = self.run_web("out['back'] = sgweb.resume()\nst = call('GET', '/api/state')[1]\nout['cash'] = call('GET', '/api/slot?file=' + st['slots'][0]['file'])[0]")
        self.assertEqual((r['back'], r['cash'], len(folders())), (True, 200, 1))

    def test_what_does_not_read_any_more_starts_as_a_first_visit(self):
        save = self.dir / 'save'
        save.write_bytes(money_jsav())
        self.run_web(OPEN % str(save) + "out['ok'] = 1")
        for f in (self.dir / 'data' / 'decrypted-edits').rglob('SARC0003'):
            f.write_bytes(b'broken')
        r = self.run_web("out['back'] = sgweb.resume()\nout['slots'] = len(call('GET', '/api/state')[1].get('slots') or [])")
        self.assertEqual(r, {'back': False, 'slots': 0})


class Threads(Web):
    def test_only_a_jobs_own_thread_runs_and_it_runs_in_place(self):
        r = self.run_web(r"""
import app
def run(): out['job'] = threading.current_thread().name
def _slow_watch(): out['loop'] = True
def _scan_again(): out['scan'] = True
for f in (run, _slow_watch, _scan_again):
    f.__module__ = 'app'
    t = threading.Thread(target=f); t.start(); t.join()
def boom(): raise RuntimeError('the thread\'s own')
boom.__module__, boom.__name__ = 'app', 'run'
threading.Thread(target=boom).start()
def later(): out['other'] = True
threading.Thread(target=later).start()
""")
        self.assertEqual(r, {'job': 'MainThread'})
        self.assertIn('own', self.stderr)


class PcFolder(Web):
    def folder(self):
        data = self.dir / 'real' / 'Tequila' / 'data'
        make_vodka(data, {'SARC0003': xbox_save()})
        return data

    PC = r"""
import hashlib
import vodka as V, xboxsave as X
from test_xboxsave import KEYS
import app
app.xbox_keys = lambda *a, **k: KEYS
base, sha = Path(%r), lambda b: hashlib.sha256(b).hexdigest()
files = [[p.relative_to(base).as_posix(), p.read_bytes()] for p in sorted(base.rglob('*')) if p.is_file()]
st, hd, body = sgweb.pc_open('Tequila', files, ['7952987A/saves'])
out['open'] = [st, sgweb.pc_new()]
f = call('GET', '/api/vodka/status')[1]['folders'][0]
root = f['path']
out['saves'] = [x['slot'] for x in f['saves']]
def opened():
    return call('POST', '/api/vodka/open', {'root': root, 'provider': %r, 'slot': 'SARC0003'})
"""

    def pc(self, code):
        data = self.folder()
        self.before = snapshot(data)
        r = self.run_web(self.PC % (str(data), T161.USER + '/' + T161.SCID) + code)
        self.assertEqual(snapshot(data), self.before, 'the player’s own folder is the page’s to write')
        self.assertEqual((r['open'], r['saves']), ([200, []], ['SARC0003']))
        return r

    def test_an_edited_save_comes_back_as_a_new_version_with_its_manifest_last(self):
        r = self.pc(r"""
st = opened()[1]
j = edit(st['slots'][0]['file'], st['selectionId'], money=%r)
w = call('POST', '/api/vodka/write', {'root': root, 'selectionId': st['selectionId']})
new = sgweb.pc_new()
out.update(job=j['status'], write=w[0], version=w[1].get('version'), new=[p for p, _ in new], again=sgweb.pc_new())
asav = next(b for p, b in new if p.endswith('/0'))
import money
out['cash'] = 12345 in [i['value'] for i in money.scan(X.decode(asav, KEYS)[0])['items']]
import io, zipfile
z = zipfile.ZipFile(io.BytesIO(sgweb.pc_zip(new, 'read me')))
out['zip'] = z.namelist()
out['same'] = all(z.read(p) == b for p, b in new)
sgweb.pc_drop([p for p, _ in new])
f = call('GET', '/api/vodka/status')[1]['folders'][0]
out['dropped'] = [len(sgweb.pc_new()), f['saves'][0]['version']]
""" % CASH)
        folder = next(k for k in self.before if k.endswith('/v3/manifest') and 'SARC0003' in k).rsplit('/v3/', 1)[0] + '/v4/'
        self.assertEqual((r['job'], r['write'], r['version'], r['cash'], r['same'], r['again']), ('done', 200, 4, True, True, []))
        self.assertEqual(r['new'], [folder + n for n in ('0', '1', 'blobs', 'manifest')])
        self.assertEqual(r['zip'], [*r['new'], 'README - Save Garage.txt'])
        self.assertEqual(r['dropped'], [0, 3], 'a write the real folder refused is gone here too')

    def test_nothing_is_written_while_the_game_runs(self):
        r = self.pc(r"""
st = opened()[1]
edit(st['slots'][0]['file'], st['selectionId'], money=%r)
sgweb.pc_runs(True)
w = call('POST', '/api/vodka/write', {'root': root, 'selectionId': st['selectionId']})
out.update(w=[w[0], w[1].get('error')], new=sgweb.pc_new())
""" % CASH)
        self.assertEqual((r['w'], r['new']), ([409, 'vodka_running'], []))

    def test_a_name_that_climbs_out_of_the_folder_is_refused(self):
        r = self.run_web(r"""
out['r'] = []
for bad in ('../x', 'a/../../x', '/x', 'a\\b', 'a//b'):
    try: sgweb.pc_open('Tequila', [[bad, b'']]); out['r'].append(bad)
    except ValueError: pass
""")
        self.assertEqual(r, {'r': []})


class BigTables(Web):
    def test_the_drawing_data_reads_as_the_dict_it_stands_for(self):
        """web/pack.py's parts, read by sgweb.Drawings, on made-up entries: a part is fetched when one of its kits is asked for."""
        r = self.run_web(r"""
import pack, zlib
sys.path.insert(0, str(sgweb.ROOT / 'web'))
all_ = {'%%08x' %% (i * 7919): ('entry %%d ' %% (i %% 50) * (i %% 9 + 1)).encode() for i in range(400)}
pack.PART, hot = 900, {'%%08x' %% 0, '%%08x' %% (9 * 7919)}
cut = pack.parts(all_, hot)
files = {'%%03d.bin' %% i: zlib.compress(b''.join(e for _, e in p)) for i, p in enumerate(cut)}
files['index.bin'] = zlib.compress(pack.index(cut))
got = []
base = {'0000abcd': b'mine', '%%08x' %% 7919: b'base wins'}
d = sgweb.Drawings(lambda n: got.append(n) or files[n], base)
want = {**all_, **base}
out['first'] = got[:]
out['in'] = [('%%08x' %% 7919) in d, 'ffffffff' in d, len(d) == len(want), got == ['index.bin']]
k = '%%08x' %% (9 * 7919)
out['one'] = [d[k] == want[k], got[1:]]
out['all'] = dict(d) == want and sorted(d.keys()) == sorted(want)
out['held'] = len(d.parts) <= d.KEEP < len(cut)
""".replace('%%', '%'), start='sys.path.insert(0, str(sgweb.ROOT / "web"))')
        self.assertEqual(r, {'first': ['index.bin'], 'in': [True, False, True, True], 'one': [True, ['000.bin']], 'all': True, 'held': True})

    def test_what_charlookshash_reads_of_the_entries_comes_from_one_small_file(self):
        r = self.run_web(r"""
sys.path.insert(0, str(sgweb.ROOT / 'web'))
import pack, types, zlib
kits = ['%08x' % (i * 7919) for i in range(200)]
L, H = types.ModuleType('charlooks'), types.ModuleType('charlookshash')
L.CUSTOM_CACHE = {k: b'e' + k.encode() for k in kits}
H.where_of = lambda k: None if int(k, 16) % 3 == 0 else {'label': 'n%d' % (int(k, 16) % 5), 'slot': None}
H.states_of = lambda k: ['44e21c90', '%08x' % (int(k, 16) % 4)][:int(k, 16) % 3]
sys.modules.update(charlooks=L, charlookshash=H)
cut = pack.parts({k: L.CUSTOM_CACHE[k] for k in kits[:150]}, set(kits[:3]))          # 50 are in ALL_CACHE only
at, got, raw = {k: 0 for p in cut for k, _ in p}, [], zlib.compress(pack.facts(cut))
F = sgweb.Facts(lambda n: got.append(n) or raw, at)
out['unread'] = got[:]
out['same'] = all(F.where_of(k) == H.where_of(k) and F.states_of(k) == H.states_of(k) for k in kits)
out['none'] = [F.where_of('zz'), F.states_of('zz'), F.is_version('44e21c90'), F.is_version(kits[4]), F.is_version('12345678')]
F.where_of(kits[1])['label'] = 'changed'
out['own'] = F.where_of(kits[1]) == H.where_of(kits[1])
out['got'] = got
""", start='')
        self.assertEqual(r, {'unread': [], 'same': True, 'none': [None, [], True, False, False], 'own': True, 'got': ['facts.bin']})

    @unittest.skipUnless(sys.version_info >= (3, 11), 'possessive groups came with Python 3.11')
    def test_the_faster_readers_answer_as_the_engines_own(self):
        r = self.run_web(r"""
import random, re, featurelib, jsonedit, money
own = featurelib.value_end, jsonedit.skip, money.joaat
sgweb._faster()
new = featurelib.value_end, jsonedit.skip, money.joaat
out['put'] = [a is not b for a, b in zip(own, new)]
R = random.Random(171)
def value(d):
    k = R.randrange(7 if d else 4)
    return (R.choice([0, -1, 2.5, True, None]) if k < 2 else ''.join(R.choice('ab\\"{}[],: \u00e9\n') for _ in range(R.randrange(6))) if k < 4
            else [value(d - 1) for _ in range(R.randrange(4))] if k < 6 else {value(0).__repr__(): value(d - 1) for _ in range(R.randrange(4))})
bad = 0
def same(a, b, *x):
    r = []
    for f in (a, b):
        try: r.append(f(*x))
        except Exception as e: r.append(type(e).__name__)
    return r[0] == r[1]
for n in range(1500):
    v = [value(R.randrange(14))]
    t = json.dumps(v, ensure_ascii=bool(n % 2), separators=((',', ':') if n % 3 else (', ', ': '))).encode()
    if n % 5 == 0: t = t[:R.randrange(1, len(t) + 1)].rstrip(b'\\')    # cut short: the same refusal
    for i in [m.start() for m in re.finditer(rb'"(?:[^"\\]|\\.)*(?:"|$)|[\[{]', t[:400], re.S) if m[0] in b'[{']:   # where values start
        bad += not same(own[0], new[0], t, i)
        bad += not same(own[1], new[1], t, i)
names = ['', '_', 'a_', '__', 'slotid_vmod_x_base_y'] + [''.join(R.choice('ab_c') for _ in range(R.randrange(14))) for _ in range(3000)]
bad += sum(own[2](x) != new[2](x) for x in names)
out['bad'] = bad
""", start='')
        self.assertEqual(r, {'put': [True, True, True], 'bad': 0})

    def test_a_table_is_fetched_once_when_something_imports_it(self):
        r = self.run_web(r"""
import importlib.util, marshal
code = importlib.util.MAGIC_NUMBER + bytes(12) + marshal.dumps(compile('N = 41 + 1', 'bigtable171', 'exec'))
got = []
sys.meta_path.insert(0, sgweb.Packs(['bigtable171'], lambda n: got.append(n) or code))
import bigtable171
import bigtable171 as again
out.update(n=again.N, got=got)
""", start='')
        self.assertEqual(r, {'n': 42, 'got': ['bigtable171']})


# the browser's parts the two scripts need, as small as they go
PAGE = r"""
const vm = require('vm'), fs = require('fs'), out = {};
const el = () => ({setAttribute() {}, append() {}, remove() {}, addEventListener() {}, click() {}, classList: {add() {}, remove() {}, toggle() {}}, style: {}, dataset: {}, hidden: false, showModal() {}, focus() {}});
class Worker { constructor(u) { Worker.at = this; this.sent = []; } postMessage(m) { this.sent.push(m); out.sent = (out.sent || []).concat(m.url || m.type); } addEventListener(t, f) { this['on' + t] = f; } terminate() {} }
const win = {Worker, Response, Request, Headers, URL, URLSearchParams, Blob, TextEncoder, TextDecoder, setTimeout, clearTimeout, console, JSON, Map, Set, Promise, Error, Object, Uint8Array, ArrayBuffer, WebAssembly, performance,
  location: new URL('https://savegarage.dev/edit/'), navigator: {userAgent: 'x', language: 'en'}, addEventListener() {}, dispatchEvent() {}, CustomEvent: class {}, Event: class {},
  localStorage: {getItem: () => null, setItem() {}}, sessionStorage: {getItem: () => null, setItem() {}}, isSecureContext: true, indexedDB: {open() { const o = {}; setTimeout(() => { o.error = new Error('none'); o.onerror && o.onerror(); }); return o; }}};
win.fetch = async u => { out.net = (out.net || []).concat(String(u)); return new Response('real'); };
win.document = {currentScript: {src: 'https://savegarage.dev/edit/web/shim.js'}, createElement: el, documentElement: el(), body: el(), head: el(), addEventListener() {}, querySelector: () => null, querySelectorAll: () => []};
win.HTMLAnchorElement = class { click() {} };
win.window = win.self = win.globalThis = win;
const ctx = vm.createContext(win);
for (const f of FILES) vm.runInContext(fs.readFileSync(f, 'utf8'), ctx, {filename: f});
"""


def node(code, *files):
    script = PAGE.replace('FILES', json.dumps([str(WEB / f) for f in files])) + '(async () => {\n' + code + '\nconsole.log("OUT" + JSON.stringify(out)); process.exit(0); })().catch(e => { console.error(e); process.exit(1); });'
    r = nodescript.run(['node', '-e', script], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout.rsplit('OUT', 1)[1])


@unittest.skipUnless(HAVE_NODE, 'node is not installed')
class Page(unittest.TestCase):
    def test_what_a_web_page_cannot_do_never_reaches_the_engine(self):
        r = node(r"""
        out.no = [];
        for (const u of ['/api/pair', '/api/network', '/api/download', '/api/upload', '/api/signin', '/api/quit', '/api/update/check', '/api/xbox-cloud/login'])
          { const x = await win.fetch(u, {method: 'POST', body: '{}'}); out.no.push([u, x.status, (await x.json()).error]); }
        """, 'shim.js')
        self.assertEqual([x for x in r['no'] if x[1:] != [409, 'web_unsupported']], [])
        self.assertNotIn('net', r)
        self.assertEqual([x for x in r.get('sent', []) if x.startswith('/api')], [])

    def test_the_pc_games_folder_is_found_wherever_the_player_points(self):
        src = (WEB / 'folder.js').read_text('utf-8')
        a = src.index('  function place(files, name) {')
        fn = src[a:src.index('\n  }\n', a) + 5]
        r = nodescript.run(['node', '-e', r"""
const TITLE = '7952987A', SLOT = /~[0-9a-f]{16}$/i, VERSION = /^v[1-9][0-9]{0,17}$/, LOOK = 4000;
const fail = c => Object.assign(new Error(c), {code: c});
""" + fn + r"""
const S = 'u/c/SARC0003~0123456789abcdef/v3/0', files = l => l.map(x => ({parts: x.split('/'), get: null}));
const go = (name, l) => { try { const p = place(files(l), name); return [p.port, p.at.join('/'), p.files.map(f => f.path)]; } catch (e) { return e.code; } };
console.log(JSON.stringify([
  go('data', ['7952987A/saves/' + S, '7952987A/storage/x.bin', 'logs/a.txt', '7952987A/profiles.txt']),
  go('7952987a', ['saves/' + S, 'storage/x.bin']),
  go('saves', [S]),
  go('Tequila', ['data/7952987A/saves/' + S, 'data/7952987A/playing', 'tequila-launcher.exe']),
  go('app.skuza.vodka', ['data/7952987A/saves/' + S]),
  go('Holiday', ['a.jpg', 'b/c.png'])]));
"""], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        save = '7952987A/saves/u/c/SARC0003~0123456789abcdef/v3/0'
        self.assertEqual(json.loads(r.stdout), [
            ['tequila', '7952987A', [save, '7952987A/profiles.txt']], ['vodka', '', [save]], ['vodka', '', [save]],
            ['tequila', 'data/7952987A', [save, '7952987A/playing']], ['vodka', 'data/7952987A', [save]], 'vodka_not_a_folder'])

    def test_scripts_parse(self):
        for f in sorted(WEB.glob('*.js')):
            r = subprocess.run(['node', '--check', str(f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


class Wiring(unittest.TestCase):
    """What app.js leaves out on the site. The app on a computer never sets SG_WEB, so nothing of this shows there."""
    def test_the_apps_own_page_loads_none_of_it(self):
        self.assertNotIn('web/', re.sub(r'<!--.*?-->', '', (ROOT / 'ui' / 'index.html').read_text('utf-8'), flags=re.S).split('<body', 1)[0].replace('text/', ''))
        self.assertIn('const WEB = !!window.SG_WEB', APP)

    def test_an_errors_words_are_there_for_every_code_the_page_side_makes(self):
        codes = {c for f in ('shim.js', 'folder.js') for c in re.findall(r"'(web_[a-z_]+)'", (WEB / f).read_text('utf-8'))} - {'web_cancelled'}
        self.assertGreater(len(codes), 4)
        self.assertEqual([c for c in sorted(codes) if not re.search(r'\b%s:' % c, APP)], [])

    def test_a_slow_first_look_is_explained_in_the_browser_only(self):
        app = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
        line = next(l for l in app.splitlines() if l.startswith('  const loading = text =>'))
        self.assertRegex(line, r"\$\{WEB \? '<p class=\"web-slow note\">[^<]*up to a minute[^<]*</p>' : ''\}")
        css = (ROOT / 'web' / 'web.css').read_text(encoding='utf-8')
        self.assertRegex(css, r'\.web-slow \{[^}]*5s both')

    def test_the_texts_promise_nothing_they_cannot_keep(self):
        view = APP[APP.index('  function viewWebStart() {'):]
        text = view[:view.index('\n  }\n')] + ''.join(f.read_text('utf-8') for f in WEB.glob('*.js'))
        for never in ('no data at all', 'never banned', 'can’t be banned', 'no ban risk', '100% safe'):
            self.assertNotIn(never, text)
        self.assertIn('Editing a save is at your own risk.', text)
        self.assertNotIn('setInterval', text)


if __name__ == '__main__':
    unittest.main()
