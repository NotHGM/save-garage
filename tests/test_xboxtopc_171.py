# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (the owner: "when they use xbox saves on send back it has the option to send it back to tequila as it just has a
prompt to just send to xbox"): a save of the Xbox cloud download goes into Tequila's or VODKA's saves from the Send back
step, and an Xbox save opened from a file goes there first when the game is on this computer.

Synthetic saves and folders only (test_xbox_cloud's and test_vodka_161's)."""
import json
import os
import pathlib
import re
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_vodka_161 as T161
import test_xbox_save_153 as T153
import i18nlook
from test_vodka_161 import JS, LANGS, V, X, app, make_vodka, node, xbox_save
from unittest.mock import patch

KEYS = T153.KEYS
ROOT = pathlib.Path(__file__).resolve().parents[1]
XB = (ROOT / 'ui' / 'xbox-download.js').read_text('utf-8')


class IntoThePcGame(T153.Base):
    def setUp(self):
        super().setUp()
        self.pc = self.data / 'tequila' / 'data'
        make_vodka(self.pc, {'SARC0003': xbox_save('SARC0003', cash=7)}, version=1)
        for p in (patch.object(app, 'vodka_root', lambda r: self.pc), patch.object(app, 'vodka_port', lambda r: 'tequila'),
                  patch.object(V, 'running_port', lambda *a, **k: False)):
            p.start(); self.patches.append(p)

    def write(self, file, **more):
        return app.vodka_write(dict({'root': 'x', 'file': file, 'selectionId': app.STATE['selectionId']}, **more))

    def there(self, slot):
        rel = V.default_provider(self.pc, slot)
        return X.decode(V.read_slot(self.pc, rel, slot)[0], KEYS)

    def test_the_save_chosen_and_not_the_first(self):
        self.open()
        first, auto = app.STATE['slots']
        self.assertEqual((first['inner'], auto['inner']), ('SARC0003', 'SARC0015'))
        out = self.write(auto['file'])
        self.assertEqual((out['slot'], out['source'], out['unchanged']), ('SARC0015', 'xbox', True))
        jsav, h = self.there('SARC0015')
        self.assertEqual(jsav, (pathlib.Path(auto['dir']) / 'SARC0015').read_bytes())
        self.assertEqual((h.slot, round(h.percent)), ('SARC0015', 99))                       # the header it came with
        self.assertEqual(self.there('SARC0003')[0], X.decode(xbox_save('SARC0003', cash=7), KEYS)[0])     # the other one stays

    def test_the_saved_edits_go_along_and_the_xbox_download_stays(self):
        slot, save = self.open()
        before = (self.c.batch / save['dataPath']).read_bytes()
        edited = pathlib.Path(app.STATE['session'], 'edited')
        edited.mkdir(exist_ok=True)
        new = T161.money_jsav(99)
        (edited / slot['inner']).write_bytes(new)
        slot['modified'] = True
        out = self.write(slot['file'], name='From my Xbox')
        self.assertFalse(out['unchanged'])
        self.assertTrue(out['backup'])
        jsav, h = self.there('SARC0003')
        self.assertEqual((jsav, h.title), (new, 'From my Xbox'))
        self.assertEqual((self.c.batch / save['dataPath']).read_bytes(), before)
        self.assertEqual(self.c.storage.writes, [])                                            # nothing went to the Xbox

    def test_it_needs_one_of_the_saves(self):
        self.open()
        for file in (None, 'sdimg_SAVEDATASARC0009'):
            with self.assertRaises(app.Fail) as e:
                self.write(file)
            self.assertEqual(e.exception.code, 'no_slot')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def pages(self, way, to, session=True):
        """The Send back step and the editor's own buttons, with xbox-download.js itself."""
        return node("""
const store = {'save-garage-xbox-to': %s};
globalThis.localStorage = {getItem: k => store[k] ?? null, setItem(k, v) { store[k] = v; }};
globalThis.document = {addEventListener() {}, querySelector: () => null, getElementById: () => null, documentElement: {lang: 'en'}};
globalThis.window = {document, localStorage, SGPlatformChoice: {getPlatform: () => 'xbox'}};
(0, eval)(require('fs').readFileSync(%s, 'utf8'));
const F = window.SGXboxFlow, main = {dataset: {}, innerHTML: '', querySelector: () => null};
F.bind({refresh() {}, pcWay: () => %s, pcPut: () => 'Put it in Tequila’s saves', pcSend: () => %s, hasDrafts: () => false});
F.update({xboxCloud: {batch: 'b', keys: true, saves: [{}], pending: 1}, job: {}});
F.go('send'); F.renderInto(main);
console.log(JSON.stringify({send: main.innerHTML, edit: F.editorSend()}));""" % (
            json.dumps(to), json.dumps(str(ROOT / 'ui' / 'xbox-download.js')), json.dumps(way), json.dumps('PCSEND' if session else '')))

    def test_the_choice_is_on_the_send_step(self):
        out = self.pages('Tequila on this PC', 'xbox')
        self.assertIn('Where do you want to send it?', out['send'])
        self.assertIn('data-xbox-action="upload"', out['send'])
        self.assertRegex(out['send'], r'value="xbox" data-xbox-to checked')
        self.assertIn('data-xbox-action="send-pc"', out['edit'])
        self.assertIn('data-xbox-action="send-edits"', out['edit'])

    def test_the_pc_side_has_nothing_of_the_xbox_in_it(self):
        out = self.pages('Tequila on this PC', 'pc')
        self.assertIn('PCSEND', out['send'])
        self.assertIn('Nothing is sent to your Xbox.', out['send'])
        self.assertNotIn('data-xbox-action="upload"', out['send'])
        self.assertNotIn('Uploading to Xbox will force', out['send'])
        self.assertIn('data-xbox-action="editor"', self.pages('Tequila on this PC', 'pc', session=False)['send'])

    def test_without_a_pc_port_it_is_as_before(self):
        out = self.pages('', 'pc')
        self.assertNotIn('Where do you want to send it?', out['send'])
        self.assertIn('data-xbox-action="upload"', out['send'])
        self.assertNotIn('send-pc', out['edit'])

    def test_an_xbox_file_goes_to_the_pc_game_when_it_is_here(self):
        code = JS[JS.index('  function platState(where) {'):JS.index("  const platSlot = (P, s, p) =>")]
        out = node("""const XBOX_PC = 'xboxpc', S = {plat: {}, slot: 'a', sig: '', state: null}; let pc = null;
const slotOf = () => ({applied: null}), pcFound = () => pc;
%s
const dest = (source, port, sel) => { pc = port; S.state = {selectionId: sel, platform: source && {source}}; return platState('local').dest; };
const r = [dest('xbox', 'tequila', 1), dest('xbox', null, 1), dest('ps5', 'tequila', 2), dest(null, 'tequila', 3), dest('victory', 'tequila', 4)];
dest('xbox', 'tequila', 5); platPick(platState('local'), 'ps5'); r.push(platState('local').dest, platState('xboxpc').dest, platState('download').dest);
console.log(JSON.stringify(r));""" % code)
        self.assertEqual(out, ['vodka', 'xbox', 'ps5', 'ps5', 'victory', 'ps5', 'vodka', None])

    def test_a_file_open_from_the_start_looks_for_the_game_too(self):
        panel = JS[JS.index('  const localPanel = s => {'):]
        self.assertIn('vodkaLoad();', panel[:600])

    def test_the_bar_leads_to_the_send_step(self):
        bar = JS[JS.index("      : st.xboxCloudSession && !isDirty"):]
        self.assertIn('data-act="go" data-view="send"', bar[:700])

    def test_every_language(self):
        said = re.findall(r"'(My Xbox|Tequila or VODKA on this PC|Play it on this PC)'", XB + JS)
        self.assertEqual(len(set(said)), 3)
        for t in set(said) | {'Where do you want to send it?', 'Which save?', 'Use another slot', 'VODKA on this PC', 'Nothing is sent to your Xbox. Your saves there stay as they are.',
                              'Not in your game yet. Edit another save, or go to Send back.', 'Open your saves in the editor first, then come back to this step.'}:
            for lang, d in LANGS.items():
                self.assertNotIn(i18nlook.look(d, t), (None, t), (lang, t))


if __name__ == '__main__':
    unittest.main()
