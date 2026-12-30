# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The new Wardrobe's Police section (1.70.0): writes ui/wardrobe/police-list.js.

    python3 -I tools/gen_policewear.py [--check]

What is in it, all from data Save Garage already ships: every piece of the game's own Police and SWAT outfits
(outfitdata.py), what the game's police, SWAT, deputies, rangers and crooked cops wear (charlooks.PRESETS, only the
pieces npcoutfits.pieces() has drawing data for), and pieces that are police gear by their name (npcweardata.py). Some
officers' shirts are part of the officer in the game, not clothes of their own, so there is nothing to put on Lucia or
Jason: the section says so. The real ones, with each department's patch, are in EXTRA. Left out: rings, everyday watches and glasses that anybody wears, and what
Save Garage can't name.

SETS: whole uniforms, [id, who, name, [[piece, state], ...]].
PIECES: [piece, who, state, group, name, who wears it].

Also writes engine/policeweardata.py: the section's pieces npcweardata.py doesn't have but that have drawing data
(charlooks.CUSTOM_CACHE), so npcwear.py can put them on with it like the rest."""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'ui' / 'wardrobe' / 'police-list.js'
WEAR = ROOT / 'engine' / 'policeweardata.py'
sys.path.insert(0, str(ROOT / 'engine'))
BASE = '44e21c90'
LAW = re.compile(r'^(s_[mf]_x_\w\w_police\w*|s_[mf]_m_dirtycops_0\d|s_m_x_aa_lightarmoredswat_00|deputy_\w+|parole_officer|'
                 r's_[mf]_x_aa_parkranger_00|s_m_x_aa_wildernessranger_00)$')
GEAR = re.compile(r'polic|\bcop\b|swat|badge|campaign hat|duty belt', re.I)
WORN = re.compile(r'Police|Dirty Cops|SWAT|Ranger|Deputy|Parole|Tactical Light')     # the names a piece may say it is worn by
# the groups, in the page's order, by the piece's own words
GROUPS = (('hats', r'\bcap\b|\bhat\b|beanie|helmet'), ('masks', r'ski mask|gas mask|respirator|gaiter|goggles'), ('vests', r'armou?r|vest|loadout|arm pads|gilet'),
          ('belts', r'belt|badge|holster|pouch|earbuds|headphone|earpiece'), ('tops', r'shirt|\btop\b|jacket'), ('bottoms', r'pants|jeans|trousers'),
          ('boots', r'boots|shoes'), ('gloves', r'gloves'), ('glasses', r'shades|aviators|glasses'), ('watches', r'watch'))
ONLY_LAW = {'glasses', 'watches'}                 # these only when they are named after an officer
# words for pieces whose own name is a model's name
NAMES = {
    'c8d69f59': 'Police uniform hat', '72e81543': 'Police uniform hat', '03b49e0f': 'Police duty belt', 'ccffceef': 'Police duty belt',
    '1cd3b40f': 'Duty belt, black', '24844eac': 'Duty belt', 'cf058940': 'Police combat boots', '013863ac': 'Police combat boots',
    'e928138c': 'Police jeans, black', 'bc6fec64': 'Police jeans, black, torn', '6ae6ac93': 'Police jeans, blue', 'b66db61e': 'Police jeans, blue', '24323a74': 'Police duty shirt',
    'a1f3e038': 'Police shirt', '24fa27f3': 'Police body armor, white', '7714ce5e': 'Police aviators', 'bc3515b9': 'Police aviators',
    '01f714f7': 'Police hiking boots', '0ee1c578': 'SHERIFF vest, dark letters', 'dd1de611': 'Police T-shirt', '0ce3804e': 'Police T-shirt',
    'ac6b0b9b': 'Police cap', 'a7f9a1af': 'Police cap', '44977cef': 'Wide wrap shades', 'a90dd138': 'Wrap shades, black',
    'e91b96f1': 'Tactical gloves', 'e5783f10': 'Tactical boots', '4336720c': 'SWAT vest, black', '5599fb5b': 'SWAT vest, dark gray',
    'f6343f87': 'SWAT arm armor', '7824ca27': 'SWAT leg armor, charcoal', '4efa7dce': 'SWAT boots', 'fffc9516': 'SWAT pants',
    '3023c5cd': 'Police earpiece', '46c38801': 'Police earpiece', 'fb46e856': 'Earpiece', '7b3dc03d': 'Tactical gloves', '37afc76e': 'Campaign hat, black',
    '6a346878': 'Campaign hat, green', '5eeafd66': 'SWAT plate carrier, tan', '56d51673': 'Aviators', '50b58792': 'Aviators', 'c4132fdc': 'SHERIFF vest, dark letters, 2',
    'f7c1f31b': 'Long sleeve shirt', '98a2b988': 'SWAT arm pads', 'e5690c42': 'SWAT base shirt', '62aa5568': 'Tactical cargo pants', 'f4f941c2': 'Tactical boots, light',
    '098e4f2d': 'SWAT combat helmet', 'e05b6c78': 'Black ski mask', '44f79a15': 'Black ski mask', 'c59565e5': 'SWAT vest with pouches, brown', '320ce940': 'SWAT vest with pouches, olive', '6368ad3b': 'SWAT vest with pouches, stone',
    '20bd8eb6': 'SWAT full body armor, stone',
    '22887958': 'SWAT vest, plain black',
    '376eb31c': 'SWAT vest, green',
    'ab4aad24': 'SWAT vest, light camo',
    'fafc9dae': 'Police STF vest, olive',
    '63e05668': 'SWAT full body armor, black',
    '087faa9f': 'SWAT vest, black, 2',
    '9ec9cd82': 'SWAT full body armor, white',
    '888e416d': 'Police STF vest, black',
    'bbe6334e': 'SWAT leg armor, tan',
    'fa8efcb2': 'SWAT vest with pouches, black',
    '1422f2a4': 'Cap, brown',
    'd201c70c': 'Tactical gloves, brown',
    'e17ba561': 'Vice City Police belt badge'}
# parts of the Police outfit that are no clothes: skin, dirt and drawings on the body, with no shape of their own. They
# stay out of the uniform, so whoever wears it keeps their own skin and tattoos
BODY = ('41096158', 'b9cc5f2c', '5399c690', 'de846765', 'dfef7e78', '3223f0b7', '2a46224c')
HIDE = {'8580b9d6', 'c3705dc9', 'c3cfb786', '514a7c62', '18f10a2c', '08e06229', *BODY}    # a look setting, hair, a base top, unnamed, a sports watch
# more that officers, SWAT teams, sheriffs, soldiers and guards wear, whatever their own name or whoever wears them in the
# game: what each is, its colour, and the state the game puts it on in when that isn't the usual one
EXTRA = {
    'jason': {
        '6eb54563': ('Tactical helmet, olive', '79928467'), '7f0107e5': ('Tactical helmet, tan',), '585bd111': ('Uniform hat, black', '25fa2ab9'),
        'f4c41b9c': ('Uniform hat, white',), 'b9b4b358': ('Leonard Sheriff cap, olive',), '7c3470c1': ('Tactical cap, black',), '7660646d': ('SECURITY cap, black',),
        '404d9e19': ('Soldier cap', '1465a09b'),
        '457baaa0': ('Ski mask, black',), '3e36550b': ('Ski mask, gray',), '00331e29': ('Ski mask, navy',), '199a2846': ('Ski mask, olive',),
        '86a8f594': ('Ski mask, tan',), '6c919508': ('Ski mask, 3 holes, slate',), '702b32b0': ('Ski mask, 3 holes, sand',), '3cb73d53': ('Ski mask, model 2, black',),
        'c961c1de': ('Gas mask, black',), 'cdc9fafa': ('Gas mask, olive',), 'c37cf5d1': ('Full respirator, charcoal',), '1ad5fdea': ('Full respirator, black',),
        '5659a4cf': ('Half respirator, black',), 'b81a0d3e': ('Half respirator, olive',), 'bde1ecaa': ('Neck gaiter, slate',),
        'b83b6662': ('Safety goggles, black',), 'd6e2dc8e': ('Safety goggles, olive',),
        '82c4094b': ('Military vest, black',), '03fc7fc1': ('Military vest, olive',), '7be93d71': ('Military vest, tan',), '3cb0712c': ('Military vest, camo',),
        'ad72fb7e': ('Tactical gilet, black',),
        'c3b1f79f': ('Sheriff star badge, gold',), 'f922673b': ('Police badge on a neck chain',), '3a50b78d': ('Vice City Police belt badge',), '554f9cd0': ('Ocean Beach Police badge, for a T-shirt',), '1aca4373': ('Leg holster, black',), 'c19f12f7': ('Leg holster, gray',),
        '92a95c79': ('Military belt, black',), 'e116b50c': ('Military belt',), '54c397b0': ('Belt pouches', 'fa6fcbe5'),
        'c9aa6045': ('Duty shirt, black',), '9319f3ea': ('Duty shirt, gray green', '591b8574'), '975df912': ('T-shirt, black', 'cf0f312f'),
        'cf130210': ('Sheriff pants, green',), '914da121': ('Duty pants, navy',), '9dcf3364': ('Tactical pants, navy',), '20ae5c35': ('Tactical pants, green',),
        '13ec8c02': ('Tactical pants, dark brown',), '6b6e1203': ('Tactical pants, black',), '55006528': ('Tactical pants, charcoal',),
        '2341b9a8': ('Tactical pants, olive',), '9e2ff786': ('Tactical pants, khaki',), '984fa1ba': ('Tactical pants, brown',), 'a47d53fa': ('Tactical pants, stone',),
        'e636a054': ('Tactical pants, sand',), '1d320b58': ('Security guard cargo pants, navy',), '230f4b5f': ('Security guard cargo pants, brown',),
        'fcba3b82': ('Tactical boots, black',), '28179fec': ('Tactical boots, brown',), '4dffa674': ('Tactical boots, dark brown',), '75a0666c': ('Tactical boots, olive',),
        '32603a66': ('Tactical boots, green',), 'bd0b1d92': ('Tactical boots, sand',), '3afd148f': ('Tactical boots, light gray',), '27657c53': ('Tactical boots, tan',),
        'bca90f56': ('Tactical boots, gray',), 'c7b6bb9c': ('Combat boots, black',), '4ded9179': ('Combat boots, gray',), 'c3667410': ('Combat boots, olive',),
        'e652d22b': ('Combat boots, brown',),
        '89174c8c': ('Tactical gloves, moss',), '39b90033': ('Tactical gloves, olive',), 'e3305e00': ('Tactical gloves, desert',), '90b6ae31': ('Tactical gloves, gray',),
        'dad60a57': ('Tactical gloves, navy',), 'cb6f3efa': ('Short tactical gloves, tan',), 'c3731da1': ('Short tactical gloves, olive',),
        '2e31debb': ('Wrap shades, plain black',), '8d05cdc0': ('Square shades, black',),
        # officers' own clothes and gear, by what is written on them
        '33a3f100': ('Vice City Police cap',), 'cdf30e8a': ('Vice Beach Police cap',), '22a02f86': ('Vice-Dale Police cap',), '04e13c86': ('POLICE cap, navy',),
        'c602fea6': ('POLICE cap, blue',), '88f7099e': ('SHERIFF cap, charcoal',), 'd846f9e9': ('Leonard Sheriff cap, green',),
        '24c25467': ('Duty cap, black',), '79ceb105': ('Campaign hat, cream',), 'e63a40b3': ('Campaign hat, olive',), '85ff9757': ('Trooper hat, gold badge',), '1e3bce88': ('Trooper hat, silver badge',),
        'd92a5da6': ('Tactical helmet, dark olive', '9e0d4d5c'), 'd0308041': ('Tactical helmet, bright green', '87c420ca'), 'b9e8ec9c': ('Tactical helmet, charcoal',),
        '978051c5': ('Tactical helmet, stone',), '524db099': ('Tactical helmet, black',), 'faafa4ba': ('Tactical helmet, gray green', '673ddfc2'),
        'c3833a12': ('Tactical helmet, sand', '9e0d4d5c'), '9e38adc1': ('Tactical helmet, dark brown', '673ddfc2'), 'a808f2d6': ('Tactical helmet, brown',),
        '378c3772': ('Tactical helmet, green',), 'f481adc2': ('Pilot helmet, white',),
        '05253b9f': ('Vice City Police shirt, navy',), '994e63ef': ('Vice Beach Police shirt, navy',), '2c6c5b9e': ('Vice-Dale Police shirt, tan',), 'c1596508': ('Duty shirt, navy',),
        'b52c68de': ('Duty pants, navy, gold stripe', '4c78838e'), '831304ac': ('Duty pants, dark navy',), '262b4060': ('Duty pants, night blue',), '992c389b': ('Duty pants, blue',),
        '9db36d18': ('Duty pants, slate',), '65ae6a98': ('Duty pants, black',), '3c66ec61': ('Duty pants, gray',), 'b57e3c3d': ('Duty pants, olive',), 'a265163a': ('Duty pants, brown',),
        '5d908c8e': ('Duty pants, dark brown',), '95d42982': ('Duty pants, tan',), 'e0c45550': ('Duty pants, burgundy',),
        '95abba1e': ('POLICE vest, charcoal',), '0054d0a6': ('POLICE vest, black',), '66f675b8': ('POLICE vest, olive',), 'f3bc6047': ('POLICE vest, tan',), '441ead35': ('POLICE vest, brown',),
        'e5eb1363': ('SHERIFF vest, olive',), 'd543e190': ('SHERIFF vest, gray',), '36f93df2': ('Police STF vest',), 'f00672bb': ('BRAVO SECURITY vest', '3a6b3b19'),
        '7e14276e': ('SWAT vest, black',), '8b1e35e0': ('SWAT vest, desert camo',),
        'c361c738': ('SWAT full body armor, tan', 'e5b8a1a9'), '49abd2e8': ('SWAT full body armor, dark brown', 'e5b8a1a9'), 'e6dbb01b': ('SWAT full body armor, green', 'e5b8a1a9'),
        'b6190f0c': ('SWAT full body armor, gray', 'e5b8a1a9'), 'f15df5ea': ('SWAT full body armor, sand', 'e5b8a1a9'), '3754f40b': ('SWAT full body armor, tan camo', 'd74f04d6'),
        'e4e69d15': ('SWAT full body armor, dark camo', 'd74f04d6'), '2a434c52': ('Military vest, all black',), '858eaa22': ('Military vest, dark olive',), '6a2f99fe': ('Military vest, green camo',),
        'bd056885': ('Pouch vest, tan', '13627dc6'), '2557dbe0': ('Pouch vest, dark gray', '13627dc6'), 'd927cddd': ('Pouch vest, gray', '13627dc6'), '1d55fdcc': ('Pouch vest, brown', '13627dc6'),
        'f568868e': ('SWAT arm armor, black',), '22fc5f3d': ('SWAT arm armor, charcoal',), '0028929b': ('SWAT arm armor, olive',),
        '42f9dfd2': ('SWAT leg armor, black', 'e5b8a1a9'), '762c7338': ('SWAT leg armor, olive', 'e5b8a1a9'), '136880b0': ('SWAT leg armor, plain black',), 'e06ef212': ('SWAT leg armor, dark olive',),
        'c20b4f33': ('Vice City Police badge',), '18ab3bd3': ('Highway patrol trooper badge, for a T-shirt',),
        '9a7c4618': ('Sheriff star badge, pale gold',),
        # 1.71.0: the Bravo Security uniform, worn whole on the PC version (30 December 2026)
        'ce9d15af': ('Security guard cap',), '796e7d0e': ('Security guard shirt', '2b21d9eb'), '4c10e248': ('BRAVO SECURITY vest, black',),
        'c1bab0e5': ('Leg holster, brown',), 'b6040d4f': ('Leg holster, olive',), '06a85376': ('Leg pouch, olive belt',)},
    'lucia': {
        '8820ed70': ('Security guard cap, navy',), '6d9f056e': ('Security guard cap, black',),
        'f46ca6d9': ('Ski mask, gray',), '165f6e1d': ('Ski mask, olive',), 'fbda2fe9': ('Ski mask, teal',), 'd0f91787': ('Ski mask, model 2, black',),
        'f402de5f': ('Full respirator, black',), 'a6e45ac6': ('Night vision goggles',),
        'afd8aa88': ('Police body armor, black',), 'cba8f54a': ('Police body armor, olive',), 'aa9decef': ('Military vest, black',),
        '13939910': ('Leg holster, black',), '7e013faf': ('Leg holster, tan',), '702c3353': ('Military belt, charcoal',),
        '7563e648': ('Military belt, olive',), 'bad36614': ('Military belt, black',),
        'acc840bd': ('Duty shirt, gray', '2b21d9eb'), '748741a0': ('Duty shirt, white', 'e1fc3200'), '4a0dde66': ('Duty shirt, long sleeves',),
        '65601d69': ('Security guard polo shirt, navy', 'c312983a'), '2c462b1b': ('Security guard polo shirt, yellow', 'c312983a'),
        '6e1c6e9c': ('Duty pants, black, cropped',), 'fd0fe8a4': ('Uniform pants, black',), '41bf8869': ('Uniform pants, navy',), '38168864': ('Uniform pants, gray',),
        'ee6b82ca': ('Uniform pants, brown', '0ca9532a'), '86094201': ('Long sleeve shirt, black', 'f8a80346'), '5071bd4a': ('Tactical pants, olive',),
        '30184e05': ('Tactical boots, black', '1e2f0834'), '07ade72b': ('Tactical boots, brown', '1e2f0834'), '572496a3': ('Combat boots, black',),
        'b9871841': ('Combat boots, high heel',), 'f4bd71f1': ('Tactical shoes, navy',),
        'a10f972c': ('Tactical gloves, black',), '78a5aa26': ('Tactical gloves',),
        # officers' own clothes and gear, by what is written on them
        'd2d0c29b': ('SHERIFF cap, green',), '79d7b620': ('SHERIFF cap, bright green',), '3abcade3': ('Leonard Sheriff cap, gray green',), '1b0d5ef6': ('POLICE cap, navy',), 'd11617b2': ('Vice-Dale Police cap',),
        '0cb79a3f': ('Trooper hat, gold badge',), '1ad4265c': ('Trooper hat, silver badge',),
        'd91f5274': ('Vice City Police shirt, navy',), 'e35313bf': ('Vice Beach Police shirt, navy',), '280cc795': ('Vice Beach Police shirt, blue',), 'ebf7a50c': ('Port Gellhorn Police shirt, navy',),
        'c6af5a78': ('Hamlet Police shirt, navy',), 'c6ce2dd2': ('Key Lento Police shirt, blue', 'e1fc3200'), 'dfe76000': ('Ambrosia Police shirt, blue',), 'b314bd34': ('Watson Bay Police shirt, charcoal',),
        '711e6a92': ('Belville Police shirt, slate',), 'f0b9e9cb': ('Waning Sands Police shirt, slate',), 'c9b6ebfe': ('Capri Police shirt, white', '2b21d9eb'),
        '62f4395a': ('Vice-Dale Police shirt, tan',), 'dee73142': ('Vice-Dale airport police shirt, tan',), '34a2bf28': ('Highway patrol shirt, tan',),
        '4cbfd37e': ('Mariana County Sheriff shirt, green',), 'e011a943': ('Mariana County Sheriff shirt, long sleeves',), '4b4f24a9': ('Kelly County Sheriff shirt, green',),
        'e40df490': ('Leonard County Sheriff shirt, gray green',), '68610a2c': ('County sheriff shirt, light blue',), 'd50a0fb2': ('Fire rescue shirt, light blue', 'e1fc3200'),
        '3b217548': ('Security guard shirt, gray', '2b21d9eb'), '721e47e4': ('Port Vice City security shirt, white',),
        '7263d3f8': ('Duty shirt, navy', '2b21d9eb'), '6bd7c7d0': ('Duty shirt, black', 'e1fc3200'), 'f1f2d2eb': ('Duty shirt, dark gray', '2b21d9eb'), 'f78c7fd9': ('Duty shirt, steel gray',),
        '4b906c65': ('Duty shirt, brown', '2b21d9eb'), '0e648a7c': ('Duty shirt, clay', 'e1fc3200'), '3af44895': ('Duty shirt, sand', 'e1fc3200'), 'e3910499': ('Duty shirt, bright white', '2b21d9eb'),
        'f6c75b84': ('Duty shirt, khaki, long sleeves',), '0eec1833': ('Duty shirt, light khaki, long sleeves',), 'e4e55b1f': ('Duty shirt, bright blue, long sleeves',),
        '9e268724': ('POLICE vest, black',), '1fbdfc74': ('POLICE vest, olive',), '517118be': ('POLICE vest, navy',), '9b271dea': ('POLICE vest, charcoal, heavy',), 'c6c3585d': ('SHERIFF vest, black',),
        '0f4b5b7b': ('SHERIFF vest, olive',), 'ea59d65e': ('Police STF vest, heavy',), 'b0ba1d17': ('SWAT vest, green camo',), 'b9845101': ('Light vest, black',),
        '8996ba56': ('SECURITY vest, black',), '7bd81ed9': ('BRAVO SECURITY vest, black',),
        '68125c25': ('Vice City Police badge',), '35b4aff7': ('Watson Bay Police badge',), '6efb7834': ('Vice-Dale Police badge',), '42f8f0de': ('Corrections badge, gold',),
        'f65ec9e6': ('Security guard cap',), 'd8f10aa9': ('Duty pants',),
        '4d64dcd4': ('Police badge on a neck chain',), '6f3b6b69': ('Leg holster, olive',), '4eb6ce4d': ('Leg holster, brown',)}}
SETS = (('j-ca6379ea-ps5', 'Police, cap and vest'), ('j-fd375f91', 'Police, uniform hat'), ('j-b8a05664', 'SWAT'),
        ('l-police-ps5', 'Police, cap and vest'), ('l-fefd631d', 'Police, uniform hat'), ('j-a1205245', 'Soldier'), ('j-9c0b9d3b', 'Officer XXX'))
TEE = {'jason': ('975df912', 'cf0f312f'), 'lucia': ('86094201', 'f8a80346')}      # the T-shirt under each one's vest
# what an officer wears in the game, plus what is part of the officer there and so has to come from somewhere (a shirt, trousers)
NPC_SETS = (('jason', 's_m_x_aa_lightarmoredswat_00', 'SWAT, light gear', (TEE['jason'],)),
            ('jason', 'deputy_giordano', 'Deputy', (('9319f3ea', '591b8574'), ('37afc76e', BASE))),
            ('jason', 's_m_m_dirtycops_01', 'Plain clothes, vest with pouches', ()),
            ('jason', 's_m_m_dirtycops_00', 'Plain clothes, badge and vest', (TEE['jason'],)),
            ('lucia', 's_f_m_dirtycops_00', 'Plain clothes, vest and belt', (TEE['lucia'],)),
            ('lucia', 's_f_x_aa_parkranger_00', 'Park ranger', (('62aa5568', BASE), ('013863ac', BASE))))
# whole uniforms put together here, from the pieces above: [id, who, name, pieces]
MADE = (
    ('m-j-patrol', 'jason', 'Patrol officer', ('ac6b0b9b', 'c1596508', '831304ac', '03b49e0f', '4efa7dce', '7714ce5e', '3023c5cd')),
    ('m-j-vicecity', 'jason', 'Vice City police', ('33a3f100', '05253b9f', '831304ac', '03b49e0f', 'c20b4f33', '4efa7dce', '7714ce5e', '3023c5cd')),
    ('m-j-vicebeach', 'jason', 'Vice Beach police', ('cdf30e8a', '994e63ef', 'b52c68de', '03b49e0f', '4efa7dce', '7714ce5e', '3023c5cd')),
    ('m-j-vicedale', 'jason', 'Vice-Dale police', ('22a02f86', '2c6c5b9e', '5d908c8e', '03b49e0f', '4dffa674', '7714ce5e', '3023c5cd')),
    ('m-j-trooper', 'jason', 'State trooper', ('1e3bce88', 'c1596508', 'b52c68de', '03b49e0f', '4efa7dce', '7714ce5e')),
    ('m-j-sheriff', 'jason', 'Sheriff', ('37afc76e', '9319f3ea', 'cf130210', '03b49e0f', 'c3b1f79f', '4dffa674', '7714ce5e')),
    ('m-j-raid', 'jason', 'Police raid, POLICE vest', ('04e13c86', '0054d0a6', '975df912', '65ae6a98', '1aca4373', 'c7b6bb9c', '7b3dc03d', '3023c5cd')),
    ('m-j-sheriffraid', 'jason', 'Sheriff raid, SHERIFF vest', ('d846f9e9', 'e5eb1363', 'f7c1f31b', '20ae5c35', 'b6040d4f', '32603a66', '39b90033', '3023c5cd')),
    ('m-j-stf', 'jason', 'Police STF', ('524db099', '457baaa0', '36f93df2', 'f7c1f31b', '6b6e1203', '1aca4373', 'fcba3b82', '7b3dc03d')),
    ('m-j-heavy', 'jason', 'SWAT, heavy armor', ('378c3772', '199a2846', 'e6dbb01b', 'c3cfb786', '0028929b', '2341b9a8', '39b90033', '75a0666c')),
    ('m-j-swat-olive', 'jason', 'SWAT, olive', ('6eb54563', '199a2846', '03fc7fc1', 'f7c1f31b', '2341b9a8', '39b90033', '75a0666c', '1aca4373', '3023c5cd')),
    ('m-j-swat-tan', 'jason', 'SWAT, desert', ('7f0107e5', '86a8f594', '7be93d71', 'f7c1f31b', 'e636a054', 'cb6f3efa', 'bd0b1d92', '1aca4373', '3023c5cd')),
    ('m-j-swat-gas', 'jason', 'SWAT, gas mask', ('098e4f2d', 'c961c1de', '5599fb5b', 'f6343f87', '7824ca27', 'c3cfb786', 'fffc9516', '7b3dc03d', '4efa7dce')),
    ('m-j-bravo', 'jason', 'Bravo Security', ('ce9d15af', '796e7d0e', '4c10e248', '9f3f7545', '03b49e0f', '4efa7dce')),
    ('m-j-guard', 'jason', 'Security guard', ('7660646d', 'c1596508', '1d320b58', '03b49e0f', '4efa7dce', '3023c5cd')),
    ('m-l-patrol', 'lucia', 'Patrol officer', ('a7f9a1af', 'acc840bd', 'fd0fe8a4', 'ccffceef', '30184e05', 'bc3515b9', '46c38801')),
    ('m-l-vicecity', 'lucia', 'Vice City police', ('1b0d5ef6', 'd91f5274', '41bf8869', 'ccffceef', '68125c25', '30184e05', 'bc3515b9', '46c38801')),
    ('m-l-vicebeach', 'lucia', 'Vice Beach police', ('1b0d5ef6', '280cc795', '41bf8869', 'ccffceef', '30184e05', 'bc3515b9', '46c38801')),
    ('m-l-gellhorn', 'lucia', 'Port Gellhorn police', ('1b0d5ef6', 'ebf7a50c', '41bf8869', 'ccffceef', '30184e05', '46c38801')),
    ('m-l-vicedale', 'lucia', 'Vice-Dale police', ('d11617b2', '62f4395a', 'ee6b82ca', 'ccffceef', '6efb7834', '07ade72b', 'bc3515b9', '46c38801')),
    ('m-l-watson', 'lucia', 'Watson Bay police', ('a7f9a1af', 'b314bd34', 'fd0fe8a4', 'ccffceef', '35b4aff7', '30184e05', '46c38801')),
    ('m-l-trooper', 'lucia', 'State trooper', ('0cb79a3f', '34a2bf28', 'fd0fe8a4', 'ccffceef', '30184e05', 'bc3515b9')),
    ('m-l-sheriff', 'lucia', 'Sheriff', ('79d7b620', '4cbfd37e', 'fd0fe8a4', 'ccffceef', '30184e05', 'bc3515b9', '46c38801')),
    ('m-l-policeraid', 'lucia', 'Police raid, POLICE vest', ('1b0d5ef6', '9e268724', '86094201', 'fd0fe8a4', '13939910', '572496a3', 'a10f972c', '46c38801')),
    ('m-l-sheriffraid', 'lucia', 'Sheriff raid, SHERIFF vest', ('3abcade3', '0f4b5b7b', '86094201', '5071bd4a', '6f3b6b69', '07ade72b', 'a10f972c', '46c38801')),
    ('m-l-raid', 'lucia', 'Police raid, body armor', ('a7f9a1af', 'afd8aa88', '86094201', '62aa5568', '13939910', '572496a3', 'a10f972c', '46c38801')),
    ('m-l-swat-olive', 'lucia', 'SWAT, olive', ('165f6e1d', 'a6e45ac6', 'cba8f54a', '86094201', '5071bd4a', '7e013faf', '07ade72b', 'a10f972c', '46c38801')),
    ('m-l-swat-gas', 'lucia', 'SWAT, gas mask', ('f402de5f', 'aa9decef', '86094201', '62aa5568', '13939910', '572496a3', 'a10f972c', '46c38801')),
    ('m-l-bravo', 'lucia', 'Bravo Security', ('f65ec9e6', '3b217548', '7bd81ed9', 'd8f10aa9', 'ccffceef', 'e5783f10')),
    ('m-l-guard', 'lucia', 'Security guard', ('8820ed70', '65601d69', '62aa5568', '1cd3b40f', '30184e05', '46c38801')))
KIT_SETS = (('j-md-swat-tactical', 'SWAT, full gear'), ('l-md-swat-tactical', 'SWAT, full gear'))      # Save Garage's own (moddedlooks.py)
FIRST = ['Vice City police', 'Vice Beach police', 'Vice-Dale police', 'Port Gellhorn police', 'Watson Bay police', 'State trooper', 'Sheriff', 'Patrol officer',
         'Police, cap and vest', 'Police, uniform hat', 'Police raid, POLICE vest', 'Sheriff raid, SHERIFF vest', 'Police STF', 'SWAT', 'SWAT, full gear', 'SWAT, light gear', 'SWAT, olive', 'SWAT, desert', 'SWAT, gas mask',
         'SWAT, heavy armor', 'Police raid, body armor', 'Deputy', 'Park ranger']   # then the rest


def build():
    import charlooks as L
    import moddedlooks as M
    import npcoutfits as O
    import npcweardata as W
    import outfitdata as D
    got, sets = {}, []

    def add(who, h, state, worn, own=False):
        if h in HIDE:
            return
        g = got.setdefault((who, h), {'state': state or BASE, 'worn': [], 'own': False})
        g['own'] = g['own'] or own
        if worn and worn not in g['worn']:
            g['worn'].append(worn)
    own = {}                                  # {(who, piece): its states in the game's own outfits}: the editor keeps to these
    for o in D.OUTFITS:
        for k, s in o['kits']:
            own.setdefault((o['who'], k), []).append(s)

    def fit(who, k, s):
        seen = own.get((who, k))
        return max(sorted(set(seen)), key=seen.count) if seen and s not in seen else s
    by_id = {o['id']: o for o in D.OUTFITS}
    for oid, name in SETS:
        o = by_id[oid]
        sets.append((oid, o['who'], name, [(k, s) for k, s in o['kits'] if k not in ('8580b9d6', *BODY)]))
        for k, s in o['kits']:
            add(o['who'], k, s, '', True)
    wanted = {(w, i): (n, more) for w, i, n, more in NPC_SETS}
    by_id = {x['id']: x for x in M.LOOKS}
    for lid, name in KIT_SETS:
        o = by_id[lid]
        sets.append((lid, o['who'], name, [tuple(k) for k in o['kits']]))
        for k, s in o['kits']:
            add(o['who'], k, s, '', True)
    for (who, pid), p in L.PRESETS.items():
        if not LAW.match(pid):
            continue
        worn = O.pieces(who, [tuple(k) for k in p.get('outfit') or []])[0]
        worn = [(e['hash'], fit(who, e['hash'], e.get('state') or BASE)) for e in worn if e['hash'] != '514a7c62']
        if (who, pid) in wanted:
            sets.append(('n-' + pid, who, wanted[who, pid][0], [x for x in worn if x[0] not in HIDE] + list(wanted[who, pid][1])))
        for k, s in worn:
            add(who, k, s, p['name'])
    for h, v in W.WEAR_PIECES.items():
        if GEAR.search(v['label']) and 'Security' not in v['label'] and 'Driver' not in v['label']:
            add(v['who'], h, fit(v['who'], h, BASE), (re.search(r'\(worn by (.*)\)$', v['label']) or [0, ''])[1])
    for who, more in EXTRA.items():
        for h, (_, *state) in more.items():
            add(who, h, fit(who, h, state[0] if state else BASE), '')
    for sid, who, name, kits in MADE:
        sets.append((sid, who, name, [(h, got[who, h]['state'] if (who, h) in got else fit(who, h, BASE)) for h in kits]))
    rows = []
    for (who, h), g in got.items():
        label = (W.WEAR_PIECES.get(h) or {}).get('label') or ''
        name = (EXTRA[who].get(h) or [''])[0] or NAMES.get(h) or re.sub(r' \((?:worn by .*|costume.*)\)$', '', label)
        if not name or '_' in name:
            name = ''
        name = name.replace('Loadoutswat armor', 'SWAT vest with pouches').replace('Legswat armor', 'SWAT leg armor').replace('Casual cap', 'Police cap').replace('Beanie hat', 'Beanie')
        group = next((k for k, rx in GROUPS if re.search(rx, name, re.I)), '')
        first = (re.search(r'\(worn by (.*)\)$', label) or [0, ''])[1]
        if not name or not group or group in ONLY_LAW and not g['own'] and h not in EXTRA[who] and not re.search(r'Police|Parole|Ranger', first):
            continue
        worn = '' if g['own'] else first if WORN.search(first) else next((n for n in g['worn'] if WORN.search(n)), '')
        if name == 'Police cap' and not re.search('Police', worn) and not g['own']:
            name = 'Cap'
        rows.append((h, who, g['state'], group, name, re.sub(r' \([MF]\)(?= #|$)', '', worn)))
    order = [k for k, _ in GROUPS]
    rows.sort(key=lambda r: (r[1], order.index(r[3]), not got[r[1], r[0]]['own'], r[4], r[5], r[0]))
    q = lambda s: "'" + s.replace('\\', '\\\\').replace("'", "\\'") + "'"
    line = lambda r: '  [%s],' % ', '.join(map(q, r))
    sets.sort(key=lambda s: (s[1], FIRST.index(s[2]) if s[2] in FIRST else len(FIRST)))
    text = '''// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Police section's uniforms and pieces (1.70.0). Generated by tools/gen_policewear.py (its rules are there); do not
// edit. browse-other.js shows them. SETS: [id, who, name, [[piece, state], ...]]. PIECES: [piece, who, state, group,
// name, who wears it in the game].
export const SETS = Object.freeze([
%s
]);
export const PIECES = Object.freeze([
%s
]);
''' % ('\n'.join('  [%s, %s, %s, [%s]],' % (q(i), q(w), q(n), ', '.join("['%s', '%s']" % k for k in kits)) for i, w, n, kits in sets),
       '\n'.join(map(line, rows)))
    more = sorted((r[1], r[0], r[4]) for r in rows if r[0] not in W.WEAR_PIECES and r[0] in L.CUSTOM_CACHE and r[0] not in L.NPC_WEAR_CURATED)
    wear = '''# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Police, SWAT, sheriff and guard clothes npcwear.py offers on top of npcweardata.py (1.70.0). Made by
tools/gen_policewear.py; do not edit. {piece: {'who': whose body it is made for, 'label': its name}}."""
PIECES = {
%s
}
''' % '\n'.join("    '%s': {'who': '%s', 'label': %r}," % (h, w, n) for w, h, n in more)
    return text, rows, sets, wear


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    text, rows, sets, wear = build()
    if a.check:
        same = all(f.exists() and f.read_text(encoding='utf-8') == t for f, t in ((OUT, text), (WEAR, wear)))
        print('same' if same else 'differs')
        return 0 if same else 1
    OUT.write_text(text, encoding='utf-8')
    WEAR.write_text(wear, encoding='utf-8')
    print('%d uniforms, %d pieces' % (len(sets), len(rows)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
