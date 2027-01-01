// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's 3D view (an ES module, loaded by builder.js with three.js): the Teleport tab's map (ui/map3d/: the
// satellite picture, the terrain, the buildings) as the ground, at its real heights, and on it the placed objects and
// vehicles as they look in the game (builder-models.js). A plain shape of the measured size stands in until a model is
// here, and stays when it can't be had. Everything here is in the game's own metres, z up, and a rotation is turned
// round y, then x, then z, as the game does it (three's 'ZXY'); the map's scene is y up round its own middle, and the
// group `world` turns the one into the other.
//
// createView(host, o) with o.D (loadData), o.assets (a promise of {base, cars, mapArt} or null, see builder-models.js), o.look ('sat',
// 'map', 'real' or null: real where it can be had, else sat) and o.on {pick(id or null, add, the point {x, y}), drag(kind, value, phase), moved(), ground(x, y), lost(),
// loading(n)}. It returns {set(list, selected), look(x, y, z, distance), where(), top(), zoom(f), pan(dx, dy),
// setLook(style), at(clientX, clientY), heading(), resize(), dispose()}. drag's kind is 'xy' ([dx, dy] metres), 'z'
// (metres) or 'turn' (degrees), always from where the drag began; phase is 'start', 'move' or 'end'.

import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {groundAt, terrainZ} from './teleport-map.js';
import {createScene} from './map3d/scene.js';
import {loadBase, loadGameMap, loadMinimap, createTiles, readArt, checkGlb} from './map3d/data.js';
import {createModels} from './builder-models.js';
import {createWorld, loadManifest} from './builder-world.js';
import {chooseLevel, lower, slowness} from './builder-world-plan.js';

const PATCH = 512, CELL = 4;                             // the ground round the camera's target: its side and its grid
const FARTHEST = 26000, WHOLE = 2600;                    // how far out the camera goes; from here on it is the whole map
const ACCENT = 0xfd5d62, TURN = 0x46ded6, START = 0xfbd26b;
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

// the ground's height at x, y: where people can walk, else the terrain, else the sea
export function floorAt(D, x, y) {
  const g = groundAt(D.ground, x, y, 'street');
  if (!g.problem) return g.surface;
  if (g.problem === 'teleport_water') return 0;
  const T = D.world?.terrain, z = T ? terrainZ(T, x, y) : null;
  return z === null ? 0 : Math.max(0, z);
}

// ------------------------------------------------------------------------------------------------------- the shapes
const unit = new THREE.BoxGeometry(1, 1, 1);
let ribs = null;
function ribTexture() {                                   // a container's ribbed sides
  if (ribs) return ribs;
  const c = document.createElement('canvas');
  c.width = 64; c.height = 8;
  const x = c.getContext('2d');
  x.fillStyle = '#fff'; x.fillRect(0, 0, 64, 8);
  x.fillStyle = '#b9b9b9'; x.fillRect(0, 0, 26, 8);
  x.fillStyle = '#d8d8d8'; x.fillRect(26, 0, 7, 8);
  ribs = new THREE.CanvasTexture(c);
  ribs.wrapS = ribs.wrapT = THREE.RepeatWrapping;
  ribs.colorSpace = THREE.SRGBColorSpace;
  return ribs;
}
const lambert = (colour, more) => new THREE.MeshLambertMaterial({color: colour, ...more});
function box(w, l, h, x, y, z, mat) {                     // a box by its size and the middle of it
  const m = new THREE.Mesh(unit, mat);
  m.scale.set(w, l, h); m.position.set(x, y, z);
  return m;
}
function profile(points, along, mat) {                    // a flat outline (x, z) pulled along y, both ways
  const s = new THREE.Shape(points.map(p => new THREE.Vector2(p[0], p[1])));
  const g = new THREE.ExtrudeGeometry(s, {depth: along, bevelEnabled: false});
  g.rotateX(Math.PI / 2); g.translate(0, along / 2, 0);
  return new THREE.Mesh(g, mat);
}
const round = (r, h, mat, n = 20) => { const g = new THREE.CylinderGeometry(r, r, h, n); g.rotateX(Math.PI / 2); return new THREE.Mesh(g, mat); };

