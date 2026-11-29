"""Synthetic JSAV round-trip tests for Safe Default Post-Story 100% mode and Advanced Mission Flag Repair & Override.

Verifies:
  * NotHGM/gta6-hash-database mission hash resolution and state classification (Completed, Active/In-Progress, Locked, Missed)
  * 1-ULP float32 precision snapping at 100.0% and optionaltasks 102/100 formula
  * Safe Default ("Post-Story 100% Checklist Only"): completes non-story 100% lines, sets pause-menu counter to 100.0%,
    and strictly preserves byte-for-byte identity of ScriptFlow (0xd9851844), NonInteractiveEvents (0xf3401149),
    PersChars (0x56e4cf96), ScriptHeist, ScriptContentPersistent, ContentTags, story records, and Raul/Sunset flags
  * Advanced Tab ("Mission Flag Repair & Override"): paired checklist + radar blip + next sequential gate sync on Mark
    Completed, clean completion removal + blip re-enable on Reset to Active, mandatory main-story override confirmation,
    and strict identical decrypted JSAV container byte length (len(out) == len(b))
  * HTTP API (/api/missions, /api/preview), patch_edits validation, and copyedits handling
"""
import http.client
import json
import pathlib
import struct
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

ENGINE = pathlib.Path(__file__).resolve().parents[1] / 'engine'
TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE))
sys.path.insert(0, str(TESTS))

import app
import checklist
import copyedits
import featurelib as fl
import missiondata
import missions
import money
import savebrowse
import savedit


def _jbytes(obj):
    return json.dumps(obj, separators=(',', ':')).encode('utf-8')


def build_padded_jsav(sections, container_size=32768):
    """Build a valid JSAV v3 container padded with trailing null slack like real PS5 saves."""
    head = bytearray(b'JSAV' + struct.pack('<III', 3, len(sections), 0) + b'\0' * (20 * len(sections)))
    entries = []
    for h, raw in sections:
        entries.append((h, 1, 0, len(head), len(raw)))
        head += raw
    out = bytearray(head)
    for i, e in enumerate(entries):
        struct.pack_into('<IIIII', out, 16 + 20 * i, *e)
    out += b'\0\0\0\0'
    out += b'\0' * ((-len(out)) % 16)
    if container_size is not None:
        if len(out) > container_size:
            raise AssertionError(f'Fixture ({len(out)}) exceeds container_size ({container_size})')
        out += b'\0' * (container_size - len(out))
    return bytes(out)


