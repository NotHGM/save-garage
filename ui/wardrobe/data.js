// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's catalogue (lane C; ui/wardrobe/CONTRACT.md, "data.js"): every garment a character can try, grouped
// by model with its colours, with facets and counts, thumbnails, the game's story looks, and the save's own outfits.
// It reads the per-character wardrobe manifest of the Save Garage assets (lane C's split), else the full manifest the
// page has already read (host.models3d()), and the engine's data through host.api. Nothing here writes anything.
//
// STUB (contract 1): load() indexes the page's parsed manifest only, so the other lanes have real ids and 3D sources;
// query() lists them unfiltered. Lane C replaces the bodies, keeping every name and shape in CONTRACT.md.
export const NAME = 'data';
export const LANE = 'C';

// the Browse categories (keys are stable: browse.js, looks.js and the store use them); labels are English, the page
// translates them
export const CATEGORIES = Object.freeze([
  ['tops', 'Tops'], ['bottoms', 'Bottoms'], ['full', 'Full outfits'], ['shoes', 'Shoes'], ['hats', 'Hats & masks'],
  ['glasses', 'Glasses'], ['jewellery', 'Jewellery'], ['under', 'Underwear & swim'], ['hair', 'Hair'], ['other', 'Other']]);
// the facets query() filters and counts by: [key, kind, values]
export const FACETS = Object.freeze([
  ['colour', 'many', ['black', 'white', 'grey', 'red', 'orange', 'yellow', 'green', 'blue', 'purple', 'pink', 'brown', 'beige', 'metal', 'multi']],
  ['fits', 'many', ['own', 'kit', 'npc', 'story']],   // own wardrobe, try-on kit (experimental), worn only by others, story piece
  ['owned', 'bool', null],                            // in this save's wardrobe
  ['hd', 'bool', null],                               // has a high-detail model
  ['isNew', 'bool', null]]);                          // new in this version of the assets
export const SORTS = Object.freeze(['relevance', 'name', 'colour', 'recent']);

const HEX8 = /^[0-9a-f]{8}$/;

export function create(ctx = {}) {
  const host = ctx.host || {};
  const items = {lucia: new Map(), jason: new Map()};
  const loaded = {lucia: null, jason: null};          // the source each character was read from, null until read

  // Item (CONTRACT.md "Data shapes") from the page's parsed manifest entry (app.js m3dManifest: out.items[who][id])
  function fromManifest(who, id, g) {
    return {id, who, name: null, cat: 'other', sub: '', slot: null, part: g.slot || '', model: g.drawable || id, colours: [id],
      colour: {name: g.tag || '', rgb: typeof g.rgb === 'string' ? g.rgb : null, family: null}, fits: 'own', owned: null, states: [],
      m3d: {web: g.src?.web || null, hd: g.src?.hd || null, tint: g.tint || null, layer: g.layer || '', hides: g.hides || [], hair: !!g.hair},
      thumb: null, isNew: false};
  }
  // read a character's catalogue (again with force); answers {who, count, source}
  async function load(who, {force = false} = {}) {
    if (!items[who]) throw new TypeError('who must be lucia or jason');
    if (loaded[who] && !force) return {who, count: items[who].size, source: loaded[who]};
    const m = typeof host.models3d === 'function' ? host.models3d() : null;
    const list = m?.manifest?.items?.[who] || {};
    items[who].clear();
    for (const [id, g] of Object.entries(list)) if (HEX8.test(id) && g) items[who].set(id, fromManifest(who, id, g));
    loaded[who] = m?.manifest ? 'manifest' : 'none';
    return {who, count: items[who].size, source: loaded[who]};
  }
  const ready = who => !!loaded[who];
  // {who, cat, sub, q, facets, sort, offset, limit} -> {ids, total, counts: {cat: {key: n}, sub: {key: n}, <facet>: {value: n}}}
  function query({who = 'lucia', offset = 0, limit = Infinity} = {}) {
    const ids = [...(items[who]?.keys() || [])];
    return {ids: ids.slice(offset, offset + limit), total: ids.length, counts: {cat: {}, sub: {}}};
  }
  const item = (id, who = 'lucia') => items[who]?.get(id) || null;
  // the same model in other colours: {model, ids}
  const group = (id, who = 'lucia') => { const it = item(id, who); return it ? {model: it.model, ids: [...it.colours]} : null; };
  // [{id, label, count, subs: [{id, label, count}]}] for a character
  const categories = () => CATEGORIES.map(([id, label]) => ({id, label, count: 0, subs: []}));
  // a garment's picture: {url} or a sprite cell {sheet, x, y, w, h}; null when there is none (the tile shows an icon)
  const thumb = () => null;
  // the game's story looks for a character: [Look] (CONTRACT.md)
  const storyLooks = async () => [];
  // the save's outfit slots for a character (GET /api/outfit-editor through host): [Look], [] without a save
  const saveOutfits = async () => [];
  // garment names in the page's language: {id: name} for the given ids (GET /api/garment-names through host)
  const names = async () => ({});
  function dispose() { items.lucia.clear(); items.jason.clear(); loaded.lucia = loaded.jason = null; }
  return {load, ready, query, item, group, categories, thumb, storyLooks, saveOutfits, names, dispose};
}
