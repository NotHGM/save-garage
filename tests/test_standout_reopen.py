"""Garage: the parts picked for an added standout before the Garage was read, as in a save opened again with edits: they are
kept, and only an engine that says it can't write them turns them off (ui/app.js stAddWrites)."""
import json
import shutil
import unittest
from pathlib import Path

import nodescript

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Reopened(unittest.TestCase):
    def writes(self, garage, **car):
        line = JS[JS.index('  const stAddWrites = a => '):]
        js = 'const S = {slot: "f", garage: %s};%s\nconsole.log(JSON.stringify(stAddWrites(%s)))' % (
            json.dumps(garage), line[:line.index('\n')], json.dumps({'record': 'donor', 'standout': 'x', **car}))
        r = nodescript.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_kept_before_the_garage_is_read(self):
        self.assertTrue(self.writes(None))
        self.assertTrue(self.writes({}))
        self.assertTrue(self.writes({'another save': {}}))

    def test_once_read_the_engine_decides(self):
        self.assertTrue(self.writes({'f': {'standoutMods': True}}))
        self.assertFalse(self.writes({'f': {}}))

    def test_the_other_limits_stay(self):
        for more in ({'slotModel': 'y'}, {'edition': 1}, {'armed': True}, {'shared': True}, {'record': 'pool'}):
            self.assertFalse(self.writes(None, **more), more)


if __name__ == '__main__':
    unittest.main()
