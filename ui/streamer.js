// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
'use strict';
// Streaming (1.71.0): one button in the top bar for players who show their screen on a stream or in a video. While it is
// on, what belongs to the player is hidden on the page: the names of PS5, Xbox and GarlicSaves accounts, the console's
// name, addresses on the home network, folders that carry the computer user's name, e-mail addresses. The sign-in code,
// the QR codes and the 3D figures (Lucia and Jason can stand there undressed) get a cover that one press lifts.
// It only changes what is seen: requests, saves and copied reports are the same as always. The choice is kept in this
// browser (save-garage-streaming) and is on <html> before the page is drawn, so nothing shows for a moment at the start.
// Like the other scripts the page loads at start it uses no lookbehind and no class static blocks.
(function () {
  var KEY = 'save-garage-streaming';
  var DOTS = '\u2022\u2022\u2022\u2022';
  var root = document.documentElement;
  var memory = false;
  var known = [];                                   // the player's own words (names, addresses), longest first
  var knownRe = null;
  var lifted = {};                                  // covers the player lifted: kind -> true, until streaming is turned off
  var was = typeof WeakMap === 'function' ? new WeakMap() : null;    // text node -> [what it said, what we wrote]
  var obs = null;
  // [kind, selector, what the cover says]
  var COVERS = [
    ['code', '.signin-code', 'Your sign-in code is covered while you stream.'],
    ['qr', '.foot-qr-body, .qr-box', 'This QR code is covered while you stream.'],
    ['figure', '.opv-3d-slot, .b3d-stage, .wdx-view', 'The 3D figure is covered while you stream.']];
  // words that are in the game or on the page anyway: hiding them would blank the page for a player with such a name
  var COMMON = ['jason', 'lucia', 'vicki', 'user', 'player', 'home', 'main', 'save', 'saves', 'game', 'garage', 'ps5', 'xbox', 'playstation'];
  var IP = /\b(?:\d{1,3}\.){3}\d{1,3}\b(?::\d{2,5}\b)?/g;
  var MAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/g;
  var HOME = /((?:[A-Za-z]:)?[\\\/]+(?:Users|home)[\\\/]+)([^\\\/\s"'<>]+)/g;

  function read() {
    try { return window.localStorage.getItem(KEY) === '1'; } catch (e) { return memory; }
  }
  function isOn() { return root.hasAttribute('data-streaming'); }
  function hide(text) {
    var t = String(text).replace(HOME, '$1' + DOTS).replace(MAIL, DOTS).replace(IP, function (m) {
      return /^127\.0\.0\.1/.test(m) ? m : DOTS;                      // this computer itself says nothing about the player
    });
    if (knownRe) {
      knownRe.lastIndex = 0;
      t = t.replace(knownRe, function (m, before) { return before + DOTS; });
    }
    return t;
  }
  function doText(n) {
    var said = n.data, rec = was && was.get(n);
    if (rec && rec[1] === said) return;
    var out = hide(said);
    if (out === said) return;
    if (was) was.set(n, [said, out]);
    n.data = out;
  }
  function doField(el) {
    var secret = hide(el.value) !== el.value;
    if (secret !== el.classList.contains('sm-secret')) el.classList.toggle('sm-secret', secret);
  }
  function addCovers(el) {
    for (var i = 0; i < COVERS.length; i++) {
      var c = COVERS[i];
      if (lifted[c[0]]) continue;
      var list = Array.prototype.slice.call(el.querySelectorAll(c[1]));
      if (el.matches && el.matches(c[1])) list.push(el);
      var up = el.closest && el.closest(c[1]);
      if (up && list.indexOf(up) < 0) list.push(up);
      for (var k = 0; k < list.length; k++) {
        var box = list[k];
        if (!box.firstChild || box.querySelector('.sm-cover')) continue;
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'sm-cover';
        b.setAttribute('data-sm-lift', c[0]);
        b.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-eyeoff"/></svg><span>' + c[2] + '</span><strong>Press to show it</strong>';
        box.classList.add('sm-under');
        box.appendChild(b);
      }
    }
  }
  function walk(el) {
    if (!el) return;
    if (el.nodeType === 3) { if (el.parentNode && !/^(SCRIPT|STYLE|TEXTAREA)$/.test(el.parentNode.nodeName)) doText(el); return; }
    if (el.nodeType !== 1) return;
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null), n;
    while ((n = w.nextNode())) if (!/^(SCRIPT|STYLE|TEXTAREA)$/.test(n.parentNode.nodeName)) doText(n);
    var f = el.querySelectorAll('input:not([type]), input[type="text"], input[type="search"], input[type="url"], textarea');
    for (var i = 0; i < f.length; i++) doField(f[i]);
    addCovers(el);
  }
  function unwalk() {
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null), n, i, list;
    while ((n = w.nextNode())) { var rec = was && was.get(n); if (rec && rec[1] === n.data) n.data = rec[0]; }
    was = typeof WeakMap === 'function' ? new WeakMap() : null;
    list = document.querySelectorAll('.sm-cover');
    for (i = 0; i < list.length; i++) list[i].parentNode.removeChild(list[i]);
    list = document.querySelectorAll('.sm-under, .sm-secret');
    for (i = 0; i < list.length; i++) list[i].classList.remove('sm-under', 'sm-secret');
  }
  function pill() {
    var p = document.getElementById('streaming-pill');
    if (!p) return;
    p.setAttribute('aria-pressed', String(isOn()));
  }
  function start() {
    pill();
    if (!isOn() || !document.body) return;
    if (!obs) obs = new MutationObserver(function (list) {
      if (!isOn()) return;
      for (var i = 0; i < list.length; i++) {
        var m = list[i];
        if (m.type === 'characterData') walk(m.target);
        else for (var k = 0; k < m.addedNodes.length; k++) if (m.addedNodes[k].isConnected) walk(m.addedNodes[k]);
      }
    });
    obs.disconnect();
    walk(document.body);
    obs.observe(document.body, {subtree: true, childList: true, characterData: true});
  }
  function set(on) {
    memory = !!on;
    try { if (on) window.localStorage.setItem(KEY, '1'); else window.localStorage.removeItem(KEY); } catch (e) { /* private window: for this page only */ }
    lifted = {};
    if (on) { root.setAttribute('data-streaming', ''); start(); return; }
    if (obs) obs.disconnect();
    root.removeAttribute('data-streaming');
    unwalk();
    pill();
  }
  // the player's own words, from the page's state: names of accounts and consoles, addresses. Whole words only.
  function know(words) {
    var list = [], seen = {}, i, w;
    for (i = 0; i < words.length; i++) {
      w = String(words[i] == null ? '' : words[i]).trim();
      if (w.length < 3 || COMMON.indexOf(w.toLowerCase()) >= 0 || seen[w]) continue;
      seen[w] = true;
      list.push(w);
    }
    list.sort(function (a, b) { return b.length - a.length || (a < b ? -1 : 1); });
    if (list.join('\n') === known.join('\n')) return;
    known = list;
    knownRe = list.length ? new RegExp('(^|[^A-Za-z0-9_])(?:' + list.map(function (x) { return x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')(?![A-Za-z0-9_])', 'g') : null;
    if (isOn() && document.body) walk(document.body);
  }

  if (read()) root.setAttribute('data-streaming', '');           // now, before the page is drawn
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target : null;
    if (!t) return;
    if (t.closest('#streaming-pill')) { set(!isOn()); return; }
    var b = t.closest('[data-sm-lift]');
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    var kind = b.getAttribute('data-sm-lift');
    lifted[kind] = true;
    var all = document.querySelectorAll('[data-sm-lift="' + kind + '"]');
    for (var i = 0; i < all.length; i++) { all[i].parentNode.classList.remove('sm-under'); all[i].parentNode.removeChild(all[i]); }
  }, true);
  document.addEventListener('input', function (e) { if (isOn() && e.target && /^(INPUT|TEXTAREA)$/.test(e.target.nodeName)) doField(e.target); }, true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();

  window.SGStreaming = {isOn: isOn, set: set, know: know, hide: hide};
})();
