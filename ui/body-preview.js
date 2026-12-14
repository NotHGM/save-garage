// Save Garage - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
import * as THREE from 'three';
import * as hair from './wardrobe/viewer-hair.js';
import * as look from './wardrobe/viewer-look.js';
import {greenUp} from './wardrobe/avatar-stream.js';
import * as npc from './wardrobe/viewer-npc.js';
import {bodyPose} from './body3d.js';

// The Wardrobe's +1/-1 files are absolute local transforms, each exported
// against neutral. Subtract neutral first: applying a whole file directly
// would reset unrelated parts of Lucia's or Jason's preset.
export function controlName(label) {
  const [group, part] = label.split(': ');
  if (group === 'Muscle' || group === 'Weight') {
    return 'gc' + group.toLowerCase() + (part === 'obliques' ? 'muffin' : part.replaceAll(' ', ''));
  }
  return ({
    'Chest: height': 'gcchestheight', 'Chest: lift': 'gcbreastheight',
    'Breasts: spacing': 'gcbreastspacing', 'Breasts: plastic': 'gcplasticbreasts',
    'Belly: roundness': 'gcbellyround', 'Chest: volume': 'gcbreasts', 'Butt: shape': 'gcbutt',
    'Hip: height': 'gchipheight', 'Thigh: upper width': 'gchipwidth'
  })[label];
}

export function poseDelta(rest, neutral, target) {
  const changes = new Map();
  for (const key of new Set([...Object.keys(neutral), ...Object.keys(target)])) {
    const home = rest.get(key);
    if (!home) continue;
    const read = (pose, field, i) => {
      const v = pose[key]?.[field];
      if (!v) return home[i].clone();
      if (!Array.isArray(v) || v.length !== (i === 1 ? 4 : 3) || !v.every(Number.isFinite)) throw new Error('Invalid pose');
      return home[i].clone().fromArray(v);
    };
    const t = read(target, 't', 0).sub(read(neutral, 't', 0));
    const r = read(target, 'r', 1).normalize().multiply(read(neutral, 'r', 1).normalize().invert());
    const s = read(target, 's', 2).divide(read(neutral, 's', 2));
    if (!s.toArray().every(x => Number.isFinite(x) && x > 0)) continue;
    if (t.lengthSq() < 1e-12 && Math.abs(r.w) > 1 - 1e-12 && s.toArray().every(x => Math.abs(x - 1) < 1e-6)) continue;
    changes.set(key, {t, r, s});
  }
  return changes;
}

export function blendPose(rest, deltas, amounts) {
  const mixed = new Map(), fallback = {};
  // Fixed order makes overlapping rotations independent of the drag order.
  for (const label of Object.keys(amounts).sort()) {
    const value = amounts[label], control = controlName(label);
    if (!control || !Number.isFinite(value) || !value || Math.abs(value) > 1) continue;
    const minus = value < 0 && deltas.has(control + '-1');
    const delta = deltas.get(control + (minus ? '-1' : '+1'));
    if (!delta?.size) { fallback[label] = value; continue; }
    const w = minus ? -value : value;
    for (const [key, change] of delta) {
      if (!rest.has(key)) continue;
      if (!mixed.has(key)) mixed.set(key, rest.get(key).map(v => v.clone()));
      const [t, r, s] = mixed.get(key);
      t.addScaledVector(change.t, w);
      const q = new THREE.Quaternion().slerp(change.r, Math.abs(w));
      r.premultiply(w < 0 ? q.invert() : q);
      // When only +1 exists, mirror the relative scale by its reciprocal.
      const scale = new THREE.Vector3(1, 1, 1).lerp(change.s, Math.abs(w));
      if (w < 0) s.divide(scale); else s.multiply(scale);
    }
  }
  const bones = {};
  for (const [key, [t, r, s]] of mixed) bones[key] = {t: t.toArray(), r: r.toArray(), s: s.toArray()};
  return {bones, fallback};
}

