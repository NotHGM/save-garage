# Credits

Save Garage is licensed under the GNU General Public License v3.0 (see [LICENSE](LICENSE)).

## Based on

- **gta6-save-editor** by CoreyLyu76, GPL-3.0 (https://github.com/CoreyLyu76/gta6-save-editor).
  Save Garage started from its version 0.2.0: the local service, the money editor (`engine/money.py`) and the
  GarlicSaves client (`engine/garlic.py`).
- **GarlicTransfer** by earthonion, GPL-3.0 (https://github.com/earthonion/GarlicTransfer).
  The PS5 Data Transfer code in `vendor/poc` comes from its version 0.3.7. See [vendor/README.md](vendor/README.md)
  for the changes. The GarlicSaves sign-in (`Garlic.sign_in` in `engine/garlic.py`) is adapted from the device
  authorisation flow of its version 0.4.0 (`electron/device_auth.cjs`): the same two requests and the same pace,
  rewritten in Python, with stricter checks of every field GarlicSaves answers, the code's own expiry, a slower pace when
  GarlicSaves asks for one, and its own installation name ("Save Garage").
- **GTA-VI-61-CheatCodes-Unlocker** (formerly GTA-VI-Early-Cheats) by EizoVoid, GPL-3.0
  (https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker).
  Unlocking the 61 story cheats (`engine/cheatdata.py`, `challenges.apply_cheats`) uses its mapping of each cheat to
  its unlock entry, challenge tracker and button sequence (cheats.csv at commit 69df6155), and its finding that the
  story unlock marker lets the cheats be used before the story ends. EizoVoid tested the unlock on a PS5.
- **Neon Tide** by NeonTideVI, GPL-3.0 (https://github.com/NeonTideVI/neon-tide).
  Adapted for the $2,000,000 4-box checking layout (`engine/money.py`), muscle mass (`$0x98a91935`) and
  lean physique reset (`engine/levels.py`), criminal profile level/progress & Professional preset (`engine/player.py`),
  pocket meds Zombix & Adrenaline (`engine/savedit.py`), 13 additional Fog of War cell hashes (`engine/fogdata.py`),
  and 143 native stock vehicle builds (`engine/vehicledata.py`, `engine/vehicle_editor.py`).
- **ViceHex** by spk-c, GPL-3.0 (https://github.com/spk-c/ViceHex).
  Adapted for bed-stash detection (`engine/stash.py`), filling existing empty checking boxes
  (`engine/emptybank.py`), missing ordinary ammo insertion (`engine/ammo_add.py`), and bounded vehicle block parsing
  and CRC32 record editing (`engine/vehicle_blocks.py`, `engine/vehicle_editor.py`).
- **GTA6-SaveEditor** by marcleon07, GPL-3.0 (https://github.com/marcleon07/GTA6-SaveEditor).
  Inspired the Lucia ↔ Jason weapon inventory subtree cloning in `engine/guns.py`.
- **gta-vi-save-tools** by Twiggy4K, MIT (https://github.com/Twiggy4K/gta-vi-save-tools).
  Public format observations for bed-stash storage and combined stat mirrors (`docs/STASH-RESEARCH.md`).
- **gta6-hash-database** by NotHGM, MIT (https://github.com/NotHGM/gta6-hash-database).
  Verified GTA VI story mission, Strangers & Freaks side mission, optional task, section, and JSON key hash tables
  (`data/save/missions_and_tasks.tsv`, `data/save/stat_owners.tsv`, `data/save/sections.tsv`, `data/save/json_keys.tsv`)
  used for `engine/missiondata.py`, `engine/missions.py`, and Safe Default story-section locks in `engine/checklist.py`.

## Contributors

The people who helped make Save Garage, as the app's Credits view and the README list them, with their pull requests
and issues.

- **HelloMoon-1**: PS5 Pro send-back support, the PS5 menu names in every language, and troubleshooting for players in
  China ([#10](https://github.com/NotHGM/save-garage/pull/10), [#14](https://github.com/NotHGM/save-garage/pull/14),
  [#18](https://github.com/NotHGM/save-garage/pull/18), [#23](https://github.com/NotHGM/save-garage/pull/23),
  [#35](https://github.com/NotHGM/save-garage/pull/35), [#31](https://github.com/NotHGM/save-garage/issues/31)).
- **ImNotTom**: the PS5 Pro findings behind the send-back fix ([#10](https://github.com/NotHGM/save-garage/pull/10)).
- **ShujiJaeger**: the strength, cardio and focus levels and the capacity bars
  ([HelloMoon-1/save-garage#4](https://github.com/HelloMoon-1/save-garage/issues/4),
  [#22](https://github.com/NotHGM/save-garage/pull/22)).
- **slaysohard** (on Discord): the fully unlocked save used to research garages, clothing, properties and the bank tier.

## Changes in Save Garage

Modified from the projects above, November 2026:

- New ammo and stats editing (`engine/savedit.py`, `engine/statnames.py`) and the matching API.
- New web interface and artwork (`ui/`, `assets/`, `tools/`).
- Optional access from other devices on the home network, with a client allow-list.
- Signing in to GarlicSaves with your own account (1.30.0), adapted from GarlicTransfer 0.4.0's device authorisation,
  in place of the shared worker key GarlicSaves has revoked.
- Renamed and rebranded; new default port 7283; comments translated to English.
- Sending back to consoles that ask for the newer console information and IPv6 data (1.31.0, GitHub issue #7),
  ported by HelloMoon-1 (pull request #10) from ImNotTom's findings on a PS5 Pro, and the help that names the
  network adapter when it has no IPv6 address (1.31.1, pull request #14), and the Windows adapter lookup without psutil
  with the launchers adding missing packages (1.31.2, pull request #18), both also by HelloMoon-1.
- Setting the strength, cardio and focus levels in both places the game keeps them (1.32.0), from ShujiJaeger's
  finding that the game reads them from ScriptCharacterPhysique (HelloMoon-1/save-garage issue #4).
- The four capacity bars (1.33.0, pull request #22): writing both attribute copies and the stats' points and rank
  together, and checking on a PS5 that 100 stays after the game saves, from ShujiJaeger.
- The send-back hint when the PS5 reconnects without opening the IPv6 data connection, the Windows firewall guide
  (docs/transfer-network.md) and trying another link-local address on a retry (1.33.0, pull request #23), by
  HelloMoon-1.
- 1.35.0: unlocking the 61 story cheats (engine and API), with EizoVoid's cheat mapping from
  GTA-VI-61-CheatCodes-Unlocker.
- A new interface design with GTA VI artwork, character cards, skill rings and weapon and vehicle pictures (see
  "Artwork, images, fonts and icons" below).
- **Additional features and fixes:**
  - Money engine upgraded to all 4 checking boxes ($2,000,000 spendable), dynamic money stat hash lookup, empty
    stack & extra non-stack checking row cleanup, same-cash-balance owner isolation, bed-stash support (`engine/stash.py`),
    and empty checking box filling (`engine/emptybank.py`).
  - Character & World fixes: Strength muscle-mass sync & lean physique reset (`engine/levels.py`), criminal profile
    level/progress + Professional preset & relationship level sync (`engine/player.py`), 735/889 Fog of War regions
    (`engine/fogdata.py`), and stricter validation/idempotency in `world.py` & `growth.py`.
  - Expanded Weapons, Ammo & Meds: 32 stock weapon recipes (18 verified + 14 experimental) plus Lucia ↔ Jason weapon
    subtree cloning (`engine/guns.py`, `engine/gundata.py`), missing ordinary ammo insertion (`engine/ammo_add.py`),
    additional ammo hashes (`ammo_launched_spear`, flashbang, molotov, etc.), and Zombix/Adrenaline pocket meds
    (`engine/savedit.py`).
  - Garage & Vehicle Editor (`engine/vehicle_blocks.py`, `engine/vehicledata.py`, `engine/vehicle_editor.py`,
    `GET /api/vehicles`, Garage tab): CRC32-verified license plate editing, headlight repair, condition/fuel reset,
    and adding 143 native stock vehicles.
  - Copy-edits, API, GarlicSaves outage handling, and UI fixes: auth guard on `/api/patch-many`, single-slot
    `/api/restore`, fine-grained `copyedits.py` fallback, clean `HTTP 5xx` (`GarlicUnavailable`) reporting,
    non-truncated job tracebacks, `POST /api/retry-decrypt` for already-downloaded PS5 sessions, and PyInstaller
    hidden-import completeness.
  - Two-mode mission & checklist handling (`engine/missiondata.py`, `engine/missions.py`, `engine/checklist.py`,
    `GET /api/missions`): Safe Default **"Post-Story 100% Checklist Only"** (non-story progression + 1-ULP 100.0%
    pause-menu counter with byte-for-byte lock on `ScriptFlow`, `NonInteractiveEvents` `0xf3401149`, `PersChars`,
    `ScriptHeist`, `ScriptContentPersistent`, and `ContentTags`) and Advanced **"Mission Flag Repair & Override"**
    (searchable 233-mission catalog from `NotHGM/gta6-hash-database`, paired checklist/radar-blip/sequential-gate sync,
    and mandatory main-story override confirmation).

## Research

- **slaysohard** (on Discord) provided a GTA VI save with nearly everything in the game unlocked: full garages with
  upgraded vehicles, every clothing item, all properties and the bank's top tier. Decrypting and studying it shows
  where the game keeps these, which is what editing them in Save Garage builds on.

## Services and assets

- **GarlicSaves** (https://garlicsaves.com) decrypts and re-encrypts saves and derives Data Transfer keys. Save
  Garage signs in to it with your own GarlicSaves account and sends the worker key GarlicSaves gives that sign-in.
- **psutil** by Giampaolo Rodola, BSD 3-Clause License (its licence is in the package): finds the IPv6 address of the
  network adapter a PS5 uses when it asks for IPv6 data.

## Artwork, images, fonts and icons

These are not covered by the GPL, which covers Save Garage's own code and drawings.

- **GTA VI artwork and game images are (c) Rockstar Games / Take-Two Interactive**, used in a fan-made tool. Save Garage
  is not made, approved or endorsed by Rockstar Games or Take-Two Interactive. The official artwork in `ui/art` comes
  from Rockstar Games' GTA VI website (https://www.rockstargames.com/VI), resized. The weapon and vehicle pictures in
  `ui/art/weapons` and `ui/art/vehicles` come from GTA Wiki (https://gta.wiki), resized; they show GTA VI and are used
  as fair use under the wiki's own tag for game images (the wiki's CC BY-NC-SA 3.0 licence covers its text, not these
  files). `ui/art/CREDITS.md` credits every image, with a link to its source and its uploader, and the app shows the
  same credits in its Credits view.
- **Archivo** (Omnibus-Type) and **Onest** (the Onest project authors) fonts, SIL Open Font License 1.1
  (`ui/fonts/Archivo-OFL.txt`, `ui/fonts/Onest-OFL.txt`).
- **Lucide** icons, ISC licence (`ui/icons-LICENSE.txt`). The GitHub mark is from Simple Icons, CC0.
- The Save Garage wordmark, the app icon and the gun and ammo icons were drawn for Save Garage. `tools/make_art.py`
  draws the scene of the README banner; it contains no game assets.
