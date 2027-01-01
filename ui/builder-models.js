// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's 3D models (an ES module, loaded by builder3d.js): every object and vehicle that can be placed, as
// it looks in the game. The files are Save Garage's own 3D assets (the address the Garage's cars come from), never in
// the app: props/manifest-2.json ("sg-props/1": {props: {key: {file, bytes}}}, keys as engine/placeddata.py) for the
// objects (1.71.0's list; props/manifest.json stays for older versions), props/manifest-3.json for the big pieces added
// after it (fine without), and the Garage's manifest for the vehicles. Without them the view keeps its plain shapes.
//
// createModels({assets, maxAnisotropy}): assets a promise of {base, cars} or null, cars a promise of
// {garage, configs: {model: configuration}} (the Garage's list, which takes longer to come than the address).
//   get(key)  a promise of a new copy, z up, at its own origin in metres (shapes and materials shared), or null
//   size(o)   the box of a copy, [x0, y0, z0, x1, y1, z1]

import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from './vendor/meshoptimizer/meshopt_decoder_reference.js';
import {checkGlb, fetchModel, Showroom} from './viewer3d.js';
import {assemble, srcOf} from './garage3d.js';

const nameOf = n => THREE.PropertyBinding.sanitizeNodeName(String(n));

export function createModels({assets, maxAnisotropy = 1}) {
  const manager = new THREE.LoadingManager();
  manager.setURLModifier(u => (/^(blob|data):/.test(u) ? u : 'data:,'));    // nothing outside the file
  const loader = new GLTFLoader(manager);
  loader.setMeshoptDecoder(MeshoptDecoder);
  loader.register(parser => { parser.textureLoader = new THREE.TextureLoader(parser.options.manager); return {name: 'sg_img'}; });
  const kept = new Map();                                // key -> promise of the model everything is copied from
  let props = null, busy = 0, gone = false;
  const waiting = [];

  async function open(src) {
    const buf = await fetchModel(src);
    checkGlb(buf, {meshopt: true});
    return (await new Promise((res, rej) => loader.parse(buf, '', res, rej))).scene;
  }
  const propList = () => (props ||= (async () => {
    const A = await assets;
    if (!A?.base) return {};
    const out = {}, list = async file => {
      const r = await fetch(A.base + file, {credentials: 'omit', referrerPolicy: 'no-referrer'});
      if (!r.ok) throw new Error('props: HTTP ' + r.status);
      const j = await r.json();
      if (j?.format !== 'sg-props/1') throw new Error('props: format');
      for (const [k, x] of Object.entries(j.props || {}).slice(0, 6000)) { const s = /^[a-z0-9_]{1,40}$/.test(k) && srcOf(x, A.base); if (s) out[k] = s; }
    };
    await Promise.all([list('props/manifest-2.json'), list('props/manifest-3.json').catch(() => {})]);
    return out;
  })().catch(e => { props = null; throw e; }));

  function finish(root) {                                 // shadows, sharp at a slant, and turned from y up to z up
    root.traverse(o => {
      if (!o.isMesh) return;
      o.castShadow = !o.material.transparent; o.receiveShadow = true;
      for (const m of [].concat(o.material)) for (const v of Object.values(m)) if (v?.isTexture) v.anisotropy = maxAnisotropy;
    });
    const up = new THREE.Group();
    up.rotation.x = Math.PI / 2;
    up.add(root);
    return up;
  }
  async function prop(k) {
    const src = (await propList())[k];
    return src ? finish(await open(src)) : null;
  }
  async function vehicle(hash) {
    const A = await (await assets)?.cars, v = A?.garage?.[hash];
    if (!v) return null;
    const want = A.configs?.[hash], n = want !== undefined && v.configs[want] ? want : Object.keys(v.configs)[0], a = assemble(v, n);
    if (!a) return null;
    const car = new THREE.Group(), objs = await Promise.all(a.files.map(f => open(f.src)));
    objs.forEach((o, i) => { o.userData.sgRole = a.files[i].role || 'part'; car.add(o); });
    const hide = new Set(a.hidden.map(nameOf));
    Showroom.prototype.dress.call(null, car);              // the Garage's own paint, glass, chrome and tyres
    const paint = a.paint ? new THREE.Color(a.paint) : null, out = new THREE.Group();
    car.updateMatrixWorld(true);
    car.traverse(o => {                                    // a parked car: its parts where they stand, without the skeleton
      if (!o.isMesh) return;
      for (let p = o; p; p = p.parent) if (hide.has(p.name)) return;
      if (paint && o.material.userData.sgPaint) o.material.color.copy(paint);
      const m = new THREE.Mesh(o.geometry, o.material);
      if (o.isSkinnedMesh) m.geometry = still(o); else o.matrixWorld.decompose(m.position, m.quaternion, m.scale);
      m.renderOrder = o.renderOrder;
      out.add(m);
    });
    const root = finish(out);
    root.traverse(o => { if (o.isMesh) o.receiveShadow = false; });
    return root;
  }
  function still(o) {                                     // a skinned mesh as it stands
    const g = o.geometry.clone(), p = g.getAttribute('position'), nrm = g.getAttribute('normal'), v = new THREE.Vector3(), w = new THREE.Vector3();
    const P = new Float32Array(p.count * 3), N = nrm ? new Float32Array(p.count * 3) : null;
    o.skeleton.update();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      if (N) w.fromBufferAttribute(nrm, i).multiplyScalar(0.01).add(v);
      o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld); v.toArray(P, i * 3);
      if (N) { o.applyBoneTransform(i, w); w.applyMatrix4(o.matrixWorld).sub(v).normalize(); w.toArray(N, i * 3); }
    }
    g.setAttribute('position', new THREE.BufferAttribute(P, 3));
    if (N) g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
    g.deleteAttribute('skinIndex'); g.deleteAttribute('skinWeight');
    g.computeBoundingBox(); g.computeBoundingSphere();
    return g;
  }

  // at most three models read at a time, in the order they were asked for
  function queued(fn) {
    return new Promise((res, rej) => {
      waiting.push(() => fn().then(res, rej).finally(() => { busy--; next(); }));
      next();
    });
  }
  function next() { while (busy < 3 && waiting.length && !gone) { busy++; waiting.shift()(); } }
  function original(k) {
    if (!kept.has(k)) kept.set(k, queued(() => (k.startsWith('v:') ? vehicle(k.slice(2)) : prop(k))).catch(e => { kept.delete(k); console.info('Map builder: ' + k, e?.message || e); return null; }));
    return kept.get(k);
  }
  return {
    async get(k) { const o = await original(k); return o && !gone ? o.clone(true) : null; },
    size(o) { const b = new THREE.Box3().setFromObject(o, true); return [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z]; },
    async dispose() {
      gone = true; waiting.length = 0;
      for (const p of kept.values()) (await p)?.traverse(o => { if (!o.isMesh) return; o.geometry.dispose(); for (const m of [].concat(o.material)) { for (const v of Object.values(m)) if (v?.isTexture) v.dispose(); m.dispose(); } });
      kept.clear();
    },
  };
}
