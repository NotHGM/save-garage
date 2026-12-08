# Outfits, worn clothes and the equipment wheel: what the save holds

Notes behind the Outfit editor (`engine/outfiteditor.py`). They come from one player's PS5 saves (story version of December 2026) and eight
tests on that PS5. Xbox and other people's saves weren't checked.

How each finding is known:

- **PS5:** seen in the game on the PS5 after loading an edited save.
- **Save:** read from a save the game wrote.
- **Name:** `joaat(name)` is the hash. A match by itself says nothing about how a piece looks or works.
- **Guess:** fits what was seen, not shown.

## Saved outfits (section `9653b39d`, PlayerAppearance)

`engine/outfits.py` describes the layout. What these saves add to it:

- **Save:** a named outfit can have no garments: an outfit the player saved while undressed, named `cbe62f7c` ("Outfit").
- **Save:** the flag `$0xd690d968` is a small number, not only 0 or 1. Three of Lucia's "Outfit"s have 1, 2 and 3.
  (Maintainer's note: the owner's 23 game-written saves hold only 0, and the bundled outfits 0 and 1, so the editor
  writes only 0 or a value the game already wrote for that record.)
  **Guess:** the number the game shows after "Outfit".
- **Save:** `ActiveOutfitSlot` is usually one of the game's own slots, but it can be one of the 11 saved-outfit slots. The game
  then wears that record itself, so the editor refuses to change it.
- **PS5:** slot `a1205245` isn't listed at the wardrobe for either character (Jason's Soldier, Lucia's Waitress). The other ten are.
- **PS5:** an outfit can mix pieces of different costumes. These worked together on Jason: SWAT pads and trousers, Officer XXX's
  boots, the Police belt, the cape, a plain top and gloves.
