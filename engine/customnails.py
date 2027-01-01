# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
# The idea, the categories and the proof on a PS5 are triniboy64's (Discord, "NPC Nails and Toes working on Lucia.",
# 23 and 25 Dec 2026), whose unofficial nail add-on for 1.69.1 this part of Custom hash is based on.
"""Nails other characters wear, for Lucia: Custom hash's parts 'fingernails' and 'toenails' (1.70.0, experimental).

WHY A HASH ALONE DIDN'T WORK. A nail is a kit of its own part, and Lucia's look records already hold one: the natural
toenail 70dae552 in every save read, and the salon's polish once she has had a manicure. Written as "a piece of the
outfit" the new one went beside the old one, and the game kept the old. triniboy64 put the new one in the old one's
place in the look records, and into the outfit worn with its drawing data: his long zebra nails (1060aa2d) and white
toenails (7364c788) then showed on his PS5, after loading the save a second time.

WHY HER FINGERNAILS DIDN'T SHOW FOR MOST (1.71.0). Lucia's look records hold a fingernail kit only after a manicure at the
salon. Without one there was no place to take, so 1.70.0 left the records alone, and the game showed her natural nails.
Proven on a PC (1 January 2027, four saves): the long zebra nails never showed without a manicure, with or without
Vicki's look, and showed on the first load, after a change of outfit and after a restart both with a manicure and with
the kit written into the records beside the toenail, as is done now. The toenails showed in all four.

WHICH KITS. The game's drawing data gives a kit's part (CATEGORIES) and its model (the first resource): MODELS are the
ones made for Lucia's body, by the names of the pieces NPCs wear (npcpiecedata). Another model is another body's, or one
no name tells, and is refused for these parts unless it is written anyway."""
import json
from functools import lru_cache

import charlooks as L
import items
import npcpiecedata as NP
import npcweardata

PARTS = ('fingernails', 'toenails')
CATEGORIES = {'b7f3eca1': 'fingernails', '2f8556cd': 'fingernails', 'c97c0c01': 'fingernails', 'c9469a2b': 'toenails'}
SALON = {'nail_polish': 'fingernails', 'toenail_polish': 'toenails'}
NATURAL_TOENAIL = '70dae552'                               # what every game-written look record of Lucia holds
# the models in the page's order; triniboy64's long nails are the last of the salon shapes
MODELS = ('fingernailsbeauty_fr1_002', 'fingernailsbeauty_fr1_001', 'fingernailsbeauty_fr1_000',
          'fingernailsnatural_fr1_001', 'fingernailsnatural_fr1_000', 'toenailsnatural_fr1_000')
SEEN = {'1060aa2d': 'Long, zebra', '301cb368': 'Long, white', '7364c788': 'White'}      # as he describes them


def _entry(kit):
    e = L.CUSTOM_CACHE.get(kit)
    try:
        return json.loads(e) if e is not None else {}
    except ValueError:
        return {}


@lru_cache(maxsize=None)
def part_of(kit):
    """'fingernails', 'toenails' or None: by the kit's drawing data, else as the salon sells it."""
    cat = str((_entry(kit).get('$0xb53667be') or {}).get('$data', ''))[2:].lower()
    if cat in CATEGORIES:
        return CATEGORIES[cat]
    try:
        return SALON.get((items.ITEMS.get(int(kit, 16)) or {}).get('k'))
    except ValueError:
        return None


def _model_id(kit):
    try:
        v = _entry(kit)['$0xebacf18c'][0]['$0xe7cb9e1b']['$0x41acf8eb']['$data']
        return v if int(v, 16) else None
    except (KeyError, IndexError, TypeError, ValueError):
        return None


@lru_cache(maxsize=1)
def _models():
    out = {}
    for k, d in NP.PIECES.items():
        if 'nails' in d[0] and part_of(k) and _model_id(k):
            out[_model_id(k)] = d[0]
    return out


def model_of(kit):
    """The name of the kit's nail model ('fingernailsbeauty_fr1_002'), or None where no named piece has it."""
    return _models().get(_model_id(kit)) if part_of(kit) else None


def for_lucia(kit):
    return model_of(kit) in MODELS


@lru_cache(maxsize=1)
def choices():
    """The nails the page lists by who wears them: [[kit, part, model, what it looks like or '', name or
    '']], the ones seen on a console first."""
    out = []
    for k, d in npcweardata.WEAR_PIECES.items():
        if d.get('who') != 'lucia' or not for_lucia(k):
            continue
        label = d['label']
        name = label[label.index('(worn by ') + 9:-1] if '(worn by ' in label else 'NPC'
        out.append([k, part_of(k), model_of(k), SEEN.get(k, ''), name])
    out.sort(key=lambda x: (PARTS.index(x[1]), MODELS.index(x[2]), not x[3], x[4] or '~', x[0]))
    return out
