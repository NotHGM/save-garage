# Save-Pilot-Implemented v1.0.0 Beta 4

This unofficial Windows x64 fork integrates the experimental mission picker with Save Garage 1.70.0. It is developed by Dimosthenis Vasilkaridis (Dimos11). NotHGM and the Save Garage maintainers do not maintain or support this release.

## What changed

The 1.70.0 update replaced the previous custom panel and its server handlers. Beta 4 restores **Choose a mission** in the Missions tab for local saves and eligible manual PS5 saves opened through Data Transfer. The portable build includes its own Python and Node.js runtimes. It keeps its own data folder and is updated separately.

## Using it

1. Extract the complete Windows ZIP and launch `Save-Pilot-Implemented.exe`. Leave its window open.
2. Keep a complete backup. Open a spare manual save, go to Missions and choose a target.
3. Review the warning, confirm you have a backup and click **Prepare mission**. Review the resulting copy before sending anything to a console.

## Limits

93 targets are mapped. Some switches can leave missing prerequisites, dialogue, rewards or map markers. See MISSION-LIMITATIONS.md for reported failures. The PS5 picker excludes autosaves, prison recovery and checkpoint replacement. A successful read-back does not guarantee that the mission will start or finish. Beta 4 has not been playtested on a console.

This release contains the full picker. The narrower Python-only Protective Custody proposal is separate.

The archive includes license notices and source for the fork launcher. See CREDITS.md and NOTICE for attribution and additional terms.