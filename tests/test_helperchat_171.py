# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The helper chat (1.71.0): what is sent and what never is (engine/helper.py), what the page does with an answer
(ui/helper.js), and the list the service knows (ui/helper-catalog.json)."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tools'), str(ROOT / 'tests')]
import synth  # noqa: E402,F401
import helper  # noqa: E402
import i18nlook  # noqa: E402
import nodescript  # noqa: E402

UI = ROOT / 'ui'
JS = (UI / 'helper.js').read_text('utf-8')
LANGS = 'ar cs de es fr hu it ja ko nl pl pt-BR ru tr vi zh-CN zh-TW'.split()


def sent(text, **more):
    return json.loads(helper.request({'messages': [{'role': 'user', 'text': text}], **more}))


class Sent(unittest.TestCase):
    def test_codes_addresses_and_names_stay_here(self):
        for text, gone in (('mail me: some.one+x@example.co.uk thanks', 'example'), ('my ps5 is 192.168.1.44', '192.168'), ('fe80:0:0:1:2:3:4:5', 'fe80'),
                           (r'C:\Users\Marta\AppData\Local', 'Marta'), ('/home/marta/saves', 'marta'), ('/Users/marta/x', 'marta'),
                           ('SG2-L-JYB8ZAAAABBBBCCCCDDDD', 'JYB8Z'), ('SGBODY1-4fccae9a.58157bcd.530fa87a', '4fccae9a'),
                           ('account 5e2f9a1b3c4d5e6f', '5e2f9a1b'), ('code 123456789012', '123456789')):
            self.assertNotIn(gone, sent(text)['messages'][0]['text'], text)

    def test_plain_words_and_small_numbers_go_as_typed(self):
        for text in ('give me 2000000 in the bank', 'error CE-112025-1 and NW-102248-7', 'hash 0x882C9D77', 'wie füge ich ein Auto hinzu?', '車を追加'):
            self.assertEqual(sent(text)['messages'][0]['text'], text)

    def test_only_the_named_facts(self):
        q = sent('hi', facts={'saveOpen': True, 'slot': 'Manual save 3', 'unsaved': 4, 'error': 'ps5_gone', 'money': 5, 'path': '/x', 'experimental': 'yes'},
                 lang='pt-BR', page='edit/garage/add', platform='xbox', save='SECRET', extra={'a': 1})
        self.assertEqual(q['facts'], {'saveOpen': True, 'slot': 'Manual save 3', 'unsaved': 4, 'error': 'ps5_gone'})
        self.assertEqual((q['lang'], q['page'], q['platform']), ('pt-BR', 'edit/garage/add', 'xbox'))
        self.assertEqual(set(q), {'v', 'lang', 'platform', 'os', 'page', 'facts', 'messages'})

    def test_odd_values_become_empty(self):
        q = sent('hi', lang='<b>', page='../../etc', platform='toaster', facts=['x'])
        self.assertEqual((q['lang'], q['page'], q['platform'], q['facts']), ('en', '', '', {}))

    def test_the_last_ten_messages_and_a_size(self):
        msgs = [{'role': 'user' if i % 2 == 0 else 'helper', 'text': '%d ' % i + 'x' * 5000} for i in range(31)]
        raw = helper.request({'messages': msgs})
        got = json.loads(raw)['messages']
        self.assertLessEqual(len(raw), helper.MAX_BODY)
        self.assertLessEqual(len(got), helper.MAX_MESSAGES)
        self.assertTrue(got[-1]['text'].startswith('30 '))
        self.assertTrue(all(len(m['text']) <= helper.MAX_TEXT for m in got))

    def test_nothing_asked(self):
        for body in (None, {}, {'messages': []}, {'messages': [{'role': 'user', 'text': '   '}]}, {'messages': [{'role': 'helper', 'text': 'x'}]}, {'messages': [{'role': 'system', 'text': 'x'}]}):
            self.assertRaises(ValueError, helper.request, body)


