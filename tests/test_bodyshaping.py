# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The Body sliders 3D preview shapes the game's own shaping bones when the model carries them (ui/body3d.js SHAPING,
bodyPose restOf):
- Chest: volume grows the breasts (SEC_*_Full_Breast) and no longer the whole chest segment (SKEL_Spine2);
- Chest: height and Chest: lift move the breast bones along the character's up; Hip: height moves the hip-side bones;
- Butt: shape, Weight: hip and Thigh: upper width shape MH_*_Butt, MH_*_Hip*, BM_*_Thigh and leave the pelvis and the
  thigh bone at rest, so none of them lengthens the legs (the body no longer grows taller);
- a model without a whole group, or a caller without restOf, keeps the skeleton shape as before;
- ui/app.js passes the rest pose (b3dRest, from the viewer's kept rest, not the bones as posed now) on every call.
No DOM, no WebGL: body3d.js is pure maths, imported in Node; the wiring is checked against the source."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'ui'
NODE = shutil.which('node')
APP = (UI / 'app.js').read_text('utf-8')
URL = json.dumps((UI / 'body3d.js').as_uri())

# the shaping bones a model carries: a rest position in the parent's space and the character's up there (here a
# parent turned a quarter about z, so up is along -x, as on the real hip-side bones)
SHAPING = ['BM_L_Breast', 'BM_R_Breast', 'SEC_L_Full_Breast', 'SEC_R_Full_Breast', 'MH_L_Butt', 'MH_R_Butt',
           'MH_L_HipSide', 'MH_R_HipSide', 'MH_L_HipFront', 'MH_R_HipFront', 'BM_L_Thigh', 'BM_R_Thigh',
           'RB_L_Thigh02', 'RB_R_Thigh02', 'RB_L_Thigh03', 'RB_R_Thigh03']
REST = {n: {'p': [0.1, 0.2, 0.3], 'up': [-1, 0, 0]} for n in SHAPING}


def pose(regions, rest=REST, parents=True):
    """bodyPose's bones for a slider set, with the assumed parents and the given rest table (None: no restOf)"""
    return node('''
const M = await import(%s);
const rest = %s;
const restOf = rest ? (n => rest[n] || null) : undefined;
const parentOf = %s ? (n => M.ASSUMED_PARENT[n] || null) : undefined;
console.log(JSON.stringify({bones: M.bodyPose(%s, parentOf, restOf).bones, shift: M.SHIFT}));
''' % (URL, json.dumps(rest), 'true' if parents else 'false', json.dumps(regions)))


def node(script):
    r = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise AssertionError(r.stderr or r.stdout)
    return json.loads(r.stdout.strip().splitlines()[-1])


SKELETON = ('SKEL_Pelvis', 'SKEL_Spine_Root', 'SKEL_Spine1', 'SKEL_Spine2', 'SKEL_L_Thigh', 'SKEL_R_Thigh',
            'SKEL_L_Calf', 'SKEL_L_Foot', 'SKEL_Head')


@unittest.skipUnless(NODE, 'Node.js is not installed')
class ShapingBones(unittest.TestCase):
    def assertSkeletonAtRest(self, bones, what):
        for b in SKELETON:
            self.assertNotIn(b, bones, '%s leaves %s at rest' % (what, b))

    def test_chest_volume_is_the_breasts(self):
        b = pose({'Chest: volume': 1.0})['bones']
        for s in 'LR':
            self.assertGreater(b['SEC_%s_Full_Breast' % s]['s'][0], 1.2)
        self.assertSkeletonAtRest(b, 'Chest: volume')
        small = pose({'Chest: volume': -1.0})['bones']
        self.assertLess(small['SEC_L_Full_Breast']['s'][0], 1.0)

    def test_chest_height_and_lift_move_along_up(self):
        out = pose({'Chest: height': 1.0})
        d = out['shift']['chestHeight']
        for s in 'LR':
            self.assertEqual(out['bones']['BM_%s_Breast' % s]['t'], [0.1 - d, 0.2, 0.3], 'up is -x in the parent here')
        down = pose({'Chest: height': -1.0})['bones']
        self.assertAlmostEqual(down['BM_L_Breast']['t'][0], 0.1 + d)
        lift = pose({'Chest: lift': 1.0})
        self.assertAlmostEqual(lift['bones']['SEC_L_Full_Breast']['t'][0], 0.1 - lift['shift']['chestLift'])
        self.assertSkeletonAtRest(out['bones'], 'Chest: height')

    def test_hip_height_moves_the_hip_sides(self):
        out = pose({'Hip: height': 1.0})
        for s in 'LR':
            self.assertAlmostEqual(out['bones']['MH_%s_HipSide' % s]['t'][0], 0.1 - out['shift']['hipHeight'])
        self.assertSkeletonAtRest(out['bones'], 'Hip: height')

    def test_hips_butt_and_thighs_do_not_lengthen_the_legs(self):
        for reg, bone in (({'Weight: hip': 1.0}, 'MH_L_HipSide'), ({'Muscle: hip': 1.0}, 'MH_L_HipFront'),
                          ({'Butt: shape': 1.0}, 'MH_L_Butt'), ({'Weight: butt': 1.0}, 'MH_R_Butt'),
                          ({'Thigh: upper width': 1.0}, 'BM_L_Thigh'), ({'Weight: thigh': 1.0}, 'RB_L_Thigh03')):
            b = pose(reg)['bones']
            self.assertGreater(b[bone]['s'][0], 1.0, '%s grows %s' % (reg, bone))
            self.assertSkeletonAtRest(b, json.dumps(reg))

    def test_untouched_is_still_rest(self):
        self.assertEqual(pose({})['bones'], {})

    def test_shapes_stay_uniform_and_bounded(self):
        every = {k: 1.0 for k in ('Chest: volume', 'Weight: chest', 'Butt: shape', 'Weight: butt', 'Muscle: butt',
                                  'Weight: hip', 'Muscle: hip', 'Thigh: upper width', 'Weight: thigh', 'Muscle: thigh')}
        for regions in (every, {k: -1.0 for k in every}):
            for name, x in pose(regions)['bones'].items():
                if 's' in x:
                    self.assertEqual(len(set(x['s'])), 1, name)
                    self.assertTrue(0.8 - 1e-9 <= x['s'][0] <= 1.34 + 1e-9, (name, x['s']))


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Fallback(unittest.TestCase):
    REGIONS = {'Chest: volume': 1.0, 'Butt: shape': 0.6, 'Weight: hip': -0.4, 'Thigh: upper width': 1.0,
               'Weight: thigh': 0.5, 'Chest: height': 1.0, 'Hip: height': -1.0}

    def test_without_rest_it_is_the_skeleton_shape_as_before(self):
        b = pose(self.REGIONS, rest=None)['bones']
        for name in b:
            self.assertTrue(name.startswith('SKEL_'), '%s: no shaping bone without restOf' % name)
        self.assertIn('SKEL_Spine2', b, 'Chest: volume stays on the chest segment')
        self.assertIn('SKEL_Pelvis', b, 'the hips and butt stay on the pelvis')

    def test_a_group_the_model_lacks_stays_on_the_skeleton(self):
        rest = {k: v for k, v in REST.items() if k != 'SEC_R_Full_Breast'}
        b = pose({'Chest: volume': 1.0, 'Butt: shape': 1.0}, rest=rest)['bones']
        self.assertIn('SKEL_Spine2', b, 'no whole breast group: Chest: volume on the chest as before')
        self.assertNotIn('SEC_L_Full_Breast', b)
        self.assertIn('MH_L_Butt', b, 'the butt group is whole: it is used')
        self.assertNotIn('SKEL_Pelvis', b)


class Wiring(unittest.TestCase):
    def test_every_shape_gets_the_rest_pose(self):
        calls = re.findall(r'B3_POSE\(b3dRegions\([^)]*\)[^;]*', APP)
        self.assertGreaterEqual(len(calls), 3)
        for c in calls:
            self.assertIn('b3dRest()', c, 'bodyPose gets the rest pose: %s' % c)

    def test_rest_pose_is_the_kept_rest_not_the_posed_bones(self):
        m = re.search(r'function b3dRest\(\) \{(.*?)\n  \}\n', APP, re.S)
        self.assertIsNotNone(m)
        self.assertIn('base.rest.get', m.group(1))
        self.assertNotIn('getWorldQuaternion', m.group(1), 'not the bones as the stance or the idle posed them')


if __name__ == '__main__':
    unittest.main()
