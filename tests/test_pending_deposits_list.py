# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""BuckMe's pending deposits listed one by one on the Money tab (money.pending_deposits), read only."""
import unittest
from pathlib import Path

import synth  # noqa: F401  (adds engine/ to sys.path)
import money as M
import test_money_pending as T

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


def entry(n, amount, payer=0, note=0, owner=0xc0000003, uid='fc39f622-23a1-10e3-8331-7707d68327fa'):
    return {M.K_ENTRY: n, M.K_OWNER: owner, '$0xf0e40798': {'$data': '0x%08x' % payer}, '$0x37f7ebed': {'$data': '0x%08x' % note},
            M.K_DELTA: amount, M.K_BALANCE: -1, M.K_PENDING_UUID: {'$data': uid}}


class Deposits(unittest.TestCase):
    def test_names_codes_and_order(self):
        d = M.pending_deposits([entry(3, 158400, M.joaat('tyrone'), 0x4c4b5c91, 0xc0000002), entry(9, 71280, 0x12345678, 0x9abcdef0), entry(4, 10)])
        self.assertEqual([x['entry'] for x in d], [9, 4, 3])
        self.assertEqual((d[2]['payer'], d[2]['note'], d[2]['owner'], d[2]['amount'], d[2]['own']), ('Tyrone', 'Buck Yourself', 'lucia', 158400, False))
        self.assertEqual((d[0]['payer'], d[0]['payerId'], d[0]['note'], d[0]['noteId'], d[0]['owner']), (None, '12345678', None, '9abcdef0', 'jason'))
        self.assertEqual((d[1]['payerId'], d[1]['noteId'], d[1]['own']), (None, None, False))

    def test_the_fence_and_its_note_have_names(self):
        self.assertEqual((M.joaat('cuban_fence'), M.joaat('pay_n_spray')), (0x72835a4a, 0x727d30ec))
        d = M.pending_deposits([entry(1, 71280, 0x72835a4a, 0x03887950)])[0]
        self.assertEqual((d['payer'], d['note']), ('Cuban fence', 'Ur cut.'))

    def test_another_shape_is_left_out(self):
        self.assertEqual(M.pending_deposits([{M.K_ENTRY: 1, M.K_DELTA: 5}]), [])

    def test_what_save_garage_queued_is_told_apart_and_adds_up(self):
        b = T.make_save(pending_qty=None)
        item = next(x for x in M.scan(b)['items'] if x['kind'] == 'pending')
        out, _ = M.patch(b, [{'inv': item['inv'], 'idx': item['idx'], 'value': item['value'], 'newValue': item['chunkSize'] * 2 + 7}])
        got = next(x for x in M.scan(out)['items'] if x['kind'] == 'pending')
        self.assertEqual(sum(x['amount'] for x in got['deposits']), got['value'])
        self.assertEqual([x['own'] for x in got['deposits']], [True] * 3)

    def test_the_page_lists_them(self):
        self.assertIn("${x.kind === 'pending' ? depositList(x) : ''}", JS)


if __name__ == '__main__':
    unittest.main()