- **PS5 and Save:** pieces with no inventory row work in a saved outfit, and the game keeps them there after a save and load.
- **PS5:** some pieces make the whole outfit disappear from the wardrobe. `d63d6549` (Jason's sports gloves) did, and so did
  something in Soldier. For Lucia, the maintainer found `39fc8baa` and `e54125f5`. The last two are in the list of garments the game keeps in
  an inventory (below), so a row in the inventory doesn't make a piece safe in an outfit.
- **Guess:** unlock state 0 was behind Jason's missing outfits. Each of them held `d63d6549` or the boots `a66d06e4`, both at 0 in the list `6df5d2cf`.
  Not tested since they were set to 15, and it doesn't explain Lucia's two, which aren't in that list.
- **Save:** a garment the game doesn't know (a state hash typed in by mistake, `44e21c90`) was dropped from the record at the next save.

## Names

**State names** (StateName, how a piece is worn) are `joaat` of a plain word:

| Hash | Word | Seen |
|---|---|---|
| `44e21c90` | `base` | most garments |
| `026594cd` / `ebfd59b5` | `down` / `raised` | face covers |
| `9ed83011` / `9c783318` | `hooddown` / `open` | hoodies, jackets |
| `cf0f312f` | `tucked_short_tshirt` | **PS5:** on `fbb41b17`, a T-shirt no save had it on, the shirt is tucked in |
| `7374b376` | `tucked_long_tshirt` | **PS5:** on `f8511dd0`, the long-sleeved top is tucked in |
| `89d84801` | `holster_right_alt` | **Name** only |
| `0ca9532a` | `no_belt` | **Save:** on two pairs of trousers |
| `f8a80346` | `tucked_mid_tshirt` | **Name**, and it fits: on Lucia's T-shirt `86094201` in the bundled outfits |
| `a03cdd16` | `hoodup` | **Name**, and it fits: on Lucia's hoodie `eaba8bc0` in Prologue |
| `30f6ae8b` | `gloves_alt` | **Name**, and it fits: on the motocross gloves `53a416ea` in Jason's Dirt Bike |
| `f4fa40f6` / `fa6fcbe5` | `var_003` / `var_001` | **Name:** `var_003` is on Jason's Police belt |
| `07b2e66b` / `cc446f8f` | `var_002` / `var_007` | **Name** (1.50.0): `var_002` is on two pieces of Jason's PS5-tested outfits; `var_007` isn't on any record here |
| `e5b8a1a9` | `state_002` | **Name** (1.50.0): on a piece of one of Jason's PS5-tested outfits |
| `b84fc004` | `up_helmet` | **Name** (1.50.0), and it fits: on the Soldier safety goggles `b83b6662` of one of Jason's PS5-tested outfits, worn up on the helmet |

Words not found: `1e2f0834` (on footwear), `3b218482` and `eb7ff01d` (the SWAT trousers and top, cut away under the pads), `64fd3727` (Lucia's motocross top), `cb0c56d7`, `9a169951`,
`8b3a54bc`, `daff4881`, `4c281f72`, `c8619955`.

**Garment names** follow two patterns. `<body>` is `mr1` for Jason and `fr1` for Lucia.

- Shop and wardrobe items: `garment_s01_<type>_<body>_<model>_<colour>`, for example `a5897208` = `garment_s01_maskssurgical_mr1_000_001`.
- Some costume pieces: `garment_<type>_<body>_<model>_NNN_NNN`, sometimes with `s01_`. Examples: `03b49e0f` =
  `garment_beltattachmentpolice_mr1_000_002_001`, `89174c8c` = `garment_glovestactical_mr1_001_002_001`, `e49462f2` = `garment_bootscombat_mr1_001_002_001`.
  Of 565 unnamed hashes in the game's outfits, 73 match the name of their own model this way, where 0.004 would by chance.

[GTA VI Explorer](https://six.mics.dev)'s data for the game's own outfits gives the model, sampled colours and hash of each piece. That is where
the models and colours of unnamed pieces come from.

## The wardrobe (section `d3f59a5e`, list 4)

A row has the garment, its slot, `EquippedFlags` and WearStatusHashes (`$0x9dac6294`).

- **Save:** WearStatusHashes is the state the garment was last worn in. The game wrote `7374b376` on `f8511dd0` after it was worn tucked in.
- **Save:** the game keeps only rows of garments it has as items. Three rows were added to Jason's 1,859, and the next save the game wrote had dropped exactly
  those three and kept all the others:

  | Garment | What it is | Slot it was added at |
  |---|---|---|
  | `6fa0a94b` | black surgical mask | `31ef8d0c` (`headwear_03`), as the blue one |
  | `7b3dc03d` | black fingerless tactical gloves | `f5da1b9e` (`gloves`) |
  | `be0ca13f` | black sports gloves | `f5da1b9e` (`gloves`) |

  This is the same thing that was seen for the 934 garments left out of the item catalogue.
- **PS5:** Jason's wardrobe has no page for gloves. `d63d6549` is owned at unlock state 15 and isn't listed anywhere.
- **Save:** unlock state 15 stayed on `d63d6549`. On `a66d06e4` the game changed it to 14.

## The equipment wheel (section `e20d2759`, ScriptOutfits)

The hats, glasses and masks the player can put on from the wheel are a list of their own. The black mask below works there without a wardrobe row.
Under `$0x24d043f2` > `$0xe20d2759` > `$0x45a134ec`:

- `$0x49c1a68a`: the wheel. Rows of `{"$0x3e226822": InventoryId, "$0x91e5dfe8": ItemCategory, "$0x063fa3f2": item}`.
  InventoryId is 3221225475 for Jason and 3221225474 for Lucia. The category and the item are signed 32-bit numbers, and 0 is an empty row.
  Each category has a fixed number of rows per character.
- `$0x3614fa8b`: the piece of each category worn last (the item is in `$0x29162931`).

| ItemCategory | What it holds | Rows per character |
|---|---|---|
| `851ebbd3` | hats | 3 |
| `3d13303b` | glasses | 3 |
| `04d4c7f4` (81053684) | face covers: masks, neck gaiters, balaclavas | 3 |

The same list has three more categories whose use isn't known: `7f201a24` (10 rows, hats), `8a5f032a` (10 rows, glasses) and `857a36bb` (5 rows, weapon looks). None is for gloves or shoes.

- **Save:** the game itself keeps pieces that aren't in the item catalogue in the two 10-row categories: the Police cap `c8d69f59` and sunglasses `7714ce5e`.

## The black surgical mask, step by step

There are two surgical masks in the game. The blue one is an ordinary item the player can find in the hospital. The black one was only worn in one of
Jason's missions, and it was gone soon after.

1. **The hash.** The blue mask `a5897208` is the model `maskssurgical_mr1_000`. GTA VI Explorer's data has the same model in black (`202020`) in one of Jason's
   game outfits, with the hash `6fa0a94b`. A save the game wrote then had `6fa0a94b` with `base` in one of his records (`ebb951c3`), without an inventory row.
2. **A saved outfit.** `6fa0a94b` with `base` in an outfit record shows on the **PS5**. The game takes the mask off again inside the apartment.
   Wearing the outfit doesn't add the mask to the wheel's list (**Save**).
3. **The wheel.** One of Jason's three rows of `04d4c7f4` was changed to `6fa0a94b` (1872800075). Nothing else was needed.
   **PS5:** the black mask is on the wheel next to the blue one, with the same name, and can be put on. It is still there after a save and a load.
4. **The wardrobe.** The row added to the inventory was dropped (above), so the wardrobe lists only the blue mask.

**Why it isn't a variant of the blue one.** It looks like one, but each colour the wardrobe lists is an item of its own, named by the pattern with another last number.
Of the names `garment_s01_maskssurgical_<body>_<model>_000` to `_099`, only `_000_001` is among the roughly 42,000 hashes in the saves, the item catalogue and the outfit data,
for both characters (`a5897208`, and Lucia's `4746ac23`). `6fa0a94b` matches no name that was tried. **Guess:** it is a costume piece without an item
behind it, and then a change to the save can't put it in the wardrobe.

**Lucia.** No black surgical mask is known for her: none of her game outfits has one, and GTA Fits has a picture for the blue one only. Whether Jason's piece would show on her isn't tested.

## What "worn" is

- **Save:** a worn garment is marked twice: `EquippedFlags` on its wardrobe row, and the garment with its state in the record of `ActiveOutfitSlot`. 34 saves agree for the armour
  vest. Worn hats and glasses are kept outside the record, in the entry's `$0xcabbe057`.
- **PS5:** writing both marks for `d63d6549` didn't show the gloves. So Equip by hash has no confirmed garment except the vest yet.

## Cosmetics added in bulk

The game lets the player change hair, make-up or nails again only once the added ones are taken out, as 1.46.0's remove feature does.

- **PS5:** on this save, taking out 8 hair, 31 piercings, 68 make-up and 8 tattoos gave Lucia's hair and make-up back, and 28 tattoos, 13 hair and beard, 1 piercing and 1 grillz did the
  same for Jason's hair. With the 110 nail polishes and 5 toenail polishes left in, her nails still couldn't be changed. The save without them isn't tested yet.

## Pieces told apart on the PS5

Each piece was put in its own combination of outfit slots, so the slots it showed in gave its hash. The states are the ones the bundled outfits use,
or for pieces outside them, the one it was tested with. The gloves `d63d6549` aren't here: they never showed.

| Character | Piece | Hash | State | In the bundled outfit | Known from |
|---|---|---|---|---|---|
| Jason | Black T-shirt with a print | `fbb41b17` | `cf0f312f` | - | **PS5** |
| Jason | Black crew-neck top, long sleeves | `f8511dd0` | `7374b376` | - | **PS5** |
| Jason | Black sports gloves | `be0ca13f` | `44e21c90` | - | **PS5** |
| Jason | Black surgical mask | `6fa0a94b` | `44e21c90` | - | **PS5** |
| Jason | Black tactical gloves, fingerless | `7b3dc03d` | `44e21c90` | - | **PS5** |
| Jason | Black gloves | `fc317d49` | `44e21c90` | Costume Party | **PS5** |
| Jason | Motocross arm guards | `7a223a03` | `44e21c90` | Dirt Bike | **PS5** |
| Jason | Motocross boots | `870b4320` | `44e21c90` | Dirt Bike | **PS5** |
| Jason | Motocross chest armour | `8c81e84d` | `44e21c90` | Dirt Bike | **PS5** |
| Jason | Motocross gloves, white and dark | `53a416ea` | `30f6ae8b` | Dirt Bike | **PS5** |
| Jason | Motocross goggles | `9845448e` | `44e21c90` | Dirt Bike | **PS5** |
| Jason | Motocross long-sleeved top | `ec51037d` | `7374b376` | Dirt Bike | **PS5** |
| Jason | Motocross trousers | `49cb59be` | `44e21c90` | Dirt Bike | **PS5** |
| Jason | Tall lace-up boots | `e49462f2` | `1e2f0834` | Officer XXX | **PS5** |
| Jason | Dark trousers | `e928138c` | `44e21c90` | Police | **PS5** |
| Jason | Police duty belt | `03b49e0f` | `f4fa40f6` | Police | **PS5** |
| Jason | SWAT boots (likely) | `4efa7dce` | `44e21c90` | SWAT | **Guess** |
| Jason | SWAT top | `c3cfb786` | `eb7ff01d` | SWAT | **PS5** |
| Jason | SWAT trousers (likely) | `fffc9516` | `3b218482` | SWAT | **Guess** |
| Jason | SWAT vest (likely) | `5599fb5b` | `44e21c90` | SWAT | **Guess** |
| Lucia | Bandana over the face | `ba4d4518` | `026594cd` | - | **Save** (a mission's outfit) |
| Lucia | Fishnet stockings | `5d61ba5b` | `44e21c90` | - | **PS5** and **Save** |
| Lucia | Black gloves | `e91b96f1` | `44e21c90` | Colossus | **PS5** |
| Lucia | Motocross arm guards | `57083a58` | `44e21c90` | Dirt Bike | **PS5** |
| Lucia | Motocross boots | `ea8316ae` | `44e21c90` | Dirt Bike | **PS5** |
| Lucia | Motocross chest armour | `1b3f8f56` | `44e21c90` | Dirt Bike | **PS5** |
| Lucia | Motocross gloves, white and dark | `d047460f` | `44e21c90` | Dirt Bike | **PS5** |
| Lucia | Motocross goggles | `83cab552` | `44e21c90` | Dirt Bike | **PS5** |
| Lucia | Motocross top | `18b2f3a2` | `64fd3727` | Dirt Bike | **PS5** |
| Lucia | Motocross trousers | `7e7b7381` | `44e21c90` | Dirt Bike | **PS5** |
| Lucia | Lace-up boots | `013863ac` | `44e21c90` | Police | **PS5** |
| Lucia | Peaked cap | `72e81543` | `44e21c90` | Police | **PS5** |
| Lucia | Police duty belt | `ccffceef` | `44e21c90` | Police | **PS5** |
| Lucia | Police shirt | `a1f3e038` | `44e21c90` | Police | **PS5** |
| Lucia | Police vest | `24fa27f3` | `44e21c90` | Police | **PS5** |
| Lucia | Ripped black jeans | `bc6fec64` | `44e21c90` | Police | **PS5** |
| Lucia | Sunglasses | `bc3515b9` | `44e21c90` | Police | **PS5** |
| Lucia | Choker | `5981b546` | `44e21c90` | Stripper | **PS5** |
| Lucia | Fishnet sleeves | `11a1bdcf` | `44e21c90` | Stripper | **PS5** |
| Lucia | Underbust corset | `f00d49e6` | `44e21c90` | Stripper | **PS5** |
| Lucia | Thigh-high boots | `5fbc5b9f` | `44e21c90` | Stripper, Colossus | **PS5** |
| Lucia, Jason | Cape | `bdfb6b05` | `44e21c90` | Costume Party, Colossus | **PS5** |
| Lucia, Jason | Yellow waist bag | `bb95c020` | `44e21c90` | Costume Party, Colossus | **PS5** |

## What Saved Outfits takes off, and the car trunk (1.53.0)

- **PS5** (owner, 6 Dec 2026): eight story outfits and four Tryhard and modded looks, worn from Wardrobe > Saved Outfits.
  Clothes, glasses (The Cartel Heist's sunglasses, VCIA Takedown's glasses) and caps (Gone Fishing) stayed on. Every mask
  came off: Lucia's 1 Hole Ski Mask `44f79a15` and Creepy Woman Mask `7b4ab8f2` (both at the mask slot, `headwear_03`,
  `31ef8d0c`) and Jason's black surgical mask `6fa0a94b`. So the community's "masks, armour, eyewear and hats vanish" is
  right for masks; eyewear and caps stayed here, armour wasn't in these outfits.
- **PS5** (owner, 3 Dec 2026, the notes on Diver, Jumpsuit and The Cartel Heist): worn from a car trunk, the diving mask and
  air tank, the full respirator and the skull bandana stayed on. A player (Discord, 6 Dec 2026) found a mascot costume's
  head came off even from the trunk.
- **Save:** the saved-outfit slots and the trunk. Each save has ten `character_player_outfit_saved_001` to `_010` rows per
  character in the wardrobe (list 4, slot `slotid_loadout_0_kit_looks` `2d09b655`, parent `slotid_wardrobe`), with the same
  values in every save. In 72 saves (the owner's console backups of 2 to 6 Dec among them) no row of them is anywhere else,
  nothing refers to their GUIDs, no other section has outfit kits, `slotid_loadout_1..11_*` and `slotid_trunk_*` names
  appear nowhere, and no list of up to five appears. **Not known:** where the game keeps an outfit added to a trunk. None
  of these saves seems to hold one. Save Garage therefore can't put an outfit in a trunk; it names the pieces Saved
  Outfits takes off (`outfits.trunk_piece`) and tells the player to add the outfit to a trunk in the game.
- **PS5:** Jason's All-black tryhard (Hoxxoh Hoodie `dab21d5b` in `base`, cargos, boots, hockey mask) wasn't listed at all,
  while his other new outfit in the same save (same cargos and boots, no hoodie) was. Every pullover hoodie in the game's
  outfit data and in every game-written save is worn `hooddown` or `hoodup`, never `base`. **Guess** (the r3 round tests
  it): the `base` hoodie hid the outfit. `equip.no_base` now keeps `base` from any kind of garment the game never wears
  that way.
- **PS5:** Lucia's Eris Elite Unitard `ec27a5ec` (`garment_s01_fullbodybodysuit_fr1_000_008`) shows as a camo bodysuit, not
  black as its name says.

## Other characters' costume pieces to try on (1.53.1 and 1.54.0, experimental)

- **What they are:** garments whose model is made for Jason's body (`mr1`) or Lucia's (`fr1`) that only other
  characters wear in the game. GTA VI Explorer's clothes data lists every kit (item id) of a garment model and marks the
  ones in Jason's or Lucia's own wardrobe; these are listed for other characters only, and none is in the game's item
  database (`gamewardrobeitems.GAME_ITEMS`). 1.53.1 offered one, the Costume Bondage suit `c98f25b5`. 1.54.0 adds 76
  more (`engine/tryonpieces.py`, 53 for Jason and 23 for Lucia): the Mascot costume's suit in orange `408405aa` and pink
  `6515cecd`, its head in orange `c69879c5`, its gloves, shoes and tail in other colours, an eagle `764295ab` and a cat
  `f253ef95` mascot head, an animal onesie `ae55c064` and `83350801` (the model number of Lucia's Peewees x Mr Enigma
  Onesie, on Jason's body), an animal bodysuit `1a63cd8e`, rabbit, werewolf, bird, animal head, zombie, gimp and
  caricature masks, antlers, the Merman's tail `8a8f4553` and shells `13275913`, bunny masquerade masks (`0bd741ce`
  Jason, `7f442986` Lucia), firefighter coats, trousers and helmets, a flight suit, a wetsuit, lab coats, scrubs tops,
  a maid's dress `38a6b07a`, demon horns, claws and a strap top, a bondage harness, a lingerie teddy and a nightgown.
- **The ids:** from GTA VI Explorer. 45 are joaat-checked against an internal name of the pattern
  `garment_<model>_<set>_<colour>`, the pattern of the Mascot outfit's own pieces (`garment_costumeanimal_mr1_004_003_006`
  is `6df7e091`), tried against the ids of the same model only (a name tried against every id of every model gave one
  false match, `garment_capehero_mr1_000_001_013` and a cap of Lucia's, so that cape is left out).
- **Not found:** Lucia's animal masks (bird, werewolf, rabbit, gorilla, dogs and cats: `masksnovelty_fr1_043` to `_070`)
  and Jason's mouse mascot head (`masksnovelty_mr1_074`) have a model but no kit in any wardrobe, so no item id: not
  offered. No mascot suit, tail or animal head has a kit for Lucia's body.
- **How they are written:** never added to a wardrobe; an outfit holding one is saved only with the outfit's "Allow
  pieces the game hasn't given" (`unwritten_garment`), as any piece added by code, and on the other character it is
  refused (`not_compatible`). The game drops ids from other characters' wardrobes, so a piece may not stay on. **Not
  tested on a PS5.**
- **Masks and the trunk:** the masks among them get the car trunk tip any mask gets (`outfits.TRUNK_COSTUME`); the
  mascot heads don't, as a mascot costume's head came off for a player even from a trunk.
- **Costume looks (1.54.0):** ready-made looks with these pieces under Ready-made outfits (`engine/moddedlooks.py`, group
  `costume`): an orange, a pink cat and an eagle mascot, a bunny and a reindeer onesie, a werewolf, a merman, a
  firefighter, a pilot, a doctor and a demon for Jason; a bunny onesie, a party animal, a onesie with fun shades, a
  masquerade bunny, a little devil, a maid, a firefighter and a doctor for Lucia.

## Still open

- A way to add a piece like the black mask, the gloves or costume boots to the **wardrobe**, so that it can be worn with anything. The row alone isn't enough. Whether there is a list of allowed items anywhere
  in the save isn't known, and the game's own data may be the only place.
- Whether the gloves of a saved outfit stay on when the player changes the trousers or shoes afterwards. A vest put on over a saved outfit leaves the other pieces on (**Save**).
- Whether an outfit with `d63d6549` shows now that its unlock state is 15.
- The meaning of the record's flag, and the state words listed above as not found.

## Lucia's bunny pyjamas (offered in 1.50.0, tested on a PS5)

Asked for more than once. Four builds were hidden from Saved Outfits on a PS5. Since 1.50.0 the game's own outfit data
gives the outfit itself, and Save Garage offers it built from that, as "Overnight Charges (bunny pyjamas)".

- **Save:** a user's save (a GarlicSaves website decrypt) has them in one of Lucia's game slots, `ebb951c3`, not a saved-outfit slot: no name, flag 0,
  five kits, all at `44e21c90` (base): the chain bracelet `6539db49`, the hoop earrings `4f4a1246`, the casual shorts `eb09bc87`, the sports socks
  `12510f45` and the crewneck T-shirt `0db60faf`. Whether an editor touched that save before isn't known.
- **Save:** the game's preset outfit "Breaking and Entering Vol II 000", captured with the Leonida mod menu (game slot `ca6379ea`), has the same five
  and the hair `c3705dc9`, under the label `e5de4b4d` ("Overnight Charges").
- **PS5:** four Outfit Studio builds were hidden from Saved Outfits (3 Dec 2026): all six pieces, and three splits each without one of the shorts,
  the T-shirt and the socks. Every build had the bracelet, the earrings and the hair `c3705dc9`, and the label `e5de4b4d`.
- **Save:** none of these hashes is in a saved-outfit slot of any save here, and the shorts and the T-shirt have never been seen as wardrobe items in a
  game-written save.
- **Game data (1.50.0):** the pyjamas are Lucia's outfit 217, id `fe59f3f4`. In her wardrobe definition (the variation the game keeps for each
  outfit, which is what a saved outfit's record copies: her PS5-tested Mall Rats is variation `487d0965`, kit for kit and state for state, less a
  hair colour item) it holds seven items, all at `base`: the bracelet, the earrings, the hair `c3705dc9`, a hair colour item `afa8b4c2`, the shorts,
  the socks and the T-shirt. So the five garments of the user's record are the game's own, in the game's states. The ped look of outfit 217 also
  lists the balcony bra `49400ca6`, but that is Lucia's base underwear (in 255 of her 272 looks) and not in the wardrobe definition, as in no
  saved outfit here.

**What is different now:** the outfit Save Garage offers (`l-bunny-pyjamas-game`, built by `tools/gen_gamewardrobe.py`) is the wardrobe
definition's five garments in its order and states, without the hair and its colour: the user's `ebb951c3` record, garment for garment, which is
step 1 of the plan below. Every hidden build had the hair; this one doesn't. Nothing else differs from the first hidden build (same five garments,
same states, same label), so the hair is the one thing this tests. The hair alone is an unlikely culprit (six PS5-tested outfits of Lucia's carry
it), which is why the plan goes on.

**Tested on a PS5 (5 Dec 2026):** this build, written from the page's Saved outfits, is listed as Overnight Charges and
Lucia can wear it, so the pyjamas are done. The hair is the one thing it doesn't share with the first hidden build. The plan below was the way on
if it had been hidden too.

The plan, in the order it would have been tested:

1. This build, from the page (Saved outfits). If it shows, the pyjamas are done.
2. If it's hidden too, the same five under the generic "Outfit" label `cbe62f7c` (the label is the other thing all four hidden builds shared).
3. Then one build per piece: the bracelet and earrings with only `eb09bc87`, with only `12510f45`, and with only `0db60faf`. That shows which
   piece hides it, and whether a hiding piece needs to be a wardrobe item first (an inventory row at unlock state 15).

## Police uniforms (1.50.0, from the game's own data)

Asked for on Discord (mr_bird.: badges, belts, holsters, hats). What the game's data holds, read from the owner's copy:

- **Game data (models):** both player bodies have police badge, duty belt, waist and shoulder holster, uniform cap and
  SWAT armour models (fr1 for Lucia, mr1 for Jason); Lucia also a dress uniform, Jason police and SWAT patches.
- **Game data (items):** a model is only something Save Garage can add once the game gives it an item id (the hash a
  save holds). Of the police pieces, the player's own story outfits give item ids only to: Jason's uniform cap
  `c8d69f59`, duty belt `03b49e0f` and duty shirt `24323a74` (his outfit 43), the police cap `ac6b0b9b` of his sheriff
  looks (184, 185, 214), another uniform cap `24c25467` (outfit 56, with the VCIA polo), and SWAT, military and police
  armour pieces of both. No badge, holster or patch is worn in any of their outfits, and none of those names hashes to
  an item id in the shop swatch table, the wardrobe definitions or any save here, so they can't be added.
- **Save:** none of these pieces is a wardrobe row in any of the 34 game-written saves read again for 1.50.0. They are
  costume pieces the game wears in outfits; the duty shirt `9319f3ea` (another colour) is the one police piece the
  catalogue had.
- **What 1.50.0 adds** (tag `gamedata`, `tools/gen_gamewardrobe.py`): Jason's uniform cap, police cap and duty shirt.
  Their slot is the one every catalogue garment on the same drawing layer of the game's looks has (hats `a037e99f`,
  42 of 42; tops `f3c4b861`, 11 of 11). Not added: the belt (its layer has no catalogue garment, so its slot isn't
  known), the armour (it sits on the armour vest's layer; vests can hide an outfit), `24c25467` (no name yet).
- **Jason's Police outfit:** the game's own police outfit for Jason (43, `e9687b60`) is the bundled "Police"
  (`j-fd375f91`) kit for kit and state for state, so it is offered already; the generator checks they stay the same.
  His PS5-tested sheriff Police (`j-ca6379ea-ps5`) is the game's outfits 184 and 185 without the gloves `7b3dc03d`.
- **Lucia:** her story outfits hold no police piece but armour, so nothing is added for her; her two Police outfits stay
  as they are.

**1.51.0, asked again on Discord (badges `ca4d6caf`, `fdc89d8e`, `6b884fd5` and belt `4f4f8767`, "all mr1"):** those four
hashes are model (drawable) names, not item ids: `badgehighwaypatrolsheriff_mr1_000_shirt_ws00_full`,
`badgepoliceofficer_mr1_003_shirt_ws00_full`, `badgepoliceofficer_mr1_001_shirt_ws02_full` and
`beltattachmentpolice_mr1_000_regular_ws00_full` (gta6-hash-database). A save holds item ids, so a model hash can't be
added or equipped. Checked again for 1.51.0:

- **Belt:** its model is the duty belt `03b49e0f` (`garment_beltattachmentpolice_mr1_000_002_001`, Jason's story outfit
  parts). That item is Jason's, PS5-tested, named "Police duty belt", and worn in the bundled Police outfit
  (`j-fd375f91`), which the Outfit editor can also put in a slot. It still isn't a wardrobe item: its drawing layer
  (`db8e40fc`) has no catalogue garment, so its wardrobe slot isn't known.
- **Badges:** no item id. None of the badge models (police officer 001 to 003, highway patrol and sheriff 000 and 001,
  police generic 000 to 005, all mr1) gives an item id under `garment_<model>_<NNN>_<NNN>` or `garment_s01_<model>_<NNN>`
  (000 to 015 each) that is in the shop swatch table, the story outfit parts or the catalogue; no story outfit of
  Jason's wears one. They are drawn on the shirt (`_shirt_` in the model name), so they probably come with a duty shirt
  model rather than as items of their own. Nothing to add.

PS5 test: add the three pieces to Jason, load, save in the game and load again: are they still in his wardrobe, and
does the cap show at the wardrobe's hats? If the game drops them, they stay usable in the Police outfits.

## Mall Rats gloves for Jason (1.50.0, research: nothing to add yet)

Asked for on Discord (vaisaopauloo4674). What the game's own data and the saves show:

- **Game data:** Lucia's Mall Rats gloves `cfec6b4a` are the sports glove model `000` of her body (her outfit 208,
  `487d0965`, the boiler suit; its wardrobe definition is her PS5-tested Mall Rats outfit kit for kit, gloves worn
  in state `4c281f72`). Jason's body has the same glove model (`000`, in the game's model list), but none of his 232
  outfits wears it, and no item id for it was found: not in the shop swatch table, his wardrobe definitions or any save
  here. So there is no Jason item to add.
- **Game data:** the sports gloves Jason does wear are model `001`: black `be0ca13f` (outfits 137 and 183), blue
  `caae4e2b` (138, 148) and white `994934ad` (229). His outfit 183 (`df2a68ca`) is his own boiler suit look with
  sports gloves: canvas shoes `5f119040`, boiler suit `7354430c` and `be0ca13f` worn `gloves_alt`. Whether it is his
  Mall Rats look isn't known: the data doesn't name its outfits.
- **PS5:** `be0ca13f` added as a wardrobe row was dropped by the game at the next save (the table above), and his
  sports gloves `d63d6549` hid a whole saved outfit, so a wardrobe item won't do.
- **Not offered:** a ready-made outfit from his outfit 183 was built (tools/gen_gamewardrobe.py can make it), but its
  boiler suit `7354430c` has no name Save Garage can show (no internal name hashes to it), so it isn't shipped.

What would settle it: on a PS5, a saved outfit for Jason with `be0ca13f` (state `gloves_alt`, `30f6ae8b`) and a boiler
suit he owns. If it shows, the outfit can be offered; if it's hidden, Jason's sports gloves can't be worn from a saved
outfit either.

## Pieces whose way of wearing isn't known (1.51.0)

Some catalogue pieces have no StateName in any outfit the game wrote: the page marks them "Not tested yet". On the
synthetic test save (bundled outfits only) that is 912 of Lucia's and 983 of Jason's; on the owner's `saves-0002`, 883
and 898. Where else a state can come from:

- **Game data:** the game's own wardrobe definitions (`sixng ped-variations`, the record a saved outfit copies) give
  every item of the game's outfits with the state it is worn in. `tools/gen_wearstates.py` keeps, per catalogue item,
  the item's own states ('item') or those of the other colours of its model ('model' when they agree and share one
  drawing, 'mixed' otherwise), in `engine/wearstates.py`.
