"""Unit tests for copyedits.py fixes and app.py API / auth / restore behavior."""
import http.client
import json
import pathlib
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

ENGINE = pathlib.Path(__file__).resolve().parents[1] / 'engine'
TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE))
sys.path.insert(0, str(TESTS))

import app
import copyedits
import featurelib as fl
import guns
import money
import player
import savedit
import vehicle_editor
import world
from test_engine_roundtrip import build_jsav, _jbytes, make_money_save, make_inventory_guns_save


def _make_full_save(*, lucia_cash=500, bank_amt=10000, rel_cap=100, rel_val=50,
                    lucia_weapons=(), jason_weapons=('weaponspec_pistol_civilian_default',),
                    lucia_meds=(), lucia_has_vest=False, include_vehicle=False):
    """Build a synthetic multi-section save supporting money, ammo, meds, guns, player, world, stats."""
    inv_sec = make_inventory_guns_save(
        lucia_weapons=lucia_weapons,
        jason_weapons=jason_weapons,
        lucia_ammo=(('ammo_pistol', 40),),
        jason_ammo=(('ammo_pistol', 40),),
        lucia_meds=lucia_meds,
        include_vehicle_pool=include_vehicle,
    )
    # Add Lucia wallet cash into inv 0 main list so money.scan finds it
    inv0 = inv_sec['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41'][0]
    m = inv0[money.K_MAIN]
    items_reg = inv0[money.K_ITEMS]['$data']
    parents = inv0[money.K_PARENTS]['$data']
    root_pidx = 0
    # Wallet box + cash row
    wg, cg = 99001, 99002
    r_w = len(m[money.K_GUID]['$data'])
    m[money.K_GUID]['$data'].append(wg)
    m[money.K_PARENT]['$data'].append(root_pidx)
    m[money.K_ITEM]['$data'].append(0xed7cccd6)  # WALLET_PARENT
    m[money.K_SLOT]['$data'].append(money.BOX_SLOT)
    m[money.K_QTY]['$data'].append(1)
    m[money.K_FLAG].append(False)
    items_reg.append((r_w << 4) | 1)
    parents.append(wg)
    w_pidx = len(parents) - 1
    r_c = len(m[money.K_GUID]['$data'])
    m[money.K_GUID]['$data'].append(cg)
    m[money.K_PARENT]['$data'].append(w_pidx)
    m[money.K_ITEM]['$data'].append(money.MONEY_CAT)
    m[money.K_SLOT]['$data'].append(money.CASH_SLOT)
    m[money.K_QTY]['$data'].append(lucia_cash)
    m[money.K_FLAG].append(False)
    items_reg.append((r_c << 4) | 1)

    if lucia_has_vest:
        wrd = inv0[money.K_SUBLISTS[2]]
        wrd[money.K_GUID]['$data'].append(99003)
        wrd[money.K_PARENT]['$data'].append(root_pidx)
        wrd[money.K_ITEM]['$data'].append(player.VEST['lucia'])
        wrd[money.K_SLOT]['$data'].append(0x11111111)
        wrd[money.K_QTY]['$data'].append(1)
        wrd[money.K_FLAG].append(False)
        items_reg.append((0 << 4) | 4)

    # Stats: cash + regular int stat (shots)
    stat_sec = {'$0x7a47cb05': {'$0x0635cbd9': {
        '$0x97232209': {
            '$0x92f37a48': {'$content': 'int_array', '$data': [1, 2, 3]},
            '$0x4d20ff5b': {'$content': 'int_array', '$data': [0, 0, 0]},
            '$0x46be9d78': {'$content': 'int_array', '$data': [1, 1, 1]},
            '$0x450ce2f0': {'$content': 'int64_array', '$data': [lucia_cash, bank_amt, lucia_cash + bank_amt]},
        },
        '$0x085ee24c': {
            '$0x92f37a48': {'$content': 'int_array', '$data': [4, 5]},
            '$0x4d20ff5b': {'$content': 'int_array', '$data': [0, 0]},
            '$0x46be9d78': {'$content': 'int_array', '$data': [1, 1]},
            '$0x450ce2f0': {'$content': 'int_array', '$data': [10, 20]},
        },
        '$0x50983a95': [0, money.H_STAT_CASH, money.H_STAT_CHECKING, money.H_STAT_CASH_PLUS_CHECKING, fl.h('shots'), fl.h('kills')],
        '$0x592f1d24': [0],
        '$0xe93457ea': [0, fl.h('charlucia'), fl.h('charjason')],
    }}}

    attrs = [50] * 37
    attrs[14] = 40
    pchar = {'$0x7a47cb05': {fl.key(player.CHAR): {
        player.K_SETS: [
            {player.K_NAME: {'$data': '0x%08x' % fl.joaat('lucia')},
             player.K_ATTRS: {'$content': 'int_array', '$data': list(attrs)},
             player.K_PROFILE: -25.000000, player.K_PROFILE_LEVEL: 1},
            {player.K_NAME: {'$data': '0x%08x' % fl.joaat('jason')},
             player.K_ATTRS: {'$content': 'int_array', '$data': list(attrs)},
             player.K_PROFILE: -25.000000, player.K_PROFILE_LEVEL: 1},
        ],
        player.K_REL: rel_val, player.K_REL_LOW: 20, player.K_REL_CAP: rel_cap, player.K_REL_LEVEL: 2,
        player.K_REL_LOCKED: False, player.K_REL_OFF: False,
    }}}
    def bare_outfit(key_name):
        parts = [{player.K_ARMOUR: 0.0, player.K_MAX: 0.0, player.K_PART_FLAG: False} for _ in range(6)]
        return {'$key': {'$data': '0x%08x' % fl.joaat(key_name)}, player.K_PARTS: parts, player.K_CACHED: False}
    looks = {'$0x7a47cb05': {fl.key(player.LOOKS): {
        player.K_OUTFITS: [bare_outfit('player_jason'), bare_outfit('player_lucia')]
    }}}
    led_sec = {'$0x24d043f2': {fl.key(money.SEC_LEDGER): {'$0x45a134ec': {
        money.LEDGER_CHECKING: [{money.K_ENTRY: 1, money.K_OWNER: 0xc0000002, money.K_DELTA: 0, money.K_BALANCE: bank_amt}],
        money.LEDGER_SAVINGS: [{money.K_ENTRY: 1, money.K_OWNER: 0xc0000002, money.K_DELTA: 0, money.K_BALANCE: 0}],
    }}}}
    sections = [
        (money.SEC_INV, _jbytes(inv_sec)),
        (money.SEC_STAT, _jbytes(stat_sec)),
        (money.SEC_LEDGER, _jbytes(led_sec)),
        (player.CHAR, _jbytes(pchar)),
        (player.LOOKS, _jbytes(looks)),
    ]
    if include_vehicle:
        sections.append((vehicle_editor.SEC, _jbytes({'$0x7a47cb05': {fl.key(vehicle_editor.SEC): {fl.key('vehicles'): []}}})))
    return build_jsav(sections)


