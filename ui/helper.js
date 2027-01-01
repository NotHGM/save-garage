// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
// The helper (1.71.0): a chat window for a player who is stuck or doesn't know where something is. A question goes to this
// app's own engine (POST /api/helper, engine/helper.py), which asks savegarage.dev. The answer is text, places of the app
// (a button goes there, as Find a feature does) and prepared changes.
//
// The helper can't change a save. An answer may only name one of ACTIONS below; the page shows it as a card, the player
// presses the button on it, and it then presses the page's own button for that, so the change is the same draft as one
// made by hand: seen in the bar, taken back with Undo, written only by Save edits.
//
// ui/app.js loads this file when the chat is opened the first time; tools/gen_helper_catalog.py writes the same places and
// actions to ui/helper-catalog.json, which the service on savegarage.dev knows.

export const slug = s => String(s).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f’']/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 70);

// Every place the helper can point to: Find a feature's list (findIndex), each with an id that stays the same as long as
// its English title does. [{id, e}]
export function places(index) {
  const seen = new Map();
  return index.filter(e => !e.go.lang && !e.go.helper).map(e => {
    let id = e.help ? 'help-' + e.go.help[1] : (e.fix ? 'fix-' : '') + slug(e.t);
    const n = (seen.get(id) || 0) + 1;
    seen.set(id, n);
    if (n > 1) id += '-' + n;
    return {id, e};
  });
}