- **Checked against saves:** across 18 game-written saves and the bundled outfits, 78 of 79 items worn there were worn in
  a state the game data gives the item (the other is the SWAT boots, guessed BASE, where the data says `1e2f0834`), and
  11 of 12 'model' states were the item's own (the other: sneakers worn `1e2f0834`, the model's other colours `base`).
- **Slot only:** a slot's usual state says nothing about one piece (shoes are worn both `base` and `1e2f0834`), so it
  isn't used.
- **No source:** the garment presets (`pedgarmentpresets_v2`) hold colours, not states; `clothing_story_outfit_parts.tsv`
  has no state column.

What that gives for the synthetic save's untested pieces:

| Class | Lucia | Jason | Saved |
|---|---|---|---|
| Game data, the item itself | 33 | 68 | without a switch (its state) |
| Family in the game data, one state, one drawing | 179 | 317 | without a switch (that state) |
| Family in the game data, mixed states | 37 | 94 | only with the switch (the most used state) |
| Unknown | 663 | 504 | only with the switch (BASE) |

The switch is the Outfit editor's "Allow pieces with an untested way of wearing (experimental)" (per character,
`allowUntested`). A piece written that way is `untested_state` and shows "Untested: may not show in the game". The
pieces a PS5 showed hiding an outfit (`equip.HIDES`) stay refused.

