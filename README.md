# Story Pilot · Save editor fork

Story Pilot is an unofficial modified version of Save Garage 1.69.1. NotHGM does not make, review or support this fork.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

[Original project's support page](https://savegarage.dev/support) · [Upstream documentation](https://github.com/NotHGM/save-garage) · [License](LICENSE) · [Notices](NOTICE)

Mission selection and recovery integration by [Dimos11](https://github.com/Dimos11).

## What changed

The local Missions page can move an open story save forward or backward. It lists 97 main missions and enables 93 mapped targets. It checks that the requested mission appears in the saved story flow before returning an edit. It distinguishes available missions from the next incomplete record. The export updates both the text label and the game's numeric menu index. Where the exact index is unknown, the game may list a completed milestone.

Donnie's Drop, Moses, Daily Driver and the later recovery stage of Dubious Provenance remain unavailable. This is experimental. A saved offer does not guarantee a playable marker, a phone call or all prerequisites. Skips may miss rewards, rewinds may leave later events active, and entering a restricted area can produce a wanted level. The story planner takes the default ending branch. What's in the Bag? uses the Chapter 2 starting position.

## Local setup

This is a source change set for the root of the upstream 1.69.1 checkout. It needs the unchanged upstream files. Use the original local Python development setup with desktop Python including Tk, and Node.js 24 or newer available on PATH. The mission planner runs locally. No public game data, save backups, platform keys, binaries or installers are included with these changes.

1. Open `tools/mission_setup.pyw` using Python. Choose **Import story graph**. Select a compatible local `storyflow.json` or a saved HTML copy of [the upstream editor](https://vicehook.com/save-editor/editor.html) you are authorized to use. The importer reads the embedded STORYFLOW object as text. It never runs the page.
2. For prison recovery, choose **Import recovery checkpoints**. Include a clean Gone Fishing save with Gear Up available and no side progress. Supported inputs include decrypted JSAV, an ASAV container or a PC profile ZIP. For containers, select your own compatible keys file when prompted. The selected keys are read locally. Reimporting replaces your private checkpoint collection.
3. Restart the local editor. Open a copy of a save and select **Missions → Choose a mission**. Review the warning, prepare the mission and export to an unused slot. Keep your original backup outside the game folder.

Normal mission edits retain inventory, money, vehicles and side records. Prison recovery rebuilds the world using the local Gone Fishing checkpoint, preserving inventory and money but replacing other world progress. The separate checkpoint transfer options describe what they replace. A full checkpoint transfer replaces the save contents in the edited copy.

Local import data goes under `data/mission-planner/`. Keep that directory private. Never publish personal saves, profile folders, keys, tokens, game-derived data or backups. The optional checkpoint library and its tests use private local fixtures. Automated checks are file-level checks. These changes have not been tested on a physical console.

## Credits and distribution

Modified on 26 December 2026 for direct mission selection, recovery, local data setup and menu labels. Save Garage's source license and additional terms remain in effect. See [CREDITS.md](CREDITS.md). The story planner adapts [Ethan Aldrich's gta6-save-editor](https://github.com/0x000NULL/gta6-save-editor) under its [MIT license](engine/storygraph/LICENSE). Game-derived story data is separate from that code.

This fork targets local source use. Its own web interface uses the Story Pilot name and logo. The upstream desktop packaging, signing and automatic release infrastructure are outside this change set. Do not publish those builds as Story Pilot without replacing upstream branding, updater and release configuration. Do not use the upstream project's name to solicit payments.
