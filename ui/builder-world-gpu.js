// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The Map builder's real world, its pictures on the graphics card: thousands of small pictures in a few texture arrays, so
// that a whole tile is drawn at once. A picture is packed as it comes, by the card itself, into the format games use (BC1,
// BC3: an eighth and a quarter of the size); a card without it keeps them unpacked, in fewer and smaller layers.
//
// createPools(renderer, budget) returns {textures (for the shaders: p0.. p6), put(bitmap, alpha, ground, entry), drop(entry), table(w, h),
// flush(), dirty(), bytes, packed, dispose()}. An entry gets {pool, layer}; when a pool is full, `spare(pool, entry)` says who may go for it.

import * as THREE from 'three';

const QUAD = `#version 300 es
void main() { gl_Position = vec4(vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2.0 - 1.0, 0.0, 1.0); }`;
// two BC1 blocks or one BC3 block to a texel: the two end colours along the block's own spread, each pixel the nearest of the four between
const PACK = alpha => `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D src; uniform int lod; out uvec4 o;
uint to565(vec3 c) { uvec3 q = uvec3(clamp(c, 0.0, 1.0) * vec3(31.0, 63.0, 31.0) + 0.5); return q.r << 11 | q.g << 5 | q.b; }
vec3 from565(uint v) { return vec3(float(v >> 11), float(v >> 5 & 63u), float(v & 31u)) / vec3(31.0, 63.0, 31.0); }
vec4 px[16];
void take(ivec2 b) { for (int i = 0; i < 16; i++) px[i] = texelFetch(src, b * 4 + ivec2(i & 3, i >> 2), lod); }
uvec2 colours() {
  vec3 lo = vec3(1.0), hi = vec3(0.0), mid = vec3(0.0);
  for (int i = 0; i < 16; i++) { lo = min(lo, px[i].rgb); hi = max(hi, px[i].rgb); mid += px[i].rgb / 16.0; }
  float rg = 0.0, bg = 0.0;                              // which way red and blue go with green
  for (int i = 0; i < 16; i++) { vec3 d = px[i].rgb - mid; rg += d.r * d.g; bg += d.b * d.g; }
  vec3 inset = (hi - lo) / 16.0; hi -= inset; lo += inset;
  if (rg < 0.0) { float t = hi.r; hi.r = lo.r; lo.r = t; }
  if (bg < 0.0) { float t = hi.b; hi.b = lo.b; lo.b = t; }
  uint a = to565(hi), b = to565(lo);
  if (a == b) return uvec2(a | b << 16, 0u);
  if (a < b) { uint t = a; a = b; b = t; }
  vec3 A = from565(a), D = from565(b) - A; float n = dot(D, D); uint bits = 0u;
  for (int i = 0; i < 16; i++) { int k = int(clamp(dot(px[i].rgb - A, D) / n, 0.0, 1.0) * 3.0 + 0.5); bits |= uint(k == 0 ? 0 : k == 3 ? 1 : k + 1) << uint(2 * i); }
  return uvec2(a | b << 16, bits);
}
uvec2 alphas() {
  float lo = 1.0, hi = 0.0;
  for (int i = 0; i < 16; i++) { lo = min(lo, px[i].a); hi = max(hi, px[i].a); }
  uint a = uint(hi * 255.0 + 0.5), b = uint(lo * 255.0 + 0.5);
  if (a == b) return uvec2(a | b << 8, 0u);
  uint l = a | b << 8, h = 0u;
  for (int i = 0; i < 16; i++) {
    int k = int(clamp((hi - px[i].a) / (hi - lo), 0.0, 1.0) * 7.0 + 0.5); uint c = uint(k == 0 ? 0 : k == 7 ? 1 : k + 1); int s = 16 + 3 * i;
    if (s < 32) { l |= c << uint(s); if (s > 29) h |= c >> uint(32 - s); } else h |= c << uint(s - 32);
  }
  return uvec2(l, h);
}
void main() {
  ivec2 t = ivec2(gl_FragCoord.xy);
  ${alpha ? 'take(t); o = uvec4(alphas(), colours());' : 'take(ivec2(t.x * 2, t.y)); uvec2 a = colours(); take(ivec2(t.x * 2 + 1, t.y)); o = uvec4(a, colours());'}
}`;

// the pools: [side, see-through], and how many layers each gets for a memory budget (a share of it, of what a layer takes)
export const SHAPES = [[512, 0, 0.3], [256, 0, 0.23], [128, 0, 0.1], [512, 1, 0.13], [256, 1, 0.11], [128, 1, 0.06], [1024, 0, 0.07]];
export function poolSizes(budget, packed, most = 2048) {
  return SHAPES.map(([side, alpha, share]) => {
    const bytes = side * side * (packed ? alpha ? 1 : 0.5 : 4) * 4 / 3;
    return {side, alpha, bytes, layers: Math.max(4, Math.min(most, Math.floor(budget * share / bytes)))};
  });
}