def make_mission_save(
    *,
    story_pct=100.0,
    overall_pct=67.5,
    side_tasks=42,
    completion_records=None,
    flag_states=None,
    ambient_objs=None,
    active_ambient=None,
    medals=None,
    container_size=32768,
):
    """Build a realistic multi-section synthetic JSAV save for mission & checklist round-trip tests."""
    if completion_records is None:
        completion_records = [
            (0x10a6af1b, 1),  # rob_death (Sunset)
            (0x2ce5451c, 1),  # bil_final (The End of the Road)
            (0x97628e9f, 1),  # int_priso (Coming Home)
            (0x845ad609, 2),  # csc_drt_mall (Mall Rats)
            (0x5efd1f79, 2),  # csc_drt_final (Hometown Heroes) -> makes csc_drt_cnvy Missed if absent!
        ]
    # Sort completion records by signed int32 just like the game
    completion_records = sorted(completion_records, key=lambda kv: kv[0] - (1 << 32) if kv[0] & 0x80000000 else kv[0])

    if flag_states is None:
        flag_states = [
            (0x10a6af1b, 0x80),  # Sunset completed (done, blip off)
            (0x8576521b, 0x80),  # Raul departed state
            (0x845ad609, 0xc0),  # Mall Rats completed BUT radar blip 0x40 stuck on!
            (0xc14e510a, 0x40),  # csc_eco_monk (Bring Out the Chimp) active on radar
            (0x75c603d9, 0x40),  # rob_bank (Credit Check) active on radar
        ]

    if ambient_objs is None:
        ambient_objs = [
            (0xc14e510a, 2, 0),    # csc_eco_monk active
            (0xdfdfe85f, 0, 0),    # csc_eco_whale locked/unstarted (nextGate of csc_eco_monk)
            (0x845ad609, 3, 69),   # csc_drt_mall completed
        ]
    if active_ambient is None:
        active_ambient = [0xc14e510a]

    if medals is None:
        medals = {
            0x10a6af1b: 2,  # Sunset passed
            0x845ad609: 1,  # Mall Rats passed
            0xc14e510a: 0,  # Bring Out the Chimp not yet passed
            0x75c603d9: 0,  # Credit Check not yet passed
        }

    # Stats section: totalprogressmade (overall + all 35 lines), counters (sidetaskscompleted, gangs, stunts, challenges), medals
    base_hashes = [0]
    qual_hashes = [0]
    owner_hashes = [fl.h('story000'), fl.h('charlucia'), fl.h('charjason')]

    def bi(name_or_h):
        h = fl.h(name_or_h)
        if h not in base_hashes:
            base_hashes.append(h)
        return base_hashes.index(h)

    def qi(name_or_h):
        h = 0 if not name_or_h else fl.h(name_or_h)
        if h not in qual_hashes:
            qual_hashes.append(h)
        return qual_hashes.index(h)

    def oi(name_or_h):
        h = fl.h(name_or_h)
        if h not in owner_hashes:
            owner_hashes.append(h)
        return owner_hashes.index(h)

    f_base, f_qual, f_owner, f_val = [], [], [], []
    i_base, i_qual, i_owner, i_val = [], [], [], []

    # Overall 100% completion row
    f_base.append(bi('totalprogressmade'))
    f_qual.append(0)
    f_owner.append(0)
    f_val.append(fl.f32(overall_pct))

    # All 35 checklist lines
    for ln in checklist.LINES:
        f_base.append(bi('totalprogressmade'))
        f_qual.append(qi(ln['qual']))
        f_owner.append(0)
        if ln['key'] == 'story':
            f_val.append(fl.f32(story_pct))
        elif ln['key'] == 'optionaltasks':
            f_val.append(checklist.percent_for('optionaltasks', side_tasks))
        else:
            f_val.append(fl.f32(25.0))

    # Key integer counters
    for (bname, qname, oname, val) in (
        ('sidetaskscompleted', 0, 'story000', side_tasks),
        ('ganglocationscleared', 'allgangs', 'story000', 10),
        ('uniquestuntscompleted', 'totalstunts', 'story000', 50),
        ('challengescompleted', 0, 'story000', 20),
    ):
        i_base.append(bi(bname))
        i_qual.append(qi(qname))
        i_owner.append(oi(oname))
        i_val.append(val)

    # highestmedal rows
    for oh, mv in medals.items():
        i_base.append(bi('highestmedal'))
        i_qual.append(0)
        i_owner.append(oi(oh))
        i_val.append(mv)

    stat_sec = {'$0x7a47cb05': {'$0x0635cbd9': {
        '$0x0d49085d': {
            '$0x92f37a48': {'$content': 'int_array', '$data': f_base},
            '$0x4d20ff5b': {'$content': 'int_array', '$data': f_qual},
            '$0x46be9d78': {'$content': 'int_array', '$data': f_owner},
            '$0x450ce2f0': {'$content': 'float_array', '$data': f_val},
        },
        '$0x085ee24c': {
            '$0x92f37a48': {'$content': 'int_array', '$data': i_base},
            '$0x4d20ff5b': {'$content': 'int_array', '$data': i_qual},
            '$0x46be9d78': {'$content': 'int_array', '$data': i_owner},
            '$0x450ce2f0': {'$content': 'int_array', '$data': i_val},
        },
        '$0x50983a95': base_hashes,
        '$0x592f1d24': qual_hashes,
        '$0xe93457ea': owner_hashes,
    }}}

    comp_sec = {missions.SCRIPT: {fl.key(missions.SEC_COMPLETION): {missions.SCRIPT_INNER: {
        missions.K_RECORDS: [
            {missions.K_ID: {'$data': '0x%08x' % h}, missions.K_TYPE: ct}
            for h, ct in completion_records
        ]
    }}}}

    disc_sec = {fl.CODE: {fl.key(missions.SEC_DISCOVERY): {
        missions.K_FLAGSTATE: [
            {missions.K_NAME: {'$data': '0x%08x' % h}, missions.K_FLAGS: flg}
            for h, flg in flag_states
        ],
        fl.key('Discovered'): [],
        fl.key('DiscoveryOrder'): [],
    }}}

    ao_sec = {missions.SCRIPT: {fl.key(missions.SEC_AMBIENT): {missions.SCRIPT_INNER: {
        missions.K_AO: [
            {missions.K_AO_ID: {'$data': '0x%08x' % h}, missions.K_AO_STATE: st_v, missions.K_AO_FLAGS: flg}
            for h, st_v, flg in ambient_objs
        ],
        missions.K_ACTIVE_AO: [
            {missions.K_AO_ID: {'$data': '0x%08x' % h}, fl.key('CompletedTasks'): 0}
            for h in active_ambient
        ],
    }}}}

    # Protected story sections (including NonInteractiveEvents 0xf3401149 with Raul post-Sunset state)
    flow_sec = {missions.SCRIPT: {fl.key(0xd9851844): {missions.SCRIPT_INNER: {
        fl.key('FlowStateSaveData'): [{'$0x11111111': {'$data': '0x10a6af1b'}, '$0x22222222': 99}]
    }}}}
    nie_sec = {fl.CODE: {fl.key(0xf3401149): {
        '$0x33333333': [{'$0x44444444': {'$data': '0x8576521b'}, '$0x55555555': 0}]  # Raul non-interactive event state
    }}}
    pers_sec = {fl.CODE: {fl.key(0x56e4cf96): {
        fl.key('DeathInfos'): [{'$0xd8469403': {'$data': '0x8576521b'}, '$0x66666666': 1}],
        fl.key('ReviveInfos'): [],
    }}}
    heist_sec = {missions.SCRIPT: {fl.key(0xe9bcf3c7): {missions.SCRIPT_INNER: {
        fl.key('ActiveHeistEntrySaveData'): []
    }}}}
    cpers_sec = {missions.SCRIPT: {fl.key(0xc5c89169): {missions.SCRIPT_INNER: {'$0x77777777': 1}}}}
    ctags_sec = {fl.CODE: {fl.key(0x8496351d): {fl.key('ActiveContentTags'): [{'$0x88888888': {'$data': '0x2ce5451c'}}]}}}

    sections = [
        (fl.STATS, _jbytes(stat_sec)),
        (missions.SEC_COMPLETION, _jbytes(comp_sec)),
        (missions.SEC_DISCOVERY, _jbytes(disc_sec)),
        (missions.SEC_AMBIENT, _jbytes(ao_sec)),
        (0xd9851844, _jbytes(flow_sec)),
        (0xf3401149, _jbytes(nie_sec)),
        (0x56e4cf96, _jbytes(pers_sec)),
        (0xe9bcf3c7, _jbytes(heist_sec)),
        (0xc5c89169, _jbytes(cpers_sec)),
        (0x8496351d, _jbytes(ctags_sec)),
    ]
    return build_padded_jsav(sections, container_size=container_size)