class Answers(unittest.TestCase):
    def test_an_answer_is_cut_to_what_the_page_takes(self):
        got = helper.answer(200, json.dumps({'answer': ' Hi ' + 'y' * 9000, 'actions': [{'id': 'bank_set', 'args': {'amount': 5, 'x': [1]}}, {'id': 'A B'}, 'z'],
                                             'places': ['add-a-car', 7, '../x', 'a', 'b', 'c'], 'suggest': ['One?', 3, 'Two?', 'Three?'], 'left': 12, 'more': 1}).encode())
        self.assertEqual(len(got['answer']), 4000)
        self.assertEqual(got['actions'], [{'id': 'bank_set', 'args': {'amount': 5}}])
        self.assertEqual((got['places'], got['suggest'], got['left']), (['add-a-car', 'a', 'b'], ['One?', 'Two?'], 12))
        self.assertNotIn('more', got)

    def test_every_refusal_has_its_state(self):
        for status, body, state in ((403, b'', 'refused'), (401, b'{}', 'clock'), (429, b'{"error":"limit","retry":60}', 'limit'), (503, b'{"error":"busy"}', 'busy'),
                                    (503, b'{"error":"budget"}', 'off'), (500, b'<html>', 'unavailable'), (200, b'{"answer":""}', 'unavailable'), (200, b'nope', 'unavailable')):
            with self.assertRaises(helper.HelperError) as e:
                helper.answer(status, body)
            self.assertEqual(e.exception.state, state, (status, body))