**PS5 test plan** (each in its own empty outfit slot with pieces that are known to work, so a hidden outfit names one
piece; then save in the game, load, and look at Saved Outfits, wear it, and check the piece looks right):

1. Game data, the item: Lucia's zipped hoodie `0ded0891` (`47dd78c2`), tactical boots `07ade72b` (`1e2f0834`); Jason's
   casual cap `0ca46b36` (`hatcapbackwards`), casual shirt `14f5b874` (`d0e9dcbf`).
2. Family, one state: Lucia's logger boots `08e0ac6f` (`1e2f0834`), casual shirt `0300020b` (`d0e9dcbf`); Jason's
   bucket hat `02b7f402` (`774659a2`), casual shirt `06c0c6d0` (`3e73c25e`).
3. Family, mixed (switch on): Lucia's sneakers `1ef251f7` (`1e2f0834`) and `102f2d2e` (`base`); Jason's canvas shoes
   `06b160d5` (`1e2f0834`), casual shirt `01054c8c` (`d0e9dcbf`).
4. Unknown, BASE (switch on): Lucia's sneakers `0099f1ef`, chain necklace `058d22f6`; Jason's track pants `0100faef`,
   casual cap `03800c02`, sneakers `00a7773d`.

If a class-1 or class-2 piece hides its outfit, that class goes back behind the switch. If the unknown pieces at BASE
show, BASE can be offered for them by default at their slots; shoes are the likeliest to fail, being mostly worn
`1e2f0834`.