class MissionDataAndPrecisionTest(unittest.TestCase):
    def test_missiondata_hashes_and_protections(self):
        self.assertGreaterEqual(len(missiondata.MISSIONS), 200)
        for m in missiondata.MISSIONS:
            if m['mission_id']:
                self.assertEqual(money.joaat(m['mission_id']), m['hash'], m['mission_id'])
        self.assertIn(0xf3401149, missiondata.PROTECTED_STORY_HASHES)
        self.assertIn(0xd9851844, missiondata.PROTECTED_STORY_HASHES)
        self.assertIn(0xf3401149, savebrowse.READ_ONLY)
        self.assertIn(0x10a6af1b, missiondata.BY_HASH)
        self.assertEqual(missiondata.BY_HASH[0x10a6af1b]['title'], 'Sunset')
        self.assertEqual(missiondata.BY_HASH[0x10a6af1b]['mission_id'], 'rob_death')

    def test_one_ulp_precision_fix(self):
        # 1 ULP below 100.0 in IEEE-754 float32 (0x42c7ffff) snaps to exact 100.0 (0x42c80000)
        below = struct.unpack('<f', struct.pack('<I', 0x42c7ffff))[0]
        above = struct.unpack('<f', struct.pack('<I', 0x42c80001))[0]
        self.assertLess(below, 100.0)
        self.assertEqual(checklist.snap_100(below), 100.0)
        self.assertEqual(checklist.snap_100(above), 100.0)
        self.assertEqual(checklist.percent_for('optionaltasks', 100), 99.0)
        self.assertLess(checklist.percent_for('optionaltasks', 101), 100.0)
        self.assertEqual(checklist.percent_for('optionaltasks', 102), 100.0)
        self.assertEqual(checklist.overall_of({ln['key']: 100.0 for ln in checklist.LINES}), 100.0)


