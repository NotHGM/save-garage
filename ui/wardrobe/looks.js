// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Looks rail (lane F; ui/wardrobe/CONTRACT.md, "looks.js"): the game's story looks, the save's outfit
// slots, My looks (this browser's library, with our own style tags), Favourites, Recent (the last 30 tried), Randomise
// with pinned pieces kept and constraints, and Compare with the save (split or wipe, plus a text diff). Wearing a look
// emits look:wear (the builder loads it as one undo step). It reads data.storyLooks() and data.saveOutfits().
//
// STUB (contract 1): the lists are empty and nothing is kept. Lane F replaces the bodies, keeping every name and shape
// in CONTRACT.md.
export const NAME = 'looks';
export const LANE = 'F';
// our own style tags for My looks (CONTRACT.md, clean room): [key, English label]
export const STYLE_TAGS = Object.freeze([['everyday', 'Everyday'], ['street', 'Street'], ['smart', 'Smart'], ['night', 'Night out'],
  ['beach', 'Beach'], ['sport', 'Sport'], ['work', 'Work'], ['heist', 'Heist'], ['biker', 'Biker'], ['retro', 'Retro'],
  ['dark', 'Dark'], ['bright', 'Bright'], ['story', 'Story']]);
// the rail's sections: [key, English label]
export const SOURCES = Object.freeze([['story', 'Story looks'], ['save', 'In this save'], ['mine', 'My looks'], ['favs', 'Favourites'], ['recent', 'Recent']]);
export const RECENT_MAX = 30;
export const KEYS = Object.freeze({looks: 'sg-wdx-looks', favs: 'sg-wdx-favs', recent: 'sg-wdx-recent'});   // localStorage

export function create(ctx = {}) {
  let el = null;
  // the rail into its region (the shell's 'looks' element)
  function mount(host) {
    el = host;
    if (el) el.insertAdjacentHTML('beforeend', '<div class="wdx-looks-body" data-wdx-looks></div>');
  }
  // a section's looks for a character: SOURCES key -> Promise<[Look]>
  async function list(source, who) { void source; void who; return []; }
  // wear a look (a Look, or its id in a section): emits look:wear
  function wear(look) { if (look && typeof look === 'object') ctx.bus?.emit('look:wear', {look, source: look.source || 'mine'}); }
  // My looks: the draft (or the given Outfit) under a name with STYLE_TAGS keys; answers the new Look's id
  function saveLook(name, {tags = [], outfit = null} = {}) { void name; void tags; void outfit; return ''; }
  function renameLook(id, name) { void id; void name; return false; }
  function removeLook(id) { void id; return false; }
  // kind: 'item' (a garment id) or 'look' (a Look id)
  function favourite(kind, id, on = true) { void kind; void id; void on; return false; }
  const isFavourite = (kind, id) => { void kind; void id; return false; };
  // the ids tried last, newest first (at most RECENT_MAX)
  const recent = () => [];
  // a random outfit in one undo step: {slots: [part words to roll] | null (all), owned, experimental, sameColour, keepHair}
  function randomise(opts = {}) { void opts; return false; }
  // Compare with save: mode 'split' | 'wipe' | null (off)
  function compare(mode) { const s = ctx.store; if (s) s.set({ui: {...s.get().ui, compare: mode || null}}); }
  function dispose() { el?.querySelector('[data-wdx-looks]')?.remove(); el = null; }
  return {mount, list, wear, saveLook, renameLook, removeLook, favourite, isFavourite, recent, randomise, compare, dispose};
}