## Garments the game keeps that aren't in the item catalogue

These 183 garments have a wardrobe row in a save the game wrote, and were kept after loads and saves. They aren't in the 1.46.0 catalogue, and no version of
Save Garage used on that save could add them. So the game has them as items. The name in brackets is the model, where it is known.
`6ebe21f1` is a navy balaclava, `e05b6c78` a black one, `4cf4bbd6` a blue neck gaiter and `d27fd67a` a grey balaclava with a skull (pictures on GTA Fits, named by hash).

**Lucia**

| Slot (`slotid_wardrobe_…`) | Garments |
|---|---|
| `armor_torso` | `39fc8baa` (armortorsomilitary_fr1_000_regular_ws00_full), `4f08b5c2`, `5c535057`, `6ef3077f` |
| `eyewear` | `25ac7b5a`, `3c236fe2`, `4e434cb7`, `7496486e`, `7fcc43c0`, `815e5587` (shadeswrap_fr1_000_regular_ws00_full), `d9787a8d`, `efdd8fbd` |
| `footwear_02` | `08bbecea`, `0b8df001`, `12411621`, `240fdc5a`, `4b4336f3`, `58d69ca3`, `612a8e72`, `6947a9d2`, `6ffaf0ae`, `954a2a9f`, `b193aeb1`, `bb850b1e`, `bc56a0a0`, `cfb176b0`, `d59d86ae`, `d6c55241`, `dc3f3dc2`, `de39c9af`, `e54125f5` (bootswork_fr1_005_mid_fh_full), `f428b0cf` |
| `headwear_02` | `14987d5c`, `1e13dcf0`, `258122d1`, `5774cc7b`, `73fd66aa`, `80c75958`, `8664857e`, `9305fdd5`, `938996b3`, `b236265b`, `bd5cd82e`, `cc4bf060`, `e707e756`, `e7cf39d5`, `fcd1fabb` |
| `headwear_03` | `4cf4bbd6`, `bd66c7fb`, `d27fd67a`, `e1df5ac9`, `e8b29e92` |
| `lower_layer_02` | `3586bd24`, `53ad3617`, `5a6acbe2`, `733d559a`, `9eb28155`, `ca9c200b`, `d0e80102`, `d5e0af6b`, `edbd3931`, `fbfee65e`, `fdce7ad1` |
| `necklace` | `2c072dcd` |
| `piercing` | `2b393269`, `6692140d`, `70c2d513` |
| `undergarments_lower` | `7d8094c9` |
| `undergarments_upper` | `02dad88b`, `5b16a815`, `69e4c5b1`, `6d3b06ac`, `8da08c26`, `a4543a8f` |
| `upper_layer_02` | `19f15707`, `283af39a` (tanktopcropped_fr1_006_slim_un_full), `32682a74`, `59a572b5`, `649e5723`, `821f49e1`, `93dded5e`, `a23f0e0b` (tanktopcropped_fr1_006_slim_un_full), `a901b152`, `ba7d5449`, `de507221` |
| `upper_layer_03` | `f92f9309` |
| `upper_layer_05` | `70f18a4e` |
| `upper_layer_06` | `0263cef9` (jacketbiker_fr1_000_regular_o_hl_long_full), `283dec85`, `4ddb4aae`, `5f672835`, `8f23675e`, `a69ccbb3`, `ecac0e87` |
| `wristwear_left` | `9c5e55c1`, `bdb599d7`, `cf773d5a`, `d7054be6`, `d939cf7f`, `e78a6c20` |
| `wristwear_right` | `b0e82355` |