class CopyEditsTest(unittest.TestCase):
    def test_guns_all_already_owned_and_clone_copy(self):
        src = _make_full_save(lucia_weapons=(), jason_weapons=('weaponspec_autorifle_assault_default',))
        # dst already owns heavy SMG, and Jason also has assault rifle to clone
        smg_id = fl.hexid(fl.joaat('weaponspec_smg_heavy_default'))
        shot_id = fl.hexid(fl.joaat('weaponspec_shotgun_double_default'))
        clone_id = fl.hexid(fl.joaat('weaponspec_autorifle_assault_default'))
        dst = _make_full_save(
            lucia_weapons=('weaponspec_smg_heavy_default',),
            jason_weapons=('weaponspec_autorifle_assault_default',),
        )
        # 1. 'all' works without iterating string characters
        out_all, sk_all = copyedits.translate(src, dst, {'guns': {'lucia': 'all'}})
        self.assertEqual(out_all.get('guns'), {'lucia': 'all'})
        self.assertEqual(sk_all, [])

        # 2. Already-owned gun is quietly omitted, NOT reported as not_offered
        out_list, sk_list = copyedits.translate(src, dst, {
            'guns': {'lucia': [smg_id, shot_id], 'clone': {'lucia': [clone_id]}}
        })
        self.assertEqual(out_list['guns']['lucia'], [shot_id])
        self.assertEqual(out_list['guns']['clone']['lucia'], [clone_id])
        self.assertEqual(sk_list, [])

    def test_fine_grained_fallback_relationship_clamp_meds_and_vehicles_skip(self):
        zombix_h = fl.joaat('consumable_pocket_pills_001')
        src = _make_full_save(lucia_has_vest=True, rel_cap=100, lucia_meds=((zombix_h, 2),))
        dst = _make_full_save(lucia_has_vest=False, rel_cap=69, lucia_meds=((zombix_h, 3),))
        src_med = savedit.meds(savedit.section(src, money.SEC_INV))[0]

        edits = {
            'meds': [{'inv': src_med['inv'], 'idx': src_med['idx'], 'value': 2, 'newValue': 50, 'label': 'Zombix'}],
            'stats': [
                {'group': '$0x085ee24c', 'row': 0, 'value': 10, 'newValue': 'not_a_number', 'label': 'Bad stat'},
                {'group': '$0x085ee24c', 'row': 1, 'value': 20, 'newValue': 99, 'label': 'Kills'},
            ],
            'world': {
                'lucia': {'skills': 80, 'vest': True},  # vest fails on dst (no_vest), skills MUST survive!
                'relationship': 95,                     # clamps to dst's cap 69!
            },
            'vehicles': {'add': ['carbonrs']},          # save-specific: skipped cleanly
        }
        out, skipped = copyedits.translate(src, dst, edits)
        # Sibling edits survived!
        self.assertEqual(out['world']['lucia'], {'skills': 80})
        self.assertEqual(out['world']['relationship'], 69)
        self.assertEqual(len(out['stats']), 1)
        self.assertEqual(out['stats'][0]['newValue'], 99)
        self.assertEqual(len(out['meds']), 1)
        self.assertEqual(out['meds'][0]['newValue'], 50)
        self.assertNotIn('vehicles', out)

        why_map = {(s['part'], s['why']) for s in skipped}
        self.assertIn(('stats', 'bad_value'), why_map)
        self.assertIn(('world', 'no_vest'), why_map)
        self.assertIn(('vehicles', 'save_specific'), why_map)

    def test_count_consistency(self):
        c = copyedits.count({
            'money': [{}],
            'ammo': [{}],
            'meds': [{}, {}],
            'stats': [{}],
            'world': {'lucia': {'skills': 99, 'profile': 9.0}, 'levels': {'lucia': {'muscle': 4, 'lean': True}}},
            'completion': {'stuntDiscovery': ['jumps'], 'gyms': {'gyms': 'all'}, 'cheats': {'cheats': 'all', 'story_flag': True}},
            'guns': {'lucia': 'all', 'clone': {'jason': ['11111111', '22222222']}},
            'vehicles': {'edits': [{}], 'add': ['a', 'b']},
        })
        # money(1) + ammo(1) + meds(2) + stats(1) + world(2+2=4) + completion(gyms=1, cheats=2, stuntDiscovery=0) + guns(1+2=3) + veh(3) = 18
        self.assertEqual(c, 18)


