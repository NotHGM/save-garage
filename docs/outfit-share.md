# Outfit share codes and outfit files

Save Garage 1.52.0 shares one saved outfit as a short **code** to paste in a chat, or one or more outfits as a small
**file**. The Outfit editor and Saved outfits have a Share button on each outfit (Copy code, Download file), and the
Outfit editor has Import a shared outfit. Everything is self-contained: no server, no network.

The page writes codes and files with `ui/outfitshare.js`; the engine reads them with `engine/outfitshare.py`
(`POST /api/outfit-editor/import`, [API.md](API.md)). Both follow this page and are tested against each other
(`tests/test_outfit_share.py`).

## What an outfit is

A saved outfit in the save is a record of one of the character's 11 outfit slots:

| Field     | Meaning |
|-----------|---------|
| character | `lucia` or `jason`. Their clothes don't fit each other, so an outfit is only ever imported onto its own character. |
| label     | The outfit's name (`WardrobeName`): a hash of a game text label, 8 hex digits, for example `cbe62f7c` ("Outfit"). |
| flag      | A small number the game keeps with each outfit (`$0xd690d968`), 0 to 999, usually 0. |
| kits      | The garments: up to 60 pairs of `[garment hash, StateName hash]`, each 8 hex digits. The StateName is how the piece is worn (`44e21c90` is "base"). |

The slot itself isn't shared: the person importing picks it.

## The code

```
SG1-L-<base64url>     Lucia
SG1-J-<base64url>     Jason
```

`SG1` is the version. The rest is base64url (RFC 4648 section 5, `A-Z a-z 0-9 - _`, no `=` padding) of this
big-endian binary:

| Bytes        | Field |
|--------------|-------|
| 4            | label |
| 2            | flag (0-999) |
| 1            | `nstates`: how many different StateNames follow (0-60) |
| 4 x nstates  | the StateNames, each once |
| 1            | `nkits` (0-60) |
| 5 x nkits    | each garment: its hash (4 bytes) and the index of its StateName in the list above (1 byte) |
| 4            | CRC-32 (the zlib / PNG polynomial) of the ASCII text `SG1` plus the character letter (`L` or `J`) plus every byte above |

A StateName is stored once, so a 60-garment outfit is at most 552 bytes, 742 characters: well under Discord's
2,000-character limit. Garment hashes are random, so compression wouldn't make codes shorter, and there is none.

Example (Lucia, two garments, named "Outfit"):

```
SG1-L-y-YvfAAAAUTiHJACXWG6WwDrKGmPAKUKekY
```

Reading a code:

- The code is found in what was pasted (1.54.0): from `SG<number>-<letter>-` on (not inside a link or a word), its
  characters and the spaces and line breaks inside it, up to anything else. So a whole chat message ("Tactical PJ's" on
  one line, "Code: SG1-L-..." on the next), bold, underline, spoiler, strike-through and quote markdown, backticks and
  quotes, a full stop after it, a phone's dashes and invisible characters all read. Words on the line after the code are
  tried without and with each next piece; the CRC decides which is the code. More than 1,000 characters is
  `share_too_long`.
- Not `SG<number>-<letter>-...` is `share_not_code`; another version than 1 is `share_version`.
- A character outside base64url, a length base64 can't have, a way of writing the bytes that isn't the one base64url
  gives, or a CRC that doesn't match is `share_checksum`. The CRC covers the version and the character too, so a typo
  anywhere, or a `J` changed to an `L`, is caught.
- Once the CRC matches, anything that isn't exactly the layout above (bytes missing or left over, more than 60
  StateNames or garments, a StateName index out of range, a 0 hash, a garment twice, garments without a name, a flag
  on an outfit without garments, a flag over 999) is `share_bad_code`.

## The file

A UTF-8 JSON file, named `<something>.sgoutfit.json`, of at most 256 KB:

```json
{
  "format": "save-garage-outfits",
  "version": 1,
  "outfits": [
    {
      "character": "lucia",
      "label": "cbe62f7c",
      "flag": 0,
      "kits": [["5d61ba5b", "44e21c90"], ["eb28698f", "44e21c90"]],
      "name": "Outfit",
      "pieces": {"5d61ba5b": "Fishnet Tights (Black)"}
    }
  ]
}
```

- `outfits`: 1 to 50 outfits (a whole wardrobe pack, both characters, may be one file).
- `character`, `label` and `kits` are required; `flag` is 0 when left out.
- `name` (the outfit's name as the sender saw it) and `pieces` (garment names) are optional and only for people
  reading the file: plain text, at most 100 characters, no control characters or angle brackets. Each key of
  `pieces` must be a garment of that outfit. Save Garage shows its own names for the pieces when it imports.
- Any other field, at the top or in an outfit, makes the file `share_bad_file`; another `version` is `share_version`;
  more than 50 outfits or 256 KB is `share_too_big`. Hashes are exactly 8 hex digits (no `0x`).
- The Outfit editor's earlier single-outfit export (`"format": "save-garage-outfit"`, version 1, from 1.51.0) is read too.

## Importing

A code or a file comes from someone else, so it never goes into a save directly:

1. It is read as above, in the page and again in the engine.
2. The page shows the outfit: the pieces with their names, in 3D where the models are, and what the Outfit editor's
   check says about each piece in this save.
3. An outfit for the other character is refused with a plain message and a button to switch character.
4. The player picks the outfit slot (never the one being worn). The outfit goes into the Outfit editor's draft for
   that slot, the same path as building it by hand: the same check (the other character's pieces, pieces the
   character doesn't own and can't be given, costume pieces outside their game outfit, garments or StateNames or
   names the game hasn't written, pieces a PS5 showed hiding an outfit, two pieces at one body slot), the same
   per-outfit "allow" switches, Undo, and Save outfit. Pieces the wardrobe can take that the character lacks are added
   when the outfit is saved, as the editor does.

5. The code's flag and name are the sharer's own slot's (1.54.0): a flag only that slot has, a name only that save
   uses. The check refuses them in another save (`unverified_flag`, `bad_label`), so the import puts them right for
   the slot it goes into: the flag stays when it is 0 or the slot's own, else 0; the name stays when this save lists it
   for the character, else the game's "Outfit" (`cbe62f7c`). The page says when it does. The garments and their
   StateNames are never changed.
6. Pieces the character can't be given as wardrobe items (costume pieces, other outfits' pieces) go in only with the
   outfit's "Allow pieces the game hasn't given" switch. When the outfit's pieces need it, the import turns it on for
   that outfit and names the pieces (1.54.0); the player can turn it off. Pieces worn in a way this save hasn't shown
   get the character's "Also save untested ways of wearing a piece" switch right in the import.

Whether a StateName or a name is one the game writes for this character depends on the save it goes into, so that is
the editor's check (`bad_state`, `bad_label`, `unknown_state`, `unknown_label`), not the code's.
