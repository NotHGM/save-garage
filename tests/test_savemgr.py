"""Synthetic SaveMgr protocol tests. No console, account, or live saves."""
import email.message
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from test_platforms import money_jsav
from test_webedit_168 import request
import app
import savemgr


class Reply:
    status = 200

    def __init__(self, data):
        self.data = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.headers = email.message.Message()
        self.headers['Content-Type'] = 'application/octet-stream' if isinstance(data, bytes) else 'application/json'

    def read(self, limit):
        return self.data[:limit]


class Console:
    def __init__(self):
        self.original = money_jsav()
        self.files = {'SARC0001': self.original, 'memory.dat': money_jsav(bank=400)}
        self.saves = [
            dict(uid='00000001', title_id='PPSA01547', save_name='sdimg_SAVEDATASARC0001',
                 path='/fake/one', type='ps5', usb=False, backup=False),
            dict(uid='00000002', title_id='PPSA38500', save_name='sdimg_sce_sdmemory',
                 path='/fake/two', type='ps5', usb=False, backup=False)]
        self.mounted = None
        self.transfer = None
        self.calls = []
        self.fail = None

    def request(self, method, path, body, headers):
        url = urlsplit(path)
        action = url.path.removeprefix('/api/')
        self.calls.append(action)
        assert headers['Origin'] == 'http://192.168.1.10:8082'
        assert headers['X-Garlic-Local'] == '1'
        assert headers.get('X-Garlic-Transfer') == self.transfer
        assert method == ('POST' if action.startswith(('transfer_', 'plugins/')) else 'GET')
        args = {k: v[0] for k, v in parse_qs(url.query).items()}
        if action == self.fail:
            self.response = Reply({'error': 'Simulated failure'})
        elif action == 'users':
            self.response = Reply({'users': [{'id': uid, 'name': 'Profile ' + uid}
                                             for uid in sorted({s['uid'] for s in self.saves})]})
        elif action == 'saves':
            self.response = Reply({'saves': self.saves})
        elif action == 'status':
            self.response = Reply({'mounted': bool(self.mounted), 'save_path': self.mounted or ''})
        elif action == 'transfer_begin':
            self.transfer = '0123456789abcdef'
            self.response = Reply({'ok': True, 'id': self.transfer})
        elif action == 'mount':
            save = self.saves[int(args['idx'])]
            assert not self.mounted and args['slot'] == save['save_name']
            assert args['uid'] == save['uid'] and args['title'] == save['title_id']
            self.mounted = save['path']
            self.response = Reply(save)
        elif action == 'unmount':
            self.mounted = None
            self.response = Reply({'ok': True})
        elif action in ('transfer_end', 'transfer_cancel'):
            assert not self.mounted
            self.transfer = None
            self.response = Reply({'ok': True, 'cancelled': action == 'transfer_cancel'})
        elif action in ('plugins/read', 'plugins/apply'):
            assert self.mounted and headers['Content-Type'] == 'application/octet-stream'
            name = args['name']
            if action == 'plugins/read':
                self.response = Reply(self.files[name])
            else:
                count = int(args['size'])
                assert body[:count] == self.files[name]
                self.files[name] = body[count:]
                self.response = Reply({'ok': True})
        else:
            raise AssertionError(action)

    def getresponse(self):
        return self.response

    def close(self):
        pass


