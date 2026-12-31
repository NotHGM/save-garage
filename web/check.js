// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// Save Garage in the browser: can this browser run it? Before every other script of web/, in old JavaScript, so that a
// browser too old for the rest still says so in plain words instead of staying empty.
(function () {
  'use strict';
  var W = window, ok = false;
  try {
    // WebAssembly with exceptions (a function with try/catch), which the Python in web/worker.js is built with
    ok = !!(W.WebAssembly && W.Worker && W.fetch && W.Promise && W.BigInt64Array && W.structuredClone && W.ReadableStream &&
      W.WebAssembly.validate(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 4, 1, 96, 0, 0, 3, 2, 1, 0, 10, 8, 1, 6, 0, 6, 64, 25, 11, 11])));
  } catch (e) { ok = false; }
  if (ok) return;
  W.SG_WEB_OLD = true;
  function show() {
    var d = document.createElement('div');
    d.className = 'sgweb-cover';
    d.setAttribute('role', 'alert');
    d.setAttribute('style', 'display:block;position:fixed;top:0;left:0;right:0;bottom:0;z-index:99999;background:#0a0a0e;color:#f4f1ea;font:16px/1.5 sans-serif;padding:12vh 24px;text-align:center');
    d.innerHTML = '<p style="font-size:22px;font-weight:bold;margin:0 0 12px"></p><p style="margin:0 auto 20px;max-width:32em"></p><p><a href="/download" style="color:#ff9fc6"></a></p>';
    var p = d.getElementsByTagName('p');
    p[0].appendChild(document.createTextNode('This browser can’t run Save Garage.'));
    p[1].appendChild(document.createTextNode('Update your browser, or use a recent Chrome, Edge, Firefox or Safari. You can also use the Save Garage app on a computer.'));
    p[2].firstChild.appendChild(document.createTextNode('Get the Save Garage app'));
    document.body.appendChild(d);
  }
  if (document.body) show(); else document.addEventListener('DOMContentLoaded', show);
})();