// Fetch the same controls regardless of a save's contents. Prioritise chest
// controls, limit concurrent downloads and cancel on character change.
const controlCache = new Map();
async function loadControls(urls, rest, signal, ready) {
  if (!urls?.neutral) return;
  async function read(url) {
    if (controlCache.has(url)) return controlCache.get(url);
    const response = await fetch(url, {credentials: 'omit', referrerPolicy: 'no-referrer', signal});
    if (!response.ok) throw new Error('Pose unavailable');
    const {bones} = await response.json();
    if (!bones || typeof bones !== 'object') throw new Error('Missing pose bones');
    if (controlCache.size >= 128) controlCache.delete(controlCache.keys().next().value);
    controlCache.set(url, bones);
    return bones;
  }
  const neutral = await read(urls.neutral);
  const keys = Object.keys(urls).filter(k => /^gc(?:weight[a-z]+|muscle[a-z]+|chestheight|breastheight|breasts|breastspacing|plasticbreasts|bellyround|butt|hipheight|hipwidth)[+-]1$/.test(k))
    .sort((a, b) => Number(/chest|breast/.test(b)) - Number(/chest|breast/.test(a)));
  async function next() {
    while (keys.length && !signal.aborted) {
      const key = keys.shift();
      try {
        const delta = poseDelta(rest, neutral, await read(urls[key]));
        if (!signal.aborted) ready(key, delta);
      } catch { /* Missing files retain the geometric estimate. */ }
    }
  }
  await Promise.all(Array.from({length: 4}, next));
}

const clamp = x => Math.max(0, Math.min(1, x));

// Some garments carry almost none of the fine chest weights. For close-fitting
// tops, transfer the underlying surface weights once in bind space. Retain the
// original rig at hems and wherever the fabric is far from the skin.
function fitChest(root, garments) {
  const cell = .045, grid = new Map();
  const key = (x, y, z) => (x * 1024 + y) * 1024 + z;
  const index = p => [p.x, p.y, p.z].map(x => Math.floor(x / cell));
  const point = (o, i) => new THREE.Vector3().fromBufferAttribute(o.geometry.attributes.position, i).applyMatrix4(o.bindMatrix);
  root.traverse(o => {
    if (!o.isSkinnedMesh || o.userData.sgLayer == null || ![].concat(o.material).some(look.isSkin)) return;
    const {skinIndex, skinWeight, position} = o.geometry.attributes;
    const flags = o.skeleton.bones.map(b => /Breast|Pectoralis|Cleavage|Sternum|BraStrap|PecUpper/.test(b.name));
    for (let i = 0; i < position.count; i++) {
      let w = 0;
      for (let k = 0; k < 4; k++) if (flags[skinIndex.getComponent(i, k)]) w += skinWeight.getComponent(i, k);
      if (w < .01) continue;
      const p = point(o, i), id = key(...index(p));
      if (!grid.has(id)) grid.set(id, []);
      grid.get(id).push({p, i, skinIndex, skinWeight, skeleton: o.skeleton});
    }
  });
  if (!grid.size) return;
  for (const garment of garments) garment.traverse(o => {
    if (!o.isSkinnedMesh) return;
    const g = o.geometry, {skinIndex, skinWeight, position} = g.attributes;
    const bones = [...o.skeleton.bones], inverses = [...o.skeleton.boneInverses];
    const ids = new Map(), indices = new Uint16Array(position.count * 4), weights = new Float32Array(indices.length);
    for (let i = 0; i < position.count; i++) {
      const p = point(o, i), [a, b, c] = index(p), nearby = [];
      for (let x = a - 1; x <= a + 1; x++) for (let y = b - 1; y <= b + 1; y++) for (let z = c - 1; z <= c + 1; z++) {
        const group = grid.get(key(x, y, z));
        if (group) for (const v of group) {
          const d = v.p.distanceToSquared(p);
          if (d < cell * cell) nearby.push({v, d});
        }
      }
      const mix = new Map();
      const add = (id, w) => mix.set(id, (mix.get(id) || 0) + w);
      const closest = nearby.sort((x, y) => x.d - y.d).slice(0, 4);
      const f = closest.length ? clamp((cell - Math.sqrt(closest[0].d)) / .022) : 0;
      for (let k = 0; k < 4; k++) add(skinIndex.getComponent(i, k), (1 - f) * skinWeight.getComponent(i, k));
      const sum = closest.reduce((s, x) => s + 1 / (x.d + 1e-5), 0);
      for (const {v, d} of closest) for (let k = 0; k < 4; k++) {
        const j = v.skinIndex.getComponent(v.i, k), bone = v.skeleton.bones[j];
        if (!ids.has(bone)) {
          ids.set(bone, bones.length);
          bones.push(bone);
          inverses.push(v.skeleton.boneInverses[j]);
        }
        add(ids.get(bone), f * v.skinWeight.getComponent(v.i, k) / ((d + 1e-5) * sum));
      }
      const top = [...mix].sort((x, y) => y[1] - x[1]).slice(0, 4);
      const total = top.reduce((s, pair) => s + pair[1], 0);
      if (!(total > 0)) continue;
      top.forEach(([id, w], k) => { indices[i * 4 + k] = id; weights[i * 4 + k] = w / total; });
    }
    if (!ids.size) return;
    g.setAttribute('skinIndex', new THREE.BufferAttribute(indices, 4));
    g.setAttribute('skinWeight', new THREE.BufferAttribute(weights, 4));
    o.bind(new THREE.Skeleton(bones, inverses), o.bindMatrix);
  });
}

