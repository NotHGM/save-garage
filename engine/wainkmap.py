# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""WAiNK locations and underwater discoveries on the in-game map (1.71.0, experimental; GitHub #906, #505, #635).

A scan is kept in two places: its entry in the 146-key scan family (collectibles2.SCAN146: (save time, 5)), which the
statistics count, and one bit of the map category a452f0bf (122 bits) in the Discovery section, which puts its marker on
the map. A bulk edit wrote only the first, so everything counted and most markers were missing.

EVIDENCE
  * Chockfreak (GitHub #505, Xbox) scanned the places one by one in the game and matched every scan to its bit: BITS.
    Sculptures, landmarks, curiosities and underwater discoveries have a bit; the billboards (015 to 018), the 1010
    murals (099 to 103) and the No Flusher tags (119 to 133) have none.
  * Checked against the saves here: in all 19 different saves whose scans were played one by one, the bits that are on are
    exactly the ones BITS gives for the scans done. No save has a bit BITS doesn't explain.
  * Data-Spirit (GitHub #906, Xbox Series X, 29 Dec 2026) turned the bits of 94 scanned places on: the markers came back
    with their icon and 3D model, the 33 underwater ones too, and stayed after saving in the game, a reload and a restart.
    The one place left off as a check was the only one missing.
  * When the last of the 122 is scanned, the game takes the record out and puts the category in the list of discovered
    ones (Data-Spirit saw it happen), the form every finished map category has (discovery.py) and 22 saves here have.
    So a save with all 122 done gets that form.
  Not tested on a PS5.

collectibles2.py calls show() after its own edit: for the 'waink_map' repair, and when it marks the whole scan family.
"""
import discovery
import featurelib as fl

MAP = 0xa452f0bf
TOTAL = 122
# {group: {scan number: (bit, the name the game shows, in English)}}; the pairs are Chockfreak's
PLACES = {
    'sculpture': {
        5: (66, 'Large Lure'), 20: (67, 'Neptune Rises'), 24: (68, 'Leonida Snow'),
        32: (69, 'Vice Museum of Art Sculpture'), 37: (70, 'Pixel Fountain'),
        39: (71, 'Grassrivers Visitor Center Statue'), 43: (72, 'Junkyard T-Rex'), 55: (73, 'Fatal Incursion Plaque'),
        58: (74, 'TriAngler Sculpture'), 59: (75, 'Monument of Leonida'), 60: (76, 'Chariot to Valhalla'),
        61: (77, 'Mother Rushwood'), 76: (78, 'Catalan Blvd Garden'), 77: (79, 'Colossus'), 81: (80, 'Flam Gummies'),
        97: (81, 'Blanco Memorial'), 106: (82, 'Princess Robot Bubblegum Statue'), 107: (83, 'Buckskin Swamp Totem'),
        110: (84, 'Thrillbilly Mascot'), 116: (85, 'The Grand Turkey of Capri'),
        136: (86, 'Monument of Leonidan Supremacy'), 137: (87, 'Gimme All Your Oil'), 139: (88, 'The Wonder Whale'),},
    'landmark': {
        1: (34, 'Gellhorn Fun Fair'), 3: (35, 'Hoffman Observatory'), 4: (36, 'Old Goliath'),
        6: (37, "Farmer Scrumpy's Apple Orchard"), 7: (38, 'Aqua Stadium'), 8: (39, 'Badger R&D Tower'),
        10: (40, 'Belpoint Lighthouse'), 12: (41, 'Unidentified Building'), 14: (42, 'Sahara Arena'),
        19: (43, 'Thicc Herbie'), 21: (44, 'Bobcat Key Experimental Home'), 23: (45, 'Grayson Assembly'),
        26: (46, 'Howe Dairy Farms Big Udder'), 30: (47, 'Dock Ring'), 34: (48, 'Bonanza Giant'), 38: (49, 'Sky Ride'),
        45: (50, "IAA's Friends of Freedom"), 54: (51, 'St. Lucia Lighthouse'),
        62: (52, 'Pelican Valley Observation Tower'), 74: (53, "Outlaw's Cabin"), 75: (54, 'Lawton Co. Paper Mill'),
        78: (55, 'Downtown Periscope'), 82: (56, 'Riquezas Keys Radome'), 83: (57, 'Kalaga Lookout'),
        105: (59, 'Grayson Cairns'), 111: (60, "Tucker's Citrus Farms Water Tower"), 117: (61, 'Fleeca Field'),
        135: (62, 'Vice City Sign'), 138: (63, 'Wild Hog Point Radar Base'), 140: (64, 'Courtland Park Stadium'),
        146: (65, 'Tallaloko Amphitheater'),},
    'curiosity': {
        2: (0, 'Hovercraft Crash'), 9: (1, 'Wreck of the Meerwunder'), 11: (2, 'Anti Sugar Residence'),
        13: (3, 'Derelict Spy Vessel'), 22: (4, 'Camp Moonflower'), 27: (5, 'Dead Sharks'), 28: (6, 'Fossilized Prints'),
        29: (7, 'Dino Golf'), 31: (8, 'Beach Party Site'), 33: (9, 'Fairy Lane'), 35: (10, 'Mermaid Display'),
        36: (11, 'Imperial Spanish Ruins'), 40: (12, 'Intriguing Substance'), 41: (13, 'Halloween House'),
        42: (14, 'Christmas House'), 44: (15, 'NoFlusher Homestead'), 53: (16, 'Deserted Home'),
        57: (17, 'Lovers Lookout'), 79: (18, 'Pet Cemetery'), 80: (19, 'Desert Island Piano'),
        84: (20, 'Promotional Sand Vehicles'), 85: (21, 'Belville Topiary'), 86: (22, 'Abismo Key Carcass'),
        87: (23, 'Wetman Bay Carcass'), 90: (24, 'Goose Key Carcass'), 93: (25, 'C0-B8 Engine'), 94: (26, 'C0-B8 Debris'),
        95: (27, 'C0-B8 Fairing'), 96: (58, 'Big Entrance'), 98: (28, 'Fingerpost'), 104: (29, 'Spaceship House'),
        108: (30, 'Vibrant Pond'), 112: (31, 'Unidentified Animal Pen (UAP)'),
        114: (32, 'Plunge Masters Deep Sea Chalet'), 118: (33, 'Selkie Hole'),},
}
# these take bits 89 to 121 in this order
UNDERWATER = (25, *range(46, 53), 56, *range(63, 74), 88, 89, 91, 92, 109, 113, 115, 134, *range(141, 146))
UNDERWATER_NAMES = {88: 'Bobcat Key Carcass', 89: 'Capri Sound Carcass', 91: 'Leonida Bay Carcass', 92: 'Aquatic Bones',
                    115: 'Underwater Hotel'}
BITS = {n: bit for g in PLACES.values() for n, (bit, _) in g.items()}
BITS.update({n: 89 + i for i, n in enumerate(UNDERWATER)})
# scan number: the name the game shows; most underwater discoveries have none here
NAMES = {**{n: nm for g in PLACES.values() for n, (_, nm) in g.items()}, **UNDERWATER_NAMES}


def _on(rec):
    return {i for i in range(TOTAL) if rec['words'][i // 32] >> (i % 32) & 1}


def state(b, scanned):
    """The map side of the scans of save b. scanned: the scan numbers found. -> {'state': 'complete' | 'grid' | 'none',
    'scanned': how many of the 122 are scanned, 'shown', 'missing': [scan numbers]}, or None without the section."""
    s = fl.Save(b)
    if not any(e[0] == discovery.SEC for e in s.ents):
        return None
    names, recs = discovery._state(s.text(discovery.SEC))
    have = sorted(n for n in scanned if n in BITS)
    if MAP in names:
        return {'state': 'complete', 'scanned': len(have), 'shown': TOTAL, 'missing': []}
    rec = recs.get(MAP)
    if rec is None:
        return {'state': 'none', 'scanned': len(have), 'shown': 0, 'missing': have}
    if rec['bits'] != TOTAL or len(rec['words']) != 4:
        raise fl.FeatureError('layout_changed')
    on = _on(rec)
    return {'state': 'grid', 'scanned': len(have), 'shown': len(on), 'missing': [n for n in have if BITS[n] not in on]}


def can_show(st):
    """Whether show() has something to write: places missing from the map, and a record to write them in (the game makes
    it at the first scan) unless all 122 are done, which needs none."""
    return bool(st and st['missing']) and (st['state'] == 'grid' or st['scanned'] == TOTAL)


def _turn_on(b, bits):
    """These bits of the record on, everything else as it was."""
    s = fl.Save(b)
    t = s.text(discovery.SEC)
    rec = discovery._state(t)[1][MAP]
    want = _on(rec) | bits
    words = [sum(1 << (i % 32) for i in want if i // 32 == w) for w in range(4)]
    span, cur = fl.typed_values(t, rec['bits_obj'])
    if len(cur) != 4:
        raise fl.FeatureError('layout_changed')
    s.set_text(discovery.SEC, t[:span[0]] + b','.join(b'"0x%08X"' % w for w in words) + t[span[1]:])
    out = s.build()
    if _on(discovery._state(fl.Save(out).text(discovery.SEC))[1][MAP]) != want:
        raise fl.FeatureError('verify_failed')
    return out


def show(b, scanned):
    """Every scanned place on the map -> (new bytes, log)."""
    st = state(b, scanned)
    if not can_show(st):
        return b, []
    if st['scanned'] == TOTAL:                    # all of them: the form the game ends the category in
        out, _ = discovery.complete_collectible(b, [MAP])
    else:
        out = _turn_on(b, {BITS[n] for n in st['missing']})
    return out, [{'what': 'waink_map', 'experimental': True, 'label': 'Scanned places on the map',
                  'from': st['shown'], 'to': TOTAL if st['scanned'] == TOTAL else st['shown'] + len(st['missing'])}]
