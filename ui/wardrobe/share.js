// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's Share sheet (lane G; ui/wardrobe/CONTRACT.md, "share.js"): the draft as an SG1 code and a
// .sgoutfit.json file (window.SGOutfitShare, ui/outfitshare.js, the same format as the engine's outfitshare.py), a link
// that opens the look in the web demo (the outfit in the address's #fragment, so nothing goes to a server), a share card
// PNG (lighting.capture), and Import: a code, file or link read back, skipping what doesn't fit and saying so.
//
// STUB (contract 1): code() uses SGOutfitShare when the page has it; the rest answers empty. Lane G replaces the bodies,
// keeping every name and shape in CONTRACT.md.
export const NAME = 'share';
export const LANE = 'G';
export const LINK_PREFIX = '#wdx=';                  // the deep link's fragment: #wdx=<SG1 code>

export function create(ctx = {}) {
  const share = () => (typeof window !== 'undefined' ? window.SGOutfitShare : null);
  const draft = who => ctx.store?.outfit(who) || null;
  // the sheet (a dialog in the shell's 'overlay' region)
  function open() { ctx.bus?.emit('share:open', {}); }
  function close() {}
  // the draft as an SG1 code ('' when it can't be one: no pieces, or a piece without a state yet)
  function code(who) {
    const o = draft(who), S = share();
    if (!S || !o || !o.pieces.length || o.pieces.some(p => !p.state)) return '';
    try { return S.encode(o.who, o.pieces.map(p => [p.id, p.state]), o.label || '00000000', o.flag || 0); } catch { return ''; }
  }
  // the draft as .sgoutfit.json text ('' when it can't be one)
  function file(who) { void who; return ''; }
  // the web demo link for the draft ('' when it can't be one)
  function link(who) { const c = code(who); return c ? LINK_PREFIX + c : ''; }
  // a location hash -> {outfit, skipped} | null when it isn't one of ours
  function readLink(hash) { void hash; return null; }
  // pasted text (a code, file text or link) -> Promise<{outfit, skipped: [{id, why}]} | {error: code}>
  async function importText(text) { void text; return {error: 'not_yet'}; }
  // a share card picture: Promise<Blob | null>
  async function card(who) { void who; return null; }
  function dispose() {}
  return {open, close, code, file, link, readLink, importText, card, dispose};
}
