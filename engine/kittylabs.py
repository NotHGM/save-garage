# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The 20 Kitty Litter labs: which ones this save has destroyed, and whether the game counted them (1.71.0; sicwan on
Discord, 30 Dec 2026: "I *think* i have all 20 but the final mission isn't triggering"). Read only.

A destroyed lab has a record of its content id in ScriptGameCompletion (section and keys: sidemissions.py). Which record
belongs to which place on the map comes from the game's own lab script: each lab's part of it has the content id and the
positions of that lab, and they lie within 10 m of one point of GTAVIMap each (ui/map/places.json, 'labs').

THE GAME'S OWN COUNT. The story flow counts the labs in the step e44b5bc1 (and in e7e99060): the first lab, La Perle 1,
opens the count and isn't in it. In 86 game-written saves with 2 to 13 labs recorded the count is always one less than
the records, and with all 20 recorded and the last step done the count is gone. The mission Spin on This is offered
from that count. So a save with more labs recorded than counted (labs marked as done by an editor, GitHub #832) can't get
the mission, however many labs it shows; nor can one with the mission itself recorded without that last step: 'behind'."""
import featurelib as fl
import sidemissions
import storyfixes

# content id: (name of its place, GTAVIMap's place id)
LABS = {
    0x0ff67528: ('La Perle 1', 'c074ts'), 0xc2343101: ('La Perle 2', 'ac37o0'),
    0x40253df7: ('Balsero 1', 'dy4col'), 0x8565561c: ('Balsero 2', 'g6168d'), 0x3ab5a176: ('Balsero 3', 'h034t9'),
    0xf71397dc: ('Crosstown 1', 'd45jlo'), 0xcd211559: ('Crosstown 2', 'ck6c7q'), 0x6fd436c1: ('Crosstown 3', 'fc5inf'),
    0xe6f825a6: ('Crosstown 4', 'f25wyg'), 0xc8ba9f48: ('Crosstown 5', 'd48p3n'),
    0x2e23d67a: ('Rockridge 1', 'de55an'), 0x9f66e473: ('Rockridge 2', 'ca6qir'), 0x091ae05f: ('Rockridge 3', 'fw4q1d'),
    0x097c1c6b: ('Rockridge 4', 'fm54ce'),
    0x480b310b: ('Salton 1', 'gg3xfb'), 0x03254783: ('Salton 2', 'g64bqc'),
    0x56b7e1ba: ('Decor District', 'cu5xwp'), 0x0fec2270: ('Little Cuba', 'fw1kje'), 0x7e622a74: ('Tequesta', 'gq3j4a'),
    0xe3a0dd4c: ('VCIA', 'cu93eo')}
LAST_STEP = 0x0ad0eaab              # recorded once the labs are all done, before Spin on This
MISSION = 0x11609837                # Spin on This
COUNT_STEP = 0xe44b5bc1


def _count(s):
    """The labs the story flow has counted: the step's activation count, 0 without the step."""
    cmds = storyfixes._lists(s.text(storyfixes.SEC))[2]
    n = [c[1] for c in cmds if c[0] == storyfixes._s32(COUNT_STEP)]
    if len(n) > 1:
        raise fl.FeatureError('layout_changed', 'lab count')
    return n[0] if n else 0


def read(b):
    """{'labs': [{'id', 'name', 'place', 'done'}], 'done', 'of', 'mission' (Spin on This recorded), 'counted' (the labs
    the game counts, None once they are all behind the player), 'behind'}, or {'problem'}."""
    try:
        s = fl.Save(b)
        recs = {sidemissions._id(e[sidemissions.K_ID]) for e in sidemissions._docs(s)[0]}
        done = [h for h in LABS if h in recs]
        finished = LAST_STEP in recs
        counted = None if finished else _count(s) + (1 if 0x0ff67528 in recs else 0)
    except fl.FeatureError as e:
        return {'problem': str(e)}
    except (KeyError, TypeError, ValueError):
        return {'problem': 'layout_changed'}
    return {'labs': [{'id': fl.hexid(h), 'name': n, 'place': p, 'done': h in recs} for h, (n, p) in LABS.items()],
            'done': len(done), 'of': len(LABS), 'mission': MISSION in recs, 'counted': counted,
            'behind': not finished and (MISSION in recs or len(done) > max(counted, 1))}
