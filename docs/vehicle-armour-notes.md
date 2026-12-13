# Bulletproof cars: what the save holds

Notes behind the Garage's Bulletproof switches (`engine/garage.py` BULLETPROOF, issue #370). Sources: the vehicle
records in Save Garage's own tables (`engine/garagedata.py`, `standoutdata.py`), the game part names (joaat of each
name, checked in `tests/test_bulletproof_160.py`), and console tests by RH-J3 on an Xbox Series X (story mode, game
update of 12 Dec 2026).

How each finding is known:

- **Xbox:** seen in the game on an Xbox Series X after loading an edited save.
- **Data:** read from Save Garage's own tables, checked by a test where it says so.
- **Guess:** fits what was seen, not shown.

## The parts

Armour is three kinds of part word in a car's record, each in grades. None of them is a shop slot: they sit in the
record's word list like a part of another car, so they go on and off through the same part swap (`mmSwaps`).

| Kind | Word | Game name | Evidence |
| --- | --- | --- | --- |
| Windows | `b8f23806` | cmn_windows_statmod_bulletproof_01 | **Xbox:** the glass stops bullets. A window let down can't be put up again, as on the game's own bulletproof cars. |
| Tires | `814a5969` | cmn_tyre_armour_statmod_bulletproof_01 | **Xbox:** run-flats. Shot tires go flat, the car keeps rolling; spike strips still deflate them. |
| Tires | `701436fd` | cmn_tyre_armour_statmod_bulletproof_02 | **Xbox:** the same as _01, on a car without _01. |
| Body | `cdfb47ab` | cmn_body_armour_statmod_bulletproof_01 | Not tested. |
| Body | `db37e224` | cmn_body_armour_statmod_bulletproof_02 | Not tested. |
| Body | `f9951ee2` | cmn_body_armour_statmod_bulletproof_03 | **Xbox:** the body stops bullets. Explosions still wreck the car. |
| Body | `06f8b9a9` | cmn_body_armour_statmod_bulletproof_04 | **Xbox:** alone, it did not stop bullets; doors and hood still came off in a flip. |

- **Xbox:** with windows and tires on, Andrew Node's Thrax showed Strength 5.3 in the game, 3.0 before. A save holds
  the parts, never that number (see `engine/vehstats.py`), so the page shows no Strength figure for armour.
- **Data:** `tyre_armour` and `body_armour` are slot names the game uses (c496b855, 76694229); the save has no row for
  them, only the word.

## The game's own armoured builds

**Data** (`tests/test_bulletproof_160.py`, Factory): 10 builds in Save Garage's tables come with armour. None of them
has two grades of one kind, and the engine refuses a swap that would leave two (`_armour_check`, `mod_slot_locked`).
The page only adds: a switch puts the tested grade on a car that has none of that kind, and armour a car already has
(the game's own or an earlier edit) is left as it is, never taken off or swapped.

| Build | Class | Windows | Tires | Body |
| --- | --- | --- | --- | --- |
| Landstalker XL (record) | SUV | 1 | 1 | 1 |
| Windsor Drop (record) | Coupe | 1 | 1 | 1 |
| '92 Patriot (record) | Military | 1 | 1 | 4 |
| Bourbon Windsor (standout) | Coupe | 1 | 1 | 1 |
| Emancipator Stallion (standout) | Muscle | 1 | 1 | 2 |
| Beast Chino (standout) | Muscle | | 1 | 4 |
| Tsunami Zorrusso (standout) | Supercar | | 1 | |
| Devil's Rope Gauntlet (standout) | Muscle | 1 | | |
| Monster Futo (standout) | Coupe | | | 2 |
| Smuggler Caracara (standout) | Pickup | | | 1 |

- **Data:** tire _02 and body _03, which the switches put on, are in none of these builds. They are the game's own
  parts (by name), shown working on an Xbox, not copied from a build.
- **Data:** every armoured build is a road vehicle, so armour is offered only on road classes (`ARMOUR_CLASSES`: no
  bikes, boats, aircraft, trailers or trains). A swap that puts armour on another class is refused.
- **Xbox (Devil's Rope Gauntlet, added by Save Garage):** the standout's windows stop bullets, so armour in a record
  works once the record is written.

## Not known yet

- Body _02 on its own (the Emancipator Stallion carries it). Body _01 is tested: on an untouched Windsor Drop (factory
  windows _01, tires _01, body _01) on an Xbox Series X, bullets went through the body; glass and tires held.
- PS5: no armour test yet. A PS5 save copied to an Xbox loads unchanged (issue #385), but that says nothing about
  how the PS5 game treats the parts.
- More cars: a 25-car test (5 each of supercar, SUV or pickup, sedan, muscle car and van) and the three factory cars
  above as controls is under way; this table gets a row per car when it is done.

## Thanks

KillerBoy001 opened #370. LeeXDA21 checked glass and run-flats on a PS5 Mammoth Patriot and all three parts together
on a Furia. The Xbox tests above are RH-J3's.