class SaveMgrTest(unittest.TestCase):
    def setUp(self):
        self.console = Console()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for ctx in (patch.object(app, 'DATA', Path(temp.name)), patch.object(app, 'WEBEDIT', False),
                    patch.dict(app.JOB, {'status': 'idle'}), patch.dict(app.LOCAL_PREVIOUS, {}, clear=True),
                    patch.dict(app.SAVE_MGR_CLEANUP, {}, clear=True),
                    patch.dict(app.STATE, {'session': None, 'slots': [], 'localEdit': False, 'platform': None,
                                           'encrypted': None, 'selectionId': 'x' * 24, 'saveMgr': None}),
                    patch.object(app, 'stage'), patch.object(app, 'log'),
                    patch.object(savemgr.http.client, 'HTTPConnection', return_value=self.console)):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.host = {'host': '192.168.1.10'}

    def action(self, action, **body):
        return request('POST', '/api/local-savemgr/' + action, body)

    def open(self, index=0):
        code, listing = self.action('list', **self.host)
        self.assertEqual(code, 200)
        chosen = listing['slots'][index]
        self.console.saves.reverse()  # SaveMgr changes its index order between listing and mounting.
        code, state = self.action('open', id=chosen['id'], **self.host)
        self.assertEqual(code, 200, state)
        self.assertIsNone(self.console.mounted)
        self.assertIsNone(self.console.transfer)
        self.assertEqual(state['saveMgr']['name'], chosen['name'])
        self.assertNotIn('original', state['saveMgr'])
        return state['selectionId']

    def edit(self):
        slot = app.STATE['slots'][0]
        cash = next(i for i in slot['items'] if i['kind'] == 'cash')
        app.job_patch(slot['file'], {'money': [dict(cash, newValue=cash['value'] + 1)]})
        return app.local_result(slot).read_bytes()

    def test_round_trip(self):
        selection = self.open()
        edited = self.edit()
        self.assertNotEqual(edited, self.console.original)
        self.assertEqual(self.action('apply', selectionId='stale')[0], 409)
        code, state = self.action('apply', selectionId=selection)
        self.assertEqual(code, 200, state)
        self.assertFalse(state['localEdit'])
        self.assertIsNone(state['saveMgr'])
        self.assertEqual(self.console.files['SARC0001'], edited)
        self.assertEqual(self.console.files['memory.dat'], money_jsav(bank=400))
        self.assertEqual(self.console.calls.count('plugins/apply'), 1)
        self.assertIsNone(self.console.mounted)
        self.assertIsNone(self.console.transfer)

    def test_stale_autosave_is_not_overwritten(self):
        selection = self.open(1)
        self.edit()
        changed = money_jsav(cash=950)
        self.console.files['memory.dat'] = changed
        self.assertEqual(self.action('apply', selectionId=selection)[0], 409)
        self.assertNotIn('plugins/apply', self.console.calls)
        self.assertIsNone(self.console.mounted)
        self.assertIsNone(self.console.transfer)
        self.assertTrue(app.STATE['localEdit'])

    def test_mounted_elsewhere_and_http_200_error(self):
        key = self.action('list', **self.host)[1]['slots'][0]['id']
        self.console.mounted = '/fake/another'
        self.assertEqual(self.action('open', id=key, **self.host)[0], 409)
        self.assertNotIn('unmount', self.console.calls)
        self.console.mounted = None
        self.console.fail = 'plugins/read'
        self.assertEqual(self.action('open', id=key, **self.host)[0], 409)
        self.assertIsNone(self.console.mounted)
        self.assertEqual(self.console.calls[-1], 'transfer_cancel')
        self.assertFalse(app.STATE['localEdit'])

    def test_cleanup_retry_never_resends_edits(self):
        selection = self.open()
        self.edit()
        self.console.fail = 'unmount'
        code, result = self.action('apply', selectionId=selection)
        self.assertEqual((code, result['error']), (409, 'savemgr_cleanup'))
        self.assertEqual(self.action('cleanup', **self.host)[1]['error'], 'savemgr_cleanup')
        self.assertEqual(self.action('list', **self.host)[1]['error'], 'savemgr_cleanup')
        self.console.fail = None
        self.assertEqual(self.action('cleanup', **self.host)[0], 200)
        self.assertEqual(self.console.calls.count('plugins/apply'), 1)
        self.assertIsNone(self.console.mounted)
        self.assertIsNone(self.console.transfer)

    def test_failed_write_leaves_the_local_edit_open(self):
        selection = self.open(1)
        edited = self.edit()
        self.console.fail = 'plugins/apply'
        self.assertEqual(self.action('apply', selectionId=selection)[0], 409)
        self.assertTrue(app.STATE['localEdit'])
        self.assertEqual(app.local_result(app.STATE['slots'][0]).read_bytes(), edited)
        self.assertEqual(self.console.files['memory.dat'], money_jsav(bank=400))
        self.assertIsNone(self.console.mounted)
        self.assertIsNone(self.console.transfer)

    def test_all_slots_are_selectable_in_order(self):
        self.console.saves.append(dict(self.console.saves[0], save_name='sdimg_SAVEDATASARC0000',
                                       path='/fake/three'))
        self.console.files['SARC0000'] = money_jsav(bank=300)
        slots = self.action('list', **self.host)[1]['slots']
        self.assertEqual([s['name'] for s in slots], ['SARC0000', 'SARC0001', 'memory.dat'])
        for slot in slots:
            code, state = self.action('open', id=slot['id'], **self.host)
            self.assertEqual(code, 200, state)
            self.assertEqual(state['saveMgr']['name'], slot['name'])
            app.close_decrypted(state['selectionId'])

    def test_only_local_installed_slots(self):
        for extra in ({'backup': True}, {'usb': True}, {'type': 'ps4'}, {'title_id': 'PPSA99999'},
                      {'save_name': 'sdimg_SAVEDATAPlayer'}):
            self.console.saves.append(dict(self.console.saves[0], **extra))
        self.assertEqual(len(self.action('list', **self.host)[1]['slots']), 2)
        for host in ('127.0.0.1', 'example.org', '192.168.1.10:8082', '169.254.169.254', '8.8.8.8'):
            self.assertEqual(self.action('list', host=host)[0], 409)
        with patch.object(app, 'WEBEDIT', True):
            self.assertEqual(self.action('list', **self.host)[0], 403)
