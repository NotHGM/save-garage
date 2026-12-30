# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Season and colours (Save Garage feature module, the World tab, 1.70.0): the season the weather is picked from, which
also gives the light and the colours of the picture. Asked for in #695: the picture turns green and yellow from chapter
4 on, and stays that way in free roam after the story. Experimental.

WHERE IT LIVES (SimpleVariables 765fb4e3 / 7a47cb05, next to the clock)
  WeatherTypeSeason d0186cd3   the season, as the hash of its name (WINTER, SPRING, SUMMER, AUTUMN)
  WeatherTypeCycle  48981adb   the list of weathers the game goes through, as the hash of its name (names not known)

WHAT THE GAME DOES (182 distinct decrypted saves, chapter 1 to the finished story)
  In these saves the two values only appear in the first six pairs of SEASONS, and the pair follows the story: chapter 1 is winter,
  chapters 2 and 3 are spring with a list each, chapter 4 is summer with a second list from part of the way through, and
  chapter 5 and everything after it is autumn. The date in the game, the hour and the weather of the moment (their own
  fields) don't decide it.

  The game's own table of weather lists (data/weatherlists) holds two lists for each season. Six of the eight are the ones
  above. The other two, the first list of winter and the second of autumn, are in no save the game wrote and in no story
  script (UNUSED, 1.71.0). A player who tried them saw the picture's colour filter much weaker or gone.

WHAT IT WRITES ({'season': one of SEASONS})
  The two numbers, in place, as one of the table's eight pairs and never a mix of two. The clock, the date and the weather of
  the moment stay as they are, and so does every other byte of the section and every other section. Applying the same
  season again changes nothing.

TESTED: on an Xbox Series X the game went back to autumn in a finished save where only the season was changed (#695).
On a PS5 a save in the middle of chapter 4 set to winter and to spring showed no change (axii169, #922).
The story step b1392fe7, open in such a save (tag 98175b29), sets it; safehouse.py's restore of Jason's house closes that
step, so the season may stay with both. That pair is NOT TESTED.
"""
import json

import featurelib as fl
import heistprep

FEATURE = 'season'
SEC = 0x765fb4e3                                   # SimpleVariables
CODE = '$0x7a47cb05'
K_SEASON, K_CYCLE = '$0xd0186cd3', '$0x48981adb'
WINTER, SPRING, SUMMER, AUTUMN = 0x3eac282a, 0x6a4fdbc9, 0x91f6d955, 0x6c51f409
# id -> (season, list of weathers): every pair seen in a save the game wrote, in story order, then the two of UNUSED
SEASONS = {
    'ch1': (WINTER, 0xd74c17e3),
    'ch2': (SPRING, 0x011cfbc6),
    'ch3': (SPRING, 0x6f9d6d8a),
    'ch4': (SUMMER, 0x968b63d3),
    'ch4late': (SUMMER, 0xe402eeea),
    'ch5': (AUTUMN, 0xb0f34e0c),
    'winterEarly': (WINTER, 0xb0dcb669),
    'autumnLate': (AUTUMN, 0x2f8a57a0),
}
UNUSED = ('winterEarly', 'autumnLate')             # in the game's table, but never set by the story
LABELS = {'ch1': 'Chapter 1, winter', 'ch2': 'Chapter 2, spring', 'ch3': 'Chapter 3, spring',
          'ch4': 'Chapter 4, summer', 'ch4late': 'Later in chapter 4, summer', 'ch5': 'Chapter 5 and after the story, autumn',
          'winterEarly': 'Early winter, not used by the story', 'autumnLate': 'Late autumn, not used by the story'}


def _find(t):
    """{key: (value, (start, end))} of the two numbers. Raises FeatureError layout_changed when either isn't a whole
    number written the way the game writes one."""
    s, _ = fl.walk(t, CODE, fl.key(SEC))
    out = {}
    for k in (K_SEASON, K_CYCLE):
        a, e = fl.member(t, s, k)
        if not t[a:e].isdigit():
            raise fl.FeatureError('layout_changed')
        out[k] = (int(t[a:e]), (a, e))
    return out


def _id(pair):
    return next((k for k, v in SEASONS.items() if v == pair), None)


def read(b):
    """The season of this save (GET /api/world's 'season'): 'now' is one of SEASONS, or None for a pair not seen yet."""
    try:
        f = _find(fl.Save(b).text(SEC))
    except (fl.money.SaveError, ValueError, KeyError, IndexError):
        return {'feature': FEATURE, 'now': None, 'seasons': [], 'problem': 'layout_changed', 'risk': 'experimental'}
    return {'feature': FEATURE, 'now': _id((f[K_SEASON][0], f[K_CYCLE][0])),
            'seasons': [{'id': k, 'label': LABELS[k]} for k in SEASONS], 'risk': 'experimental'}


def apply(b, choice):
    """choice: one of SEASONS. -> (new bytes, log). Refusals: bad_request, layout_changed, verify_failed."""
    if not isinstance(choice, str) or choice not in SEASONS:
        raise fl.FeatureError('bad_request')
    s = fl.Save(b)
    before = s.text(SEC)
    f = _find(before)
    old = (f[K_SEASON][0], f[K_CYCLE][0])
    new = SEASONS[choice]
    if old == new:
        return b, []
    t = before
    for (vs, ve), v in sorted(((f[k][1], v) for k, v in zip((K_SEASON, K_CYCLE), new)), reverse=True):   # from the end
        t = t[:vs] + b'%d' % v + t[ve:]
    d0, d1 = json.loads(before), json.loads(t)      # read back: the two numbers and nothing else
    row = d0[CODE][fl.key(SEC)]
    row[K_SEASON], row[K_CYCLE] = new
    if d0 != d1:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    heistprep._others_unchanged(b, out, SEC, t)
    return out, [{'what': 'world', 'label': 'Season and colours', 'from': LABELS.get(_id(old), 'not known'), 'to': LABELS[choice]}]