export function createPools(renderer, budget, {spare = () => null} = {}) {
  const gl = renderer.getContext(), ext = gl.getExtension('WEBGL_compressed_texture_s3tc'), RGBA32UI = gl.RGBA32UI;
  const BC1 = ext?.COMPRESSED_RGB_S3TC_DXT1_EXT, BC3 = ext?.COMPRESSED_RGBA_S3TC_DXT5_EXT, most = gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS);
  const made = [], own = t => { made.push(t); return t; };
  let touched = false, pools = null, packed = false;
  const program = fs => {
    const p = gl.createProgram();
    for (const [k, s] of [[gl.VERTEX_SHADER, QUAD], [gl.FRAGMENT_SHADER, fs]]) { const x = gl.createShader(k); gl.shaderSource(x, s); gl.compileShader(x); gl.attachShader(p, x); gl.deleteShader(x); }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('world: ' + gl.getProgramInfoLog(p));
    return {p, src: gl.getUniformLocation(p, 'src'), lod: gl.getUniformLocation(p, 'lod')};
  };
  const wrap = (tex, Kind) => { const t = new Kind(); renderer.properties.get(t).__webglTexture = tex; return t; };       // three binds it as it is: its version stays 0
  const vao = gl.createVertexArray(), fbo = gl.createFramebuffer(), fbo2 = gl.createFramebuffer(), pbo = gl.createBuffer();
  let progs = null, target = null;
  const scratch = new Map();                               // side -> a plain texture with its smaller versions
  function plain(side) {
    let t = scratch.get(side);
    if (!t) {
      scratch.set(side, t = own(gl.createTexture()));
      gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, Math.log2(side) + 1, gl.RGBA8, side, side);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    }
    return t;
  }
  const levels = side => Math.log2(side) - 2;               // down to 8 pixels
  function build(pack) {
    packed = pack;
    pools = poolSizes(budget, pack, Math.min(most, 2048)).map(s => {
      const tex = own(gl.createTexture());
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex);
      gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels(s.side), pack ? s.alpha ? BC3 : BC1 : gl.RGBA8, s.side, s.side, s.layers);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAX_LEVEL, levels(s.side) - 1);
      const an = gl.getExtension('EXT_texture_filter_anisotropic');
      if (an) gl.texParameteri(gl.TEXTURE_2D_ARRAY, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(s.side === 1024 ? 8 : 4, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
      return {...s, tex, three: wrap(tex, THREE.DataArrayTexture), free: Array.from({length: s.layers}, (_, i) => s.layers - 1 - i), held: new Set()};
    });
  }
  // the picture in `from` (its version of `side` pixels and all smaller ones) into a layer
  function store(from, big, P, layer) {
    const skip = Math.log2(big / P.side), n = levels(P.side);
    if (!packed) {
      for (let k = 0; k < n; k++) {
        const w = P.side >> k;
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, fbo); gl.framebufferTexture2D(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, from, k + skip);
        gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, fbo2); gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, P.tex, k, layer);
        gl.blitFramebuffer(0, 0, w, w, 0, 0, w, w, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      }
      return;
    }
    const pr = progs[P.alpha ? 1 : 0];
    gl.useProgram(pr.p); gl.bindVertexArray(vao); gl.uniform1i(pr.src, 0); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, from);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, target, 0);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, pbo);
    let at = 0;
    const parts = [];
    for (let k = 0; k < n; k++) {
      const w = P.side >> k, bw = w >> (P.alpha ? 2 : 3), bh = w >> 2, bytes = bw * bh * 16;
      gl.viewport(0, 0, bw, bh); gl.uniform1i(pr.lod, k + skip); gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.readPixels(0, 0, bw, bh, gl.RGBA_INTEGER, gl.UNSIGNED_INT, at);
      parts.push([k, w, bytes, at]); at += bytes;
    }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, pbo); gl.bindTexture(gl.TEXTURE_2D_ARRAY, P.tex);
    for (const [k, w, bytes, off] of parts) gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, k, 0, 0, layer, w, w, 1, P.alpha ? BC3 : BC1, bytes, off);
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
  }
  function clean() {                                       // a known state for raw work; three is told afterwards (settle)
    touched = true;
    for (const k of [gl.BLEND, gl.DEPTH_TEST, gl.CULL_FACE, gl.SCISSOR_TEST, gl.STENCIL_TEST]) gl.disable(k);
    gl.colorMask(true, true, true, true);
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); gl.activeTexture(gl.TEXTURE0);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    for (const k of [gl.UNPACK_ROW_LENGTH, gl.UNPACK_SKIP_PIXELS, gl.UNPACK_SKIP_ROWS]) gl.pixelStorei(k, 0);
  }
  function upload(img, side) {
    const t = plain(side);
    gl.bindTexture(gl.TEXTURE_2D, t);
    if (img.data) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, side, side, gl.RGBA, gl.UNSIGNED_BYTE, img.data); else gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.generateMipmap(gl.TEXTURE_2D);
    return t;
  }
  // a picture packed here must look like itself: two of four colours each are packed and read back
  function works() {
    if (!BC1 || !BC3) return false;
    try {
      packed = true;
      progs = [program(PACK(false)), program(PACK(true))];
      target = own(gl.createTexture()); gl.bindTexture(gl.TEXTURE_2D, target); gl.texStorage2D(gl.TEXTURE_2D, 1, RGBA32UI, 128, 256);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, pbo); gl.bufferData(gl.PIXEL_PACK_BUFFER, 1 << 20, gl.STREAM_COPY); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      const show = program(`#version 300 es
        precision highp float; precision highp sampler2DArray; uniform sampler2DArray src; uniform int lod; out vec4 o;
        void main() { o = textureLod(src, vec3(gl_FragCoord.xy / 2.0, 0.0), float(lod)); }`);
      const side = 128, data = new Uint8Array(side * side * 4), out = new Uint8Array(16), want = (x, y) => [x < 64 ? 220 : 30, y < 64 ? 200 : 60, 90, x < 64 === y < 64 ? 255 : 40];
      for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) data.set(want(x, y), (y * side + x) * 4);
      const flat = own(gl.createTexture()); gl.bindTexture(gl.TEXTURE_2D, flat); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, 2, 2);
      for (const alpha of [0, 1]) {
        const tex = gl.createTexture(), P = {side, alpha, tex};
        gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels(side), alpha ? BC3 : BC1, side, side, 1); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAX_LEVEL, levels(side) - 1);
        gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        store(upload({data}, side), side, P, 0);
        gl.bindFramebuffer(gl.FRAMEBUFFER, fbo2); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, flat, 0); gl.viewport(0, 0, 2, 2);
        gl.useProgram(show.p); gl.uniform1i(show.src, 0); gl.uniform1i(show.lod, 2); gl.bindTexture(gl.TEXTURE_2D_ARRAY, tex); gl.drawArrays(gl.TRIANGLES, 0, 3);
        gl.readPixels(0, 0, 2, 2, gl.RGBA, gl.UNSIGNED_BYTE, out);
        gl.deleteTexture(tex);
        for (let i = 0; i < 4; i++) { const w = want((i & 1) * 100, (i >> 1) * 100); for (let c = 0; c < 3 + alpha; c++) if (Math.abs(out[i * 4 + c] - w[c]) > 14) { console.info('world: packed pictures come out wrong here', alpha, i, c, out[i * 4 + c], w[c], gl.getError()); return false; } }
      }
      gl.deleteProgram(show.p);
      return gl.getError() === gl.NO_ERROR;
    } catch (e) { console.info(String(e?.message || e)); return false; }
  }
  const tables = [];
  const api = {
    get packed() { return packed; }, get pools() { return pools; },
    bytes: () => pools.reduce((s, p) => s + p.layers * p.bytes, 0), used: () => pools.map(p => p.held.size + '/' + p.layers).join(' '),
    // a picture into the pool of its size, or the next smaller one; false when there is no room at all
    put(img, side, alpha, entry) {
      clean();
      const list = [6, 0, 1, 2, 3, 4, 5].filter(i => pools[i].alpha === (alpha ? 1 : 0) && pools[i].side <= Math.max(128, side));
      for (const i of list) {
        const P = pools[i];
        let layer = P.free.pop();
        if (layer === undefined) { const old = spare(P, entry); if (old) { api.drop(old); layer = P.free.pop(); } }
        if (layer === undefined) continue;
        if (entry.pool !== undefined && entry.pool >= 0) api.drop(entry);
        store(upload(img, side), side, P, layer);
        entry.pool = i; entry.layer = layer; P.held.add(entry);
        return true;
      }
      return false;
    },
    drop(e) { if (e.pool === undefined || e.pool < 0) return; const P = pools[e.pool]; if (P.held.delete(e)) P.free.push(e.layer); e.pool = -1; e.onDrop?.(); },
    // numbers for the shaders: four floats a cell, only the rows that changed sent
    table(w, h) {
      const tex = own(gl.createTexture()), data = new Float32Array(w * h * 4);
      gl.bindTexture(gl.TEXTURE_2D, tex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, w, h);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      const T = {three: wrap(tex, THREE.DataTexture), w, h, data, lo: h, hi: -1, set(i, a, b, c, d) { data[i * 4] = a; data[i * 4 + 1] = b; data[i * 4 + 2] = c; data[i * 4 + 3] = d; const r = i / w | 0; if (r < T.lo) T.lo = r; if (r > T.hi) T.hi = r; },
        flush() { if (T.hi < T.lo) return; clean(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, T.lo, w, T.hi - T.lo + 1, gl.RGBA, gl.FLOAT, data.subarray(T.lo * w * 4, (T.hi + 1) * w * 4)); T.lo = h; T.hi = -1; }};
      tables.push(T); touched = true;
      return T;
    },
    settle() { for (const t of tables) t.flush(); if (touched) { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindVertexArray(null); renderer.resetState(); touched = false; } },
    dispose() { for (const t of made) gl.deleteTexture(t); for (const p of progs || []) gl.deleteProgram(p.p); gl.deleteFramebuffer(fbo); gl.deleteFramebuffer(fbo2); gl.deleteBuffer(pbo); gl.deleteVertexArray(vao); pools = []; renderer.resetState(); },
  };
  clean(); gl.bindVertexArray(vao);
  build(works());
  api.settle();
  return api;
}
