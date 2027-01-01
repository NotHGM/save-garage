# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Season and colours (Save Garage feature module, the World tab, 1.70.0): the season the weather is picked from, which
also gives the light and the colours of the picture. Asked for in #695: the picture turns green and yellow from chapter
4 on, and stays that way in free roam after the story. Experimental.

WHERE IT LIVES (SimpleVariables 765fb4e3 / 7a47cb05, next to the clock)
  WeatherTypeSeason d0186cd3   the season, as the hash of its name (WINTER, SPRING, SUMMER, AUTUMN)
  WeatherTypeCycle  48981adb   the list of weathers the game goes through, as the hash of its name: the season's name with
                               cycle_early or cycle_late behind it (wintercycle_early ... autumncycle_late)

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

KEEPING IT AFTER THE STORY ({'season': ..., 'keep': True}, 1.71.0; icanflytothemoonifiwant on Discord, 1 January 2027)
  In a finished save the ScriptFlow step b1392fe7 stays open and sets the chapter 5 tag 98175b29, and autumn with it, on
  every load. He closed the step, took the tag out and the season he had picked stayed. 'keep' does the same with
  safehouse.py's own two writers, the ones that do it for Jason's house there. Only after the end of the story
  (season_story otherwise), and never with the story's own autumn. The way back is safehouse.py's 'undo', which opens the
  step again and puts the tag back. What else the closed step may mean is in safehouse.py (HONESTY): story content of a
  later game update may not start. Experimental: his own saves, tried briefly.

TESTED: on an Xbox Series X the game went back to autumn in a finished save where only the season was changed (#695).
On a PS5 a save in the middle of chapter 4 set to winter and to spring showed no change (axii169, #922).
'keep' (above) is for the first of the two.
"""
import json

import featurelib as fl
import heistprep
import safehouse
import socialposts as sp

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
TAG_CH5 = safehouse.TAGS_OUT[0]                     # 98175b29, the chapter 5 tag
UNUSED = ('winterEarly', 'autumnLate')             # in the game's table, but never set by the story
LABELS = {'ch1': 'Chapter 1, winter', 'ch2': 'Chapter 2, spring', 'ch3': 'Chapter 3, spring',
          'ch4': 'Chapter 4, summer', 'ch4late': 'Later in chapter 4, summer', 'ch5': 'Chapter 5 and after the story, autumn',
          'winterEarly': 'Early winter, not used by the story', 'autumnLate': 'Late autumn, not used by the story'}

KEPT = 'Keep this season after the story'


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


def _keep_state(b):
    """'offer' when this finished save still has the story step that puts autumn back (or its tag), 'kept' when both are
    gone, None when the story isn't finished or the lists can't be read."""
    try:
        if safehouse.house_state(b) not in ('burnt', 'standing'):
            return None
        return 'offer' if any(_story(fl.Save(b))) else 'kept'
    except (fl.money.SaveError, ValueError, KeyError, IndexError):
        return None


def _story(s):
    """(the chapter 5 step is open, its tag is in the save) of this parsed save."""
    return (safehouse._step5(s.text(sp.SEC_FLOW)) == 'active', TAG_CH5 in safehouse._tag_list(s.text(sp.SEC_TAGS))[2])


def _close_story(b):
    """KEEPING IT AFTER THE STORY. -> (new bytes, whether anything changed)."""
    if safehouse.house_state(b) not in ('burnt', 'standing'):
        raise fl.FeatureError('season_story')
    s = fl.Save(b)
    step, tag = _story(s)
    new = {}
    if step:
        new[sp.SEC_FLOW] = safehouse._step_text(s.text(sp.SEC_FLOW))
    if tag:
        new[sp.SEC_TAGS] = safehouse._tags_text(s.text(sp.SEC_TAGS), {'tagsOut': [TAG_CH5], 'tagsIn': []})
    if not new:
        return b, False
    out = safehouse._write(b, new)
    if any(_story(fl.Save(out))):
        raise fl.FeatureError('verify_failed')
    return out, True


def read(b):
    """The season of this save (GET /api/world's 'season'): 'now' is one of SEASONS, or None for a pair not seen yet."""
    try:
        f = _find(fl.Save(b).text(SEC))
    except (fl.money.SaveError, ValueError, KeyError, IndexError):
        return {'feature': FEATURE, 'now': None, 'seasons': [], 'problem': 'layout_changed', 'risk': 'experimental'}
    return {'feature': FEATURE, 'now': _id((f[K_SEASON][0], f[K_CYCLE][0])),
            'seasons': [{'id': k, 'label': LABELS[k]} for k in SEASONS], 'keep': _keep_state(b), 'risk': 'experimental'}


def apply(b, choice):
    """choice: one of SEASONS, or {'season': one of SEASONS but 'ch5', 'keep': True}. -> (new bytes, log). Refusals:
    bad_request, layout_changed, season_story (keep, before the end of the story), safehouse_layout, verify_failed."""
    if isinstance(choice, dict):
        if set(choice) != {'season', 'keep'} or choice['keep'] is not True or choice['season'] == 'ch5':
            raise fl.FeatureError('bad_request')
        out, log = apply(b, choice['season'])
        out, changed = _close_story(out)
        return out, log + ([{'what': 'world', 'label': KEPT, 'from': '', 'to': LABELS[choice['season']]}] if changed else [])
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
