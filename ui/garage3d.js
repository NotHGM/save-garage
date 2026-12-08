// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Garage's 3D editor (1.51.0): what to load for a car of the Save Garage 3D assets, read from their manifest.json
// (format "save-garage-web3d/1", made by the web3d export from the game's own files), with the mods and the livery the
// player picks. No three.js here: app.js reads the manifest with readGarage() and hands assemble()'s answer to the
// Showroom (viewer3d.js), which loads the files.
//
// THE FORMAT (vehicles, keyed by the model hash):
//   body: [{file, bytes}]          the car's body, always shown
//   pieces: {key: {file, bytes, role, part}}   wheels, brakes, switchable parts; role is part, switch, wheel or brake
//   palettes: [[#rrggbb, ...]]     the game's colour lists for the model
//   configurations: {n: {colour_rgb, paint_linear, pieces: [key], body_hidden: [node], emergency, exact}}
//                                  the game's configurations (carvariations): which pieces, which body nodes to hide,
//                                  the paint; emergency: a police or emergency configuration (lamps with siren patterns)
//   mods: {part: {slot, pieces: [key], hides: [node]}}  every mod part of the model: its slot (joaat of the slot name,
//                                  mod_slots at the top names them), the pieces it shows and the body nodes it hides
//   decals: {part: {file, bytes, hd, slot}}  the stickers a part puts on the car (a livery), as decal meshes; slot: the
//                                  slot it goes in (a livery that is only stickers has no mods entry: it gets one here)
//   configurations[n].implied      parts the configuration's part groups bring for slots it names nothing in (the
//                                  Police Tempesta's livery): their decals are shown with its own parts'
//   configurations[n].parts / .slots  the configuration's part words, and its part in each mod slot (its stock parts)
//   configurations[n].hd: {file, bytes}  the whole configuration in high detail, every part fitted (LOD0, full maps)
//   pieces[key].hd: {file, bytes}  a piece in high detail, where the export made one
// COLOURS: the game stores a car's colours (colour_rgb, the palettes) as linear RGB, which is why they all read dark;
// this hands the Showroom sRGB, so a configuration's silver is silver (GTA VI Explorer shows the '19 Buffalo so).
// A MOD in the editor is a part in one of the model's slots (one part per slot, as the game fits them): assemble()
// takes the configuration's pieces, drops those of the part it had in that slot, adds the new part's and its decals.

export const HEX = /^[0-9a-f]{8}$/;
const FILE = /^(?!.*\.\.)[A-Za-z0-9_-][A-Za-z0-9_./@-]{0,200}\.glb$/;
const RGB = /^#[0-9a-fA-F]{6}$/;
const KEY = /^[0-9a-z_@-]{1,60}$/i;
const MAX_CONFIGS = 200, MAX_PIECES = 2000, MAX_MODS = 600;

// a file of the manifest as a model source under the assets address, or null: no other address is ever made
export function srcOf(x, base) {
  if (!x || typeof x.file !== 'string' || !FILE.test(x.file)) return null;
  const url = new URL(x.file, base).href;
  if (!url.startsWith(base)) return null;
  const n = Number.isFinite(x.bytes) ? x.bytes : x.size;
  return {url, size: Number.isFinite(n) && n > 0 ? n : 0, meshopt: true};
}
const hexList = (a, max = 400) => (Array.isArray(a) ? a : []).filter(k => typeof k === 'string' && HEX.test(k.toLowerCase())).map(k => k.toLowerCase()).slice(0, max);
function tierOf(t, base) {
  if (!t || typeof t !== 'object') return null;
  const body = (Array.isArray(t.body) ? t.body : []).map(b => srcOf(b, base)).filter(Boolean).slice(0, 8);
  if (!body.length) return null;
  const pieces = {};
  for (const [k, p] of Object.entries(t.pieces || {}).slice(0, MAX_PIECES)) {
    const s = srcOf(p, base);
    if (s && KEY.test(k)) pieces[k] = {src: s, hd: srcOf(p.hd, base), role: typeof p.role === 'string' ? p.role.slice(0, 20) : '',
      part: typeof p.part === 'string' && HEX.test(p.part) ? p.part : null};
  }
  return {body, pieces};
}

