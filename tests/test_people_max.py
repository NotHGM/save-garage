# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Max both, Max Lucia, Max Jason and the relationship's button (ui/app.js maxPlan, maxShared, relMaxPick): what each one picks,
on made-up reads."""
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript                                                                  # noqa: E402

JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
TAKE = r"""
const assert = require('node:assert/strict');
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a); if (i < 0) throw new Error(a); return js.slice(i, js.indexOf(b, i + 1)); };
const vars = s => s.replace(/^  (?:const|let) /gm, '  var ');
const nf = {format: String}, nf2 = nf, T = x => x, esc = String, ic = () => '', sign = () => '', riskTag = () => '';
"""


def run(script):
    """What the page's own functions give under Node: the JSON the script prints last."""
    r = nodescript.run([shutil.which('node'), '-e', TAKE + script, str(ROOT / 'ui/app.js')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class Max(unittest.TestCase):
    def test_plans(self):
        run(r"""
eval(vars(take("  const LEVELS = [", "\n") + '\n' + take("  const CAPACITIES = [", "\n") + '\n' + take("  const relMaxed = ", ";\n") + ';\n'
  + take("  const MAX_SKILLS = ", "  // the picks before a quick action") + take("  const maxCount = ", "  function quickGroup(")));
const lv = (value, max, stuck) => ({value, max, stuck: !!stuck}), cap = (value, x) => ({value, max: 100, consistent: true, ...x});
const w = {health: 80, healthMax: 200, armour: 150, armourMax: 150,
  levels: {characters: [{key: 'lucia', levels: {muscle: lv(4, 4), cardio: lv(1, 3), focus: lv(3, 3)}}, {key: 'jason', levels: {muscle: lv(4, 3, true), cardio: lv(3, 3), focus: lv(3, 3)}}]},
  growth: {characters: [{key: 'lucia', capacities: {healthmax: cap(100), staminamax: cap(40), meleestaminamax: cap(110, {outOfStep: true}), specialabilitymax: cap(100, {consistent: false})}}, {key: 'jason', capacities: {}}]},
  player: {meterFull: 100, characters: [{key: 'lucia', meter: 50, skills: [60, 12], vest: {state: 'can_add'}}, {key: 'jason', meter: 100, skills: [99, 60], vest: {state: 'worn'}}]}};
assert.deepEqual(maxPlan(w, {}, 'lucia'), {levels: {cardio: 3}, growth: {staminamax: 100, specialabilitymax: 100}, own: {meter: 'full', skills: 60, vest: true}});
assert.deepEqual(maxPlan(w, {}, 'jason'), {levels: {muscle: 3}, growth: {}, own: {}});          // a stuck level comes back to its top
// what is picked already isn't counted again, and a skill picked above 60 stays
const d = {health: 200, levels: {lucia: {cardio: 3}}, growth: {lucia: {staminamax: 100, specialabilitymax: 100}}, lucia: {meter: 'full', skills: 99, wearVest: true}};
assert.equal(maxCount(maxPlan(w, d, 'lucia')), 0);
assert.deepEqual(maxShared(w, {}), {health: 200});
assert.deepEqual(maxShared(w, d), {});
// a part of the save that can't be read gives no picks
assert.equal(maxCount(maxPlan({levels: {problem: 'x'}, player: {characters: [{key: 'lucia', attributesProblem: 'x'}]}}, {}, 'lucia')), 0);
// the relationship: its cap, the override, the repair, or nothing
const rel = r => relMaxPick({relationshipForceLevel: 3, relationship: {forceLevel: 3, ...r}});
assert.equal(rel({value: 40, cap: 75, level: 1}), 75);
assert.equal(rel({value: 75, cap: 75, level: 2}), null);
assert.equal(rel({value: 60, cap: 100, level: 2, problem: 'relationship_locked', locked: true}), 'force');
assert.equal(rel({value: 95, cap: 100, level: 3, problem: 'relationship_locked', locked: true}), null);   // finished and locked: left alone
assert.equal(rel({value: 50, cap: 100, level: 4}), 'force');                                    // the level an older version wrote
assert.equal(rel({value: 50, cap: 100, level: 1, problem: 'save_layout_changed'}), null);
""")

    def test_undo_is_only_for_the_last_step(self):
        run(r"""
const S = {}, d = {world: {}}, draftOf = () => d;
eval(vars(take("  function quickRun(file, fn) {", "  const maxCount = ")));
quickRun('f', () => { d.world.health = 200; }); assert.equal(quickLast('f').was, '{}');
d.world.armour = 'full'; assert.equal(quickLast('f'), null);                                        // something else changed since
""")


if __name__ == '__main__':
    unittest.main()
