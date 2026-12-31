"""No Paws Clause in the Missed events panel (socialposts, 1.50.0; re-offer reworked in 1.52.0 and 1.70.0). Detection on
the shapes the saves show: killed (the police article or ScriptFlow's killed node), rescued (its rescued node, the rescue
tags or the furry account's post 43eb0f17), over with no sign of a rescue (the encounter's own cooldown, 8833c1bc, never
ends) and never met. Int 222ce3c0 and four bools of ScriptContentPersistent decided it up to 1.69.1, but they belong to
other things in the story (GitHub #862). The experimental re-offer: the encounter's records leave Cooldowns and its counters
go back, the "over" tag 289f15b1 leaves ContentTags, the done nodes 7393ef18 and ed699cde leave ScriptFlow's done list and
the waiting node a3cc9723 is back in its active list; every other byte of the save stays. Its refusals and the read-back.
Synthetic saves first (no player data, shapes mirroring the captures), then the owner's and other players' saves when they
are on this machine (read only)."""
import os
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # synth.py, when run on its own

import json
import unittest

import synth
import encounters as E
import featurelib as fl
import savedit
import socialposts as S
from test_missables import (chapter_tags, social_with, tags_section, news_section, completion_section,
                            KILL_ARTICLE, DONE_ARTICLE, KILL_POST, events)
from test_socialposts import COLLAB, slot

SEC_SCP = 0xc5c89169                               # ScriptContentPersistent
KILLED = [(0x2831d744, False), (0x2cd19999, True), (0x170620f5, True), (0xaa20df6a, True)]   # the game's order
MET = 0x222ce3c0
FAMILY = 0x8833c1bc                                # joaat('policechopperhunt')
NEVER_ENDS = 4294967295
ROWS = [(NEVER_ENDS, 0, 1), (NEVER_ENDS, 4, 2)]    # (ExpireTimes, VariationIndices, Categories) after the encounter
COUNTS = (1, 1, 1)                                 # AttractCounts, EngageCounts, ExhaustCounts after it


def cooldowns(rows=(), counts=None):
    """Cooldowns 749dffa7 as the game writes it, with unrelated families around the encounter's records and counters."""
    fam = [(0x11223344, 900, 0, 1)] + [(FAMILY,) + r for r in rows[:1]] + [(0x3a4319f1, NEVER_ENDS, 1, 1)] \
        + [(FAMILY,) + r for r in rows[1:]] + [(0x55667788, 0, 2, 2)]
    eng = [(0x11223344, 4, 2, 0)] + ([(FAMILY,) + tuple(counts)] if counts else []) + [(0x3a4319f1, 3, 3, 1)]

    def arr(kind, vals):
        return {'$content': kind, '$data': list(vals)}
    cols, ecols = list(zip(*fam)), list(zip(*eng))
    d = {'$0xc7328abf': {'$0x98874c72': arr('int_array', [7]), '$0x3fe7456c': arr('int_array', [19657])},
         E.K_FC: {E.K_NAMES: arr('int_array', cols[0]), E.K_EXPIRE: arr('int_array', cols[1]),
                  E.K_VAR: arr('char_array', cols[2]), E.K_CAT: arr('char_array', cols[3])},
         E.K_FE: {E.K_NAMES: arr('int_array', ecols[0]), E.K_ATTRACT: arr('char_array', ecols[1]),
                  E.K_ENGAGE: arr('char_array', ecols[2]), E.K_EXHAUST: arr('char_array', ecols[3])},
         E.K_SPAWNS: arr('int64_array', [5, -6])}
    return json.dumps({fl.CODE: {fl.key(E.SEC): d}}, separators=(',', ':')).encode()


