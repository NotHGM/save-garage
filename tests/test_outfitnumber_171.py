# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.71.0 (Discord, chaosawan): "The outfit couldn't go into your edits. Problems and options ... says why", and nothing
there said why. A story look or a shared outfit brings the number (flag) and the name of its own record into the Wardrobe's
draft. The engine takes them only with that whole record (unverified_flag, bad_label), so with one piece changed the write
was refused and no piece was to blame. The Wardrobe now drops the number or the name when the check refuses it, and only
points to "Check these" when a piece is what stops the outfit. Synthetic saves only."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth  # noqa: F401,E402  (puts engine/ on the path)
import featurelib as fl  # noqa: E402
import outfiteditor as X  # noqa: E402
import test_outfits as T  # noqa: E402
import test_wardrobe3d_builder as WB  # noqa: E402

INDEX = (ROOT / 'ui' / 'wardrobe' / 'index.js').read_text('utf-8')

RUN = r'''
b.mount(el); await settle();
const engine = host.api, sent = [];
// the engine's rule (outfiteditor.check): number 7 and name ab12cd34 belong to a record this outfit isn't
host.api = async (path, body) => {
  if (path !== '/api/outfit-editor/check') return engine(path, body);
  const t = Object.values(body.edit.lucia.slots)[0];
  sent.push([t.label, t.flag]);
  if (t.label === 'ab12cd34') return {refused: 'bad_label', detail: null, field: 'lucia:22222222', pieces: null};
  if (t.flag === 7) return {refused: 'unverified_flag', detail: null, field: 'lucia:22222222', pieces: null};
  return engine(path, body);
};
const load = (label, flag) => b.apply({type: 'load', who: 'lucia', outfit: {slot: '22222222', label, flag, pieces: [{id: J, state: BASE}, {id: T, state: BASE}]}});
load('cbe62f7c', 7);
out.flag = await b.stage(); out.flagT = staged.at(-1)?.[2];
load('ab12cd34', 7);
out.both = await b.stage(); out.bothT = staged.at(-1)?.[2];
out.blockers = b.blockers('lucia');
// another number is another draft: asked again, not dropped unasked
load('cbe62f7c', 5);
out.other = await b.stage(); out.otherT = staged.at(-1)?.[2];
out.checks = sent.length;
b.dispose();
console.log(JSON.stringify(out));
'''


@unittest.skipUnless(WB.NODE, 'Node.js is not installed')
class NumberAndName(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = WB.node(RUN)

    def test_a_refused_number_is_left_out(self):
        o = self.out
        self.assertEqual(o['flag'], {'ok': True, 'code': ''})
        self.assertEqual((o['flagT']['flag'], o['flagT']['label'], len(o['flagT']['kits'])), (0, 'cbe62f7c', 2))

    def test_a_refused_name_too(self):
        o = self.out
        self.assertEqual(o['both'], {'ok': True, 'code': ''})
        self.assertEqual((o['bothT']['flag'], o['bothT']['label']), (0, 'cbe62f7c'))
        self.assertEqual(o['blockers'], [])

    def test_one_the_engine_takes_stays(self):
        self.assertEqual(self.out['other'], {'ok': True, 'code': ''})
        self.assertEqual(self.out['otherT']['flag'], 5)
        self.assertLess(self.out['checks'], 20, 'it never asks in a loop')


class Engine(unittest.TestCase):
    """What the Wardrobe answers to: the engine refuses the number with no piece named, and takes the outfit without it."""
    def test_refused_with_it_written_without(self):
        b = T.save(lucia=T.own_outfit(), lucia_owned=T.OWN, app=None)
        kits = [['739e9f8d', '44e21c90']]
        edit = lambda flag: {'lucia': {'slots': {'6d89bedc': {'kits': kits, 'label': 'cbe62f7c', 'flag': flag, 'allowUnwritten': True}}}}
        with self.assertRaises(fl.FeatureError) as e:
            X.check(b, edit(70))
        self.assertEqual(str(e.exception), 'unverified_flag')
        self.assertIsNone(getattr(e.exception, 'detail', None))
        X.apply(b, edit(0))


class Words(unittest.TestCase):
    def test_check_these_only_with_a_piece(self):
        body = INDEX[INDEX.index('function writeWhy('):INDEX.index('function show(dlg)')]
        self.assertIn("slot_unknown: 'Save Garage doesn’t know what is in that outfit. Pick another one.'", body)
        self.assertIn("r.ids?.length\n    ? 'The outfit couldn’t go into your save. Open Check these", body)
        self.assertIn("ctx.host.errorText?.(r.code) || 'That didn’t work. Try again.'", body)
        app = (ROOT / 'ui' / 'app.js').read_text('utf-8')
        self.assertIn("errorText: code => ERR['save_' + code] || ERR[code] || '',", app)
        for code in ('inventory_damaged', 'items_layout', 'verify_failed', 'outfits_layout'):
            self.assertIn(f'\n    save_{code}: ', app)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertTrue(d.get('Save Garage doesn’t know what is in that outfit. Pick another one.'), f.stem)


if __name__ == '__main__':
    unittest.main()