**Jason**

| Slot (`slotid_wardrobe_…`) | Garments |
|---|---|
| `armor_torso` | `c07229a3` |
| `eyewear` | `3ab3994d`, `76f4540d`, `826d3d7e`, `834b74ff`, `872c1332`, `a5e39e52`, `a65612ff`, `a686d402` (garment_s01_shadessafety_mr1_000_003), `a74e8b90` |
| `footwear_02` | `04aadddd`, `257cc9f8`, `2c8d2d5e`, `3ec92954`, `58ebb0d5`, `5a932d17`, `64c3dc17`, `732d78ea`, `7d943a92`, `8cd5d915`, `99eff349`, `ab749652`, `b54ee74d`, `bf3bb660`, `c00a5ff5`, `c38edb6b`, `c736956b`, `e3520c51`, `f5ca6141` |
| `headwear_02` | `4bfbc724`, `8fc917c1`, `a630830f`, `ab90f689`, `b355deda`, `dbc1afb1`, `f6058661`, `fda37374`, `ffffb43e` |
| `headwear_03` | `6ebe21f1`, `8bbbbc6c`, `b751136e`, `b7f214dc`, `e05b6c78`, `ea6079b8` |
| `lower_layer_02` | `281621fb`, `439808f0`, `58015ebe`, `5c33deb0`, `7f99a45f`, `86a2df13`, `97ef550e`, `a322d711` |
| `necklace` | `8214c3f7` |
| `piercing` | `1106ef81` |
| `upper_layer_02` | `39f52873`, `683ea5c5`, `7291d2f9`, `9dc5e49b`, `a60049e7`, `ac9d3dc1`, `c87b2d07` |
| `upper_layer_03` | `29bb85ee` |
| `upper_layer_05` | `7b8e374a`, `8ed95de0` |
| `upper_layer_06` | `115b67fe`, `17eee6fa`, `2e9d4408`, `2fd6e3fd`, `48a16160`, `5dcc8baa`, `6efa889c`, `78f64337`, `86a0445f`, `e8475d70`, `f8c83f3b` |
| `wristwear_left` | `0e9a1195`, `47af03c2`, `55701e08`, `5d752f4e`, `aa794955`, `bd0d6d41` |
| `wristwear_right` | `b149efbd` |