class SafeDefaultPostStory100Test(unittest.TestCase):
    def test_post_story_100_completes_non_story_and_locks_story_and_raul(self):
        b = make_mission_save(story_pct=100.0, overall_pct=67.5, side_tasks=42)
        orig_guard = checklist.snapshot_story_guards(b)

        out, log = savedit.apply(b, {'completion': {'postStory100': {'exact_size': True}}})
        self.assertTrue(log)
        # Exact decrypted container length preserved
        self.assertEqual(len(out), len(b))

        # Pause-menu completion counter hits exact 100.0%
        ck = checklist.read(out)
        self.assertEqual(ck['overall']['stored'], 100.0)
        self.assertEqual(ck['overall']['computed'], 100.0)
        self.assertEqual(ck['nonStoryComplete'], ck['nonStoryOf'])

        # Optional tasks counter hits 102 (100.0% via 1-ULP 3-op formula)
        opt_line = next(l for l in ck['lines'] if l['key'] == 'optionaltasks')
        self.assertEqual(opt_line['value'], 102)
        self.assertEqual(opt_line['percent'], 100.0)

        # ALL protected story sections (including NonInteractiveEvents 0xf3401149, ScriptFlow, PersChars),
        # story completion records, totalprogressmade.story, and Raul/Sunset flags are byte-for-byte identical!
        checklist.verify_story_guards(orig_guard, out)
        for h, _ in missiondata.PROTECTED_STORY_SECTIONS:
            self.assertEqual(savedit.section(out, h), savedit.section(b, h), f'section {h:08x} mutated!')

        # Idempotent on second run
        out2, log2 = savedit.apply(out, {'completion': {'postStory100': {'exact_size': True}}})
        self.assertEqual(out2, out)
        self.assertEqual(log2, [])

    def test_post_story_100_preserves_mid_story_percent_while_setting_overall_100(self):
        b = make_mission_save(story_pct=42.57, overall_pct=31.0, side_tasks=10)
        out, _ = checklist.apply(b, {'mode': 'post_story_100'})
        ck = checklist.read(out)
        story_line = next(l for l in ck['lines'] if l['key'] == 'story')
        self.assertAlmostEqual(story_line['percent'], 42.57, places=4)
        self.assertEqual(ck['overall']['stored'], 100.0)
        self.assertEqual(len(out), len(b))

    def test_story_guard_detects_noninteractive_events_tampering(self):
        b = make_mission_save()
        guard = checklist.snapshot_story_guards(b)
        s = fl.Save(b)
        nie = s.text(0xf3401149).replace(b':0}', b':1}')
        s.set_text(0xf3401149, nie)
        tampered = s.build()
        with self.assertRaises(fl.FeatureError) as ctx:
            checklist.verify_story_guards(guard, tampered)
        self.assertEqual(str(ctx.exception), 'story_protected')


