# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""A send-back finds the way to the PS5 by itself: over IPv4 when this computer has no IPv6 address, from IPv4 to IPv6 as
well as from IPv6 to IPv4, each once, and what got through is remembered in config.json, whatever chose it. Only when
nothing is left to try does the page say that the home network is in the way, in plain words.
tests/sendback_sim.py's simulated PS5 against the real dt_source, then the real job_upload over its lines."""
import ipaddress
import json
import re
import shutil
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import synth  # noqa: F401  (adds engine/ to sys.path)
import nodescript
import sendback_sim as sim
import test_sendback_v6stall_157 as v6

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
HOST = v6.CONSOLE['hostId']


@unittest.skipUnless(v6.ipv6_loopback(), 'needs an IPv6 loopback address')
class Ways(v6.Upload):
    def go(self, name, cfg=None, error=None, **kw):
        r = sim.ps5_run(name, 20)
        self.assertEqual(r['outcome'], sim.PS5_SCENARIOS[name][3], '\n'.join(r['lines'][-40:]))
        lines = [l for l in r['lines'] if 'gfp5 chunk' not in l.lower()]
        if error is None:
            stages, logs, env = self.upload(lines, paths=v6.SIM_PATHS, cfg=cfg, **kw)
            self.assertEqual(stages[-1].args, ('uploaded',))
        else:
            stages, logs, env = self.upload(v6.Lines(lines, hold=False), error=error, cfg=cfg, **kw)
        return r, [c.kwargs.get('hint') for c in stages], logs

    def known(self, worked):
        return {'sendIpv4': {HOST: {'at': 1, 'worked': worked}}}

    def test_no_ipv6_address_here_starts_over_ipv4(self):
        r, hints, logs = self.go('no_pc_v6')
        self.assertEqual({kind for kind, _ in r['answers']}, {'legacy'})
        self.assertEqual(r['closed_by_save_garage'], 0)                        # nothing had to fail first
        self.assertEqual([h for h in hints if h], [])                          # and nothing is asked of the player
        self.assertTrue(any('has no IPv6 address on the network' in l for l in logs), logs)
        self.assertTrue(self.remembered[HOST]['worked'])

    def test_a_remembered_ipv4_that_no_longer_works_goes_on_over_ipv6(self):
        for name in ('v4_stall_to_v6', 'v4_refused_to_v6'):
            with self.subTest(name):
                r, hints, logs = self.go(name, cfg=self.known(True))
                self.assertEqual([kind for kind, _ in r['answers']], ['legacy', 'extended', 'extended'])
                self.assertIn({'code': 'ipv6_fallback', 'platform': sys.platform}, hints)
                self.assertFalse(self.remembered)                              # the next send starts over IPv6

    def test_a_ps5_that_takes_its_time_over_ipv4_is_left_alone(self):
        r, hints, logs = self.go('v4_slow', cfg=self.known(False))
        self.assertEqual([kind for kind, _ in r['answers']], ['legacy', 'legacy'])
        self.assertEqual([l for l in r['lines'] if l.startswith('[fallback]')], [])
        self.assertEqual((r['closed_by_save_garage'], [h for h in hints if h]), (0, []))
        self.assertTrue(self.remembered[HOST]['worked'])

    def test_both_tried_once_then_said(self):
        for name, cfg in (('both_blocked', None), ('both_blocked_v4_first', self.known(True))):
            with self.subTest(name):
                r, hints, logs = self.go(name, cfg=cfg, error='upload_failed')
                self.assertEqual(len(r['answers']), 2)
                self.assertEqual([h for h in hints if h and h['code'] == 'no_way_through'],
                                 [{'code': 'no_way_through', 'platform': sys.platform, 'both': True}])

    def test_the_players_own_switch_is_remembered_once_it_worked(self):
        self.go('v4_remembered', ipv4=True)
        self.assertTrue(self.remembered[HOST]['worked'])
        self.go('v6_ok')
        self.assertIsNone(self.remembered)


class HasIPv6(unittest.TestCase):
    def test_only_a_known_adapter_without_one_counts_as_none(self):
        from poc import dt_source as dt
        sock = Mock()
        sock.getsockname.return_value = ('192.168.1.20', 1004)
        for rows, want in (({'en0': ['192.168.1.20']}, False), ({'en0': ['192.168.1.20', 'fe80::1%en0']}, True),
                           ({'en0': ['192.168.1.20', '2001:db8::1']}, dt.is_global_ipv6(ipaddress.ip_address('2001:db8::1'))),
                           ({'en0': ['192.168.1.20', 'fd12::1']}, False), ({'en1': ['10.0.0.5']}, True), ({}, True)):
            with self.subTest(rows), patch.object(dt, 'adapter_addresses', return_value=rows):
                self.assertEqual(dt.has_ipv6(sock), want)
        with patch.object(dt, 'adapter_addresses', side_effect=OSError):
            self.assertTrue(dt.has_ipv6(sock))


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Card(unittest.TestCase):
    CODE = JS[JS.index("    if (hint?.code === 'ipv6_fallback') {"):JS.index("    if (hint?.code === 'ipv6_no_global') {")]

    def card(self, **hint):
        js = ('const T = s => s, esc = s => s, helpLink = () => "", guideLink = () => "", MAC_FIREWALL = "[mac]", IPV6_HOW = {linux: "[how]"};'
              'const f = hint => {%s return ""};console.log(JSON.stringify(f(%s)))' % (self.CODE, json.dumps(hint)))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_a_switch_asks_nothing_and_names_no_protocol(self):
        got = self.card(code='ipv6_fallback')
        self.assertIn('You don’t need to change any settings.', got)
        self.assertNotIn('IPv', got)

    def test_what_to_check_fits_the_computer(self):
        both = self.card(code='no_way_through', platform='win32', both=True)
        self.assertIn('neither got through', both)
        self.assertIn('Windows Firewall', both)
        self.assertNotIn('IPv6', both)
        one = self.card(code='no_way_through', platform='linux', both=False)
        self.assertIn('Turn IPv6 on', one)
        self.assertNotIn('Firewall', one)
        self.assertIn('[mac]', self.card(code='no_way_through', platform='darwin', both=True))

    def test_every_language(self):
        texts = [t for t in re.findall(r"'([A-Z][^'<]{25,})'", self.CODE)]
        self.assertEqual(len(texts), 12)
        for f in (ROOT / 'ui' / 'i18n').glob('*.json'):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual([t for t in texts if not d.get(t)], [], f.stem)


if __name__ == '__main__':
    unittest.main()