// one object of the catalogue: shapes inside its measured box
function objectShape(o) {
  const g = new THREE.Group(), [x0, y0, z0, x1, y1, z1] = o.box, w = x1 - x0, l = y1 - y0, h = z1 - z0;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, cz = (z0 + z1) / 2, mat = lambert(o.colour);
  const put = (m, x = cx, y = cy, z = cz) => { m.position.set(x, y, z); g.add(m); return m; };
  const s = o.shape;
  if (s === 'container') {
    const side = n => { const t = ribTexture().clone(); t.repeat.set(n, 1); return lambert(o.colour, {map: t}); };
    const long = side(Math.round(l / 0.28)), short = side(Math.round(w / 0.28)), flat = lambert(o.colour);
    const m = new THREE.Mesh(unit, [long, long, short, short, flat, flat]);
    m.geometry = unit.clone();
    // the long sides' ribs stand up: their texture runs along y
    const uv = m.geometry.attributes.uv, p = m.geometry.attributes.position;
    for (let i = 0; i < 8; i++) uv.setXY(i, p.getY(i) + 0.5, p.getZ(i) + 0.5);
    for (let i = 8; i < 16; i++) uv.setXY(i, p.getX(i) + 0.5, p.getZ(i) + 0.5);
    m.scale.set(w, l, h); put(m);
  } else if (s === 'ramp') {                              // up to the north
    const m = profile([[y0, z0], [y1, z0], [y1, z1 - 0.1], [y1 - 0.25 * l * 0.2, z1 - 0.1], [y0, z0 + 0.12]], w, mat);
    m.rotation.z = Math.PI / 2;                          // the outline's x is the object's y
    m.position.set(cx, 0, 0); g.add(m);
  } else if (s === 'steps') {                             // up to the west
    const n = Math.max(4, Math.round(h / 0.6)), rail = Math.min(1, h * 0.3), rise = h - rail;
    for (let i = 0; i < n; i++) g.add(box(w / n, l, 0.12, x1 - (i + 0.5) * w / n, cy, z0 + (i + 1) * rise / n, mat));
    for (const y of [y0 + 0.05, y1 - 0.05]) {
      const m = box(Math.hypot(w, rise), 0.06, 0.06, cx, y, z0 + rise / 2 + rail, mat);
      m.rotation.y = Math.atan2(rise, w); g.add(m);
    }
  } else if (s === 'rail') {
    if (w >= l) { const m = profile([[y0, z0], [y1, z0], [cy + l * 0.18, z1], [cy - l * 0.18, z1]], w, mat); m.rotation.z = Math.PI / 2; m.position.set(cx, 0, 0); g.add(m); }
    else { const m = profile([[x0, z0], [x1, z0], [cx + w * 0.18, z1], [cx - w * 0.18, z1]], l, mat); m.position.set(0, cy, 0); g.add(m); }
  } else if (s === 'disc' || s === 'cyl') {
    const m = round(0.5, 1, mat, 28); m.scale.set(w, l, h); put(m);
  } else if (s === 'cone') {
    const c = new THREE.ConeGeometry(0.36, 1, 18); c.rotateX(Math.PI / 2);
    const m = new THREE.Mesh(c, mat); m.scale.set(w, l, h * 0.95); put(m);
    g.add(box(w, l, h * 0.05, cx, cy, z0 + h * 0.025, mat));
  } else if (s === 'ball') {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.5, 24, 16), mat); m.scale.set(w, l, h); put(m);
  } else if (s === 'arch') {
    const leg = w * 0.12, out = new THREE.Shape();
    out.moveTo(-w / 2, 0); out.absellipse(0, 0, w / 2, h, Math.PI, 0, true); out.lineTo(w / 2 - leg, 0);
    out.absellipse(0, 0, w / 2 - leg, h - leg, 0, Math.PI, false); out.lineTo(-w / 2, 0);
    const e = new THREE.ExtrudeGeometry(out, {depth: l, bevelEnabled: false, curveSegments: 24});
    e.rotateX(Math.PI / 2); e.translate(0, l / 2, 0);
    put(new THREE.Mesh(e, mat), cx, cy, z0);
  } else if (s === 'tent') {
    const roof = new THREE.ConeGeometry(Math.SQRT1_2, 1, 4, 1); roof.rotateY(Math.PI / 4); roof.rotateX(Math.PI / 2);
    const m = new THREE.Mesh(roof, mat); m.scale.set(w, l, h * 0.42); put(m, cx, cy, z1 - h * 0.21);
    const post = lambert(0x8a8f98);
    for (const [a, b] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) g.add(box(0.08, 0.08, h * 0.6, a + Math.sign(cx - a) * 0.1, b + Math.sign(cy - b) * 0.1, z0 + h * 0.3, post));
  } else if (s === 'pole') {
    const m = round(Math.min(0.12, w / 3), h, lambert(0x8a8f98), 10); put(m, Math.abs(x0) < Math.abs(x1) ? x0 + 0.2 : Math.min(Math.max(0, x0), x1), Math.min(Math.max(0, y0), y1));
    g.add(box(w, l, Math.min(0.5, h * 0.1), cx, cy, z1 - Math.min(0.25, h * 0.05), mat));
  } else if (s === 'raft') {
    g.add(box(w, l, h * 0.12, cx, cy, z0 + h * 0.06, lambert(0x6d747d)));
    g.add(box(w * 0.92, l * 0.08, h * 0.8, cx, cy, z0 + h * 0.58, mat));
  } else {
    g.add(box(w, l, h, cx, cy, cz, mat));
  }
  return g;
}

// a vehicle, by its kind: a plain model of about the right size, its front to the north
export const VEHICLE_BOX = {car: [-0.98, -2.35, -0.55, 0.98, 2.35, 0.85], truck: [-1.3, -4.2, -0.9, 1.3, 4.2, 2.3], bike: [-0.38, -1.1, -0.5, 0.38, 1.1, 0.7],
  boat: [-1.5, -4.2, -0.8, 1.5, 4.2, 1.2], heli: [-1.3, -5.6, -1.1, 1.3, 3.6, 2.1], plane: [-6.5, -5, -1.2, 6.5, 5, 2], quad: [-0.6, -1, -0.6, 0.6, 1.1, 0.7]};
function vehicleShape(kind, b) {
  const g = new THREE.Group(), [x0, y0, z0, x1, y1, z1] = b || VEHICLE_BOX[kind] || VEHICLE_BOX.car;
  const w = x1 - x0, l = y1 - y0, h = z1 - z0, paint = lambert(0xe9e4da), glass = lambert(0x26303f), dark = lambert(0x1a1d23), nose = lambert(0xfbd26b);
  const wheel = (x, y, r, t = 0.22) => { const c = new THREE.CylinderGeometry(r, r, t, 16); c.rotateZ(Math.PI / 2); const m = new THREE.Mesh(c, dark); m.position.set(x, y, z0 + r); g.add(m); };
  if (kind === 'heli') {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.5, 20, 14), paint); m.scale.set(w, l * 0.5, h * 0.62); m.position.set(0, y1 - l * 0.25, z0 + h * 0.42); g.add(m);
    const f = new THREE.Mesh(new THREE.SphereGeometry(0.5, 20, 14), glass); f.scale.set(w * 0.86, l * 0.25, h * 0.5); f.position.set(0, y1 - l * 0.13, z0 + h * 0.44); g.add(f);
    g.add(box(0.28, l * 0.55, 0.28, 0, y0 + l * 0.27, z0 + h * 0.55, paint), box(0.08, 0.7, 1, 0, y0 + 0.35, z0 + h * 0.72, paint));
    g.add(box(0.16, 0.16, 0.5, 0, y1 - l * 0.27, z1 - 0.25, dark), box(0.22, 10, 0.05, 0, y1 - l * 0.27, z1, dark), box(10, 0.22, 0.05, 0, y1 - l * 0.27, z1, dark));
    for (const x of [-0.95, 0.95]) g.add(box(0.1, l * 0.35, 0.08, x, y1 - l * 0.26, z0 + 0.04, dark));
  } else if (kind === 'plane') {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.5, 18, 12), paint); m.scale.set(1.5, l, h * 0.6); m.position.set(0, 0, z0 + h * 0.45); g.add(m);
    g.add(box(w, 1.5, 0.14, 0, 0.6, z0 + h * 0.55, paint), box(4, 0.9, 0.1, 0, y0 + 0.5, z0 + h * 0.6, paint), box(0.12, 1, 1.4, 0, y0 + 0.5, z1 - 0.7, paint), box(1, 0.9, 0.5, 0, y1 - 1.7, z0 + h * 0.68, glass));
    wheel(-1, 0.4, 0.3); wheel(1, 0.4, 0.3); wheel(0, y1 - 1, 0.25);
  } else if (kind === 'boat') {
    const s = new THREE.Shape(); s.moveTo(x0, y0); s.lineTo(x1, y0); s.lineTo(x1, y1 * 0.35); s.quadraticCurveTo(x1 * 0.8, y1 * 0.85, 0, y1); s.quadraticCurveTo(x0 * 0.8, y1 * 0.85, x0, y1 * 0.35); s.closePath();
    const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, {depth: h * 0.55, bevelEnabled: false}), paint); m.position.z = z0; g.add(m);
    g.add(box(w * 0.7, l * 0.26, h * 0.4, 0, -l * 0.02, z0 + h * 0.74, glass));
  } else if (kind === 'bike') {
    wheel(0, y0 + 0.33, 0.33, 0.14); wheel(0, y1 - 0.33, 0.33, 0.14);
    g.add(box(0.26, l * 0.56, 0.34, 0, 0, z0 + 0.62, paint), box(0.22, 0.6, 0.12, 0, -0.35, z0 + 0.86, dark), box(w, 0.06, 0.06, 0, y1 - 0.55, z1 - 0.05, dark));
  } else {
    const r = kind === 'car' ? 0.33 : 0.48, belly = r * 0.7, cab = kind === 'car' ? 0.5 : 0;
    if (kind === 'car') {
      g.add(box(w, l, h * 0.42, 0, 0, z0 + belly + h * 0.21, paint));
      const roof = profile([[-l * 0.36, 0], [l * 0.2, 0], [l * 0.06, h * cab * 0.75], [-l * 0.24, h * cab * 0.75]], w * 0.84, glass);
      roof.rotation.z = Math.PI / 2; roof.position.z = z0 + belly + h * 0.42; g.add(roof);
      g.add(box(w * 0.8, 0.05, 0.1, 0, y1 + 0.01, z0 + belly + h * 0.24, nose));
    } else {
      const front = kind === 'truck' ? l * 0.24 : 0;
      g.add(box(w, l - front - 0.1, h - belly, 0, -front / 2, z0 + belly + (h - belly) / 2, paint));
      if (front) g.add(box(w * 0.96, front, (h - belly) * 0.78, 0, y1 - front / 2, z0 + belly + (h - belly) * 0.39, glass), box(w * 0.8, 0.05, 0.16, 0, y1 + 0.01, z0 + belly + 0.35, nose));
    }
    for (const x of [x0 + 0.1, x1 - 0.1]) for (const y of [y0 + l * 0.2, y1 - l * 0.2]) wheel(x, y, r);
  }
  return g;
}

