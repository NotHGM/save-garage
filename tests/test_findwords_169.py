"""Find a feature, by the words players used on Discord on 23 and 24 Dec 2026 when they couldn't find a place ("where is
advanced options in outfit editor to put in code", "how do i move a car to another garage", "How do I import this"). Eye
colour and Add a character (Kerosene) had no entry at all. A plural finds the singular, and a sentence that finds nothing
is tried again without its small words. The search runs under Node."""
import json
import re
import unittest
from pathlib import Path

import i18nlook
import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
WANT = {
    'ratman costume': 'Outfit editor', 'tow hook': 'Car Editor Studio', 'gooseneck hitch': 'Car Editor Studio', 'remove 3d models': 'Import 3D models', 'turn off 3d models': 'Import 3D models',   # kristienricedbscgcanada, .gov_, Discord, 31 Dec 2026
    'cant delete car': 'Change a car: plate, upgrades, remove or replace', 'apc turret': 'Guns on this car', 'where do i get the 3d models': 'Import 3D models',   # monkeypico, jokubes33, shootsawful3, Discord, 31 Dec 2026
    'microsoft account locked': 'Microsoft locked my account', 'xbox account blocked': 'Microsoft locked my account',   # mfyikes, Discord, 31 Dec 2026
    'demolition derby': 'Demolition derby', 'derby car': 'Demolition derby',   # n1tro_fof, Discord, 31 Dec 2026
    'swap locked cars': 'Change a car: plate, upgrades, remove or replace', 'venturas elegy': 'Edition & Special', 'crosstown garage': 'Edition & Special', 'gta+': 'Edition & Special',   # adzzy2k, oldirtymatthew, Discord, 31 Dec 2026
    'zero ammo': 'A gun has no ammo, even after you buy some', 'gun has no ammo': 'A gun has no ammo, even after you buy some', 'ammo stays at 0': 'A gun has no ammo, even after you buy some',   # apollodasungod, brenynn_19485, Discord, 31 Dec 2026; #800
    'jet destroyed': 'My jet or helicopter isn’t in ScooterBrothers', 'store lazer': 'My jet or helicopter isn’t in ScooterBrothers',   # johnnycox1, Discord, 31 Dec 2026
    'line at the neck': 'A skin tone code doesn’t show, or face and body have different skin', 'two tone': 'A skin tone code doesn’t show, or face and body have different skin',   # deadboy021, Davo1996 (#1014), 31 Dec 2026
    'pc save to ps5': 'Open a save on this computer', 'vodka save ps5': 'Open a save on this computer',   # dharmacode, Discord, 31 Dec 2026
    'old safehouses': 'Restore Jason’s house', 'leg holster': 'Open the Wardrobe',   # blurstxr, sebasneids, Discord, 31 Dec 2026
    'racing livery': 'Wraps, liveries and special paint', 'flames': 'Wraps, liveries and special paint', 'mystery paint': 'Wraps, liveries and special paint', 'stickers': 'Wraps, liveries and special paint',
    'highway patrol': 'Police & emergency', 'wildlife conservation': 'Police & emergency', 'police livery': 'Police & emergency',   # battlebald, emo_tion_less, Discord, 31 Dec 2026
    'turret not shooting': 'Guns on this car',   # toxikskull, Discord, 31 Dec 2026
    'missing vehicles': 'Vehicle compendium', 'compendium missing cars': 'Vehicle compendium',   # apollodasungod, Discord, 31 Dec 2026
    'ride height': 'Car Editor Studio', 'raise the car': 'Car Editor Studio',   # quicksil3ver, Discord, 31 Dec 2026
    'ice cream truck': 'Add a car', 'drift tune': 'Car Editor Studio',   # .sevy_, zenkitwerkin, Discord, 31 Dec 2026
    'carbon fibre': 'Full carbon', 'bob ru': 'Change a car: plate, upgrades, remove or replace',
    'police uniform': 'Police outfit', 'cop outfit': 'Police outfit', '3d wardrobe': 'Open the Wardrobe', 'tights': 'Open the Wardrobe',   # ironjd29400, Discord, 31 Dec 2026
    'braids': 'NPC hairstyles', 'long straight hair': 'NPC hairstyles',   # kakashka_spike
    'undo': 'Take your changes back',
    'butt': 'Body sliders', 'boobs': 'Body sliders', 'helmet': 'Clothes and outfits', 'grillz': 'Unlock all clothing for both', 'linux': 'Tequila saves on this PC',
    'license plate': 'Change a car: plate, upgrades, remove or replace',   # a whole word comes before a longer one ("button")
    'remove body hair': 'Body hair', 'chest hair': 'Body hair',   # bigemc30504, Discord, 31 Dec 2026
    'neck tattoo': 'Tattoos', 'tattoo hashes': 'Tattoos',   # wlsig., Discord, 31 Dec 2026
    'remove front plate': 'Take the front plate off a car', 'only rear plate': 'Take the front plate off a car',   # ant1226, z14nn_, .bashz and others, Discord
    'unlock underglow': 'Parts that are locked in the mod shop', 'spare vest': 'Spare vests',
    'bulletproof all cars': 'Make every vehicle bulletproof',
    'max all cars': 'Upgrade all parked cars',
    'chapter v wardrobe bug': 'Stuck story missions', 'wardrobe glitch': 'Stuck story missions',   # wlsig., Discord, 1 Jan 2027
    'kutte': 'Custom hash', 'final chapter vest': 'Custom hash',   # sundavall, Discord, 1 Jan 2027 'tune all cars': 'Upgrade all parked cars',
    'max upgrades': 'Upgrade all parked cars', 'hacked ps5': 'Jailbroken PS5 with Garlic SaveMgr', 'emblem color': 'Car Editor Studio', 'reset trim': 'Get a car’s normal parts back', 'remove facial hair': 'Can Jason be clean shaven?', 'ram plow': 'Merge cars', 'sprayed with tan': 'A look from NPC swap is sunburnt in the game', 'jet low fuel': 'Fix up every car', 'wardrobe no menu': 'The wardrobe in a story mission is empty or only shows Exit', 'armor refill': 'Spare vests',   # shadyboots, Discord; the game's own mod shop texts
    'body not changing': 'The body sliders changed nothing in the game',   # vladycho, hermesplayboy, cheramiapica, Discord
    'make jason bald': 'Make Jason bald', 'shaved head': 'Make Jason bald',   # drilleh_, boofmarcus, .mecir and others, Discord
    'eye color changes after a mission': 'Lucia’s or Jason’s own face comes back after a cutscene or mission',   # zennifr, GitHub #1043
    'own face comes back after a cutscene': 'Lucia’s or Jason’s own face comes back after a cutscene or mission', 'npc swap reverts': 'Lucia’s or Jason’s own face comes back after a cutscene or mission',   # sweet_yamzz91 and others, Discord, 31 Dec 2026
    'luxury watch stuck': 'Luxury watches are stuck below 34', 'remove watches from inventory': 'Luxury watches are stuck below 34',   # leakyvape and others, Discord, 31 Dec 2026
    'save file name': 'Where my saves and data folder are', 'police charger': 'Police & emergency', 'vice city pd': 'Police & emergency',   # helloguys09198, emo_tion_less, Discord, 31 Dec 2026
    'drag parachute': 'Drag parachute', 'drag chute': 'Drag parachute', 'car parachute': 'Drag parachute',   # holahlava, Discord, 31 Dec 2026
    'is it safe': 'Is Save Garage safe?', 'will i get banned': 'Is Save Garage safe?', 'does it steal my data': 'Is Save Garage safe?', 'virus': 'Is Save Garage safe?',   # the owner, 28 Dec 2026
    'stunt maps': 'Map builder', 'custom race with ai drivers': 'Map builder', 'make my own race track': 'Map builder',   # the owner, 28 Dec 2026
    'skin tone hash is not applying': 'A skin tone code doesn’t show, or face and body have different skin',   # lennover, Discord, 28 Dec 2026
    'body skin and face skin is different': 'A skin tone code doesn’t show, or face and body have different skin',   # xoti2
    'reset race challenge gold medals': 'Race challenge gold medals say Done, but I haven’t won them all',   # eylev, rkebk23, Discord, 28 Dec 2026
    'race gold bugged': 'My race challenges aren’t gold in the game',   # eylev, Discord, 28 Dec 2026
    'cant set gold again': 'My race challenges aren’t gold in the game','advanced editor': 'Outfit editor', 'where do i put the outfit code': 'Outfit editor', 'insert code': 'Outfit editor',
        'how do i move a car to another garage': 'Your garages', 'how to import npc': 'Add a character (Kerosene)',
        'add a character': 'Add a character (Kerosene)', 'eye color': 'Eye colour', 'safe maximum': 'Bank account',
        'insufficient funds': 'Bank account', 'hair codes': 'Custom hash', 'bigger wheels': 'Car Editor Studio',
        'white letters on my tires': 'White letters or patterns all over the tyres', 'big letters all over the tyres': 'White letters or patterns all over the tyres',   # low_life_josh20, Discord, 31 Dec 2026
        'rims bigger than 27': 'I want rims bigger than size 27', 'donk rims': 'I want rims bigger than size 27',   # user_wl2024, Discord, 31 Dec 2026
        'arch covers': 'Paint the wheel arches in the car’s colour', 'paint fenders same color': 'Paint the wheel arches in the car’s colour',   # 99rpdt47 and four others, Discord, 31 Dec 2026
        'rain bugged': 'Season and colours', 'muscular build': 'Body sliders', 'nudist': 'Outfit editor', 'multiple outfits': 'Saved outfits',   # Discord, 31 Dec 2026
        'new pc': 'Export this save', 'transfer to my pc': 'Export this save', 'two computers': 'Export this save',   # 11223344588065, Discord, 31 Dec 2026
        'gang robberies': 'Gang operations', 'gang hideouts on the map': 'Gang operations', 'show all gangs': 'Gang operations',   # gab0ss_, Discord, 31 Dec 2026
        'reset gang operations': 'Fill gang hideouts again', 'rob the gang hideout again': 'Fill gang hideouts again', 'key valuables back': 'Fill gang hideouts again',   # geek_x, Discord, 31 Dec 2026
        'modded outfit wont save': 'The game won’t save my outfit: not all clothes are owned', 'more garage slots': 'Garages and properties', 'garage full': 'Garages and properties',   # 415z.nick, apollodasungod, 31 Dec 2026
        'purple coquette': 'Game configuration looks', 'coquette d10': 'Game configuration looks',   # psykokwak1313, Discord, 31 Dec 2026
        'trunk': 'Trunks', 'stash bag': 'Trunks', 'bigger trunk': 'Trunks', 'how much is loot worth': 'What the loot is worth',   # 1.71.0: the Trunks tab had no entry
        'sell animals to bret': 'Hunted animals for Bret', 'target deck': 'Hunted animals for Bret', 'hunting': 'Hunted animals for Bret',   # GitHub #1007
        'police car fuel': 'My police car can’t be filled up at a gas station', 'cant refill police car': 'My police car can’t be filled up at a gas station',   # ghostxpilot, Discord, 31 Dec 2026
        'invisible legs': 'Legs are invisible with high boots', 'legs disappear with boots': 'Legs are invisible with high boots',   # sippin0nduty, Discord, 30 Dec 2026
        'monster truck wheels': 'Car Editor Studio', 'huge tires': 'Car Editor Studio', 'put monster truck tyres on a car': 'Car Editor Studio',   # noskiii0400, nmhusker
       
        'chains': 'Clothing & style', 'eyelashes': 'Barber', 'unlock whole map': 'Map', 'car code': 'Import a shared car',
        # 1.70.0 (Discord, 26 Dec 2026, dimmeys three times in one hour)
        'npc hairstyles': 'NPC hairstyles', 'where do i find npc hair': 'NPC hairstyles', 'how do i put npc hairstyles on': 'NPC hairstyles',
        'npc tattoos': 'NPC tattoos', 'where do i add npc tattoos': 'NPC tattoos', 'tattoos': 'Tattoos',
        'wider rear axle': 'Car Editor Studio', 'how to make the rear axle wider': 'Car Editor Studio', 'wheel spacing': 'Car Editor Studio',
        # 1.70.0 (Discord, 28 Dec 2026): these found nothing, or only something else
        'max health': 'Lucia', 'maxed stats': 'Jason', 'turret truck': 'Edition & Special', 'liveries': 'Car Editor Studio',
        'fitment': 'Car Editor Studio', 'drift': 'Car Editor Studio', 'where to input outfit code': 'Outfit editor',
        'slider not working': 'The body sliders changed nothing in the game', 'thigh high boots': 'Clothing & style',
        'how do i remove custom hashes': 'How do I take a custom hash off again?', 'remove a tattoo code': 'How do I take a custom hash off again?',
        # the wardrobe of Bird in the Hand (about ten players): the tool was there, but none of these words found it
        'wardrobe won’t load': 'Stuck story missions', "wardrobe won't load": 'Stuck story missions', 'chapter 5 wardrobe': 'Stuck story missions',
        'get changed at the wardrobe': 'Stuck story missions', 'wardrobe empty': 'Stuck story missions',
        # shadowdreams_, Discord, 30 Dec 2026, and GitHub #358
        'raymond too dark': 'A look from NPC swap is sunburnt in the game', 'skin too dark': 'A look from NPC swap is sunburnt in the game',   # yvngxsid
        'makeup washes off': 'My make-up washes off in the game', 'keep makeup on': 'My make-up washes off in the game',   # ung0dly, xx909xx
        '3d viewer not working': 'The 3D view stays empty or doesn’t work', '3d models imported': 'The 3D view stays empty or doesn’t work',   # big_warbz
        'back button': 'Take your changes back', 'undo last change': 'Take your changes back',   # 8_t_2
        'buy one of the outfits': 'A shop has nothing left to buy in a mission', 'nola outfit': 'A shop has nothing left to buy in a mission'}