def gp_section(bools=(), ints=(), filler=True):
    """ScriptContentPersistent c5c89169 laid out as the game writes it: the empty lists, GlobalPersistentIntData
    0924889d, the two one-entry placeholder lists, GlobalPersistentBoolData 7e28a2a9, the vector and guid lists. With
    filler, unrelated entries around the given ones (3eeac45c = -1 right before 222ce3c0, as in every save)."""
    def row(h, v):
        return '{"$0x6098a50e":{"$data":"0x%08x"},"$0xf4e53011":%s}' % (h, json.dumps(v))
    ints = ([(0x158f035c, 8), (0x3eeac45c, -1)] if filler else []) + list(ints) + ([(0x73b48f89, 19)] if filler else [])
    bools = ([(0x68ff6a35, False), (0x1b81b212, True)] if filler else []) + list(bools) + ([(0x247feca8, True)] if filler else [])
    inner = ('{"$0xa9539d28":[],"$0xe9cc961a":[],"$0x0dc96cf9":[],"$0x0924889d":[%s],'
             '"$0x0b11582f":[{"$0x6098a50e":{"$data":"0x00000000"},"$0xf4e53011":0}],'
             '"$0xd2542122":[{"$0x6098a50e":{"$data":"0x00000000"},"$0xf4e53011":0.0}],"$0x7e28a2a9":[%s],'
             '"$0xa4618110":[{"$0x6098a50e":{"$data":"0xe48e6e21"},"$0xf4e53011":{"$x":3.0,"$y":0.0,"$z":0.0}}],'
             '"$0xd67c4a3d":[{"$0x6098a50e":{"$data":"0x00000000"},"$0xf4e53011":{"$data":"00000000-0000-0000-0000-000000000000"}}]}'
             % (','.join(row(h, v) for h, v in ints), ','.join(row(h, v) for h, v in bools)))
    return ('{"$0x24d043f2":{"$0xc5c89169":{"$0x45a134ec":%s}}}' % inner).encode()


TAG, RESCUED_TAG = 0x289f15b1, 0x0308b043
DONE_NODE, KILLED_NODE, RESCUED_NODE, WAIT = 0x7393ef18, 0xed699cde, 0xd263d73e, 0xa3cc9723
OVER = ['289f15b1', '7393ef18', 'ed699cde']
ALL = ['8833c1bc'] + OVER


def sid(h):
    return h - (1 << 32) if h & 0x80000000 else h


def flow_section(active=(), done=(), filler=True):
    """ScriptFlow d9851844 laid out as the game writes it: the current-node object, the active list aabfe8db
    ({id, fd24cf9c, 7c27f103}) and the done list e528edb8 ({id}), both sorted by the signed id, and three counters.
    With filler, unrelated nodes on both sides of the given ones. active: [(id, fd24cf9c)]."""
    act = sorted([(sid(h), v) for h, v in active] + ([(-2143856861, 1), (-1551637291, 1), (-1524018932, 2), (98038178 + 1, 1)] if filler else []))
    dn = sorted([sid(h) for h in done] + ([-2000000000, 1939074840 - 1, 1939074840 + 1, 2000000000] if filler else []))
    return ('{"$0x24d043f2":{"$0xd9851844":{"$0x45a134ec":{"$0xb1c573d9":{"$0x34a340f1":{"$0x53149a19":4101,'
            '"$0xe30a73b2":1532948478,"$0xacec22be":0,"$0x8ef931f5":true,"$0x35500787":true,"$0x0b7eba0f":4101},'
            '"$0xaabfe8db":[%s],"$0xe528edb8":[%s],"$0xab5cbcd4":1,"$0x7abacb52":1,"$0x93206268":58}}}}}'
            % (','.join('{"$0xe30a73b2":%d,"$0xfd24cf9c":%d,"$0x7c27f103":0}' % x for x in act),
               ','.join('{"$0xe30a73b2":%d}' % x for x in dn))).encode()


def save(bools=(), ints=(), articles=(), posts=(), ch=(5, 4), records=None, filler=True, gp=True, collab=0,
         tags=(), done=(), wait=True, flow=True, rows=(), counts=None, cool=True):
    """A save with the given No Paws Clause shape. tags: extra content tags; done: ScriptFlow done nodes; wait: the
    waiting node a3cc9723 in the active list (every save that never met Chase, from Chapter 3)."""
    secs = [(S.SEC, social_with((COLLAB, collab), [(150 + i, p, 0) for i, p in enumerate(posts)])),
            (S.SEC_TAGS, tags_section(chapter_tags(*ch)[:1] + list(tags) + chapter_tags(*ch)[1:])),
            (S.SEC_NEWS, news_section(articles))]
    if gp:
        secs.append((SEC_SCP, gp_section(bools, ints, filler)))
    if cool:
        secs.append((E.SEC, cooldowns(rows, counts)))
    if flow:
        secs.append((S.SEC_FLOW, flow_section([(WAIT, 1)] if wait else [], done)))
    if records is not None:
        secs.append((S.SEC_COMPLETION, completion_section(records)))
    return synth.container(secs)


def np(b):
    return events(b)['noPawsClause']


def killed(**kw):
    """The shape of a killed save: the article and the post (and the generic late-game article, as in the End of the Road
    save), the encounter's cooldown, the four bools and 222ce3c0 that have nothing to do with it, the "over" tag, the done and killed nodes, and (in most of
    them) no waiting node."""
    kw.setdefault('articles', [DONE_ARTICLE, KILL_ARTICLE])
    kw.setdefault('tags', [TAG])
    kw.setdefault('done', [DONE_NODE, KILLED_NODE])
    kw.setdefault('wait', False)
    kw.setdefault('rows', ROWS)
    kw.setdefault('counts', COUNTS)
    return save(bools=KILLED, ints=[(MET, 0)], posts=[KILL_POST], **kw)