// Read only the Wardrobe's validated character assets. A staged player-model
// hash may identify the same entry as a named Character look.
let indexCache;
async function resolveCharacter(character, who, assets, model) {
  if (model === 'own') return character;
  if (!assets?.base || model === 'mixed') return null;
  const path = /^(?!.*\.\.)[A-Za-z0-9_./-]+\.json$/.test(assets.npc) ? assets.npc : npc.INDEX;
  const url = new URL(path, assets.base).href;
  if (!url.startsWith(assets.base)) return null;
  if (indexCache?.url !== url) {
    const data = fetch(url, {credentials: 'omit', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout?.(20000)})
      .then(r => { if (!r.ok) throw new Error('No NPC index'); return r.json(); }).then(doc => ({doc, parsed: npc.readIndex(doc, assets.base)}));
    indexCache = {url, data};
  }
  const current = indexCache;
  const {doc, parsed} = await current.data.catch(error => {
    if (indexCache === current) indexCache = null;
    throw error;
  });
  let id = model;
  if (model.startsWith('#')) {
    const hash = model.slice(1).toLowerCase().replace(/^0x/, '');
    id = Object.keys(parsed?.[who] || {}).find(k => doc.looks[who][k].hash === hash);
  }
  const selected = npc.charFor(character, parsed?.[who]?.[id]);
  // Several NPC exports have only eyebrows. Keep those and attach just the
  // player's scalp strands in that case.
  if (selected && !doc.looks[who][id].hair?.pieces?.some(p => p.slot === 'hair')) {
    selected.scalp = character.hair;
  }
  return selected;
}

// Keep the shipped scale approximation for controls without a usable rig export.
// A control contributes through exactly one of the two paths, including while loading.
export function previewPose(rest, deltas, values) {
  const {bones, fallback} = blendPose(rest, deltas, values);
  for (const [name, {s}] of Object.entries(bodyPose(fallback).bones)) {
    if (bones[name]) bones[name].s = bones[name].s.map((v, i) => v * s[i]);
    else bones[name] = {s};
  }
  return {bones};
}

// The control files are sparse, absolute PLAYER poses. For a bone omitted by
// neutral, subtract the player's rest transform even when viewing an NPC.
// Otherwise the difference between two characters becomes part of the slider.
const referenceRigs = new WeakMap();
async function referenceRig(viewer, player, signal, disposeTree) {
  if (referenceRigs.has(player)) return referenceRigs.get(player);
  const root = await viewer.open(player.base.web, {signal});
  const reference = new Map();
  try {
    root.traverse(b => {
      if (b.isBone && !reference.has(b.name)) reference.set(b.name, [b.position.clone(), b.quaternion.clone(), b.scale.clone()]);
    });
    referenceRigs.set(player, reference);
    return reference;
  } finally { disposeTree(root); }
}

