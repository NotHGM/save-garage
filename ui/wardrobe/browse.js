// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Browse panel (lane D; ui/wardrobe/CONTRACT.md, "browse.js"): search (ui/garmentsearch.js, in the
// page's language and English), category chips with counts, facets, a virtualised grid or dense list (fewer than 60
// tiles in the DOM), one tile per model with its colours as swatches, tile states, roving keyboard focus, and hover or
// long-press previews. It reads data.query() and data.item(), keeps its choices in the store's 'browse' slice, and tells
// the bus item:try, item:preview, item:preview-end and item:fav. It never changes the outfit itself.
//
// STUB (contract 1): mount() draws an empty panel. Lane D replaces the bodies, keeping every name and shape in
// CONTRACT.md.
export const NAME = 'browse';
export const LANE = 'D';
export const PREVIEW_DELAY = 120;                      // ms of hover (or long-press) before a preview starts
export const MAX_TILES = 60;                           // tile elements in the DOM at once

export function create(ctx = {}) {
  let el = null;
  // the panel into its region (the shell's 'browse' element)
  function mount(host) {
    el = host;
    if (el) el.insertAdjacentHTML('beforeend', '<div class="wdx-browse-body" data-wdx-browse></div>');
  }
  // query again and redraw the visible tiles (after a load, a language change, a status change)
  function refresh() {}
  // a category (CATEGORIES key or 'all') and optional sub key; tells the viewer to auto-frame when the store allows it
  function setCategory(cat, sub = 'all') { const s = ctx.store; if (s) s.set({browse: {...s.get().browse, cat, sub}}); }
  function focusSearch() { el?.querySelector('input[type="search"]')?.focus(); }
  // scroll an item's tile into view and focus it (a pick on the model, a chip)
  function reveal(id) { void id; }
  function dispose() { el?.querySelector('[data-wdx-browse]')?.remove(); el = null; }
  return {mount, refresh, setCategory, focusSearch, reveal, dispose};
}