const WHO = {type: 'enum', values: ['both', 'lucia', 'jason']};
const PERSON = {type: 'enum', values: ['lucia', 'jason']};
const MANY = 'Many trophies at once are the biggest ban risk. If that worries you, pick a few things on the page instead.';
const fill = (what, more = '') => `[data-act="world-fill"][data-what="${what}"]${more}:not(.qk-undo)`;
// What the helper can do: the page's own button for it. title and does are shown on the card and read by the model; go is the place
// (findGo), press the button there, set a field to fill in instead, warn a line of caution on the card
export const ACTIONS = [
  {id: 'bank_set', title: 'Set the money in the bank', does: 'Sets the bank account Lucia and Jason share. The game allows up to $2,000,000.', risk: 'safe',
    args: {amount: {type: 'int', min: 0, max: 2000000}}, go: () => ({tab: 'money'}), set: a => ['.mg3-main input[type="number"]', a.amount]},
  {id: 'cash_set', title: 'Set the cash', does: 'Sets the cash Lucia or Jason carries. The game allows up to $20,000 for each of them.', risk: 'safe',
    args: {who: PERSON, amount: {type: 'int', min: 0, max: 20000}}, go: () => ({tab: 'money'}), set: a => [`.cashfield input[type="number"][data-inv="${a.who === 'jason' ? 1 : 0}"]`, a.amount]},
  {id: 'savings_set', title: 'Set the Family Savings', does: 'Sets the Family Savings, the money the two put aside together. It is not the bank account.', risk: 'safe',
    args: {amount: {type: 'int', min: 0, max: 2000000}}, go: () => ({tab: 'money'}), set: a => ['.mg3-savings input[type="number"]', a.amount]},
  {id: 'ammo_fill_all', title: 'Fill all ammo', does: 'Fills every type of ammo Lucia and Jason have to its full load.', risk: 'safe', go: () => ({tab: 'ammo'}), press: () => '[data-act="mg3-ammo-all"]'},
  {id: 'ammo_add_missing', title: 'Add missing ammo', does: 'Adds ammo for guns that have none, also when buying ammo in the shop doesn’t help.', risk: 'safe', go: () => ({tab: 'ammo', find: 'Missing ammo'}), press: () => '[data-act="mammo-all"]'},
  {id: 'consumables_max', title: 'Fill all consumables', does: 'Fills the snacks, drinks and other things they carry to the most they can hold.', risk: 'safe', go: () => ({tab: 'consumables'}), press: () => '[data-act="cons-all"]'},
  {id: 'max_character', title: 'Max the skills', does: 'Puts strength, cardio, focus and the other bars at the top.', risk: 'safe',
    args: {who: WHO}, go: () => ({tab: 'world'}), press: a => fill('everything', `[data-who="${a.who}"]`)},
  {id: 'relationship_max', title: 'Max the relationship', does: 'Puts the relationship of Lucia and Jason at the top level.', risk: 'safe', go: () => ({tab: 'world'}), press: () => '[data-act="rel-max"]'},
  {id: 'clothes_unlock_all', title: 'Unlock all clothing for both', does: 'Adds every garment of the shops to both wardrobes.', risk: 'safe', go: () => ({tab: 'wardrobe', wd: 'clothing'}), press: () => '[data-act="wd-clothing"]'},
  {id: 'complete_everything', title: 'Tick everything on the 100% checklist', does: 'Ticks everything on the 100% checklist that Save Garage can set there.', risk: 'safe', warn: MANY, go: () => ({tab: 'completion'}), press: () => '[data-act="pick-all"]'},
  {id: 'map_uncover', title: 'Uncover the whole map', does: 'Takes the fog off the map.', risk: 'safe', go: () => ({tab: 'world'}), press: () => fill('fog')},
  {id: 'radio_unlock', title: 'Unlock the radio’s music', does: 'Unlocks the music tracks of the radio stations that are still locked.', risk: 'safe', go: () => ({tab: 'world'}), press: () => fill('radio', '[data-mode="music"]')},
  {id: 'garage_upgrades_all', title: 'Upgrade all parked cars', does: 'Adds every upgrade each parked car can have, such as Turbo and Nitrous.', risk: 'safe', go: () => ({tab: 'garage', ga: 'mine'}), press: () => '[data-act="ga-up-all"]'},
  {id: 'garage_trackers_off', title: 'Remove every tracker', does: 'Takes the police tracker out of every stolen car in the garages.', risk: 'safe', go: () => ({tab: 'garage', ga: 'mine'}), press: () => '[data-act="ga-untrack-all"]'},
  {id: 'garage_care', title: 'Repair, wash and refuel all cars', does: 'Repairs, washes and refuels every car that stands out in the city. Parked cars keep no damage in the save.', risk: 'safe', go: () => ({tab: 'garage', ga: 'mine'}), press: () => '[data-act="ga-care"][data-do="all"]'},
  {id: 'trophies_all', title: 'Set the numbers for the trophies', does: 'Sets the numbers the trophies count, as far as that works. The PS5 gives the trophy later, in the game.', risk: 'safe', warn: MANY, go: () => ({tab: 'trophies'}), press: () => '[data-act="trophy-set-all"]'},
  {id: 'car_find', title: 'Look for a car to add', does: 'Opens Add a car with a search. You pick the car and the garage space there.', risk: 'safe', open: true,
    args: {query: {type: 'text', max: 40}}, go: a => ({tab: 'garage', ga: 'add', paste: {ga: a.query}})},
  {id: 'gun_find', title: 'Look for a gun to add', does: 'Opens Guns and ammo with a search. You pick the gun for Lucia or Jason there. If the guns are hidden, turn on the switch above the search.', risk: 'experimental', open: true,
    args: {query: {type: 'text', max: 40}}, go: () => ({tab: 'ammo', find: 'Add guns'}), before: (a, S) => { S.gunQ = a.query; }},
  {id: 'npc_find', title: 'Look for a character to play as', does: 'Opens NPC swap with a search for Lucia or Jason. You pick the look there.', risk: 'experimental', open: true,
    args: {who: PERSON, query: {type: 'text', max: 40}}, go: () => ({tab: 'npcswap'}), before: (a, S) => { S.wd.who = a.who; S.wd.nsQ = a.query; }},
  {id: 'save_edits', title: 'Save edits', does: 'Writes your changes into the save on this computer. The original is kept.', risk: 'safe', now: true, press: () => '#pending [data-act="save"]'},
];