class Ask(unittest.TestCase):
    BODY = {'messages': [{'role': 'user', 'text': 'hello'}]}

    def test_no_token_asks_nothing(self):
        h = helper.Helper('/nowhere', token='', poster=lambda *a: self.fail('asked'))
        self.assertFalse(h.available())
        self.assertEqual(h.ask(self.BODY), {'state': 'no_token'})

    def test_off_switch(self):
        with mock.patch.object(helper, 'URL', 'off'):
            self.assertFalse(helper.Helper('/nowhere', token='ab' * 32).available())

    def test_the_install_number_is_not_the_install_id(self):
        import installtoken
        with tempfile.TemporaryDirectory() as d:
            seen = []
            h = helper.Helper(lambda: d, version='1.71.0', token='ab' * 32, poster=lambda raw, token, install, ver: seen.append((install, ver)) or (200, b'{"answer":"Hi"}'))
            self.assertEqual(h.ask(self.BODY)['answer'], 'Hi')
            iid = installtoken.install_id(d)
        self.assertRegex(seen[0][0], r'^[0-9a-f]{32}$')
        self.assertNotIn(seen[0][0], iid)
        self.assertEqual(seen[0][1], '1.71.0')

    def test_a_failure_is_a_state_and_the_next_question_works(self):
        def fail(*a):
            raise helper.HelperError('network')
        h = helper.Helper('/nowhere', token='ab' * 32, poster=fail)
        h.install = lambda: ''
        self.assertEqual(h.ask(self.BODY), {'state': 'network'})
        h.poster = lambda *a: (429, b'{"error":"limit","retry":60}')
        self.assertEqual(h.ask(self.BODY), {'state': 'limit', 'retry': 60})

    @unittest.skipIf(os.name == 'nt', 'a shell script stands in for curl')
    def test_the_request_is_signed_and_goes_on_stdin(self):
        import relayworker
        with tempfile.TemporaryDirectory() as d:
            curl, out = Path(d) / 'curl', Path(d) / 'args'
            curl.write_text('#!/bin/sh\nfor a in "$@"; do printf "%%s\\n" "$a" >> "%s"; done\ncat > "%s.in"\nprintf "HTTP/1.1 200 OK\\r\\nContent-Length: 2\\r\\n\\r\\n{}"\n' % (out, out))
            curl.chmod(0o755)
            try:
                helper.post(b'{"v":1}', 'ab' * 32, install='c' * 32, version='1.71.0', url='https://example.test/helper/ask', curl=str(curl))
            except helper.HelperError:
                pass                                            # what the stand-in prints isn't the point
            args, body = out.read_text().splitlines(), Path(str(out) + '.in').read_bytes()
        self.assertEqual(body, b'{"v":1}')
        when = int(next(a for a in args if a.startswith('X-SG-Time: ')).split(': ')[1])
        self.assertIn('X-SG-Auth: ' + relayworker.sign('ab' * 32, b'{"v":1}', when), args)
        self.assertNotIn('ab' * 32, '\n'.join(args))
        self.assertIn('https://example.test/helper/ask', args)


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def run_js(self, code):
        r = nodescript.run(['node', '--input-type=module', '-e', 'const H = await import(%s);\n%s' % (json.dumps((UI / 'helper.js').as_uri()), code)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_text_of_an_answer_is_never_html(self):
        esc = "const esc = v => String(v).replace(/[&<>\"']/g, c => '&#' + c.charCodeAt(0) + ';');"
        got = self.run_js(esc + r'''const f = t => H.format(t, esc);
console.log(JSON.stringify([f('<img src=x onerror=alert(1)> **<b>x</b>**'), f('One\n\n1. First\n\n2. Second\n- dot\nEnd'), f('See https://savegarage.dev/guide#send. Not https://evil.example/x or https://savegarage.dev.evil.example/'), f('## Title')]));''')
        self.assertNotIn('<img', got[0]); self.assertNotIn('<b>', got[0]); self.assertIn('<strong>', got[0])
        self.assertEqual(got[1], '<p>One</p><ol><li>First</li><li>Second</li></ol><ul><li>dot</li></ul><p>End</p>')
        self.assertIn('<a href="https://savegarage.dev/guide#send" target="_blank"', got[2])
        self.assertNotIn('evil.example/x"', got[2]); self.assertNotIn('href="https://savegarage.dev.evil', got[2])
        self.assertEqual(got[3], '<p>Title</p>')

    def test_only_arguments_in_range(self):
        got = self.run_js('''const a = id => H.ACTIONS.find(x => x.id === id), t = (id, x) => H.argsOf(a(id), x);
console.log(JSON.stringify([t('bank_set', {amount: 5}), t('bank_set', {amount: '700'}), t('bank_set', {amount: 2000001}), t('bank_set', {amount: -1}), t('bank_set', {}), t('max_character', {who: 'Jason'}), t('max_character', {who: 'x"]'}), t('car_find', {query: '  red   sultan '}), t('car_find', {query: 'x'.repeat(41)}), t('ammo_fill_all', {a: 1})]));''')
        self.assertEqual(got, [{'amount': 5}, {'amount': 700}, None, None, None, {'who': 'jason'}, None, {'query': 'red sultan'}, None, {}])

    def test_the_list_for_the_service_is_up_to_date(self):
        import gen_helper_catalog as g
        text = g.make()
        self.assertEqual((UI / 'helper-catalog.json').read_text('utf-8'), text, 'run python3 tools/gen_helper_catalog.py')
        c = json.loads(text)
        ids = [p['id'] for p in c['places']]
        self.assertGreater(len(ids), 250)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(helper.ID_RE.match(i) for i in ids + [a['id'] for a in c['actions']]))

    def test_every_button_an_action_presses_is_on_the_page(self):
        app = (UI / 'app.js').read_text('utf-8')
        sels = self.run_js('''console.log(JSON.stringify(H.ACTIONS.map(a => [a.id, a.press ? a.press({who: 'both'}) : a.set ? a.set({amount: 1})[0] : ''])));''')
        for id_, sel in sels:
            for act in re.findall(r'data-act="([\w-]+)"', sel):
                self.assertTrue('data-act="%s"' % act in app or "'%s'" % act in app, (id_, act))


class Wiring(unittest.TestCase):
    APP = (UI / 'app.js').read_text('utf-8')

    def test_only_where_the_engine_offers_it(self):
        self.assertIn("const helperHas = () => !WEB && S.state?.helper?.available === true;", self.APP)
        self.assertIn('id="helper-pill" type="button" data-act="helper" aria-haspopup="dialog" hidden', (UI / 'index.html').read_text('utf-8'))
        self.assertIn("if (a === 'helper')", self.APP)

    def test_the_helper_never_writes_a_save(self):
        self.assertEqual(re.findall(r"app\.api\('([^']+)'", JS), ['/api/helper'])

    def test_consent_comes_before_the_first_question(self):
        ask = JS[JS.index('async function ask('):]
        self.assertIn('|| !ok) return;', ask[:ask.index('chat.push')])

    def test_in_every_language(self):
        c = json.loads((UI / 'helper-catalog.json').read_text('utf-8'))
        texts = [t for a in c['actions'] for t in (a['title'], a['does'])]
        texts += re.findall(r"^  \w+: '([^']+)'", JS[JS.index('export const WHY'):JS.index('const START')], re.M)
        texts += re.findall(r"'([^']+)'", re.search(r'const START = \[(.*?)\];', JS).group(1))
        body = JS[JS.index('export function createHelper'):]
        texts += [m.strip() for m in re.findall(r'>([^<>${}`]*[A-Za-z][^<>${}`]{2,})<', body)]
        texts += re.findall(r'(?:aria-label|title|placeholder)="([^"$]+)"', body)
        texts += ['Do it for me', 'Open it', 'Do it again', 'Hide the button on the page', 'Show the button on the page', '1 question left for today', '4 questions left for today',
                  'That is a share code. This is the place for it:', 'Ask the helper', 'The helper didn’t open. Reload the page and try again.']
        self.assertGreater(len(texts), 75)
        for lang in LANGS:
            d = json.loads((UI / 'i18n' / (lang + '.json')).read_text('utf-8'))
            self.assertEqual([t for t in dict.fromkeys(texts) if i18nlook.look(d, t) is None], [], lang)
        self.assertNotRegex(''.join(texts), '[\u2013\u2014]')


if __name__ == '__main__':
    unittest.main()