EDITED = (E.SEC, S.SEC_TAGS, S.SEC_FLOW)


def others(b):
    s = fl.Save(b)
    return {e[0]: t for e, t in zip(s.ents, s.secs) if e[0] not in EDITED}


def section(b, sec):
    return fl.Save(b).text(sec)


class Detect(unittest.TestCase):
    def test_the_killed_signature_reads_missed_not_probably_done(self):
        # the 1.49.0 bug: this shape read 'done_likely' because 91a0570c was a 'done' rule checked before 'missed'
        ev = np(killed())
        self.assertEqual((ev['state'], ev['evidence']), ('missed', ['article', 'ed837404']))
        self.assertEqual((ev['canReoffer'], ev['alreadyOn'], ev['status'], ev['remove'], ev['restore']),
                         (True, False, 'experimental', ALL, ['a3cc9723']))

    def test_right_after_the_kill_it_is_missed_but_too_early_to_re_offer(self):
        # dewrano's killed capture (save 6) has the markers but not yet the aftermath. Up to 1.69.x: 'open', "can still turn up"
        b = save(ch=(3, 2), tags=[TAG], done=[DONE_NODE, KILLED_NODE], wait=False, rows=ROWS, counts=COUNTS)
        ev = np(b)
        self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer'], ev['reason'], ev['remove']),
                         ('missed', ['flow', 'ed699cde'], False, 'early', []))
        with self.assertRaises(fl.FeatureError):
            S.apply(b, {'noPawsClause': True})

    def test_all_three_dead_is_missed(self):                             # StackTheFennec, GitHub #525
        ev = np(save(ch=(3, 2), tags=[TAG], done=[DONE_NODE, 0x5b2a230b], wait=False))
        self.assertEqual((ev['state'], ev['canReoffer'], ev['reason']), ('missed', False, 'not_working'))
        self.assertEqual(np(save(ch=(5, 4), tags=[TAG], wait=True))['state'], 'open')   # the tag is in saves that never met Chase too

    def test_a_rescued_save_with_the_four_bools_is_done(self):
        # two players' saves: Chase rescued (node, tag, article 32cdaa68), and the four bools of a killed save as well
        b = save(bools=KILLED, ints=[(MET, 0)], tags=[TAG, RESCUED_TAG], done=[DONE_NODE, RESCUED_NODE], wait=False)
        self.assertEqual((np(b)['state'], np(b)['evidence'], np(b)['canReoffer']), ('done', ['flow', 'd263d73e'], False))
        # re-offered, then finished: the old article stays, and it is done
        self.assertEqual(np(save(articles=[KILL_ARTICLE], done=[DONE_NODE, RESCUED_NODE], wait=False))['state'], 'done')

    def test_the_rescue_tags_without_the_aftermath_read_done(self):
        # GitHub #373 (almarar10): a rescued save before its aftermath, as dewrano's rescued capture (save 4) and the
        # reporter's PS5 save show it: the "over" tag, the rescue tag 0308b043 and the rescued node, none of the four
        # bools, 222ce3c0, the article or the post. Up to 1.59.x it read 'open' ("can still turn up"). Now 'done',
        # with or without the waiting node (the reporter's save kept it), and nothing is offered or written.
        for wait in (True, False):
            b = save(ch=(3, 2), tags=[TAG, RESCUED_TAG], done=[DONE_NODE, RESCUED_NODE], wait=wait)
            ev = np(b)
            self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer'], ev['reason'], ev['remove']),
                             ('done', ['flow', 'd263d73e'], False, 'not_missed', []), wait)
            self.assertEqual(np(save(ch=(3, 2), tags=[TAG, RESCUED_TAG], wait=wait))['evidence'], ['tags', '289f15b1/0308b043'])
            with self.assertRaises(fl.FeatureError) as e:
                S.apply(b, {'noPawsClause': True})
            self.assertEqual(str(e.exception), 'event_not_missed')
        for tags in ([RESCUED_TAG], [TAG]):           # either tag alone is not enough
            self.assertEqual(np(save(ch=(3, 2), tags=tags, wait=False))['state'], 'open', tags)
        # the aftermath's own signs still decide first: a death sign outranks the tags
        self.assertEqual(np(save(articles=[KILL_ARTICLE], tags=[TAG, RESCUED_TAG], ch=(3, 2)))['state'], 'missed')
        # the cooldown never ends after a rescue either: it doesn't make a rescued save missed
        self.assertEqual(np(save(tags=[TAG, RESCUED_TAG], rows=ROWS, counts=COUNTS))['state'], 'done')
        self.assertEqual(np(save(ch=(2, 1), tags=[TAG, RESCUED_TAG]))['state'], 'done')   # the tags are proof enough

    def test_the_re_offer_is_on(self):
        self.assertTrue(S.NOPAWS_REOFFER)
        S.NOPAWS_REOFFER = False
        try:
            ev = np(killed())
            self.assertEqual((ev['canReoffer'], ev['reason'], ev['remove']), (False, 'not_working', ALL))
            with self.assertRaises(fl.FeatureError) as e:
                S.apply(killed(), {'noPawsClause': True})
            self.assertEqual(str(e.exception), 'event_not_missed')
        finally:
            S.NOPAWS_REOFFER = True

    def test_each_sign_alone_reads_missed(self):
        ev = np(save(articles=[KILL_ARTICLE], wait=False))
        self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer']), ('missed', ['article', 'ed837404'], True))
        ev = np(save(rows=ROWS, counts=COUNTS))
        self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer'], ev['remove'], ev['restore']),
                         ('missed', ['cooldown', '8833c1bc'], True, ['8833c1bc'], []))

    def test_the_int_and_the_four_bools_say_nothing(self):
        # GitHub #862 (magvlas): they belong to other things in the story. 14 saves here have 222ce3c0 and never met Chase;
        # up to 1.69.1 they read 'done', and a save with the four bools alone read 'missed'
        for kw in ({'ints': [(MET, 0)]}, {'ints': [(MET, -862726045)], 'articles': [DONE_ARTICLE]}, {'bools': KILLED},
                   {'bools': KILLED, 'ints': [(MET, 0)]}):
            ev = np(save(**kw))
            self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer']), ('open', None, False), kw)

    def test_a_running_cooldown_is_not_over(self):
        # dewrano's saves while the encounter runs: the records are there on a running time, nothing engaged
        ev = np(save(ch=(3, 2), rows=[(90000, 0, 0), (90000, 0, 1), (90000, 4, 2)], counts=(1, 0, 0)))
        self.assertEqual((ev['state'], ev['canReoffer']), ('open', False))

    def test_the_rescued_signature_reads_done(self):
        # the first rescued save (events-research 2c), as its shape: 222ce3c0 = 0 after 3eeac45c = -1 (the filler),
        # the cop-car post in the furry account's slot, no killed bools, no police article. 1.50.0's first build read
        # it as missed because of the post, and offered the re-offer.
        b = save(ints=[(MET, 0)], posts=[KILL_POST])
        ev = np(b)
        self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer'], ev['alreadyOn'], ev['remove']),
                         ('done', ['post', '43eb0f17'], False, False, []))
        for x in (b, save(posts=[KILL_POST])):
            with self.assertRaises(fl.FeatureError) as e:
                S.apply(x, {'noPawsClause': True})
            self.assertEqual(str(e.exception), 'event_not_missed')

    def test_never_met(self):
        self.assertEqual((np(save())['state'], np(save())['canReoffer']), ('open', False))
        self.assertEqual(np(save(ch=(3, 2)))['state'], 'open')
        self.assertEqual(np(save(ch=(2, 1)))['state'], 'not_reached')
        self.assertEqual(np(save(articles=[DONE_ARTICLE]))['state'], 'open')

    def test_missed_without_the_section_cannot_be_offered(self):
        ev = np(save(articles=[KILL_ARTICLE], cool=False))
        self.assertEqual((ev['state'], ev['canReoffer'], ev['reason']), ('missed', False, 'layout'))


