// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The new Wardrobe's materials (lane A, private to viewer.js): what the models need on top of what their files say.
// - Normal maps: files made before 1.57 carry the game's DirectX maps (green down), so their Y is turned over here; the
//   fixed files (<stem>.n1.glb, the hd bases, HD+) are glTF maps already (04-hdplus-contract.md 1).
// - Skin: a soft scatter past the light's edge, tinted with the game's subsurface colour (extras.sg_skin.profile in the
//   HD+ files, the same skin_default profile otherwise), and a little less image-based shine. Cheap, no extra pass.
// - The neck and wrist seams: the body's skin meshes meet at duplicated vertices whose normals differ, which drew a line
//   around the neck; their normals are averaged where they meet.
// - Cross-fades: each piece's materials can dissolve in or out with a screen-space dither (two copies of one piece, web
//   and HD, fade one into the other with no pop and no sorting), and glow at the rim (the selected piece, a preview).
// - Pictures go to the graphics card one or two a frame before a piece is shown, so a try-on never stalls a frame.
// three.js comes in as an argument, so this file loads in Node with no DOM.
export const NAME = 'viewer-look';
export const LANE = 'A';

// the game's skin shaders in the bases (web and hd tiers have no sg_skin extras): body, hands and feet, and the head
export const SKIN_SHADERS = Object.freeze(['210fbc6a', '379efcef']);
const shaderOf = name => (/shader\d+_([0-9a-f]{8})/.exec(String(name || '')) || [])[1] || '';
export const isSkin = m => !!(m?.userData?.sg_skin || SKIN_SHADERS.includes(shaderOf(m?.name)));
// the game's skin_default scatter colour (ff0d21, linear) mixed towards white so it tints rather than paints
export function scatterColour(THREE, m) {
  const hex = String(m?.userData?.sg_skin?.profile?.scatter_color || 'ff0d21ff').slice(0, 6);
  const c = new THREE.Color().setRGB(parseInt(hex.slice(0, 2), 16) / 255, parseInt(hex.slice(2, 4), 16) / 255, parseInt(hex.slice(4, 6), 16) / 255);
  return new THREE.Color(1, 1, 1).lerp(c, 0.55).multiplyScalar(0.5);
}

const DIFFUSE = 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );';
const SKIN_DIFFUSE = `{
    float sgNL = dot( geometryNormal, directLight.direction );
    float sgW = saturate( ( sgNL + 0.5 ) / 1.5 );
    vec3 sgBand = sgScatter * max( sgW - saturate( sgNL ), 0.0 ) * directLight.color;
    reflectedLight.directDiffuse += ( irradiance + sgBand ) * BRDF_Lambert( material.diffuseColor );
  }`;
const FADE = `
uniform float sgFade; uniform float sgFadeSide; uniform vec3 sgRim;
float sgHash( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;

// one piece's uniforms, shared by all its materials: fade (1 shown), fadeSide (0 fades in as fade goes 0 to 1, 1 fades
// out), rim (the glow colour, black for none)
export function pieceUniforms(THREE) {
  return {sgFade: {value: 1}, sgFadeSide: {value: 0}, sgRim: {value: new THREE.Color(0, 0, 0)}};
}

// a mesh material patched with the piece's uniforms (and the skin's light when skin): compiled once per kind and shared
export function patchMaterial(THREE, m, U, {skin = false} = {}) {
  if (!m || m.isShaderMaterial) return m;
  const scatter = skin ? {value: scatterColour(THREE, m)} : null;
  if (skin && 'envMapIntensity' in m) m.envMapIntensity = 0.8;
  m.onBeforeCompile = sh => {
    sh.uniforms.sgFade = U.sgFade; sh.uniforms.sgFadeSide = U.sgFadeSide; sh.uniforms.sgRim = U.sgRim;
    let f = sh.fragmentShader;
    if (skin && scatter) {
      sh.uniforms.sgScatter = scatter;
      const chunk = THREE.ShaderChunk.lights_physical_pars_fragment;
      if (chunk.includes(DIFFUSE)) f = f.replace('#include <lights_physical_pars_fragment>', 'uniform vec3 sgScatter;\n' + chunk.replace(DIFFUSE, SKIN_DIFFUSE));
    }
    f = f.replace('void main() {', `${FADE}void main() {
  { float sgH = sgHash( gl_FragCoord.xy ); if ( sgFadeSide < 0.5 ? sgH >= sgFade : sgH < sgFade ) discard; }`);
    f = f.replace('#include <opaque_fragment>', `outgoingLight += sgRim * pow( 1.0 - saturate( abs( dot( normal, normalize( vViewPosition ) ) ) ), 2.5 );
  #include <opaque_fragment>`);
    sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => (skin ? 'sgwdx-skin-1' : 'sgwdx-1');
  m.needsUpdate = true;
  return m;
}

