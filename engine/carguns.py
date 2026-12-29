# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Guns on a car the player owns (the Garage's "Guns on this car"; EXPERIMENTAL, NOT TESTED ON A CONSOLE BY SAVE GARAGE).
Data and word lists only: garage.py's "guns" edit writes them.

WHAT A MOUNTED GUN IS. One part word (tag 1) in the vehicle's record, like a bumper. In the game's vehicle data a part
names its slot, and a part that shoots also names a weapon set: which seats fire it and what the game's weapon wheel
calls it (Machine Gun, Rockets, Missiles). Read there (tools/check_carguns.py does it again): of the 21 parts in the
four weapon slots, 19 have a weapon set. The other two only look the part: the Ridgway's closed hatch (df4d406f) and the
Garda's deck gun (f412faf2), which the boat's own chassis fires. No other slot of a body holds one: the rest are on a
model's own chassis part (the tank's cannon, the fire engine's hose).
  seats   0 is the driver (the tank's cannon and the fire engine's hose are fired from it), 1 the one next to him
  A roof turret is never the driver's: the Rhino Tank's is seat 1's, the Ridgway's and the APC's seat 2's, the '92
  Patriot's and the Brigade's a gunner's seat (7 and 8) a normal car doesn't have. The Buzzard's side guns, rockets and
  missiles and the APC's launcher are the driver's.

WHAT IS OFFERED (GUNS): five roof turrets, the Buzzard's five side sets, the APC's launcher. Left out, because the part
is modelled around the vehicle it is from and would sit nowhere near a car: the Valkyrie's and the Sea Sparrow's (under
the road, or 4 m ahead of the car), the Garda's (5 m ahead of it). Left out as well: the Buzzard's and the Valkyrie's
door guns (only their gunners' seats fire them). All of them are known here, so one put on in the Car Editor Studio is
shown and can be taken off.

ONE GUN PER SLOT. A gun takes the place of the word its slot has. Two slots are offered, so a car can have a roof turret
and a set on its sides. The APC's launcher stands where a roof turret goes: no configuration of the game has both, so
neither has an edit.
A CAR WITH THE GAME'S OWN GUNS (OWN) keeps to its own in that slot: the '92 Patriot, the Ridgway, the Brigade, the Rhino
Tank and the APC. A Ridgway without its turret has the closed hatch, and a Rhino is never without its own.
WHO CAN'T: aircraft and boats (ScooterBrothers doesn't deliver an aircraft with a part of another vehicle), trains and
trailers.