def between(a, b):
    i = JS.index(a)
    return JS[i:JS.index(b, i + len(a))]


def search(queries):
    src = 'const T = x => x, HELP = [];\n' + between("  const W_EDIT = 'Edit', W_WD", '  let findDlg = null')
    src += '\nconsole.log(JSON.stringify(JSON.parse(process.argv[1]).map(q => findResults(q).map(e => e.t))))'
    out = nodescript.run(['node', '-e', src, json.dumps(queries)], capture_output=True, text=True, check=True).stdout
    return dict(zip(queries, json.loads(out)))


class PlayersWords(unittest.TestCase):
    def test_each_finds_its_place(self):
        got = search(list(WANT))
        for q, title in WANT.items():
            self.assertIn(title, got[q][:3], q)

    def test_help_answers_by_the_players_words(self):
        """tre03744 and wofuldevon1832366 on Discord, 31 Dec 2026: "it made me start over", "I lost all my saves": nothing was found."""
        want = {'lost all my saves': 'saves-gone', 'lost my progress': 'saves-gone', 'my game started over': 'saves-gone', 'saves deleted': 'saves-gone',
                'started a new game': 'saves-gone', 'cant find my account': 'other-account', 'waiting for garlicsaves limit': 'limited',
                # slimyitc and others on Discord, 31 Dec 2026: only 3 of about 50 answers had any search words
                'autosave': 'which-save', 'auto save': 'which-save', 'manual save': 'which-save', 'stuck encrypting': 'power', 'refund': 'vip-priority',
                'virus': 'safe-download'}
        help_ = [['x', 'Help', 'x', 0, [[i, i, ''] for i in sorted(set(want.values()))]]]
        src = 'const T = x => x, HELP = ' + json.dumps(help_) + ';\n' + between("  const W_EDIT = 'Edit', W_WD", '  let findDlg = null').replace('stripTags(q)', 'q')
        out = nodescript.run(['node', '-e', src + '\nconsole.log(JSON.stringify(JSON.parse(process.argv[1]).map(q => findResults(q).map(e => e.t))))', json.dumps(list(want))],
                             capture_output=True, text=True, check=True).stdout
        for (q, i), got in zip(want.items(), json.loads(out)):
            self.assertIn(i, got[:2], q)
            self.assertIn(f"['{i}', ", JS)

    def test_the_wardrobe_opens_from_the_search(self):
        go = between("    if (go.nw) {", "\n")
        self.assertIn("NW3.want = Date.now()", go)                 # the outfits may not be read yet: it opens with the drawing that has them
        self.assertIn("NW3.src = go.nw === 'police' ? 'police' : ''", go)
        self.assertIn("NW3.want > Date.now()", between('  function nw3Mount() {', '    if (!NW3.open) return;'))
        self.assertIn('data-wdx-side-src=', (ROOT / 'ui' / 'wardrobe' / 'index.js').read_text('utf-8'))

    def test_words_that_mean_nothing_still_find_nothing(self):
        got = search(['zzqx', 'how do i zzqx', 'where is the'])
        self.assertEqual((got['zzqx'], got['how do i zzqx']), ([], []))

    def test_fix_a_problem_lists_the_stuck_wardrobe(self):
        fixes = between('  const FIXES = [', '  const fold = ')
        row = next(l for l in fixes.splitlines() if 'The wardrobe in a story mission is empty' in l)
        self.assertIn("{tab: 'completion', open: 'compStoryBlock', find: 'Stuck story missions'}", row)
        self.assertIn("cp3Fold('compStoryBlock'", JS)
        # saige.systems on Discord: "I can't even save" (inside the mission), so the tool says which save to fix
        self.assertIn('open the last save you made before the mission here and fix that one.', between('  function storyBlockFix(s) {', '  const sbNotListed = '))

    def test_every_problem_is_translated(self):
        """Its title and its answer, as the page looks them up: the whole text, else each sentence (ui/i18n.js)."""
        rows = re.findall(r"^    \['([^']*)', '([^']*)',", between('  const FIXES = [', '  const fold = '), re.M)
        self.assertGreater(len(rows), 40)
        for f in sorted((ROOT / 'ui' / 'i18n').glob('*.json')):
            d = json.loads(f.read_text('utf-8'))
            self.assertEqual((f.stem, [x for r in rows for x in r if not i18nlook.look(d, x)]), (f.stem, []))

    def test_the_barber_says_where_npc_hairstyles_are(self):
        i = JS.index('Want a hairstyle an NPC wears?')
        self.assertIn('data-act="nh-open"', JS[i:i + 220])
        self.assertIn("{tab: 'wardrobe', wd: 'barber', nh: true, find: 'NPC hairstyles'}", JS)

    def test_the_tattoos_list_says_where_npc_tattoos_go(self):
        i = JS.index('Want a tattoo an NPC wears?')
        self.assertIn('data-act="ns-open"', JS[i:i + 220])
        self.assertIn('ttLookNote(s.file, who) + allBar + npcTt', JS)

    def test_the_new_entries_open_what_is_on_the_page(self):
        self.assertIn('data-keep="nsAddcFold"', JS)
        self.assertIn("{tab: 'npcswap', open: 'nsAddcFold', find: 'Add a character (Kerosene)'}", JS)
        self.assertIn("${esc('Eye colour')}</h3>", JS)
        self.assertIn('<div class="wd-eyes" data-exp-ask>${wdEyesStage(s, who)}</div>', JS)


if __name__ == '__main__':
    unittest.main()
