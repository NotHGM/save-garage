#!/usr/bin/env python3
"""Streaming (1.71.0, ui/streamer.js, ui/streamer.css): the button in the top bar hides what belongs to the player while the
screen is shown on a stream. Checks the wiring, the translations, and in a browser what is hidden, covered and given back.

    PYTHONPATH=engine:tests python3 tests/test_streaming_171.py
"""
import json
import re
import shutil
import unittest
from pathlib import Path

from i18nlook import look

UI = Path(__file__).resolve().parent.parent / 'ui'
APP = (UI / 'app.js').read_text('utf-8')
INDEX = (UI / 'index.html').read_text('utf-8')
LANGS = sorted(p.stem for p in (UI / 'i18n').glob('*.json'))

PAGE = """<!doctype html><html data-nav="b"><head><link rel="stylesheet" href="file://%(ui)s/tokens.css"><link rel="stylesheet" href="file://%(ui)s/streamer.css">
<script src="file://%(ui)s/streamer.js"></script></head><body>
<button id="streaming-pill" class="mast-pill" aria-pressed="false">x</button>
<p id="a">Signed in as KoolKat_99 on KoolKat_99s PS5, not KoolKat_991.</p>
<p id="b">C:\\\\Users\\\\harold\\\\Saves and /home/harold/saves, 192.168.1.44:9040, me.too@example.com</p>
<p id="c">The page runs on 127.0.0.1:8765. Jason has $2,000,000.</p>
<input id="f" value="192.168.1.44"><input id="g" value="Vicki">
<div class="signin-code"><code>ABCD-1234</code></div><span id="p" data-private>PS5 9f3e</span><div id="later"></div>
</body></html>"""


class Wiring(unittest.TestCase):
    def test_loaded_before_the_page_is_drawn(self):
        self.assertIn('<script src="streamer.js"></script>', INDEX)
        self.assertLess(INDEX.index('src="streamer.js"'), INDEX.index('</head>'))
        self.assertIn('href="streamer.css"', INDEX)
        self.assertRegex(INDEX, r'<button[^>]*id="streaming-pill"[^>]*aria-pressed="false"')

    def test_the_page_tells_it_the_players_words(self):
        fn = APP[APP.index('function streamKnow('):APP.index('function streamAlso(')]
        for w in ('st?.user?.name', 'c?.name', 'c?.host', 'c?.hostId', 'st?.garlic?.username', 'x?.gamertag', 'st?.ownPs5?.host'):
            self.assertIn(w, fn)
        self.assertRegex(APP, r'pbDataFolder = st\.dataFolder \|\| null;\s+streamKnow\(st\);')
        self.assertIn('data-no-i18n data-private>', (UI / 'xbox-download.js').read_text('utf-8'))
        self.assertIn("{foot: '#streaming-pill'}", APP)

    def test_translated(self):
        js = (UI / 'streamer.js').read_text('utf-8')
        texts = re.findall(r"'((?:Your sign-in|This QR|The 3D)[^']+)'", js) + ['Press to show it', 'Streaming', 'Streaming is on',
                                                                          'Hide names, addresses and codes while you stream']
        self.assertEqual(len(texts), 7)
        for lang in LANGS:
            d = json.loads((UI / 'i18n' / f'{lang}.json').read_text('utf-8'))
            for t in texts:
                self.assertTrue(look(d, t), (lang, t))


@unittest.skipUnless(shutil.which('chromium'), 'needs chromium')
class InTheBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest('needs playwright')
        import tempfile
        cls.tmp = tempfile.TemporaryDirectory()
        f = Path(cls.tmp.name) / 'page.html'
        f.write_text(PAGE % {'ui': UI}, 'utf-8')
        cls.pw = sync_playwright().start()
        cls.br = cls.pw.chromium.launch(executable_path=shutil.which('chromium'))
        cls.pg = cls.br.new_page()
        cls.pg.goto(f.as_uri())

    @classmethod
    def tearDownClass(cls):
        cls.br.close(); cls.pw.stop(); cls.tmp.cleanup()

    def t(self, sel):
        return self.pg.inner_text(sel)

    def test_hides_and_gives_back(self):
        pg = self.pg
        before = {s: self.t(s) for s in '#a #b #c .signin-code'.split()}
        pg.evaluate("SGStreaming.know(['KoolKat_99', 'KoolKat_99s PS5', 'Jason', '', null, 'ab'])")
        self.assertEqual(self.t('#a'), before['#a'], 'nothing changes while it is off')
        self.assertEqual(pg.locator('.sm-cover').count(), 0)
        pg.click('#streaming-pill')
        self.assertEqual(pg.get_attribute('#streaming-pill', 'aria-pressed'), 'true')
        self.assertEqual(self.t('#a'), 'Signed in as •••• on ••••, not KoolKat_991.')
        b = self.t('#b')
        for w in ('harold', '192.168', '9040', 'me.too', 'example.com'):
            self.assertNotIn(w, b)
        self.assertIn('Users', b)
        self.assertEqual(self.t('#c'), before['#c'], 'the game and this computer itself stay readable')
        self.assertIn('sm-secret', pg.get_attribute('#f', 'class') or '')
        self.assertNotIn('sm-secret', pg.get_attribute('#g', 'class') or '')
        self.assertEqual(pg.input_value('#f'), '192.168.1.44', 'the value itself never changes')
        self.assertEqual(pg.evaluate("getComputedStyle(document.querySelector('#p')).color"), 'rgba(0, 0, 0, 0)')
        # what comes later is hidden too
        pg.evaluate("document.querySelector('#later').innerHTML = '<b>KoolKat_99</b><div class=\"foot-qr-body\"><i>q</i></div>'")
        pg.wait_for_timeout(50)
        self.assertEqual(self.t('#later b'), '••••')
        self.assertEqual(pg.locator('.foot-qr-body .sm-cover').count(), 1)
        # one press lifts one kind of cover
        pg.click('.signin-code .sm-cover')
        self.assertEqual(pg.locator('.signin-code .sm-cover').count(), 0)
        self.assertEqual(pg.locator('.foot-qr-body .sm-cover').count(), 1)
        # it stays on after a reload, from the first frame
        pg.reload()
        self.assertTrue(pg.evaluate("document.documentElement.hasAttribute('data-streaming')"))
        self.assertNotIn('harold', self.t('#b'))
        pg.click('#streaming-pill')
        self.assertEqual({s: self.t(s) for s in before}, before, 'turned off, everything is back')
        self.assertEqual(pg.locator('.sm-cover').count(), 0)
        pg.reload()
        self.assertFalse(pg.evaluate("document.documentElement.hasAttribute('data-streaming')"))


if __name__ == '__main__':
    unittest.main()