class AdvancedMissionRepairTest(unittest.TestCase):
    def test_read_classifies_all_four_states_and_stuck_blip(self):
        b = make_mission_save()
        info = missions.read(b)
        self.assertTrue(info['editable'])
        self.assertEqual(info['containerBytes'], len(b))
        by_id = {m['id']: m for m in info['missions']}

        # Completed cleanly
        self.assertEqual(by_id['10a6af1b']['state'], 'Completed')       # Sunset
        self.assertFalse(by_id['10a6af1b']['stuck'])
        # Completed BUT radar blip 0x40 stuck on
        self.assertEqual(by_id['845ad609']['state'], 'Completed')       # Mall Rats
        self.assertTrue(by_id['845ad609']['stuck'])
        self.assertTrue(by_id['845ad609']['blipActive'])
        # Active/In-Progress (0x40 on radar + ambient state 2)
        self.assertEqual(by_id['c14e510a']['state'], 'Active/In-Progress')  # Bring Out the Chimp
        # Missed (later mission csc_drt_final in same strand is Completed)
        self.assertEqual(by_id['94e786df']['state'], 'Missed')          # Twist Wrist, Smash, Grab
        # Locked (prereq csc_eco_monk not yet completed)
        self.assertEqual(by_id['dfdfe85f']['state'], 'Locked')          # Sisters of the Sea

    def test_mark_completed_syncs_checklist_clears_blip_and_unlocks_next_gate(self):
        b = make_mission_save(side_tasks=2)  # 2 existing optional records: csc_drt_mall, csc_drt_final
        nie_before = savedit.section(b, 0xf3401149)

        # Mark csc_eco_monk (c14e510a, Bring Out the Chimp) as Completed
        out, log = savedit.apply(b, {'missions': {'overrides': [{'id': 'c14e510a', 'action': 'complete'}]}})
        self.assertEqual(len(out), len(b))  # Exact container byte length preserved!
        self.assertEqual(savedit.section(out, 0xf3401149), nie_before)
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]['nextGateUnlocked']['id'], 'dfdfe85f')  # Sisters of the Sea unlocked!

        after = missions.read(out)
        by_id = {m['id']: m for m in after['missions']}
        # Mission completed & blip 0x40 cleared -> 0x80, ambient state -> 3, medal -> 1
        self.assertEqual(by_id['c14e510a']['state'], 'Completed')
        self.assertFalse(by_id['c14e510a']['blipActive'])
        self.assertEqual(by_id['c14e510a']['mapFlags'], '0x80')
        self.assertEqual(by_id['c14e510a']['ambientState'], 3)
        self.assertEqual(by_id['c14e510a']['medal'], 1)
        # Next sequential mission gate unlocked on radar (0x40) & ambient state 0 -> 2
        self.assertEqual(by_id['dfdfe85f']['state'], 'Active/In-Progress')
        self.assertTrue(by_id['dfdfe85f']['blipActive'])
        self.assertEqual(by_id['dfdfe85f']['mapFlags'], '0x40')
        self.assertEqual(by_id['dfdfe85f']['ambientState'], 2)
        # Matching checklist.py entry synced (2 -> 3 optional records)
        ck = checklist.read(out)
        opt = next(l for l in ck['lines'] if l['key'] == 'optionaltasks')
        self.assertEqual(opt['value'], 3)
        self.assertAlmostEqual(opt['percent'], checklist.percent_for('optionaltasks', 3), places=5)

    def test_reset_to_active_clears_completion_re_enables_blip_and_keeps_other_chapters(self):
        b = make_mission_save(side_tasks=2)
        # Reset Mall Rats (845ad609) to Active/Re-Trigger
        out, log = missions.apply(b, {'overrides': [{'id': '845ad609', 'action': 'active'}]})
        self.assertEqual(len(out), len(b))
        self.assertTrue(log)

        after = missions.read(out)
        by_id = {m['id']: m for m in after['missions']}
        self.assertEqual(by_id['845ad609']['state'], 'Active/In-Progress')
        self.assertIsNone(by_id['845ad609']['completionType'])
        self.assertEqual(by_id['845ad609']['mapFlags'], '0x40')
        self.assertEqual(by_id['845ad609']['ambientState'], 2)
        self.assertEqual(by_id['845ad609']['medal'], 0)
        # All other story & optional records untouched!
        self.assertEqual(by_id['10a6af1b']['state'], 'Completed')
        self.assertEqual(by_id['2ce5451c']['state'], 'Completed')
        self.assertEqual(by_id['5efd1f79']['state'], 'Completed')
        # Checklist counter decremented 2 -> 1
        ck = checklist.read(out)
        opt = next(l for l in ck['lines'] if l['key'] == 'optionaltasks')
        self.assertEqual(opt['value'], 1)

    def test_main_story_override_requires_explicit_confirmation(self):
        b = make_mission_save()
        # Refused without confirmStoryOverride=True
        with self.assertRaises(fl.FeatureError) as ctx:
            missions.apply(b, {'overrides': [{'id': '75c603d9', 'action': 'complete'}]})  # rob_bank (Credit Check)
        self.assertEqual(str(ctx.exception), 'story_confirm_required')

        # Allowed with confirmStoryOverride=True; unlocks nextGate rob_veh (b68ccbec) & keeps NonInteractiveEvents intact
        nie_before = savedit.section(b, 0xf3401149)
        out, log = missions.apply(b, {
            'overrides': [{'id': '75c603d9', 'action': 'complete'}],
            'confirmStoryOverride': True,
        })
        self.assertEqual(len(out), len(b))
        self.assertEqual(savedit.section(out, 0xf3401149), nie_before)
        self.assertEqual(log[0]['nextGateUnlocked']['id'], 'b68ccbec')  # Meet the Heders
        by_id = {m['id']: m for m in missions.read(out)['missions']}
        self.assertEqual(by_id['75c603d9']['state'], 'Completed')
        self.assertEqual(by_id['75c603d9']['mapFlags'], '0x80')
        self.assertEqual(by_id['b68ccbec']['mapFlags'], '0x40')

    def test_refuses_when_container_lacks_slack_for_identical_byte_length(self):
        # Tightly packed save with zero trailing padding (like real PS5 JSAV saves):
        # default grows cleanly to the next 16-byte alignment; explicit exact_size=True refuses.
        b = make_mission_save(container_size=None)
        out, log = missions.apply(b, {'overrides': [{'id': 'c14e510a', 'action': 'complete'}]})
        self.assertTrue(log)
        self.assertEqual(len(out) % 16, 0)
        self.assertGreaterEqual(len(out), len(b))
        with self.assertRaises(fl.FeatureError) as ctx:
            missions.apply(b, {'overrides': [{'id': 'c14e510a', 'action': 'complete'}], 'exact_size': True})
        self.assertEqual(str(ctx.exception), 'container_size_changed')

    def test_post_story_100_try_module_log_formatting(self):
        # Regression: 'Post-Story 100%%: %s' must never raise ValueError (save_bad_request) when a sub-module makes changes
        log = []
        out = checklist._try_module(b'dummy', lambda cur, ch: (cur, [{'what': 'robberies'}]), {}, log, 'robberies')
        self.assertEqual(out, b'dummy')
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]['label'], 'Post-Story 100%: robberies')