class Reoffer(unittest.TestCase):
    def test_exactly_the_planned_entries_change(self):
        b = killed(records=[0x0aabbf63])
        nb, log = S.apply(b, {'noPawsClause': True})
        self.assertEqual(others(nb), others(b))                       # every other section byte for byte
        # ScriptContentPersistent, with the four bools and 222ce3c0, is one of them
        self.assertEqual(section(nb, SEC_SCP), section(b, SEC_SCP))
        # Cooldowns: exactly the text of a save without the encounter's records, its counters at 1, 0, 0
        self.assertEqual(section(nb, E.SEC), cooldowns(counts=(1, 0, 0)))
        # ContentTags: the text minus the "over" tag's entry and its comma
        row = b',{"$0x964561c1":{"$data":"0x289f15b1"},"$0xc4a17a2d":0,"$0x75ccd129":0}'
        self.assertEqual(section(b, S.SEC_TAGS).count(row), 1)
        self.assertEqual(section(nb, S.SEC_TAGS), section(b, S.SEC_TAGS).replace(row, b''))
        # ScriptFlow: exactly the text of the "before" shape (save 2): no done or killed node, the waiting node back
        self.assertEqual(section(nb, S.SEC_FLOW), flow_section([(WAIT, 1)], []))
        self.assertEqual((log[0]['event'], log[0]['removed'], log[0]['restored'], log[0]['sections'], log[0]['experimental']),
                         ('noPawsClause', ALL, ['a3cc9723'], ['749dffa7', '8496351d', 'd9851844'], True))

    def test_the_result_has_the_before_shape(self):
        # after the re-offer, the three sections read as a save that never met Chase, apart from the aftermath the
        # re-offer leaves (the article and the post)
        nb, _ = S.apply(killed(), {'noPawsClause': True})
        before = save(articles=[DONE_ARTICLE, KILL_ARTICLE], posts=[KILL_POST], counts=(1, 0, 0))
        for sec in EDITED:
            self.assertEqual(json.loads(section(nb, sec)), json.loads(section(before, sec)), hex(sec))

    def test_the_waiting_node_goes_in_at_its_sorted_place(self):
        nb, _ = S.apply(killed(), {'noPawsClause': True})
        d = json.loads(section(nb, S.SEC_FLOW))['$0x24d043f2']['$0xd9851844']['$0x45a134ec']['$0xb1c573d9']
        ids = [e['$0xe30a73b2'] for e in d['$0xaabfe8db']]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(ids.index(sid(WAIT)), 2)                      # between -1551637291 and -1524018932
        self.assertIn(S.NP_FLOW_WAIT_ROW, section(nb, S.SEC_FLOW))

    def test_a_killed_save_that_kept_its_waiting_node(self):
        # two killed saves (the End of the Road one among them) still hold a3cc9723: it stays as it is
        b = killed(wait=True)
        nb, log = S.apply(b, {'noPawsClause': True})
        self.assertEqual((log[0]['removed'], log[0]['restored']), (ALL, []))
        self.assertEqual(section(nb, S.SEC_FLOW), flow_section([(WAIT, 1)], []))

    def test_a_save_re_offered_by_an_older_version_gets_the_lock_off(self):
        # DeathyC1398 (#862): 1.52.0 to 1.69.1 cleared the tag and the nodes and left the cooldown, so Chase never came
        # back. Up to 1.69.1 such a save said "Re-offered already" and had no switch
        b = save(articles=[KILL_ARTICLE], posts=[KILL_POST], rows=ROWS, counts=COUNTS)
        ev = np(b)
        self.assertEqual((ev['state'], ev['canReoffer'], ev['alreadyOn'], ev['remove'], ev['restore']),
                         ('missed', True, False, ['8833c1bc'], []))
        nb, log = S.apply(b, {'noPawsClause': True})
        self.assertEqual(log[0]['sections'], ['749dffa7'])
        self.assertEqual(section(nb, E.SEC), cooldowns(counts=(1, 0, 0)))

    def test_the_counters_alone_count_too(self):
        # rows set to 0 or taken out by hand, the counters left: still used up
        nb, log = S.apply(save(articles=[KILL_ARTICLE], counts=(4, 2, 1)), {'noPawsClause': True})
        self.assertEqual((log[0]['removed'], section(nb, E.SEC)), (['8833c1bc'], cooldowns(counts=(1, 0, 0))))

    def test_three_records_go_together(self):
        nb, _ = S.apply(killed(rows=[(120000, 0, 0)] + ROWS), {'noPawsClause': True})
        self.assertEqual(section(nb, E.SEC), cooldowns(counts=(1, 0, 0)))

    def test_leaves_the_article_the_post_3eeac45c_and_the_rescue_tag(self):
        nb, _ = S.apply(killed(tags=[TAG, RESCUED_TAG]), {'noPawsClause': 'remove'})
        s = fl.Save(nb)
        self.assertEqual(S._articles(s), {DONE_ARTICLE, KILL_ARTICLE})
        t = s.text(S.SEC)
        self.assertIn(KILL_POST, {S._post_id(t, x) for x in S._posts(t)[1]})
        self.assertEqual([x for x in S._tag_ids(s) if x in (TAG, RESCUED_TAG)], [RESCUED_TAG])

    def test_removes_only_what_is_there(self):
        nb, log = S.apply(save(articles=[KILL_ARTICLE], posts=[KILL_POST], done=[DONE_NODE]), {'noPawsClause': True})
        self.assertEqual((log[0]['removed'], log[0]['sections']), (['7393ef18'], ['d9851844']))
        self.assertEqual(section(nb, E.SEC), cooldowns())

    def test_read_back_and_idempotent(self):
        nb, _ = S.apply(killed(), {'noPawsClause': True})
        ev = np(nb)
        # still missed (the article and post stay), nothing left to change: shown as re-offered, no switch
        self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer'], ev['alreadyOn'], ev['remove'], ev['restore']),
                         ('missed', ['article', 'ed837404'], False, True, [], []))
        self.assertEqual(S.apply(nb, {'noPawsClause': True}), (nb, []))

    def test_with_the_1010_collab_in_one_go_and_through_savedit(self):
        b = killed()
        nb, log = S.apply(b, {'collab1010': 'read', 'noPawsClause': True})
        self.assertEqual(slot(nb), (COLLAB, 1))
        self.assertEqual([x['event'] for x in log], ['collab1010', 'noPawsClause'])
        nb2, _ = savedit.apply(b, {'completion': {'missedEvents': {'noPawsClause': True}}})
        alone = S.apply(b, {'noPawsClause': True})[0]
        for sec in EDITED:
            self.assertEqual(section(nb2, sec), section(alone, sec))

    def test_off_changes_nothing(self):
        b = killed()
        self.assertEqual(S.apply(b, {'noPawsClause': False}), (b, []))


