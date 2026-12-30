# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Which places of the Teleport map this save has found already (1.71.0; PedroFMBranco, GitHub #950). Read only.

The save has one entry for each cocaine flamingo, meteorite, watch, magazine, piece of street art and WAiNK place
(collectibles2.py, the tables of section e4fcc5fa), under a number that says nothing about where it is. The game's own map
files have a point for each of them which carries that same number, and GTAVIMap has a place at that point:
foundspotsdata.py has the pairs, tools/gen_foundspots.py makes them and says how near they have to be.

CHECKS
  * The flamingos, street art, billboards, No Flusher tags and most magazines lie on their place to the centimetre.
  * The sculptures, landmarks and curiosities are the same pairs Chockfreak found one by one in the game (wainkmap.py).
  * Two story saves here, with 30 and 13 flamingos destroyed: in the order they were destroyed each is about 500 to 800 m
    from the one before it; in a random order it is over 6 km. PedroFMBranco found the same in his own save.
Places GTAVIMap has and the game's map files have no point for (most books and comics, the watches in safes) stay without
an entry: the map can't tell whether they were found."""
import collectibles2 as c2
import featurelib as fl
from foundspotsdata import SPOTS

def keys_of(place):
    """The entries of a place: one, or for a wreck one for each of Kenton's treasures there."""
    return (place,) if isinstance(place, int) else place


KEYS = {k for places in SPOTS.values() for place in places.values() for k in keys_of(place)}


def read(b):
    """{'keys': [the found ones, 8 hex digits each], 'cats': {category of the map: [found, how many can be told]}} or
    {'problem'}."""
    try:
        tabs = c2._tables(fl.Save(b).text(c2.SEC))
        found = {k & fl.M32 for t in 'UI' for k, at in tabs[t]['pos'].items() if k & fl.M32 in KEYS
                 and any(c2._entry(tabs, t, i)[1] in (c2.DONE, c2.RETURNED) for i in at)}
    except fl.FeatureError as e:
        return {'problem': str(e)}
    except (KeyError, TypeError, ValueError, IndexError):
        return {'problem': 'layout_changed'}
    return {'keys': sorted(fl.hexid(k) for k in found),
            'cats': {c: [sum(all(k in found for k in keys_of(p)) for p in set(places.values())), len(set(places.values()))]
                     for c, places in SPOTS.items()}}
