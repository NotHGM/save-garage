// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's real world, how it looks: the shaders of the tiles, the shared things, the plants far away, the grass,
// the water and the sky. One sunny afternoon: `U` holds the light, the haze and the tables all of them read.
// A material is a cell pair of matTab ([picture, uv scale, cutoff, class + 8 x glow], [r, g, b] or for the ground [the tile's
// west edge, its south edge]); a picture a cell of texTab ([pool, layer, side, 1] and its mean colour).

import * as THREE from 'three';

export const TAB = 512;                                    // the tables' width
export const CLASSES = ['solid', 'cut', 'laid', 'glass', 'ground', 'far'];

export function uniforms(pools, matTab, texTab) {
  const U = {matTab: {value: matTab.three}, texTab: {value: texTab.three}, eye: {value: new THREE.Vector3()}, time: {value: 0}, grid: {value: new THREE.Vector2()},
    sunDir: {value: new THREE.Vector3(-0.44, 0.74, 0.5).normalize()}, sunCol: {value: new THREE.Color().setRGB(2.55, 2.3, 1.95)}, skyCol: {value: new THREE.Color().setRGB(0.62, 0.76, 0.98)}, bounce: {value: new THREE.Color().setRGB(0.42, 0.38, 0.31)},
    zenith: {value: new THREE.Color().setRGB(0.045, 0.24, 0.86)}, horizon: {value: new THREE.Color().setRGB(0.52, 0.8, 1.16)}, haze: {value: 1 / 7600}, detail: {value: new THREE.Vector4(-1, -1, -1, -1)}, plants: {value: 0}, plantEye: {value: new THREE.Vector3()}, shadowOn: {value: 1}};
  pools.pools.forEach((p, i) => { U['p' + i] = {value: p.three}; });
  return U;
}

// the ground's height at a point of the scene, and whether it is known there
const BED = `
  uniform highp sampler2D bed; uniform vec4 bedBox;
  vec2 bedAt(vec2 p) {
    vec2 s = vec2(textureSize(bed, 0)), q = (p - bedBox.xy) / bedBox.zw * s - 0.5; q.y = s.y - 1.0 - q.y;
    if (q.x < 1.0 || q.y < 1.0 || q.x > s.x - 2.0 || q.y > s.y - 2.0) return vec2(0.0);
    ivec2 i = ivec2(floor(q)); vec2 f = fract(q);
    vec2 a = texelFetch(bed, i, 0).rg, b = texelFetch(bed, i + ivec2(1, 0), 0).rg, c = texelFetch(bed, i + ivec2(0, 1), 0).rg, d = texelFetch(bed, i + ivec2(1, 1), 0).rg;
    return vec2(mix(mix(a.x, b.x, f.x), mix(c.x, d.x, f.x), f.y), min(min(a.y, b.y), min(c.y, d.y)));       // the second: over 0.5 where the ground is known
  }`;