// the arguments of an answer's action, or null when one is missing or out of its range: then the card isn't shown
export function argsOf(act, given = {}) {
  const out = {};
  for (const [k, t] of Object.entries(act.args || {})) {
    let v = given?.[k];
    if (t.type === 'int') { v = typeof v === 'string' && /^\d{1,9}$/.test(v) ? Number(v) : v; if (!Number.isInteger(v) || v < t.min || v > t.max) return null; }
    else if (t.type === 'enum') { v = String(v ?? '').toLowerCase(); if (!t.values.includes(v)) return null; }
    else { v = String(v ?? '').replace(/\s+/g, ' ').trim(); if (!v || v.length > t.max) return null; }
    out[k] = v;
  }
  return out;
}

export const catalog = (index, version) => ({version, places: places(index).map(({id, e}) => ({id, title: e.t, where: e.w, words: e.k || '', ...(e.line ? {line: e.line} : {})})),
  actions: ACTIONS.map(({id, title, does, args = {}, risk}) => ({id, title, does, args, risk, needs: 'save'}))});

// the model's text as HTML: escaped first, then paragraphs, lists, **bold** and links to savegarage.dev and GarlicSaves
export function format(text, esc) {
  const line = s => esc(s).replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>').replace(/`([^`\n]+)`/g, '$1')
    .replace(/https:\/\/(?:savegarage\.dev|garlicsaves\.com)(?:\/[\w\-./#?=%]*[\w\-/#=%])?/g, u => `<a href="${u}" target="_blank" rel="noopener noreferrer">${u.slice(8)}</a>`);
  const out = [];
  let list = null;
  const close = () => { if (list) out.push(`<${list.tag}>${list.items.map(x => `<li>${x}</li>`).join('')}</${list.tag}>`); list = null; };
  for (const raw of String(text).split('\n')) {
    const t = raw.trim(), num = /^\d{1,2}[.)]\s+(.*)/.exec(t), dot = /^[-*•]\s+(.*)/.exec(t);
    if (num || dot) {
      const tag = num ? 'ol' : 'ul';
      if (list && list.tag !== tag) close();
      (list ||= {tag, items: []}).items.push(line((num || dot)[1]));
    } else {
      if (!t) { continue; }                     // a blank line between two list items doesn't end the list
      close();
      out.push(`<p>${line(t.replace(/^#{1,4}\s+/, ''))}</p>`);
    }
  }
  close();
  return out.join('');
}

// why there is no answer (engine/helper.py STATES)
export const WHY = {
  no_token: 'The helper is only in the official Save Garage from savegarage.dev.',
  refused: 'The helper didn’t accept this version of Save Garage. Update Save Garage, then try again.',
  clock: 'This computer’s clock is wrong, so the helper refused the question. Set the date and time, then try again.',
  limit: 'That was the last question for now. The helper has a limit per person, so it stays free for everyone. Try again later.',
  busy: 'The helper is busy. Wait a few seconds, then ask again.',
  off: 'The helper is having a break. Try again later.',
  network: 'The helper can’t be reached. Check this computer’s internet connection, then ask again.',
  unavailable: 'The helper couldn’t answer this one. Try asking it in other words.'};
const START = ['How do I send my save back?', 'My edits don’t show in the game', 'How do I add a car?', 'Give me all clothes'];
const OK_KEY = 'save-garage-helper-ok';
export const PILL_KEY = 'save-garage-helper-pill';   // 'off': no button on the page; Help and Find a feature still open the chat
const kept = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { return null; } };
const wait = ms => new Promise(r => setTimeout(r, ms));

export function createHelper(app) {
  const {S, esc, ic, T} = app, nf = new Intl.NumberFormat('en-US');
  const chat = [];                              // {role: 'user'|'helper', text, places, acts, suggest, state}
  let ok = kept(OK_KEY) === '1', thinking = false, left = null, panel = null, seq = 0;

  const el = document.createElement('section');
  el.className = 'hlp'; el.id = 'helper'; el.hidden = true;
  el.setAttribute('role', 'dialog'); el.setAttribute('aria-labelledby', 'hlp-h');
  el.innerHTML = `<header class="hlp-head"><span class="hlp-mark" aria-hidden="true">${ic('sparkles')}</span><h2 id="hlp-h">Save Garage helper</h2>
      <button type="button" class="hlp-ib hlp-new" data-hlp="new" aria-label="Start a new chat" title="Start a new chat" hidden>${ic('refresh')}</button>
      <button type="button" class="hlp-ib hlp-x" data-hlp="close" aria-label="Close" title="Close">${ic('x')}</button></header>
    <div class="hlp-log" id="hlp-log" role="log" aria-live="polite" aria-label="Chat" tabindex="0"></div>
    <form class="hlp-form" data-hlp-form><label class="vh" for="hlp-q">Your question</label>
      <textarea id="hlp-q" rows="1" maxlength="600" placeholder="What do you need help with?" autocomplete="off"></textarea>
      <button type="submit" class="btn primary hlp-send" aria-label="Send the question" title="Send the question">${ic('send', 1)}</button></form>
    <p class="hlp-foot"><span>The helper is an AI and can be wrong. It changes nothing by itself.</span> <button type="button" class="link" data-hlp="pill"></button></p>`;
  document.body.append(el);
  const log = el.querySelector('.hlp-log'), form = el.querySelector('form'), q = el.querySelector('textarea');

  const slot = () => app.slotOf(S.slot);
  const canEdit = () => !!slot() && app.available('edit', S.state || {});
  const chips = list => list.length ? `<div class="hlp-chips">${list.map(x => `<button type="button" class="hlp-chip" data-hlp="ask" ${x.own ? 'data-no-i18n ' : ''}data-q="${esc(x.q)}">${esc(x.q)}</button>`).join('')}</div>` : '';
  const placeRow = (list, m) => list.length ? `<div class="hlp-places">${list.map((e, i) => `<button type="button" class="hlp-place" data-hlp="place" data-m="${m}" data-i="${i}">
      <span class="hlp-place-t">${esc(e.t)}</span>${e.w.length ? `<span class="hlp-place-w">${e.w.map(x => `<span>${esc(x)}</span>`).join('<span aria-hidden="true"> › </span>')}</span>` : ''}${ic('arrow-right', 1)}</button>`).join('')}</div>` : '';
  const ARG = {lucia: 'Lucia', jason: 'Jason', both: 'Lucia and Jason'};
  const argLine = (a, args) => Object.entries(args).map(([k, v]) => a.args[k].type === 'text' ? `<span class="hlp-arg" data-no-i18n>“${esc(v)}”</span>`
    : a.args[k].type === 'int' ? `<span class="hlp-arg num" data-no-i18n>$${nf.format(v)}</span>` : `<span class="hlp-arg">${ARG[v] || esc(v)}</span>`).join(' ');
  function actCard({a, args, st = '', undo}, m, i) {
    const b = (act, label, cls = '') => `<button type="button" class="btn small ${cls}" data-hlp="${act}" data-m="${m}" data-i="${i}">${label}</button>`;
    const foot = st === 'busy' ? `<p class="hlp-act-st" role="status">${ic('spinner')}<span>One moment…</span></p>`
      : st === 'done' ? `<p class="hlp-act-st ok" role="status">${ic('check')}<span>Added to your changes. Nothing is in the save until you press Save edits.</span></p><div class="row">${b('save', 'Save edits', 'primary')}${undo ? b('undo', 'Undo', 'quiet') : ''}</div>`
      : st === 'undone' ? `<p class="hlp-act-st" role="status">Taken back.</p><div class="row">${b('do', 'Do it again')}</div>`
      : st === 'saving' ? `<p class="hlp-act-st" role="status">Save Garage is saving your edits. The bar at the bottom says when it is done.</p>`
      : st === 'nothing' ? `<p class="hlp-act-st" role="status">There is nothing left to do here. It is done already, or it is waiting in your changes.</p>`
      : st === 'missing' ? `<p class="hlp-act-st" role="status">I couldn’t find the button for it. I opened the right page, so you can look there.</p>`
      : st === 'opened' ? `<p class="hlp-act-st ok" role="status">${ic('check')}<span>It is open on the page. Pick what you want there.</span></p>`
      : !canEdit() ? `<p class="hlp-act-st">Open a save first. Then I can do this for you.</p>${b('do', 'Try again')}`
      : `<div class="row">${b('do', a.open ? 'Open it' : 'Do it for me', 'primary')}</div>`;
    return `<div class="hlp-act"><h3>${esc(a.title)}</h3>${Object.keys(args).length ? `<p class="hlp-args">${argLine(a, args)}</p>` : ''}<p class="hlp-does">${esc(a.does)}</p>${a.risk === 'experimental' ? `<p class="hlp-risk">${ic('flask')}<span>Experimental</span></p>` : ''}${a.warn && !['done', 'undone', 'nothing'].includes(st) ? `<p class="hlp-risk"><svg class="icon" aria-hidden="true"><use href="#i-sign-caution"/></svg><span>${esc(a.warn)}</span></p>` : ''}${foot}</div>`;
  }
  function bubble(m, i) {
    if (m.role === 'user') return `<div class="hlp-msg user"><span class="vh">You:</span><p data-no-i18n>${esc(m.text)}</p></div>`;
    const last = i === chat.length - 1 && !thinking;
    return `<div class="hlp-msg helper"><span class="vh">Helper:</span>${m.own ? `<p>${esc(m.own)}</p>` : `<div class="hlp-text" data-no-i18n dir="auto">${format(m.text, esc)}</div>`}
      ${m.acts?.length ? m.acts.map((a, n) => actCard(a, i, n)).join('') : ''}${placeRow(m.places || [], i)}${last && m.suggest?.length ? chips(m.suggest.map(x => ({q: x, own: true}))) : ''}</div>`;
  }
  const hello = () => `<div class="hlp-msg helper"><p>Hi! Tell me what you want to do, or what went wrong. I know my way around Save Garage, and I can do some things for you.</p></div>`;
  const consent = () => `<div class="hlp-consent"><h3>Before you start</h3>
      <p>The helper is an AI. It has learned from Save Garage’s own help, error list, guides and changelogs.</p>
      <p>Your question goes to savegarage.dev, and from there to Anthropic, the company whose AI writes the answer. The page you are on, the name of the save slot and the code of an error go with it, so the answer fits.</p>
      <p>Your save, your account and your passwords are never sent. Don’t type them into the chat.</p>
      <div class="row"><button type="button" class="btn primary" data-hlp="ok">OK, start</button><a class="btn quiet" href="https://savegarage.dev/helper" target="_blank" rel="noopener noreferrer">About the helper</a><a class="btn quiet" href="https://savegarage.dev/privacy" target="_blank" rel="noopener noreferrer">Privacy</a></div></div>`;
  function draw() {
    const end = log.scrollTop + log.clientHeight >= log.scrollHeight - 40;
    log.innerHTML = !ok ? consent() : hello() + (chat.length ? '' : chips(START.map(x => ({q: x}))))
      + chat.map(bubble).join('') + (thinking ? `<div class="hlp-msg helper hlp-wait"><p>${ic('spinner')}<span>Looking it up…</span></p></div>` : '')
      + (left != null && left <= 5 && !thinking && chat.length ? `<p class="hlp-left">${esc(left === 1 ? '1 question left for today' : `${left} questions left for today`)}</p>` : '');
    form.hidden = !ok;
    el.querySelector('[data-hlp="pill"]').textContent = kept(PILL_KEY) === 'off' ? 'Show the button on the page' : 'Hide the button on the page';
    q.disabled = false; form.querySelector('.hlp-send').disabled = thinking;
    el.querySelector('.hlp-new').hidden = !chat.length;
    if (end || thinking) toEnd();
  }
  const toEnd = () => { const msgs = log.querySelectorAll('.hlp-msg'), l = msgs[msgs.length - 1]; if (l) log.scrollTop = l.offsetTop - log.offsetTop - 12; };   // a long answer is read from its start

  // what goes with a question: where the player is and what stands on the page, never what is in the save
  function context() {
    const s = slot(), view = app.view(), sub = S.tab === 'garage' ? S.ga?.sub : S.tab === 'wardrobe' ? S.wd?.sub : '';
    let unsaved = 0;
    try { unsaved = s ? app.editCount(app.draftOf(s.file), s.file) : 0; } catch { /* a draft that is being read */ }
    return {lang: document.documentElement.lang || 'en', page: [view, view === 'edit' ? S.tab : '', view === 'edit' ? sub : ''].filter(Boolean).join('/').toLowerCase().replace(/[^a-z0-9/_-]/g, ''), platform: app.platform(),
      facts: {saveOpen: canEdit(), experimental: app.expOn(), slot: s ? String(s.name || s.file || '') : '', unsaved, error: document.querySelector('#main .pb-card, .toast.show .pb-card')?.dataset.pb || ''}};
  }
  async function ask(text) {
    text = String(text || '').trim().slice(0, 600);
    if (!text || thinking || !ok) return;
    chat.push({role: 'user', text});
    q.value = ''; grow();
    const code = app.findCodeResults(text);
    if (code.length && code[0].code !== 'hash') {        // a share code stays on this computer: the page knows where it goes
      chat.push({role: 'helper', text: '', own: 'That is a share code. This is the place for it:', places: code, local: true});
      draw(); return;
    }
    thinking = true; draw();
    const n = ++seq;
    let r;
    try {
      r = await app.api('/api/helper', {...context(), messages: chat.filter(m => !m.local && !m.state).slice(-9).map(m => ({role: m.role, text: m.text}))});
    } catch { r = {state: 'unavailable'}; }
    if (n !== seq) return;                       // a new chat was started meanwhile
    thinking = false;
    if (r.state || !r.answer) {
      const found = app.findResults(text).slice(0, 4);
      chat.push({role: 'helper', text: '', own: WHY[r.state] || WHY.unavailable, state: r.state || 'unavailable', places: found});
      if (r.state === 'limit') left = 0;
    } else {
      const all = new Map(places(app.findIndex()).map(p => [p.id, p.e]));
      const acts = (r.actions || []).map(x => { const a = ACTIONS.find(y => y.id === x.id), args = a && argsOf(a, x.args); return args ? {a, args} : null; }).filter(Boolean).slice(0, 3);
      chat.push({role: 'helper', text: r.answer, places: (r.places || []).map(id => all.get(id)).filter(Boolean).slice(0, 3), acts, suggest: r.suggest || []});
      if (r.left != null) left = r.left;
    }
    draw(); toEnd();
  }

  // the page's own button for an action, pressed once the page has it; the draft before it, for Undo
  async function run(m, i) {
    const x = chat[m]?.acts?.[i], s = slot();
    if (!x || x.st === 'busy') return;
    if (!s || !canEdit()) { app.findGo({tab: 'money'}); draw(); return; }
    const {a, args} = x, file = s.file, now = () => JSON.stringify(S.drafts[file] || null);
    const put = st => { x.st = st; draw(); };
    a.before?.(args, S);
    if (!a.now) app.findGo(a.go(args));
    if (a.open) { if (matchMedia('(max-width: 640px)').matches) close(); put('opened'); return; }
    put('busy');
    const was = now(), sel = a.set ? a.set(args)[0] : a.press(args);
    let b = null, off = 0;
    for (let t = 0; t < 60; t++) {               // up to 12 s: the section may still be reading its part of the save
      if (S.slot !== file) { put(''); return; }
      b = document.querySelector((a.now ? '' : '#main ') + sel);
      if (b && !b.disabled) break;
      if (b && ++off >= 8) break;                // there, and still greyed out: nothing to do
      await wait(200);
    }
    if (!b) { put('missing'); return; }
    if (b.disabled) { put('nothing'); return; }
    if (a.set) {
      const most = Number(b.max);                // what this save takes: a bank early in the story holds less
      if (b.max && args.amount > most) { args.amount = most; draw(); }
      b.focus({preventScroll: true}); b.value = String(a.set(args)[1]); b.dispatchEvent(new Event('input', {bubbles: true})); b.dispatchEvent(new Event('change', {bubbles: true}));
    } else b.click();
    if (a.now) { put('saving'); return; }
    for (let t = 0; t < 15 && now() === was; t++) await wait(200);
    if (now() === was) { put('nothing'); return; }
    x.undo = {file, was}; put('done');
  }
  function undo(m, i) {
    const x = chat[m]?.acts?.[i];
    if (!x?.undo) return;
    const {file, was} = x.undo, d = JSON.parse(was);
    if (d) S.drafts[file] = d; else delete S.drafts[file];
    x.undo = null; x.st = 'undone';
    app.redraw(); draw();
  }

  const grow = () => { q.style.height = 'auto'; q.style.height = Math.min(q.scrollHeight + 2, 140) + 'px'; };
  function open(asked = '') {
    if (asked && !q.value) q.value = asked;       // from Find a feature: what found nothing there
    if (el.hidden) { el.hidden = false; document.documentElement.classList.add('hlp-open'); app.onToggle?.(true); draw(); toEnd(); }
    grow();
    (ok ? q : el.querySelector('[data-hlp="ok"]'))?.focus({preventScroll: true});
  }
  function close() {
    if (el.hidden) return;
    el.hidden = true; document.documentElement.classList.remove('hlp-open'); app.onToggle?.(false);
    document.getElementById('helper-pill')?.focus({preventScroll: true});
  }
  q.addEventListener('input', grow);
  q.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(q.value); } });
  form.addEventListener('submit', e => {
    if (!e.target.matches?.('[data-hlp-form]')) return;
    e.preventDefault();
    ask(q.value);
  });
  el.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } });
  el.addEventListener('click', e => {
    const b = e.target.closest('[data-hlp]');
    if (!b) return;
    e.stopPropagation();
    const {hlp, m, i} = b.dataset;
    if (hlp === 'close') close();
    else if (hlp === 'ok') { ok = true; kept(OK_KEY, '1'); draw(); q.focus({preventScroll: true}); }
    else if (hlp === 'pill') { kept(PILL_KEY, kept(PILL_KEY) === 'off' ? null : 'off'); app.pill(); draw(); }
    else if (hlp === 'new') { seq++; thinking = false; chat.length = 0; draw(); q.focus({preventScroll: true}); }
    else if (hlp === 'ask') ask(b.textContent);   // a starter question in the page's language
    else if (hlp === 'place') { const p = chat[m]?.places?.[i]; if (p) { if (matchMedia('(max-width: 640px)').matches) close(); app.findGo(p.go); } }
    else if (hlp === 'do') run(+m, +i);
    else if (hlp === 'undo') undo(+m, +i);
    else if (hlp === 'save') { const s = document.querySelector('#pending [data-act="save"]:not([disabled])'); if (s) { s.click(); chat[m].acts[i].st = 'saving'; draw(); } }
  });
  return {open, close, ask, toggle: () => el.hidden ? open() : close(), get shown() { return !el.hidden; }, chat};
}
