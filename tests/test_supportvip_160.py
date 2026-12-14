# CloudSix - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.62.0, supportcrypto-162: tips are paid in Bitcoin. The Support dialog (panel) and the Done screen's support card
show CloudSix's own Bitcoin address (the one the Send unlock uses) with a Copy address button, so no third-party page
opens and no card details are asked for. The Help answer "How can I support CloudSix?" says so in one line. The old
pound tip links, the savegarage.dev/support page and the VIP block are gone from the dialog, the card, the Help answer
and the masthead. The once-per-version question after a send-back still offers Support CloudSix and Not now, with Not
now where the keyboard starts. When the question and the Edit-home nudge come up is unchanged.

Runs the page's own supportBody and supportCard in Node."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript  # noqa: E402  node scripts from a file, not -e (GitHub #280)

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CSS = (ROOT / 'ui' / 'styles.css').read_text('utf-8')
HTML = (ROOT / 'ui' / 'index.html').read_text('utf-8')
NODE = shutil.which('node')

PAY_ADDRESS = 'bc1q7audnw6v6uvlkkulygs8725h96s9zd4nt4stcl'
LABEL = 'Tip with Bitcoin'
TEXT = ('Send any amount of Bitcoin to this address. It goes straight to CloudSix’s wallet, with no card and no third '
        'party.')
BUTTON = 'Copy address'
HELP_LINE = ('To leave a tip, click Support at the top of the page or the button below. CloudSix takes tips in Bitcoin: '
             'send any amount to the address it shows.')


def cut(js, start, end):
    i = js.index(start)
    return js[i:js.index(end, i)]


CODE = cut(APP, "  const SUPPORT_KEY = 'save-garage-support';", '  // the dialog is in the page only while it is open')
HARNESS = r"""
const S = {state: {version: '1.62.0'}};
const PAY_ADDRESS = '%s';
const ic = (id, flip) => `<svg class="icon" aria-hidden="true"><use href="#i-${id}"/></svg>`;
const running = () => false;
%s
console.log(JSON.stringify({panel: supportBody('panel'), ask: supportBody('ask'), card: supportCard()}));
""" % (PAY_ADDRESS, CODE)


def render():
    r = nodescript.run([NODE, '-e', HARNESS], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr or r.stdout)
    return json.loads(r.stdout.strip().splitlines()[-1])


def crypto_block(html):
    i = html.index('<div class="crypto-pick"')
    return html[i:html.index('</div></div>', i) + len('</div></div>')]


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Rendered(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = render()

    def check_block(self, html, label_id):
        self.assertEqual(html.count('class="crypto-pick"'), 1)
        b = crypto_block(html)
        self.assertIn(f'role="group" aria-labelledby="{label_id}"', b)
        self.assertIn(f'<p class="tip-label" id="{label_id}">{LABEL}</p>', b)
        self.assertIn(f'<p class="crypto-text">{TEXT}</p>', b)
        self.assertIn(PAY_ADDRESS, b)
        self.assertIn('data-act="copy-pay"', b)
        self.assertIn(f'{BUTTON}</button>', b)
        self.assertNotIn('href=', b)                                                     # nothing opens a page
        self.assertNotRegex(b, r'(?i)savegarage\.dev|https?:')                          # no third-party page
        self.assertNotRegex(b, r'(?i)vip|stripe|pounds|£')                              # the old ways are gone
        self.assertNotIn('—', b)

    def test_the_support_dialog_shows_the_bitcoin_tip(self):
        self.check_block(self.out['panel'], 'tip-label-dialog')

    def test_the_done_card_shows_the_bitcoin_tip(self):
        self.check_block(self.out['card'], 'tip-label-card')

    def test_the_send_back_question_offers_support_and_not_now(self):
        ask = self.out['ask']
        self.assertIn('Your save is back on the PS5', ask)
        self.assertNotIn('crypto-pick', ask)                                              # the buttons, not the panel's block
        acts = re.findall(r'<(button|a) [^>]*data-act="([^"]+)"[^>]*>', ask)
        self.assertEqual([a for _, a in acts], ['support-open', 'support-later'])
        self.assertIn('Support CloudSix</button>', ask)
        self.assertIn('Not now</button>', ask)
        self.assertEqual(ask.count('data-first'), 1)                                      # Not now, where the keyboard starts
        self.assertRegex(ask, r'<button [^>]*data-act="support-later" data-first>Not now</button>')
        self.assertNotRegex(ask, r'(?i)garlic|priority|vip')


class Masthead(unittest.TestCase):
    def test_the_support_pill_opens_the_dialog_and_no_vip_pill_is_left(self):
        side = HTML[HTML.index('<div class="mast-side">'):HTML.index('<nav class="route"')]
        self.assertIn('id="support-pill" type="button" data-act="support"', side)
        self.assertNotIn('vip', side.lower())


class Source(unittest.TestCase):
    def test_help_answer_mentions_bitcoin_in_one_line(self):
        help_tips = cut(APP, "      ['tips', 'How can I support CloudSix?',", ']]]];')
        self.assertEqual(help_tips.count(HELP_LINE), 1)
        self.assertNotIn('savegarage.dev', help_tips)
        self.assertNotIn('data-act="tip"', help_tips)

    def test_the_old_tip_and_vip_paths_are_gone(self):
        for gone in ('SUPPORT_URL', 'TIP_MIN', 'TIP_MAX', 'tipChoices', 'VIP_URL', 'vipChoice', 'supportTip',
                     'savegarage.dev/support', 'savegarage.dev/vip'):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, APP)
        self.assertNotIn('data-act="tip"', APP)
        self.assertNotIn('data-act="vip"', APP)

    def test_the_tip_address_is_the_one_the_send_unlock_uses(self):
        self.assertEqual(APP.count(f"const PAY_ADDRESS = '{PAY_ADDRESS}';"), 1)
        self.assertIn('${PAY_ADDRESS}', cut(APP, '  const cryptoChoice = id =>', 'const SUPPORT_LEAD'))

    def test_the_nudge_and_the_question_keep_their_timing(self):
        self.assertIn("const supportNudgeShow = () => { const v = S.state?.version, p = prefs(); return !!(v && p && "
                      "!firstRun() && !running() && p.nudged !== v && p.asked !== v); };", APP)
        self.assertIn('const SUPPORT_WAIT = 3800;', APP)
        self.assertNotIn('vip', cut(APP, '  const supportNudge = () =>', "  // the dialog's content:").lower())

    def test_styles(self):
        for sel in ('.crypto-pick {', '.crypto-pick > * {', '.crypto-text {', '.crypto-pick .pay-addr code {'):
            self.assertIn(sel, CSS)


class Translations(unittest.TestCase):
    def test_no_old_vip_text_is_required(self):
        # the old VIP strings may stay in the translation files unused; nothing in the page asks for them any more
        self.assertNotIn('vipChoice', APP)
        self.assertNotIn('Or get VIP', APP)


if __name__ == '__main__':
    unittest.main()