// every material of a copy patched with its piece's uniforms; hair materials (ShaderMaterial) get the piece's and the
// view's uniform objects (a material's copy has copies of its uniforms). base: the body (its skin is lit as skin)
export function patchTree(THREE, root, U, {base = false, shared = null, raycast = null} = {}) {
  root.traverse(o => {
    if (!o.material) return;
    if (raycast && o.userData?.sgHair && o.geometry?.userData?.sgLine) o.raycast = raycast;
    for (const m of [].concat(o.material)) {
      if (m.isShaderMaterial && m.userData?.sgHair) {
        Object.assign(m.uniforms, {sgFade: U.sgFade, sgFadeSide: U.sgFadeSide, sgRim: U.sgRim}, shared || {});
      } else if (o.isMesh) patchMaterial(THREE, m, U, {skin: base && isSkin(m)});
    }
  });
}

// normal maps of a file read as glTF maps: a pre-1.57 file's are DirectX (green down), turned over once per kept model
export function fixNormals(root, greenUp) {
  let n = 0;
  root.traverse(o => {
    for (const m of [].concat(o.material || [])) {
      if (!m?.normalMap || m.userData.sgNormalFixed) continue;
      m.userData.sgNormalFixed = true;
      if (!greenUp) { m.normalScale.y = -m.normalScale.y; n++; }
    }
  });
  return n;
}

// the body's skin meshes meet at the neck, wrists and ankles at duplicated vertices: each such vertex takes the mean of
// their normals, so the light runs over the seam. Answers how many vertices changed
export function weldSeams(THREE, root, {test = isSkin, tol = 1e-4} = {}) {
  const meshes = [];
  root.traverse(o => { if (o.isMesh && [].concat(o.material).some(test) && o.geometry?.getAttribute('normal')) meshes.push(o); });
  if (meshes.length < 2) return 0;
  const key = (x, y, z) => `${Math.round(x / tol)},${Math.round(y / tol)},${Math.round(z / tol)}`;
  const at = new Map(), v = new THREE.Vector3();
  meshes.forEach((o, mi) => {
    const p = o.geometry.getAttribute('position'), M = o.isSkinnedMesh ? o.bindMatrix : null;
    for (let i = 0; i < p.count; i++) {
      v.set(p.getX(i), p.getY(i), p.getZ(i));
      if (M) v.applyMatrix4(M);
      const k = key(v.x, v.y, v.z);
      let list = at.get(k);
      if (!list) at.set(k, list = []);
      list.push(mi, i);
    }
  });
  let changed = 0;
  const n = new THREE.Vector3(), sum = new THREE.Vector3();
  for (const list of at.values()) {
    if (list.length < 4) continue;
    let many = false;
    for (let j = 2; j < list.length; j += 2) if (list[j] !== list[0]) { many = true; break; }
    if (!many) continue;
    sum.set(0, 0, 0);
    for (let j = 0; j < list.length; j += 2) {
      const a = meshes[list[j]].geometry.getAttribute('normal'), i = list[j + 1];
      sum.add(n.set(a.getX(i), a.getY(i), a.getZ(i)).normalize());
    }
    if (sum.lengthSq() < 1e-8) continue;
    sum.normalize();
    for (let j = 0; j < list.length; j += 2) {
      const a = meshes[list[j]].geometry.getAttribute('normal');
      a.setXYZ(list[j + 1], sum.x, sum.y, sum.z);
      a.needsUpdate = true;
      changed++;
    }
  }
  return changed;
}

// the pictures of a model sent to the graphics card a few a frame (a big one alone), before the model is shown
export async function uploadTextures(renderer, root, slicer) {
  if (!renderer?.initTexture) return 0;
  const seen = new Set();
  root.traverse(o => { for (const m of [].concat(o.material || [])) for (const v of Object.values(m || {})) if (v?.isTexture && v.image) seen.add(v); });
  let n = 0;
  for (const t of seen) {
    const im = t.image, px = (im.naturalWidth || im.width || 0) * (im.naturalHeight || im.height || 0);
    if (px >= 1024 * 1024) await slicer.frame(); else await slicer.yield();
    try { renderer.initTexture(t); n++; } catch { /* drawn as it comes, then */ }
  }
  return n;
}