class MissionApiAndCopyEditsTest(unittest.TestCase):
    def test_copyedits_copies_post_story_100_and_skips_mission_overrides(self):
        src = make_mission_save()
        dst = make_mission_save(side_tasks=15)
        edits = {
            'completion': {'postStory100': {'exact_size': True}},
            'missions': {'overrides': [{'id': 'c14e510a', 'action': 'complete', 'label': 'Bring Out the Chimp'}]},
        }
        self.assertEqual(copyedits.count(edits), 2)
        out, skipped = copyedits.translate(src, dst, edits)
        self.assertIn('postStory100', out.get('completion', {}))
        self.assertNotIn('missions', out)
        self.assertTrue(any(s['part'] == 'missions' and s['why'] == 'save_specific' for s in skipped))

    def test_http_missions_and_preview_endpoints(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        slot_dir = pathlib.Path(tmp.name) / 'slot0'
        slot_dir.mkdir()
        (slot_dir / 'SARC0001').write_bytes(make_mission_save())

        orig_state = dict(app.STATE)
        srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()

        def cleanup():
            srv.shutdown()
            srv.server_close()
            app.STATE.clear()
            app.STATE.update(orig_state)

        self.addCleanup(cleanup)
        app.STATE.update({
            'console': {'host': '192.168.1.50', 'name': 'PS5', 'hostId': 'AABBCCDDEEFF', 'firmware': '14230000'},
            'paired': True, 'session': tmp.name,
            'slots': [{'file': 'sdimg_SAVEDATASARC0001', 'inner': 'SARC0001', 'dir': str(slot_dir),
                       'modified': False, 'items': [], 'ammo': [], 'changes': [], 'applied': None}],
        })

        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        # 1. GET /api/missions
        conn.request('GET', '/api/missions?file=sdimg_SAVEDATASARC0001', headers={'Host': f'127.0.0.1:{port}'})
        resp = conn.getresponse()
        body = json.loads(resp.read().decode())
        self.assertEqual(resp.status, 200)
        self.assertTrue(body['editable'])
        self.assertGreaterEqual(body['total'], 200)
        self.assertEqual(body['containerBytes'], 32768)

        # 2. POST /api/preview with Safe Default postStory100
        conn.request('POST', '/api/preview',
                     body=json.dumps({'file': 'sdimg_SAVEDATASARC0001', 'completion': {'postStory100': {'exact_size': True}}}),
                     headers={'Content-Type': 'application/json', 'Host': f'127.0.0.1:{port}'})
        resp = conn.getresponse()
        body = json.loads(resp.read().decode())
        self.assertEqual(resp.status, 200)
        self.assertTrue(body['ok'])
        self.assertEqual(body['overall']['stored'], 100.0)
        conn.close()

        # 3. patch_edits validation
        ok = app.patch_edits({'missions': {'overrides': [{'id': 'c14e510a', 'action': 'complete'}], 'confirmStoryOverride': False}})
        self.assertIn('missions', ok)
        with self.assertRaises(ValueError):
            app.patch_edits({'missions': 'bad'})


if __name__ == '__main__':
    unittest.main()