const boxOf = thing => thing.box || VEHICLE_BOX[thing.kind] || VEHICLE_BOX.car;

// what the graphics card says about itself, for builder-world-plan.js chooseLevel
function gpuOf(renderer) {
  const gl = renderer.getContext(), x = gl.getExtension('WEBGL_debug_renderer_info');
  return {gpu: gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER), layers: gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS)};
}

// ------------------------------------------------------------------------------------------------------------ the view
let worn = false;                                        // the card gave up while it drew the real world: a level lower from then on
export async function createView(host, o) {
  const {D} = o, A = await o.assets, B = await loadBase('map/', {ground: D.ground, places: {}});
  let frameHook = () => {}, style = 'sat';
  const map = await createScene(host, B, {vex: 1, trueGround: true, freeCamera: true, grain: 0.55, walls: true, nearArt: true, keepFrame: !!o.keepFrame, power: 'high-performance', look: {style: o.look === 'map' ? 'map' : 'sat'}, realTiles: true,
    tiles: createTiles(B, {remote: A?.base ? A.base + 'map/m3d/' : null, ground: true, loadGround: async () => D.ground, log: m => console.info(m)}),
    loadGameMap: () => loadGameMap(B), loadMinimap: () => loadMinimap(B), checkGlb, log: m => console.info(m), beforeRender: () => frameHook(), onLost: () => { if (style === 'real') worn = true; o.on.lost?.(); }});
  const {scene, camera, renderer, origin: [ox, oy]} = map.three, canvas = map.canvas;
  // the game's own world (builder-world.js), where the host has it and this computer can draw it
  const best = chooseLevel({...gpuOf(renderer), narrow: Math.min(innerWidth, innerHeight) < 700, coarse: matchMedia('(pointer: coarse)').matches, memory: navigator.deviceMemory}), level = worn && best !== 'none' && best !== 'weak' ? lower(best) || 'low' : best, hosted = A?.base && level !== 'none' ? await loadManifest(A.base) : null;
  style = o.look || (hosted && level !== 'weak' ? 'real' : 'sat');
  let real = null;
  if (style === 'real' && !hosted) style = 'sat';
  let gone = false;
  if (A?.base) readArt(A.mapArt || A.base + 'map/', B.grid, m => console.info(m)).then(a => { if (a && !gone) map.setArt(a); }).catch(e => console.warn('Map builder: the map pictures', e));
  canvas.classList.add('mb-canvas');
  canvas.tabIndex = 0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const world = new THREE.Group();                        // game metres, z up
  world.rotation.x = -Math.PI / 2; world.position.set(-ox, 0, oy);
  scene.add(world); world.updateMatrixWorld(true);
  const toScene = (x, y, z) => new THREE.Vector3(x - ox, z, oy - y), toGame = v => new THREE.Vector3(v.x + ox, oy - v.z, v.y);

  // what the metal and the paint reflect, and a sun that throws shadows (the map's own light has none)
  const pmrem = new THREE.PMREMGenerator(renderer), room = new RoomEnvironment(), env = pmrem.fromScene(room, 0.04).texture;
  room.traverse(x => { x.geometry?.dispose(); x.material?.dispose?.(); }); pmrem.dispose();
  scene.environment = env; scene.environmentIntensity = 0.45;
  const sun = new THREE.DirectionalLight(0xfff1dc, 1.5), SUN_AT = new THREE.Vector3(-190, 330, 200);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.normalBias = 0.06; sun.shadow.bias = -0.0004;
  scene.add(sun, sun.target);

  const controls = new OrbitControls(camera, canvas);
  controls.screenSpacePanning = false;
  controls.zoomToCursor = true;
  controls.minDistance = 3; controls.maxDistance = FARTHEST;
  controls.maxPolarAngle = Math.PI * 0.62;               // from a little below, to look at a deck's underside
  controls.mouseButtons = {LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN};
  controls.touches = {ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN};
  controls.listenToKeyEvents = () => {};
  const request = () => map.request(), target = () => toGame(controls.target), distance = () => camera.position.distanceTo(controls.target);

  const things = new Map();                              // id -> {root, body, edge, key, box}
  const pieces = new THREE.Group(), gizmo = new THREE.Group(), marks = new THREE.Group();
  world.add(pieces, gizmo, marks);

  // ---- the ground round the target: the map's own picture on the very heights things are put down on, with their
  // shadows. The map leaves its own, coarser ground out there
  let patch = null;
  const PATCH_VERT = `varying vec2 vWorld; varying vec3 vNormal; varying float vDist; varying float vWet; uniform vec2 origin;
    void main() { vWet = 0.0; vec4 wp = modelMatrix * vec4(position, 1.0); vWorld = vec2(wp.x + origin.x, -wp.z + origin.y); vNormal = normal;
      vec4 mv = viewMatrix * wp; vDist = -mv.z; gl_Position = projectionMatrix * mv; }`;
  const patchMat = map.three.groundMaterial(PATCH_VERT), shadeMat = map.three.realCut(new THREE.ShadowMaterial({opacity: 0.42, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2}));
  function dropPatch() { if (!patch) return; scene.remove(patch); patch.children[0].geometry.dispose(); patch = null; map.three.cutGround(null); }
  function ground() {
    const t = target();
    if (distance() > WHOLE) { dropPatch(); return; }
    if (patch && Math.hypot(patch.userData.x - t.x, patch.userData.y - t.y) < 60) return;
    const cx = Math.round(t.x / 32) * 32, cy = Math.round(t.y / 32) * 32, n = PATCH / CELL, N = n + 1, H = new Float32Array(N * N);
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) H[j * N + i] = floorAt(D, cx - PATCH / 2 + i * CELL, cy + PATCH / 2 - j * CELL);
    const pos = new Float32Array((N * N + 4 * N) * 3), idx = [];
    let v = 0;
    const put = (i, j, z) => { pos[v * 3] = -PATCH / 2 + i * CELL; pos[v * 3 + 1] = z; pos[v * 3 + 2] = -PATCH / 2 + j * CELL; return v++; };
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) put(i, j, H[j * N + i]);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * N + i; idx.push(a, a + N, a + 1, a + 1, a + N, a + N + 1); }
    for (const [at, skirt] of [[k => [k, 0], 1], [k => [k, n], 0], [k => [0, k], 0], [k => [n, k], 1]]) {     // its edges, down past the ground beside it
      const b0 = v;
      for (let k = 0; k < N; k++) { const [i, j] = at(k); put(i, j, H[j * N + i] - 14); }
      for (let k = 0; k < n; k++) { const [i, j] = at(k), [i2, j2] = at(k + 1), a = j * N + i, b = j2 * N + i2; if (skirt) idx.push(a, b, b0 + k, b, b0 + k + 1, b0 + k); else idx.push(a, b0 + k, b, b, b0 + k, b0 + k + 1); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    dropPatch();
    patch = new THREE.Group();
    const m = new THREE.Mesh(g, patchMat), sh = new THREE.Mesh(g, shadeMat);
    m.renderOrder = 1; sh.renderOrder = 5; sh.receiveShadow = true;
    patch.add(m, sh); patch.position.set(cx - ox, 0, oy - cy); patch.userData = {x: cx, y: cy};
    scene.add(patch);
    map.three.cutGround([cx - PATCH / 2, cy - PATCH / 2, cx + PATCH / 2, cy + PATCH / 2]);
  }

  // ---- the placed things
  const models = createModels({assets: o.assets, maxAnisotropy: Math.min(8, renderer.capabilities.getMaxAnisotropy())});
  let loading = 0;
  const EDGE = new THREE.EdgesGeometry(unit);
  function sizeEdge(t) {
    const [x0, y0, z0, x1, y1, z1] = t.box;
    t.edge.scale.set(x1 - x0 + 0.06, y1 - y0 + 0.06, z1 - z0 + 0.06);
    t.edge.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  }
  function make(it) {
    const root = new THREE.Group(), body = it.start ? personShape() : it.gate ? gateShape(it.gate, it.first) : it.thing.shape ? objectShape(it.thing) : vehicleShape(it.thing.kind, it.thing.box);
    body.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    const t = {root, body, key: it.key, id: it.id, own: true, box: it.start ? [-0.4, -0.4, 0, 0.4, 0.4, 1.9] : it.gate ? [-it.gate / 2, -0.25, 0, it.gate / 2, 0.25, 4.6] : boxOf(it.thing),
      edge: new THREE.LineSegments(EDGE, new THREE.LineBasicMaterial({color: ACCENT, depthTest: false}))};
    t.edge.renderOrder = 25; t.edge.visible = false;
    sizeEdge(t);
    root.rotation.order = 'ZXY';
    root.add(body, t.edge);
    pieces.add(root);
    if (!it.start && !it.gate) {
      loading++; o.on.loading?.(loading);
      models.get(it.key).then(m => {
        if (!m || gone || things.get(it.id) !== t) return;
        disposeShape(t.body); root.remove(t.body);
        t.body = m; t.own = false; root.add(m);
        request();
      }).finally(() => { loading--; if (!gone) o.on.loading?.(loading); });
    }
    return t;
  }
  // a checkpoint: two posts with a band between them, its number over it (the first one is the start)
  function gateShape(w, first) {
    const g = new THREE.Group(), c = first ? START : TURN, m = new THREE.MeshLambertMaterial({color: c, emissive: c, emissiveIntensity: 0.35});
    for (const x of [-w / 2, w / 2]) { const p = round(0.16, 4.6, m, 12); p.position.set(x, 0, 2.3); g.add(p); }
    const band = new THREE.Mesh(new THREE.PlaneGeometry(w, 0.7), new THREE.MeshBasicMaterial({color: c, transparent: true, opacity: 0.55, side: THREE.DoubleSide}));
    band.rotation.x = Math.PI / 2; band.position.z = 4.2; g.add(band);
    const foot = new THREE.Mesh(new THREE.PlaneGeometry(w, 0.9), new THREE.MeshBasicMaterial({color: c, transparent: true, opacity: 0.4, side: THREE.DoubleSide, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4}));
    foot.position.z = 0.06; g.add(foot);
    return g;
  }
  // the numbers over the checkpoints, and the line through them
  const course = new THREE.Group(); world.add(course);
  let ribbon = null;                                       // the line: about a metre wide close up, wider from far away so a whole race can be seen
  function label(text, colour) {
    const c = document.createElement('canvas'), x = c.getContext('2d');
    c.width = c.height = 96;
    x.fillStyle = 'rgba(13,12,32,.86)'; x.beginPath(); x.arc(48, 48, 44, 0, Math.PI * 2); x.fill();
    x.lineWidth = 6; x.strokeStyle = colour; x.stroke();
    x.fillStyle = '#fff'; x.font = '700 46px system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(text, 48, 51);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({map: t, depthTest: false, transparent: true, sizeAttenuation: false}));
    s.scale.setScalar(0.045); s.renderOrder = 27;
    return s;
  }
  // a beam of light over the checkpoint that comes next
  const beam = round(1.1, 40, new THREE.MeshBasicMaterial({color: TURN, transparent: true, opacity: 0.3, depthWrite: false, side: THREE.DoubleSide}), 20);
  beam.visible = false; beam.renderOrder = 7; world.add(beam);
  function setBeam(p) { beam.visible = !!p; if (p) { beam.position.set(p[0], p[1], p[2] + 25); beam.updateMatrixWorld(true); } }
  function setCourse(points, line, closed) {               // points: [[x, y, z]], line: [[x, y, z]] or null
    for (const c of [...course.children]) { course.remove(c); c.geometry?.dispose(); c.material.map?.dispose(); c.material.dispose(); }
    points.forEach((p, i) => { const s = label(String(i + 1), i ? '#46ded6' : '#fbd26b'); s.position.set(p[0], p[1], p[2] + 6.2); course.add(s); });
    ribbon = null;
    if (line?.length > 1) {
      const L = closed ? [...line, line[0]] : line, pos = [], side = [], idx = [];
      L.forEach((p, i) => {
        const a = L[Math.max(0, i - 1)], b = L[Math.min(L.length - 1, i + 1)], n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, x = (b[1] - a[1]) / n, y = -(b[0] - a[0]) / n;
        pos.push(p[0], p[1], p[2] + 0.12, p[0], p[1], p[2] + 0.12); side.push(-x, -y, 0, x, y, 0);
        if (i) idx.push(i * 2 - 2, i * 2 - 1, i * 2, i * 2, i * 2 - 1, i * 2 + 1);
      });
      const g = new THREE.BufferGeometry(), wide = {value: 0.55};
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('side', new THREE.Float32BufferAttribute(side, 3)); g.setIndex(idx);
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({color: START, transparent: true, opacity: 0.75, side: THREE.DoubleSide, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6}));
      m.material.onBeforeCompile = s => { s.uniforms.wide = wide; s.vertexShader = `attribute vec3 side;\nuniform float wide;\n${s.vertexShader}`.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed += side * wide;'); };
      m.frustumCulled = false; m.renderOrder = 6; course.add(m); ribbon = {m, wide};
    }
    request();
  }

  // ---- the test drive: cars that are moved every frame, and a camera behind one of them
  const racers = new THREE.Group(), field = new Map(); world.add(racers);
  let chased = null, cam = null;
  function repaint(root, colour, mine) {                   // the paint of this copy alone: the shapes and the rest are shared
    const kept = new Map();
    root.traverse(m => {
      if (!m.isMesh || !m.material.userData?.sgPaint) return;
      let q = kept.get(m.material);
      if (!q) { q = m.material.clone(); q.color.set(colour); kept.set(m.material, q); mine.push(q); }
      m.material = q;
    });
  }
  function setRacers(list) {                               // [{id, key, thing, colour}]; [] ends it
    for (const [id, t] of field) { racers.remove(t.root); if (t.own) disposeShape(t.body); for (const m of t.mine) m.dispose(); field.delete(id); }
    for (const it of list) {
      const root = new THREE.Group(), body = vehicleShape(it.thing.kind, it.thing.box), t = {root, body, own: true, mine: [], lift: -boxOf(it.thing)[2]};
      body.traverse(m => { if (m.isMesh) m.castShadow = true; });
      root.matrixAutoUpdate = false; root.add(body); racers.add(root); field.set(it.id, t);
      models.get(it.key).then(m => { if (!m || gone || field.get(it.id) !== t) return; disposeShape(t.body); root.remove(t.body); t.body = m; t.own = false; if (it.colour) repaint(m, it.colour, t.mine); root.add(m); request(); }).catch(() => {});
    }
    if (!list.length) { chased = null; cam = null; controls.enabled = true; ground(); }
    request();
  }
  const bx = new THREE.Vector3(), by = new THREE.Vector3(), bz = new THREE.Vector3();
  function poseRacer(id, p, f, u) {
    const t = field.get(id);
    if (!t) return;
    by.set(...f); bz.set(...u); bx.crossVectors(by, bz);
    t.root.matrix.makeBasis(bx, by, bz).setPosition(p[0] + u[0] * t.lift, p[1] + u[1] * t.lift, p[2] + u[2] * t.lift);
    t.root.matrixWorldNeedsUpdate = true;
  }
  function chase(p, f, u, dt, wide = 1) {                  // behind the car; in a loop it waits outside and watches
    controls.enabled = false; fly = null;
    const n = Math.hypot(f[0], f[1]);
    if (!chased) chased = n > 0.2 ? [f[0] / n, f[1] / n] : [0, 1];
    const back = 7.5 * wide, k = 1 - Math.exp(-dt * 5);
    if (u[2] > 0.45 && n > 0.3) { chased[0] += (f[0] / n - chased[0]) * k; chased[1] += (f[1] / n - chased[1]) * k; const m = Math.hypot(...chased) || 1; chased[0] /= m; chased[1] /= m; }
    const want = toScene(p[0] - chased[0] * back, p[1] - chased[1] * back, p[2] + 2.9 * wide), at0 = toScene(p[0], p[1], p[2] + 1.2);
    if (!cam || cam.distanceTo(want) > 60) cam = want.clone();
    cam.x = want.x; cam.z = want.z; cam.y += (want.y - cam.y) * (1 - Math.exp(-dt * 9));
    controls.target.copy(at0); camera.position.copy(cam);
    follow(); camera.lookAt(at0); camera.updateMatrixWorld();
    ground(); request();
  }
  function personShape() {
    const g = new THREE.Group(), m = new THREE.MeshLambertMaterial({color: START, emissive: 0x3a2c08});
    const c = new THREE.CapsuleGeometry(0.28, 0.95, 6, 14); c.rotateX(Math.PI / 2);
    const b = new THREE.Mesh(c, m); b.position.z = 0.78; g.add(b);
    const hd = new THREE.Mesh(new THREE.SphereGeometry(0.2, 16, 12), m); hd.position.z = 1.68; g.add(hd);
    const r = new THREE.Mesh(new THREE.RingGeometry(0.7, 0.95, 36), new THREE.MeshBasicMaterial({color: START, side: THREE.DoubleSide, transparent: true, opacity: 0.8}));
    r.position.z = 0.04; g.add(r);
    return g;
  }
  function disposeShape(b) { b.traverse(x => { if (x.geometry && x.geometry !== unit) x.geometry.dispose(); for (const m of [].concat(x.material || [])) { if (m.map && m.map !== ribs) m.map.dispose(); m.dispose(); } }); }
  function erase(t) { pieces.remove(t.root); if (t.own) disposeShape(t.body); t.edge.material.dispose(); }
  let selected = new Set();
  const rad = Math.PI / 180;
  function set(list, sel) {
    const keep = new Set(list.map(x => x.id));
    for (const [id, t] of things) if (!keep.has(id)) { erase(t); things.delete(id); }
    selected = new Set(sel);
    for (const it of list) {
      let t = things.get(it.id);
      if (t && t.key !== it.key) { erase(t); t = null; }
      if (!t) { t = make(it); things.set(it.id, t); }
      t.root.position.set(...it.p);
      t.root.rotation.set(it.r[0] * rad, it.r[1] * rad, it.r[2] * rad, 'ZXY');
      t.root.updateMatrixWorld(true);
      t.edge.visible = selected.has(it.id);
      t.edge.material.depthTest = t.edge.material.transparent = selected.size > 4;     // a big selection: only the lines in front, fainter
      t.edge.material.opacity = selected.size > 4 ? 0.5 : 1; t.edge.material.needsUpdate = true;
    }
    placeGizmo(); shadowsOld = true;
    request();
  }
  const local = new THREE.Matrix4(), corner = new THREE.Vector3();
  function cornersOf(t, fn) { local.compose(t.root.position, t.root.quaternion, t.root.scale); for (let i = 0; i < 8; i++) fn(corner.set(t.box[i & 1 ? 3 : 0], t.box[i & 2 ? 4 : 1], t.box[i & 4 ? 5 : 2]).applyMatrix4(local)); }

  // ---- the handles on what is selected: an arrow for the height, a ring to turn it
  const gm = c => new THREE.MeshBasicMaterial({color: c, depthTest: false, transparent: true, opacity: 0.95});
  const shaft = round(0.035, 1, gm(ACCENT), 10), tip = (() => { const c = new THREE.ConeGeometry(0.13, 0.34, 18); c.rotateX(Math.PI / 2); return new THREE.Mesh(c, gm(ACCENT)); })();
  shaft.position.z = 0.5; tip.position.z = 1.1;
  const grip = round(0.2, 1.4, new THREE.MeshBasicMaterial({visible: false}), 8); grip.position.z = 0.7;
  const arrow = new THREE.Group(); arrow.add(shaft, tip, grip);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(1, 0.018, 8, 72), gm(TURN)), ringGrip = new THREE.Mesh(new THREE.TorusGeometry(1, 0.085, 6, 48), new THREE.MeshBasicMaterial({visible: false}));
  const turn = new THREE.Group(); turn.add(ring, ringGrip);
  gizmo.add(arrow, turn);
  for (const m of [shaft, tip, ring]) m.renderOrder = 28;
  grip.userData.handle = 'z'; ringGrip.userData.handle = 'turn';
  const centre = new THREE.Vector3(), bounds = new THREE.Box3(), size = new THREE.Vector3();
  let reach = 1, ringThin = 1;
  function placeGizmo() {
    gizmo.visible = selected.size > 0;
    for (const c of [...marks.children]) { marks.remove(c); c.geometry.dispose(); c.material.dispose(); }
    if (!gizmo.visible) return;
    bounds.makeEmpty();
    for (const id of selected) { const t = things.get(id); if (t) cornersOf(t, p => bounds.expandByPoint(p)); }
    if (bounds.isEmpty()) { gizmo.visible = false; return; }
    bounds.getCenter(centre); bounds.getSize(size);
    reach = Math.max(1.2, Math.hypot(size.x, size.y) / 2 + 0.6);
    const z = floorAt(D, centre.x, centre.y);             // a line down to the ground, to read the height by
    if (bounds.min.z - z > 0.3) {
      const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, bounds.min.z - z), new THREE.Vector3(0, 0, 0)]);
      const l = new THREE.Line(g, new THREE.LineDashedMaterial({color: ACCENT, dashSize: 1, gapSize: 0.7}));
      l.position.set(centre.x, centre.y, z);
      l.computeLineDistances(); marks.add(l);
    }
  }
  // on the whole map: a dot on the build, in place of handles as big as a district
  const dot = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), gm(ACCENT));
  dot.renderOrder = 28; dot.visible = false; world.add(dot);
  function sizeGizmo() {
    const far = distance() > WHOLE, first = [...things.values()][0];
    dot.visible = far && !!first;
    if (dot.visible) { dot.position.copy(gizmo.visible ? centre : first.root.position); dot.scale.setScalar(distance() * 0.007); dot.updateMatrixWorld(true); }
    gizmo.traverse(m => { m.layers.set(far ? 31 : 0); });
    if (!gizmo.visible) return;
    const k = toGame(camera.position).distanceTo(centre) * 0.09;
    arrow.position.set(centre.x, centre.y, bounds.max.z + k * 0.3); arrow.scale.setScalar(k);
    turn.position.set(centre.x, centre.y, bounds.min.z + size.z / 2);
    turn.scale.set(Math.max(reach, k), Math.max(reach, k), k);
    const thin = Math.min(1, k / reach);                  // round a big thing the ring stays as thin as round a small one
    if (Math.abs(thin / ringThin - 1) > 0.2) {
      ringThin = thin;
      for (const [m, r, n] of [[ring, 0.018, 8], [ringGrip, 0.085, 6]]) { m.geometry.dispose(); m.geometry = new THREE.TorusGeometry(1, r * thin, n, 96); }
    }
    turn.visible = ![...selected].every(id => typeof id === 'string');
    gizmo.updateMatrixWorld(true);
  }

  // ---- pointing at things
  const ray = new THREE.Raycaster(), at = new THREE.Vector2(), plane = new THREE.Plane(), hitP = new THREE.Vector3(), game = new THREE.Ray();
  function aim(e) {
    const r = canvas.getBoundingClientRect();
    at.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1);
    ray.setFromCamera(at, camera);
    game.origin.copy(toGame(ray.ray.origin)); game.direction.set(ray.ray.direction.x, -ray.ray.direction.z, ray.ray.direction.y);
  }
  const boxes = new THREE.Box3(), inv = new THREE.Matrix4(), lr = new THREE.Ray(), lp = new THREE.Vector3();
  // the thing under the pointer: by its box, then by its own shape (an arch is only hit on its legs). quick: the box alone
  function hitThing(quick) {
    const c = [];
    for (const t of things.values()) {
      local.compose(t.root.position, t.root.quaternion, t.root.scale);
      lr.copy(game).applyMatrix4(inv.copy(local).invert());
      boxes.min.set(t.box[0], t.box[1], t.box[2]); boxes.max.set(t.box[3], t.box[4], t.box[5]); boxes.expandByScalar(0.05);
      if (lr.intersectBox(boxes, lp)) { const p = lp.clone().applyMatrix4(local); c.push({id: t.id, t, point: p, d: p.distanceTo(game.origin)}); }
    }
    c.sort((a, b) => a.d - b.d);
    if (quick) return c[0] || null;
    let best = null;
    for (const x of c) { const h = ray.intersectObject(x.t.body, true).find(y => y.object.isMesh); if (h && (!best || h.distance < best.d)) best = {id: x.id, point: toGame(h.point), d: h.distance}; }
    return best || (c[0] && c[0].t.key.startsWith('v:') ? c[0] : null);
  }
  const hitHandle = () => gizmo.visible && distance() <= WHOLE ? ray.intersectObjects([...(turn.visible ? [ringGrip] : []), grip], false)[0] || null : null;
  let down = null;
  const pointers = new Set();
  canvas.addEventListener('pointerdown', e => {
    if (field.size) { canvas.focus({preventScroll: true}); return; }      // driving: nothing is picked up
    fly = null;
    pointers.add(e.pointerId);
    if (pointers.size > 1) { if (down?.moved) o.on.drag(down.kind, down.last, 'end'); down = null; controls.enabled = true; return; }
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    canvas.focus({preventScroll: true});
    aim(e);
    const hd = hitHandle(), t = hd ? null : hitThing();
    down = {x: e.clientX, y: e.clientY, id: t?.id ?? null, point: t ? {x: t.point.x, y: t.point.y, z: t.point.z} : null, add: e.shiftKey || e.ctrlKey || e.metaKey, kind: null, moved: false};
    if (hd) { down.kind = hd.object.userData.handle; down.from = toGame(hd.point); }
    else if (t && selected.has(down.id)) { down.kind = 'xy'; down.from = t.point.clone(); }
    if (down.kind) {
      controls.enabled = false;
      canvas.setPointerCapture?.(e.pointerId);
      down.mid = centre.clone();
      if (down.kind === 'z') plane.setFromNormalAndCoplanarPoint(new THREE.Vector3(game.origin.x - centre.x, game.origin.y - centre.y, 0).normalize(), down.from);
      else plane.setFromNormalAndCoplanarPoint(new THREE.Vector3(0, 0, 1), down.kind === 'turn' ? turn.position : down.from);
      if (game.intersectPlane(plane, hitP)) down.from = hitP.clone();
    }
  }, true);
  canvas.addEventListener('pointermove', e => {
    if (!down?.kind) { if (!down && e.pointerType === 'mouse' && !field.size) { aim(e); canvas.style.cursor = hitHandle() ? 'grab' : hitThing(true) ? 'pointer' : ''; } return; }
    if (!down.moved && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 4) return;
    aim(e);
    if (!game.intersectPlane(plane, hitP) || hitP.distanceTo(game.origin) > 5000) return;
    if (!down.moved) { down.moved = true; o.on.drag(down.kind, null, 'start'); }
    let v;
    if (down.kind === 'xy') v = [hitP.x - down.from.x, hitP.y - down.from.y];
    else if (down.kind === 'z') v = hitP.z - down.from.z;
    else {
      const a = Math.atan2(down.from.y - down.mid.y, down.from.x - down.mid.x), b = Math.atan2(hitP.y - down.mid.y, hitP.x - down.mid.x);
      v = ((b - a) / rad + 540) % 360 - 180;
    }
    down.last = v;
    o.on.drag(down.kind, v, 'move');
  });
  const up = e => {
    pointers.delete(e.pointerId);
    const d = down;
    if (!d) return;
    down = null; controls.enabled = true;
    if (d.moved) { o.on.drag(d.kind, d.last, 'end'); return; }
    if (e.type !== 'pointerup' || Math.hypot(e.clientX - d.x, e.clientY - d.y) >= 5 || (d.kind && d.kind !== 'xy')) return;
    if (d.id === null && distance() > WHOLE) { const p = api.at(e.clientX, e.clientY); if (p) o.on.ground?.(p.x, p.y, real ? p.z : undefined); return; }
    o.on.pick(d.id, d.add, d.point || api.at(e.clientX, e.clientY));
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('dblclick', e => { if (field.size) return; aim(e); if (hitThing(true)) return; const p = api.at(e.clientX, e.clientY); if (p) o.on.ground?.(p.x, p.y, real ? p.z : undefined); });
  canvas.addEventListener('wheel', () => { fly = null; }, {passive: true});

  // ---- the camera: OrbitControls moves it, the map is told where it looks
  let settle = 0, fly = null, told = '';
  function follow() {
    const t = target(), c = toGame(camera.position), g = map.heightAt(c.x, c.y);
    if (c.z < g + 0.7) camera.position.y = g + 0.7;       // never under the ground
    map.setView({x: t.x, y: t.y, dist: distance()});
    if (real) { real.update(controls.target); lastMove = performance.now(); }
    const far = distance() > WHOLE ? 'far' : 'near';
    if (far !== told) { told = far; if (!fly) ground(); }
    o.on.moved?.(far === 'far');
  }
  controls.addEventListener('change', follow);
  controls.addEventListener('end', () => { clearTimeout(settle); settle = setTimeout(() => { if (!gone) { ground(); request(); } }, 60); });
  // to a new target and place, straight or in a short flight
  function go(t1, p1, quick) {
    const t0 = controls.target.clone(), p0 = camera.position.clone();
    if (quick || calm()) { fly = null; controls.target.copy(t1); camera.position.copy(p1); controls.update(); follow(); ground(); request(); return; }
    const me = fly = {}, began = performance.now(), ms = 700, d0 = Math.log(Math.max(1, p0.distanceTo(t0))), d1 = Math.log(Math.max(1, p1.distanceTo(t1)));
    const v0 = p0.clone().sub(t0).normalize(), v1 = p1.clone().sub(t1).normalize();
    const step = now => {
      if (fly !== me || gone) return;
      const q = Math.min(1, (now - began) / ms), k = q < 0.5 ? 4 * q * q * q : 1 - (-2 * q + 2) ** 3 / 2;
      controls.target.lerpVectors(t0, t1, k);
      camera.position.copy(controls.target).addScaledVector(v0.clone().lerp(v1, k).normalize(), Math.exp(d0 + (d1 - d0) * k));
      controls.update(); follow();
      if (q < 1) requestAnimationFrame(step); else { fly = null; ground(); request(); }
    };
    requestAnimationFrame(step);
  }

  // ---- the real world: on with the look 'real', a level lower when the pictures come too slowly
  let quality = level === 'weak' ? 'low' : level, starting = null, lastFrame = 0, lastMove = 0, tooSlow = slowness();
  const HAZE = {near: 0, far: 9000, colour: new THREE.Color()};
  function startReal() {
    if (real || starting || !hosted) return;
    const me = starting = createWorld({renderer, scene, camera, origin: [ox, oy], base: A.base, manifest: hosted, level: quality, request: () => map.three.redraw(), mask: list => { if (!gone) map.three.realTiles(list); }, log: m => console.info(m)})
      .then(w => { if (starting !== me) { w?.dispose(); return; } starting = null; real = w; if (!w) return; HAZE.colour.setRGB(0.474, 0.552, 0.604); map.three.air(HAZE); renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = true; real.update(controls.target); request(); })
      .catch(e => { if (starting === me) starting = null; console.warn('Map builder: the real world', e); });
  }
  function stopReal() {
    starting = null;
    if (!real) return;
    real.dispose(); real = null; map.three.air(null); map.three.realTiles(null); renderer.shadowMap.autoUpdate = true; request();
  }
  function setStyle(s) { style = s === 'real' && !hosted ? 'sat' : s; map.setLook({style: style === 'map' ? 'map' : 'sat'}); if (style === 'real') startReal(); else stopReal(); o.on.look?.(style); }
  function realFrame() {
    const now = performance.now(), ms = now - lastFrame; lastFrame = now;
    if (now - lastMove < 300 && ms < 1500 && level !== 'weak' && tooSlow(ms) && lower(quality)) { quality = lower(quality); stopReal(); startReal(); return; }
    real.frame();
    if (real.shadowStale || shadowsOld) { renderer.shadowMap.needsUpdate = true; shadowsOld = false; }
  }
  let shadowsOld = true, shadowR = 0;
  const sunAt = new THREE.Vector3(), sunOff = new THREE.Vector3();
  frameHook = () => {
    if (renderer.getContext().isContextLost()) return false;
    if (real) realFrame();
    const t = controls.target, r = Math.min(real ? 420 : 170, Math.max(22, distance() * 0.9)), c = sun.shadow.camera;
    sun.castShadow = distance() < 700;
    if (c.right !== r) { Object.assign(c, {left: -r, right: r, top: r, bottom: -r, near: 1, far: 1500}); c.updateProjectionMatrix(); }
    // the real world's shadows are drawn again only when something changed: their box then stays where it was
    const q = r > 170 ? 32 : 8, at = real ? sunAt.set(Math.round(t.x / q) * q, Math.round(t.y / 4) * 4, Math.round(t.z / q) * q) : t;
    if (real && (!at.equals(sun.target.position) || c.right !== shadowR || field.size)) { shadowR = c.right; renderer.shadowMap.needsUpdate = true; }
    sun.target.position.copy(at); sun.position.copy(at).add(real ? sunOff.copy(real.U.sunDir.value).multiplyScalar(750) : SUN_AT);
    sun.target.updateMatrixWorld(); sun.updateMatrixWorld();
    sizeGizmo();
    if (ribbon) { const d = distance(); ribbon.wide.value = Math.max(0.55, d * 0.0022); ribbon.m.material.depthTest = d < 200; }
  };

  const api = {
    canvas, set, setCourse, setBeam, setRacers, poseRacer, chase, floor: (x, y) => floorAt(D, x, y),
    resize() { map.resize(); follow(); },
    look(x, y, z, d = 45, quick = false) { go(toScene(x, y, z), toScene(x + d * 0.42, y - d * 0.78, z + d * 0.48), quick); },
    shootAt(t, c) { go(toScene(...t), toScene(...c), true); },      // a camera set by hand, for the maps' pictures
    where() { const t = target(); return {x: t.x, y: t.y, z: t.z}; },
    top(d = Math.max(30, distance())) { const t = controls.target; go(t.clone(), new THREE.Vector3(t.x, t.y + d, t.z + 0.01)); },     // straight down, north up
    whole() { go(toScene(-3200, -900, 0), toScene(-3200, -901, 15500)); },
    zoom(f) { const t = controls.target; go(t.clone(), new THREE.Vector3().lerpVectors(t, camera.position, 1 / f).sub(t).clampLength(controls.minDistance, controls.maxDistance).add(t)); },
    pan(dx, dy) { fly = null; for (const v of [controls.target, camera.position]) { v.x += dx; v.z -= dy; } controls.update(); follow(); ground(); request(); },
    setLook: setStyle, get style() { return style; }, get hosted() { return !!hosted; }, get real() { return real; },
    // the ground at x, y as one sees it: with the real world on its kerbs and ramps, and a roof when `below` (the highest it may be) says so.
    // The heights things are saved by stay floorAt's wherever the two are not close or nothing real is there
    ground(x, y, below = Infinity, bare = false) {          // bare: without what stands on it, to drive on
      const g = floorAt(D, x, y);
      if (!real?.covers(x, y)) return g;
      // floorAt has one height for a square of some metres, on a slope up to a metre under the real ground
      const b = real.down(x, y, g + 2.2, true), e = b === null || b < g - 0.6 ? g : b, z = bare ? b : real.down(x, y, below < Infinity ? Math.max(below, e + 0.6) : e + 0.6);
      return z === null || z < g - 0.6 || g === 0 && z < 0 ? e : z;
    },
    at(cx, cy) {                                           // the ground under a point of the window, or what of the real world is in front of it
      const r = canvas.getBoundingClientRect();
      if (cx < r.left || cy < r.top || cx > r.right || cy > r.bottom) return null;
      const p = map.pickGround(cx - r.left, cy - r.top);
      if (!real) return p;
      at.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1); ray.setFromCamera(at, camera);
      const d = real.hit(ray.ray.origin, ray.ray.direction, 6000), q = d === null ? null : toGame(ray.ray.at(d, hitP));
      return !q || q.z < 0 && p ? p : {x: q.x, y: q.y, z: q.z};
    },
    distance, far: () => distance() > WHOLE,
    heading() { const c = toGame(camera.position), t = target(); return Math.atan2(t.y - c.y, t.x - c.x) / rad - 90; },   // the way the camera looks, 0 is north
    frameNow() { return map.frame(); }, stats: () => ({...map.stats(), loading, things: things.size, ...(real && {world: real.stats()}), ...(starting && {world: {done: false}}), plain: [...things.values()].filter(t => t.own && typeof t.id !== 'string').length}),
    models,
    screen(x, y, z) { const v = toScene(x, y, z).project(camera), r = canvas.getBoundingClientRect(); return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; },
    handles() { sizeGizmo(); return {z: api.screen(centre.x, centre.y, arrow.position.z + arrow.scale.z * 0.8), turn: api.screen(centre.x + turn.scale.x, centre.y, turn.position.z)}; },
    dispose() { gone = true; fly = null; starting = null; real?.dispose(); real = null; clearTimeout(settle); controls.dispose(); for (const t of things.values()) erase(t); dropPatch(); shadeMat.dispose(); models.dispose(); env.dispose(); map.dispose(); },
  };
  return api;
}