What the record can't say: whether the game draws the part where one expects on a car without the mount, or lets a seat
fire it there. Players on a PS5 put the '92 Patriot's turret and the Buzzard's sets on cars, and called them.
"""

TURRET, SIDES = 'turret', 'sides'
# our name of a slot -> the game's (joaat('turret'); the other three have no known name)
SLOTS = {TURRET: 0xf77d2a3e, SIDES: 0x9a9019bc, 'wing': 0xae14c0c5, 'doors': 0xc057654a}
MG, ROCKETS, MISSILES = 'gun', 'rockets', 'missiles'
LAUNCHER = 0x7d49571e

# (part word, slot, model it is from, what it fires, seats that fire it), in the page's order
GUNS = (
    (0x2534d3db, TURRET, 0xd80f4a44, (MG,), (7,)),                       # patriot3
    (0x341de5d4, TURRET, 0x45990315, (MG,), (2,)),                       # ridgway
    (0x4dabe7f6, TURRET, 0x5a9ec131, (MG,), (8,)),                       # brigade
    (0x07b616d2, TURRET, 0x2189d250, (MG,), (2,)),                       # apc
    (0xc94ce5e2, TURRET, 0x2ea68690, (MG,), (1,)),                       # rhino
    (0x0f8dde1e, SIDES, 0x2f03547b, (MG,), (0, 1)),                      # buzzard
    (0xf988b214, SIDES, 0x2f03547b, (ROCKETS,), (0, 1)),
    (0xebcb1699, SIDES, 0x2f03547b, (MISSILES,), (0, 1)),
    (0xde2dfb5f, SIDES, 0x2f03547b, (MG, ROCKETS), (0, 1)),
    (0xd0675fd2, SIDES, 0x2f03547b, (MG, MISSILES), (0, 1)),
    (LAUNCHER, SIDES, 0x2189d250, (MG, MISSILES, ROCKETS), (0,)),        # apc
)
# the other parts of the four slots: shown on a car that has one, never offered
OTHERS = (
    (0x52122fc6, TURRET, 0x2f03547b, (MG,), (4,)),                       # buzzard, left door
    (0xcef41ea2, TURRET, 0x2f03547b, (MG,), (4,)),                       # buzzard, right door
    (0xf412faf2, TURRET, 0xf0e46aee, (), ()),                            # coastguard
    (0x42def39b, SIDES, 0xa09e15fd, (MG,), (0, 1)),                      # valkyrie, nose
    (0xae115261, SIDES, 0xd4ae63d9, (MG,), (3,)),                        # seasparrow, its floats with a door gun
    (0xf41b5611, 'wing', 0xa09e15fd, (MG, MISSILES), (0, 1)),            # valkyrie
    (0x9cb0e25f, 'wing', 0xd4ae63d9, (MG,), (0, 1)),                     # seasparrow
    (0x34cd5778, 'doors', 0xa09e15fd, (MG,), (4, 5)),                    # valkyrie
    (0xc2b52987, 'doors', 0xd4ae63d9, (MISSILES,), (0, 1)),              # seasparrow
)
HATCH = 0xdf4d406f                                                       # the Ridgway's closed hatch: no gun
WORDS = {x[0]: x for x in GUNS + OTHERS}
SLOT_OF = {w: x[1] for w, x in WORDS.items()}
SLOT_OF[HATCH] = TURRET
OFFERED = frozenset(x[0] for x in GUNS)
# the models with their own parts in a slot that is offered: {model: {slot: (their guns, the word without one, can go)}}
OWN = {
    0xd80f4a44: {TURRET: ((0x2534d3db,), None, True)},
    0x45990315: {TURRET: ((0x341de5d4,), HATCH, True)},
    0x5a9ec131: {TURRET: ((0x4dabe7f6,), None, True)},
    0x2189d250: {TURRET: ((0x07b616d2,), None, True), SIDES: ((LAUNCHER,), None, True)},
    0x2ea68690: {TURRET: ((0xc94ce5e2,), 0xc94ce5e2, False)},
}
# garagedata's classes and the game's own (the Buzzard's class is Military, the Garda's Emergency)
NO_CLASSES = frozenset({'Aircraft', 'Watercraft', 'Trains', 'Trailers', 'VC_PLANE', 'VC_HELICOPTER', 'VC_BOAT'})


class Refused(Exception):
    """An edit that can't be written; the argument is the refusal's code."""


def takes(m):
    """Whether a model (a garage.MODELS row, or None) can have a gun at all."""
    return bool(m and m['name']) and m['name'] != 'lazer' and not {m['class'], m['gameClass']} & NO_CLASSES


def offers(mh):
    """{slot: the gun words a car of model mh can get there}."""
    own = OWN.get(mh, {})
    out = {s: list(own[s][0]) if s in own else [x[0] for x in GUNS if x[1] == s] for s in (TURRET, SIDES)}
    if own.get(TURRET, (None, None, True))[2] is False:                  # the Rhino's turret never makes room for it
        out[SIDES] = [w for w in out[SIDES] if w != LAUNCHER]
    return out


def held(words):
    """{slot: its gun words in a record's word list, in order}; a slot without a gun is left out."""
    out = {}
    for w in words or ():
        if w in WORDS:
            out.setdefault(SLOT_OF[w], []).append(w)
    return out


def changed(mh, words, want):
    """A record's word list with the slots of `want` ({slot: gun word, or None for no gun}) as asked and every other
    word as it was. The gun goes where the slot's old word stood, else at the end. Refused('guns_not_offered'): a gun
    model mh can't get in that slot; Refused('guns_fixed'): a vehicle that is never without its own;
    Refused('guns_one_top'): the APC's launcher and a roof turret on one car."""
    out, can, top = list(words), offers(mh), False
    for slot, new in want.items():
        old = [w for w in out if SLOT_OF.get(w) == slot]
        if new is None:
            _guns, empty, can_go = OWN.get(mh, {}).get(slot, (None, None, True))
            if not can_go and old == [empty]:
                raise Refused('guns_fixed')
            new = empty if old else None
        elif new not in can.get(slot, ()) and new not in old:            # one on the car already can stay
            raise Refused('guns_not_offered')
        if old == ([] if new is None else [new]):
            continue
        at = out.index(old[0]) if old else len(out)
        out = [w for w in out if w not in old]
        if new is not None:
            out.insert(at, new)
            top = top or new == LAUNCHER or (slot == TURRET and new in WORDS)
    if top and LAUNCHER in out and TURRET in held(out):
        raise Refused('guns_one_top')
    return out
