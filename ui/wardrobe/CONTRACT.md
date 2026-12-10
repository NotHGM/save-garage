# New Wardrobe (3D editor): the contract between lanes

Contract version 1 (branch wardrobe-base-157, off save-garage main 1a6d9283). Design spec:
dev_scratch/research/wardrobe3d/01-ux-spec.md in the outer repo (section 3 is the UX, section 4 the lanes). This file
says how the pieces fit. If code and this file disagree, this file wins until it is amended (see "Changing the
contract"). The machine-readable block at the end is what tests/test_wardrobe3d_contract.py checks.

## 0. Rules for every lane (repeat them in every brief)

1. Clean room. Never name, credit or link any reference website or product (dress-up sites or others) anywhere: code,
   comments, UI text, commit messages, file names, release notes, tests. Never copy their assets, images, models,
   renders, text, tag lists, preset names or data. Every model, picture and name comes from our own export
   (savegarage.dev/assets3d) and our own engine data. Mood, backdrop, tag and camera names are the ones in this file.
2. Commits are plain: no AI attribution of any kind (no "Co-Authored-By" lines naming an AI, no "Generated with"
   lines) in commits, PR text or notes. No push and no version bump unless the owner asks.
3. No em dashes in user-facing text (UI strings, translations, notes). Use a comma, a colon or two sentences.
4. Stay in your files (section 2). Only lane H edits ui/app.js, ui/styles.css, ui/index.html and ui/wardrobe/index.js,
   bus.js, shell.css and this file. A change you need elsewhere is a request to that file's lane.
5. CSP (engine/models3d.page_csp, sent by engine/app.py with every page): script-src 'self' (plus the import map by its
   hash), no eval, no `new Function`, no WebAssembly, `worker-src 'none'` (no Web Workers, no service workers),
   connect-src 'self', blob:, discord.com and the 3D assets origin only, img-src 'self' data: blob: and the assets
   origin. Decode meshes with the bundled plain-JS meshopt decoder (ui/vendor/meshoptimizer), textures as WebP via
   `<img>`/blob URLs, and slice long work across frames instead of using a worker. Widening the CSP is a separate,
   owner-approved change, never part of a lane.
6. Modules never import each other. Each gets the others through `ctx` (section 4). A module file has no top-level
   side effects and touches no DOM, `window` or storage at import time, so Node can import it (the contract test does).
   No static `import` at all: `three` is reached at run time through `ctx.viewer.three()` or
   `await ctx.host.viewerModule()`, or a dynamic `import('three')` inside a function.
7. Every module brings its own tests (tests/test_wardrobe3d_<lane-or-module>.py, Node for the JS, as the existing
   tests/test_garage3d_*.py do). Run `node --check` on your files and the full suite before you hand in.

## 1. How it loads (the preview switch)

- ui/app.js shows "Try the new Wardrobe (preview)" at the top of Wardrobe and gear > Outfit editor
  (`nw3Switch`, input `data-wdx-preview`). It is stored per browser in localStorage `sg-wdx-preview` ('1' on), and is
  **off by default**. While it is off nothing under ui/wardrobe/ is loaded and the Outfit editor is unchanged.
- While it is on, the Outfit editor's place holds `<div class="wdx-host" data-wdx-host>` instead of `oeMain`. After
  every drawing of the page, `nw3Mount` moves one persistent root element (`div.wdx-root`) into that placeholder (the
  page redraws its main area often; the editor is never rebuilt by a redraw). The first time, it does
  `import('./wardrobe/index.js?v=<page version>')` and calls `mount(root, nw3Host())`. On later drawings it calls the
  handle's `update()`. When the placeholder is gone (another tab, the switch off) it calls `unmount()` and drops the
  root. A failed import shows "The new Wardrobe couldn't load..." with the switch still there.
- The old 3D outfit view (W3) is not drawn while the preview is on, so there is one WebGL view at a time.
- The page's declutter passes (More help clamping, warning folding) skip `.wdx-root`.
- Switch-over (later, lane H): the switch goes, the Outfit editor and Saved outfits render the new editor, and the
  w3d*/w3e* rendering code is removed from app.js. The oe* engine paths (oeLoad, oeSet, oeAutoCheck, oeGate) stay.

## 2. Module map (who owns what)

| Lane | Module (ui/wardrobe/) | Also owns | Region it draws |
|---|---|---|---|
| A. 3D avatar viewer, HD streaming | viewer.js | ui/viewer3d.js (the Viewer class only, not Showroom or Thumbs), new ui/wardrobe/avatar-stream.js, viewer.css | stage (the canvas, camera bar, HD indicator) |
| B. Lighting, backdrops, Photo mode | lighting.js | new ui/wardrobe/photo.js, lighting.css | stage overlay controls; Photo panel in overlay |
| C. Catalogue data, manifest split | data.js | new tools/split_wardrobe_manifest.py (or the web3d export step), engine/models3d.py (pointing to the split files), tools/thumbs3d (sprite sheets) | none |
| D. Browse panel | browse.js | browse.css | browse |
| E. Outfit builder model | builder.js, store.js | builder.css | wearing (the Wearing strip) |
| F. Looks library | looks.js | looks.css | looks |
| G. Share and export | share.js | ui/outfitshare.js (extend only, keep its API and format), share.css | overlay (the Share sheet) |
| H. Shell, layout, i18n, a11y, integration | index.js, bus.js | shell.css, new ui/wardrobe/shell.js if needed, this file, ui/app.js, ui/styles.css, ui/index.html (icon sprite), the i18n deltas' merge | bar, footer, live |
| I. QA and performance (optional) | none (reads only) | new tests/ui/wardrobe3d/*, new tools/w3bench.mjs | none |

A lane may add private files under ui/wardrobe/ prefixed with its module name (`viewer-*.js`, `browse-*.css`...) or
named in its row above. Private files are imported only by their own module, with dynamic `import()` and the
version query (`new URL(import.meta.url).search`).

## 3. The host bridge (ui/app.js `nw3Host`, the only way into the page)

`host` is passed to `index.mount(root, host)` and is `ctx.host` everywhere. Functions are read fresh on each call.

| Member | What it is |
|---|---|
| `contract` | 1 |
| `version` | the page version string ('' when unknown) |
| `demo` | true in the savegarage.dev web demo (no engine: Write to save is disabled with a reason) |
| `file()` | the open save's file name, '' without one |
| `who()` | 'lucia' or 'jason' (the Wardrobe's character when the editor opened) |
| `api(path, body?)` | the page's engine call: GET without body, POST JSON with one; resolves the JSON, rejects an Error with `.code` (and `.detail`) |
| `T(s)` | a text in the page's language (window.SGI18N.tr), English when there is none |
| `esc(s)` | HTML escape |
| `lang()` | the page language code ('en', 'ar', ...) |
| `experimental()` | the Wardrobe's Experimental options switch |
| `models3d()` | the page's 3D state: `{assets: {base}, manifest, sameSite?, failed?, error?}` or null; `manifest` is app.js m3dManifest's parsed object (chars, items[who][id], looks, thumbs, backdrops, hd) |
| `loadModels3d()` | loads it when missing (`GET /api/models3d`, then the assets' manifest.json); the page redraws when done, which reaches the editor as `host:update` |
| `viewerModule()` | Promise of ui/viewer3d.js (the page's one copy, guard and game rooms set) |
| `quality()`, `setQuality(q)` | the 3D quality 'simple' / 'web' / 'hd' (ui/quality3d.js); setting it stops loads in every view |
| `guard(kind)` | before a 3D load: keeps unsaved edits, marks the load; resolves `done()` to call once drawn |
| `toast(text, kind)` | the page's toast ('ok', 'info', 'error') |
| `outfitEditor(force?)` | Promise of `GET /api/outfit-editor?file=` for the open save (null without one) |
| `editorDraft(who)` | a copy of the save's Outfit editor draft for a character: `{slots: {slotHex: target or null}, acknowledgeUnverified?, allowUntested?}` |
| `stageSlot(who, slot, target)` | puts a target into that outfit slot of the draft (app.js oeSet: undo step, Saved outfits conflicts, auto check). The page's Save edits writes it |
| `lastCheck()` | the page's last `/api/outfit-editor/check` result for the open save, or null |
| `close()` | turns the preview off and redraws |

Lane H may add members (documented here first); nobody removes one while a module uses it.

## 4. Context (`ctx`, given to every `create(ctx)`)

| Member | What it is |
|---|---|
| `version` | the contract version (1) |
| `root` | the editor's root element (`.wdx-root.wdx`) |
| `host` | the bridge above |
| `signal` | an AbortSignal aborted at unmount: pass it to fetches and listeners |
| `bus`, `store`, `data`, `viewer`, `lighting`, `builder`, `browse`, `looks`, `share` | the module instances, created in this order (a module may use the ones created before it in `create`, all of them after `mount`) |
| `t(s, ...args)` | a text in the page's language for text that isn't in the DOM (canvas, file names, confirm), `{0}` filled from args |
| `esc(s)` | HTML escape |
| `css(name)` | adds `ui/wardrobe/<name>` as a stylesheet once (with the version query) |
| `region(name)` | the shell element of a region (section 8) |
| `announce(text)` | the live region (screen readers) |
| `prefs.get(k, default)`, `prefs.set(k, v)` | small preferences in localStorage `sg-wdx-prefs` (JSON) |

Lifecycle: `index.mount` draws the shell, imports all modules, calls `create(ctx)` for each in MODULES order, restores
the session draft, calls `mount(regionElement)` on each module that draws, then switches to the character (data.load,
viewer.setCharacter, viewer.dress). `update()` (each page drawing) emits `host:update`. `unmount()` aborts `signal`, calls
`dispose()` in reverse order and empties the root. `create` must be cheap and synchronous; async work starts in `mount`
or on events.

## 5. Store (store.js, lane E)

One store per mounted editor. The state is replaced, never mutated (except `ext` slices, below). `set` never records
history; `commit` is the one way to change an outfit and is one undo step.

State (`initialState`):

```
{
  v: 1,
  who: 'lucia' | 'jason',                 // the character being dressed
  file: string,                           // the open save's file, '' in the demo
  outfits: {lucia: Outfit, jason: Outfit},// the drafts being built, one per character (history per character)
  saved: {lucia: Outfit|null, jason: Outfit|null},   // the save's own outfit to compare with (builder fills it)
  selected: id | null,                    // the selected worn piece (chip, model pick)
  hover: {id, who} | null,                // a tile previewed on the model (not worn)
  camera: {preset: CAMERAS key, auto: bool, turntable: bool},
  lighting: {mood: MOODS key, backdrop: BACKDROPS key, colour: '#rrggbb', lights: [Light]},
  quality: 'simple' | 'web' | 'hd',
  ui: {rail: 'open'|'icons'|'closed', sheet: 'peek'|'half'|'full', panel: 'browse'|'looks'|'wearing',
       photo: bool, compare: null|'split'|'wipe', busy: number},
  browse: {cat: CATEGORIES key | 'all', sub: string, q: string, facets: {key: value(s)}, sort: SORTS key, view: 'grid'|'list'},
  status: {lucia: {id: STATUS}, jason: {id: STATUS}},
  check: CheckResult | null,
  ext: {A: {...}, B: {...}, ...}          // lane-private, by lane letter
}
```

API: `get()`, `set(patch, {silent})` (top-level keys replaced whole; `outfits` is ignored here),
`subscribe(fn(state, prev, keys), keys?)` -> unsubscribe, `outfit(who?)`, `commit(outfit, {label, who})` -> bool,
`undo(who?)`, `redo(who?)`, `canUndo(who?)`, `canRedo(who?)`, `history(who?)` -> `{undo: [label], redo: [label]}`,
`reset(who?)` (empty draft, no history), `persist()`, `restore()`, `ext(lane)` -> that lane's mutable object,
`dispose()`. Exports also `WHO`, `QUALITIES`, `CAMERAS`, `HISTORY_MAX` (100 steps per character), `DRAFT_KEY`,
`emptyOutfit(who)`, `piece(id, state)`, `initialState(opts)`.

Persistence: every commit, undo and redo writes `{v: 1, outfits, hist}` to sessionStorage `sg-wdx-draft:<file or
'demo'>` (the draft and its undo history survive a reload in the same tab). Preferences (camera auto-frame, rail,
browse view, last mood) go through `ctx.prefs`. My looks, favourites and recents are lane F's (localStorage keys in
section 6). Quality is the page's (host.quality), mirrored in the store.

Labels passed to `commit` are short English phrases ("Put on", "Took off", "Loaded a look"); the page translates
them where they are shown.

### Event bus (bus.js, lane H)

Names are `area:verb`. Payloads are plain objects; ids are 8-hex garment ids; `who` is 'lucia' or 'jason'.

| Event | Emitted by | Payload | Who listens (typical) |
|---|---|---|---|
| `store:change` | store | `{keys, state, prev}` | anyone redrawing from state |
| `host:update` | index | `{}` (the page drew again: save, language, 3D list) | data (reload), browse (refresh), builder |
| `char:change` | index | `{who}` | viewer, browse, builder, looks |
| `outfit:change` | store | `{who, outfit, label, canUndo, canRedo}` | viewer (dress), builder (strip, check), browse (worn marks), index (Undo/Redo) |
| `item:try` | browse, looks | `{id, who}` | builder (applies `wear`) |
| `item:preview` / `item:preview-end` | browse | `{id, who}` / `{id}` | viewer |
| `item:fav` | browse | `{id, on}` | looks |
| `item:select` | builder | `{id}` or `{id: null}` | viewer (highlight), browse (reveal) |
| `viewer:pick` | viewer | `{id, slot}` | builder (select the chip) |
| `viewer:ready` | viewer | `{who}` | index, lighting |
| `viewer:progress` | viewer | `{loaded, total, hd: {done, total}}` | index (footer, "HD 3 of 7") |
| `viewer:lost` | viewer | `{quality}` | index |
| `camera:change` | viewer | `{preset}` | index, browse |
| `light:change` | lighting | `{mood, backdrop}` | viewer |
| `photo:open` / `photo:close` | lighting | `{}` | index (hides the side panels) |
| `quality:change` | index | `{quality}` | viewer |
| `look:wear` | looks | `{look, source}` | builder (applies `load`) |
| `check:result` | builder | `{who, pieces: {id: STATUS}, blocking: [code]}` | browse, index (footer) |
| `write:request` | index | `{who}` | builder (stage) |
| `write:done` | builder | `{who, ok, code}` | index |
| `share:open` | index, share | `{}` | share |
| `toast` | any | `{text, kind, undo}` (English text; `undo`: true adds an Undo button that calls builder.undo) | index |
| `announce` | any | `{text}` (English) | index (live region) |
| `error` | any | `{module, code, detail}` | index (logs; shows a quiet note) |

A new event is added to this table, to `bus.EVENTS` and to the block in section 14 before it is used.

## 6. Module APIs

Every module exports `NAME`, `LANE` and `create(ctx)`; `create` returns the instance. Every instance has `dispose()`;
every module that draws has `mount(regionElement)`. Promises never reject for an expected failure (a missing model, no
engine): they resolve a neutral value and emit `error` on the bus.

### bus.js (lane H)
`EVENTS` (name -> emitter). Instance: `on(name, fn)` -> off, `off(name, fn)`, `once(name, fn)`, `emit(name, detail)` ->
handler count, `clear()`, `dispose()`. `'*'` listens to everything as `fn(name, detail)`. A throwing handler is
logged and the others still run.

### data.js (lane C)
Exports `CATEGORIES` ([key, English label]: tops, bottoms, full, shoes, hats, glasses, jewellery, under, hair, other),
`FACETS` ([key, kind, values]: colour, fits, owned, hd, isNew), `SORTS` (relevance, name, colour, recent).
Instance:
- `load(who, {force})` -> `{who, count, source}`; source 'split' (the per-character wardrobe manifest), 'manifest'
  (the full one the page read) or 'none'.
- `ready(who)` -> bool.
- `query({who, cat, sub, q, facets, sort, offset, limit})` -> `{ids, total, counts: {cat: {k: n}, sub: {k: n},
  <facet>: {value: n}}}`; synchronous after `load`, one id per model unless `facets.colour` picks a colour (the tile's
  swatches are `item(id).colours`). Search uses window.SGSearch (ui/garmentsearch.js) in the page language and English.
- `item(id, who)` -> Item | null; `group(id, who)` -> `{model, ids}`.
- `categories(who)` -> `[{id, label, count, subs: [{id, label, count}]}]`.
- `thumb(id, who)` -> `{url}` | `{sheet, x, y, w, h}` | null.
- `storyLooks(who)` -> Promise `[Look]` (the manifest's looks plus the game's bundled outfits from `/api/garments`).
- `saveOutfits(who)` -> Promise `[Look]` (the save's 11 outfit slots and "Wearing now", `/api/outfit-editor`).
- `names(ids, who)` -> Promise `{id: name}` in the page language (`/api/garment-names`).

### viewer.js (lane A)
Exports `CAMERAS` (full, upper, face, hands, feet, back, three-quarter: keys 1 to 7), `AUTO_FRAME` (category ->
preset). Instance: `mount(el)`, `setCharacter(who, {shape})`, `dress(pieces)` (exactly these pieces, web tier first,
HD swapped in place when quality is 'hd'; resolves when the web tier is drawn), `preview(id)` / `endPreview()` (web
tier only, after `PREVIEW_DELAY`, aborted on end), `camera(name, {instant})` (or 'reset'), `highlight(id|null)`,
`setHidden(id, bool)`, `setQuality(q)`, `setStage(stage)` (lane B's `{apply({THREE, scene, camera, renderer}),
dispose()}`, applied whenever the scene is built), `renderTo(w, h, {transparent, scale})` -> Promise<Blob|null> PNG
off-screen, `stats()` -> `{fps, frameMs, drawCalls, triangles, gpuBytes, hd: {done, total}, tier}`, `three()` ->
`{THREE, scene, camera, renderer, viewer}` | null. Emits viewer:ready, viewer:progress, viewer:pick, viewer:lost,
camera:change. Keeps the page's `sg-3d-lost` recovery (Simple, redraw, never reload) and calls `host.guard` before
loads. Keyboard on the stage: arrows turn, +/- zoom, 1 to 7 presets, R resets; drag, wheel, pinch.

### lighting.js (lane B)
Exports `MOODS` (neutral, daylight, sunset, neon, spotlight, mono, with labels Neutral, Daylight, Sunset, Neon night,
Spotlight, Monochrome), `BACKDROPS` (plain, gradient, room = the game's walk-in wardrobe from our export,
transparent), `MAX_LIGHTS` 3, `ASPECTS` (1:1, 4:5, 9:16, 16:9), `PHOTO_MAX` 4096. Instance: `mount(el)` (its controls
in the stage region; hands the viewer its stage), `apply(mood)`, `backdrop(kind, {colour})`, `addLight(Light)` ->
index | -1, `updateLight(i, patch)`, `removeLight(i)`, `openPhoto()`, `closePhoto()`, `capture({aspect, long,
transparent})` -> Promise<Blob|null>. Light = `{colour: '#rrggbb', intensity: 0..10, angle: degrees, height: -1..1}`.
Real three.js lights only. SSAO and accumulated anti-aliasing only in Photo mode.

### browse.js (lane D)
Exports `PREVIEW_DELAY` 120, `MAX_TILES` 60. Instance: `mount(el)`, `refresh()`, `setCategory(cat, sub)`,
`focusSearch()`, `reveal(id)`. Emits item:try, item:preview, item:preview-end, item:fav. Reads `data.query`,
`data.item`, `data.thumb`, `builder.status`, `looks.isFavourite`. Keyboard: roving tabindex, arrows move, Enter
wears, Space previews, F favourites. Hover (desktop) or long-press (touch) previews; tiles are buttons named with
the garment, its colour and its status.

### builder.js (lane E)
Exports `ACTIONS` and `STATUS` (safe, added, experimental, refused, unknown). Instance: `mount(el)` (the Wearing
strip: one chip per piece with thumbnail, name, status, wear-style toggle, eye, pin, take off), `apply(action)` ->
bool (one undo step), `undo(who?)`, `redo(who?)`, `diff(who?)` -> `{added: [id], removed: [id], changed: [{id, from,
to}]}`, `target(who?)` -> the engine target, `status(id, who?)`, `check(who?)` -> Promise<CheckResult|null>,
`stage(who?)` -> Promise<{ok, code}>. Listens to item:try, look:wear, write:request; emits item:select, check:result,
write:done, toast (what came off, with Undo), announce ("Put on X, took off Y").

Actions (`{type, who?, ...}`; `who` defaults to the store's):
`wear {id, state?}` (what shares its wardrobe slot comes off, a one-piece takes off top and bottom, pairs in
`layers`/`pieceLayers` stay; the state defaults to what the game writes for it: `shown`, `guessStates`,
`modelStates` of `/api/outfit-editor`), `remove {id}`, `state {id, state}`, `hide {id, hidden}` (view only),
`pin {id, pinned}` (kept by Randomise and Clear with keepPinned), `clear {keepPinned?}`, `load {outfit}`,
`slot {slot}` (the save's outfit slot to write into), `label {label}`, `allow {on}` (allowUnwritten, Experimental).

### looks.js (lane F)
Exports `STYLE_TAGS` (everyday, street, smart, night, beach, sport, work, heist, biker, retro, dark, bright, story),
`SOURCES` (story, save, mine, favs, recent), `RECENT_MAX` 30, `KEYS` (localStorage `sg-wdx-looks`, `sg-wdx-favs`,
`sg-wdx-recent`). Instance: `mount(el)`, `list(source, who)` -> Promise<[Look]>, `wear(look)` (emits look:wear),
`saveLook(name, {tags, outfit})` -> id, `renameLook(id, name)`, `removeLook(id)`, `favourite(kind, id, on)` (kind
'item' or 'look'), `isFavourite(kind, id)`, `recent()` -> [id], `randomise({slots, owned, experimental, sameColour,
keepHair})` -> bool (one undo step through builder), `compare(mode)` ('split', 'wipe' or null).

### share.js (lane G)
Exports `LINK_PREFIX` ('#wdx='). Instance: `open()`, `close()`, `code(who?)` -> SG1 code or '', `file(who?)` ->
.sgoutfit.json text or '', `link(who?)` -> demo link fragment or '', `readLink(hash)` -> `{outfit, skipped}` | null,
`importText(text)` -> Promise<{outfit, skipped: [{id, why}]} | {error}>, `card(who?)` -> Promise<Blob|null>. Codes
and files use window.SGOutfitShare (encode, decode, buildFile, parseFile); an import is checked against the save
with `/api/outfit-editor/import` and `/check` when there is an engine, and in the demo only against the catalogue.

### index.js (lane H)
Exports `CONTRACT_VERSION`, `PREFIX` ('wdx-'), `MODULES`, `REGIONS`, `BUDGETS`, `mount(root, host)` -> Promise
`{ctx, update(), unmount()}`, `update()`, `unmount()`. Draws the bar (Lucia/Jason, Undo/Redo), the footer (status,
Share, Write to save), the live region; handles Ctrl+Z, Ctrl+Shift+Z, Ctrl+Y inside the editor (not in text boxes).

## 7. Data shapes

```
Outfit = {who, slot: hex8|null, label: hex8|null, flag: 0..999, allowUnwritten: bool, pieces: [Piece]}
Piece  = {id: hex8, state: hex8|null, hidden: bool, pinned: bool}           // each id once; state null = builder picks
Item   = {id: hex8, who, name: string|null, cat: CATEGORIES key, sub: string, slot: hex8|null (the game's wardrobe slot),
          part: string (the 3D slot word: top, bottom, feet, hat, hair...), model: string (colour group key),
          colours: [hex8] (the group, in order), colour: {name, rgb: '#rrggbb'|null, family: FACETS colour|null},
          fits: 'own'|'kit'|'npc'|'story', owned: bool|null, states: [hex8],
          m3d: {web: Src, hd: Src|null, tint, layer: hex8|'', hides: [[hex8, hex]], hair: bool} | null,
          thumb: {url}|{sheet, x, y, w, h}|null, isNew: bool}
Src    = {url, size, meshopt: true}                                           // as app.js m3dManifest's src()
Look   = {id, who, source: SOURCES key | 'shared', name: string, game: bool (name is game text: data-no-i18n),
          tags: [STYLE_TAGS key], outfit: Outfit, hd: {bytes}|null, thumb: {url}|null}
Target = {kits: [[hex8 garment, hex8 state]], label: hex8, flag: 0..999, allowUnwritten?: true}   // outfiteditor._target
CheckResult = {problems: {who: {slotHex: [code]}}, pieces: {who: {slotHex: {id: [code]}}}, preview?, refused?, detail?, field?}
```

Status from codes (builder): no code -> 'safe'; not owned but will be added -> 'added'; `unwritten_garment`,
`untested_state`, try-on kits -> 'experimental'; `not_compatible`, `hides_outfit`, `garment_dropped`,
`unverified_garment`, `unowned_garment` (until allowed), `slot_clash`, `bad_state` -> 'refused' (with the page's
words for the reason, app.js oeSay/oeErr); no check yet -> 'unknown'.

## 8. DOM, CSS, accessibility

- Class prefix `wdx-` for every class; data attributes `data-wdx-*`. (`wd3-` belongs to the current Wardrobe, 1.53.0.)
  Never use `data-act` or the page's other `data-*` handlers inside the editor: app.js listens on the whole document.
  Reserved by lane H: `data-wdx-preview`, `data-wdx-host`, `data-wdx-region`, `data-wdx-who`, `data-wdx-undo`,
  `data-wdx-redo`, `data-wdx-shell`, `data-wdx-css`.
- Regions (`ctx.region(name)`): bar, looks, stage, browse, wearing, footer, overlay, live. Draw only into yours.
  Two regions are shared, each lane appending its own element and never touching the other's: stage (A's canvas and
  camera bar, B's mood and backdrop controls) and overlay (B's Photo panel, G's Share sheet).
- Each lane's CSS is its own file under ui/wardrobe/, loaded with `ctx.css('<file>.css')` in `mount`. Selectors start
  with `.wdx`. Colours, radii, spacing and motion come from ui/tokens.css (`--sg-*`). The page's shared classes may be
  used as they are (`btn`, `btn small`, `quiet`, `primary`, `toggle`, `icon`, `vh`), never restyled outside `.wdx`.
- Icons: the page's sprite, `<svg class="icon" aria-hidden="true"><use href="#i-name"/></svg>` (ids in ui/index.html).
  A new icon is a request to lane H.
- RTL: Arabic sets `dir="rtl"` on `<html>`. Use logical properties (`inline-start`, `inline-end`, `margin-inline`,
  `inset-inline`) only; the columns mirror by themselves. Turn arrows mirror; the 3D picture and the camera never do.
- Layout: desktop three columns (Looks 240 px, Stage flex, Browse 380 to 480 px), Wearing strip and footer below; under
  1280 px the rail is icons; under 1024 px Browse is a drawer; phones (390 x 844) keep the stage sticky (about 55% of
  the height) with Browse as a bottom sheet (peek, half, full). The stage never scrolls away.
- Accessibility: every control is a real button or input with a name; tiles named with garment, colour and status;
  state never by colour alone; visible focus; 44 px touch targets; roving tabindex in the grid; the Wearing strip is
  the text alternative of the 3D; `prefers-reduced-motion` stops the turntable and eased cameras; the live region
  says what changed ("Put on X, took off Y") and write results.

## 9. Words and translations (i18n)

- The page is written in English and ui/i18n.js translates it as it appears: the key of a translation is the English
  text itself (ui/i18n/<code>.json, `{"English": "translation"}`), whole text first, then sentence by sentence.
  Numbers in a text become `{0}`, `{1}` in the key. So: write plain, complete English sentences in the DOM; never
  build a sentence from pieces; put numbers as digits.
- Text, `aria-label`, `title`, `placeholder` and `alt` in the DOM are translated automatically. Text that isn't in the
  DOM (canvas, a PNG card, a file name, `confirm`) goes through `ctx.t()`.
- Game text (garment names, outfit names, the save's labels), codes and hashes are wrapped in an element with
  `data-no-i18n`.
- 12 languages plus English: ar, de, es, fr, it, ja, ko, nl, pl, pt-BR, ru, zh-CN. Arabic is right to left.
  Every new English string needs all 12, no em dash, the same `{n}` placeholders.
- Each lane writes its strings as a delta script in the outer repo, `dev_scratch/i18n/delta_158_wdx_<lane letter>.py`
  (the format of `delta_158_wdxbase.py`: KEYS, TR per language, idempotent, `--root <save-garage dir>`), applies it in
  its branch and commits the changed ui/i18n/*.json. On a merge conflict in ui/i18n/*.json take the target branch's
  files and run the deltas again.
- Tone: as the rest of Save Garage, short and friendly, "you" informal where the language has it (du, tu, tú, ты).

## 10. Engine endpoints

Used as they are (no change needed to start):

| Endpoint | For | Used by |
|---|---|---|
| `GET /api/models3d` | the assets base (`assets.base`); host.loadModels3d reads it and the assets' manifest.json | C (through host) |
| `GET /api/garments` | garments (id, label, readable, cat, kind, who, slot, tags, inCatalogue), the game's outfits, states, slots | C |
| `GET /api/items/catalog` | the item catalogue (items: id, k, c, s, cat, tg, t), tryOn kits, labels, families | C |
| `GET /api/garment-names?lang=` | names in the page language | C |
| `GET /api/items?file=` | what each character of this save owns | C (owned facet) |
| `GET /api/outfit-editor?file=` | per character: current, 11 slots, labels, states, shown, owned, wholeOutfits, untested, modelStates, guessStates, layers, pieceLayers, maxKits, barePreset | C (saveOutfits), E (rules, states), F |
| `POST /api/outfit-editor/check` `{file, edit}` | problems, pieces, preview (nothing written) | E |
| `POST /api/outfit-editor/import` `{code}` or `{file}` or `{data}` | read a share code or file | G |
| `GET /api/outfit-editor/export?file=&who=&slot=` | one slot as JSON | G |
| `GET /api/equip?file=&who=&hash=` | one item for a character (its slot and state) | E |
| `GET /api/outfit-art` | local outfit screenshots | F |
| writing | through `host.stageSlot` (oeSet) and the page's Save edits (oeGate, then the save job), unchanged | E |

`edit` is `{who: {slots: {slotHex: Target|null}, acknowledgeUnverified?, allowUntested?}}`. The engine's refusal codes
and checks are not changed by any lane.

New, owned by the lane named:

| What | Lane | Notes |
|---|---|---|
| Per-character wardrobe manifests on the assets host: `<assets base>wardrobe/<who>.json`, format `save-garage-wardrobe/1` (items grouped by model with colourways, colour family, facets, HD flags, thumbnail sprite cells), under 400 KB gzipped each | C | static files, not an engine endpoint; data.js falls back to the full manifest when missing |
| `GET /api/models3d` gains `assets.wardrobe: {lucia: path, jason: path}` when the split exists (optional hint) | C | engine/models3d.py index(); the response stays compatible |
| Optional later: `GET/POST /api/wardrobe-looks` to keep My looks in the data folder (desktop app) | F | only if localStorage proves not enough; a POST needs the same guards as other POSTs (tests/test_api_guards.py) |

No other engine change is planned. A lane needing one asks lane H to amend this table first.

## 11. Performance budgets (spec 3.7; `index.BUDGETS`)

- Frame time 16.7 ms on desktop while interacting, 33 ms on phones; render on demand, 0 fps when idle.
- Under 150 draw calls for a full outfit (web tier); triangles under 300k (web), 1.5M (HD).
- GPU memory: Simple 192 MB, Normal 384 MB, High 1.2 GB; past that drop HD textures of hidden or covered pieces first.
- Pixel ratio caps: Simple 1, Normal min(dpr, 1.5), High min(dpr, 2); photos off-screen up to 4096 px.
- No main-thread task over 50 ms during a try-on (parse in slices, one texture upload per frame).
- First lit frame under 1.0 s warm, 2.5 s cold; a try-on under 150 ms warm, 600 ms cold.
- HD only when quality is 'hd', per piece after the web tier is on screen, 2 fetches at a time, aborted when the piece
  comes off; whole HD story looks only on an explicit action that shows the size.
- Hover previews web tier only, after 120 ms, aborted on leave.
- Browse: under 60 tile elements in the DOM; thumbnails as sprite sheets or lazy WebP at 2x, `decoding="async"`.
- Manifest: the per-character wardrobe manifest under 400 KB gzipped; never load the vehicles section for the wardrobe.
- Context loss: the existing `sg-3d-lost` recovery (switch to Simple, redraw, never reload the page).

## 12. Order, branches and merging

- Each lane works in its own branch off wardrobe-base-157 (`wardrobe-<lane letter>-<topic>`), in its own files.
- A, C and E land first (others build against the stubs meanwhile, which already answer every call).
- Lane H merges lanes in, keeps the preview switch working at every merge, and runs the full suite.
- A lane's done means: its module implements this API, its tests pass, `node --check` passes, the full suite passes,
  and with the switch on the page loads the editor with no console errors.

## 13. Changing the contract

Only lane H edits this file. A lane that needs a new export, event, state key or host member asks lane H; the change is
added here (and in the block below, and the stub) in its own commit before anyone uses it. Additions are fine at any
time; renames and removals need every lane that uses the name to agree. Bump `CONTRACT_VERSION` only for a change that
breaks a caller.

## 14. Machine-readable API (checked by tests/test_wardrobe3d_contract.py)

```json
{
  "contract": 1,
  "prefix": "wdx-",
  "previewKey": "sg-wdx-preview",
  "modules": {
    "bus": {"lane": "H", "exports": ["NAME", "LANE", "EVENTS", "create"],
            "instance": ["on", "off", "once", "emit", "clear", "dispose"]},
    "store": {"lane": "E", "exports": ["NAME", "LANE", "WHO", "QUALITIES", "CAMERAS", "HISTORY_MAX", "DRAFT_KEY", "emptyOutfit", "piece", "initialState", "create"],
              "instance": ["get", "set", "subscribe", "outfit", "commit", "undo", "redo", "canUndo", "canRedo", "history", "reset", "persist", "restore", "ext", "dispose"]},
    "data": {"lane": "C", "exports": ["NAME", "LANE", "CATEGORIES", "FACETS", "SORTS", "create"],
             "instance": ["load", "ready", "query", "item", "group", "categories", "thumb", "storyLooks", "saveOutfits", "names", "dispose"]},
    "viewer": {"lane": "A", "exports": ["NAME", "LANE", "CAMERAS", "AUTO_FRAME", "create"],
               "instance": ["mount", "setCharacter", "dress", "preview", "endPreview", "camera", "highlight", "setHidden", "setQuality", "setStage", "renderTo", "stats", "three", "dispose"]},
    "lighting": {"lane": "B", "exports": ["NAME", "LANE", "MOODS", "BACKDROPS", "MAX_LIGHTS", "ASPECTS", "PHOTO_MAX", "create"],
                 "instance": ["mount", "apply", "backdrop", "addLight", "updateLight", "removeLight", "openPhoto", "closePhoto", "capture", "dispose"]},
    "builder": {"lane": "E", "exports": ["NAME", "LANE", "ACTIONS", "STATUS", "create"],
                "instance": ["mount", "apply", "undo", "redo", "diff", "target", "status", "check", "stage", "dispose"]},
    "browse": {"lane": "D", "exports": ["NAME", "LANE", "PREVIEW_DELAY", "MAX_TILES", "create"],
               "instance": ["mount", "refresh", "setCategory", "focusSearch", "reveal", "dispose"]},
    "looks": {"lane": "F", "exports": ["NAME", "LANE", "STYLE_TAGS", "SOURCES", "RECENT_MAX", "KEYS", "create"],
              "instance": ["mount", "list", "wear", "saveLook", "renameLook", "removeLook", "favourite", "isFavourite", "recent", "randomise", "compare", "dispose"]},
    "share": {"lane": "G", "exports": ["NAME", "LANE", "LINK_PREFIX", "create"],
              "instance": ["open", "close", "code", "file", "link", "readLink", "importText", "card", "dispose"]},
    "index": {"lane": "H", "exports": ["CONTRACT_VERSION", "PREFIX", "MODULES", "REGIONS", "BUDGETS", "mount", "update", "unmount"]}
  },
  "events": ["store:change", "host:update", "char:change", "outfit:change", "item:try", "item:preview", "item:preview-end",
             "item:fav", "item:select", "viewer:pick", "viewer:ready", "viewer:progress", "viewer:lost", "camera:change",
             "light:change", "photo:open", "photo:close", "quality:change", "look:wear", "check:result", "write:request",
             "write:done", "share:open", "toast", "announce", "error"],
  "host": ["contract", "version", "demo", "file", "who", "api", "T", "esc", "lang", "experimental", "models3d", "loadModels3d",
           "viewerModule", "quality", "setQuality", "guard", "toast", "outfitEditor", "editorDraft", "stageSlot", "lastCheck", "close"],
  "strings": ["Try the new Wardrobe (preview)",
              "An early look at the new 3D Wardrobe. It isn’t finished yet. Turn this off to go back to the Outfit editor you know.",
              "The new Wardrobe couldn’t load. Turn the preview off to use the Outfit editor.",
              "The new Wardrobe is being built. Its parts show up here as they’re finished.",
              "Looks", "Browse"]
}
```
