// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's lighting, backdrops and Photo mode (lane B; ui/wardrobe/CONTRACT.md, "lighting.js"): our own named
// moods (real three.js lights, never colour washes over the picture), up to MAX_LIGHTS extra lights, the backdrops
// (plain colour, gradient, the game's walk-in wardrobe from our own export, transparent for photos), and Photo mode
// (framing grid, aspect presets, supersampled PNG through viewer.renderTo). It hands the viewer a stage object
// (viewer.setStage) and keeps its choices in the store's 'lighting' slice.
//
// STUB (contract 1): apply() and backdrop() only record the choice in the store and tell the bus. Lane B replaces the
// bodies, keeping every name and shape in CONTRACT.md.
export const NAME = 'lighting';
export const LANE = 'B';
// [key, English label]: the names are ours (CONTRACT.md, clean room), the default first
export const MOODS = Object.freeze([['neutral', 'Neutral'], ['daylight', 'Daylight'], ['sunset', 'Sunset'], ['neon', 'Neon night'],
  ['spotlight', 'Spotlight'], ['mono', 'Monochrome']]);
export const BACKDROPS = Object.freeze([['plain', 'Plain'], ['gradient', 'Gradient'], ['room', 'Walk-in wardrobe'], ['transparent', 'Transparent']]);
export const MAX_LIGHTS = 3;
// photo aspect presets: [key, width, height]
export const ASPECTS = Object.freeze([['1:1', 1, 1], ['4:5', 4, 5], ['9:16', 9, 16], ['16:9', 16, 9]]);
export const PHOTO_MAX = 4096;                          // the longest side of a photo, in pixels

export function create(ctx = {}) {
  const store = ctx.store, bus = ctx.bus;
  const cur = () => store?.get().lighting || {mood: 'neutral', backdrop: 'plain', colour: '#16152b', lights: []};
  const put = patch => { store?.set({lighting: {...cur(), ...patch}}); bus?.emit('light:change', {mood: cur().mood, backdrop: cur().backdrop}); };
  // its controls (mood and backdrop pickers, Photo) into the stage region; the stage object to the viewer
  function mount(el) { void el; ctx.viewer?.setStage?.({apply() {}, dispose() {}}); }
  function apply(mood) { if (MOODS.some(([k]) => k === mood)) put({mood}); }
  // kind: a BACKDROPS key; colour: '#rrggbb' for plain and gradient
  function backdrop(kind, {colour} = {}) { if (BACKDROPS.some(([k]) => k === kind)) put({backdrop: kind, ...(colour ? {colour} : {})}); }
  // a light: {colour: '#rrggbb', intensity: 0-10, angle: degrees around the character, height: -1..1}; answers its index or -1
  function addLight(l) { const ls = cur().lights; if (ls.length >= MAX_LIGHTS) return -1; put({lights: [...ls, {colour: '#ffffff', intensity: 1, angle: 45, height: 0.3, ...l}]}); return ls.length; }
  function updateLight(i, patch) { const ls = [...cur().lights]; if (!ls[i]) return false; ls[i] = {...ls[i], ...patch}; put({lights: ls}); return true; }
  function removeLight(i) { const ls = cur().lights.filter((_, k) => k !== i); put({lights: ls}); }
  function openPhoto() { store?.set({ui: {...store.get().ui, photo: true}}); bus?.emit('photo:open', {}); }
  function closePhoto() { store?.set({ui: {...store.get().ui, photo: false}}); bus?.emit('photo:close', {}); }
  // a photo: {aspect, long, transparent} -> Promise<Blob | null>
  async function capture({aspect = '4:5', long = 2048, transparent = false} = {}) {
    const a = ASPECTS.find(x => x[0] === aspect) || ASPECTS[1], L = Math.min(PHOTO_MAX, long);
    const [w, h] = a[1] >= a[2] ? [L, Math.round(L * a[2] / a[1])] : [Math.round(L * a[1] / a[2]), L];
    return ctx.viewer?.renderTo ? ctx.viewer.renderTo(w, h, {transparent, scale: 2}) : null;
  }
  function dispose() {}
  return {mount, apply, backdrop, addLight, updateLight, removeLight, openPhoto, closePhoto, capture, dispose};
}
