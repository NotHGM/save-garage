// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's 3D stage (lane A; ui/wardrobe/CONTRACT.md, "viewer.js"): Lucia or Jason in 3D wearing the draft,
// web tier first and HD swapped in place, hover previews, camera presets, click-to-pick, render on demand, and
// renderTo() for photos and share cards. It drives ui/viewer3d.js's Viewer, which it gets from host.viewerModule() (the
// page's one copy, with its guard and game rooms set), never by importing it itself.
//
// STUB (contract 1): no WebGL yet. mount() draws an empty stage box; every call answers at once. Lane A replaces the
// bodies, keeping every name and shape in CONTRACT.md.
export const NAME = 'viewer';
export const LANE = 'A';
// camera presets, in the order of the keys 1 to 7
export const CAMERAS = Object.freeze(['full', 'upper', 'face', 'hands', 'feet', 'back', 'three-quarter']);
// the browse category whose pieces each preset frames (auto-framing; the rest keep the camera where it is)
export const AUTO_FRAME = Object.freeze({shoes: 'feet', hats: 'face', glasses: 'face', jewellery: 'upper', tops: 'upper', bottoms: 'full', full: 'full', hair: 'face'});

export function create(ctx = {}) {
  let el = null, who = '', preset = 'three-quarter', stage = null;
  const emit = (n, d) => ctx.bus?.emit(n, d);
  // draw the stage into its region (the shell's 'stage' element)
  function mount(host) {
    el = host;
    if (el) el.insertAdjacentHTML('beforeend', '<div class="wdx-view" data-wdx-view tabindex="0" role="img" aria-label="3D view"></div>');
  }
  // the base body (and its default hair) for a character; shape: a body shape name from the manifest, '' for the story's
  async function setCharacter(w, {shape = ''} = {}) { who = w; void shape; emit('viewer:ready', {who}); }
  // make the model wear exactly these pieces ([{id, state, hidden}] with their Items): loads what is missing, takes off
  // the rest, culls covered triangles, keeps the camera; answers when the web tier is on screen
  async function dress(pieces = []) { emit('viewer:progress', {loaded: pieces.length, total: pieces.length, hd: {done: 0, total: 0}}); }
  // show an Item on the model without wearing it (web tier only), replacing what shares its slot until endPreview()
  async function preview(id) { void id; }
  function endPreview() {}
  // a camera preset (CAMERAS) or 'reset'; instant under reduced motion
  function camera(name, {instant = false} = {}) { void instant; if (CAMERAS.includes(name)) preset = name; emit('camera:change', {preset}); }
  function highlight(id) { void id; }
  function setHidden(id, hidden) { void id; void hidden; }
  // 'simple' | 'web' | 'hd': rebuilds the view when the tier changes
  async function setQuality(q) { void q; }
  // lane B's stage: {apply(three, scene, renderer, camera)} called whenever the scene is (re)built, and dispose()
  function setStage(s) { stage = s || null; }
  // a still picture: {w, h, transparent, scale} -> Promise<Blob | null> (PNG), drawn off-screen, never resizes the view
  async function renderTo(w, h, opts = {}) { void w; void h; void opts; return null; }
  // performance counters for lane I: {fps, frameMs, drawCalls, triangles, gpuBytes, hd: {done, total}, tier}
  const stats = () => ({fps: 0, frameMs: 0, drawCalls: 0, triangles: 0, gpuBytes: 0, hd: {done: 0, total: 0}, tier: 'web', who, preset, staged: !!stage});
  // the three.js objects for lane B (null until a scene exists): {THREE, scene, camera, renderer, viewer}
  const three = () => null;
  function dispose() { el?.querySelector?.('[data-wdx-view]')?.remove?.(); el = null; stage = null; }
  return {mount, setCharacter, dress, preview, endPreview, camera, highlight, setHidden, setQuality, setStage, renderTo, stats, three, dispose};
}
