# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Czech catalog coverage and the language picker, reload and English fallback."""
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest


UI = Path(__file__).resolve().parents[1] / 'ui'


class Czech(unittest.TestCase):
    def test_preview_covers_navigation_and_preserves_placeholders(self):
        translated = json.loads((UI / 'i18n' / 'preview' / 'cs.json').read_text('utf-8'))
        for key in ('Connect', 'Sign in', 'Pair', 'Download', 'Edit', 'Send back'):
            self.assertIn(key, translated)
        self.assertEqual(translated['Download save'], 'Stáhnout uloženou pozici')
        placeholders = re.compile(r'\{\d+\}')
        for key, value in translated.items():
            self.assertTrue(value.strip(), key)
            self.assertEqual(Counter(placeholders.findall(value)), Counter(placeholders.findall(key)), key)

    @unittest.skipUnless(shutil.which('node'), 'Node is needed to test the language picker')
    def test_picker_translates_persists_and_switches_back(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('i18n.js', 'utf8');
const storage = new Map();
const requests = [];

function load(search = '') {
  const picker = {value: 'en', addEventListener(type, handler) { this[type] = handler; }};
  const label = {nodeType: 3, data: 'Find a feature'};
  const fallback = {nodeType: 3, data: 'Text without a translation'};
  const document = {
    documentElement: {},
    body: {nodeType: 1, hasAttribute: () => false},
    getElementById: () => picker,
    createTreeWalker: () => {
      const nodes = [label, fallback];
      return {nextNode: () => nodes.shift()};
    },
  };
  const window = {location: {search}};
  vm.runInNewContext(source, {
    document, window, URLSearchParams,
    NodeFilter: {SHOW_ELEMENT: 1, SHOW_TEXT: 4},
    MutationObserver: class { observe() {} takeRecords() {} },
    localStorage: {getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value)},
    fetch: async path => {
      requests.push(path);
      return {json: async () => JSON.parse(fs.readFileSync(path, 'utf8'))};
    },
  });
  return {document, label, fallback, picker, i18n: window.SGI18N};
}

(async () => {
  assert.doesNotMatch(load().picker.innerHTML, /value="cs"/);
  const first = load('?preview=cs');
  assert.match(first.picker.innerHTML, /<option value="cs" lang="cs">Čeština \(náhled\)<\/option>/);
  first.picker.value = 'cs';
  await first.picker.change();
  assert.equal(first.document.documentElement.lang, 'cs');
  assert.equal(first.document.documentElement.dir, 'ltr');
  assert.equal(first.label.data, 'Najít funkci');
  assert.equal(first.fallback.data, 'Text without a translation');
  assert.equal(first.i18n.tr('Manual save 7'), 'Ručně uložená pozice 7');
  assert.equal(storage.get('save-garage-language'), 'cs');

  const reloaded = load();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(reloaded.picker.value, 'cs');
  assert.equal(reloaded.label.data, 'Najít funkci');
  assert.deepEqual(requests, ['i18n/preview/cs.json', 'i18n/preview/cs.json']);
  reloaded.picker.value = 'en';
  await reloaded.picker.change();
  assert.equal(reloaded.label.data, 'Find a feature');
  assert.equal(storage.get('save-garage-language'), 'en');
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        result = subprocess.run(['node', '-e', script], cwd=UI, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