export function bedMaterial(U) {                            // the ground seen from straight above: height, and its picture's cell
  return new THREE.ShaderMaterial({uniforms: {matTab: U.matTab, texTab: U.texTab}, side: THREE.DoubleSide,
    vertexShader: `${TABLES} ${PLACE(false)} varying float vH; flat varying float vM; void main() { vec3 n; vec3 p = stand(n); vH = p.y; vM = aPos.w; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
    fragmentShader: 'varying float vH; flat varying float vM; void main() { gl_FragColor = vec4(vH, vM + 1.0, 0.0, 1.0); }'});
}

// ---- what all the shaders share
export const AIR = `
  vec3 leafy(vec3 c) { return mix(vec3(dot(c, vec3(0.3, 0.59, 0.11))), c, 0.8) * vec3(0.9, 1.0, 0.95); }      // leaves less loud than their pictures
  uniform vec3 eye, sunDir, sunCol, skyCol, bounce, zenith, horizon; uniform float haze, time;
  vec3 skyAt(vec3 d) {
    float h = clamp(d.y, 0.0, 1.0), s = max(dot(d, sunDir), 0.0);
    vec3 c = mix(horizon, zenith, 1.0 - exp(-h * 3.2));
    return c + vec3(1.0, 0.8, 0.55) * (pow(s, 8.0) * 0.12 + pow(s, 90.0) * 0.35);
  }
  // the air between: bluish and bright, more of it low down
  vec3 airy(vec3 c, vec3 p) {
    vec3 v = p - eye; float d = length(v), low = exp(-max(0.0, (p.y + eye.y) * 0.5) / 420.0), f = 1.0 - exp(-d * haze * (0.35 + 0.65 * low));
    vec3 a = horizon * 0.92 + vec3(0.5, 0.36, 0.2) * pow(max(dot(v / max(d, 0.01), sunDir), 0.0), 6.0) * 0.35;
    return mix(c, a, f * f * 0.35 + f * 0.65);
  }
  // to the screen: bright things roll off softly instead of clipping
  vec3 film(vec3 c) { c *= 0.54; return clamp((c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0); }`;
const POOLS = `
  precision highp sampler2DArray;
  uniform sampler2DArray p0, p1, p2, p3, p4, p5, p6;
  vec4 pic(float pool, vec3 c, vec2 dx, vec2 dy) {
    if (pool < 0.5) return textureGrad(p0, c, dx, dy); if (pool < 1.5) return textureGrad(p1, c, dx, dy); if (pool < 2.5) return textureGrad(p2, c, dx, dy);
    if (pool < 3.5) return textureGrad(p3, c, dx, dy); if (pool < 4.5) return textureGrad(p4, c, dx, dy); if (pool < 5.5) return textureGrad(p5, c, dx, dy);
    return textureGrad(p6, c, dx, dy);
  }`;
const TABLES = `
  uniform highp sampler2D matTab, texTab;
  vec4 cell(highp sampler2D t, float i) { int k = int(i + 0.5); return texelFetch(t, ivec2(k % ${TAB}, k / ${TAB}), 0); }`;
const PLACE = inst => `
  attribute vec4 aPos; attribute vec2 aUv; attribute vec4 aNrm; attribute vec4 aCol;
  ${inst ? 'attribute vec3 iPos; attribute vec4 iQuat; attribute vec3 iScale;\n  vec3 turn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }' : ''}
  vec3 oct(vec2 e) { vec3 n = vec3(e.x, 1.0 - abs(e.x) - abs(e.y), e.y); if (n.y < 0.0) n.xz = (1.0 - abs(n.zx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.z >= 0.0 ? 1.0 : -1.0); return normalize(n); }
  vec3 stand(out vec3 n) {
    n = oct(aNrm.xy);
    vec3 p = (modelMatrix * vec4(aPos.xyz, 1.0)).xyz;
    ${inst ? 'p = turn(iQuat, p * iScale) + iPos; n = normalize(turn(iQuat, n / max(iScale, vec3(0.001))));' : ''}
    return p;
  }`;

const vert = (kind, inst) => `
  ${TABLES} ${PLACE(inst)}
  flat varying vec4 vPic; flat varying vec3 vMean; flat varying vec2 vMat; varying vec3 vP; varying vec3 vN; varying vec2 vUv; varying vec4 vC;
  #include <common>
  #include <shadowmap_pars_vertex>
  void main() {
    vec3 n; vec3 p = stand(n);
    vec4 a = cell(matTab, aPos.w * 2.0), b = cell(matTab, aPos.w * 2.0 + 1.0), t = vec4(-1.0);
    vMean = b.rgb;
    if (a.x >= 0.0) { t = cell(texTab, a.x * 2.0); ${kind === 'ground' ? 'vMean = cell(texTab, a.x * 2.0 + 1.0).rgb;' : ''} }
    vPic = vec4(t.x, t.y, t.z, a.z); vMat = vec2(floor(a.w / 8.0), 0.0);
    vUv = ${kind === 'ground' ? 'vec2((p.x - b.x) / 128.0, 1.0 - (b.y - p.z) / 128.0)' : 'aUv * a.y / 2048.0'};
    vP = p; vN = n; vC = aCol;
    vec4 worldPosition = vec4(p, 1.0); vec3 transformedNormal = (viewMatrix * vec4(n, 0.0)).xyz;
    #include <shadowmap_vertex>
    gl_Position = projectionMatrix * viewMatrix * worldPosition;${kind === 'far' ? '\n    if (a.y == 0.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);       // its tile shows a better one' : ''}
  }`;

const LIGHT = `
  #include <common>
  #include <packing>
  #include <lights_pars_begin>
  #include <shadowmap_pars_fragment>
  #include <shadowmask_pars_fragment>
  uniform float shadowOn;
  vec3 lit(vec3 albedo, vec3 n, float wrap, float open) {
    float d = dot(n, sunDir), sun = wrap > 0.0 ? max((d + wrap) / (1.0 + wrap), 0.0) : max(d, 0.0), sh = shadowOn > 0.5 ? getShadowMask() : 1.0;
    vec3 amb = mix(bounce, skyCol, n.y * 0.5 + 0.5) * open;
    return albedo * (sunCol * sun * sh + amb);
  }`;
const frag = kind => `
  ${POOLS} ${AIR} ${LIGHT}
  flat varying vec4 vPic; flat varying vec3 vMean; flat varying vec2 vMat; varying vec3 vP; varying vec3 vN; varying vec2 vUv; varying vec4 vC;
  uniform vec4 detail; uniform vec2 grid;
  // grain close by: grass, asphalt, concrete or sand, by the picture's colour
  vec3 grain(vec3 c, float far) {
    if (detail.x < -0.5 || far > 90.0) return c;
    vec2 w = vP.xz + grid, q = w / 2.9, r = vec2(0.8 * w.x + 0.6 * w.y, -0.6 * w.x + 0.8 * w.y) / 2.3, gx = dFdx(w), gy = dFdy(w);
    float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b)), sat = (hi - lo) / max(hi, 0.02), warm = c.r - c.b;
    float green = smoothstep(0.0, 0.12, (c.g - c.r * 0.93) / max(hi, 0.02)) * smoothstep(0.1, 0.3, sat), sand = (1.0 - green) * smoothstep(0.22, 0.45, sat) * step(0.0, warm), hard = 1.0 - green - sand, pale = smoothstep(0.16, 0.36, hi);
    vec3 d = vec3(0.0);
    if (green > 0.02) d += green * pow(pic(0.0, vec3(q, detail.x), gx / 2.9, gy / 2.9).rgb, vec3(2.2)) / vec3(0.133, 0.156, 0.038);
    if (hard * (1.0 - pale) > 0.02) d += hard * (1.0 - pale) * pow(pic(0.0, vec3(r, detail.y), gx / 2.3, gy / 2.3).rgb, vec3(2.2)) / vec3(0.22, 0.213, 0.19);
    if (hard * pale > 0.02) d += hard * pale * pow(pic(0.0, vec3(r, detail.z), gx / 2.3, gy / 2.3).rgb, vec3(2.2)) / vec3(0.64, 0.6, 0.55);
    if (sand > 0.02) d += sand * pow(pic(0.0, vec3(q, detail.w), gx / 2.9, gy / 2.9).rgb, vec3(2.2)) / vec3(0.42, 0.36, 0.28);
    float g = dot(d, vec3(0.3, 0.59, 0.11));
    c *= mix(vec3(1.0), clamp(mix(vec3(g), d, 0.35), 0.35, 1.9), 0.85 * (1.0 - smoothstep(25.0, 90.0, far)));
    return c;
  }
  void main() {
    vec2 dx = dFdx(vUv), dy = dFdy(vUv);
    vec4 c = vec4(vMean, 1.0);
    vec3 n = ${kind === 'far' ? 'normalize(cross(dFdx(vP), dFdy(vP)))' : 'normalize(vN)'}, v = eye - vP; float far = length(v); v /= far;
    ${kind === 'ground' ? `
    if (vPic.x > -0.5) c.rgb = pic(vPic.x, vec3(clamp(vUv, 0.5 / vPic.z, 1.0 - 0.5 / vPic.z), vPic.y), dx, dy).rgb;
    c.rgb = pow(c.rgb, vec3(2.2));
    c.rgb = grain(c.rgb, far);
    vec3 col = lit(c.rgb, n, 0.0, 1.0);` : `
    float lod = 0.0;${kind === 'cut' ? ' if (vPic.x < -0.5) discard;       // no picture yet: not a wall' : ''}
    ${kind === 'solid' ? 'if (vMat.x > 1.5) { dx = vec2(max(abs(dx.x), 0.03), dx.y); dy = vec2(dy.x, max(abs(dy.y), 0.03)); }       // a deck of a bridge: its picture is drawn out over 60 m, only the shades of it count' : ''}
    if (vPic.x > -0.5) {
      c = pic(vPic.x, vec3(vUv, vPic.y), dx, dy);
      lod = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy)) * vPic.z * vPic.z));
    }
    ${kind === 'cut' ? 'c.a *= 1.0 + lod * 0.28; if (c.a < vPic.w) discard;' : ''}
    c.rgb = pow(c.rgb, vec3(2.2)) * pow(vC.rgb, vec3(2.2));
    ${kind === 'solid' ? 'if (vMat.x > 1.5 && n.y > 0.6) c.rgb = grain(c.rgb, far);' : ''}
    if (!gl_FrontFacing) n = -n;
    ${kind === 'glass' ? `
    vec3 h = reflect(-v, n); float f = 0.06 + 0.94 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
    vec3 col = lit(c.rgb * 0.35, n, 0.0, 1.0) + skyAt(vec3(h.x, abs(h.y), h.z)) * (0.25 + 0.75 * f) * 0.7 + sunCol * pow(max(dot(h, sunDir), 0.0), 400.0) * 2.0;
    c.a = clamp(max(c.a * 0.5, 0.35) + f, 0.0, 0.95);` : kind === 'cut' ? `
    float soft = c.g > c.b * 1.12 && c.g > c.r * 0.8 ? 1.0 : 0.0;     // leaves let light through
    if (soft > 0.5) c.rgb = leafy(c.rgb);
    if (soft > 0.5) n = normalize(mix(n, vec3(0.0, 1.0, 0.0), 0.35));
    vec3 col = lit(c.rgb, n, soft * 0.55, 1.0);` : kind === 'laid' ? `
    c.a *= vC.a * mix(0.42, 1.0, smoothstep(0.01, 0.09, max(c.r, max(c.g, c.b)))); if (c.a < 0.02) discard;       // rubber and dirt is a film, paint covers
    vec3 col = lit(c.rgb, n, 0.0, 1.0);` : `
    vec3 h = reflect(-v, n); float f = pow(1.0 - max(dot(n, v), 0.0), 5.0) * 0.22;
    vec3 col = lit(c.rgb, n, 0.0, 1.0) + skyAt(vec3(h.x, abs(h.y), h.z)) * f * 0.5;`}
    if (vMat.x > 0.5 && vMat.x < 1.5) col += c.rgb * 0.9;`}
    gl_FragColor = vec4(film(airy(col, vP)), ${kind === 'laid' || kind === 'glass' ? 'c.a' : '1.0'});
    #include <colorspace_fragment>
  }`;

// the materials of a tile (or of shared things, inst), in the order of the classes, and the one that throws their shadows
export function materials(U, inst) {
  const lights = () => THREE.UniformsUtils.clone(THREE.UniformsLib.lights);
  const list = CLASSES.map(kind => {
    const m = new THREE.ShaderMaterial({uniforms: {...lights(), ...U}, vertexShader: vert(kind, inst), fragmentShader: frag(kind), lights: true, side: kind === 'ground' ? THREE.FrontSide : THREE.DoubleSide});
    if (kind === 'laid') Object.assign(m, {transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -3});
    if (kind === 'glass') Object.assign(m, {transparent: true, depthWrite: false});
    m.shadowSide = kind === 'ground' ? THREE.DoubleSide : null;
    return m;
  });
  const depth = new THREE.ShaderMaterial({uniforms: U, side: THREE.DoubleSide, vertexShader: `
    ${TABLES} ${PLACE(inst)} flat varying vec4 vPic; varying vec2 vUv;
    void main() {
      vec3 n; vec3 p = stand(n); vec4 a = cell(matTab, aPos.w * 2.0); float k = mod(a.w, 8.0);
      vPic = a.x >= 0.0 && k > 0.5 && k < 1.5 ? vec4(cell(texTab, a.x * 2.0).xyz, a.z) : vec4(-1.0);
      vUv = aUv * a.y / 2048.0;
      gl_Position = k > 1.5 && k < 3.5 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * vec4(p, 1.0);
    }`, fragmentShader: `
    #include <packing>
    ${POOLS} flat varying vec4 vPic; varying vec2 vUv;
    void main() { if (vPic.x > -0.5 && pic(vPic.x, vec3(vUv, vPic.y), dFdx(vUv), dFdy(vUv)).a < vPic.w) discard; gl_FragColor = packDepthToRGBA(gl_FragCoord.z); }`});
  return {list, depth};
}

// ---- plants too far away for their real shape: a card that shows them from the nearest of eight sides
export function plantMaterial(U) {
  return new THREE.ShaderMaterial({uniforms: {...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...U, close: {value: 0}}, lights: true, side: THREE.DoubleSide, vertexShader: `
    ${TABLES} attribute vec2 corner; attribute vec4 iPos; attribute vec4 iLook; uniform vec3 plantEye; uniform float close;
    flat varying vec4 vPic; flat varying vec3 vMean; varying vec2 vUv; varying vec3 vP; varying vec3 vN; varying vec2 vAt; flat varying float vTone;
    #include <common>
    #include <shadowmap_pars_vertex>
    void main() {                                          // iPos: where it stands, its turn; iLook: picture, width, height, its foot
      vec2 to = plantEye.xz - iPos.xz; float d = length(to); to /= max(d, 0.01);
      vPic = cell(texTab, iLook.x * 2.0); vMean = cell(texTab, iLook.x * 2.0 + 1.0).rgb;
      vec3 side = vec3(to.y, 0.0, -to.x), p = iPos.xyz + side * (corner.x - 0.5) * iLook.y + vec3(0.0, iLook.w + corner.y * iLook.z, 0.0);
      float a = fract((atan(to.x, to.y) - iPos.w) / 6.2831853 + 1.0 + 0.0625); float k = floor(a * 8.0);
      vUv = (vec2(mod(k, 4.0), floor(k / 4.0)) + vec2(corner.x, 1.0 - corner.y)) / vec2(4.0, 2.0);
      vAt = corner * 2.0 - 1.0; vP = p; vN = normalize(side * vAt.x * 0.8 + vec3(to.x, 0.0, to.y) * 0.6 + vec3(0.0, 0.35 + corner.y * 0.6, 0.0));
      vTone = 0.86 + 0.28 * fract(sin(dot(iPos.xz, vec2(12.9, 78.2))) * 4375.5);
      vec4 worldPosition = vec4(p, 1.0); vec3 transformedNormal = (viewMatrix * vec4(vN, 0.0)).xyz;
      #include <shadowmap_vertex>
      gl_Position = d < close || vPic.x < -0.5 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * viewMatrix * worldPosition;
    }`, fragmentShader: `
    ${POOLS} ${AIR} ${LIGHT}
    flat varying vec4 vPic; flat varying vec3 vMean; varying vec2 vUv; varying vec3 vP; varying vec3 vN; varying vec2 vAt; flat varying float vTone;
    void main() {
      vec2 dx = dFdx(vUv), dy = dFdy(vUv); vec4 c = pic(vPic.x, vec3(vUv, vPic.y), dx, dy);
      if (c.a * (1.0 + 0.2 * max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy)) * 262144.0))) < 0.45) discard;
      gl_FragColor = vec4(film(airy(lit(leafy(pow(c.rgb, vec3(2.2))) * vTone, normalize(vN), 0.55, 0.85), vP)), 1.0);
      #include <colorspace_fragment>
    }`});
}

// ---- the sky: blue, paler towards the horizon, with small fair-weather clouds
export function sky(U) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({uniforms: U, side: THREE.BackSide, depthWrite: false, depthTest: false,
    vertexShader: 'varying vec3 vDir; void main() { vDir = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = vec4(p.xy, p.w * 0.99999, p.w); }',
    fragmentShader: `${AIR} varying vec3 vDir;
      float hash(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
      float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { s += a * noise(p); p = p * 2.03 + 17.3; a *= 0.5; } return s; }
      void main() {
        vec3 d = normalize(vDir), c = skyAt(d);
        if (d.y > 0.015) {
          vec2 p = d.xz / (d.y + 0.08) * 1.15 + 3.7;
          float f = fbm(p), g = fbm(p + sunDir.xz * 0.22), k = smoothstep(0.56, 0.78, f), thin = smoothstep(0.35, 0.8, fbm(p * vec2(0.5, 1.7) + 9.0)) * 0.22;
          vec3 cloud = mix(vec3(0.84, 0.93, 1.06), vec3(1.7, 1.66, 1.6), clamp(0.55 + (f - g) * 3.2 + 0.25 * (1.0 - k), 0.0, 1.0));
          float up = smoothstep(0.015, 0.16, d.y);
          c = mix(c, vec3(1.0), thin * up); c = mix(c, cloud, k * 0.92 * up);
        }
        float s = dot(d, sunDir); c += vec3(6.0, 5.4, 4.4) * smoothstep(0.99955, 0.9998, s);
        gl_FragColor = vec4(film(c), 1.0);
        #include <colorspace_fragment>
      }`}));
  m.frustumCulled = false; m.renderOrder = -19;
  return m;
}

// ---- the water: clear at the edge, deeper blue out, waves that move with the time given, the sky in it at a low angle.
// geometry: flat pieces with their own height. U.bed is the ground from above (bedMaterial), U.bedBox where that is
export function water(U, geometry) {
  const m = new THREE.Mesh(geometry, new THREE.ShaderMaterial({uniforms: {...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...U}, lights: true, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: `varying vec3 vP;
      #include <common>
      #include <shadowmap_pars_vertex>
      void main() { vec4 worldPosition = modelMatrix * vec4(position, 1.0); vP = worldPosition.xyz; vec3 transformedNormal = (viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
        #include <shadowmap_vertex>
        gl_Position = projectionMatrix * viewMatrix * worldPosition; }`,
    fragmentShader: `${AIR} ${LIGHT} varying vec3 vP; ${BED} uniform vec2 grid;
      float hash(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
      float h(vec2 p) { float t = time; return noise(p * 0.11 + t * 0.10) * 1.3 + noise(p.yx * 0.27 - t * 0.17) * 0.55 + noise(p * 0.8 + vec2(t * 0.4, -t * 0.3)) * 0.2 + noise(p.yx * 2.1 + t * 0.6) * 0.07; }
      void main() {
        vec2 w = mod(vP.xz + grid, 2048.0); vec3 v = eye - vP; float far = length(v); v /= far;
        float e = 0.35 + far * 0.004, k = 1.0 / (1.0 + far * 0.004), a = h(w);
        vec3 n = normalize(vec3((a - h(w + vec2(e, 0.0))) / e * k * 0.55, 1.0, (a - h(w + vec2(0.0, e))) / e * k * 0.55));
        vec2 g = bedAt(vP.xz); float deep = g.y < 0.5 ? 9.0 : max(0.0, vP.y - g.x);
        float f = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.0), 5.0), thick = deep / max(0.25, abs(v.y));
        // out where no sea bed is known the colour goes over to the deep one, without an edge
        float open = 0.0; for (int i = 0; i < 6; i++) { float t = float(i) * 1.047; vec2 q = bedAt(vP.xz + vec2(cos(t), sin(t)) * (i % 2 == 0 ? 36.0 : 80.0)); open += q.y < 0.5 ? 9.0 : clamp(vP.y - q.x, 0.0, 9.0); }
        vec3 body = mix(vec3(0.13, 0.66, 0.66), vec3(0.012, 0.2, 0.36), 1.0 - exp(-mix(deep, open / 6.0, smoothstep(1.5, 4.0, deep)) * 0.16));
        vec3 r = reflect(-v, n); r.y = abs(r.y);
        float sh = shadowOn > 0.5 ? getShadowMask() : 1.0;       // what stands or hangs over the water darkens it
        vec3 c = mix(body * (0.4 + (0.15 + 0.45 * sunDir.y) * sh) * 1.15 * mix(0.72, 1.0, sh), skyAt(r), min(f, 0.6)) + sunCol * pow(max(dot(r, sunDir), 0.0), 320.0) * 1.6 * k * sh;
        float foam = (1.0 - smoothstep(0.03, 0.32, deep)) * smoothstep(0.45, 0.8, noise(w * 1.7 + time * 0.25) * 0.6 + noise(w * 0.35 - time * 0.12) * 0.5);
        c = mix(c, vec3(1.0), foam * 0.6);
        float clear = clamp(1.0 - exp(-thick * 0.42) + f * 0.8 + foam * 0.5, 0.0, 0.985) * smoothstep(0.0, 0.08, deep);
        gl_FragColor = vec4(film(airy(c, vP)), clear * (1.0 - smoothstep(6500.0, 9500.0, far)));
        #include <colorspace_fragment>
      }`}));
  m.renderOrder = 4; m.frustumCulled = false; m.receiveShadow = true;
  return m;
}

// ---- grass round the camera: tufts on a grid that goes with it, each where the ground's picture is green, in its colour
export function grassMaterial(U, count) {
  const side = Math.ceil(Math.sqrt(count)), n = side * side, at = new Float32Array(n * 2), v = [], idx = [];
  for (let i = 0; i < n; i++) { at[i * 2] = i % side; at[i * 2 + 1] = Math.floor(i / side); }
  for (let b = 0; b < 5; b++) { const k = v.length / 4; v.push(-1, 0, b, 0, 1, 0, b, 0, -0.55, 0.55, b, 0, 0.55, 0.55, b, 0, 0, 1, b, 0); idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2, k + 2, k + 3, k + 4); }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('blade', new THREE.Float32BufferAttribute(v, 4)); g.setAttribute('spot', new THREE.InstancedBufferAttribute(at, 2)); g.setIndex(idx); g.instanceCount = n;
  const STEP = 0.24, m = new THREE.Mesh(g, new THREE.ShaderMaterial({uniforms: {...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...U}, lights: true, side: THREE.DoubleSide, vertexShader: `
    ${TABLES} ${BED} ${POOLS} attribute vec4 blade; attribute vec2 spot; uniform vec3 eye; uniform float time;
    varying vec3 vP; varying vec3 vCol; varying float vUp;
    #include <common>
    #include <shadowmap_pars_vertex>
    float h1(vec2 p) { p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
    void main() {
      gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vP = vec3(0.0); vCol = vec3(0.0); vUp = blade.y;
      vec3 transformedNormal = vec3(0.0, 1.0, 0.0); vec4 worldPosition = vec4(0.0);
      vec2 id = floor(eye.xz / ${STEP}) + spot - ${(side / 2).toFixed(1)}, r = vec2(h1(mod(id, 977.0)), h1(mod(id.yx + 31.0, 983.0))), w = (id + r) * ${STEP};
      float d = distance(w, eye.xz), reach = ${(side / 2 * STEP).toFixed(2)};
      vec2 g = bedAt(w);
      if (d < reach && g.y > 0.5) {
        ivec2 s = textureSize(bed, 0); vec2 q = (w - bedBox.xy) / bedBox.zw * vec2(s); q.y = float(s.y) - q.y;
        float mi = texelFetch(bed, ivec2(q), 0).g - 1.0; vec4 a = cell(matTab, mi * 2.0), b = cell(matTab, mi * 2.0 + 1.0);
        if (a.x >= 0.0) {
          vec4 t = cell(texTab, a.x * 2.0);
          if (t.x > -0.5) {
            vec2 uv = vec2((w.x - b.x) / 128.0, 1.0 - (b.y - w.y) / 128.0);
            vec3 c = pow(pic(t.x, vec3(uv, t.y), vec2(1.0 / t.z, 0.0), vec2(0.0, 1.0 / t.z)).rgb, vec3(2.2));
            float hi = max(c.r, max(c.g, c.b)), sat = (hi - min(c.r, min(c.g, c.b))) / max(hi, 0.02), green = smoothstep(0.01, 0.10, (c.g - c.r * 0.96) / max(hi, 0.02)) * smoothstep(0.22, 0.4, sat);
            float keep = green * (1.0 - smoothstep(0.55, 1.0, d / reach)), k = h1(mod(id + 7.0, 991.0));
            if (k < keep) {
              float tall = (0.05 + 0.11 * r.x) * (0.6 + 0.4 * green), ang = blade.z * 1.2566 + r.y * 6.28; vec2 dir = vec2(cos(ang), sin(ang)), lean = dir * blade.y * blade.y * tall * (0.35 + 0.5 * r.y);
              lean += vec2(sin(time * 1.7 + w.x * 0.5), cos(time * 1.3 + w.y * 0.5)) * 0.018 * blade.y;
              vec3 p = vec3(w.x + dir.x * 0.07, g.x - 0.01, w.y + dir.y * 0.07) + vec3(-dir.y, 0.0, dir.x) * blade.x * 0.011 * (1.0 + d * 0.06) + vec3(lean.x, blade.y * tall, lean.y);
              vCol = c * (0.75 + 0.6 * blade.y) * (0.8 + 0.45 * r.x) * vec3(1.02, 1.06, 0.9); vP = p;
              worldPosition = vec4(p, 1.0); transformedNormal = (viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
              gl_Position = projectionMatrix * viewMatrix * worldPosition;
            }
          }
        }
      }
      #include <shadowmap_vertex>
    }`, fragmentShader: `${AIR} ${LIGHT} varying vec3 vP; varying vec3 vCol; varying float vUp;
    void main() { gl_FragColor = vec4(film(airy(lit(vCol, normalize(vec3(0.0, 1.0, 0.0)), 0.3, 0.9), vP)), 1.0);
      #include <colorspace_fragment>
    }`}));
  m.frustumCulled = false; m.renderOrder = 3; m.receiveShadow = true;
  return m;
}