class Refusals(unittest.TestCase):
    def refused(self, b, code, val=True):
        with self.assertRaises(fl.FeatureError) as e:
            S.apply(b, {'noPawsClause': val})
        self.assertEqual(str(e.exception), code)

    def test_any_state_but_missed(self):
        self.refused(save(ints=[(MET, 0)], posts=[KILL_POST]), 'event_not_missed')          # rescued
        self.refused(save(), 'event_not_missed')                                          # never met
        self.refused(save(ch=(2, 1)), 'event_not_missed')                                 # before Chapter 3
        self.refused(save(rows=ROWS, posts=[KILL_POST]), 'event_not_missed')              # met, no sign he was killed

    def test_shapes_no_save_has(self):
        self.refused(save(articles=[KILL_ARTICLE], cool=False), 'event_layout')           # no Cooldowns
        b = killed()
        x = b'"$0x3e37b632":{"$content":"char_array","$data":[1,1,1,2,2]'                 # Categories, one too few
        self.assertEqual(b.count(x), 1)
        self.refused(synth.container([(e[0], sec.replace(x, x.replace(b'2,2]', b'2]')))
                                      for e, sec in zip(fl.Save(b).ents, fl.Save(b).secs)]), 'event_layout')
        self.refused(killed(flow=False), 'event_layout')                                  # no ScriptFlow
        self.refused(killed(tags=[TAG, TAG]), 'event_layout')                             # the tag twice
        self.refused(killed(done=[DONE_NODE, DONE_NODE, KILLED_NODE]), 'event_layout')    # a done node twice
        self.refused(killed(wait=True, done=[DONE_NODE]).replace(
            b'{"$0xe30a73b2":%d,"$0xfd24cf9c":1,' % sid(WAIT), b'{"$0xe30a73b2":%d,"$0xfd24cf9c":4,' % sid(WAIT)),
            'event_layout')                                                               # the waiting node, other values

    def test_an_unsorted_flow_list_is_refused_and_nothing_written(self):
        b = killed()
        x, y = b'{"$0xe30a73b2":-2143856861,"$0xfd24cf9c":1,"$0x7c27f103":0}', b'{"$0xe30a73b2":-1551637291,"$0xfd24cf9c":1,"$0x7c27f103":0}'
        self.assertEqual(b.count(x + b',' + y), 1)
        self.refused(b.replace(x + b',' + y, y + b',' + x), 'event_layout')

    def test_bad_values(self):
        for val in ('read', 'delivered', 1, [True]):
            self.refused(killed(), 'bad_request', val)

    def test_a_refusal_through_savedit_writes_nothing(self):
        with self.assertRaises(fl.FeatureError):
            savedit.apply(save(ints=[(MET, 0)]), {'completion': {'missedEvents': {'noPawsClause': True}}})


