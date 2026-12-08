# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Other characters' costume pieces the Outfit editor offers Lucia and Jason to try on (1.54.0, experimental, not tested
on a PS5). Data only, written by hand; nothing here reads or writes a save.

WHAT THESE ARE
  Garments whose model is made for Jason's body (mr1) or Lucia's (fr1), that only other characters wear in the game: the
  mascot costume's other colours and heads, animal masks, a mermaid tail, the firefighter's turnout gear, a maid's dress
  and more. None is in the game's item database (gamewardrobeitems.GAME_ITEMS) or in a player's wardrobe, so none is a
  catalogue item: nothing ever adds one to a wardrobe, and the bulk adds never see them. They are display data for the
  Outfit editor's picker, exactly like the Costume Bondage suit c98f25b5 of 1.53.1 (items.TRY_ON): an outfit holding one
  is written only through the outfit's "Allow pieces the game hasn't given" (outfiteditor.py, allowUnwritten), and on
  the other character it is refused as not_compatible (the model is made for one body).

WHERE THE FACTS COME FROM
  * Item ids, colour words and colours (the first colour of the kit's garment preset): GTA VI Explorer (six.mics.dev),
    whose clothes data lists every kit of a garment model and whether it is in Jason's or Lucia's own wardrobe; every
    piece here is listed for other characters only. Who wears a piece: the same site's "worn by" data.
  * Internal names: where 'internal' is set, joaat(internal) is the item id (garment_<model>_<set>_<colour>, the
    pattern of the mascot costume's own pieces, e.g. garment_costumeanimal_mr1_004_003_006 = 6df7e091); the names were
    tried against the ids of the same model only. The drawables are in NotHGM/gta6-hash-database and the game's files.
  * What a piece is: the site's renders of the model (a few models have no texture there, so the colour is left out
    where the data gives none).
  The game drops ids from other characters' wardrobes, so a piece may not stay on. A mascot costume's head came off even
  from a car trunk (Discord, 6 Dec 2026): the mascot heads get no trunk tip ('trunk' False); the other masks get the
  tip any mask gets (outfits.trunk_piece).

PIECES: one per item: id, who, cat (the picker's category: full, tops, bottoms, shoes, hats, glasses, under, other),
  name (the readable name, English like every garment name), model (<type>_<body>_<number>), drawable (the game's 3D
  file), internal (joaat-checked internal name or None), colour (a colour word or None) and rgb ('#rrggbb' or None),
  fam (the garment family key, '<L|J>:<model>' unless given), worn (characters wearing it in the game), trunk (whether
  Saved Outfits takes it off, as any mask), state (the StateName an outfit wears it in: BASE, or LACED for the novelty
  shoes, as the game's Mascot outfit wears them), what (one line for the piece's note) and words (search words).
"""
BASE, LACED = '44e21c90', '1e2f0834'

# search words shared by a group of pieces
_FURRY = ['furry', 'fursuit', 'mascot', 'animal', 'costume', 'animal costume']        # the mascot costume's pieces
_ANIMAL = ['furry', 'animal', 'costume', 'animal costume']                              # other animal pieces
_MASK = ['mask', 'costume', 'halloween']
_MERMAN = ['merman', 'mermaid', 'fish', 'sea', 'costume', 'animal']


def _p(id, who, cat, name, model, drawable, what, words, internal=None, colour=None, rgb=None, fam=None, worn=(),
       trunk=False, state=BASE):
    return {'id': id, 'who': who, 'cat': cat, 'name': name, 'model': model, 'drawable': drawable, 'internal': internal,
            'colour': colour, 'rgb': rgb, 'fam': fam or '%s:%s' % ('J' if who == 'jason' else 'L', model),
            'worn': list(worn), 'trunk': trunk, 'state': state, 'what': what, 'words': list(words)}


PIECES = [
    # ---------------------------------------------------------------- Jason (mr1): the mascot costume's other colours
    _p('408405aa', 'jason', 'full', 'Animal suit (Mascot costume, orange)', 'costumeanimal_mr1_004',
       'costumeanimal_mr1_004_regular_ws00_full', 'The Mascot outfit’s one-piece animal suit, in orange',
       _FURRY + ['animal suit', 'onesie', 'full body', 'orange'], internal='garment_costumeanimal_mr1_004_003_007',
       colour='orange'),
    _p('6515cecd', 'jason', 'full', 'Animal suit (Mascot costume, pink)', 'costumeanimal_mr1_004',
       'costumeanimal_mr1_004_regular_ws00_full', 'The Mascot outfit’s one-piece animal suit, in pink',
       _FURRY + ['animal suit', 'onesie', 'full body', 'pink'], internal='garment_costumeanimal_mr1_004_003_005',
       colour='pink'),
    _p('c69879c5', 'jason', 'hats', 'Novelty mask (Mascot costume, orange)', 'masksnovelty_mr1_060',
       'masksnovelty_mr1_060_hc_un_full', 'The Mascot outfit’s big animal head, in orange',
       _FURRY + ['mascot head', 'animal head', 'head', 'mask', 'orange'], internal='garment_masksnovelty_mr1_060_001_001',
       colour='orange', rgb='#bc4a00'),
    _p('31e1a092', 'jason', 'other', 'Novelty gloves (Mascot costume, colour 7)', 'glovesnovelty_mr1_000',
       'glovesnovelty_mr1_000_large_short_full', 'The mascot costume’s gloves, colour 7 (the orange suit’s number)',
       _FURRY + ['gloves', 'paws', 'mascot gloves'], internal='garment_glovesnovelty_mr1_000_003_007'),
    _p('23a0040f', 'jason', 'other', 'Novelty gloves (Mascot costume, colour 6)', 'glovesnovelty_mr1_000',
       'glovesnovelty_mr1_000_large_short_full', 'The mascot costume’s gloves, colour 6 (the white suit’s number)',
       _FURRY + ['gloves', 'paws', 'mascot gloves'], internal='garment_glovesnovelty_mr1_000_003_006'),
    _p('d33c31b3', 'jason', 'other', 'Novelty gloves (costume, colour 1)', 'glovesnovelty_mr1_000',
       'glovesnovelty_mr1_000_large_short_full', 'The mascot costume’s glove model in another set’s colour 1',
       _FURRY + ['gloves', 'paws'], internal='garment_glovesnovelty_mr1_000_002_001'),
    _p('8c896b7a', 'jason', 'shoes', 'Novelty shoes (Mascot costume, colour 6)', 'shoesnovelty_mr1_000',
       'shoesnovelty_mr1_000_low_fh_full', 'The mascot costume’s big shoes, colour 6 (the white suit’s number)',
       _FURRY + ['shoes', 'feet', 'paws', 'mascot shoes'], internal='garment_shoesnovelty_mr1_000_003_006', state=LACED),
    _p('07e75ff4', 'jason', 'shoes', 'Novelty shoes (costume, colour 1)', 'shoesnovelty_mr1_000',
       'shoesnovelty_mr1_000_low_fh_full', 'The mascot costume’s shoe model in another set’s colour 1',
       _FURRY + ['shoes', 'feet', 'paws'], internal='garment_shoesnovelty_mr1_000_002_001', state=LACED),
    _p('a839d1ac', 'jason', 'shoes', 'Novelty shoes (costume, model 3)', 'shoesnovelty_mr1_003',
       'shoesnovelty_mr1_003_low_fh_full', 'Another model of big novelty shoes',
       _ANIMAL + ['shoes', 'feet', 'paws'], internal='garment_shoesnovelty_mr1_003_002_001', state=LACED),
    _p('7fe398da', 'jason', 'other', 'Tail (Mascot costume, colour 7)', 'beltattachmentnovelty_mr1_000',
       'beltattachmentnovelty_mr1_000_large_ws00_full',
       'A fluffy tail worn at the belt, the model of the Mascot outfit’s belt piece, colour 7 (the orange suit’s number)',
       _FURRY + ['tail', 'fluffy tail', 'fox tail', 'belt'], internal='garment_beltattachmentnovelty_mr1_000_003_007'),
    _p('5424b945', 'jason', 'other', 'Tail (costume, tan)', 'beltattachmentnovelty_mr1_001',
       'beltattachmentnovelty_mr1_001_large_ws00_full', 'A tan tail worn at the belt',
       _ANIMAL + ['tail', 'dog tail', 'cat tail', 'belt', 'tan'], internal='garment_beltattachmentnovelty_mr1_001_002_001',
       colour='tan'),
    # ---------------------------------------------------------------- Jason: other suits and animal heads
    _p('ae55c064', 'jason', 'full', 'Animal onesie (costume)', 'costumeanimal_mr1_000',
       'costumeanimal_mr1_000_regular_ws00_full',
       'A one-piece onesie, the model number of Lucia’s Peewees x Mr Enigma Onesie (costumeanimal_fr1_000) on Jason’s body',
       _ANIMAL + ['onesie', 'kigurumi', 'pyjamas', 'full body', 'peewees'], internal='garment_costumeanimal_mr1_000_001_001'),
    _p('83350801', 'jason', 'full', 'Animal onesie (costume, colour 2)', 'costumeanimal_mr1_000',
       'costumeanimal_mr1_000_regular_ws00_full', 'The same onesie from another set of colours',
       _ANIMAL + ['onesie', 'kigurumi', 'pyjamas', 'full body', 'peewees'], internal='garment_costumeanimal_mr1_000_003_001'),
    _p('1a63cd8e', 'jason', 'full', 'Animal bodysuit (costume)', 'costumeanimal_mr1_005',
       'costumeanimal_mr1_005_regular_ws00_full', 'A close-fitting one-piece animal bodysuit',
       _ANIMAL + ['bodysuit', 'body suit', 'onesie', 'catsuit', 'full body'], internal='garment_costumeanimal_mr1_005_002_001'),
    _p('764295ab', 'jason', 'hats', 'Eagle mascot head (costume)', 'masksnovelty_mr1_058',
       'masksnovelty_mr1_058_hc_un_full', 'A big cartoon eagle head with a yellow beak, like the Mascot outfit’s head',
       _FURRY + ['mascot head', 'animal head', 'head', 'bird', 'eagle', 'mask']),
    _p('f253ef95', 'jason', 'hats', 'Cat mascot head (costume)', 'masksnovelty_mr1_059',
       'masksnovelty_mr1_059_hc_un_full', 'A big cartoon cat head, like the Mascot outfit’s head',
       _FURRY + ['mascot head', 'animal head', 'head', 'cat', 'kitty', 'mask', 'brown'],
       internal='garment_masksnovelty_mr1_059_002_001', colour='brown', rgb='#5b4326'),
    _p('04912531', 'jason', 'hats', 'Rabbit mask (costume)', 'masksnovelty_mr1_048', 'masksnovelty_mr1_048_fc_un_full',
       'A rabbit face mask with long ears', _ANIMAL + _MASK + ['rabbit', 'bunny', 'easter'],
       internal='garment_masksnovelty_mr1_048_002_001', trunk=True),
    _p('b93f835c', 'jason', 'hats', 'Werewolf mask (costume)', 'masksnovelty_mr1_046', 'masksnovelty_mr1_046_hc_un_full',
       'A full-head werewolf mask with fangs', _ANIMAL + _MASK + ['werewolf', 'wolf', 'dog', 'monster'], trunk=True),
    _p('ed18ae9d', 'jason', 'hats', 'Animal head mask (costume)', 'masksnovelty_mr1_073', 'masksnovelty_mr1_073_hc_un_full',
       'A full-head animal mask with a snout and pointed ears', _ANIMAL + _MASK + ['animal head', 'pig', 'bear'],
       internal='garment_masksnovelty_mr1_073_002_001', trunk=True),
    _p('9a68cb54', 'jason', 'hats', 'Bird head mask (costume)', 'masksnovelty_mr1_066', 'masksnovelty_mr1_066_hcfo_un_full',
       'A full-head bird mask with a crest and a beak', _ANIMAL + _MASK + ['bird', 'rooster', 'chicken', 'animal head'],
       colour='yellow', rgb='#bebebe', trunk=True),
    _p('5275975e', 'jason', 'hats', 'Antlers (costume)', 'hatnovelty_mr1_008', 'hatnovelty_mr1_008_large_ws00_full',
       'Deer antlers worn on the head', _ANIMAL + ['antlers', 'deer', 'reindeer', 'horns', 'hat', 'christmas'],
       internal='garment_hatnovelty_mr1_008_002_001'),
    _p('0bd741ce', 'jason', 'hats', 'Bunny masquerade mask (red)', 'masksmasquerade_mr1_011',
       'masksmasquerade_mr1_011_fc_un_full', 'A masquerade eye mask with bunny ears', ['bunny', 'rabbit', 'masquerade',
       'animal', 'furry', 'ears'] + _MASK, colour='red', worn=['Dante Fresh', 'Gil Reynolds'], trunk=True),
    _p('8a8f4553', 'jason', 'bottoms', 'Mermaid tail (Merman costume)', 'costumetail_mr1_000',
       'costumetail_mr1_000_compression_ws00_full', 'A blue scaled fish tail over both legs, the Merman’s',
       _MERMAN + ['tail', 'fish tail', 'blue', 'furry'], internal='garment_costumetail_mr1_000_002_001', colour='blue',
       rgb='#2d7dcc', worn=['the Merman']),
    _p('13275913', 'jason', 'under', 'Shell pasties (Merman costume)', 'tapepasties_mr1_001',
       'tapepasties_mr1_001_chest_ws01_full', 'Two sea shells on the chest, the Merman’s', _MERMAN + ['shells', 'pasties'],
       internal='garment_tapepasties_mr1_001_002_001', worn=['the Merman']),
    _p('738cc501', 'jason', 'glasses', 'Novelty goggles (costume)', 'gogglesnovelty_mr1_000',
       'gogglesnovelty_mr1_000_regular_ws00_full', 'Big novelty goggles', ['goggles', 'novelty', 'costume', 'party'],
       internal='garment_gogglesnovelty_mr1_000_002_001'),
    _p('b049e8a5', 'jason', 'glasses', 'Star shades (orange)', 'shadesnovelty_mr1_001', 'shadesnovelty_mr1_001_regular_ws00_full',
       'Star-shaped party shades', ['star', 'stars', 'shades', 'sunglasses', 'party', 'novelty', 'costume', 'orange'],
       internal='garment_shadesnovelty_mr1_001_002_001', colour='orange', rgb='#e59e39'),
    # ---------------------------------------------------------------- Jason: masks
    _p('f6ecd8e2', 'jason', 'hats', 'Zombie mask (costume)', 'masksnovelty_mr1_057', 'masksnovelty_mr1_057_hc_un_full',
       'A full-head rotting zombie mask', _MASK + ['zombie', 'monster', 'horror'],
       internal='garment_masksnovelty_mr1_057_002_001', trunk=True),
    _p('7164f04c', 'jason', 'hats', 'Gimp hood (costume, black)', 'masksnovelty_mr1_044', 'masksnovelty_mr1_044_hc_un_full',
       'A tight full-head hood with a collar', _MASK + ['gimp', 'bondage', 'latex', 'hood', 'black'],
       internal='garment_masksnovelty_mr1_044_002_002', colour='black', rgb='#0b0b0b', worn=['Gil Reynolds'], trunk=True),
    _p('45ea9958', 'jason', 'hats', 'Gimp hood (costume, charcoal)', 'masksnovelty_mr1_044', 'masksnovelty_mr1_044_hc_un_full',
       'A tight full-head hood with a collar', _MASK + ['gimp', 'bondage', 'latex', 'hood', 'black'],
       internal='garment_masksnovelty_mr1_044_002_001', colour='charcoal', rgb='#1e1e1e', worn=['Gil Reynolds'], trunk=True),
    _p('98c44f30', 'jason', 'hats', 'Ball gag (costume)', 'masksnovelty_mr1_067', 'masksnovelty_mr1_067_ud_un_full',
       'A ball gag on a strap', ['gag', 'ball gag', 'bondage', 'gimp', 'costume'],
       internal='garment_masksnovelty_mr1_067_002_001', trunk=True),
    _p('82545bdc', 'jason', 'hats', 'Creepy Man Mask (costume, red)', 'masksnovelty_mr1_047', 'masksnovelty_mr1_047_hc_un_full',
       'The Creepy Man Mask’s model in a red colour no shop sells', _MASK + ['creepy', 'red'], colour='red', trunk=True),
    _p('e4230d32', 'jason', 'hats', 'Old Person Mask (costume)', 'masksnovelty_mr1_053', 'masksnovelty_mr1_053_hc_un_full',
       'The Old Person Mask’s model in a colour no shop sells', _MASK + ['old man', 'old person'],
       internal='garment_masksnovelty_mr1_053_002_001', worn=['Gil Reynolds'], trunk=True),
    _p('2aa17e91', 'jason', 'hats', 'Caricature mask (costume, slicked hair)', 'masksnovelty_mr1_064', 'masksnovelty_mr1_064_fc_un_full',
       'A rubber face mask of a man with slicked hair', _MASK + ['man', 'politician', 'caricature'],
       internal='garment_masksnovelty_mr1_064_002_001', trunk=True),
    _p('e5853c87', 'jason', 'hats', 'Caricature mask (costume, grinning man)', 'masksnovelty_mr1_071', 'masksnovelty_mr1_071_hc_un_full',
       'A full-head mask of a grinning man', _MASK + ['man', 'grin', 'caricature'],
       internal='garment_masksnovelty_mr1_071_002_001', trunk=True),
    _p('b5e1e9e8', 'jason', 'hats', 'Caricature mask (costume, side parting)', 'masksnovelty_mr1_072', 'masksnovelty_mr1_072_hc_un_full',
       'A full-head mask of a man with a side parting', _MASK + ['man', 'caricature'],
       internal='garment_masksnovelty_mr1_072_002_001', trunk=True),
    _p('c961c1de', 'jason', 'hats', 'Gas mask (costume)', 'masksgas_mr1_000', 'masksgas_mr1_000_hc_un_full',
       'A full-face gas mask with a filter', ['gas mask', 'mask', 'hazmat', 'respirator', 'costume'],
       internal='garment_masksgas_mr1_000_002_001', trunk=True),
    _p('db90cf40', 'jason', 'hats', 'Dust mask (costume)', 'masksdust_mr1_000', 'masksdust_mr1_000_fc_un_full',
       'A white dust mask', ['dust mask', 'mask', 'costume'], internal='garment_masksdust_mr1_000_002_001',
       trunk=True),
    _p('566c6919', 'jason', 'hats', 'Demon horns (costume)', 'schornsdemon_mr1_000', 'schornsdemon_mr1_000_regular_ws00_full',
       'A pair of curved horns', ['demon', 'devil', 'horns', 'halloween', 'costume'],
       internal='garment_schornsdemon_mr1_000_002_001'),
    _p('9851d678', 'jason', 'hats', 'Wooden demon mask (costume)', 'schelmetdemon_mr1_000',
       'schelmetdemon_mr1_000_regular_ws00_full', 'A long carved wooden face mask', ['demon', 'devil', 'mask', 'wooden mask',
       'halloween', 'costume'], internal='garment_schelmetdemon_mr1_000_002_001'),
    # ---------------------------------------------------------------- Jason: uniforms and work wear
    _p('5622698a', 'jason', 'tops', 'Firefighter coat (costume)', 'coatturnout_mr1_000', 'coatturnout_mr1_000_loose_c_hl_full',
       'A firefighter’s turnout coat with reflective stripes', ['firefighter', 'fireman', 'turnout', 'coat', 'uniform',
       'costume'], colour='khaki', rgb='#a09068'),
    _p('dc93521c', 'jason', 'bottoms', 'Firefighter trousers (costume)', 'pantsturnout_mr1_000',
       'pantsturnout_mr1_000_loose_mw_long_full', 'A firefighter’s turnout trousers', ['firefighter', 'fireman', 'turnout',
       'trousers', 'pants', 'uniform', 'costume'], colour='brown', rgb='#7a6c52'),
    _p('fd2bb3ed', 'jason', 'hats', 'Firefighter helmet (costume)', 'helmetfirefighter_mr1_000',
       'helmetfirefighter_mr1_000_large_ws00_full', 'A firefighter’s helmet', ['firefighter', 'fireman', 'helmet', 'uniform',
       'costume'], colour='black', rgb='#1e1e1e'),
    _p('f2b22559', 'jason', 'full', 'Flight suit (costume, green)', 'fullbodyflightsuit_mr1_000',
       'fullbodyflightsuit_mr1_000_regular_ws00_full', 'A pilot’s one-piece flight suit', ['flight suit', 'pilot', 'jumpsuit',
       'coverall', 'uniform', 'astronaut', 'costume', 'green'], colour='green', rgb='#3b4c39'),
    _p('5a4a0cb8', 'jason', 'full', 'Flight suit (costume, white)', 'fullbodyflightsuit_mr1_000',
       'fullbodyflightsuit_mr1_000_regular_ws00_full', 'A pilot’s one-piece flight suit', ['flight suit', 'pilot', 'jumpsuit',
       'coverall', 'uniform', 'astronaut', 'space suit', 'costume', 'white'], colour='white', rgb='#ececea'),
    _p('6d4b34aa', 'jason', 'full', 'Wetsuit (costume, black)', 'fullbodyscuba_mr1_000',
       'fullbodyscuba_mr1_000_compression_ws00_full', 'A full scuba wetsuit', ['wetsuit', 'scuba', 'diver', 'diving',
       'bodysuit', 'swim', 'costume', 'black'], colour='black', rgb='#1e1e1e'),
    _p('65af7810', 'jason', 'tops', 'Lab coat (costume)', 'coatmedical_mr1_000', 'coatmedical_mr1_000_regular_o_hl_full',
       'A white doctor’s coat', ['lab coat', 'doctor', 'medical', 'scientist', 'coat', 'uniform', 'costume', 'white'],
       colour='white', rgb='#d0d0ce'),
    _p('f70c339b', 'jason', 'tops', 'Scrubs top (costume, blue)', 'tshirtscrubs_mr1_000',
       'tshirtscrubs_mr1_000_regular_cc_un_short_full', 'A short-sleeved hospital scrubs top', ['scrubs', 'doctor', 'nurse',
       'medical', 'hospital', 'uniform', 'costume', 'blue'], colour='blue', rgb='#3863a3'),
    _p('abfc95ad', 'jason', 'shoes', 'Shoe covers (costume)', 'shoescovers_mr1_000', 'shoescovers_mr1_000_low_fh_full',
       'Disposable shoe covers', ['shoe covers', 'booties', 'medical', 'hospital', 'forensic', 'costume'],
       internal='garment_shoescovers_mr1_000_002_001'),
    _p('ce622271', 'jason', 'hats', 'Top hat (costume)', 'hattophat_mr1_000', 'hattophat_mr1_000_large_ws00_full',
       'A tall top hat with a band', ['top hat', 'hat', 'magician', 'ringmaster', 'costume', 'red'], colour='red',
       rgb='#920000'),
    _p('37afc76e', 'jason', 'hats', 'Campaign hat (costume, black)', 'hatcampaign_mr1_000', 'hatcampaign_mr1_000_large_ws00_full',
       'A wide-brimmed campaign hat, as rangers and drill sergeants wear', ['campaign hat', 'ranger', 'drill sergeant',
       'smokey', 'hat', 'uniform', 'costume', 'black'], colour='black', rgb='#212121'),
    _p('585bd111', 'jason', 'hats', 'Uniform cap (costume, black)', 'hatuniform_mr1_000', 'hatuniform_mr1_000_regular_ws00_full',
       'A peaked uniform cap', ['uniform cap', 'captain', 'pilot', 'chauffeur', 'sailor', 'hat', 'cap', 'costume', 'black'],
       colour='black', rgb='#212121'),
    _p('499964a2', 'jason', 'tops', 'Pyjama shirt (costume, navy)', 'shirtpajama_mr1_000',
       'shirtpajama_mr1_000_regular_c_cc_un_short_full', 'A short-sleeved pyjama shirt with piping', ['pyjamas', 'pajamas',
       'pjs', 'sleepwear', 'shirt', 'costume', 'navy'], internal='garment_shirtpajama_mr1_000_002_001', colour='navy',
       rgb='#000042'),
    _p('9e0cbabd', 'jason', 'bottoms', 'Pyjama shorts (costume, navy)', 'shortspajama_mr1_000',
       'shortspajama_mr1_000_regular_mw_mid_full', 'Pyjama shorts with piping', ['pyjamas', 'pajamas', 'pjs', 'sleepwear',
       'shorts', 'costume', 'navy'], internal='garment_shortspajama_mr1_000_002_001', colour='navy', rgb='#000042'),
    # ---------------------------------------------------------------- Lucia (fr1)
    _p('7f442986', 'lucia', 'hats', 'Bunny masquerade mask (red)', 'masksmasquerade_fr1_011',
       'masksmasquerade_fr1_011_fc_un_full', 'A masquerade eye mask with bunny ears', ['bunny', 'rabbit', 'masquerade',
       'animal', 'furry', 'ears'] + _MASK, colour='red', worn=['Camila Fuentes'], trunk=True),
    _p('33c11108', 'lucia', 'glasses', 'Star shades (yellow)', 'shadesnovelty_fr1_001', 'shadesnovelty_fr1_001_regular_ws00_full',
       'Star-shaped party shades', ['star', 'stars', 'shades', 'sunglasses', 'party', 'novelty', 'costume', 'yellow'],
       colour='yellow', rgb='#efe93f'),
    _p('1304977e', 'lucia', 'hats', 'Monster mask (costume)', 'masksnovelty_fr1_050', 'masksnovelty_fr1_050_fc_un_full',
       'A green monster face mask with red eyes', _MASK + ['monster', 'creature', 'green', 'horror'], trunk=True),
    _p('739e9f8d', 'lucia', 'hats', 'Cyborg mask (costume)', 'masksnovelty_fr1_075', 'masksnovelty_fr1_075_fc_un_full',
       'A white face mask with glass eyes and wires', _MASK + ['cyborg', 'robot', 'doll', 'creepy', 'horror'],
       internal='garment_masksnovelty_fr1_075_002_001', trunk=True),
    _p('759d771d', 'lucia', 'hats', 'Demon horns (costume)', 'schornsdemon_fr1_001', 'schornsdemon_fr1_001_regular_ws00_full',
       'A pair of long curved horns', ['demon', 'devil', 'horns', 'halloween', 'costume'],
       internal='garment_schornsdemon_fr1_001_002_001'),
    _p('b44fbbd1', 'lucia', 'other', 'Demon claws (costume)', 'fingernailscostume_fr1_000',
       'sc_fast_demon_fingernailscostume_fr1_000_long_ws00_full', 'Long pointed costume fingernails',
       ['demon', 'devil', 'claws', 'nails', 'fingernails', 'halloween', 'costume'],
       internal='garment_sc_fast_demon_fingernailscostume_fr1_000_002_001'),
    _p('be89e82d', 'lucia', 'other', 'Demon toenails (costume)', 'toenailscostume_fr1_000',
       'sc_fast_demon_toenailscostume_fr1_000_long_ws00_full', 'Long pointed costume toenails',
       ['demon', 'devil', 'claws', 'nails', 'toenails', 'halloween', 'costume'],
       internal='garment_sc_fast_demon_toenailscostume_fr1_000_002_001'),
    _p('356158ca', 'lucia', 'tops', 'Demon strap top (costume)', 'scuppergarmentdemon_fr1_000',
       'scuppergarmentdemon_fr1_000_regular_ws00_full', 'A red strappy top with hanging ribbons', ['demon', 'devil', 'top',
       'straps', 'halloween', 'costume', 'red'], internal='garment_scuppergarmentdemon_fr1_000_002_001', colour='red'),
    _p('38a6b07a', 'lucia', 'full', 'Maid dress (costume)', 'dressuniform_fr1_001', 'dressuniform_fr1_001_regular_mid_full',
       'A black maid’s dress with a white apron and collar', ['maid', 'french maid', 'housekeeper', 'apron', 'dress',
       'uniform', 'costume', 'black'], internal='garment_dressuniform_fr1_001_002_001', worn=['Emelda']),
    _p('80c79f84', 'lucia', 'tops', 'Firefighter coat (costume)', 'coatturnout_fr1_000', 'coatturnout_fr1_000_loose_c_hl_full',
       'A firefighter’s turnout coat with reflective stripes', ['firefighter', 'turnout', 'coat', 'uniform', 'costume'],
       colour='khaki', rgb='#a09068'),
    _p('2e37a72a', 'lucia', 'bottoms', 'Firefighter trousers (costume)', 'pantsturnout_fr1_000',
       'pantsturnout_fr1_000_loose_mw_long_full', 'A firefighter’s turnout trousers', ['firefighter', 'turnout', 'trousers',
       'pants', 'uniform', 'costume'], colour='khaki', rgb='#a09068'),
    _p('c0ef1b4e', 'lucia', 'hats', 'Firefighter helmet (costume)', 'helmetfirefighter_fr1_000',
       'helmetfirefighter_fr1_000_large_ws00_full', 'A firefighter’s helmet', ['firefighter', 'helmet', 'uniform', 'costume'],
       internal='garment_helmetfirefighter_fr1_000_002_001', colour='black', rgb='#1e1e1e'),
    _p('8d087f6a', 'lucia', 'tops', 'Lab coat (costume)', 'coatmedical_fr1_000', 'coatmedical_fr1_000_regular_o_hl_full',
       'A white doctor’s coat', ['lab coat', 'doctor', 'medical', 'scientist', 'coat', 'uniform', 'costume', 'white'],
       colour='white', rgb='#d0d0ce'),
    _p('44e14540', 'lucia', 'tops', 'Scrubs top (costume, blue)', 'tshirtscrubs_fr1_000',
       'tshirtscrubs_fr1_000_regular_cc_un_short_full', 'A short-sleeved hospital scrubs top', ['scrubs', 'doctor', 'nurse',
       'medical', 'hospital', 'uniform', 'costume', 'blue'], colour='blue', rgb='#3863a3'),
    _p('21ad8296', 'lucia', 'tops', 'Scrubs top (costume, purple)', 'tshirtscrubs_fr1_000',
       'tshirtscrubs_fr1_000_regular_cc_un_short_full', 'A short-sleeved hospital scrubs top', ['scrubs', 'doctor', 'nurse',
       'medical', 'hospital', 'uniform', 'costume', 'purple'], colour='purple', rgb='#532a62'),
    _p('760b7e9d', 'lucia', 'shoes', 'Shoe covers (costume, blue)', 'shoescovers_fr1_000', 'shoescovers_fr1_000_low_fh_full',
       'Disposable shoe covers', ['shoe covers', 'booties', 'medical', 'hospital', 'forensic', 'costume', 'blue'],
       colour='blue'),
    _p('040588cb', 'lucia', 'hats', 'Dust mask (costume)', 'masksdust_fr1_000', 'masksdust_fr1_000_fc_un_full',
       'A blue dust mask', ['dust mask', 'mask', 'costume'], internal='garment_masksdust_fr1_000_002_001',
       trunk=True),
    _p('6a346878', 'lucia', 'hats', 'Campaign hat (costume, green)', 'hatcampaign_fr1_000', 'hatcampaign_fr1_000_large_ws00_full',
       'A wide-brimmed campaign hat, as park rangers wear', ['campaign hat', 'ranger', 'park ranger', 'smokey', 'hat',
       'uniform', 'costume', 'green'], colour='green', rgb='#002413'),
    _p('fea8ef09', 'lucia', 'under', 'Bondage harness (costume, black)', 'brabondage_fr1_000',
       'brabondage_fr1_000_regular_ws00_full', 'A strappy chest harness', ['bondage', 'harness', 'straps', 'bra', 'lingerie',
       'costume', 'black'], colour='black', worn=['Monalisa']),
    _p('bf973a9e', 'lucia', 'under', 'Bondage harness (costume, red)', 'brabondage_fr1_000',
       'brabondage_fr1_000_regular_ws00_full', 'A strappy chest harness', ['bondage', 'harness', 'straps', 'bra', 'lingerie',
       'costume', 'red'], colour='red', worn=['Monalisa']),
    _p('6e835cda', 'lucia', 'under', 'Lingerie teddy (costume, red)', 'lingerieteddy_fr1_003',
       'lingerieteddy_fr1_003_slim_ws00_full', 'A corset-style lingerie teddy', ['lingerie', 'teddy', 'corset', 'bunny',
       'costume', 'red'], colour='red'),
    _p('7d769fff', 'lucia', 'under', 'Pasties (costume, gold)', 'tapepasties_fr1_001', 'tapepasties_fr1_001_chest_ws01_full',
       'Two round gold pasties', ['pasties', 'showgirl', 'costume', 'gold'], colour='gold', worn=['Monalisa']),
    _p('d37144eb', 'lucia', 'full', 'Nightgown (costume, pink)', 'dressnightgown_fr1_000', 'dressnightgown_fr1_000_loose_mid_full',
       'A loose short-sleeved nightgown', ['nightgown', 'nightie', 'nightdress', 'pyjamas', 'sleepwear', 'dress', 'costume',
       'pink'], colour='pink', rgb='#e1b4e3', worn=['Rita']),
]
BY_ID = {p['id']: p for p in PIECES}
TRUNK = frozenset(int(p['id'], 16) for p in PIECES if p['trunk'])
_WHO = {'jason': 'Jason', 'lucia': 'Lucia'}


def try_on():
    """{id: {who, cat, words}}: the Outfit editor's try-on entries (items.TRY_ON's shape)."""
    return {p['id']: {'who': p['who'], 'cat': p['cat'], 'words': p['words']} for p in PIECES}


def labels():
    """{id: [name, None, None, None, 'costume']}: the readable names table's rows."""
    return {p['id']: [p['name'], None, None, None, 'costume'] for p in PIECES}


def family_rows():
    """{family key: [who, model, type, None, None, [], [ids]]} and {id: [key, colour, 'derived' or None, rgb, 'preset' or
    None, colour]}: the garment family rows (a key the generated table has already gets the ids appended)."""
    fams, variants = {}, {}
    for p in PIECES:
        f = fams.setdefault(p['fam'], [p['who'], p['model'], p['model'].split('_')[0], None, None, [], []])
        f[6].append(p['id'])
        variants[p['id']] = [p['fam'], p['colour'], 'derived' if p['colour'] else None, p['rgb'], 'preset' if p['rgb'] else None,
                             p['colour']]
    return fams, variants


def note(p):
    """The piece's note: what it is, its model and name, who wears it, where its id comes from, and the risk."""
    who = _WHO[p['who']]
    out = [p['what'] + '.', 'Model %s (%s’s body).' % (p['drawable'], who)]
    if p['internal']:
        out.append('Internal name %s.' % p['internal'])
    if p['worn']:
        out.append('Worn in the game by %s.' % ' and '.join([', '.join(p['worn'][:-1]), p['worn'][-1]] if len(p['worn']) > 1
                                                             else p['worn']))
    out.append('Item id from GTA VI Explorer, which lists it for other characters only, none in %s’s wardrobe; the game '
               'drops ids from other characters’ wardrobes, so it may not stay on. Not tested on a PS5.' % who)
    if p['cat'] == 'hats' and not p['trunk'] and 'mascot head' in p['words']:
        out.append('A mascot costume’s head came off even from a car trunk.')
    return ' '.join(out)


def evidence():
    """{id: {label, who, note, models}}: the garment notes' rows (garments.EVIDENCE's shape)."""
    return {p['id']: {'label': p['name'], 'who': p['who'], 'note': note(p), 'models': [p['model']]} for p in PIECES}