class AppApiTest(unittest.TestCase):
    def test_needs_signin_includes_patch_many(self):
        self.assertIn('/api/patch-many', app.NEEDS_SIGNIN)

    def test_patch_edits_and_summarize(self):
        e = app.patch_edits({'meds': [{'inv': 0, 'idx': 1, 'value': 1, 'newValue': 5}], 'vehicles': {'add': ['carbonrs']}})
        self.assertIn('meds', e)
        self.assertIn('vehicles', e)
        with self.assertRaises(ValueError):
            app.patch_edits({'meds': 'bad'})
        with self.assertRaises(ValueError):
            app.patch_edits({'vehicles': 123})

        s = app.summarize([
            {'what': 'meds', 'inv': 0, 'type': 'zombix', 'label': 'Zombix', 'from': 2, 'to': 50},
            {'what': 'vehicle', 'label': 'License plate (Car)', 'from': 'OLD12345', 'to': 'NEW12345'},
            {'what': 'completion', 'feature': 'hoops', 'added': 10},
        ])
        self.assertEqual(s[0]['kind'], 'meds')
        self.assertEqual(s[1]['kind'], 'vehicle')
        self.assertEqual(s[2]['label'], 'Basketball hoops')

    def test_http_endpoints_auth_savedata_offset_and_vehicles(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        slot_dir = pathlib.Path(tmp.name) / 'slot0'
        slot_dir.mkdir()
        save_b = _make_full_save(include_vehicle=True)
        (slot_dir / 'SARC0001').write_bytes(save_b)

        orig_state = dict(app.STATE)
        orig_key = app.G.key
        srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()

        def cleanup():
            srv.shutdown()
            srv.server_close()
            app.STATE.clear()
            app.STATE.update(orig_state)
            app.G.key = orig_key

        self.addCleanup(cleanup)

        app.STATE.update({
            'console': {'host': '192.168.1.50', 'name': 'PS5', 'hostId': 'AABBCCDDEEFF', 'firmware': '14230000'},
            'paired': True, 'session': tmp.name,
            'slots': [{'file': 'sdimg_SAVEDATASARC0001', 'inner': 'SARC0001', 'dir': str(slot_dir),
                       'modified': False, 'items': [], 'ammo': [], 'changes': [], 'applied': None}],
        })
        app.G.key = None

        # 1. POST /api/patch-many without GarlicSaves key -> 409 not_signed_in
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        conn.request('POST', '/api/patch-many', body=json.dumps({'items': [{'slot': 'sdimg_SAVEDATASARC0001'}]}),
                     headers={'Content-Type': 'application/json', 'Host': f'127.0.0.1:{port}'})
        resp = conn.getresponse()
        body = json.loads(resp.read().decode())
        self.assertEqual(resp.status, 409)
        self.assertEqual(body['error'], 'not_signed_in')

        # 2. GET /api/savedata with negative offset -> 400 bad_request
        conn.request('GET', '/api/savedata?file=sdimg_SAVEDATASARC0001&section=0635cbd9&path=%5B%5D&offset=-5',
                     headers={'Host': f'127.0.0.1:{port}'})
        resp = conn.getresponse()
        body = json.loads(resp.read().decode())
        self.assertEqual(resp.status, 400)
        self.assertEqual(body['error'], 'bad_request')

        # 3. GET /api/vehicles -> 200 with catalog and pool
        conn.request('GET', '/api/vehicles?file=sdimg_SAVEDATASARC0001', headers={'Host': f'127.0.0.1:{port}'})
        resp = conn.getresponse()
        body = json.loads(resp.read().decode())
        self.assertEqual(resp.status, 200)
        self.assertTrue(body['canAdd'])
        self.assertEqual(len(body['catalog']), 143)
        conn.close()

    def test_single_slot_restore_leaves_other_slots_modified(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        sess = pathlib.Path(tmp.name)
        (sess / 'mod').mkdir()
        (sess / 'orig').mkdir()
        for fn in ('sdimg_SAVEDATASARC0001', 'sdimg_SAVEDATASARC0002'):
            (sess / 'orig' / fn).write_bytes(b'orig')
            (sess / 'mod' / (fn + '.edits.json')).write_text('{}', 'utf-8')
            (sess / 'mod' / (fn + '.changes.json')).write_text('[]', 'utf-8')

        orig_state = dict(app.STATE)
        orig_run = app.run_tool
        imported = []

        def fake_run(args, timeout=120):
            imported.append(args)
            return ''

        def cleanup():
            app.run_tool = orig_run
            app.STATE.clear()
            app.STATE.update(orig_state)

        self.addCleanup(cleanup)
        app.run_tool = fake_run
        app.STATE.update({
            'session': str(sess), 'entryId': 1,
            'slots': [
                {'file': 'sdimg_SAVEDATASARC0001', 'modified': True, 'changes': [{'kind': 'bank'}], 'applied': {'money': []}},
                {'file': 'sdimg_SAVEDATASARC0002', 'modified': True, 'changes': [{'kind': 'cash'}], 'applied': {'money': []}},
            ],
        })
        app.job_restore('sdimg_SAVEDATASARC0001')
        self.assertEqual(len(imported), 1)
        self.assertEqual(imported[0][4], 'sdimg_SAVEDATASARC0001')
        self.assertFalse(app.STATE['slots'][0]['modified'])
        self.assertTrue(app.STATE['slots'][1]['modified'])
        self.assertFalse((sess / 'mod' / 'sdimg_SAVEDATASARC0001.edits.json').exists())
        self.assertTrue((sess / 'mod' / 'sdimg_SAVEDATASARC0002.edits.json').exists())


class BuildScriptsTest(unittest.TestCase):
    def test_all_engine_modules_in_pyinstaller_hidden_imports(self):
        import re
        repo = ENGINE.parent
        engine_mods = {p.stem for p in ENGINE.glob('*.py') if p.stem != 'main'}
        for script_name in ('build_windows.bat', 'build_linux.sh', 'build_macos.sh'):
            txt = (repo / 'scripts' / script_name).read_text('utf-8')
            listed = set(re.findall(r'--hidden-import\s+([A-Za-z0-9_]+)', txt))
            missing = sorted(engine_mods - listed)
            self.assertEqual(missing, [], f'{script_name} missing hidden imports: {missing}')
            self.assertNotIn('saveindex', listed, f'{script_name} still lists nonexistent saveindex')
            self.assertNotIn('statmeanings', listed, f'{script_name} still lists misspelled statmeanings')


class GarlicOutageAndRetryDecryptTest(unittest.TestCase):
    def test_garlic_5xx_raises_garlic_unavailable(self):
        import garlic
        g = garlic.Garlic(key='A' * 32)
        g._curl = lambda args, **kw: (500, {'content-type': 'text/html'}, b'<html><title>Garlic is roasted</title></html>')
        with self.assertRaises(garlic.GarlicUnavailable) as ctx:
            g._json(['https://garlicsaves.com/api/v1/jobs'])
        self.assertEqual(ctx.exception.status, 500)
        self.assertIn('HTTP 500', str(ctx.exception))

        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / 'out.zip'
            g._curl = lambda args, **kw: (503, {'content-type': 'text/html'}, b'unavailable')
            with self.assertRaises(garlic.GarlicUnavailable) as ctx2:
                g._result('job123', str(out))
            self.assertEqual(ctx2.exception.status, 503)

    def test_start_job_handles_5xx_cleanly_and_preserves_full_traceback_lines(self):
        import garlic, time

        orig_job = dict(app.JOB)
        def restore():
            app.JOB.clear()
            app.JOB.update(orig_job)
        self.addCleanup(restore)

        def fail_500():
            raise garlic.GarlicUnavailable(500)

        app.start_job('download', fail_500)
        for _ in range(100):
            if app.JOB['status'] != 'running':
                break
            time.sleep(0.02)
        self.assertEqual(app.JOB['status'], 'error')
        self.assertEqual(app.JOB['error']['code'], 'garlic_unavailable')
        self.assertIn('HTTP 500', app.JOB['error']['detail'])

        def fail_boom():
            raise RuntimeError('final_exception_line_must_not_be_truncated')

        app.start_job('download', fail_boom)
        for _ in range(100):
            if app.JOB['status'] != 'running':
                break
            time.sleep(0.02)
        self.assertEqual(app.JOB['status'], 'error')
        self.assertEqual(app.JOB['error']['code'], 'internal')
        joined = '\n'.join(x['m'] for x in app.JOB['log'])
        self.assertIn('RuntimeError: final_exception_line_must_not_be_truncated', joined)

    def test_pending_decrypt_summary_and_retry_decrypt_without_ps5(self):
        import sqlite3, struct, time
        self.assertIn('/api/retry-decrypt', app.NEEDS_SIGNIN)

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tmp_data = pathlib.Path(tmp.name)
        sess_name = time.strftime('%Y%m%d-%H%M%S')
        sess = tmp_data / 'consoles' / 'AABBCCDDEEFF' / 'sessions' / sess_name
        lib = sess / 'lib'
        save_dir = lib / 'Saves' / '12e122c9' / 'PPSA01547'
        meta_dir = lib / 'Transfer-Metadata'
        save_dir.mkdir(parents=True)
        meta_dir.mkdir(parents=True)

        # Minimal metadata.db matching transfer layout
        db = sqlite3.connect(str(meta_dir / 'metadata.db'))
        db.execute('CREATE TABLE dir_entry_info_tbl (id INTEGER, path TEXT)')
        db.execute('CREATE TABLE user_info_tbl (user_id INTEGER, user_name TEXT, login_id TEXT, online_id TEXT)')
        db.execute('INSERT INTO dir_entry_info_tbl VALUES (?, ?)', (44, '/user/home/12e122c9/savedata_prospero/PPSA01547/'))
        db.execute('INSERT INTO user_info_tbl VALUES (?, ?, ?, ?)', (0x12e122c9, 'Tester', '', ''))
        db.commit()
        db.close()

        enc_img = save_dir / 'sdimg_SAVEDATASARC0001'
        enc_img.write_bytes(b'\x02' + b'\x00' * 127)

        # Build a valid minimal param.sfo + decrypted JSAV save returned by stubbed G.decrypt
        def make_min_sfo():
            key = b'SUBTITLE\x00'
            val = b'Test Mission\x00'
            kt_off = 20 + 16
            dt_off = kt_off + len(key)
            buf = bytearray(max(dt_off + len(val), 0x1c0))
            struct.pack_into('<4sIIII', buf, 0, b'\x00PSF', 0x101, kt_off, dt_off, 1)
            struct.pack_into('<HHIII', buf, 20, 0, 0x204, len(val), len(val), 0)
            buf[kt_off:kt_off + len(key)] = key
            buf[dt_off:dt_off + len(val)] = val
            buf[0x15c:0x164] = bytes.fromhex('0102030405060708')
            return bytes(buf)

        save_bytes = _make_full_save()
        orig_data, orig_state = app.DATA, dict(app.STATE)
        orig_reach, orig_dec = app.G.reachable, app.G.decrypt

        def cleanup():
            app.DATA = orig_data
            app.STATE.clear()
            app.STATE.update(orig_state)
            app.G.reachable = orig_reach
            app.G.decrypt = orig_dec

        self.addCleanup(cleanup)
        app.DATA = tmp_data
        app.STATE.update({
            'console': {'host': '192.168.1.50', 'name': 'PS5', 'hostId': 'AABBCCDDEEFF', 'firmware': '14230000'},
            'paired': True, 'session': None, 'slots': [], 'skipped': [], 'users': [], 'readyToUpload': False,
        })

        pend = app.pending_decrypt_summary()
        self.assertIsNotNone(pend)
        self.assertEqual(pend['name'], sess_name)
        self.assertEqual(pend['slotCount'], 1)
        self.assertEqual(pend['user'], 'Tester')

        app.G.reachable = lambda: True
        def fake_decrypt(img_path, out_dir, on_status=None):
            top = pathlib.Path(out_dir) / pathlib.Path(img_path).name
            (top / 'sce_sys').mkdir(parents=True, exist_ok=True)
            (top / 'sce_sys' / 'param.sfo').write_bytes(make_min_sfo())
            (top / 'SARC0001').write_bytes(save_bytes)
            return str(top)
        app.G.decrypt = fake_decrypt

        app.job_retry_decrypt()
        self.assertEqual(app.STATE['session'], str(sess))
        self.assertEqual(len(app.STATE['slots']), 1)
        self.assertEqual(app.STATE['slots'][0]['file'], 'sdimg_SAVEDATASARC0001')
        self.assertIsNone(app.pending_decrypt_summary())


if __name__ == '__main__':
    unittest.main()