# ---------------------------------------------------------------- real saves (read only; skipped when absent)
ROOT = '/home/helm/projects/gta-6-save/'
A = ROOT + 'research_scratch/local_save_structure/data/decrypted-original/sdimg_SAVEDATASARC000%d/SARC000%d'
KILLED_SAVES = {'A2': A % (2, 2), 'A5': A % (5, 5), 'DEC': ROOT + 'research_scratch/newsaves/extracted/DECRYPTED/sdimg_SAVEDATASARC0000/SARC0000',
                'U178': ROOT + 'saves/SARC0000', 'D1': ROOT + 'saves/SARC0001'}
MET_SAVE = ROOT + 'research_scratch/megasave/vic100/dec/sdimg_SAVEDATASARC0000/sdimg_SAVEDATASARC0000/SARC0000'
RESCUED = '/home/helm/sandbox/furry-rescued/sdimg_SAVEDATASARC0001/SARC0001'   # another player's, read only
NEVER = {'A1': A % (1, 1), 'U157': ROOT + 'saves/SARC0000 (2)', 'S5': ROOT + 'saves/SARC0005'}


def load(path):
    with open(path, 'rb') as f:
        return f.read()


# dewrano's capture series (PS5, 6 Dec 2026; another player's saves, read only, never copied): manual saves 2 to 6 are
# SARC0001..SARC0005 (before, running, rescued, running again from a reload of save 2, killed)
CAPTURE = '/home/helm/sandbox/untrusted/nopaws-dewrano/sdimg_SAVEDATASARC%04d/SARC%04d'