export function bindControls(viewer, player, signal, redraw, disposeTree) {
  const {rest} = viewer.base, deltas = new Map();
  let pending = false;
  referenceRig(viewer, player, signal, disposeTree).then(reference => loadControls(player.poses, reference, signal, (key, delta) => {
    deltas.set(key, delta);
    if (!pending) {
      pending = true;
      requestAnimationFrame(() => {
        pending = false;
        if (!signal.aborted) redraw();
      });
    }
  })).catch(() => {}); // No neutral file: retain bodyPose.
  return values => previewPose(rest, deltas, values);
}

// Load a complete outfit before swapping the visible body. Keep all geometry
// local to this viewer: fitting a top must never change the Wardrobe's cache.
export async function dress(viewer, player, {who, model, pieces, assets, baked, tier, signal, disposeTree}) {
  const C = await resolveCharacter(player, who, assets, model);
  const slots = new Set(pieces.map(g => g.slot));
  if (!C || (!baked && !slots.has('full') && !(slots.has('bottom') && (slots.has('top') || slots.has('outer'))))) {
    throw Object.assign(new Error('No complete model'), {code: 'none'});
  }
  const pending = new Set();
  async function open(src) {
    signal.throwIfAborted();
    const obj = await viewer.open(src, {signal});
    pending.add(obj);
    signal.throwIfAborted();
    look.fixNormals(obj, greenUp(src.url));
    return obj;
  }
  try {
    const root = await open(tier(baked?.src || C.base));
    const clothes = [];
    for (const g of pieces) clothes.push(await open(tier(g.src)));
    look.weldSeams(THREE, root);
    look.markInset(THREE, root);
    look.patchTree(THREE, root, look.pieceUniforms(THREE), {base: true});
    viewer.useBase(root, {meshLayers: baked ? {} : C.layers});
    pending.delete(root);
    if (C === player && !baked) referenceRigs.set(player, viewer.base.rest);
    const covered = new Set(pieces.flatMap(g => (g.hides || []).map(([layer]) => layer)));
    root.traverse(o => {
      if (covered.has(o.userData.sgLayer)) for (const m of [].concat(o.material || [])) {
        if (m.userData.sgInset) m.userData.sgInset.value = slots.has('full') ? .028 : .015;
      }
    });
    clothes.forEach((obj, i) => {
      const {layer, hides, tint} = pieces[i];
      look.patchTree(THREE, obj, look.pieceUniforms(THREE));
      viewer.putSlot('fit-' + i, obj, {layer, hides, tint, defer: true});
      pending.delete(obj);
    });
    if (who === 'lucia') fitChest(root, clothes.filter((_, i) => ['top', 'full'].includes(pieces[i].slot)));
    viewer.cull(false);
    const head = viewer.base.bones.get('SKEL_Head');
    // Parent strand files to the head in bind space so they follow stance and idle.
    for (const files of [C.scalp, baked ? baked.hair : C.hair]) {
      if (!files || !head) continue;
      try {
        const src = tier(files), obj = await open(src);
        if (files === C.scalp) {
          const remove = [];
          obj.traverse(o => { if (o.isLine && hair.slotOf(o) !== 'hair') remove.push(o); });
          for (const line of remove) { line.removeFromParent(); disposeTree(line); }
        }
        const shared = hair.sharedUniforms(THREE);
        viewer.renderer.getDrawingBufferSize(shared.sgRes.value);
        await hair.buildAll(THREE, obj, {shared, tier: src === files.hdp ? 'hdp' : src === files.hd ? 'hd' : 'web',
          phone: viewer.quality !== 'hd', msaa: viewer.quality !== 'simple'});
        signal.throwIfAborted();
        look.patchTree(THREE, obj, look.pieceUniforms(THREE), {shared, lod: hair.hairLod(THREE)});
        head.attach(obj);
        pending.delete(obj);
      } catch { signal.throwIfAborted(); } // Hair is optional.
    }
  } finally {
    pending.forEach(disposeTree);
  }
}