// linear RGB (0..1) as sRGB '#rrggbb'
export function linToHex(r, g, b) {
  const s = v => { v = Math.min(1, Math.max(0, v)); return Math.round(255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)); };
  return '#' + [r, g, b].map(v => s(v).toString(16).padStart(2, '0')).join('');
}
// a colour the game stores ('#rrggbb' read as linear) as sRGB
export function gameColour(hex) {
  if (!RGB.test(hex || '')) return null;
  const n = parseInt(hex.slice(1), 16);
  return linToHex((n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255);
}

// the vehicles of a web3d manifest, checked: {hash: {name, make, tiers: {web, hd?}, palettes, configs, mods, decals,
// slotNames}}
export function readGarage(j, base) {
  const out = {};
  if (!j || typeof j !== 'object' || !String(j.format || '').startsWith('save-garage-web3d/')) return out;
  const slotNames = {};
  for (const [h, n] of Object.entries(j.mod_slots || {})) if (HEX.test(h) && typeof n === 'string' && /^[a-z0-9_]{1,40}$/.test(n)) slotNames[h] = n;
  for (const [h, x] of Object.entries(j.vehicles || {})) {
    if (!HEX.test(h) || !x || typeof x !== 'object') continue;
    const web = tierOf(x, base);
    if (!web) continue;
    const hd = tierOf(x.tiers?.hd || x.hd, base);
    const mods = {};
    for (const [p, m] of Object.entries(x.mods || {}).slice(0, MAX_MODS)) {
      if (!HEX.test(p) || !m || typeof m !== 'object' || !HEX.test(m.slot || '')) continue;
      mods[p] = {slot: m.slot, pieces: (Array.isArray(m.pieces) ? m.pieces : []).filter(k => typeof k === 'string' && web.pieces[k]).slice(0, 60),
        hides: (Array.isArray(m.hides) ? m.hides : []).filter(k => typeof k === 'string').map(k => k.slice(0, 120)).slice(0, 60)};
    }
    // a piece the manifest names a part for, and the part not in the mods table: its slot is unknown, but its pieces are
    for (const [k, p] of Object.entries(web.pieces)) if (p.part && mods[p.part] && !mods[p.part].pieces.includes(k) && !(x.mods?.[p.part]?.pieces)) mods[p.part].pieces.push(k);
    const decals = {};
    for (const [p, d] of Object.entries(x.decals || {}).slice(0, MAX_MODS)) {
      const s = HEX.test(p) && srcOf(d, base);
      if (!s) continue;
      decals[p] = {src: s, hd: srcOf(d.hd, base)};
      // a livery that is only stickers: a part of its slot all the same, so it can be picked and swapped
      if (!mods[p] && HEX.test(d.slot || '')) mods[p] = {slot: d.slot, pieces: [], hides: []};
    }
    const configs = {};
    for (const [n, c] of Object.entries(x.configurations || {}).slice(0, MAX_CONFIGS)) {
      if (!/^\d{1,3}$/.test(n) || !c || typeof c !== 'object') continue;
      const lin = Array.isArray(c.paint_linear) && c.paint_linear.length === 3 && c.paint_linear.every(v => Number.isFinite(v) && v >= 0 && v <= 1) ? c.paint_linear : null;
      const slots = {};
      for (const [sl, p] of Object.entries(c.slots || {})) if (HEX.test(sl) && HEX.test(p || '')) slots[sl] = p;
      const parts = hexList(c.parts, 600), implied = hexList(c.implied, 60).filter(p => !parts.includes(p));
      for (const p of [...parts, ...implied]) if (mods[p] && !slots[mods[p].slot]) slots[mods[p].slot] = p;
      configs[n] = {pieces: (Array.isArray(c.pieces) ? c.pieces : []).filter(k => typeof k === 'string' && (web.pieces[k] || hd?.pieces[k])).slice(0, MAX_PIECES),
        hidden: (Array.isArray(c.body_hidden) ? c.body_hidden : []).filter(k => typeof k === 'string').map(k => k.slice(0, 120)).slice(0, 400),
        paint: lin ? linToHex(...lin) : gameColour(c.colour_rgb), parts, implied, slots, hd: srcOf(c.hd, base),
        emergency: c.emergency === true, exact: c.exact !== false};
    }
    const palettes = (Array.isArray(x.palettes) ? x.palettes : []).slice(0, 8)
      .map(p => (Array.isArray(p) ? p : []).filter(c => RGB.test(c)).map(c => gameColour(c.toLowerCase())).slice(0, 160));
    out[h] = {name: typeof x.display_name === 'string' ? x.display_name.slice(0, 60) : '', make: typeof x.make === 'string' ? x.make.slice(0, 40) : '',
      tiers: hd ? {web, hd} : {web}, palettes, configs, mods, decals, slotNames};
  }
  return out;
}

// the pieces only a police or emergency configuration has (no civilian configuration of the model has them): its light
// bar, lamps and push bar. The viewer looks for the lamps among them.
export function sirenPieces(v, n) {
  const c = v?.configs?.[n];
  if (!c?.emergency) return new Set();
  const civil = new Set();
  for (const x of Object.values(v.configs)) if (!x.emergency) for (const k of x.pieces) civil.add(k);
  return new Set(c.pieces.filter(k => !civil.has(k)));
}

// the pieces of a part: the mods table's, else every piece the manifest marks with the part
function piecesOf(v, part) {
  const m = v.mods?.[part];
  if (m?.pieces?.length) return m.pieces;
  return Object.entries(v.tiers.web.pieces).filter(([, p]) => p.part === part).map(([k]) => k);
}

// the part in each slot for configuration n with the player's mods on top: {slot: part}; mods {slot: part | null},
// null (or a part not of that slot) leaving the configuration's own
export function fitted(v, n, mods = {}) {
  const c = v?.configs?.[String(n)];
  if (!c) return {};
  const out = {...c.slots};
  for (const [sl, p] of Object.entries(mods || {})) if (HEX.test(sl) && p && v.mods?.[p]?.slot === sl) out[sl] = p;
  return out;
}

// what the Showroom loads for configuration n at a tier with the player's mods ({slot: part}): {files: [{src, siren,
// role}], hidden, paint, tier, bytes, exact, missing}, or null when the configuration isn't in the manifest. missing:
// the mod parts picked that have no 3D model in the assets (the car is shown without them). clear (1.55.0): slots
// whose part comes from another car (foreignFiles): the configuration's own part of each comes off, nothing goes in;
// its wheels stay loaded but hidden (ref), as the bones the other car's wheels are put on
export function assemble(v, n, tier = 'web', {mods = {}, clear = []} = {}) {
  const c = v?.configs?.[String(n)];
  if (!c) return null;
  const W = v.tiers.web, T = v.tiers.hd || W, siren = sirenPieces(v, String(n));
  const now = fitted(v, n, mods), drop = new Set(), add = [], parts = new Set([...c.parts, ...(c.implied || [])]), missing = [];
  let hidden = [...c.hidden];
  const refs = new Set();                                 // wheels taken off: kept hidden, their bones place the new ones
  for (const sl of clear) {
    const was = c.slots[sl];
    delete now[sl];
    if (!HEX.test(sl) || !was) continue;
    for (const k of piecesOf(v, was)) { drop.add(k); if (['wheel', 'brake'].includes(W.pieces[k]?.role)) refs.add(k); }
    parts.delete(was);
    const h = new Set(v.mods[was]?.hides || []); hidden = hidden.filter(x => !h.has(x));
  }
  // implied parts bring their decals: their models are in the configuration's own export already (SixNG fits a
  // configuration's part groups), so no piece is added for them
  for (const [sl, p] of Object.entries(now)) {
    const was = c.slots[sl];
    if (p === was) continue;
    if (was) { for (const k of piecesOf(v, was)) drop.add(k); parts.delete(was); const h = new Set(v.mods[was]?.hides || []); hidden = hidden.filter(x => !h.has(x)); }
    parts.add(p);
    const ks = piecesOf(v, p);
    if (!ks.length && !v.decals[p]) missing.push(p);
    add.push(...ks);
    hidden.push(...(v.mods[p]?.hides || []));
  }
  const changed = drop.size > 0 || add.length > 0 || clear.length > 0;
  const files = [];
  const hdTier = tier === 'hd';
  // high detail: the configuration's own whole-car file while nothing is changed, else each piece's high-detail file
  // where the export made one, the web file where not
  if (hdTier && !changed && c.hd) {
    files.push({src: c.hd, siren: false, role: 'body'});
    hidden = [];
  } else {
    for (const src of (hdTier && v.tiers.hd ? T : W).body) files.push({src, siren: false, role: 'body'});
    for (const k of new Set([...c.pieces.filter(k => !drop.has(k)), ...add])) {
      const p = (hdTier && v.tiers.hd?.pieces[k]) || W.pieces[k];
      if (!p) continue;
      files.push({src: hdTier && p.hd ? p.hd : p.src, siren: siren.has(k), role: p.role === 'wheel' || p.role === 'brake' ? 'wheel' : 'part'});
    }
    for (const k of refs) { const p = W.pieces[k]; if (p && !add.includes(k)) files.push({src: p.src, siren: false, role: 'wheel', ref: true}); }
  }
  for (const p of parts) { const d = v.decals[p]; if (d) files.push({src: hdTier && d.hd ? d.hd : d.src, siren: false, role: 'decal'}); }
  return {files, hidden, paint: c.paint, tier: hdTier ? 'hd' : 'web', exact: c.exact, changed, missing,
    bytes: files.reduce((a, f) => a + (f.src.size || 0), 0)};
}

// PARTS FROM OTHER CARS (1.55.0, garage.py; experimental): the files of another model's part (v: that model's entry)
// to show on this car: its pieces and stickers, marked foreign. The game fits a part on the car's own bones of the
// names the part is modelled around, so the Showroom moves each of their bones onto this car's bone of that name
// (viewer3d.js fitForeign); a bone this car hasn't got leaves the piece where it sits on its own model. [] when the
// assets have no model of it
export function foreignFiles(v, part, tier = 'web') {
  if (!v || !HEX.test(part || '')) return [];
  const hd = tier === 'hd', out = [];
  for (const k of piecesOf(v, part)) {
    const p = (hd && v.tiers.hd?.pieces[k]) || v.tiers.web.pieces[k];
    if (p) out.push({src: hd && p.hd ? p.hd : p.src, siren: false, role: p.role === 'wheel' || p.role === 'brake' ? 'wheel' : 'part', foreign: true});
  }
  const d = v.decals?.[part];
  if (d) out.push({src: hd && d.hd ? d.hd : d.src, siren: false, role: 'decal', foreign: true});
  return out;
}

// the configuration closest to a car's record (its part words, hex): most words shared, fewest left over
export function closestConfig(v, words) {
  const w = new Set(hexList(words, 2000));
  let best = null, score = -1;
  for (const [n, c] of Object.entries(v?.configs || {})) {
    if (!c.parts.length) continue;
    let both = 0;
    for (const p of c.parts) if (w.has(p)) both++;
    const s = both / (c.parts.length + w.size - both || 1);
    if (s > score) { score = s; best = n; }
  }
  return best ?? Object.keys(v?.configs || {})[0] ?? null;
}

// a car's mods as read from its record words: {slot: part} for every slot where the record's part isn't the
// configuration's own
export function modsFromWords(v, n, words) {
  const c = v?.configs?.[String(n)], out = {};
  if (!c) return out;
  for (const p of hexList(words, 2000)) { const sl = v.mods?.[p]?.slot; if (sl && c.slots[sl] !== p) out[sl] = p; }
  return out;
}

// the parts a slot can take on this model (the manifest's mods table), the configuration's own first
export function slotOptions(v, slot, n) {
  const own = v?.configs?.[String(n)]?.slots?.[slot];
  const all = Object.entries(v?.mods || {}).filter(([, m]) => m.slot === slot).map(([p]) => p);
  return own ? [own, ...all.filter(p => p !== own)] : all;
}
export const hasModel = (v, part) => !!(v && (piecesOf(v, part).length || v.decals?.[part]));

// the colours a car can be painted, from the game's palettes for the model: the configuration's own first, no repeats
export function swatches(v, n, max = 24) {
  const out = [], seen = new Set();
  const add = c => { if (c && !seen.has(c)) { seen.add(c); out.push(c); } };
  add(v?.configs?.[String(n)]?.paint);
  for (const p of v?.palettes || []) for (const c of p) { if (out.length >= max) break; add(c); }
  return out;
}

// the tier to start on: always the web tier. 1.51.0 to 1.53.1 started a desktop with a fast connection on high detail,
// which ran the Windows app's page out of memory in the Mod shop (issue #172); since 1.54.0 high detail loads only when
// the player picks High (ui/quality3d.js keeps the pick), so nothing starts on it. Kept for older callers.
export function defaultTier() {
  return 'web';
}