def cap(n):
    return load(CAPTURE % (n - 1, n - 1))


class RealSaves(unittest.TestCase):
    def test_every_killed_player_reads_missed(self):
        seen = 0
        for name, p in KILLED_SAVES.items():
            if not os.path.exists(p):
                continue
            seen += 1
            ev = np(load(p))
            self.assertEqual((ev['state'], ev['evidence'][0], ev['canReoffer'], ev['remove']), ('missed', 'article', True, ALL), name)
        if not seen:
            self.skipTest('no killed save on this machine')

    def test_met_and_never_met(self):
        if os.path.exists(MET_SAVE):
            self.assertEqual((np(load(MET_SAVE))['state'], np(load(MET_SAVE))['canReoffer']), ('open', False))   # 222ce3c0 and nothing else: 'done' up to 1.69.1
        for name, p in NEVER.items():
            if os.path.exists(p):
                self.assertEqual(np(load(p))['state'], 'missed' if name == 'A1' else 'open', name)   # A1: right after the kill

    @unittest.skipUnless(os.path.exists(KILLED_SAVES['D1']), 'the End of the Road save is not on this machine')
    def test_end_of_the_road_save(self):
        b = load(KILLED_SAVES['D1'])
        self.assertEqual(np(b)['state'], 'missed')                    # 1.49.0 said 'done_likely' here
        nb, log = S.apply(b, {'noPawsClause': True})
        self.assertEqual((log[0]['removed'], log[0]['restored']), (ALL, []))   # this save kept its waiting node
        self.assertEqual(others(nb), others(b))
        old, new = (E._table(fl.Save(x).text(E.SEC)) for x in (b, nb))
        keep = [i for i, h in enumerate(old[1]) if h != FAMILY]
        self.assertGreater(len(old[1]), len(keep))
        for i in (1, 2, 3, 4):                                        # names, expiry, variation, category
            self.assertEqual([old[i][k] for k in keep], new[i])
        self.assertEqual({h: v for h, v in old[5].items() if v != new[5][h]}, {FAMILY: old[5][FAMILY]})
        self.assertEqual(new[5][FAMILY], (1, 0, 0))
        self.assertEqual(len(S._tag_ids(fl.Save(b))) - len(S._tag_ids(fl.Save(nb))), 1)
        self.assertEqual(len(S._flow(fl.Save(b))[1]) - len(S._flow(fl.Save(nb))[1]), 2)
        ev = np(nb)
        self.assertEqual((ev['state'], ev['canReoffer'], ev['alreadyOn']), ('missed', False, True))
        self.assertEqual(S.apply(nb, {'noPawsClause': True}), (nb, []))

    @unittest.skipUnless(os.path.exists(RESCUED), 'the rescued save is not on this machine')
    def test_the_rescued_save_reads_done_and_is_refused(self):
        b = load(RESCUED)
        ev = np(b)
        self.assertEqual((ev['state'], ev['canReoffer']), ('done', False))
        with self.assertRaises(fl.FeatureError):
            S.apply(b, {'noPawsClause': True})

    @unittest.skipUnless(os.path.exists(MET_SAVE), 'no met save on this machine')
    def test_met_save_is_refused(self):
        with self.assertRaises(fl.FeatureError):
            S.apply(load(MET_SAVE), {'noPawsClause': True})

    @unittest.skipUnless(os.path.exists(CAPTURE % (5, 5)), "dewrano's capture series is not on this machine")
    def test_the_capture_series(self):
        plans = {n: S._nopaws_plan(fl.Save(cap(n))) for n in range(2, 7)}
        self.assertEqual(plans[2], S.NP_EMPTY)                        # before: the shape the re-offer writes back
        for n in (3, 5):                                              # running: its records are there, on a running time
            self.assertEqual(plans[n], dict(S.NP_EMPTY, cooldown=True))
            self.assertNotIn(FAMILY, S._locked(fl.Save(cap(n))))
        for n in (4, 6):                                              # over, either way: they never end
            self.assertIn(FAMILY, S._locked(fl.Save(cap(n))))
        self.assertEqual(plans[4], dict(S.NP_EMPTY, cooldown=True, tags=[TAG], flowDone=[DONE_NODE], flowWait=True))         # rescued
        self.assertEqual(plans[6], dict(S.NP_EMPTY, cooldown=True, tags=[TAG], flowDone=[DONE_NODE, KILLED_NODE], flowWait=True))  # killed
        self.assertIn(RESCUED_TAG, S._tag_ids(fl.Save(cap(4))))
        self.assertNotIn(RESCUED_TAG, S._tag_ids(fl.Save(cap(6))))
        self.assertEqual(S._flow(fl.Save(cap(2)))[2][WAIT], [{'$0xe30a73b2': sid(WAIT), '$0xfd24cf9c': 1, '$0x7c27f103': 0}])
        self.assertEqual((np(cap(6))['state'], np(cap(6))['reason']), ('missed', 'early'))
        for n in (2, 3, 5):
            self.assertEqual((np(cap(n))['state'], np(cap(n))['canReoffer']), ('open', False), n)
        ev = np(cap(4))                                               # rescued: the two tags say so already (#373)
        self.assertEqual((ev['state'], ev['evidence'], ev['canReoffer']), ('done', ['flow', 'd263d73e'], False))


class TheWords(unittest.TestCase):
    REPO = pathlib.Path(__file__).resolve().parent.parent
    EN = ['Done in this save: Chase survived the encounter.',
          '“No Paws Clause” is the game’s own name for this encounter (text hash 4e808b50).',
          'Re-offering it puts back what the save held before you met Chase: it removes the encounter’s own lock and the three records that mark it as over, and restores the one that waits for it. Nothing else in the save changes: the news article and the furry account’s post stay.',
          'The encounter can come back at night on Miramar Drive in Crosstown. One player saved Chase this time and got the Furry DW-9. Nobody knows yet whether you get it a second time.',
          'magvlas found the lock and played the whole encounter again after making this change by hand (GitHub #862). Save Garage’s own switch hasn’t been tested on a console yet, so keep a copy of your save.',
          'If you used this switch in an older version and Chase didn’t come back, use it again: older versions left the lock in the save.',
          'The game hasn’t written yet that Chase is dead, so it’s too early to bring this one back.',
          'Re-offered already in this save: the records that mark the encounter as over are cleared.',
          'This save doesn’t show this event as missed, so it is left as it is.',
          'This part of the save doesn’t look the way Save Garage expects, so this event is left as it is.']

    def test_the_page_says_it_and_every_language_has_it(self):
        app = (self.REPO / 'ui' / 'app.js').read_text(encoding='utf-8')
        self.assertIn("exp ? 'experimental'", app)                  # the row's tag: Experimental, not tested on a PS5 yet
        self.assertIn("(b.dataset.kind === 'post' ? 'read' : true)", app)   # the pick the engine takes
        files = sorted((self.REPO / 'ui' / 'i18n').glob('*.json'))
        self.assertEqual(len(files), 17)
        for s in self.EN:
            self.assertIn(s, app)
            self.assertNotIn('—', s)
            for f in files:
                d = json.loads(f.read_text(encoding='utf-8'))
                self.assertTrue(d.get(s), (f.name, s))
                self.assertNotIn('—', d[s])
                if '4e808b50' in s:
                    self.assertIn('4e808b50', d[s])
                    self.assertIn('No Paws Clause', d[s])

    def test_readme(self):
        readme = (self.REPO / 'README.md').read_text(encoding='utf-8')
        self.assertIn("can re-offer it (experimental; a player made the same change by hand and played the encounter to the end)", readme)
        self.assertIn("1.52.0's re-offer clears that too, and since 1.70.0 the encounter's own cooldown as well", readme)
        self.assertNotIn('its re-offer is withdrawn', readme)


if __name__ == '__main__':
    unittest.main()
