// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
'use strict';
// Save Garage: redesigned UI for the local save editor service (same /api as the original UI, plus /api/slot and /api/stats).
(() => {
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const T = s => window.SGI18N?.tr(s) ?? s;          // text shown outside the page (dialogs) in the chosen language
  const nf = new Intl.NumberFormat('en-US');
  const nf2 = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
  const main = $('#main'), routeEl = $('#route'), statusEl = $('#status'), pendingEl = $('#pending'), toastEl = $('#toast'), modalEl = $('#story-modal');
  // an icon from the sprite in index.html (Lucide, plus the gun, ammo and road signs drawn for Save Garage); flip: mirrored right to left
  const ic = (id, flip) => `<svg class="icon${flip ? ' icon--flip' : ''}" aria-hidden="true"><use href="#i-${id}"/></svg>`;
  // the design system's motion switch: 0 under reduced motion (tokens.css)
  const motionOK = () => getComputedStyle(document.documentElement).getPropertyValue('--sg-motion').trim() !== '0';
  // a neon tube lighting up: the glow layer stutters once (sg-ignite), on a state change only
  const ignite = el => { if (!el || !motionOK()) return; el.classList.remove('is-igniting'); void el.getBoundingClientRect(); el.classList.add('is-igniting');
    el.addEventListener('animationend', () => el.classList.remove('is-igniting'), {once: true}); };

  const STEPS = [['connect', 'Connect'], ['signin', 'Sign in'], ['pair', 'Pair'], ['download', 'Download'], ['edit', 'Edit'], ['send', 'Send back']];
  // the masthead's art goes from day to night through the steps: [file, crop, a daytime shot dimmed behind the night UI]
  const MAST_ART = {connect: ['place-leonida-keys-1600.webp', '50% 60%', 1], signin: ['place-mount-kalaga-1600.webp', '50% 50%', 1],
    pair: ['texture-sunset-palms-1600.webp', '50% 50%'], download: ['extra-vice-city-sign-1600.webp', '40% 70%'],
    edit: ['texture-night-city-1600.webp', '50% 62%'], send: ['place-port-gellhorn-1600.webp', '30% 40%']};
  // the Edit step's sections, as round buttons: [tab, name, icon]; Overview shows Lucia, Jason and the bank
  const SECTIONS = [['overview', 'Overview', 'gauge'], ['money', 'Money', 'cash'], ['ammo', 'Ammo', 'ammo'], ['stats', 'Stats', 'stats'],
    ['completion', 'Completion', 'checklist'], ['missions', 'Missions', 'flag'], ['world', 'World', 'world'], ['garage', 'Garage', 'car'], ['all', 'All stats', 'search'], ['data', 'Save data', 'data'], ['trophies', 'Trophies', 'trophy']];
  // weapon and vehicle pictures (art/pictures.js, from the art manifests; credited in the Credits view and art/CREDITS.md)
  const ART = window.SG_ART || {weapons: {}, vehicles: {}, credits: {weapons: [], vehicles: []}};
  const WEAPON_BY_NAME = Object.fromEntries(Object.values(ART.weapons).map(w => [w[0].toLowerCase(), w]));
  // a weapon's picture, by its weaponspec or else by the name the page shows; without one, the gun icon
  const weaponPic = (spec, label) => {
    const w = ART.weapons[spec] || WEAPON_BY_NAME[String(label || '').toLowerCase()];
    return w ? `<img src="art/weapons/${esc(w[1])}" width="${w[2]}" height="${w[3]}" alt="" loading="lazy" decoding="async">`
      : /^weaponspec_(pistol|revolver|smg|shotgun|autorifle|tacrifle|sniper|heavy)_/.test(spec || '') || !spec ? ic('gun') : '';
  };
  const OWNER = {0: 'Total', 1: 'Lucia', 2: 'Jason'};
  const MONEY_GROUP = '$0x97232209';
  const PS5_TRANSFER = 'Settings, then System, then System Software, then Data Transfer';
  const PS5_DELETE = 'Settings, then Saved Data and Game/App Settings, then Saved Data (PS5), then Upload or Delete from Console Storage, then Delete';
  // turning IPv6 on for the network adapter, by the computer's system (sys.platform): the send-back's IPv6 hint and Help
  const IPV6_HOW = {
    win32: 'Press Win + R, open ncpa.cpl, open the adapter properties and check Internet Protocol Version 6 (TCP/IPv6).',
    darwin: 'Open System Settings → Network → your connection → Details → TCP/IP. Set Configure IPv6 to Automatically or Link-local only.',
    linux: 'Open the settings for this network connection and enable automatic or link-local IPv6.'};
  const CATS = [
    ['progress', 'Progress', 'Percentages and counters from the stats screen.'],
    ['skills', 'Skills', 'Overpowers and buffs for health, stamina and focus, plus workouts and meditations. The total updates itself to Lucia plus Jason.'],
    ['time', 'Time and distance', 'Time played and how you got around. Times are in hours.'],
    ['earnings', 'Money earned', 'Records of money you earned. Changing these does not add money. Use the Money tab for that.'],
    ['wanted', 'Wanted levels', 'How often and how long the police were after you. Times are in hours.'],
    ['records', 'Records', 'Combat, vehicle and other counters.'],
    ['trophies', 'Trophy counters', 'Counters behind some of the trophies. A PS5 keeps edited values, even above the game\u2019s own totals. Raising one may make the game award the trophy the next time the counter goes up, and trophy sites such as PSNProfiles may flag that. The things a counter counts are not changed, so the numbers can stop matching.'],
    ['gadgets', 'Gadgets', 'Flags for gadgets you picked up.']];
  const TYPE_MAX = {int32: 2147483647, u32: 4294967295, int64: 9007199254740991, int16: 32767, u8: 127, float: 1e12};
  const STAGE = {
    pair_waiting_console: 'Waiting for the PS5', pair_reading: 'Reading the pairing request', paired: 'Paired',
    connecting: 'Connecting to your PS5', key_retry: 'The key service was slow, trying again', need_power: 'Press the PS5 power button', reading_list: 'Reading the save list',
    key_rate_wait: 'GarlicSaves is getting too many requests right now, so it is briefly limiting them.',
    choose_account: 'Choose the PS5 account', downloading: 'Downloading your save', decrypting: 'Decrypting your save', ready: 'Your save is ready to edit',
    patching: 'Applying your edits', encrypting: 'Encrypting the edited save', importing: 'Getting the save ready to send',
    ready_to_upload: 'Edits saved and ready to send', preparing: 'Preparing the transfer',
    resigning: 'Signing the saves for the other account', resign_check: 'Checking the copy for the other account', waiting_console: 'Waiting for Data Transfer on the PS5',
    console_connected: 'PS5 connected. Keep this page open.', transferring: 'Sending your save', uploaded: 'Your save is back on the PS5', starting: 'Starting'};
  // GarlicSaves limits the jobs it takes from each sign-in's key: in a download's key requests (key_rate_limited) or in
  // decrypting and encrypting a save (garlic_rate_limited)
  const RATE_LIMITED = 'GarlicSaves is getting too many requests right now, so it is briefly limiting them. Wait a minute and try again. Nothing is wrong with your PS5 or Save Garage.';
  const ERR = {
    garlic_unreachable: 'The decryption service (garlicsaves.com) can’t be reached. Check your internet connection, then try again.',
    garlic_unavailable: 'GarlicSaves’ decryption server is temporarily down (HTTP 5xx). Nothing is wrong with your PS5 or Save Garage — wait a few minutes and retry decryption.',
    no_pending_download: 'No downloaded save is waiting to be decrypted. Click Download save to transfer from your PS5.',
    not_paired: 'This PS5 isn’t paired yet. Pair it first.',
    power_timeout: 'The power-button wait timed out. Go back to the PS5 home screen and try again.',
    key_timeout: 'GarlicSaves’ key service didn’t answer in time. Its worker consoles are busy, so wait a minute and try again. Nothing is wrong with your PS5 or Save Garage.',
    key_rate_limited: RATE_LIMITED,
    // GarlicSaves turned down the key of this computer's sign-in (HTTP 401, or 403 from its API): the job box offers Sign in again
    key_disabled: 'GarlicSaves refused your sign-in for key requests. It may have been turned off, or it may have expired. Sign in again, then try once more.',
    garlic_rate_limited: RATE_LIMITED,
    garlic_key_disabled: 'GarlicSaves refused your sign-in for decrypting and encrypting saves. It may have been turned off, or it may have expired. Sign in again, then try once more.',
    not_signed_in: 'Sign in to GarlicSaves first. Save Garage needs your sign-in to pair, download, save edits and send saves back.',
    console_timeout: 'The PS5 didn’t answer. Go back to the PS5 home screen, make sure no other tool is using Data Transfer, and try again.',
    console_rejected: 'The PS5 refused the request. Sign in with the account you paired with, or pair again.',
    no_gta_save: 'No GTA VI save was found on the PS5. Save once in the game, then try again.',
    no_story_slot: 'No story save was found. Save once in story mode, then try again.',
    // sending to another account on the PS5: GarlicSaves' resign failed, or the copy didn't check out (nothing was sent)
    resign_failed: 'GarlicSaves couldn’t sign the saves for the other account, so nothing was sent. Try again in a minute.',
    // GarlicSaves kept sending back a damaged copy of every story save in the download (issue #11)
    decrypt_bad: 'None of the saves in this download could be read, even after asking GarlicSaves to decrypt them again. The saves on your PS5 are fine. Wait a few minutes, then download again.',
    pair_failed: 'Pairing failed or timed out. Start pairing again.',
    save_layout_changed: 'The save layout is different from what this editor knows. Download again. If it still fails, the editor needs an update.',
    save_verify_failed: 'A value in the save didn’t match what was expected. Download again and redo the edit.',
    save_stale_item: 'Some values changed since this page loaded them. Reload the page and redo the edit.',
    save_protected_stat: 'That stat is kept in sync by the Money tab and can’t be edited directly.',
    save_bad_value: 'One of the new values isn’t valid for its field.',
    save_out_of_range: 'One of the new values is outside the allowed range.',
    save_bad_time: 'The time of day needs an hour from 0 to 23 and a minute from 0 to 59.',
    save_fog_version: 'This save’s map data has a version Save Garage doesn’t know yet, so the map is left alone.',
    save_fog_entry: 'An entry in this save’s map data doesn’t look the way Save Garage expects, so the map is left alone.',
    save_fog_repeat: 'This save’s map data lists a region twice, so the map is left alone.',
    save_attributes_layout: 'This character’s attributes don’t have the 37 values Save Garage expects, so they are left alone.',
    save_relationship_locked: 'The game has locked the relationship at this point in the story, so it can’t be changed.',
    save_relationship_disabled: 'The game has switched the relationship off at this point in the story, so it can’t be changed.',
    save_no_vest: 'This character wears no armour and has no vest in the wardrobe to put on.',
    save_guns_layout: 'This character’s inventory doesn’t look the way Save Garage expects, so no guns are added.',
    save_inventory_damaged: 'This character’s inventory already breaks a rule the game keeps, such as an item listed twice, so guns are left alone to keep it safe.',
    save_item_limit: 'There isn’t room in the inventory for these guns, because Save Garage always leaves 300 slots free.',
    save_not_offered: 'That gun can’t be added to this character. Reload the page and try again.',
    save_cheats_layout: 'This save’s cheat lists don’t look the way Save Garage expects, so they are left alone.',
    save_levels_layout: 'This save’s strength, cardio and focus records don’t look the way Save Garage expects, so they are left alone.',
    save_growth_layout: 'This save’s capacity bar records don’t look the way Save Garage expects, so they are left alone.',
    save_ledger_not_found: 'This save’s bank transaction ledger wasn’t found, so the bank balance is left alone.',
    save_not_jsav: 'This file isn’t a GTA VI JSAV story save.',
    save_unverified: 'That option needs explicit experimental confirmation before Save Garage will write it.',
    save_unproven_format: 'This part of the save uses an unproven format and was left alone for safety.',
    save_vehicles_unverified: 'Some vehicle compendium categories haven’t been verified yet and were left alone.',
    save_card_items_unknown: 'Collectible card inventory items aren’t written unless skipped.',
    save_watch_items_unknown: 'Luxury watch wardrobe items aren’t written unless skipped.',
    save_copy_failed: 'These edits couldn’t be combined safely for the target save.',
    save_vehicle_layout: 'This save’s vehicle records don’t look the way Save Garage expects, so vehicles are left alone.',
    save_vehicle_limit: 'Your street vehicle pool is full (maximum 40 vehicles). Remove a vehicle in the game before adding more.',
    save_unknown_vehicle: 'That vehicle model isn’t in the built-in stock catalog.',
    save_blocked_stunt: 'Stunt locations can’t be edited through Map discoveries. Use Stunts instead.',
    save_blocked_gang: 'Gang operation locations can’t be edited through Map discoveries.',
    save_story_protected: 'A protected main-story section (ScriptFlow, PersChars, or NonInteractiveEvents 0xf3401149) would have been modified, so the edit was refused to keep story flags safe.',
    save_story_confirm_required: 'Main story mission overrides require explicit confirmation before saving.',
    save_container_size_changed: 'This edit would change the total decrypted JSAV container byte length, so it was refused for safety.',
    save_missions_layout: 'This save’s mission completion records don’t look the way Save Garage expects, so missions are left alone.',
    save_read_only: 'That part of the save is read-only.',
    save_not_editable: 'Only numbers and true/false values can be changed.',
    save_bad_request: 'The edit didn’t match this save. Reload the page and try again.',
    bad_slot: 'That save slot is no longer available. Reload the page and try again.',
    no_slot: 'That save slot wasn’t found in this session.',
    cancelled: 'The task was cancelled.',
    unexpected_save_layout: 'This save file is missing an expected section or file.',
    no_change: 'Nothing changed. Edit a value first.',
    port_in_use: 'Ports 1004 to 1006 are already in use. Close any other save-transfer tool or another copy of Save Garage.',
    upload_failed: 'Sending failed. Check the PS5 and the network, then try again.',
    download_failed: 'The download failed. Go back to the PS5 home screen and try again.',
    // the PS5 asked for IPv6 data, psutil couldn't be loaded and Windows' own adapter list couldn't be read (PR #18)
    adapter_query_failed: 'Windows couldn’t list this computer’s network adapters. Unzip the whole Save Garage download into a new folder and start it from there.',
    tool_failed: 'Save processing failed. Open the details below.',
    internal: 'Something went wrong. Open the details below.',
    busy: 'Another task is running. Wait for it to finish.',
    bad_request: 'That choice is no longer available. Start the download again.',
    no_console: 'No PS5 selected. Connect first.',
    no_session: 'No save downloaded yet.',
    nothing_to_upload: 'There are no saved edits to send.',
    console_not_found: 'No PS5 answered at that address. Check the IP address and that the PS5 is on.',
    no_update: 'There’s no update ready to install.',
    request_failed: 'Save Garage didn’t answer. Check that it is still running.'};
  // why an update was refused or rolled back (state.update.error), after "Update failed:"
  const UPD_WHY = {
    network: 'the download didn’t finish', unsigned: 'the release isn’t signed', bad_signature: 'the release signature isn’t valid',
    bad_version: 'the release files carry the wrong version', no_asset: 'the release has no download for this computer',
    bad_checksum: 'the download doesn’t match its signed checksum', too_large: 'the download is larger than allowed',
    bad_archive: 'the download holds unsafe files', bad_package: 'the download isn’t a Save Garage build for this computer',
    disk: 'the update couldn’t be saved on this computer', install_failed: 'the new version couldn’t be put in place',
    start_failed: 'the new version didn’t start', internal: 'something went wrong'};
  const RELEASES = 'https://github.com/NotHGM/save-garage/releases';
  // why a GarlicSaves sign-in stopped (state.garlic.signin.error; {0} is the HTTP status of GarlicSaves' answer)
  const SIGNIN_ERR = {
    unreachable: ERR.garlic_unreachable, rate_limited: RATE_LIMITED,
    expired: 'The code expired before the sign-in was approved. Start again for a new code.',
    refused: 'GarlicSaves refused the sign-in. If you didn’t mean to turn it down, start again.',
    unavailable: 'GarlicSaves couldn’t handle the sign-in just now (HTTP {0}). Try again in a few minutes.',
    bad_answer: 'GarlicSaves sent an answer Save Garage doesn’t understand (HTTP {0}). Try again later. If it keeps happening, Save Garage may need an update.',
    bad_link: 'GarlicSaves sent a sign-in link that isn’t a web address, so Save Garage won’t open it. Try again later. If it keeps happening, Save Garage may need an update.',
    not_saved: 'Save Garage couldn’t save the sign-in in its data folder. Check that the folder can be written to, then sign in again.',
    internal: 'Something went wrong while signing in. Try again.'};
  const signinError = s => (SIGNIN_ERR[s.error] || SIGNIN_ERR.internal).replace('{0}', Number.isInteger(s.http) ? s.http : '?');
  // the step to come back to after signing in, for a job that needs the sign-in
  const SIGNIN_BACK = {pair: 'pair', download: 'download', 'retry-decrypt': 'download', patch: 'edit', upload: 'send', restore: 'send'};
  // a sign-in link GarlicSaves gave (the server only passes on http and https addresses; checked again here)
  const webLink = v => typeof v === 'string' && /^https?:\/\/[!-~]+$/i.test(v) ? v : null;

  const S = {
    state: null, failures: 0, offline: false, manualView: null, consoles: null, searching: false, mainKey: '',
    slot: null, tab: 'overview', detail: {}, stats: {}, comp: {}, missions: {}, world: {}, veh: {}, vehFind: '', sd: {}, stuntSel: {}, stuntKeys: {}, drafts: {}, sig: '', deleted: false, reviewOpen: false,
    preview: {}, compExp: {}, keep: {},
    find: {q: '', varies: true, named: false, game: false, limit: 150},
    mfind: {q: '', kind: 'all', state: 'all', limit: 150}, storyModal: null,
    lastJob: '', localError: null,
    restarting: null, updAuto: null, signinFor: null, lastSignin: null, copyOpen: false, copyBusy: false, copyTo: {}, sideFrom: null, stall: null};

  // ------------------------------------------------------------ api
  async function api(path, body) {
    const post = body !== undefined;
    const r = await fetch(path, post
      ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body), signal: AbortSignal.timeout(90000)}
      : {cache: 'no-store', signal: AbortSignal.timeout(30000)});
    let data = null;
    try { data = await r.json(); } catch { /* empty body */ }
    if (!r.ok) {
      const e = new Error((data && data.error) || 'request_failed');
      e.code = (data && data.error) || 'request_failed';
      e.detail = data && data.detail;
      throw e;
    }
    return data;
  }

  async function act(path, body, after) {
    S.localError = null;
    try {
      const out = await api(path, body ?? {});
      if (after) after(out);
    } catch (e) {
      S.localError = {code: e.code || 'request_failed', detail: e.detail || ''};
      renderJob();
    }
  }

  // kind: ok, info or error (an error message from ERR when not given)
  function toast(msg, kind) {
    const k = kind || (Object.values(ERR).includes(msg) ? 'error' : 'info');
    toastEl.className = 'toast ' + k + ' show';
    toastEl.innerHTML = `${ic({ok: 'check-circle', error: 'danger'}[k] || 'info')}<span>${esc(msg)}</span>`;
    clearTimeout(toast.t);
    toast.t = setTimeout(() => toastEl.classList.remove('show'), 4200);
  }

  // ------------------------------------------------------------ state
  const slotsSig = st => (st.slots || []).map(s => s.file + ':' + s.revision).join('|') + '|' + st.entryId;
  const slotOf = file => (S.state?.slots || []).find(s => s.file === file);
  const running = () => S.state?.job?.status === 'running';
  const label = s => s.file === 'sdimg_sce_sdmemory' ? 'Autosave' : 'Manual save';
  const missionName = s => String(s.subtitle || s.file).replace(/^\(Autosave\)\s*/, '');
  // a slot left out of the download because it couldn't be read (state.skipped): its title, else its file's number
  const skippedName = s => s.subtitle ? missionName(s) : s.file.replace(/^sdimg_(SAVEDATA)?/, '');
  // the steps: a Save Garage from before 1.30.0 has no GarlicSaves sign-in (no state.garlic), so no Sign in step either
  const stepsOf = st => st?.garlic ? STEPS : STEPS.filter(([id]) => id !== 'signin');
  const stepNo = (id, st) => stepsOf(st).findIndex(([x]) => x === id) + 1;
  // pairing, downloads, saving edits and sending go through GarlicSaves: without a sign-in the page asks for one first
  const mustSignIn = st => !!(st?.garlic && !st.garlic.signedIn);

  // views outside the steps, opened from the masthead, the footer or a Help link; the steps stay as they are under them
  const SIDE = ['credits', 'help'];
  // the screen to show: Credits or Help when one was opened, else the step the flow is at
  const viewFor = st => SIDE.includes(S.manualView) ? S.manualView : flowView(st);
  function flowView(st) {
    const job = st.job || {};
    if (job.status === 'running') return {pair: 'pair', download: 'download', patch: 'edit', restore: 'send', upload: 'send'}[job.kind] || 'edit';
    const ok = id => available(id, st), mv = SIDE.includes(S.manualView) ? S.sideFrom : S.manualView;   // under Credits or Help: the step it was opened from
    if (mv && ok(mv)) return mv;
    if (!st.console) return 'connect';
    if (mustSignIn(st)) return 'signin';
    if (!st.paired) return 'pair';
    if (!st.hasSession) return 'download';
    if (job.kind === 'upload' && job.stage === 'uploaded') return 'send';
    return 'edit';
  }

  function available(id, st) {
    return {connect: true, signin: !!st.garlic, pair: !!st.console, download: !!(st.console && st.paired), edit: !!st.hasSession, send: !!st.hasSession}[id];
  }

  function onState(st) {
    if (S.restarting && (S.restarting.down || st.version !== S.restarting.from) && !st.update?.restarting) {
      const host = S.restarting.host;           // Save Garage is back after Restart now: check the service, pick the PS5 again
      S.restarting = null;
      api('/api/network', {}).catch(() => {});
      if (host && !st.console) api('/api/console', {host}).then(s => { S.manualView = null; onState(s); }).catch(() => {});
    }
    const prevJob = S.lastJob;
    const job = st.job || {};
    const jobKey = job.id + ':' + job.status;
    const sig = slotsSig(st);
    if (sig !== S.sig) {                         // new download: forget per-save data
      S.sig = sig; S.detail = {}; S.stats = {}; S.comp = {}; S.missions = {}; S.world = {}; S.veh = {}; S.sd = {}; S.stuntSel = {}; S.stuntKeys = {}; S.drafts = {}; S.preview = {};
      const slots = sortedSlots(st);
      S.slot = slots.length ? slots[0].file : null;
    }
    S.state = st;
    if (prevJob && prevJob !== jobKey && job.status === 'done') jobDone(job);
    if (prevJob && prevJob !== jobKey && job.status === 'error') S.localError = null;
    S.lastJob = jobKey;
    const signin = st.garlic?.signin?.status;
    if (S.lastSignin && S.lastSignin !== 'done' && signin === 'done') signedIn();
    S.lastSignin = signin || null;
    trackStall(job);
    for (const s of st.slots || []) seedDraft(s);
    renderStatus();
    renderFoot();
    renderRoute();
    renderMain();
    renderSigninLeft();
    renderJob();
    renderPending();
  }

  // a sign-in just went through: say so, then go back to what needed it (or on to the next step)
  function signedIn() {
    passed('Signed in', 'GarlicSaves approved Save Garage on this computer.');
    S.manualView = S.signinFor || null;
    S.signinFor = null; S.localError = null; S.mainKey = '';
  }

  // show the sign-in step; back: the step that needed the sign-in, to return to once signed in; start: begin at once
  function goSignIn(back, start) {
    S.localError = null; S.signinFor = back || S.signinFor || null; S.manualView = 'signin'; S.mainKey = '';
    renderRoute(); renderMain(); renderSigninLeft(); renderJob(); renderPending(); main.focus();
    if (start) {
      act('/api/signin', {}, g => { if (S.state) S.state.garlic = g; S.mainKey = ''; renderStatus(); renderMain(); renderSigninLeft(); });
    }
  }

  function jobDone(job) {
    const s = slotOf(S.slot);
    const msg = {pair: 'PS5 paired. Next: download your save.', download: 'Save downloaded. Pick what to change.',
                 patch: 'Edits saved. Send the save back when you’re done.',
                 restore: 'Originals are back in place. Send them to the PS5 to undo your edits.', upload: 'Save sent to the PS5.'}[job.kind];
    if (job.kind === 'patch') passed('Edits saved', 'Ready to send back to your PS5');
    else if (job.kind === 'upload') passed('Save delivered', 'Load it in GTA VI to check your changes');
    else if (msg) toast(msg);
    if (job.kind === 'pair' || job.kind === 'download') {   // on to the next step; under Help or Credits, once that is closed
      if (SIDE.includes(S.manualView)) S.sideFrom = null; else S.manualView = null;
    }
    if (job.kind === 'upload') S.deleted = false;
  }

  // an upload that sits at "PS5 connected" and doesn't move on: since when, by this page's clock (from the first poll
  // that saw it), so renderStall can show the network checklist after about a minute (issue #31)
  function trackStall(job) {
    if (job.kind !== 'upload' || job.status !== 'running' || job.stage !== 'console_connected') S.stall = null;
    else if (S.stall?.id !== job.id) S.stall = {id: job.id, since: Date.now()};
  }

  async function poll() {
    try {
      const st = await api('/api/state');
      S.failures = 0; S.offline = false;
      onState(st);
    } catch {
      if (S.restarting) {
        S.restarting.down = true;
        if (Date.now() - S.restarting.at > 180000) S.restarting = null;
      }
      if (++S.failures >= 3) { S.offline = true; renderStatus(); }
    } finally {
      setTimeout(poll, 1000);
    }
  }

  // ------------------------------------------------------------ header and route
  function renderFoot() {
    const st = S.state || {};
    $('#version').textContent = st.version ? 'Version ' + st.version : '';
    $('#quit').hidden = !st.canQuit;
    renderUpdate();
  }

  // the update row of the footer: what the updater is doing (state.update, see docs/API.md) and its controls
  function renderUpdate() {
    const box = $('#update'), u = S.state?.update;
    if (!u) { box.hidden = true; return; }       // a Save Garage from before 1.30.0
    const link = typeof u.notes === 'string' && u.notes.startsWith(RELEASES + '/') ? u.notes : RELEASES;
    const pct = u.status === 'downloading' && u.total > 0 && u.progress >= 0 ? Math.min(100, Math.floor(100 * u.progress / u.total)) : null;
    const [dot, text] = S.restarting || u.restarting ? ['wait', 'Restarting Save Garage…']
      : u.status === 'checking' ? ['wait', 'Checking for updates…']
      : u.status === 'downloading' ? ['wait', `Downloading Save Garage ${u.latest}`]
      : u.status === 'ready' ? ['ok', `${u.latest} will install next time you start Save Garage.`]
      : u.status === 'failed' ? ['bad', `Update failed: ${UPD_WHY[u.error] || UPD_WHY.internal}, Save Garage stays on ${u.current}.`]
      : u.status === 'available' ? ['wait', `A new version is out: ${u.latest}.`]
      : u.status === 'check_failed' ? ['bad', 'Couldn’t reach GitHub to check for updates.']
      : u.installed ? ['ok', `Save Garage was updated to ${u.installed}.`]
      : u.status === 'current' ? ['ok', 'Up to date'] : ['', ''];
    const status = text ? `<span class="dot ${dot}"></span><span>${esc(text)}</span>${pct != null ? `<span class="pct" data-no-i18n>${pct}%</span>` : ''}` : '';
    const auto = S.updAuto ?? u.auto, busy = running(), restarting = !!(S.restarting || u.restarting);
    const actions = [
      u.status === 'ready' && !restarting ? `<button class="btn small primary" type="button" data-act="update-restart" ${u.canRestart && !busy ? '' : 'disabled'}${busy ? ` title="${esc(ERR.busy)}"` : ''}>Restart now</button>` : '',
      u.status === 'available' ? `<a class="link" href="${esc(link)}" target="_blank" rel="noopener noreferrer">Download it</a>`
        : `<a class="link" href="${esc(link)}" target="_blank" rel="noopener noreferrer">Release notes</a>`,
      `<button class="link" type="button" data-act="update-check" ${['checking', 'downloading'].includes(u.status) || restarting ? 'disabled' : ''}>Check for updates</button>`,
      `<label class="toggle"><input type="checkbox" role="switch" data-act="update-auto" ${auto ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Update automatically</label>`].join('');
    const sEl = $('#update-status'), aEl = $('#update-actions');
    if (sEl.dataset.html !== status) { sEl.innerHTML = status; sEl.dataset.html = status; }
    if (aEl.dataset.html !== actions) { aEl.innerHTML = actions; aEl.dataset.html = actions; }
    box.hidden = false;
  }

  function passed(big, small) {
    const el = $('#passed');
    el.innerHTML = `<div class="band"><div class="big">${esc(big)}</div><div class="line" aria-hidden="true"></div><div class="small">${esc(small)}</div></div>`;
    el.hidden = false;
    clearTimeout(passed.t);
    passed.t = setTimeout(() => { el.hidden = true; }, 2600);
  }

  function renderStatus() {
    const st = S.state || {};
    const c = st.console;
    const net = st.network;
    const g = st.garlic;
    const sign = !g ? null : !g.signedIn ? ['wait', 'Not signed in to GarlicSaves'] : g.refused ? ['bad', 'GarlicSaves sign-in refused'] : ['ok', 'Signed in to GarlicSaves'];
    const html = [
      S.offline && !S.restarting ? '<span class="pill"><span class="dot bad"></span><b>Editor service not answering</b></span>' : '',
      c ? `<span class="pill"><span class="dot ${st.paired ? 'ok' : 'wait'}"></span><b>${esc(c.name)}</b>${st.paired ? 'paired' : 'not paired'}</span>` : '<span class="pill"><span class="dot"></span>No PS5 selected</span>',
      `<span class="pill"><span class="dot ${net ? (net.ok ? 'ok' : 'bad') : 'wait'}"></span>${net ? (net.ok ? 'Decryption service online' : 'Decryption service offline') : 'Checking the decryption service'}</span>`,
      sign ? `<span class="pill"><span class="dot ${sign[0]}"></span>${sign[1]}</span>` : ''
    ].join('');
    if (statusEl.dataset.html !== html) { statusEl.innerHTML = html; statusEl.dataset.html = html; }   // a live region: only real changes
  }

  // the steps on the masthead's horizon; while Credits or Help is open, the step the flow is at stays current
  function renderRoute() {
    const st = S.state;
    if (!st) return;
    $('#help-pill').setAttribute('aria-current', viewFor(st) === 'help' ? 'page' : 'false');
    const view = flowView(st);
    const steps = stepsOf(st);
    const idx = steps.findIndex(x => x[0] === view);
    const html = steps.map(([id, name], i) => {
      const done = id === 'signin' ? !!(st.garlic?.signedIn && !st.garlic.refused)
        : i < idx || (id === 'pair' && st.paired) || (id === 'connect' && st.console) || (id === 'download' && st.hasSession);
      return `<li><button class="step ${id === view ? 'current' : done ? 'done' : ''}" data-act="go" data-view="${id}" ${available(id, st) && !running() ? '' : 'disabled'} aria-current="${id === view ? 'step' : 'false'}"><span class="n">${i + 1}</span>${name}</button></li>`;
    }).join('');
    const ol = routeEl.querySelector('ol');
    if (ol.dataset.html !== html) {             // only real changes: a step button keeps its focus between polls
      ol.innerHTML = html; ol.dataset.html = html; ol.style.setProperty('--count', steps.length);
      for (const li of ol.children) sunWatch.observe(li);
    }
    placeSun();
    mastArt(view);
  }

  // the sun sits on the horizon under the current step, and the horizon is lit up to it
  function placeSun() {
    const cur = routeEl.querySelector('.step.current'), r = routeEl.getBoundingClientRect();
    if (!cur || !r.width) { routeEl.classList.remove('is-ready'); return; }
    const c = cur.getBoundingClientRect(), rtl = document.documentElement.dir === 'rtl';
    const x = rtl ? r.right - (c.left + c.width / 2) : c.left + c.width / 2 - r.left;
    routeEl.style.setProperty('--sun', x.toFixed(1) + 'px');
    routeEl.style.setProperty('--lit', (x / r.width).toFixed(4));
    if (!routeEl.classList.contains('is-ready')) requestAnimationFrame(() => requestAnimationFrame(() => routeEl.classList.add('is-ready')));
  }
  const sunWatch = new ResizeObserver(() => placeSun());
  sunWatch.observe(routeEl);

  // the step's art in the masthead: the next shot fades in over the last one once it has loaded
  function mastArt(step) {
    const a = MAST_ART[step] || MAST_ART.edit, imgs = $$('.mast-img'), on = imgs.find(i => i.classList.contains('is-on'));
    if (on && on.dataset.step === step) { for (const i of imgs) if (i !== on) i.dataset.step = ''; return; }   // a shot still loading is dropped
    const next = imgs.find(i => i !== on) || imgs[0];
    next.dataset.step = step;
    next.classList.toggle('is-day', !!a[2]);
    next.style.objectPosition = a[1];
    const show = () => { if (next.dataset.step !== step) return; next.classList.add('is-on'); if (on && on !== next) on.classList.remove('is-on'); };
    if (next.getAttribute('src') === 'art/' + a[0]) { show(); return; }
    next.src = 'art/' + a[0];
    (next.decode ? next.decode() : Promise.resolve()).then(show, show);
  }

  // ------------------------------------------------------------ main views
  function renderMain() {
    const st = S.state;
    const view = viewFor(st);
    const job = st.job || {};
    const s = slotOf(S.slot);
    const key = view === 'help' ? 'help' : [view, view === 'credits' ? flowView(st) : '', st.console?.host, st.paired, st.hasSession, S.sig, st.readyToUpload,   // Help never changes, so its open answers stay open
      view === 'edit' ? [S.slot, S.tab, S.detail[S.slot] ? 1 : 0, S.stats[S.slot] ? 1 : 0, S.veh[S.slot] ? 1 : 0, S.missions[S.slot] ? 1 : 0, s?.modified, JSON.stringify(s?.applied || null)].join(',') : '',
      view === 'connect' ? [S.searching, JSON.stringify(S.consoles)].join(',') : '',
      view === 'send' ? [job.kind === 'upload' && job.stage === 'uploaded', (st.slots || []).map(x => x.modified).join(''),
        (st.users || []).map(u => u.id).join(' '), S.sendTo || ''].join(',') : '',
      view === 'download' ? [st.pendingDecrypt?.name || '', running() ? 1 : 0].join(',') : '',
      ['signin', 'pair', 'download'].includes(view) ? signinKey(st) : ''].join('|');
    if (key === S.mainKey) return;
    const codeShown = !!main.querySelector('[data-signin-code]');
    const newView = view !== S.shownView;
    const had = main.contains(document.activeElement) && document.activeElement !== main ? focusKey(document.activeElement) : null;
    S.mainKey = key; S.shownView = view;
    const scroll = window.scrollY;
    main.innerHTML = ({connect: viewConnect, signin: viewSignin, pair: viewPair, download: viewDownload, edit: viewEdit, send: viewSend, credits: viewCredits, help: viewHelp})[view]();
    if (newView && motionOK()) { main.classList.remove('is-entering'); void main.offsetWidth; main.classList.add('is-entering'); }   // a new screen rises in
    if (view === 'edit') { afterEdit(); window.scrollTo(0, scroll); }
    if (S.refocus) { main.querySelector('.round[aria-selected="true"]')?.focus({preventScroll: true}); S.refocus = false; }   // keyboard: stay on the section buttons
    else if (had && !newView) { try { main.querySelector(had)?.focus({preventScroll: true}); } catch { /* not a selector */ } }
    const to = S.scrollTo && document.getElementById(S.scrollTo);   // a character card's Edit: their part of World
    if (to) { S.scrollTo = null; to.scrollIntoView({block: 'start', behavior: motionOK() ? 'smooth' : 'auto'}); }
    if (!codeShown && main.querySelector('[data-signin-code]')) main.querySelector('[data-signin-open]')?.focus();   // the code came: next, open GarlicSaves
  }

  // a selector that finds the same control again after a re-render: its id, or its action and the data it acts on
  function focusKey(el) {
    if (el.id && !/^f[a-z0-9]{7}$/.test(el.id)) return '#' + CSS.escape(el.id);
    const keys = ['act', 'tab', 'view', 'what', 'who', 'file', 'key', 'world', 'edit', 'feature', 'value', 'line', 'group', 'gun', 'id'];
    const attrs = keys.filter(k => el.dataset[k] != null).map(k => `[data-${k.replace(/[A-Z]/g, c => '-' + c.toLowerCase())}="${CSS.escape(el.dataset[k])}"]`);
    return attrs.length ? el.tagName.toLowerCase() + attrs.join('') : null;
  }

  // what the sign-in step (and the callouts on Pair and Download) show; the countdown is renderSigninLeft's
  const signinKey = st => {
    const g = st.garlic || {}, s = g.signin || {};
    return [g.signedIn, g.username, g.stored, g.devKey, g.refused, s.status, s.code, s.link, s.error, s.http, S.signinFor, st.console?.host, st.paired, st.hasSession].join(',');
  };

  const jobBox = kinds => `<div data-job="${kinds}"></div>`;

  // an empty state: an unlit porthole with its icon, one sentence, at most one action
  const empty = (text, icon, action = '') => `<div class="empty"><span class="porthole">${ic(icon)}</span><p>${esc(text)}</p>${action}</div>`;

  function viewConnect() {
    const list = S.consoles, found = !!list?.length;
    return `
      <section class="title-card"><span class="chip">Step 1</span><h1>Find your PS5</h1>
        <p>Turn the PS5 on and leave it on the home screen. It has to be on the same home network as this computer.</p></section>
      <div class="stack">
        <div class="find">
          <button class="btn ${found ? '' : 'primary'}" data-act="discover" ${S.searching ? 'disabled aria-busy="true"' : ''}>${ic(S.searching ? 'spinner' : 'search')}${S.searching ? 'Searching…' : 'Find my PS5'}</button>
          <form data-form="ip"><label class="note" for="ip">Or type its IP address</label>
            <input id="ip" class="ip" inputmode="decimal" autocomplete="off" placeholder="192.168.1.50">
            <button class="btn" type="submit">Use this address</button></form>
        </div>
        ${list ? (list.length ? `<div class="fields">${list.map(c => `
          <div class="field"><div class="name">${esc(c.name)}<span class="help">${esc(c.host)}, system software ${esc(fw(c.firmware))}</span></div>
          <div class="inputs"><button class="btn primary small" data-act="pick" data-host="${esc(c.host)}">${ic('console')}Use this PS5</button></div></div>`).join('')}</div>`
          : empty('No PS5 answered. Check it is on and on the same network, or type its IP address.', 'console')) : ''}
        ${jobBox('connect')}
      </div>
      <section class="caps" aria-labelledby="caps-h"><h2 id="caps-h">What you can change</h2>
        <p class="note">Story mode only. Every edit is made on a copy, checked against the value it replaces, and can be put back.</p>
        <dl>${CAPS.map(([name, what, risk, icon]) => `<div><dt><span class="porthole" aria-hidden="true">${ic(icon)}</span>${name}</dt><dd>${what}</dd><dd class="r">${riskTag(risk)}</dd></div>`).join('')}</dl>
      </section>`;
  }

  const CAPS = [
    ['Money', 'Bank account (up to $2,000,000 in its own boxes), Family Savings, wallet cash and bed stash.', 'tested', 'cash'],
    ['Ammo & Guns', 'Refill or add ammo, edit Zombix and Adrenaline meds, add stock weapons and clone custom guns between Lucia and Jason.', 'tested', 'ammo'],
    ['Stats', 'Fitness, overpowers and buffs, time played, distances, earnings, wanted levels and trophy counters, with the game’s own labels.', 'tested', 'stats'],
    ['Completion', 'Safe Default Post-Story 100% Checklist mode (locks story & NonInteractiveEvents 0xf3401149), line-by-line 100% picks, and 61 story cheats.', 'caution', 'checklist'],
    ['Missions', 'Advanced Mission Flag Repair & Override: searchable hash table from gta6-hash-database with paired blip, gate, and checklist sync.', 'danger', 'flag'],
    ['World', 'Time of day, health, armour and the map (735 regions), plus Lucia’s and Jason’s skills, levels, capacity bars, criminal profile and relationship.', 'caution', 'world'],
    ['Garage', 'Edit vehicle license plates, repair headlights, reset condition or fuel, and add stock vehicles to your street vehicle pool.', 'caution', 'car'],
    ['All stats and Save data', 'Every one of the save’s values, with names or descriptions for almost all of them. For experts.', 'danger', 'data']];

  const fw = f => /^[0-9a-f]{8}$/i.test(f || '') ? `${Number(f.slice(0, 2))}.${f.slice(2, 4)}` : (f || 'unknown');

  // ---- signing in to GarlicSaves (state.garlic): the code to enter on GarlicSaves, the wait, the result
  function viewSignin() {
    const st = S.state, g = st.garlic || {}, s = g.signin || {};
    const chip = `<span class="chip">Step ${stepNo('signin', st)}</span>`;
    const busy = s.status === 'starting' || s.status === 'waiting';
    const err = s.status === 'error' ? `<div class="callout danger" role="alert">${esc(signinError(s))}</div>` : '';
    if (g.signedIn && !busy) {
      return `
      <section class="title-card">${chip}<h1>Signed in to GarlicSaves</h1>
        ${g.username ? `<p>GarlicSaves account: <strong data-no-i18n>${esc(g.username)}</strong></p>` : ''}
        <p>Save Garage needs your sign-in to pair, download, save edits and send saves back.</p></section>
      <div class="stack">
        ${g.refused ? '<div class="callout danger" role="alert">GarlicSaves refused this sign-in. It may have been turned off, or it may have expired. Sign in again to go on.</div>' : ''}
        ${err}
        <div class="row">${g.refused ? `<button class="btn primary" data-act="signin">${ic('sign-in', 1)}Sign in again</button>` : `<button class="btn primary" data-act="signin-done">Continue${ic('arrow-right', 1)}</button>`}
          ${g.stored ? `<button class="btn" data-act="signout" ${running() ? 'disabled' : ''}>Sign out</button>` : ''}</div>
        ${g.stored ? '<p class="note">Signing out only forgets the key on this computer.</p>' : ''}
        ${jobBox('signin')}
      </div>`;
    }
    const link = webLink(s.link);
    const waiting = s.status === 'waiting' && s.code ? `
        <div class="panel signin-code" data-signin-code>
          <div class="lbl">Enter this code on GarlicSaves</div>
          <div class="code" data-no-i18n>${esc(s.code)}</div>
          ${link ? `<a class="btn primary" data-signin-open href="${esc(link)}" target="_blank" rel="noopener noreferrer">Open GarlicSaves${ic('external', 1)}</a>
          <p class="note">To use another device, open this address there: <span class="addr" data-no-i18n>${esc(link)}</span></p>` : ''}
        </div>` : '';
    return `
      <section class="title-card">${chip}<h1>Sign in to GarlicSaves</h1>
        <p>Save Garage decrypts and encrypts saves through GarlicSaves, which now asks each app that uses it to sign in with your own GarlicSaves account. You do this once on this computer.</p></section>
      <div class="stack">
        ${S.signinFor && !busy ? `<div class="callout">${esc(ERR.not_signed_in)}</div>` : ''}
        ${err}
        ${busy ? `${waiting}
        <div class="job" role="status"><div class="stage">${s.status === 'waiting' ? 'Waiting for you to approve the sign-in on GarlicSaves' : 'Asking GarlicSaves for a sign-in code…'}</div>
          ${s.status === 'waiting' ? '<div class="detail" data-signin-left></div>' : ''}
          <div class="bar"><span></span></div>
          <div class="row"><button class="link" data-act="signin-cancel">Cancel</button></div></div>` : `
        <ol class="how">
          <li><strong>Click Sign in to GarlicSaves below.</strong><span class="path">Save Garage asks GarlicSaves for a code.</span></li>
          <li><strong>Open the GarlicSaves page, sign in and enter the code.</strong><span class="path">You can open it on this computer or on your phone.</span></li>
          <li><strong>Come back here.</strong><span class="path">Save Garage carries on by itself once you have approved the sign-in.</span></li>
        </ol>
        <div class="row"><button class="btn primary" data-act="signin">${ic('sign-in', 1)}Sign in to GarlicSaves</button></div>`}
        <p class="note">GarlicSaves gives Save Garage on this computer a key of its own. Save Garage keeps it in its data folder, readable only by you, and sends it only to GarlicSaves. It never appears on this page.</p>
        ${jobBox('signin')}
      </div>`;
  }

  // the minutes left to enter the code, updated in place (the page polls every second)
  function renderSigninLeft() {
    const el = $('[data-signin-left]'), s = S.state?.garlic?.signin;
    if (!el || !s) return;
    const t = s.expiresIn != null ? `The code expires in ${Math.max(1, Math.ceil(s.expiresIn / 60))} min.` : '';
    if (el.dataset.en !== t) { el.textContent = t; el.dataset.en = t; }
  }

  // on a step whose task goes through GarlicSaves, while not signed in: why, and the way to sign in
  const signinFirst = back => mustSignIn(S.state)
    ? `<div class="callout signin-first"><span>${esc(ERR.not_signed_in)}</span><button class="btn small primary" data-act="signin" data-back="${back}">${ic('sign-in', 1)}Sign in to GarlicSaves</button></div>` : '';

  function viewPair() {
    return `
      <section class="title-card"><span class="chip">Step ${stepNo('pair', S.state)}</span><h1>Pair your PS5</h1>
        <p>You only do this once for each PS5. Pairing waits up to 5 minutes for you.</p></section>
      <div class="stack">
        ${signinFirst('pair')}
        <ol class="how">
          <li><strong>Click Start pairing below.</strong></li>
          <li><strong>On the PS5, open Data Transfer.</strong><span class="path">${PS5_TRANSFER}.</span></li>
          <li><strong>Pick “Save Garage Pairing” from the list.</strong><span class="path">The PS5 then says it can’t transfer data. That’s expected: the pairing has already happened.</span></li>
        </ol>
        <div class="row"><button class="btn primary" data-act="pair" ${running() ? 'disabled' : ''}>${ic('pair')}Start pairing</button></div>
        ${jobBox('pair')}
      </div>`;
  }

  function viewDownload() {
    const again = S.state.hasSession;
    const pend = S.state.pendingDecrypt;
    return `
      <section class="title-card"><span class="chip">Step ${stepNo('download', S.state)}</span><h1>Download your save</h1>
        <p>The PS5 restarts into transfer mode during the download and restarts again when it’s done.</p></section>
      <div class="stack">
        ${signinFirst('download')}
        ${pend ? `<div class="callout"><div><strong>Downloaded save waiting for decryption</strong><br>Session <span data-no-i18n>${esc(pend.name)}</span> (${esc(pend.slotCount)} story ${pend.slotCount === 1 ? 'save' : 'saves'} for ${esc(pend.user)}) is already on this computer. Retry decryption here without reconnecting your PS5 or pressing the power button.</div>
          <div class="row" style="margin-top:10px"><button class="btn primary" data-act="retry-decrypt" ${running() ? 'disabled' : ''}>${ic('refresh')}Retry decrypting downloaded save</button></div></div>` : ''}
        ${again ? '<div class="callout">You already have a save downloaded. Downloading again replaces it here, and edits you haven’t sent are lost.</div>' : ''}
        <ol class="how">
          <li><strong>In GTA VI, save your game, then go back to the PS5 home screen.</strong></li>
          <li><strong>Click Download save.</strong></li>
          <li><strong>When this page asks, hold the PS5 power button for about one second, then let go. It beeps after you let go.</strong></li>
        </ol>
        <div class="row"><button class="btn ${pend ? '' : 'primary'}" data-act="download" ${running() ? 'disabled' : ''}>${ic('download')}Download save</button></div>
        ${jobBox('download')}
      </div>`;
  }

  // the save's 100% figure, from the Completion tab's checklist when it's loaded, else from the stats
  function overallOf(s) {
    const c = S.comp[s.file]?.checklist?.overall;
    if (c) return c.stored ?? c.computed;
    const f = (S.detail[s.file]?.featured || []).find(x => x.id === 'overall_pct');
    const v = f?.entries?.[0]?.value;
    return typeof v === 'number' ? v : null;
  }

  // the figure after the edits picked so far, once the app has worked it out
  function afterOf(s) {
    const P = S.preview[s.file], d = S.drafts[s.file];
    if (!P?.data?.ok || P.busy || !d || (!Object.keys(checklistPicks(d.completion)).length && !Object.keys(d.stats || {}).length && !gunCount(d.guns) && !missionCount(d.missions))) return null;
    return d.completion?.postStory100 ? (P.data.overall.stored ?? P.data.overall.computed) : P.data.overall.computed;
  }

  function sortedSlots(st) {
    return [...(st.slots || [])].sort((a, b) => (b.file === 'sdimg_sce_sdmemory') - (a.file === 'sdimg_sce_sdmemory') || b.file.localeCompare(a.file));
  }

  function moneySummary(s) {
    const get = k => (s.items || []).filter(x => x.kind === k).reduce((a, x) => a + x.value, 0);
    const parts = [['bank', 'Bank'], ['savings', 'Family Savings'], ['cash', 'Cash'], ['stash', 'Bed stash']].filter(([k]) => (s.items || []).some(x => x.kind === k))
      .map(([k, n]) => `${n} <span class="cash">$${nf.format(get(k))}</span>`);
    return parts.join(', ');
  }

  function viewEdit() {
    const st = S.state;
    const s = slotOf(S.slot);
    if (!s) return empty('No story saves were found in this download.', 'save');
    const sel = SECTIONS.some(([id]) => id === S.tab) ? S.tab : 'overview';
    return `
      <section class="title-card"><span class="chip">${label(s)}</span><h1 data-no-i18n>${esc(missionName(s))}</h1>
        ${st.user?.name ? `<p>PS5 account: <strong>${esc(st.user.name)}</strong></p>` : ''}
        <p>${moneySummary(s) || 'No money balances in this save'}.${overallOf(s) != null ? ` 100% completion: <strong>${nf2.format(overallOf(s))}%</strong>${afterOf(s) != null ? `, <strong class="gold">${nf2.format(afterOf(s))}%</strong> after your edits` : ''}.` : ''}${s.file === 'sdimg_sce_sdmemory' ? ' Continue in the game loads this save.' : ''}${s.modified ? ' This save has edits waiting to be sent.' : ''}</p></section>
      <div class="saves" role="group" aria-label="Choose a save">${sortedSlots(st).map(x => `
        <button class="save" data-act="slot" data-file="${esc(x.file)}" aria-pressed="${x.file === s.file}">
          <span class="k">${label(x)}</span><span class="t" data-no-i18n>${esc(missionName(x))}</span>${x.modified ? '<span class="m">Edited</span>' : ''}</button>`).join('')}</div>
      ${(st.skipped || []).length ? `<div class="callout skipped"><div>Save Garage couldn’t read these saves, so they can’t be edited this time. They stay on the PS5 as they are, and you can edit the other saves as usual. Downloading again later may help.<ul class="skipped-list">${st.skipped.map(x => `
        <li><span>${label(x)}</span>: <span data-no-i18n>${esc(skippedName(x))}</span></li>`).join('')}</ul></div></div>` : ''}
      <div class="sections" role="tablist" aria-label="What to edit">${SECTIONS.map(([id, name, icon]) => `
        <button class="round" role="tab" id="tab-${id}" aria-selected="${sel === id}" aria-controls="panel" tabindex="${sel === id ? 0 : -1}" data-act="tab" data-tab="${id}"><span class="disc">${ic(icon)}<span class="tag" data-count="${id}"></span></span><span class="lbl">${name}</span></button>`).join('')}</div>
      <section role="tabpanel" id="panel" aria-labelledby="tab-${sel}">${panel(s)}</section>`;
  }

  // reading part of the save: what is happening, then the shape of what is coming
  const loading = text => `<div class="loading" role="status">${esc(text)}</div><div class="skel" aria-hidden="true"><i></i><i></i><i></i></div>`;
  const failed = code => `<div class="callout danger">${esc(ERR[code] || ERR.internal)} <button class="btn small" data-act="reload">${ic('refresh')}Try again</button></div>`;

  function panel(s) {
    if (!SECTIONS.some(([id]) => id === S.tab) || S.tab === 'overview') return panelOverview(s);
    if (S.tab === 'trophies') return panelTrophies();
    if (S.tab === 'money') return panelMoney(s);
    if (S.tab === 'data') return S.sd[s.file]?.failed ? failed(S.sd[s.file].failed) : S.sd[s.file] ? panelData(s) : loading('Reading this save…');
    if (S.tab === 'world') return S.world[s.file]?.failed ? failed(S.world[s.file].failed) : S.world[s.file] ? panelWorld(s) : loading('Reading this save…');
    if (S.tab === 'garage') return S.veh[s.file]?.failed ? failed(S.veh[s.file].failed) : S.veh[s.file] ? panelGarage(s) : loading('Reading vehicles…');
    if (S.tab === 'completion') return S.comp[s.file]?.failed ? failed(S.comp[s.file].failed) : S.comp[s.file] ? panelCompletion(s) : loading('Reading this save…');
    if (S.tab === 'missions') return S.missions[s.file]?.failed ? failed(S.missions[s.file].failed) : S.missions[s.file] ? panelMissions(s) : loading('Resolving mission hashes…');
    if (S.tab === 'all') return S.stats[s.file]?.failed ? failed(S.stats[s.file].failed) : S.stats[s.file] ? panelAll(s) : loading('Loading every stat in this save…');
    const d = S.detail[s.file];
    if (!d) return loading('Reading this save…');
    if (d.failed) return failed(d.failed);
    if (S.tab === 'ammo') return panelAmmo(s, d);
    if (S.tab === 'stats') return panelStats(s, d);
    return '';
  }

  // ---- the overview: Lucia and Jason with their levels and cash, and the bank. Reads World for the levels without
  // holding up the page: the rings wait unlit until it arrives
  const LEVEL_ICON = {muscle: 'strength', cardio: 'cardio', focus: 'focus'};
  // the ring's tube segments, one per level: arcs of radius 30 on a 72-unit dial, a gap between each, from the top
  function arcs(n) {
    const slot = 360 / n, gap = n > 4 ? 14 : 16, pt = a => { const r = a * Math.PI / 180; return `${(36 + 30 * Math.sin(r)).toFixed(2)} ${(36 - 30 * Math.cos(r)).toFixed(2)}`; };
    return Array.from({length: n}, (_, i) => `M${pt(i * slot + gap / 2)}A30 30 0 0 1 ${pt((i + 1) * slot - gap / 2)}`);
  }
  const dial = (level, n) => `<svg viewBox="0 0 72 72">${arcs(n).map((d, i) => `<path class="ring-seg${i < level ? ' is-lit' : ''}" d="${d}"/><path class="ring-core${i < level ? ' is-lit' : ''}" d="${d}"/>`).join('')}</svg>`
    + `<span class="ring-val fig">${level ? level : '–'}<small>/${n}</small></span>`;
  // a skill ring: label and icon, the level of max (0: not known yet), was: the level before an edit
  function ring({label, icon, level, max, was = null, labelFor = '', changed = false}) {
    const edited = changed || (was != null && was !== level);
    const lbl = labelFor ? `<label class="ring-lbl" for="${labelFor}">${ic(icon)}${label}</label>`
      : `<span class="ring-lbl">${ic(icon)}${label}${level ? `<span class="vh"> ${level}/${max}</span>` : ''}</span>`;
    return `<div class="ring${edited ? ' is-changed' : ''}${level ? '' : ' is-pending'}" data-level="${level || 0}">
      <div class="ring-dial" aria-hidden="true">${dial(level, max)}</div>${lbl}${labelFor ? '' : `<span class="ring-was">${was != null && was !== level ? `was ${was}` : ''}</span>`}</div>`;
  }

  function panelOverview(s) {
    const W = S.world[s.file], d = draftOf(s.file), dw = d.world || {}, items = s.items || [];
    const L = W && !W.failed ? W.levels : null;
    const shown = x => { const dr = x && d.money[`${x.inv}:${x.idx}`]; return dr ? dr.newValue : x?.value; };
    const why = !W ? '' : W.failed ? ERR[W.failed] || ERR.internal : !L ? 'This part of the save can’t be read yet.' : L.problem ? ERR['save_' + L.problem] || ERR.save_layout_changed : '';
    const card = (key, inv, name, focus) => {
      const c = L && !L.problem ? L.characters?.find(x => x.key === key) : null, lv = dw.levels?.[key] || {};
      const rings = LEVELS.map(a => {
        const x = c?.levels?.[a], n = x ? x.max + 1 : (a === 'muscle' ? 5 : 4);
        if (!x) return ring({label: LEVEL_LABEL[a], icon: LEVEL_ICON[a], level: 0, max: n});
        const now = x.value + 1;
        return ring({label: LEVEL_LABEL[a], icon: LEVEL_ICON[a], level: lv[a] != null ? lv[a] + 1 : now, max: n, was: lv[a] != null ? now : null});
      }).join('');
      const cash = items.find(x => x.kind === 'cash' && x.inv === inv), v = shown(cash);
      return `<article class="char" style="--tube: var(--sg-tube-${key})" aria-labelledby="ov-${key}">
        <div class="char-art"><img src="art/${key}-portrait-1200.webp" alt="" width="900" height="1200" style="object-position: ${focus}" decoding="async"><div class="char-name"><h2 id="ov-${key}">${name}</h2><i class="dot" aria-hidden="true"></i></div></div>
        <div class="char-rings">${rings}</div>${why ? `<p class="char-msg">${esc(why)}</p>` : '<div></div>'}
        <footer class="char-foot"><div class="char-stat"><span class="lbl">Cash</span><span class="${cash ? 'cash' : 'none'} fig">${cash ? '$' + nf.format(v) : '–'}</span>${cash && v !== cash.value ? `<span class="was">was $${nf.format(cash.value)}</span>` : ''}</div>
          <button class="btn small quiet go" id="ov-${key}-go" aria-labelledby="ov-${key}-go ov-${key}" data-act="tab" data-tab="world" data-who="${key}">Edit${ic('chevron-right', 1)}</button></footer>
      </article>`;
    };
    const bank = items.find(x => x.kind === 'bank'), sav = items.find(x => x.kind === 'savings');
    const bv = shown(bank), changed = bank && bv !== bank.value;
    const bankCard = `<article class="bank${bank || sav ? '' : ' is-empty'}" aria-labelledby="ov-bank">
        <div class="bank-stack">${bankFace(bank, sav, shown, 'ov-bank')}</div>
        <p class="bank-note">${bank ? esc(`Up to $${nf.format(bank.max)}: what the bank’s own money boxes hold at this point in the story.`) : esc('Balances of 0 aren’t stored in the save, so they don’t show here.')}</p>
        <footer class="bank-foot"><span class="was">${changed ? `was $${nf.format(bank.value)}` : ''}</span>
          <button class="btn small quiet go" id="ov-bank-go" aria-labelledby="ov-bank-go ov-bank" data-act="tab" data-tab="money">Edit${ic('chevron-right', 1)}</button></footer>
      </article>`;
    return `<div class="overview">${card('lucia', 0, 'Lucia', '50% 18%')}${card('jason', 1, 'Jason', '50% 14%')}${bankCard}</div>
      ${!W ? '<p class="vh" role="status">Reading this save…</p>' : ''}`;
  }

  // BuckMe's card face, with Family Savings tucked behind it. The amounts are the ones the save will have; data-face
  // marks them so the Money section can update them as you type
  function bankFace(bank, sav, shown, id) {
    return `<div class="bank-face" data-sheen><div class="bank-brand"><b data-no-i18n>BuckMe</b><span class="bank-chip" aria-hidden="true"></span></div>
        <div class="bank-bal"><span class="lbl"${id ? ` id="${id}"` : ''}>Bank account</span><span class="fig"${bank ? ` data-face="${bank.inv}:${bank.idx}"` : ''}>${bank ? '$' + nf.format(shown(bank)) : '–'}</span></div></div>
      ${sav ? `<div class="bank-tuck"><span>Family Savings</span><span class="fig" data-face="${sav.inv}:${sav.idx}">$${nf.format(shown(sav))}</span></div>` : ''}`;
  }

  const riskTag = r => ({tested: `<span class="risk tested">${sign('tested')}Tested on PS5</span>`, caution: `<span class="risk caution">${sign('caution')}Not tested yet</span>`,
                         danger: `<span class="risk danger">${sign('danger')}Can break your save</span>`, untested: `<span class="risk caution">${sign('caution')}Not tested on a PS5 yet</span>`,
                         experimental: `<span class="risk caution">${sign('caution')}Experimental, not tested on a PS5 yet</span>`,
                         stacks: `<span class="risk caution">${sign('caution')}May not be spendable</span>`})[r] || '';
  // a road sign: tested (green square), caution (yellow diamond), danger (red octagon)
  function sign(kind) { return `<svg aria-hidden="true"><use href="#i-sign-${kind}"/></svg>`; }

  // ---- drafts: what the user wants each save to look like, always relative to the original save
  function seedDraft(s) {
    if (S.drafts[s.file]) return;
    const d = {money: {}, ammo: {}, meds: {}, stats: {}, world: {}, raw: {}, completion: {}, missions: {}, missionStoryConfirmed: false, guns: {}, vehicles: {edits: {}, add: []}, stacksOn: {}, repairOn: {}};
    const a = s.applied || {};
    if (a.world) d.world = JSON.parse(JSON.stringify(a.world));
    if (a.completion) {
      d.completion = JSON.parse(JSON.stringify(a.completion));
      if (Array.isArray(a.completion.stuntDiscovery) && a.completion.stuntDiscovery.length) {
        S.stuntSel[s.file] = new Set(a.completion.stuntDiscovery);
      }
    }
    if (a.missions && Array.isArray(a.missions.overrides)) {
      for (const o of a.missions.overrides) if (o && o.id) d.missions[o.id] = JSON.parse(JSON.stringify(o));
      d.missionStoryConfirmed = !!a.missions.confirmStoryOverride;
    }
    if (a.guns) d.guns = JSON.parse(JSON.stringify(a.guns));
    if (Array.isArray(a.vehicles)) {
      for (const c of a.vehicles) if (c && c.row != null) d.vehicles.edits[c.row] = JSON.parse(JSON.stringify(c));
    } else if (a.vehicles && typeof a.vehicles === 'object') {
      for (const c of a.vehicles.edits || []) if (c && c.row != null) d.vehicles.edits[c.row] = JSON.parse(JSON.stringify(c));
      d.vehicles.add = [...(a.vehicles.add || [])];
    }
    for (const c of a.raw || []) d.raw[rawKey(c.section, c.path)] = c;
    for (const c of a.money || []) {
      d.money[`${c.inv}:${c.idx}`] = c;
      if (c.stacks) d.stacksOn[`${c.inv}:${c.idx}`] = true;       // saved with the bank's extra stacks: the box stays ticked
      if (c.repair) d.repairOn[`${c.inv}:${c.idx}`] = true;       // saved with the BuckMe limit fix (issue #19)
    }
    for (const c of a.ammo || []) d.ammo[`${c.inv}:${c.idx}`] = c;
    for (const c of a.meds || []) d.meds[`${c.inv}:${c.idx}`] = c;
    for (const c of a.stats || []) d.stats[`${c.group}:${c.row}`] = c;
    S.drafts[s.file] = d;
  }

  const rawKey = (sec, path) => sec + ':' + JSON.stringify(path);
  const draftOf = file => S.drafts[file] || (S.drafts[file] = {money: {}, ammo: {}, meds: {}, stats: {}, world: {}, raw: {}, completion: {}, missions: {}, missionStoryConfirmed: false, guns: {}, vehicles: {edits: {}, add: []}, stacksOn: {}, repairOn: {}});
  // the bank's experimental extra stacks, ticked for this bank field ("inv:idx"); its changes then carry stacks: true
  const stacksOn = (file, key) => !!draftOf(file).stacksOn?.[key];
  // the BuckMe limit fix for this bank field: its change carries repair: true, and stays a change at the same amount
  const repairOn = (file, key) => !!draftOf(file).repairOn?.[key];
  const vehPayload = v => {
    const edits = Object.values(v?.edits || {}), add = [...(v?.add || [])];
    return edits.length || add.length ? {edits, add} : null;
  };
  const missionPayload = (m, confirmed) => {
    const overrides = Object.values(m || {}).map(o => ({id: o.id, action: o.action, label: o.title || o.id, storyProtected: !!o.storyProtected}));
    return overrides.length ? {overrides, confirmStoryOverride: !!confirmed} : null;
  };
  const hasStoryMissionOverride = d => Object.values(d?.missions || {}).some(o => o.storyProtected);
  const draftList = d => {
    const out = {money: Object.values(d.money), ammo: Object.values(d.ammo), meds: Object.values(d.meds || {}),
      stats: Object.values(d.stats), world: JSON.parse(JSON.stringify(d.world || {})),
      raw: Object.values(d.raw || {}), completion: JSON.parse(JSON.stringify(d.completion || {})),
      guns: JSON.parse(JSON.stringify(d.guns || {}))};
    const vp = vehPayload(d.vehicles);
    if (vp) out.vehicles = vp;
    const mp = missionPayload(d.missions, d.missionStoryConfirmed);
    if (mp) out.missions = mp;
    return out;
  };
  // the Completion parts the 100% checklist counts, one change each
  const COMP_PARTS = ['compendium', 'discovery', 'challenges', 'gyms', 'activities', 'robberies', 'fencing', 'activities2', 'hoops', 'vehicles', 'collectibles', 'postStory100'];
  const partCount = c => COMP_PARTS.filter(k => c && c[k]).length;
  // the cheats pick (challenges.apply_cheats): {cheats: 'all' | [ids], story_flag: true}, or the older {trackers}, as
  // [unlocks cheats, sets the story flag]. On a save whose cheats are read, what it has already isn't a change (a pick
  // copied from another save can hold that)
  function cheatPick(p, C) {
    if (!p) return [false, false];
    if (p.trackers) return [true, false];
    const known = !!(C && !C.problem && C.cheats?.length), all = known && C.cheats.every(c => c.unlocked && c.trackerDone);
    return [p.cheats === 'all' ? !all : (p.cheats || []).length > 0, !!p.story_flag && !(known && C.storyFlag?.set)];
  }
  // Completion picks as changes: one per part, and the cheats up to two (unlocking them, using them before the ending)
  const compCount = (c, file) => partCount(c) + cheatPick(c?.cheats, S.comp[file]?.cheats).filter(Boolean).length;
  // what the checklist preview works with: the cheats change no 100% line, so they're left out of it
  const checklistPicks = c => Object.fromEntries(Object.entries(c || {}).filter(([k]) => k !== 'cheats'));
  // World edits: each key is one change, except a character's object ({meter, skills, profile, profileLevel, vest}), where each counts,
  // and the levels and capacities ({lucia: {muscle, cardio, focus, lean}, jason: {...}}), where each value counts
  const worldCount = w => Object.entries(w || {}).reduce((n, [k, v]) => n + (k === 'lucia' || k === 'jason' ? Object.keys(v || {}).length
    : k === 'levels' || k === 'growth' ? Object.values(v || {}).reduce((m, c) => m + Object.keys(c || {}).length, 0) : 1), 0);
  // guns to add: {lucia: [weapon ids] | 'all', jason: [...], clone: {lucia: [...], jason: [...]}}, each gun one change
  const gunCount = g => Object.entries(g || {}).reduce((n, [k, v]) => {
    if (k === 'clone' && v && typeof v === 'object') return n + Object.values(v).reduce((m, a) => m + (a || []).length, 0);
    return n + (v === 'all' ? 1 : (v || []).length);
  }, 0);
  const vehCount = v => Array.isArray(v) ? v.length : Object.keys(v?.edits || {}).length + (v?.add || []).length;
  const missionCount = m => Array.isArray(m?.overrides) ? m.overrides.length : Object.keys(m || {}).length;
  const editCount = (d, file) => Object.keys(d.money).length + Object.keys(d.ammo).length + Object.keys(d.meds || {}).length
                         + Object.keys(d.stats).length + worldCount(d.world) + Object.keys(d.raw || {}).length
                         + compCount(d.completion, file) + gunCount(d.guns) + vehCount(d.vehicles) + missionCount(d.missions);
  const stable = v => v && typeof v === 'object' && !Array.isArray(v) ? `{${Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + stable(v[k])).join(',')}}` : JSON.stringify(v);
  const worldKey = w => stable(w || {});
  const gunsKey = g => {
    const clean = {};
    for (const [k, v] of Object.entries(g || {})) {
      if (k === 'clone' && v && typeof v === 'object') {
        const sub = Object.fromEntries(Object.entries(v).filter(([, a]) => (a || []).length).map(([w, a]) => [w, [...a].sort()]));
        if (Object.keys(sub).length) clean.clone = sub;
      } else if (v === 'all') clean[k] = 'all';
      else if (Array.isArray(v) && v.length) clean[k] = [...v].sort();
    }
    return stable(clean);
  };
  const vehKey = v => {
    if (!v) return '';
    const edits = Array.isArray(v) ? v : Object.values(v.edits || {});
    const add = Array.isArray(v) ? [] : [...(v.add || [])].sort();
    return JSON.stringify([edits.map(c => [c.row, c.newValue ?? c.value, !!c.repairLights, !!c.resetCondition, !!c.resetNormalized]).sort(), add]);
  };
  const missionsKey = m => {
    const list = Array.isArray(m?.overrides) ? m.overrides : Object.values(m || {});
    return list.length ? JSON.stringify(list.map(o => [o.id, o.action]).sort()) : '';
  };
  const norm = e => JSON.stringify(['money', 'ammo', 'meds', 'stats'].map(k => (e?.[k] || []).map(c => [c.inv, c.idx, c.group, c.row, c.newValue, !!c.stacks, !!c.repair]).sort()))
    + worldKey(e?.world) + JSON.stringify((e?.raw || []).map(c => [rawKey(c.section, c.path), c.newValue]).sort())
    + worldKey(e?.completion) + gunsKey(e?.guns) + vehKey(e?.vehicles) + missionsKey(e?.missions);
  const dirty = s => norm(draftList(draftOf(s.file))) !== norm(s.applied);

  // a numeric input cell. kind: money|ammo|stat; init = value shown in the field
  function cell(o) {
    const {kind, key, label, value, display, unit, type, step, max, attrs = '', wide, narrow, money, extra = ''} = o;
    const wasText = ['money', 'count'].includes(unit) && Number.isInteger(value) ? nf.format(value) : display;
    const dr = draftOf(S.slot)[kind === 'stat' ? 'stats' : kind][key];
    const shown = dr ? toDisplay(dr.newValue, unit) : display;
    const changed = dr && true;
    if (type === 'bool') {
      const on = dr ? !!dr.newValue : !!value;
      return `<div class="cell ${changed ? 'changed' : ''}"><span class="lbl">${esc(label)}</span>
        <label class="toggle"><input type="checkbox" data-edit="${kind}" data-key="${esc(key)}" data-unit="flag" data-type="bool" data-orig="${value ? 1 : 0}" ${attrs} ${on ? 'checked' : ''}><span class="track" aria-hidden="true"></span> ${on ? 'Yes' : 'No'}</label>
        <span class="was">${changed ? 'was ' + (value ? 'yes' : 'no') : ''}</span></div>`;
    }
    const id = 'f' + Math.random().toString(36).slice(2, 9);
    return `<div class="cell ${wide ? 'wide' : ''} ${narrow ? 'narrow' : ''} ${money ? 'money' : ''} ${changed ? 'changed' : ''}"><label for="${id}">${esc(label)}</label>
      <span class="with-unit"><input id="${id}" type="number" min="${o.min ?? 0}" ${max != null ? `max="${max}"` : ''} step="${step || 1}" value="${esc(shown)}"
        data-edit="${kind}" data-key="${esc(key)}" data-unit="${unit}" data-type="${type}" data-init="${esc(display)}" data-was="${esc(wasText)}" data-orig="${esc(JSON.stringify(value))}" ${attrs}>
        ${extra}</span>
      <span class="was">${changed ? 'was ' + esc(wasText) : ''}</span></div>`;
  }

  function toDisplay(raw, unit) {
    if (unit === 'ms') return (raw / 3600000).toFixed(2);
    if (unit === 'distance') return (raw / 1000).toFixed(2);
    if (unit === 'percent') return Number(raw).toFixed(2);
    if (unit === 'raw-float') return String(Number(raw));
    return String(raw);
  }

  function fromDisplay(str, unit, type) {
    const v = Number(str);
    if (str === '' || !Number.isFinite(v)) return null;
    if (unit === 'ms') return Math.round(v * 3600000);
    if (unit === 'distance') return v * 1000;
    if (type === 'float') return v;
    return Number.isInteger(v) ? v : null;
  }

  // ---- money
  // The bank goes up to what its own money boxes hold (max), which shops spend from. Past them it can take extra $85,000
  // stacks (maxStacks), but only when the user ticks the experimental option: a player couldn't spend them (issue #8),
  // and with thousands of them the game nearly froze whenever it paid (issue #21), so at most stackCap count.
  function panelMoney(s) {
    const items = (s.items || []).filter(x => x.kind !== 'other');
    const name = x => ({bank: 'Bank account', savings: 'Family Savings', cash: 'Cash, ' + (x.inv === 0 ? 'Lucia' : 'Jason'), stash: 'Bed stash'})[x.kind] || x.kind;
    // a bank already past its own boxes (versions 1.26 to 1.30 put the rest in extra stacks); stuck money has its own fix
    const over = x => x.kind === 'bank' && !(x.stuck > 0) && x.value > x.max;
    // Family Savings boxes an older version put under the bank raise BuckMe's limit even when empty (issue #19)
    const extra = x => x.kind === 'bank' && x.foreignBoxes > 0;
    const fixNote = x => !extra(x) ? '' : x.stuck > 0 ? ' It also takes those boxes out of the bank, so BuckMe’s limit is the game’s own again.'
      : ` BuckMe shows a limit $${nf.format(x.extraLimit)} higher than the game gives you, because an older version of Save Garage put Family Savings boxes under the bank. Fixing it takes those boxes out of the bank, so the limit is the game’s own again.`;
    const help = x => ({bank: x.emptyAccount
                          ? `Currently $0 with existing checking boxes ready to fill up to $${nf.format(x.max)}. Experimental: fills your existing checking boxes directly.`
                          : x.stuck > 0
                          ? `BuckMe shows $${nf.format(x.value)}, but $${nf.format(x.stuck)} of it sits in Family Savings boxes that an older version of Save Garage put under the bank, and the game can’t spend it. Moving it puts as much as fits, up to $${nf.format(x.max)}, in the bank’s own money boxes.`
                          : over(x)
                          ? `$${nf.format(x.value - x.max)} of the $${nf.format(x.value)} in the bank sits in extra stacks the game may not let you spend. Setting the bank to $${nf.format(x.max)} or less keeps everything spendable.`
                            + (x.stacks > (x.stackCap ?? 100) ? ' This many stacks can make the game nearly freeze when it pays.' : '')
                          : `Up to $${nf.format(x.max)}: what the bank’s own money boxes hold at this point in the story (up to $2,000,000 with all four boxes unlocked). Shops can spend all of it.`,
                        savings: `Up to $${nf.format(x.max)}.`,
                        cash: `Up to $${nf.format(x.max)}, the size of the wallet.`,
                        stash: x.readOnly
                          ? `Detected $${nf.format(x.value)} in the bed stash, but its stat mirror couldn’t be matched unambiguously, so it is kept read-only.`
                          : `Up to $${nf.format(x.max)} in the safehouse bed stash (experimental, mirrored to the combined cash+bank stat).`})[x.kind] || '';
    const stacksOpt = (x, key, on) => `<div class="stacks-opt">
        <div class="row"><label class="toggle small"><input type="checkbox" role="switch" data-stacks="${key}" data-max="${x.max}" data-max-stacks="${x.maxStacks}" ${on ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Allow more than $${nf.format(x.max)} (experimental)</label>${riskTag('stacks')}</div>
        <span class="help">Up to $${nf.format(x.maxStacks)}. Amounts above $${nf.format(x.max)} go into extra stacks the game may not let you spend: a player couldn’t make a phone payment with them. Save Garage adds at most ${nf.format(x.stackCap ?? 100)} stacks: with thousands of them, the game nearly froze whenever it paid. Use it only if you’re fine with that.</span></div>`;
    const d = draftOf(s.file), shown = x => { const dr = x && d.money[`${x.inv}:${x.idx}`]; return dr ? dr.newValue : x?.value; };
    const bank = items.find(x => x.kind === 'bank'), sav = items.find(x => x.kind === 'savings');
    const who = x => x.kind !== 'cash' ? '' : `<img class="av" src="art/${x.inv === 0 ? 'lucia' : 'jason'}-avatar-256.webp" alt="" width="256" height="256" decoding="async">`;
    const rows = items.map(x => {
        const key = `${x.inv}:${x.idx}`, exp = x.kind === 'bank' && !x.emptyAccount && x.maxStacks > x.max, on = exp && stacksOn(s.file, key), lim = on ? x.maxStacks : x.max;
        const badge = x.experimental ? ' ' + riskTag('experimental') : '';
        const inputs = x.readOnly
          ? `<span class="note">Read-only ($${nf.format(x.value)})</span>`
          : `${cell({kind: 'money', key, label: 'Amount in dollars', value: x.value, display: String(x.value), unit: 'money', type: 'int', max: lim, wide: true, money: true,
            attrs: `data-inv="${x.inv}" data-idx="${x.idx}" data-label="${esc(name(x))}"`, extra: `<button class="btn small quiet" data-act="fill" data-to="${lim}">Max</button>`
              + (x.stuck > 0 ? ` <button class="btn small primary" data-act="unstick" data-inv="${x.inv}" data-idx="${x.idx}" data-value="${x.value}" data-to="${Math.min(x.value, x.max)}">Make it spendable</button>` : '')
              + (over(x) ? ` <button class="btn small primary" data-act="unstack" data-to="${x.max}">Make it spendable</button>` : '')
              + (extra(x) && !(x.stuck > 0) ? (repairOn(s.file, key) ? ` <span class="note">Will be fixed. Save edits to apply it.</span> <button class="btn small" data-act="repair-undo" data-key="${key}">Undo</button>`
                : ` ${riskTag('untested')} <button class="btn small primary" data-act="repair" data-inv="${x.inv}" data-idx="${x.idx}" data-value="${x.value}" data-stacks="${x.value > x.max ? 1 : 0}">Fix the BuckMe limit</button>`) : '')})}
          ${exp ? stacksOpt(x, key, on) : ''}`;
        return `
        <div class="field${x.kind === 'cash' ? ' cashfield' : ''}" style="--tube: var(--sg-tube-${x.inv === 0 ? 'lucia' : 'jason'})"><div class="name">${who(x)}${esc(name(x))}${badge}<span class="help${over(x) || extra(x) ? ' warn' : ''}">${esc(help(x) + fixNote(x))}</span></div>
          <div class="inputs">${inputs}</div></div>`;
      }).join('');
    return `
      <div class="group"><div class="section-head"><h2>Money</h2>${riskTag('tested')}
        <p>Balances of 0 aren’t stored in the save unless existing empty checking boxes are present. Get a little money in the game, save, and download again to edit missing balances.</p></div>
      ${!items.length ? empty('This save has no money balances to edit.', 'cash')
        : bank || sav ? `<div class="money-top"><div class="bank-stack" aria-hidden="true">${bankFace(bank, sav, shown)}</div><div class="fields">${rows}</div></div>`
        : `<div class="fields">${rows}</div>`}</div>`;
  }

  // ticking the bank's extra stacks raises its field and Max to maxStacks, and its change asks for stacks; unticking
  // brings an amount typed above the boxes back down to them
  function onStacks(el) {
    const s = slotOf(S.slot);
    if (!s) return;
    const d = draftOf(s.file), key = el.dataset.stacks, field = el.closest('.field');
    d.stacksOn ??= {};
    if (el.checked) d.stacksOn[key] = true; else delete d.stacksOn[key];
    const input = field?.querySelector('input[data-edit="money"]'), fill = field?.querySelector('[data-act="fill"]');
    const lim = el.checked ? el.dataset.maxStacks : el.dataset.max;
    if (fill) fill.dataset.to = lim;
    if (!input) return;
    input.max = lim;
    const v = fromDisplay(input.value, 'money', 'int');
    if (!el.checked && input.value.trim() !== input.dataset.init && v != null && v > +el.dataset.max) input.value = el.dataset.max;
    onEdit(input);
  }

  // ---- ammo, pocket meds & guns
  function panelAmmo(s, d) {
    const by = (list, inv) => (list || []).filter(a => a.inv === inv);
    const block = (inv, who) => {
      const rows = by(d.ammo, inv), missing = by(d.missingAmmo, inv), meds = by(d.meds, inv);
      if (!rows.length && !missing.length && !meds.length) return '';
      const carried = (d.weapons || []).filter(w => w.inv === inv), unnamed = carried.filter(w => !w.label).length;
      const guns = carried.filter(w => w.label).map(w => gunTile(w)).join('')
        + (unnamed ? `<li class="kind more">${unnamed} more not identified yet</li>` : '');
      const ammoRows = rows.map(a => {
        const help = a.full ? `A full load is ${nf.format(a.full)}.` : `Can go up to ${nf.format(a.max)}. The game’s full load for this isn’t known yet.`;
        return `<div class="field"><div class="name">${esc(a.label)}<span class="help">${help}</span></div>
          <div class="inputs" data-scope="ammo-${inv}">${cell({kind: 'ammo', key: `${a.inv}:${a.idx}`, label: a.type.startsWith('thrown') ? 'How many' : 'Rounds', value: a.value, display: String(a.value), unit: 'count', type: 'int', min: 1, max: a.max,
            attrs: `data-inv="${a.inv}" data-idx="${a.idx}" data-label="${esc(a.label + ', ' + who)}" data-full="${a.full || ''}" data-max="${a.max}"`,
            extra: a.full ? `<button class="btn small quiet" data-act="fill" data-to="${a.full}">Full</button>` : `<button class="btn small quiet" data-act="fill" data-to="${a.max}">Max</button>`})}</div></div>`;
      }).join('');
      const missingRows = missing.map(a => `<div class="field"><div class="name">${esc(a.label)} ${riskTag('experimental')}<span class="help">Not carried yet; cloned from the other protagonist’s inventory template. A full load is ${nf.format(a.full)}.</span></div>
          <div class="inputs">${cell({kind: 'ammo', key: `${a.inv}:${a.idx}`, label: 'Add rounds', value: 0, display: '0', unit: 'count', type: 'int', min: 0, max: a.max,
            attrs: `data-inv="${a.inv}" data-idx="${a.idx}" data-label="${esc('Add ' + a.label + ', ' + who)}" data-full="${a.full || ''}" data-max="${a.max}"`,
            extra: `<button class="btn small quiet" data-act="fill" data-to="${a.full || a.max}">Full</button>`})}</div></div>`).join('');
      const medRows = meds.map(m => `<div class="field"><div class="name">${esc(m.label)} ${riskTag('experimental')}<span class="help">Pocket healing item. Up to ${nf.format(m.max)}.</span></div>
          <div class="inputs">${cell({kind: 'meds', key: `${m.inv}:${m.idx}`, label: 'Amount', value: m.value, display: String(m.value), unit: 'count', type: 'int', min: 0, max: m.max,
            attrs: `data-inv="${m.inv}" data-idx="${m.idx}" data-label="${esc(m.label + ', ' + who)}"`,
            extra: `<button class="btn small quiet" data-act="fill" data-to="${m.max}">Max</button>`})}</div></div>`).join('');
      return `<div class="group"><div class="section-head"><h3>${person(inv ? 'jason' : 'lucia', who)}</h3>${rows.length ? `<div class="head-actions"><button class="btn small" data-act="fillall" data-scope="ammo-${inv}">Refill all</button></div>` : ''}</div>
        ${guns ? `<p class="note">Weapons carried</p><ul class="weapons">${guns}</ul>` : ''}
        <div class="fields">${ammoRows}${missingRows}${medRows}</div></div>`;
    };
    const anyGear = (d.ammo || []).length || (d.missingAmmo || []).length || (d.meds || []).length;
    return `<div class="section-head"><h2>Ammo &amp; pocket meds</h2>${riskTag('tested')}
        <p>Carried ammo is tested on a PS5: the game keeps up to a full load and cuts larger amounts back to it. Missing ordinary ammo additions (cloned from the other protagonist) and pocket meds (Zombix, Adrenaline) are experimental.</p></div>
      ${anyGear ? block(0, 'Lucia') + block(1, 'Jason') : empty('Neither character is carrying ammo or pocket meds in this save.', 'ammo')}
      ${gunsSection(s, d)}`;
  }

  // ---- guns: add the guns a character doesn't have yet, built as the game builds a gun you buy (guns.py)
  // a gun as a tile: its picture (or the gun icon), its name and its kind; the names are the game's, never translated
  const gunTile = g => `<li><span class="pic">${weaponPic(g.name, g.label)}</span><span class="nm">${esc(g.label)}</span>${g.kind ? `<span class="kind">${esc(g.kind)}</span>` : ''}</li>`;
  const gunItem = (who, g, on, attr = 'data-gun') => `<li class="${on ? 'on' : ''}"><label><input type="checkbox" ${attr}="${who}" data-id="${esc(g.id)}" ${on ? 'checked' : ''}>
    <span class="pic">${weaponPic(g.name, g.label)}</span><span class="nm">${esc(g.label)}</span><span class="kind">${esc([g.kind, g.ammo ? `×${nf.format(g.ammo)}` : '', g.from ? `from ${g.from}` : ''].filter(Boolean).join(' '))}${g.experimental ? '<span class="exp-tag">Experimental</span>' : ''}</span></label></li>`;
  // Lucia or Jason in a heading: their round avatar, then the name
  const person = (key, name) => `<span class="who" style="--tube: var(--sg-tube-${key})"><img src="art/${key}-avatar-256.webp" alt="" width="256" height="256" decoding="async">${esc(name)}</span>`;
  const gunSum = (c, picked, cloned) => {
    const slots = c.offered.filter(g => picked.has(g.id)).reduce((a, g) => a + g.rows, 0)
      + (c.cloneable || []).filter(g => cloned.has(g.id)).reduce((a, g) => a + g.rows, 0);
    const total = picked.size + cloned.size;
    return total ? `${total} picked, using ${nf.format(slots)} of the ${nf.format(c.itemsFree)} free inventory slots.` : 'None picked yet.';
  };
  function gunsSection(s, d) {
    const G = d.guns, picks = draftOf(s.file).guns || {}, clonePicks = picks.clone || {};
    const known = (G?.characters || []).flatMap(c => [...c.offered, ...c.owned]);
    const amount = kind => known.find(g => g.name === `weaponspec_thrown_${kind}_default`)?.ammo;
    const amounts = [amount('grenade'), amount('bomb')].filter(x => x != null);
    const head = `<div class="group guns"><div class="section-head"><h2>Guns</h2>${riskTag('tested')}
        <p>Adds guns a character doesn’t have yet, each with the kit and default parts the game gives a gun you buy. Verified stock recipes are tested on a PS5; additional recipes marked Experimental use verified item IDs and haven’t been tested on a PS5 yet. You can also clone weapons carried by the other protagonist with their exact attachments. Each gun takes a few inventory slots, and ${nf.format(G?.itemReserve ?? 300)} are always left free.</p>
        <p>Guns come without ammo: buy some in the game, pick some up, or add missing ordinary ammo above.${amounts.length === 2 ? ` Grenades and sticky bombs come with ${nf.format(amounts[0])} and ${nf.format(amounts[1])}, as many as the game gave when they were bought.` : ''} A gun the compendium doesn’t list yet is added to it too, which can raise STANDARD ISSUE WEAPONS and the 100% figure.</p></div>`;
    if (!G) return head + '<div class="callout">This part of the save can’t be read yet.</div></div>';
    const rows = G.characters.map(c => {
      const picked = new Set(Array.isArray(picks[c.key]) ? picks[c.key] : []);
      const cloned = new Set(clonePicks[c.key] || []);
      const verified = c.offered.filter(g => !g.experimental);
      const hasExp = c.offered.some(g => g.experimental);
      let help, ctl = '';
      if (c.problem) help = esc(ERR['save_' + c.problem] || ERR.save_layout_changed);
      else if (!c.offered.length && !(c.cloneable || []).length) help = c.owned.length ? `Already has all ${nf.format(c.owned.length)} guns Save Garage can add.` : 'No guns can be added to this character.';
      else {
        help = `${c.offered.length ? `${nf.format(c.offered.length)} stock gun${c.offered.length === 1 ? '' : 's'} available` : ''}${c.offered.length && (c.cloneable || []).length ? ', ' : ''}${(c.cloneable || []).length ? `${nf.format(c.cloneable.length)} cloneable from ${c.cloneable[0].from}` : ''}. <span data-gun-sum="${c.key}">${gunSum(c, picked, cloned)}</span>`;
        if (c.offered.length) {
          ctl += `<ul class="weapons guns">${c.offered.map(g => gunItem(c.key, g, picked.has(g.id))).join('')}</ul>
            <div class="row">${verified.length ? `<button class="btn small" data-act="guns-verified" data-who="${c.key}" ${verified.every(g => picked.has(g.id)) ? 'disabled' : ''}>Pick verified (${verified.length})</button>` : ''}
              ${hasExp ? `<button class="btn small" data-act="guns-all" data-who="${c.key}" ${picked.size === c.offered.length ? 'disabled' : ''}>Pick all (${c.offered.length})</button>` : ''}
              <button class="btn small quiet" data-act="guns-none" data-who="${c.key}" ${picked.size || cloned.size ? '' : 'disabled'}>Clear</button></div>`;
        }
        if ((c.cloneable || []).length) {
          ctl += `<p class="note" style="margin-top:.75rem">Copy from ${esc(c.cloneable[0].from)} ${riskTag('experimental')}</p>
            <ul class="weapons guns">${c.cloneable.map(g => gunItem(c.key, g, cloned.has(g.id), 'data-clone')).join('')}</ul>`;
        }
      }
      if (c.left?.length) help += ` ${c.left.length === 1 ? '1 is' : `${nf.format(c.left.length)} are`} left alone: the character has its ammo without the weapon, which no save has shown.`;
      return `<div class="field gunfield"><div class="name">${person(c.key, c.name)}<span class="help">${help}</span></div><div class="inputs">${ctl}</div></div>`;
    }).join('');
    const offered = new Set(known.map(g => g.id));       // a gun one character can't be given but the other can isn't listed
    const no = [...new Map(Object.values(G.notOffered || {}).flat().filter(g => !offered.has(g.id)).map(g => [g.id, g])).values()];
    const left = no.length ? `<p class="note">Can’t be added yet, because no default kit/mod recipe is verified:</p>
      <ul class="weapons">${no.map(g => gunTile(g)).join('')}</ul>` : '';
    return head + `<div class="fields">${rows}</div>${left}</div>`;
  }

  function _refreshGunSummary(who, file) {
    const d = draftOf(file);
    const cur = new Set(Array.isArray(d.guns[who]) ? d.guns[who] : []);
    const cl = new Set(d.guns.clone?.[who] || []);
    const c = S.detail[file]?.guns?.characters?.find(x => x.key === who), sum = $(`[data-gun-sum="${who}"]`);
    if (c && sum) sum.textContent = gunSum(c, cur, cl);
    const verified = c ? c.offered.filter(g => !g.experimental) : [];
    const verBtn = $(`[data-act="guns-verified"][data-who="${who}"]`);
    const all = $(`[data-act="guns-all"][data-who="${who}"]`), none = $(`[data-act="guns-none"][data-who="${who}"]`);
    if (verBtn && c) verBtn.disabled = verified.every(g => cur.has(g.id));
    if (all && c) all.disabled = cur.size === c.offered.length;
    if (none) none.disabled = !(cur.size || cl.size);
  }

  function onGun(el) {
    const s = slotOf(S.slot);
    if (!s) return;
    const d = draftOf(s.file), who = el.dataset.gun, cur = new Set(Array.isArray(d.guns[who]) ? d.guns[who] : []);
    if (el.checked) cur.add(el.dataset.id); else cur.delete(el.dataset.id);
    if (cur.size) d.guns[who] = [...cur]; else delete d.guns[who];
    el.closest('li')?.classList.toggle('on', el.checked);
    _refreshGunSummary(who, s.file);
    renderPending(); renderCounts();
  }

  function onClone(el) {
    const s = slotOf(S.slot);
    if (!s) return;
    const d = draftOf(s.file), who = el.dataset.clone;
    const cloneObj = d.guns.clone || {}, cur = new Set(cloneObj[who] || []);
    if (el.checked) cur.add(el.dataset.id); else cur.delete(el.dataset.id);
    if (cur.size) cloneObj[who] = [...cur]; else delete cloneObj[who];
    if (Object.keys(cloneObj).length) d.guns.clone = cloneObj; else delete d.guns.clone;
    el.closest('li')?.classList.toggle('on', el.checked);
    _refreshGunSummary(who, s.file);
    renderPending(); renderCounts();
  }

  // ---- featured stats
  function panelStats(s, d) {
    const unitOf = f => ({percent: ['percent', 'float', 0.01, '%'], ms: ['ms', null, 0.01, 'hours'], distance: ['distance', 'float', 0.01, 'km'],
                          money: ['count', null, 1, '$'], count: ['count', null, 1, ''], level: ['count', null, 1, ''], flag: ['flag', 'bool', 1, '']})[f.unit] || ['count', null, 1, ''];
    const rows = f => {
      const [unit, forced, step, unitLabel] = unitOf(f);
      const allSame = list => list.every(x => x.risk === f.risk);
      const own = f.risk === 'danger' && f.category !== 'trophies' ? riskTag('danger') : f.risk === 'tested' && !allSame(d.featured.filter(x => x.category === f.category)) ? riskTag('tested') : '';
      const limit = maxText(f);
      return `<div class="field"><div class="name">${esc(f.label)} ${own}<span class="help">${esc(f.help)}${limit ? ' ' + esc(limit) : ''}</span></div>
        <div class="inputs" data-spec="${esc(f.id)}">${f.entries.filter(e => !(f.autoTotal && e.owner === 0)).map(e => {
          const type = forced || e.type;
          return cell({kind: 'stat', key: `${e.group}:${e.row}`, narrow: true, label: OWNER[e.owner] + (unitLabel ? `, ${unitLabel}` : ''),
            value: e.value, display: type === 'bool' ? '' : toDisplay(e.value, unit), unit, type: type === 'bool' ? 'bool' : (e.type === 'float' ? 'float' : 'int'),
            step: e.type === 'float' || unit === 'ms' ? step : 1, max: e.type === 'bool' || f.max == null ? null : maxShown(f),
            attrs: `data-group="${esc(e.group)}" data-row="${e.row}" data-base="${e.base}" data-qual="${e.qual}" data-owner="${e.owner}" data-label="${esc(f.label + ' (' + OWNER[e.owner] + ')')}"`});
        }).join('')}${f.autoTotal ? (() => { const t = f.entries.find(e => e.owner === 0); return `<div class="cell auto narrow"><span class="lbl" id="total-${esc(f.id)}">Total, updates itself</span>
          <span class="with-unit"><input type="number" disabled value="${esc(toDisplay(t.value, unit))}" data-total="${esc(f.id)}" data-orig="${t.value}" aria-labelledby="total-${esc(f.id)}"></span><span class="was"></span></div>`; })() : ''}
        </div></div>`;
    };
    const cats = CATS.map(([id, name, help]) => {
      const list = d.featured.filter(f => f.category === id);
      if (!list.length) return '';
      const worst = list.every(f => f.risk === 'danger') ? 'danger' : list.every(f => f.risk === 'tested') ? 'tested' : 'caution';
      return `<div class="group"><div class="section-head"><h2>${name}</h2>${riskTag(worst)}<p>${esc(help)}</p></div><div class="fields">${list.map(rows).join('')}</div></div>`;
    }).join('');
    return `<div class="callout" style="margin-bottom:24px">Almost every stat here has been tested on a PS5: the game showed the edited values on its stats screens, kept them when it saved, and went on counting from them. Labels follow the game’s own stats screens. The times, distances, story and styles percentages and two gadget flags haven’t been tried yet: change a few, send the save, and check it loads before changing more.</div>${cats}`;
  }

  // ---- all stats browser
  function statIndex(file) {
    const t = S.stats[file];
    if (t.index) return t.index;
    const n = t.names;
    const ql = n.qual_labels || {}, ol = n.owner_labels || {};
    const bn = i => n.base[i] || `#${i}`, qn = i => (i === 0 ? '' : (n.qual[i] || (ql[i] ? (ql[i] === ql[i].toUpperCase() ? ql[i].toLowerCase() : ql[i]) : `#${i}`))), on = i => ol[i] || n.owner[i] || `#${i}`;
    // keys whose real name is unknown but whose meaning was worked out from the saves: shown as a description, marked
    const bm = n.base_meanings || {}, mq = new Set((n.meaning || {}).qual || []), mo = new Set((n.meaning || {}).owner || []);
    const labels = t.labels || {}, means = t.means || {};
    const pretty = l => l ? (l.charAt(0) + l.slice(1).toLowerCase()).replace(/\b(lucia|jason)\b/g, w => w[0].toUpperCase() + w.slice(1)) : '';
    const prot = new Set((t.protected[MONEY_GROUP] || []).map(String));
    const rows = [];
    for (const g of t.groups) {
      const vary = new Set(g.varies);
      for (let r = 0; r < g.value.length; r++) {
        const b = g.base[r], q = g.qual[r], desc = !n.base[b] && bm[b];
        const name = desc ? bm[b] + (qn(q) ? ` (${qn(q)})` : '') : bn(b) + (qn(q) ? '.' + qn(q) : '');
        const meaning = !!desc || (!n.qual[q] && mq.has(q)) || mo.has(g.owner[r]);
        const game = pretty(labels[`${g.key}:${r}`]);
        rows.push({g: g.key, type: g.type, r, b: g.base[r], q: g.qual[r], o: g.owner[r], v: g.value[r], vary: vary.has(r),
          named: !!(n.base[b] || n.qual[q] || game || desc), meaning, game, name, means: means[`${g.key}:${r}`], owner: on(g.owner[r]), qlab: n.qual[g.qual[r]] ? ql[g.qual[r]] || '' : '',
          locked: g.key === MONEY_GROUP && prot.has(String(g.base[r])), text: (game + ' ' + name + ' ' + (ql[g.qual[r]] || '') + ' ' + on(g.owner[r]) + ' ' + (n.owner[g.owner[r]] || '') + ' ' + (means[`${g.key}:${r}`]?.text || '') + ` #${g.base[r]} #${g.qual[r]}`).toLowerCase()});
      }
    }
    rows.sort((a, b) => (!!b.game - !!a.game) || (b.named - a.named) || (a.game || a.name).localeCompare(b.game || b.name) || a.b - b.b || a.q - b.q || a.o - b.o);
    return (t.index = rows);
  }

  function filteredStats(file) {
    const f = S.find;
    const words = f.q.toLowerCase().split(/\s+/).filter(Boolean);
    return statIndex(file).filter(x => (!f.varies || x.vary) && (!f.named || x.named) && (!f.game || x.game) && words.every(w => x.text.includes(w)));
  }

  function panelAll(s) {
    const f = S.find;
    return `<div class="section-head"><h2>All stats</h2>${riskTag('danger')}
        <p>Every stat in this save, ${nf.format(statIndex(s.file).length)} in all. Stats the game shows on its stats screens use the game’s own wording; other names were matched by their hash and are very likely right. Where the real name is still unknown but the saves show what a stat holds, it gets a plain description in italics. The rest are shown as numbers.
        Stats the game uses usually change between your saves, so that filter is on by default. Change one thing at a time.</p></div>
      <div class="finder"><span class="search">${ic('search')}<input type="search" placeholder="Search, for example kills, time running, or #103" value="${esc(f.q)}" data-find="q" aria-label="Search stats"></span>
        <label class="toggle"><input type="checkbox" role="switch" data-find="varies" ${f.varies ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Only stats that change between my saves</label>
        <label class="toggle"><input type="checkbox" role="switch" data-find="named" ${f.named ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Only named stats</label>
        <label class="toggle"><input type="checkbox" role="switch" data-find="game" ${f.game ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Only stats the game shows</label></div>
      <div id="allrows">${allRows(s)}</div>`;
  }

  function allRows(s) {
    const list = filteredStats(s.file);
    const shown = list.slice(0, S.find.limit);
    if (!list.length) return '<div class="empty">No stats match. Clear the search or turn off a filter.</div>';
    return `<table class="raw"><thead><tr><th>Stat</th><th>Whose</th><th>Type</th><th>Value</th></tr></thead><tbody>${shown.map(x => {
      const dr = draftOf(s.file).stats[`${x.g}:${x.r}`];
      const lid = 'st-' + x.g.replace(/[^\w-]/g, '') + '-' + x.r;
      const attrs = `data-edit="stat" data-key="${esc(x.g)}:${x.r}" data-group="${esc(x.g)}" data-row="${x.r}" data-base="${x.b}" data-qual="${x.q}" data-owner="${x.o}" data-label="${esc(x.name + ' (' + x.owner + ')')}"`;
      let input;
      if (x.locked) input = `<span class="lock">${esc(fmtRaw(x.v, x.type))}, managed by the Money tab</span>`;
      else if (x.type === 'bool') input = `<label class="toggle"><input type="checkbox" ${attrs} data-type="bool" data-unit="flag" data-orig="${x.v ? 1 : 0}" ${(dr ? dr.newValue : x.v) ? 'checked' : ''}><span class="track" aria-hidden="true"></span> ${(dr ? dr.newValue : x.v) ? 'true' : 'false'}</label>`;
      else input = `<input type="number" ${attrs} data-type="${x.type === 'float' ? 'float' : 'int'}" data-unit="${x.type === 'float' ? 'raw-float' : 'count'}" min="0" max="${capOf(x)}" step="${x.type === 'float' ? 'any' : 1}"
        data-init="${esc(String(x.v))}" data-orig="${esc(JSON.stringify(x.v))}" value="${esc(String(dr ? dr.newValue : x.v))}" aria-labelledby="${lid}">`;
      return `<tr class="${dr ? 'changed' : ''}"><td class="key${x.meaning && !x.game ? ' described' : ''}"><span id="${lid}">${esc(x.game || x.name)}</span><small>${x.game ? esc(x.name) + ', ' : x.qlab ? esc(x.qlab) + ', ' : ''}${x.meaning && !x.game ? 'real name unknown, described from how it behaves in saves, ' : ''}#${x.b}${x.q ? ' / #' + x.q : ''}</small></td><td>${esc(x.owner)}</td><td>${esc(x.type)}${x.type === 'bool' ? '' : `<small>up to ${esc(compact.format(capOf(x)))}</small>`}</td><td>${input}${x.means ? `<small class="means">${esc(x.means.kind)}: ${esc(x.means.text)}</small>` : ''}</td></tr>`;
    }).join('')}</tbody></table>${list.length > shown.length ? `<div class="more"><button class="btn small" data-act="more">Show more (${nf.format(list.length - shown.length)} left)</button></div>` : ''}`;
  }

  const fmtRaw = (v, t) => t === 'float' ? nf2.format(v) : nf.format(v);
  const compact = new Intl.NumberFormat('en', {notation: 'compact', maximumFractionDigits: 1});
  // All stats: a cap far below where a counter could overflow as the game keeps adding to it (the meaning of most of
  // these stats is unknown, so this guards against the worst breakage, not against every bad value)
  const SAFE_MAX = {int64: 999999999999, int32: 9999999, u32: 9999999, int16: 9999, u8: 99, float: 999999999};
  // a stat already holding more than the cap isn't a simple counter (often an id or a set of flags): keep the type's range
  const capOf = x => Math.abs(x.v) > (SAFE_MAX[x.type] ?? Infinity) ? TYPE_MAX[x.type] : (SAFE_MAX[x.type] ?? TYPE_MAX[x.type]);

  // featured stats: the reasonable max in the units the field shows, and in words
  const maxShown = f => f.unit === 'ms' ? Math.floor(f.max / 3600000) : f.unit === 'distance' ? Math.floor(f.max / 1000) : f.max;
  function maxText(f) {
    if (f.max == null) return '';
    const n = nf.format(maxShown(f));
    const shown = f.unit === 'percent' ? `${n}%` : f.unit === 'ms' ? `${n} hours` : f.unit === 'distance' ? `${n} km` : f.unit === 'money' ? `$${n}` : n;
    return `Max ${shown}${f.maxWhy ? ', ' + f.maxWhy : ''}.`;
  }

  // ---- trophies
  // ---- completion: the game's own 100% checklist, line by line, with what can be picked for each
  // how a checklist line is completed here: [kind, feature or key, line key]
  const LINE_PICK = {
    bankjobs: ['rob', 'robberies', 'bankjobs'], paydayloans: ['rob', 'robberies', 'paydayloans'], smashngrabs: ['rob', 'robberies', 'smashngrabs'],
    stickups: ['rob', 'robberies', 'stickups'], vaults: ['rob', 'robberies', 'vaults'], narcotics: ['rob', 'fencing', 'narcotics'],
    jewelry: ['rob', 'fencing', 'jewelry'], markedbills: ['rob', 'fencing', 'markedbills'], vehiclesfenced: ['rob', 'fencing', 'vehicles'],
    cardsets: ['coll', 'cards'], magazines: ['coll', 'magazines'], styles: ['coll', 'watches'],
    meditation: ['feat', 'activities'], hoops: ['feat', 'hoops'], vehicles: ['feat', 'vehicles'], challenges: ['feat', 'challenges'],
    animals: ['comp', 'animals'], weapons: ['comp', 'weapons'], stunts: ['stunts'],
    races: ['act', 'races'], racechallenges: ['act', 'racechallenges'], shootingranges: ['act', 'shootingranges'], videogames: ['act', 'videogames'],
    pool: ['act', 'pool'], minigolf: ['act', 'minigolf'], drones: ['act', 'drones'], bret: ['act', 'bret']};
  // why the other lines have to be played
  const LINE_WHY = {
    story: 'Play the missions.', optionaltasks: 'Play them. The game records a task only once it’s played.',
    gangs: 'Play them. A clear is written in three places and hands out its own weapons, vehicles and safes.',
    kenton: 'Not possible yet: no save has a finished set to copy.', waink: 'Not possible yet: the save doesn’t show which locations they are.',
    underwater: 'Not possible yet: the save doesn’t show which discoveries they are.',
    flamingos_or_playlists_1: 'Cocaine flamingos can be tried as an experiment below. Playlists aren’t possible yet.',
    flamingos_or_playlists_2: 'Cocaine flamingos can be tried as an experiment below. Playlists aren’t possible yet.'};
  const EXP_LINES = new Set(['bret']);                                         // lines only offered as experiments
  const TESTED_LINES = new Set(['narcotics', 'jewelry', 'markedbills', 'vehiclesfenced', 'meditation']);   // seen in the game's stats after a PS5 test
  const EXP_COLL = ['bookswaps', 'magazinestyles', 'flamingos'];               // collectibles only offered as experiments
  const FEAT_ALL = {discovery: {categories: 'all'}, gyms: {gyms: 'all'}, activities: {spots: 'all', character: 'lucia'},
    hoops: {hoops: 'all', scored: true, county_counters: 'update'}, vehicles: {count: 'min'}, challenges: {categories: 'all'}};
  // the game's checklist lines are in capitals: shown in sentence case, keeping the names that have their own spelling
  const sentence = t => {
    const x = String(t || ''), letters = x.replace(/[^A-Za-z]/g, ''), caps = letters.replace(/[^A-Z]/g, '').length;
    if (!letters || caps / letters.length < .7) return x;
    return (x.charAt(0) + x.slice(1).toLowerCase()).replace(/\bwaink\b/i, 'WAiNK').replace(/\bbret's\b/i, 'Bret’s').replace(/\bkenton\b/i, 'Kenton');
  };

  function pickRob(file, feat, key, on) {
    const d = draftOf(file).completion, cur = new Set(d[feat]?.lines || []);
    if (on) cur.add(key); else cur.delete(key);
    if (cur.size) d[feat] = feat === 'robberies' ? {lines: [...cur], vaults: 'large'} : {lines: [...cur], character: 'lucia'}; else delete d[feat];
  }
  function pickColl(file, key, on) {
    const d = draftOf(file).completion, cur = new Set(d.collectibles?.categories || []);
    if (on) cur.add(key); else cur.delete(key);
    const exp = [...cur].filter(k => EXP_COLL.includes(k));
    if (cur.size) d.collectibles = {categories: [...cur], card_items: 'skip', watch_items: 'skip', ...(exp.length ? {experimental: exp} : {})};
    else delete d.collectibles;
  }
  function pickAct(file, key, on) {
    const d = draftOf(file).completion, lines = S.comp[file].activities2?.lines || [], cur = new Set(d.activities2?.lines || []);
    if (on) cur.add(key); else cur.delete(key);
    if (cur.size) {
      const level = {};
      for (const k of cur) level[k] = (lines.find(l => l.key === k) || {}).confidence === 'verified' ? 'full' : 'counter';
      d.activities2 = {lines: [...cur], level, unverified_ok: cur.has('bret')};
    } else delete d.activities2;
  }
  function pickComp(file, group, on) {
    const d = draftOf(file).completion, g = new Set(d.compendium?.groups || []);
    if (on) g.add(group); else g.delete(group);
    if (g.size) d.compendium = {groups: [...g]}; else delete d.compendium;
  }
  function pickFeat(file, feat, on) {
    const d = draftOf(file).completion;
    if (on) d[feat] = JSON.parse(JSON.stringify(FEAT_ALL[feat])); else delete d[feat];
  }
  const openStunts = file => (S.comp[file].stunts?.groups || []).filter(g => g.done < g.count).map(g => g.id);

  function linePicked(file, key) {
    const d = draftOf(file).completion, p = LINE_PICK[key];
    if (!p) return false;
    if (p[0] === 'rob') return !!d[p[1]]?.lines?.includes(p[2]);
    if (p[0] === 'coll') return !!d.collectibles?.categories?.includes(p[1]);
    if (p[0] === 'act') return !!d.activities2?.lines?.includes(p[1]);
    if (p[0] === 'comp') return !!d.compendium?.groups?.includes(p[1]);
    if (p[0] === 'feat') return p[1] === 'challenges' ? d.challenges?.categories === 'all' : !!d[p[1]];
    return (S.stuntSel[file] || new Set()).size > 0;
  }
  // a line whose part of the save couldn't be read can't be picked
  const lineReady = (file, key) => {
    const p = LINE_PICK[key], C = S.comp[file];
    if (!p) return false;
    const need = {rob: p[1], coll: 'collectibles', act: 'activities2', comp: 'compendium', stunts: 'stunts'}[p[0]] || p[1];
    return !!C[need];
  };

  function setLine(file, key, on) {
    const p = LINE_PICK[key];
    if (!p || !lineReady(file, key)) return;
    if (p[0] === 'rob') pickRob(file, p[1], p[2], on);
    else if (p[0] === 'coll') pickColl(file, p[1], on);
    else if (p[0] === 'act') pickAct(file, p[1], on);
    else if (p[0] === 'comp') pickComp(file, p[1], on);
    else if (p[0] === 'feat') pickFeat(file, p[1], on);
  }

  // every line that can be done, plus the extras that go with them (map discoveries, gyms, convenience stores);
  // experimental parts only when asked for
  async function pickEverything(file, withExp) {
    const C = S.comp[file], lines = C.checklist?.lines || [];
    for (const l of lines) {
      const p = LINE_PICK[l.key];
      if (!p || p[0] === 'stunts' || l.done || (l.percent ?? 0) >= 100 || (EXP_LINES.has(l.key) && !withExp)) continue;
      setLine(file, l.key, true);
    }
    if (C.discovery?.categories?.some(x => x.kind === 'place' && x.state !== 'complete')) pickFeat(file, 'discovery', true);
    if (C.gyms?.gyms?.some(g => !g.owned)) pickFeat(file, 'gyms', true);
    if (C.robberies?.lines?.some(l => l.key === 'convenience' && !l.done)) pickRob(file, 'robberies', 'convenience', true);
    if (C.collectibles) for (const k of EXP_COLL) pickColl(file, k, !!withExp && (C.collectibles.categories || []).some(c => c.key === k && c.found < c.entries));
    if (withExp && C.activities2?.lines?.some(l => l.key === 'bret' && !l.done_line && l.counter < l.of)) pickAct(file, 'bret', true);
    const st = C.stunts ? openStunts(file) : [];
    if (st.length) await setStunts(file, st);
    else { S.mainKey = ''; renderMain(); renderPending(); renderCounts(); }
  }
  // Clear picks: the checklist's picks; the cheats pick has its own Undo
  async function clearPicks(file) {
    const d = draftOf(file), cheats = d.completion?.cheats;
    d.completion = cheats ? {cheats} : {};
    await setStunts(file, []);
  }

  // the checklist as it would be after the picks so far, worked out by the app (nothing is written)
  function schedulePreview(file) {
    const P = S.preview[file] || (S.preview[file] = {});
    const d = draftOf(file);
    const mp = missionPayload(d.missions, true);   // preview only (nothing written to disk)
    const body = {file, stats: Object.values(d.stats), completion: checklistPicks(d.completion), guns: d.guns || {}, ...(mp ? {missions: mp} : {})};
    const sig = JSON.stringify(body);
    if (sig === P.want) return;
    P.want = sig;
    clearTimeout(P.t);
    if (!Object.keys(body.completion).length && !Object.keys(d.stats).length && !gunCount(d.guns) && !mp) { P.data = null; P.sig = sig; P.busy = false; return; }
    P.busy = true;
    P.t = setTimeout(async () => {
      let data;
      try { data = await api('/api/preview', body); } catch (e) { data = {ok: false, failed: [], detail: e.code}; }
      if (P.want !== sig) return;                  // a newer pick is on its way
      P.data = data; P.sig = sig; P.busy = false;
      if (S.tab === 'completion' && S.slot === file) { S.mainKey = ''; renderMain(); }
    }, 500);
  }

  function compSummary(s) {
    const C = S.comp[s.file], ck = C.checklist, P = S.preview[s.file] || {}, d = draftOf(s.file);
    const now = ck?.overall ? (ck.overall.stored ?? ck.overall.computed) : null;
    const picks = partCount(d.completion) + ((S.stuntSel[s.file]?.size) ? 1 : 0);      // the cheats change no 100% line
    const hasAny = !!(picks || Object.keys(d.stats || {}).length || gunCount(d.guns) || missionCount(d.missions));
    const ready = P.data?.ok && !P.busy;
    const after = hasAny && ready ? (d.completion?.postStory100 ? (P.data.overall.stored ?? P.data.overall.computed) : P.data.overall.computed) : null;
    const pct = v => v == null ? '–' : `${nf2.format(v)}%`;
    const w = v => `${Math.max(0, Math.min(100, v || 0))}%`;
    const failed = P.data && !P.data.ok && !P.busy ? (P.data.failed || []) : [];
    const exp = !!S.compExp[s.file];
    const safeOn = !!d.completion?.postStory100;
    const locks = ck?.storyLockedSections || [];
    return `<div class="comp-summary">
        <div class="safe-mode-card${safeOn ? ' is-on' : ''}">
          <div class="safe-mode-head">
            <div class="safe-mode-title">
              <span class="chip">Safe Default</span>
              <h3>Post-Story 100% Checklist Only</h3>
            </div>
            <div class="row">
              <button class="btn ${safeOn ? '' : 'primary'}" data-act="post-story-100" aria-pressed="${safeOn}">${ic(safeOn ? 'check-circle' : 'lock')}${safeOn ? 'Queued (click to undo)' : 'Post-Story 100% Checklist Only'}</button>
              <button class="btn small quiet" data-act="tab" data-tab="missions">${ic('flag')}Advanced Mission Repair</button>
            </div>
          </div>
          <p class="note">Completes only non-story 100% progression (Strangers &amp; Freaks optional tasks at 102/100, hobbies &amp; pastimes, collectibles, stunts, robberies, fencing, challenges, compendium, and random events) and sets the pause-menu completion counter to <strong>100.0%</strong> with the 1-ULP precision fix. Strictly locks all main story chapter flags, ending branch flags, character survival states, and <code>NonInteractiveEvents (0xf3401149)</code> so departed character icons (like Raul after Sunset) never reappear.</p>
          ${locks.length ? `<ul class="lock-pills" aria-label="Strictly locked story sections">${locks.map(x => `<li class="${x.present ? 'present' : ''}" data-no-i18n>${ic('lock')}${esc(x.name)} (0x${esc(x.hash)})</li>`).join('')}</ul>` : ''}
        </div>
        <div class="nums">
          <div><span class="lbl">100% completion now</span><span class="big">${pct(now)}</span></div>
          <div class="after${hasAny ? '' : ' muted'}"><span class="lbl">After your picks</span><span class="big">${!hasAny ? '–' : P.busy ? '…' : pct(after)}</span>
            ${hasAny && P.busy ? '<span class="lbl">Working it out</span>' : ''}</div>
        </div>
        <div class="meter" role="img" aria-label="${now == null ? '' : `${nf2.format(now)}% now${after != null ? `, ${nf2.format(after)}% after your picks` : ''}`}">
          <span class="now" style="width:${w(now)}"></span>${after != null && after > now ? `<span class="gain" style="inset-inline-start:${w(now)};width:${w(after - now)}"></span>` : ''}</div>
        <div class="row">
          <button class="btn" data-act="pick-all">Pick individual lines</button>
          ${picks ? '<button class="btn" data-act="pick-none">Clear picks</button>' : ''}
          <label class="toggle small"><input type="checkbox" role="switch" data-act="pick-exp" ${exp ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Include experiments (Bret’s decks, book swaps, magazine styles, cocaine flamingos)</label>
        </div>
        ${failed.length ? `<div class="callout danger">These picks don’t work on this save, so saving would fail: ${failed.map(esc).join(', ')}. Undo them, or reload the save.</div>` : ''}
        <p class="note">Each pick marks things found and completed the way the game records them, sets the counters to match, and works the 100% figure out again. Prize money, rewards and trophies aren’t given.</p>
      </div>`;
  }

  function lineRow(s, l, a) {
    const money = l.of != null && l.of >= 1000;
    const fmt = (v, of) => of == null ? (typeof v === 'number' ? nf2.format(v) + '%' : '') : money ? `$${nf.format(v)} of $${nf.format(of)}` : `${nf.format(v)} of ${nf.format(of)}`;
    const p = LINE_PICK[l.key], picked = linePicked(s.file, l.key), exp = EXP_LINES.has(l.key);
    const full = l.done || (l.percent ?? 0) >= 100;
    let act;
    if (full) act = '<span class="done-mark">Done</span>';
    else if (!p) act = `<span class="why">${esc(LINE_WHY[l.key] || 'Not possible from the save yet.')}</span>`;
    else if (!lineReady(s.file, l.key)) act = '<span class="why">This part of the save can’t be read yet.</span>';
    else act = `<button class="btn small pick${picked ? ' on' : ''}" data-act="line-pick" data-line="${esc(l.key)}" aria-pressed="${picked}">${picked ? 'Picked' : exp ? 'Try it' : 'Complete'}</button>${exp ? '<small>Experiment</small>' : TESTED_LINES.has(l.key) ? '<small class="tested">Tested on PS5</small>' : ''}`;
    const moved = a && a.value !== l.value;
    const pctNow = Math.max(0, Math.min(100, l.percent ?? 0)), pctAfter = moved ? Math.max(0, Math.min(100, a.percent ?? 0)) : pctNow;
    return `<tr class="${picked ? 'picked' : ''}${full ? ' full' : ''}">
        <td class="key">${esc(sentence(l.label))}${l.grade === 'partial' ? '<small>Only part of this can be done here.</small>' : ''}
          <span class="mini" aria-hidden="true"><span style="width:${pctNow}%"></span>${pctAfter > pctNow ? `<span class="add" style="inset-inline-start:${pctNow}%;width:${pctAfter - pctNow}%"></span>` : ''}</span></td>
        <td class="num">${fmt(l.value, l.of)}${moved ? `<small class="after">${fmt(a.value, a.of)} after</small>` : ''}</td>
        <td class="num">${l.weight}%</td><td class="act">${act}</td></tr>`;
  }

  function checklistSections(s) {
    const C = S.comp[s.file], ck = C.checklist, P = S.preview[s.file] || {};
    if (!ck?.lines) return '<div class="callout danger">This save’s 100% checklist can’t be read, so the lines below can’t be shown. The parts further down still work.</div>';
    const after = P.data?.ok && !P.busy ? Object.fromEntries(P.data.lines.map(l => [l.key, l])) : {};
    const secs = [...new Set(ck.lines.map(l => l.section))];
    return secs.map(sec => {
      const lines = ck.lines.filter(l => l.section === sec);
      const done = lines.filter(l => l.done || (l.percent ?? 0) >= 100).length;
      return `<div class="group"><div class="section-head"><h3>${esc(sentence(sec).replace(' & ', ' and '))}</h3><span class="note">${done} of ${lines.length} lines done</span></div>
        <table class="raw ck"><thead><tr><th>Line</th><th class="num">In this save</th><th class="num">Worth</th><th><span class="vh">Complete</span></th></tr></thead>
          <tbody>${lines.map(l => lineRow(s, l, after[l.key])).join('')}</tbody></table></div>`;
    }).join('');
  }

  function stuntGroups(s) {
    const c = S.comp[s.file].stunts;
    if (!c) return '';
    const sel = S.stuntSel[s.file] || new Set();
    const row = g => {
      const marked = sel.has(g.id), all = g.done >= g.count;
      return `<div class="field"><div class="name">${esc(g.label)}<span class="help">${nf.format(g.done)} of ${nf.format(g.count)} done in this save${g.gameTotal !== g.count ? ` (the game has ${nf.format(g.gameTotal)})` : ''}.</span></div>
        <div class="inputs">${marked ? `<span class="note">Marked done. Save edits to apply it.</span> <button class="btn small" data-act="stunts-undo" data-group="${g.id}">Undo</button>`
          : `<button class="btn small" data-act="stunts" data-group="${g.id}" ${all ? 'disabled' : ''}>${all ? 'All done' : 'Mark all done'}</button>`}</div></div>`;
    };
    const left = c.groups.filter(g => g.done < g.count && !sel.has(g.id)).length;
    return `<div class="group"><div class="section-head"><h3>Stunts</h3>${left > 1 ? '<button class="btn small" data-act="stunts" data-group="all">Mark every stunt done</button>' : ''}
        <p>The 100% checklist needs any ${nf.format(c.for100)} of the game’s 397 stunts. Unique stunts done in this save: ${c.uniqueTotal == null ? 'unknown' : nf.format(c.uniqueTotal)}. Under-the-bridge flights and knife flights can’t be told apart in the save, so they’re marked together.</p></div>
        <div class="fields">${c.groups.map(row).join('')}</div></div>`;
  }

  function panelCompletion(s) {
    const C = S.comp[s.file];
    const missing = Object.keys(C.errors || {});
    schedulePreview(s.file);
    return `<div class="section-head"><h2>Completion</h2>${riskTag('caution')}
        <p>The game’s own 100% checklist for this save. Pick the lines to complete, or pick everything at once, and the figure it would reach shows before you save.</p></div>
      ${compSummary(s)}
      ${missing.length ? `<div class="callout">Some parts can’t be read in this save yet, usually because it’s early in the story: ${missing.map(esc).join(', ')}. Everything else works.</div>` : ''}
      ${checklistSections(s)}
      <details class="more-opts" data-keep="compMore" ${S.keep.compMore ? 'open' : ''}><summary>Every option, part by part</summary>
        <p class="note">The same edits in finer steps, plus extras the checklist doesn’t count: map discoveries, gym memberships, convenience-store robberies, single challenge categories, and the experiments.</p>
        ${stuntGroups(s)}${compParts(s)}</details>
      <details class="more-opts" data-keep="compCheats" ${S.keep.compCheats ? 'open' : ''}><summary>Cheats</summary>${cheatParts(s)}</details>
      <details class="more-opts" data-keep="compLeft" ${S.keep.compLeft ? 'open' : ''}><summary>What’s left to play in the game</summary>${leftToPlay(s) || '<p class="note">Not available for this save.</p>'}</details>`;
  }

  // ---- cheats: GTA VI's 61 story cheats (challenges.read_cheats; engine/cheatdata.py is EizoVoid's mapping from
  // GTA-VI-61-CheatCodes-Unlocker, whose author tested the unlock on a PS5). One pick unlocks them all the way the game
  // unlocks one ({cheats: 'all'}); the option also sets the story marker, which lets them be used before the ending
  // (story_flag, offered only while the save's marker isn't set). What the save has already isn't a change. The names
  // are the game's own, never translated; each cheat's buttons are drawn as D-pad arrows.
  const DPAD = {UP: ['dpad-up', 'Up'], DOWN: ['dpad-down', 'Down'], LEFT: ['dpad-left', 'Left'], RIGHT: ['dpad-right', 'Right']};
  // the presses in order, each an arrow in a key cap with its word for screen readers. The arrows point where the pad
  // does, so they're never mirrored, also right to left (where the presses read from the right, like any list)
  const dpad = buttons => `<ol class="dpad">${(buttons || []).filter(b => DPAD[b]).map(b => `<li>${ic(DPAD[b][0])}<span class="vh">${DPAD[b][1]}</span></li>`).join('')}</ol>`;
  function cheatParts(s) {
    const C = S.comp[s.file].cheats, p = draftOf(s.file).completion.cheats;
    if (!C) return '<p class="note">This part of the save can’t be read yet.</p>';
    if (C.problem) return `<div class="callout">${esc(ERR['save_' + C.problem] || ERR.save_layout_changed)}</div>`;
    const n = C.cheats.length, all = p?.cheats === 'all', has = C.cheats.every(c => c.unlocked && c.trackerDone);
    const act = all && !has ? '<span class="note">Will be unlocked. Save edits to apply it.</span> <button class="btn small" data-act="cheats-undo">Undo</button>'
      : `<button class="btn" data-act="cheats-add" ${has ? 'disabled' : ''}>${has ? 'All unlocked' : `Unlock all ${n} cheats`}</button>`;
    const flag = C.storyFlag?.set ? '' : `<div class="cheat-opt"><label class="toggle small"><input type="checkbox" role="switch" id="cheat-flag" aria-describedby="cheat-flag-help" ${p?.story_flag ? 'checked' : ''}><span class="track" aria-hidden="true"></span> Let me use them before the story ends</label>
        <p class="help" id="cheat-flag-help">This also turns on a flag the game uses after the ending, so some menus meant for after the story may show early.</p></div>`;
    const card = c => `<li class="cheat"><div class="cheat-top"><span class="nm" data-no-i18n>${esc(c.name)}</span>${c.unlocked ? '<span class="done-mark">Unlocked</span>' : all ? '<span class="will">Will be unlocked</span>' : ''}</div>
      ${c.effect ? `<p class="fx">${esc(c.effect)}</p>` : ''}${dpad(c.buttons)}${c.condition ? `<p class="cond"><b>To unlock:</b> ${esc(c.condition)}</p>` : ''}</li>`;
    return `<div class="group cheats-part"><div class="section-head"><h3>Cheat unlocks</h3>${riskTag('caution')}
        <p>Unlocks the story cheats as if you had met each one’s condition in the game. EizoVoid tested the same edit on a PS5. ${nf.format(C.unlocked)} of ${nf.format(n)} are unlocked in this save. The game has one more, Super Jump, that can’t be unlocked here yet.</p></div>
      <div class="cheat-acts"><div class="row">${act}</div>${flag}</div>
      <div class="callout">Using a cheat in the game turns off trophies and saving for the rest of that session. The game warns about this when you use one. Unlocking a cheat here doesn’t use it.</div>
      <p class="note cheat-how">To use a cheat, press up on the D-pad to take out the phone, then hold L1 and R1 and press its buttons.</p>
      <ul class="cheat-list">${C.cheats.map(card).join('')}</ul></div>`;
  }
  // the story option: on its own it changes only the marker ({cheats: []}); with Unlock all it goes along. Nothing else
  // on the page shows it, so the switch keeps its place and lights up without a new render
  function onCheatFlag(el) {
    const s = slotOf(S.slot);
    if (!s) return;
    const d = draftOf(s.file).completion, all = d.cheats?.cheats === 'all';
    if (el.checked) d.cheats = {cheats: all ? 'all' : [], story_flag: true};
    else if (all) d.cheats = {cheats: 'all'};
    else delete d.cheats;
    renderPending(); renderCounts();
  }
  // the cheats pick in the review list, a line for each part that changes the save (the older {trackers} pick as before)
  function cheatReview(p, C) {
    if (p?.trackers) return [{label: 'Cheat trackers', value: '', newValue: `${p.trackers === 'all' ? 'all' : p.trackers.length} completed`}];
    const [unlock, flag] = cheatPick(p, C), known = !!(C && !C.problem && C.cheats?.length), n = known ? C.cheats.length : 61;
    return [unlock && (p.cheats === 'all' ? {label: `Cheats: ${n} unlocked`, value: known ? C.unlocked : '', newValue: n} : {label: 'Cheats to unlock', value: '', newValue: p.cheats.length}),
      flag && {label: 'Cheats usable before the ending', value: false, newValue: true}].filter(Boolean);
  }

  function compParts(s) {
    const C = S.comp[s.file], d = draftOf(s.file).completion;
    const pending = (k, text) => `<span class="note">${esc(text)} Save edits to apply it.</span> <button class="btn small" data-act="comp-undo" data-feature="${k}">Undo</button>`;
    // compendium: animals and weapons (base model vehicles are handled below in Vehicle compendium)
    const types = (C.compendium?.types || []).filter(t => t.group === 'animals' || t.group === 'weapons');
    const cg = new Set(d.compendium?.groups || []);
    const comp = !C.compendium ? '' : `<div class="group"><div class="section-head"><h3>Compendium</h3><p>Marks animals and verified weapons as discovered in the game’s compendium, with the counters and 100% checklist rows that go with them. Base model vehicles are handled in Vehicle compendium below.</p></div>
      <div class="fields">${types.map(t => {
        const total = t.group === 'weapons' && t.seenCandidates != null ? t.seenCandidates : t.candidates;
        const done = t.group === 'weapons' && t.missingSeen != null ? t.missingSeen === 0 : t.discovered >= total;
        return `<div class="field"><div class="name">${t.group === 'animals' ? 'Animals' : 'Weapons'}<span class="help">${nf.format(t.discovered)} of ${nf.format(total)} discovered in this save.</span></div>
        <div class="inputs">${cg.has(t.group) ? pending('compendium:' + t.group, 'Will be marked discovered.') : `<button class="btn small" data-act="comp-add" data-feature="compendium" data-value="${t.group}" ${done ? 'disabled' : ''}>${done ? 'All discovered' : 'Mark all discovered'}</button>`}</div></div>`;
      }).join('')}</div></div>`;
    // map discoveries: shop and place categories
    const places = (C.discovery?.categories || []).filter(x => x.kind === 'place');
    const placeDone = places.filter(x => x.state === 'complete').length;
    const disc = !C.discovery ? '' : `<div class="group"><div class="section-head"><h3>Map discoveries</h3>${riskTag('tested')}<p>Shops and places on the map, by kind: ${nf.format(placeDone)} of ${nf.format(places.length)} kinds fully discovered. Completing a kind marks all its locations discovered, the way the game records a finished kind. Stunt and gang locations aren’t touched here.</p></div>
      <div class="fields"><div class="field"><div class="name">Every shop and place<span class="help">${places.some(x => x.state !== 'complete') ? `<span data-no-i18n>${places.filter(x => x.state !== 'complete').map(x => `${esc(x.label)} ${x.found}/${x.locations}`).join(', ')}</span>` : 'All done.'}</span></div>
        <div class="inputs">${d.discovery ? pending('discovery', 'Will be discovered.') : `<button class="btn small" data-act="comp-add" data-feature="discovery" data-value="all" ${placeDone >= places.length ? 'disabled' : ''}>${placeDone >= places.length ? 'All discovered' : 'Discover all'}</button>`}</div></div></div></div>`;
    // challenges by category
    const cats = C.challenges?.categories || [];
    const chosen = d.challenges ? (d.challenges.categories === 'all' ? new Set(cats.map(x => x.key)) : new Set(d.challenges.categories)) : new Set();
    const chal = !C.challenges ? '' : `<div class="group"><div class="section-head"><h3>Challenges</h3>${cats.some(x => x.done < x.of && !chosen.has(x.key)) ? '<button class="btn small" data-act="comp-add" data-feature="challenges" data-value="all">Complete every challenge</button>' : ''}
        <p>The 100% checklist needs 70 of the game’s 80 challenges. Completed in this save: ${nf.format(C.challenges?.done ?? 0)}. Completing one sets it done and moves its counters; rewards the game hands out itself, such as vehicles, may not unlock.</p></div>
      <div class="fields">${cats.map(x => `<div class="field"><div class="name">${esc(x.label)}<span class="help">${x.done} of ${x.of} completed.</span></div>
        <div class="inputs">${chosen.has(x.key) ? pending('challenges:' + x.key, 'Will be completed.') : `<button class="btn small" data-act="comp-add" data-feature="challenges" data-value="${x.key}" ${x.done >= x.of ? 'disabled' : ''}>${x.done >= x.of ? 'All done' : 'Complete'}</button>`}</div></div>`).join('')}</div></div>`;
    // gym memberships
    const gyms = C.gyms?.gyms || [];
    const owned = gyms.filter(g => g.owned).length;
    const gymBox = !C.gyms ? '' : `<div class="group"><div class="section-head"><h3>Gym memberships</h3>${riskTag('tested')}<p>Owned in this save: ${owned} of ${gyms.length}. A membership is added the way the game adds one; the gyms marked “not seen yet” have never been bought in a real save, so their item IDs come from the game’s text.</p></div>
      <div class="fields"><div class="field"><div class="name">All gym memberships<span class="help">${gyms.map(g => `<span data-no-i18n>${esc(g.label)}</span>${g.owned ? ' <span>(owned)</span>' : g.grade !== 'confirmed' ? ' <span>(not seen yet)</span>' : ''}`).join(', ')}.</span></div>
        <div class="inputs">${d.gyms ? pending('gyms', 'Will be added.') : `<button class="btn small" data-act="comp-add" data-feature="gyms" data-value="all" ${owned >= gyms.length ? 'disabled' : ''}>${owned >= gyms.length ? 'All owned' : 'Add all'}</button>`}</div></div></div></div>`;
    // meditation spots
    const m = C.activities?.meditation;
    const med = !m ? '' : `<div class="group"><div class="section-head"><h3>Meditation spots</h3><p>The 100% checklist needs 15; the save has ${m.total} spots and ${m.done} are done. Completing them records a meditation at each spot, for Lucia, with the counters and the checklist row in step. Focus training rewards aren’t given.</p></div>
      <div class="fields"><div class="field"><div class="name">Every meditation spot<span class="help">${m.done} of ${m.total} done.</span></div>
        <div class="inputs">${d.activities ? pending('activities', 'Will be completed.') : `<button class="btn small" data-act="comp-add" data-feature="activities" data-value="all" ${m.done >= m.total ? 'disabled' : ''}>${m.done >= m.total ? 'All done' : 'Complete all'}</button>`}</div></div></div></div>`;
    return comp + disc + chal + gymBox + med + robberyParts(s) + activityParts(s) + collectibleParts(s);
  }

  // collectibles: the proven kinds, the experimental ones (no save has one to copy), and the ones that can't be written yet
  const COLL = {
    cards: ['Collectible cards', c => `All ${c.entries} cards in their 18 sets (the checklist needs 15); ${c.found} found in this save. The cards don’t appear in Lucia’s pocket.`],
    magazines: ['Magazines, books and comics', c => `The ${c.entries} identified so far; ${c.found} found. They count toward MAGAZINES, BOOKS & COMICS (${c.line?.value ?? '?'} of ${c.line?.of ?? 30}).`],
    watches: ['Luxury watches', c => `All ${c.entries} watches, which count as discovered styles (${c.line?.value ?? '?'} of ${c.line?.of ?? 70}); ${c.found} found. The watches themselves aren’t added to the wardrobe.`],
    bookswaps: ['Book swaps (experimental)', c => `${c.entries} library book swaps that count toward magazines, books and comics. No save has one yet, so how the game records it is a best guess.`],
    magazinestyles: ['Magazine styles (experimental)', c => `${c.entries} tattoos, make-up looks and hairstyles from magazines that count as discovered styles. No save has one yet, and the store unlock they give may be stored elsewhere.`],
    flamingos: ['Cocaine flamingos (experimental)', c => `All ${c.entries} are identified, but no save has had one destroyed, so how the game records it is a best guess.`]};
  function collectibleParts(s) {
    const C = S.comp[s.file], d = draftOf(s.file).completion;
    if (!C.collectibles) return '';
    const cats = (C.collectibles.categories || []).filter(c => COLL[c.key] && (c.state === 'proven' || c.state === 'experimental'));
    const chosen = new Set(d.collectibles?.categories || []);
    const rows = cats.map(c => `<div class="field"><div class="name">${esc(COLL[c.key][0])}<span class="help">${COLL[c.key][1](c)}</span></div>
      <div class="inputs">${chosen.has(c.key) ? `<span class="note">Will be marked found. Save edits to apply it.</span> <button class="btn small" data-act="coll-undo" data-value="${c.key}">Undo</button>`
        : `<button class="btn small" data-act="coll-add" data-value="${c.key}" ${c.found >= c.entries ? 'disabled' : ''}>${c.found >= c.entries ? 'All found' : 'Mark found'}</button>`}</div></div>`).join('');
    const refused = (C.collectibles.categories || []).filter(c => c.state === 'refused').map(c => esc((c.label || c.key).charAt(0) + (c.label || c.key).slice(1).toLowerCase().replace('waink', 'WAiNK')));
    return `<div class="group"><div class="section-head"><h3>Collectibles</h3><p>Marked found the way the game records a pickup. Marking one found may stop it appearing in the world, so keep your backup until the PS5 shows it counted.</p></div>
      <div class="fields">${rows}</div>${refused.length ? `<p class="note">Not possible yet, because the save doesn’t show which entries they are or how the game records them: <span data-no-i18n>${refused.join(', ')}</span>.</p>` : ''}</div>`;
  }

  // activities, hoops and the vehicle compendium
  function activityParts(s) {
    const C = S.comp[s.file], d = draftOf(s.file).completion;
    const label = t => t.charAt(0) + t.slice(1).toLowerCase().replace(/bret's/, 'Bret’s');
    let acts = '', hoopBox = '', veh = '';
    if (C.activities2) {
      const chosen = new Set(d.activities2?.lines || []);
      const lines = C.activities2.lines;
      const open = lines.filter(l => !l.done_line && l.counter < l.of && !chosen.has(l.key) && l.key !== 'bret');
      const help = l => l.confidence === 'verified' ? 'Marks each one played.' : l.key === 'bret' ? 'Sets the count only: deck progress isn’t in the save.' : 'Sets the checklist count; the individual results aren’t written, since no save has one played to copy.';
      acts = `<div class="group"><div class="section-head"><h3>Activities</h3>${open.length > 1 ? '<button class="btn small" data-act="act-line" data-value="all">Complete all</button>' : ''}<p>Races, ranges, video games, pool, mini golf, drone trials and Bret’s target decks. Prize money, rewards and trophies for them aren’t given.</p></div>
        <div class="fields">${lines.map(l => `<div class="field"><div class="name">${esc(label(l.label))}<span class="help">${nf.format(l.counter)} of ${nf.format(l.of)}. ${help(l)}</span></div>
          <div class="inputs">${chosen.has(l.key) ? `<span class="note">Will be completed. Save edits to apply it.</span> <button class="btn small" data-act="act-line-undo" data-value="${l.key}">Undo</button>`
            : `<button class="btn small" data-act="act-line" data-value="${l.key}" ${l.counter >= l.of ? 'disabled' : ''}>${l.counter >= l.of ? 'Done' : 'Complete'}</button>`}</div></div>`).join('')}</div></div>`;
    }
    if (C.hoops) {
      const h = C.hoops, ht = h.countyTotals || {};
      hoopBox = `<div class="group"><div class="section-head"><h3>Basketball hoops</h3><p>The 100% checklist needs 90 of the game’s 100 hoops. Found ${h.found}, scored ${h.scored}. Every hoop is marked found and scored, with each county’s count (${Object.entries(ht).map(([k, v]) => `${esc(k)} ${v}`).join(', ')}, from the game’s own hoop numbers on public maps).</p></div>
        <div class="fields"><div class="field"><div class="name">Every hoop<span class="help">${h.scored} of ${h.total} scored.</span></div>
          <div class="inputs">${d.hoops ? `<span class="note">Will be scored. Save edits to apply it.</span> <button class="btn small" data-act="comp-undo" data-feature="hoops">Undo</button>` : `<button class="btn small" data-act="comp-add" data-feature="hoops" data-value="all" ${h.scored >= h.total ? 'disabled' : ''}>${h.scored >= h.total ? 'All scored' : 'Score all'}</button>`}</div></div></div></div>`;
    }
    if (C.vehicles) {
      const v = C.vehicles;
      veh = `<div class="group"><div class="section-head"><h3>Vehicle compendium</h3><p>BASE MODEL VEHICLES on the 100% checklist: ${v.checklist.value} of ${v.checklist.of}. Adds the vehicles still needed to the compendium, cars, bikes, boats and aircraft, each counted on its own page. Emergency, military, truck, transport, industrial and off-road vehicles aren’t added yet: the save doesn’t show for certain which page counts them.</p></div>
        <div class="fields"><div class="field vfield"><div class="name">Discover ${v.min ? v.min.adds : v.needed} more vehicles<span class="help">Reaches ${v.min ? v.min.reaches : v.checklist.value + v.needed} of ${v.checklist.of}, from ${v.candidates} candidates.</span></div>
          <div class="inputs">${d.vehicles ? `<span class="note">Will be discovered. Save edits to apply it.</span> <button class="btn small" data-act="comp-undo" data-feature="vehicles">Undo</button>` : `<button class="btn small" data-act="comp-add" data-feature="vehicles" data-value="min" ${!v.needed || !(v.min ? v.min.adds : v.candidates) ? 'disabled' : ''}>${!v.needed ? 'Done' : !(v.min ? v.min.adds : v.candidates) ? 'No candidates left' : 'Discover'}</button>`}</div>
          ${v.needed ? vehicleStrip(v) : ''}</div></div></div>`;
    }
    return acts + hoopBox + veh;
  }

  // the vehicles the compendium could still take, as pictures (those there is a picture of); the names are the game's
  function vehicleStrip(v) {
    const seen = new Set(), list = [];
    for (const p of v.pages || []) for (const c of p.candidates || []) {
      const x = ART.vehicles[c.model];
      if (x && !seen.has(c.model)) { seen.add(c.model); list.push(x); }
    }
    return list.length ? `<div class="vlist" role="region" tabindex="0" aria-label="Vehicle compendium"><ul class="vehicles">${list.map(x => `<li><img src="art/vehicles/${esc(x[1])}" width="${x[2]}" height="${x[3]}" alt="" loading="lazy" decoding="async"><span data-no-i18n>${esc(x[0])}</span></li>`).join('')}</ul></div>` : '';
  }

  // robberies and fencing: lines of the checklist, each marked as the game records it
  function robberyParts(s) {
    const C = S.comp[s.file], d = draftOf(s.file).completion;
    const fmtv = l => l.of >= 1000 ? `$${nf.format(l.value)} of $${nf.format(l.of)}` : `${nf.format(l.value)} of ${nf.format(l.of)}`;
    const part = (feat, title, intro, lines) => {
      const chosen = new Set(d[feat]?.lines || []);
      const open = lines.filter(l => !l.done && !chosen.has(l.key));
      return `<div class="group"><div class="section-head"><h3>${title}</h3>${open.length > 1 ? `<button class="btn small" data-act="comp-line" data-feature="${feat}" data-value="all">Complete all</button>` : ''}<p>${intro}</p></div>
        <div class="fields">${lines.map(l => `<div class="field"><div class="name">${esc(l.label.charAt(0) + l.label.slice(1).toLowerCase())}<span class="help">${fmtv(l)}${l.missing ? `, $${nf.format(l.missing)} to go` : ''}.</span></div>
          <div class="inputs">${chosen.has(l.key) ? `<span class="note">Will be completed. Save edits to apply it.</span> <button class="btn small" data-act="comp-line-undo" data-feature="${feat}" data-value="${l.key}">Undo</button>`
            : `<button class="btn small" data-act="comp-line" data-feature="${feat}" data-value="${l.key}" ${l.done ? 'disabled' : ''}>${l.done ? 'Done' : 'Complete'}</button>`}</div></div>`).join('')}</div></div>`;
    };
    return (C.robberies ? part('robberies', 'Robberies', 'Marks robbery locations fully hit the way the game records it, with the per-type counters and the checklist rows. No cash, goods or robbery counts are added. Vaults: the save doesn’t say which 8 banks have one, so the vaults of all 12 large banks are marked.', C.robberies.lines) : '')
      + (C.fencing ? part('fencing', 'Fencing', 'Records one sale per unfinished line, worth exactly what’s missing, to the fence the game uses most for it, as Lucia. The earnings totals that a real sale raises go up with it.', C.fencing.lines) : '');
  }

  // optional tasks and gang operations can't be completed by editing the save: show what's left to play
  function leftToPlay(s) {
    const C = S.comp[s.file], t = C.tasks, g = C.gangs;
    let tasks = '', gangs = '';
    if (t) {
      const np = (t.sideMissions || []).some(x => x.title) ? t.sideMissions.filter(x => !String(x.state || '').startsWith('done')) : (t.notPassed || []), titled = np.filter(x => x.title), untitled = np.length - titled.length;
      const taskList = titled.length ? `<span data-no-i18n>${titled.map(x => esc(x.title)).join(', ')}</span>` + (untitled ? `<span>, and ${untitled} more without a title in the game’s text</span>` : '') : '';
      tasks = `<div class="group"><div class="section-head"><h3>Optional tasks</h3><p>${t.checklist.value} of ${t.checklist.of} done. These can’t be completed by editing the save: the game records a task only once it’s played, and recording one that wasn’t played would leave it still on offer in the world, without its rewards. ${t.left > 0 ? `Any ${t.left} more will do: there are a few hundred optional tasks, and 102 give the full 100%, because each one is worth 0.99%.` : 'This line is complete.'}</p></div>
        ${taskList ? `<p class="note">Side missions not passed in this save, a good place to look: ${taskList}.</p>` : ''}</div>`;
    }
    if (g) {
      const left = (g.locations || []).filter(x => !x.cleared && x.counted !== false);
      const byGang = Object.fromEntries((g.gangs || []).map(x => [x.key, x.name]));
      gangs = `<div class="group"><div class="section-head"><h3>Gang operations</h3><p>${g.checklist.value} of ${g.checklist.of} cleared. These can’t be completed by editing the save either: a clear is written in three places, many operations have no record yet, and each one hands out its own weapons, vehicles and safes. Left to clear:</p></div>
        <table class="raw"><thead><tr><th>Operation</th><th>Gang</th><th>State</th></tr></thead><tbody>${left.map(x => `
          <tr><td class="key" data-no-i18n>${esc(x.label || x.owner || x.id)}${x.hint ? `<small>${esc(x.hint)}</small>` : ''}</td><td data-no-i18n>${esc(byGang[x.gang] || x.gang || '')}</td><td>${esc(x.state || '')}</td></tr>`).join('')}</tbody></table></div>`;
    }
    return tasks + gangs;
  }

  // ---- Advanced Tab: Mission Flag Repair & Override (resolved from NotHGM/gta6-hash-database)
  const M_STATE_CLS = {'Completed': 'st-completed', 'Active/In-Progress': 'st-active', 'Locked': 'st-locked', 'Missed': 'st-missed'};
  const M_KIND_LABEL = {story: 'Main Story', side: 'Strangers & Freaks', optional: 'Optional Task'};
  const M_KIND_CLS = {story: 'kind-story', side: 'kind-side', optional: 'kind-opt'};

  function missionRows(s) {
    const M = S.missions[s.file], d = draftOf(s.file).missions || {};
    const q = (S.mfind.q || '').trim().toLowerCase();
    const list = (M?.missions || []).filter(m => {
      if (S.mfind.kind !== 'all' && m.kind !== S.mfind.kind) return false;
      if (S.mfind.state === 'stuck') { if (!m.stuck) return false; }
      else if (S.mfind.state !== 'all' && m.state !== S.mfind.state) return false;
      if (!q) return true;
      return `${m.title} ${m.missionId} ${m.id} 0x${m.id} ${m.ownerId || ''} ${m.strandLabel} ${m.chapter} ${m.state}`.toLowerCase().includes(q);
    });
    if (!list.length) return empty('No missions match that search or filter.', 'flag');
    const shown = list.slice(0, S.mfind.limit || 150);
    return `<p class="note">Showing ${nf.format(shown.length)} of ${nf.format(list.length)} matching missions (${nf.format(M.total)} resolved from gta6-hash-database).</p>
      <table class="raw missions"><thead><tr><th>Mission &amp; Hash</th><th>Type</th><th>State in Save</th><th style="text-align:end">Repair / Override</th></tr></thead><tbody>${shown.map(m => {
        const ov = d[m.id];
        const stCls = M_STATE_CLS[m.state] || 'st-locked';
        const kCls = M_KIND_CLS[m.kind] || 'kind-opt';
        const canComplete = m.state !== 'Completed' || m.stuck;
        const canReset = m.state === 'Completed' || m.state === 'Missed' || m.state === 'Locked';
        const flagsNote = [
          m.mapFlags ? `Blip ${m.mapFlags}${m.blipActive ? ' (on radar)' : ''}` : null,
          m.ambientState != null ? `Ambient state ${m.ambientState}` : null,
          m.medal != null && m.medal > 0 ? `Medal ${m.medal}` : null,
        ].filter(Boolean).join(' · ');
        const pendingBadge = ov
          ? `<span class="m-badge ${ov.action === 'complete' ? 'st-completed' : 'st-active'}">Queued: ${ov.action === 'complete' ? 'Mark Completed' : 'Reset to Active'}</span>`
          : '';
        return `<tr class="${ov ? 'changed' : ''}${m.stuck ? ' stuck' : ''}">
          <td class="key"><span data-no-i18n>${esc(m.title)}</span>
            <small data-no-i18n>${m.missionId ? `${esc(m.missionId)} · ` : ''}0x${esc(m.id)} · ${esc(m.strandLabel)} (${esc(m.chapter)})</small>
            ${m.nextGateTitle ? `<span class="m-gate">Next gate → <span data-no-i18n>${esc(m.nextGateTitle)}</span> (0x${esc(m.nextGate)})</span>` : ''}
            ${m.diagnostic ? `<span class="m-diag">${esc(m.diagnostic)}</span>` : ''}</td>
          <td><span class="m-badge ${kCls}">${esc(M_KIND_LABEL[m.kind] || m.kind)}</span><small>Checklist: ${m.checklistKey === 'story' ? 'Story' : 'Optional tasks'}</small></td>
          <td><span class="m-badge ${stCls}">${esc(m.state)}</span>${pendingBadge}${flagsNote ? `<small data-no-i18n>${esc(flagsNote)}</small>` : ''}</td>
          <td class="act"><div class="m-acts">
            ${ov ? `<button class="btn small quiet" data-act="mission-undo" data-id="${esc(m.id)}">Undo</button>` : ''}
            <button class="btn small pick${ov?.action === 'complete' ? ' on' : ''}" data-act="mission-set" data-id="${esc(m.id)}" data-mode="complete" ${!M.editable || (!canComplete && ov?.action !== 'complete') ? 'disabled' : ''}>${m.stuck && m.state === 'Completed' ? 'Repair &amp; Clear Blip' : 'Mark Completed'}</button>
            <button class="btn small pick${ov?.action === 'active' ? ' on' : ''}" data-act="mission-set" data-id="${esc(m.id)}" data-mode="active" ${!M.editable || (!canReset && ov?.action !== 'active') ? 'disabled' : ''}>Reset to Active</button>
          </div></td></tr>`;
      }).join('')}</tbody></table>
      ${list.length > shown.length ? `<div class="more"><button class="btn small" data-act="mission-more">Show more (${nf.format(list.length - shown.length)} left)</button></div>` : ''}`;
  }

  function panelMissions(s) {
    const M = S.missions[s.file], d = draftOf(s.file);
    const cnt = M.counts || {}, storyPending = Object.values(d.missions || {}).filter(o => o.storyProtected);
    const sunsetNote = M.storySummary?.sunsetDone
      ? '<div class="callout"><strong>Post-Sunset save detected:</strong> <code>NonInteractiveEvents (0xf3401149)</code> and <code>PersChars (0x56e4cf96)</code> are strictly locked so departed characters like Raul will not reappear unless you explicitly override story mission flags.</div>'
      : '';
    return `<div class="section-head"><h2>Mission Flag Repair &amp; Override</h2>${riskTag('danger')}
        <p>Advanced table of all story, Strangers &amp; Freaks, and optional mission hashes resolved from <code>NotHGM/gta6-hash-database</code>. Marking a stuck mission <strong>Completed</strong> syncs its <code>checklist.py</code> line, clears its active radar blip (<code>0x40 → 0x80</code>), and unlocks the next sequential mission gate. Resetting to <strong>Active / Re-Trigger</strong> clears its completion record and re-enables its map blip (<code>0x40</code>) without touching other chapter flags.</p></div>
      <div class="mission-stats">
        <span class="mission-stat">Completed: <b>${nf.format(cnt['Completed'] || 0)}</b></span>
        <span class="mission-stat">Active/In-Progress: <b>${nf.format(cnt['Active/In-Progress'] || 0)}</b></span>
        <span class="mission-stat">Locked: <b>${nf.format(cnt['Locked'] || 0)}</b></span>
        <span class="mission-stat">Missed: <b>${nf.format(cnt['Missed'] || 0)}</b></span>
        ${M.stuckCount ? `<span class="mission-stat is-stuck">Stuck / Desynced: <b>${nf.format(M.stuckCount)}</b></span>` : ''}
        <span class="mission-stat is-size">${ic('lock')}Container size locked: <b>${nf.format(M.containerBytes)} bytes</b></span>
      </div>
      ${!M.editable ? '<div class="callout danger">ScriptGameCompletion (0x5299e475) was not found in this save, so mission flags are read-only here.</div>' : ''}
      ${sunsetNote}
      ${storyPending.length ? `<div class="callout danger"><strong>Main story override queued (${storyPending.length}):</strong> You will be asked to confirm these main story changes before saving. Decrypted container length (${nf.format(M.containerBytes)} bytes) stays identical.</div>` : ''}
      <div class="mission-filters">
        <span class="search">${ic('search')}<input type="search" data-mfind="q" placeholder="Search title, mission ID (rob_death, csc_drt_mall), 0x hash, or strand…" value="${esc(S.mfind.q)}" autocomplete="off" aria-label="Search missions"></span>
        <select data-mfind="kind" aria-label="Filter by mission type">
          <option value="all" ${S.mfind.kind === 'all' ? 'selected' : ''}>All types</option>
          <option value="story" ${S.mfind.kind === 'story' ? 'selected' : ''}>Main Story</option>
          <option value="side" ${S.mfind.kind === 'side' ? 'selected' : ''}>Strangers &amp; Freaks / Side</option>
          <option value="optional" ${S.mfind.kind === 'optional' ? 'selected' : ''}>Optional Tasks</option>
        </select>
        <select data-mfind="state" aria-label="Filter by mission state">
          <option value="all" ${S.mfind.state === 'all' ? 'selected' : ''}>All states</option>
          <option value="Completed" ${S.mfind.state === 'Completed' ? 'selected' : ''}>Completed</option>
          <option value="Active/In-Progress" ${S.mfind.state === 'Active/In-Progress' ? 'selected' : ''}>Active/In-Progress</option>
          <option value="Locked" ${S.mfind.state === 'Locked' ? 'selected' : ''}>Locked</option>
          <option value="Missed" ${S.mfind.state === 'Missed' ? 'selected' : ''}>Missed</option>
          <option value="stuck" ${S.mfind.state === 'stuck' ? 'selected' : ''}>Stuck / Desynced</option>
        </select>
      </div>
      <div id="missionrows">${missionRows(s)}</div>`;
  }

  function openStoryModal(items, onConfirm) {
    S.storyModal = {onConfirm};
    const rows = items.map(o => `<li><span><strong>${esc(o.title || o.id)}</strong> <code>0x${esc(o.id)}</code></span><span>${o.action === 'complete' ? 'Mark Completed (+ clear blip, sync checklist, unlock next gate)' : 'Reset to Active (+ clear completion, re-enable blip)'}</span></li>`).join('');
    modalEl.innerHTML = `<div class="modal-card">
      <h2 id="story-modal-title">${sign('danger')} Confirm Main Story Mission Override</h2>
      <p>You are about to modify <strong>${items.length} main story mission flag${items.length === 1 ? '' : 's'}</strong>. Main story overrides directly edit <code>ScriptGameCompletion (0x5299e475)</code>, <code>Discovery.FlagState (0x940e954d)</code>, and synced <code>checklist.py</code> counters while keeping <code>NonInteractiveEvents (0xf3401149)</code>, <code>ScriptFlow</code>, and other chapter flags untouched.</p>
      <ul class="modal-list">${rows}</ul>
      <div class="callout danger">Keep a backup save slot before testing story flag overrides on PS5. Save Garage enforces identical total decrypted container byte length and refuses the write if the container size would change.</div>
      <div class="row">
        <button class="btn quiet" data-act="story-modal-cancel">Cancel</button>
        <button class="btn danger" data-act="story-modal-confirm">Confirm &amp; Apply Story Override</button>
      </div>
    </div>`;
    modalEl.hidden = false;
    modalEl.querySelector('[data-act="story-modal-cancel"]')?.focus();
  }

  function closeStoryModal() {
    S.storyModal = null;
    modalEl.hidden = true;
    modalEl.innerHTML = '';
  }

  // ---- world: time of day, health, armour
  const two = n => String(n).padStart(2, '0');
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  // the month in the page's language (the game's date is kept as it is)
  const monthName = m => { try { return new Intl.DateTimeFormat(document.documentElement.lang || 'en', {month: 'long', timeZone: 'UTC'}).format(new Date(Date.UTC(2000, m - 1, 1))); } catch { return MONTHS[m - 1] || ''; } };
  function panelWorld(s) {
    const w = S.world[s.file], d = draftOf(s.file).world, c = w.clock;
    const t = d.time || {hour: c.hour, minute: c.minute};
    const hp = d.health ?? w.health;
    return `<div class="section-head"><h2>World</h2>${riskTag('caution')}
        <p>The time of day, health and armour the save was made with. Not tested on a PS5 yet: send the save and check it loads before relying on it.</p></div>
      <div class="fields">
        <div class="field"><div class="name">Time of day<span class="help">Now ${two(c.hour)}:${two(c.minute)} on ${c.day} ${monthName(c.month)} ${c.year} in the game. The date stays the same.</span></div>
          <div class="inputs"><div class="cell narrow ${d.time ? 'changed' : ''}"><label for="w-hour">Hour</label><span class="with-unit"><input id="w-hour" type="number" min="0" max="23" step="1" value="${t.hour}" data-world="hour"></span></div>
            <div class="cell narrow ${d.time ? 'changed' : ''}"><label for="w-min">Minute</label><span class="with-unit"><input id="w-min" type="number" min="0" max="59" step="1" value="${two(t.minute)}" data-world="minute"></span></div></div></div>
        <div class="field"><div class="name">Health<span class="help">Now ${nf2.format(w.health)}. Up to ${nf.format(w.healthMax)}; above 100 is overpowered health.</span></div>
          <div class="inputs"><div class="cell ${d.health != null ? 'changed' : ''}"><label for="w-hp">Health</label><span class="with-unit"><input id="w-hp" type="number" min="1" max="${w.healthMax}" step="any" value="${hp}" data-world="health">
            <button class="btn small" data-act="world-fill" data-what="health">Max</button></span></div></div></div>
        <div class="field"><div class="name">Armour<span class="help">Now ${nf2.format(w.armour)} of ${nf2.format(w.armourMax)}, for both characters’ armour together.</span></div>
          <div class="inputs">${d.armour === 'full' ? '<span class="note">Will be filled. Save edits to apply it.</span> <button class="btn small" data-act="world-undo" data-what="armour">Undo</button>'
            : `<button class="btn small" data-act="world-fill" data-what="armour" ${w.armour >= w.armourMax ? 'disabled' : ''}>${w.armour >= w.armourMax ? 'Already full' : 'Fill armour'}</button>`}</div></div>
      </div>
      ${mapGroup(s)}${characterGroups(s)}`;
  }

  // a World field with its own risk label; help is plain text
  const worldField = (name, risk, help, ctl) => `<div class="field"><div class="name">${name} ${riskTag(risk)}<span class="help">${esc(help)}</span></div>
    <div class="inputs">${ctl}</div></div>`;
  // a number cell of the World tab: what = skills | profile | relationship, who = lucia | jason (none for the relationship)
  function worldCell(o) {
    const {what, who, label, min, max, step, value, init, was, changed, extra = '', bar} = o, id = `w-${what}-${who || 'both'}`;
    return `<div class="cell narrow ${changed ? 'changed' : ''}"><label for="${id}">${esc(label)}</label><span class="with-unit"><input id="${id}" type="number" min="${min}" max="${max}" step="${step}"
      value="${esc(value)}" data-world="${what}" ${who ? `data-who="${who}"` : ''} data-init="${esc(init)}" data-was="${esc(was)}">${extra}</span>
      ${bar != null ? `<span class="capbar" aria-hidden="true"><span style="--p: ${bar}%"></span></span>` : ''}<span class="was">${changed ? 'was ' + esc(was) : ''}</span></div>`;
  }

  // the map's fog of war: every region Save Garage knows (fog.py)
  function mapGroup(s) {
    const F = S.world[s.file].fog, d = draftOf(s.file).world;
    let help = 'This part of the save can’t be read yet.', ctl = '';
    if (F?.problem) help = ERR['save_' + F.problem] || ERR.save_layout_changed;
    else if (F) {
      help = `Clears the fog of war from the regions Save Garage knows so far, about ${nf.format(F.known)} of the map’s ${nf.format(F.mapTotal)}; the others stay covered until you explore them. This save has ${nf.format(F.regions)} uncovered, and ${nf.format(F.missing)} of the known ones are still covered.`;
      ctl = d.fog ? '<span class="note">Will be revealed. Save edits to apply it.</span> <button class="btn small" data-act="world-undo" data-what="fog">Undo</button>'
        : `<button class="btn small" data-act="world-fill" data-what="fog" ${F.missing ? '' : 'disabled'}>${F.missing ? 'Reveal the map' : 'All known regions revealed'}</button>`;
    }
    return `<div class="group"><div class="section-head"><h3>Map</h3></div><div class="fields">${worldField('Reveal the map', 'untested', help, ctl)}</div></div>`;
  }

  // Lucia and Jason: special meter, skills, levels, capacity bars, criminal profile and a vest each, then their
  // relationship (player.py, levels.py, growth.py)
  const barPct = (v, max) => Math.max(0, Math.min(100, (Number(v) || 0) / (max || 100) * 100)).toFixed(1);
  function characterGroups(s) {
    const P = S.world[s.file].player, L = S.world[s.file].levels, G = S.world[s.file].growth, d = draftOf(s.file).world;
    if (!P) return '<div class="group"><div class="section-head"><h3>Jason and Lucia</h3></div><div class="callout">This part of the save can’t be read yet.</div></div>';
    return P.characters.map(c => characterGroup(P, c, d[c.key] || {}, L, d.levels?.[c.key] || {}, G, d.growth?.[c.key] || {})).join('') + relationshipGroup(P, d);
  }

  // strength, cardio and focus: the save counts levels from 0, the page from 1 as the game shows them
  const LEVELS = ['muscle', 'cardio', 'focus'];
  const LEVEL_LABEL = {muscle: 'Strength', cardio: 'Cardio', focus: 'Focus'};
  const LEVEL_REVIEW = {muscle: n => `Strength level (${n})`, cardio: n => `Cardio level (${n})`, focus: n => `Focus level (${n})`};
  const CAPACITIES = ['healthmax', 'staminamax', 'meleestaminamax', 'specialabilitymax'];
  const CAPACITY_LABEL = {healthmax: 'Health bar', staminamax: 'Stamina bar', meleestaminamax: 'Melee bar', specialabilitymax: 'Focus bar'};
  const CAPACITY_REVIEW = {healthmax: 'Health capacity', staminamax: 'Stamina capacity', meleestaminamax: 'Melee stamina capacity', specialabilitymax: 'Focus capacity'};
  function levelsField(L, key, dl) {
    const name = 'Strength, cardio and focus';
    if (!L || L.problem) return worldField(name, 'experimental', L ? ERR['save_' + L.problem] || ERR.save_layout_changed : 'This part of the save can’t be read yet.', '');
    const c = L.characters.find(x => x.key === key);
    if (!c || !c.levels.muscle) return '';
    // the level the game shows is the one outside the stats (levels.py); the stats copy and muscle mass follow it
    const atMax = LEVELS.every(a => { const x = c.levels[a]; return x.value === x.max && (x.stat == null || x.stat === x.value) && dl[a] == null; });
    const cells = LEVELS.map(a => {
      const x = c.levels[a], now = x.value + 1, max = x.max + 1, v = dl[a] != null ? dl[a] + 1 : now, id = `w-${a}-${key}`;
      const btn = (by, icon, text, off) => `<button type="button" id="${id}-${by > 0 ? 'up' : 'down'}" data-act="lvl-step" data-for="${id}" data-by="${by}" aria-labelledby="${id}-${by > 0 ? 'up' : 'down'} ${id}-l" ${off ? 'disabled' : ''}>${ic(icon)}<span class="vh">${text}</span></button>`;
      return `<div class="cell lvl ${dl[a] != null ? 'changed' : ''}">${ring({label: `<span id="${id}-l">${LEVEL_LABEL[a]}</span>`, icon: LEVEL_ICON[a], level: v, max, labelFor: id, changed: dl[a] != null})}
        <span class="stepper">${btn(-1, 'minus', 'Lower', v <= 1)}<input id="${id}" type="number" min="1" max="${max}" step="1" value="${v}" data-world="${a}" data-who="${key}" data-init="${now}" data-was="${now}"><span class="of" aria-hidden="true">/${max}</span>${btn(1, 'plus', 'Raise', v >= max)}</span>
        <span class="was">${dl[a] != null ? 'was ' + now : ''}</span></div>`;
    }).join('');
    const massNote = c.muscleMass != null ? ` Muscle mass (currently ${c.muscleMass}) stays in step with Strength (4 per level).` : '';
    const leanBtn = !c.canLean ? '' : dl.lean
      ? `<span class="note">Physique will be reset to lean.</span> <button class="btn small" data-act="world-undo" data-what="lean" data-who="${key}">Undo</button>`
      : `<button class="btn small" data-act="world-fill" data-what="lean" data-who="${key}" ${c.bodyNonZero ? '' : 'disabled'}>${c.bodyNonZero ? 'Reset to lean physique' : 'Already lean'}</button>`;
    return worldField(name, 'experimental', `Strength goes up to level ${L.max.muscle + 1}, cardio and focus up to level ${L.max.cardio + 1}. The game keeps each level in two places, and both are changed together.${massNote}`,
      `<div class="levels">${cells}</div><div class="world-acts"><button class="btn small" data-act="world-fill" data-what="levels" data-who="${key}" ${atMax ? 'disabled' : ''}>Max all</button>${leanBtn ? ' ' + leanBtn : ''}</div>`);
  }

  // the length of the four bars: two copies in the attribute set and the points and rank in the stats, all written
  // together (growth.py). A save where those copies disagree is still offered, and all four are set alike.
  function capacityField(G, key, dg) {
    const name = 'Health, stamina, melee and focus bars';
    if (!G || G.problem) return worldField(name, 'experimental', G ? ERR['save_' + G.problem] || ERR.save_layout_changed : 'This part of the save can’t be read yet.', '');
    const c = G.characters.find(x => x.key === key);
    if (!c) return '';
    // a bar whose copies disagree (common in game saves) still counts as a change at its shown value, which repairs it
    const full = x => x && x.value === G.max && x.consistent !== false;
    const atMax = CAPACITIES.every(q => !c.capacities[q] || (full(c.capacities[q]) && dg[q] == null));
    const cells = CAPACITIES.filter(q => c.capacities[q]).map(q => {
      const x = c.capacities[q], now = x?.value;
      return worldCell({what: q, who: key, label: CAPACITY_LABEL[q], min: 0, max: G.max, step: 1, value: dg[q] ?? now,
        init: now, was: String(now), changed: dg[q] != null, bar: barPct(dg[q] ?? now, G.max)});
    }).join('');
    return worldField(name, 'tested', `The game keeps a capacity in four places, and all four are set together. ${G.max} is the highest value the game writes; the bars are separate from the levels above and from the special meter.`,
      `<div class="caps-bars">${cells}</div><div class="world-acts"><button class="btn small" data-act="world-fill" data-what="capacities" data-who="${key}" ${atMax ? 'disabled' : ''}>Max all</button> `
        + `<button class="btn small" data-act="world-fill" data-what="everything" data-who="${key}">Max everything</button></div>`);
  }

  function characterGroup(P, c, dc, L, dl, G, dg) {
    const pending = (what, text) => `<span class="note">${text} Save edits to apply it.</span> <button class="btn small" data-act="world-undo" data-what="${what}" data-who="${c.key}">Undo</button>`;
    let rows = '';
    if (c.attributesProblem || !c.skills) rows += worldField('Special meter and skills', 'experimental', ERR['save_' + c.attributesProblem] || ERR.save_layout_changed, '');
    else {
      const full = c.meter >= P.meterFull, lo = Math.min(...c.skills), hi = Math.max(...c.skills), now = lo === hi ? String(lo) : `${lo} to ${hi}`;
      rows += worldField('Special meter', 'untested', `Now ${c.meter}. Attribute slot ${P.meterSlot}, which other editors call the special ability meter; community tests report the game resets this value on save/load.`,
        dc.meter ? pending('meter', 'Will be filled.') : `<button class="btn small" data-act="world-fill" data-what="meter" data-who="${c.key}" ${full ? 'disabled' : ''}>${full ? 'Already full' : `Fill to ${P.meterFull}`}</button>`);
      rows += worldField('Skills', 'experimental', `Now ${now}. Attribute slots ${P.skillSlots.slice(0, -1).join(', ')} and ${P.skillSlots.at(-1)}, which other editors call skills. Each is raised to the value you pick and never lowered. In the game’s own saves none is above ${P.skillChoices[0]}; GarlicSaves writes ${P.skillChoices[1]} and says it was tested in the game.`,
        worldCell({what: 'skills', who: c.key, label: 'Raise to', min: P.skillMin, max: P.skillMax, step: 1, value: dc.skills ?? lo, init: lo, was: now, changed: dc.skills != null,
          extra: P.skillChoices.map(v => `<button class="btn small" data-act="world-fill" data-what="skills" data-who="${c.key}" data-to="${v}">${v}</button>`).join('')}));
    }
    rows += levelsField(L, c.key, dl);
    rows += capacityField(G, c.key, dg);
    if (c.profile != null) {
      const was = nf2.format(c.profile), lv = c.profileLevel;
      const pro = P.profilePresets?.professional;
      const isPro = dc.profile === 'professional' || (pro && Math.fround(dc.profile ?? c.profile) === Math.fround(pro.progress) && (lv == null || (dc.profileLevel ?? lv) === pro.level));
      const lvCell = lv != null ? worldCell({what: 'profileLevel', who: c.key, label: 'Level (0–4)', min: 0, max: 4, step: 1, value: dc.profileLevel ?? lv, init: lv, was: String(lv), changed: dc.profileLevel != null}) : '';
      const proBtn = pro ? `<button class="btn small" data-act="world-fill" data-what="profile-pro" data-who="${c.key}" ${isPro ? 'disabled' : ''}>Set Professional (${pro.level} / ${pro.progress})</button>` : '';
      rows += worldField('Criminal profile', 'experimental', `Now ${was}${lv != null ? ` (level ${lv})` : ''}. The temperament score behind Professional, Hardened, Violent, Psycho and Irredeemable. Level 0 / 9.0 is the Professional state observed in game saves.`,
        worldCell({what: 'profile', who: c.key, label: 'Progress', min: P.profileMin, max: P.profileMax, step: 'any', value: dc.profile === 'professional' ? (pro?.progress ?? 9) : (dc.profile ?? Number(c.profile.toFixed(2))), init: Number(c.profile.toFixed(2)), was, changed: dc.profile != null, extra: proBtn}) + lvCell);
    }
    const V = c.vest || {};
    const vhelp = {can_add: `Wears no armour, and a vest is in the wardrobe. Adding it puts it on the way the game records a worn vest: armour ${nf.format(P.vestArmour)} of ${nf.format(P.vestArmour)}.`,
      worn: `Wears armour now, ${nf2.format(V.armour)} of ${nf2.format(V.max)}.` + (V.armour < V.max ? ' Fill armour above tops it up.' : ''), no_vest: ERR.save_no_vest}[V.state]
      || 'The armour in this save doesn’t look the way Save Garage expects, so it is left alone.';
    rows += worldField('Vest', 'experimental', vhelp, V.state !== 'can_add' ? '' : dc.vest ? pending('vest', 'Will be added.')
      : `<button class="btn small" data-act="world-fill" data-what="vest" data-who="${c.key}">Add a vest</button>`);
    return `<div class="group" id="who-${c.key}" style="--tube: var(--sg-tube-${c.key === 'jason' ? 'jason' : 'lucia'})"><div class="section-head"><h3>${person(c.key === 'jason' ? 'jason' : 'lucia', c.name)}</h3></div><div class="fields">${rows}</div></div>`;
  }

  function relationshipGroup(P, d) {
    const R = P.relationship || {};
    let help, ctl = '';
    if (R.problem) help = (R.value != null ? `Now ${R.value}. ` : '') + (ERR['save_' + R.problem] || ERR.save_layout_changed);
    else {
      const tier = R.levelName ? ` (${R.levelName})` : '';
      help = `Now ${R.value}${tier}. At this point in the story the game keeps it from ${R.lowerCap} to ${R.cap}, so that is the range here. The relationship level updates automatically to stay in step with the score.`;
      ctl = worldCell({what: 'relationship', label: 'Score', min: R.lowerCap, max: R.cap, step: 1, value: d.relationship ?? R.value, init: R.value, was: String(R.value), changed: d.relationship != null});
    }
    return `<div class="group"><div class="section-head"><h3>Jason and Lucia</h3></div><div class="fields">${worldField('Relationship', 'experimental', help, ctl)}</div></div>`;
  }

  function onWorld(el) {
    const s = slotOf(S.slot);
    if (!s || !S.world[s.file]) return;
    const w = S.world[s.file], d = draftOf(s.file).world, c = w.clock;
    const what = el.dataset.world, v = Number(el.value);
    if (what === 'hour' || what === 'minute') {
      const t = {hour: d.time?.hour ?? c.hour, minute: d.time?.minute ?? c.minute};
      t[what] = v;
      const ok = el.value !== '' && Number.isInteger(v) && v >= 0 && v <= (what === 'hour' ? 23 : 59);
      el.setAttribute('aria-invalid', ok ? 'false' : 'true');
      if (!ok) { delete d.time; }
      else if (t.hour === c.hour && t.minute === c.minute) delete d.time;
      else d.time = t;
    } else if (what === 'health') {
      const ok = el.value !== '' && v >= 1 && v <= w.healthMax;
      el.setAttribute('aria-invalid', ok ? 'false' : 'true');
      if (!ok || v === w.health) delete d.health; else d.health = v;
    } else if ((what === 'skills' || what === 'profile' || what === 'profileLevel' || what === 'relationship') && w.player) {
      const who = el.dataset.who, c = w.player.characters.find(x => x.key === who);
      const ok = el.value.trim() !== '' && Number.isFinite(v) && (what === 'profile' || Number.isInteger(v)) && v >= Number(el.min) && v <= Number(el.max);
      el.setAttribute('aria-invalid', ok ? 'false' : 'true');
      const same = what === 'skills' ? v <= Math.min(...c.skills)
        : what === 'profile' ? Math.fround(v) === Math.fround(c.profile)
        : what === 'profileLevel' ? v === c.profileLevel
        : v === w.player.relationship.value;
      if (what === 'relationship') { if (!ok || same) delete d.relationship; else d.relationship = v; }
      else {
        const ch = d[who] || {};
        if (!ok || same) delete ch[what]; else ch[what] = v;
        if (Object.keys(ch).length) d[who] = ch; else delete d[who];
      }
      mark(el.closest('.cell'), ok && !same, el);
    } else if (LEVELS.includes(what) && w.levels?.characters) {
      // the page shows levels from 1, the save and the drafts hold them from 0
      const who = el.dataset.who, x = w.levels.characters.find(c => c.key === who)?.levels?.[what];
      if (!x) return;
      const ok = el.value.trim() !== '' && Number.isInteger(v) && v >= 1 && v <= x.max + 1;
      el.setAttribute('aria-invalid', ok ? 'false' : 'true');
      const same = v - 1 === x.value && (x.stat == null || x.stat === x.value);
      const all = d.levels || {}, ch = all[who] || {};
      if (!ok || same) delete ch[what]; else ch[what] = v - 1;
      if (Object.keys(ch).length) all[who] = ch; else delete all[who];
      if (Object.keys(all).length) d.levels = all; else delete d.levels;
      mark(el.closest('.cell'), ok && !same, el);
      syncLevel(el, ok ? v : 0);
    } else if (CAPACITIES.includes(what) && w.growth?.characters) {
      const who = el.dataset.who, x = w.growth.characters.find(c => c.key === who)?.capacities?.[what];
      if (!x) return;
      const ok = el.value.trim() !== '' && Number.isInteger(v) && v >= Number(el.min) && v <= Number(el.max);
      el.setAttribute('aria-invalid', ok ? 'false' : 'true');
      const same = v === x.value && x.consistent !== false;
      const all = d.growth || {}, ch = all[who] || {};
      if (!ok || same) delete ch[what]; else ch[what] = v;
      if (Object.keys(ch).length) all[who] = ch; else delete all[who];
      if (Object.keys(all).length) d.growth = all; else delete d.growth;
      mark(el.closest('.cell'), ok && !same, el);
      const bar = el.closest('.cell')?.querySelector('.capbar span');
      if (bar && ok) bar.style.setProperty('--p', barPct(v, el.max) + '%');
    }
    renderPending(); renderCounts();
  }

  // ---- garage: inspect & edit saved vehicle records (plate, lights, condition, fuel) and add stock vehicles
  function panelGarage(s) {
    const V = S.veh[s.file], d = draftOf(s.file);
    const dv = d.vehicles || (d.vehicles = {edits: {}, add: []});
    const head = `<div class="section-head"><h2>Garage</h2>${riskTag('experimental')}
        <p>Inspect saved vehicles, change license plates (with CRC32 verification), repair headlights, reset condition or fuel state, and add native stock vehicles to your street vehicle pool (max 40). Adapted from ViceHex and Neon Tide — test on a spare save slot first.</p></div>`;
    if (V.problem) return head + `<div class="callout">${esc(ERR['save_' + V.problem] || ERR.save_vehicle_layout)}</div>`;
    const recs = V.records || [];
    const recRows = !recs.length ? empty('No vehicle records were found in this save.', 'car')
      : `<div class="fields">${recs.map(r => {
          const dr = dv.edits[r.row], plate = dr?.newValue ?? (r.plate ?? '');
          const name = r.label || (r.model ? r.model : `Vehicle #${r.row + 1}`);
          const meta = [r.class, r.layout ? `${r.layout} record` : null, r.crcValid ? 'CRC OK' : 'CRC invalid',
            r.lightCandidates?.length ? `${r.lightCandidates.length} broken light${r.lightCandidates.length === 1 ? '' : 's'}` : null,
            r.normalizedState != null ? `fuel/state ${nf2.format(r.normalizedState)}` : null].filter(Boolean).join(' · ');
          const plateCtl = r.editable
            ? `<div class="cell narrow ${dr && plate !== r.plate ? 'changed' : ''}"><label for="vp-${r.row}">License plate</label>
                <span class="with-unit"><input id="vp-${r.row}" class="plate-input" type="text" maxlength="8" autocomplete="off" value="${esc(plate)}" data-veh-plate="${r.row}" data-orig="${esc(r.plate || '')}"></span>
                <span class="was">${dr && plate !== r.plate ? 'was ' + esc(r.plate) : ''}</span></div>`
            : (r.plate ? `<span class="note">Plate: <strong data-no-i18n>${esc(r.plate)}</strong> (read-only)</span>` : '');
          const actMode = dr?.repairLights ? 'repairLights' : dr?.resetCondition ? 'resetCondition' : dr?.resetNormalized ? 'resetNormalized' : '';
          const acts = [
            r.repairable ? `<button class="btn small${actMode === 'repairLights' ? ' pick on' : ''}" data-act="veh-action" data-row="${r.row}" data-mode="repairLights">${actMode === 'repairLights' ? 'Will repair lights' : 'Repair lights'}</button>` : '',
            r.conditionResettable ? `<button class="btn small${actMode === 'resetCondition' ? ' pick on' : ''}" data-act="veh-action" data-row="${r.row}" data-mode="resetCondition">${actMode === 'resetCondition' ? 'Will reset condition' : 'Reset condition'}</button>` : '',
            r.normalizedResettable ? `<button class="btn small${actMode === 'resetNormalized' ? ' pick on' : ''}" data-act="veh-action" data-row="${r.row}" data-mode="resetNormalized">${actMode === 'resetNormalized' ? 'Will refuel / reset' : 'Refuel / reset block 5'}</button>` : '',
            dr ? `<button class="btn small quiet" data-act="veh-action" data-row="${r.row}" data-mode="undo">Undo</button>` : ''
          ].filter(Boolean).join('');
          return `<div class="field"><div class="name"><span data-no-i18n>${esc(name)}</span><span class="veh-meta">${esc(meta || r.id || '')}</span></div>
            <div class="inputs">${plateCtl}<div class="veh-acts">${acts || (!r.editable ? '<span class="note">No editable fields detected.</span>' : '')}</div></div></div>`;
        }).join('')}</div>`;
    let addBox = '';
    if (V.catalog?.length) {
      const picked = new Set(dv.add || []);
      const pool = V.pool || {count: 0, limit: 40, free: 0};
      addBox = `<div class="group"><div class="section-head"><h3>Add stock vehicles</h3>${riskTag('experimental')}
          <p>Street vehicle pool: ${nf.format(pool.count)} of ${nf.format(pool.limit)} used (${nf.format(Math.max(0, pool.free - picked.size))} slots left after your ${picked.size} pick${picked.size === 1 ? '' : 's'}). ${V.canAdd ? 'Adds native stock vehicle builds directly into the vehicle pool.' : 'This save’s street vehicle pool is full or unavailable.'}</p></div>
        ${V.canAdd ? `<div class="finder"><span class="search">${ic('search')}<input id="veh-find" type="search" placeholder="Filter vehicles by name or class (e.g. Sports, Super, Bike)" value="${esc(S.vehFind || '')}" data-veh-find="1" aria-label="Filter stock vehicles"></span></div>
          <div id="veh-catalog">${vehCatalogHtml(V, dv)}</div>` : ''}</div>`;
    }
    return head + `<div class="group"><div class="section-head"><h3>Saved vehicles (${nf.format(recs.length)})</h3></div>${recRows}</div>` + addBox;
  }

  function vehCatalogHtml(V, dv) {
    const picked = new Set(dv.add || []), pool = V.pool || {count: 0, limit: 40, free: 0};
    const q = (S.vehFind || '').trim().toLowerCase();
    const shown = (V.catalog || []).filter(v => !v.owned && (!q || v.label.toLowerCase().includes(q) || v.class.toLowerCase().includes(q) || v.id.toLowerCase().includes(q)));
    const pic = v => { const a = ART.vehicles[v.id]; return a ? `<img src="art/vehicles/${esc(a[1])}" width="${a[2]}" height="${a[3]}" alt="" loading="lazy" decoding="async">` : ic('car'); };
    if (!shown.length) return '<div class="empty">No matching stock vehicles.</div>';
    return `<ul class="weapons guns">${shown.slice(0, 80).map(v => `<li class="${picked.has(v.id) ? 'on' : ''}"><label><input type="checkbox" data-veh-add="${esc(v.id)}" ${picked.has(v.id) ? 'checked' : ''} ${!picked.has(v.id) && picked.size >= pool.free ? 'disabled' : ''}>
      <span class="pic">${pic(v)}</span><span class="nm" data-no-i18n>${esc(v.label)}</span><span class="kind">${esc(v.class)}</span></label></li>`).join('')}</ul>
      ${shown.length > 80 ? `<p class="note">Showing first 80 of ${nf.format(shown.length)} matches. Filter above to narrow down.</p>` : ''}`;
  }

  function onVehPlate(el) {
    const s = slotOf(S.slot), V = s && S.veh[s.file];
    if (!s || !V) return;
    const row = Number(el.dataset.vehPlate), rec = (V.records || []).find(r => r.row === row);
    if (!rec) return;
    const val = el.value.toUpperCase();
    if (el.value !== val) el.value = val;
    const trimmed = val.replace(/ +$/, '');
    const ok = /^[A-Z0-9 ]{1,8}$/.test(trimmed) && /[A-Z]/.test(trimmed);
    el.setAttribute('aria-invalid', ok ? 'false' : 'true');
    const d = draftOf(s.file), dv = d.vehicles || (d.vehicles = {edits: {}, add: []});
    const cur = dv.edits[row] ? {...dv.edits[row]} : {row: rec.row, id: rec.id, crc: rec.crc, value: rec.plate, newValue: rec.plate, label: `License plate (${rec.label || rec.id})`};
    if (ok) cur.newValue = trimmed; else cur.newValue = rec.plate;
    const hasReset = !!(cur.repairLights || cur.resetCondition || cur.resetNormalized);
    if (cur.newValue === rec.plate && !hasReset) delete dv.edits[row]; else dv.edits[row] = cur;
    mark(el.closest('.cell'), ok && trimmed !== rec.plate, el);
    renderPending(); renderCounts();
  }

  function onVehAdd(el) {
    const s = slotOf(S.slot), V = s && S.veh[s.file];
    if (!s || !V) return;
    const id = el.dataset.vehAdd, d = draftOf(s.file), dv = d.vehicles || (d.vehicles = {edits: {}, add: []});
    const cur = new Set(dv.add || []);
    if (el.checked) {
      if (cur.size >= (V.pool?.free ?? 0)) { el.checked = false; toast(ERR.save_vehicle_limit); return; }
      cur.add(id);
    } else cur.delete(id);
    dv.add = [...cur];
    el.closest('li')?.classList.toggle('on', el.checked);
    S.mainKey = ''; renderMain(); renderPending(); renderCounts();
  }

  // a level's ring and its Lower and Raise follow the level's input (typed or stepped); a level raised lights its new
  // segment. level: the valid level typed, or 0
  function syncLevel(el, level) {
    const cell = el.closest('.cell'), r = cell?.querySelector('.ring');
    if (!r) return;
    const max = Number(el.max), before = Number(r.dataset.level) || 0;
    if (level) {
      r.dataset.level = level;
      r.querySelector('.ring-dial').innerHTML = dial(level, max);
      if (level > before) r.querySelectorAll(`.ring-seg:nth-of-type(${2 * level - 1}), .ring-core:nth-of-type(${2 * level})`).forEach(ignite);   // paths alternate: tube, core
    }
    r.classList.toggle('is-changed', cell.classList.contains('changed'));
    const lo = $(`#${el.id}-down`), hi = $(`#${el.id}-up`), v = Number(el.value), had = document.activeElement;
    if (lo) lo.disabled = !(v > 1);
    if (hi) hi.disabled = !(v < max);
    if ((had === lo && lo.disabled) || (had === hi && hi.disabled)) el.focus({preventScroll: true});   // at its bound: the keyboard stays on the level
  }

  // ---- save data: every section, one number or true/false at a time
  function panelData(s) {
    const sd = S.sd[s.file], d = draftOf(s.file).raw;
    const head = `<div class="section-head"><h2>Save data</h2>${riskTag('danger')}
        <p>Every section of the save, with names where they’re known. A number that is the ID of an item, stat, place or vehicle the app knows shows that name under it. Numbers and true/false values can be changed one at a time; text, the story flow, heists, vehicle records and anything another tab handles stay read-only. Most of these values have unknown meanings, so change one thing, send the save and check it loads.</p></div>`;
    if (!sd.cur) {
      return head + `<table class="raw"><thead><tr><th>Section</th><th>Size</th><th></th></tr></thead><tbody>${sd.sections.map(x => `
        <tr><td class="key"><span data-no-i18n>${esc(x.name || '0x' + x.hash)}</span><small>0x${x.hash}${x.readOnly ? ', read-only: ' + esc(x.readOnly) : x.risky ? ', not recommended' : ''}</small></td>
          <td>${nf.format(x.bytes)} bytes</td><td><button class="btn small" data-act="sd-open" data-section="${x.hash}" data-path="[]">Open</button></td></tr>`).join('')}</tbody></table>`;
    }
    const n = sd.node, sec = sd.sections.find(x => x.hash === sd.cur.section);
    const crumbs = [`<button class="btn small" data-act="sd-home">Sections</button>`, `<button class="btn small" data-act="sd-open" data-section="${sd.cur.section}" data-path="[]">${esc(sec?.name || '0x' + sd.cur.section)}</button>`]
      .concat(sd.cur.path.map((p, i) => `<button class="btn small" data-act="sd-open" data-section="${sd.cur.section}" data-path='${esc(JSON.stringify(sd.cur.path.slice(0, i + 1)))}'>${esc(String(sd.cur.labels[i] ?? p))}</button>`));
    if (!n) return head + `<div class="crumbs">${crumbs.join(' ')}</div><div class="empty">Reading…</div>`;
    const ro = n.readOnly;
    const rows = n.items.map(x => {
      const path = [...n.path, x.key], k = rawKey(n.section, path), dr = d[k], lid = 'sd-' + n.section + '-' + String(x.key).replace(/[^\w-]/g, '_');
      let cell;
      if (x.kind === 'object' || x.kind === 'array') cell = `<button class="btn small" data-act="sd-open" data-section="${n.section}" data-path='${esc(JSON.stringify(path))}' data-label="${esc(String(x.label))}">${x.kind === 'array' ? `Open, ${nf.format(x.count)} items` : `Open, ${nf.format(x.count)} fields`}</button>`;
      else if (ro || x.readOnly || !['int', 'float', 'bool'].includes(x.kind)) cell = `<span class="lock">${esc(x.raw)}${x.readOnly ? `, read-only: ${esc(x.readOnly)}` : ''}</span>`;
      else if (x.kind === 'bool') { const on = dr ? dr.newValue : x.raw === 'true';
        cell = `<label class="toggle"><input type="checkbox" data-raw="1" data-section="${n.section}" data-path='${esc(JSON.stringify(path))}' data-orig="${esc(x.raw)}" data-label="${esc(String(x.label))}" ${on ? 'checked' : ''}><span class="track" aria-hidden="true"></span> ${on ? 'true' : 'false'}</label>`; }
      else cell = `<input type="number" step="any" ${x.min != null ? `min="${x.min}" max="${x.max}"` : ''} data-raw="1" data-kind="${x.kind}" data-section="${n.section}" data-path='${esc(JSON.stringify(path))}' data-orig="${esc(x.raw)}" data-label="${esc(String(x.label))}" value="${esc(dr ? String(dr.newValue) : x.raw)}" aria-labelledby="${lid}">`;
      return `<tr class="${dr ? 'changed' : ''}"><td class="key" data-no-i18n><span id="${lid}">${esc(String(x.label))}</span>${typeof x.key === 'string' && x.label !== x.key ? `<small>${esc(x.key)}</small>` : ''}</td><td>${esc(x.kind)}</td><td>${cell}${x.means ? `<small class="means">${esc(x.means.kind)}: ${esc(x.means.text)}</small>` : ''}</td></tr>`;
    }).join('');
    const more = n.total > n.offset + n.items.length ? `<div class="more"><button class="btn small" data-act="sd-more">Show more (${nf.format(n.total - n.offset - n.items.length)} left)</button></div>` : '';
    return head + `<div class="crumbs">${crumbs.join(' ')}</div>${ro ? `<div class="callout">Read-only: ${esc(ro)}.</div>` : n.risky ? '<div class="callout">Not recommended: this section is tied to the story or its meaning isn’t known.</div>' : ''}
      <table class="raw"><thead><tr><th>Field</th><th>Type</th><th>Value</th></tr></thead><tbody>${rows}</tbody></table>${more}`;
  }

  async function sdOpen(file, section, path, labelText, append) {
    const sd = S.sd[file];
    if (!append) {
      const same = sd.cur && sd.cur.section === section;
      const labels = same ? sd.cur.labels.slice(0, path.length) : [];
      if (labelText && path.length) labels[path.length - 1] = labelText;
      sd.cur = {section, path, labels};
      sd.node = null; S.mainKey = ''; renderMain();
    }
    const offset = append ? sd.node.offset + sd.node.items.length : 0;
    try {
      const n = await api('/api/savedata?file=' + encodeURIComponent(file) + '&section=' + section + '&path=' + encodeURIComponent(JSON.stringify(path)) + '&offset=' + offset);
      if (append) { n.items = sd.node.items.concat(n.items); n.offset = sd.node.offset; }
      sd.node = n;
    } catch (e) { toast(ERR[e.code] || ERR.internal); }
    S.mainKey = ''; renderMain();
  }

  function onRaw(el) {
    const s = slotOf(S.slot);
    if (!s) return;
    const d = draftOf(s.file).raw, path = JSON.parse(el.dataset.path), k = rawKey(el.dataset.section, path);
    let nv;
    if (el.type === 'checkbox') { nv = el.checked; const lab = el.closest('label'); if (lab && lab.lastChild?.nodeType === 3) lab.lastChild.textContent = ' ' + String(nv); }
    else {
      nv = Number(el.value);
      const ok = el.value.trim() !== '' && Number.isFinite(nv) && (el.dataset.kind !== 'int' || Number.isInteger(nv))
        && (el.min === '' || nv >= Number(el.min)) && (el.max === '' || nv <= Number(el.max));
      el.setAttribute('aria-invalid', ok ? 'false' : 'true');
      if (!ok) { delete d[k]; renderPending(); renderCounts(); if (el.max !== '') toast(`This value can be ${el.min} to ${el.max}.`); return; }
    }
    const orig = el.dataset.orig;
    const same = el.type === 'checkbox' ? String(nv) === orig : Number(orig) === nv;
    if (same) delete d[k];
    else d[k] = {section: el.dataset.section, path, value: orig, newValue: nv, label: el.dataset.label};
    el.closest('tr')?.classList.toggle('changed', !same);
    renderPending(); renderCounts();
  }

  async function setStunts(file, ids) {
    const d = draftOf(file);
    for (const k of S.stuntKeys[file] || []) delete d.stats[k];
    S.stuntKeys[file] = new Set();
    S.stuntSel[file] = new Set(ids);
    if (ids.length) d.completion.stuntDiscovery = [...ids]; else delete d.completion.stuntDiscovery;
    if (ids.length) {
      try {
        const r = await api('/api/stunt-edits', {file, groups: ids});
        for (const e of r.edits) { const k = `${e.group}:${e.row}`; d.stats[k] = e; S.stuntKeys[file].add(k); }
      } catch (e) { S.stuntSel[file] = new Set(); delete d.completion.stuntDiscovery; toast(ERR[e.code] || ERR.internal); }
    }
    S.mainKey = ''; renderMain(); renderPending(); renderCounts();
  }

  function panelTrophies() {
    return `<div class="section-head"><h2>Trophies</h2><p>What a save edit can and can’t do for trophies on a PS5 without a jailbreak.</p></div>
      <div class="facts">
        <div class="fact no"><svg class="mark" aria-hidden="true"><use href="#i-sign-danger"/></svg><div><h3>Trophies can’t be edited directly</h3><p>The PS5 keeps trophies outside the game save and syncs them to PSN. No public tool can write them on system software 14.23, and any “no jailbreak trophy unlocker” is a scam or malware.</p></div></div>
        <div class="fact yes"><svg class="mark" aria-hidden="true"><use href="#i-sign-tested"/></svg><div><h3>Money can help with two trophies the normal way</h3><p>Treat Yo Self needs $100,000 spent, and Little Boxes needs all eight garages, about $160,000. Add money in the Money tab, send the save back, then spend it in the game. The game awards these itself.</p></div></div>
        <div class="fact maybe"><svg class="mark" aria-hidden="true"><use href="#i-sign-caution"/></svg><div><h3>Counter trophies might pop after an edit</h3><p>About 16 trophies count things like collectibles, stunts, challenges and vehicles, and the Completion tab can now set many of those counters. If GTA VI re-checks its counters, one pushed past its target could unlock the next time it goes up in play. Nobody has tested this on GTA VI yet, and the game may only award a trophy at the moment the real thing happens.</p></div></div>
        <div class="fact maybe"><svg class="mark" aria-hidden="true"><use href="#i-sign-caution"/></svg><div><h3>Story trophies need missions, and the Platinum needs play</h3><p>Mission progress is spread across many unnamed values, and getting them wrong can lock a mission later. About 18 trophies are one-off moments you have to play, so editing can’t finish the Platinum.</p></div></div>
        <div class="fact no"><svg class="mark" aria-hidden="true"><use href="#i-sign-danger"/></svg><div><h3>Trophy sites can flag save edits</h3><p>PSNProfiles’ rules list save editors as a reason to flag a trophy list, even when the game itself awarded the trophy. Sony’s terms forbid modifying game data, though no ban for single-player save edits has been reported. Never give your PSN login to a trophy service.</p></div></div>
      </div>`;
  }

  // ---- after the edit view renders: load what it needs
  async function afterEdit() {
    const s = slotOf(S.slot);
    if (!s) return;
    const file = s.file;
    if (!SECTIONS.some(([id]) => id === S.tab) || S.tab === 'overview') {   // the overview's rings come from World, read in the background
      if (!S.world[file] && !S.worldBusy?.[file]) {
        (S.worldBusy ??= {})[file] = true;
        try { S.world[file] = await api('/api/world?file=' + encodeURIComponent(file)); } catch (e) { S.world[file] = {failed: e.code || 'request_failed'}; }
        delete S.worldBusy[file];
        const panelEl = $('#panel');
        if (S.slot === file && viewFor(S.state) === 'edit') {
          if (S.tab === 'world') { S.mainKey = ''; renderMain(); }
          else if (panelEl && S.tab === 'overview') panelEl.innerHTML = panelOverview(slotOf(file));   // only the cards: the page keeps its focus
        }
      }
      renderCounts();
      return;
    }
    if ((S.tab === 'ammo' || S.tab === 'stats') && !S.detail[file]) {
      try { S.detail[file] = await api('/api/slot?file=' + encodeURIComponent(file)); } catch (e) { S.detail[file] = {failed: e.code || 'request_failed', featured: [], ammo: [], missingAmmo: [], meds: []}; }
      S.mainKey = ''; renderMain(); return;
    }
    if (S.tab === 'all' && !S.stats[file]) {
      try { S.stats[file] = await api('/api/stats?file=' + encodeURIComponent(file)); } catch (e) { S.stats[file] = {failed: e.code || 'request_failed'}; }
      S.mainKey = ''; renderMain(); return;
    }
    if (S.tab === 'data' && !S.sd[file]) {
      try { S.sd[file] = {sections: (await api('/api/savedata?file=' + encodeURIComponent(file))).sections, cur: null, node: null}; }
      catch (e) { S.sd[file] = {failed: e.code || 'request_failed'}; }
      S.mainKey = ''; renderMain(); return;
    }
    if (S.tab === 'world' && !S.world[file]) {
      try { S.world[file] = await api('/api/world?file=' + encodeURIComponent(file)); } catch (e) { S.world[file] = {failed: e.code || 'request_failed'}; }
      S.mainKey = ''; renderMain(); return;
    }
    if (S.tab === 'garage' && !S.veh[file]) {
      try { S.veh[file] = await api('/api/vehicles?file=' + encodeURIComponent(file)); } catch (e) { S.veh[file] = {failed: e.code || 'request_failed'}; }
      S.mainKey = ''; renderMain(); return;
    }
    if (S.tab === 'completion' && !S.comp[file]) {
      try { S.comp[file] = await api('/api/completion?file=' + encodeURIComponent(file)); } catch (e) { S.comp[file] = {failed: e.code || 'request_failed'}; }
      S.mainKey = ''; renderMain(); return;
    }
    if (S.tab === 'missions' && !S.missions[file]) {
      try { S.missions[file] = await api('/api/missions?file=' + encodeURIComponent(file)); } catch (e) { S.missions[file] = {failed: e.code || 'request_failed'}; }
      S.mainKey = ''; renderMain(); return;
    }
    renderCounts();
  }

  function renderCounts() {
    const d = draftOf(S.slot);
    const n = {money: Object.keys(d.money).length, ammo: Object.keys(d.ammo).length + Object.keys(d.meds || {}).length + gunCount(d.guns),
      garage: vehCount(d.vehicles), missions: missionCount(d.missions), stats: 0, all: 0};
    const feat = new Set((S.detail[S.slot]?.featured || []).flatMap(f => f.entries.map(e => `${e.group}:${e.row}`)));
    const stunt = S.stuntKeys[S.slot] || new Set();
    n.completion = compCount(d.completion, S.slot); n.world = worldCount(d.world); n.data = Object.keys(d.raw || {}).length;
    for (const k of Object.keys(d.stats)) n[stunt.has(k) ? 'completion' : feat.has(k) ? 'stats' : 'all']++;
    for (const el of $$('[data-count]')) el.textContent = n[el.dataset.count] || '';
  }

  // ------------------------------------------------------------ send back
  // another user of the PS5 the saves are going to (state.users), or null for the account they came from
  const sendTarget = st => (st.users || []).find(u => u.id === S.sendTo && u.id !== String(st.user?.id || '').toLowerCase()) || null;
  function accountChoice(st) {
    const others = (st.users || []).filter(u => u.id !== String(st.user?.id || '').toLowerCase());
    if (!others.length) return '';
    const target = sendTarget(st);
    return `<div class="panel"><h2 class="h3">Send to another account on this PS5</h2>
      <p class="detail">The saves are signed for the account you pick, through GarlicSaves, before they go to the PS5. The account you downloaded from keeps its own saves.</p>
      <div class="saves" role="group" aria-label="Send to"><button class="save" data-act="sendto" data-user="" aria-pressed="${!target}"><span class="t" data-no-i18n>${esc(st.user?.name || '')}</span></button>${others.map(u => `
        <button class="save" data-act="sendto" data-user="${esc(u.id)}" aria-pressed="${target?.id === u.id}"><span class="t" data-no-i18n>${esc(u.name)}</span></button>`).join('')}</div></div>`;
  }

  function viewSend() {
    const st = S.state;
    const job = st.job || {};
    const target = sendTarget(st);
    const done = job.kind === 'upload' && job.stage === 'uploaded';
    const edited = (st.slots || []).filter(x => x.modified);
    const summary = edited.length ? `<div class="panel"><h2 class="h3">What’s being sent</h2><ul class="review" style="max-height:none">${edited.map(x => { const ch = sentChanges(x.changes);
      return ch.slice(0, 60).map(c => `<li><span>${esc(missionName(x))}: ${esc(changeLabel(c))}</span><span>${c.count > 1 ? `${nf.format(c.count)} changes` : c.from === '' || c.from == null ? esc(fmtChange(c.to)) : `${esc(fmtChange(c.from))} to ${esc(fmtChange(c.to))}`}</span></li>`).join('')
      + (ch.length > 60 ? `<li><span>${esc(missionName(x))}: and ${nf.format(ch.length - 60)} more changes</span><span></span></li>` : '') ||
      `<li><span>${esc(missionName(x))}</span><span>edited</span></li>`; }).join('')}</ul></div>` : '';
    const all = sortedSlots(st);
    const total = Math.max(st.fileCount || 0, all.length);
    const allList = all.length ? `<div class="panel"><h2 class="h3">All ${total} saves are sent back</h2>
      <p class="detail">Everything the PS5 had for ${esc(st.user?.name || 'this account')} in GTA VI goes back, not only the save you edited. Edited saves carry your changes. The others are sent exactly as downloaded.</p>
      <ul class="review" style="max-height:none">${all.map(x => `<li><span>${esc(label(x))}: ${esc(missionName(x))}</span><span>${x.modified ? 'edited' : 'unchanged'}</span></li>`).join('')}${total > all.length ? `<li><span>${total - all.length} other file${total - all.length > 1 ? 's' : ''}</span><span>unchanged</span></li>` : ''}</ul></div>` : '';
    if (done) {
      return `<section class="title-card"><span class="chip">Done</span><h1>Your save is back on the PS5</h1>
          <p>Start GTA VI and load the save you edited. Check the values in the game before you play on.</p></section>
        <div class="stack">
          <div class="panel stack"><h2 class="h3">If the save won’t load</h2>
            <ol class="how"><li><strong>Delete the GTA VI save on the PS5 again.</strong><span class="path">${PS5_DELETE}.</span></li>
              <li><strong>Click Put the originals back.</strong><span class="path">This swaps your untouched saves back in.</span></li>
              <li><strong>Send the save to the PS5 again from this page.</strong></li></ol>
            <div class="row"><button class="btn danger" data-act="restore" ${running() ? 'disabled' : ''}>${ic('restore')}Put the originals back</button>
              <button class="btn" data-act="go" data-view="edit">Edit more</button></div></div>
          ${jobBox('restore')}
        </div>`;
    }
    if (!st.readyToUpload && !target) {
      return `<section class="title-card"><span class="chip">Step ${stepNo('send', st)}</span><h1>Nothing to send yet</h1><p>Save some edits first. They’ll wait here until you send them.</p></section>
        <div class="stack"><div class="row"><button class="btn primary" data-act="go" data-view="edit">Edit a save</button></div>${accountChoice(st)}${jobBox('restore upload')}${stallSlot}</div>`;
    }
    return `
      <section class="title-card"><span class="chip">Step ${stepNo('send', st)}</span><h1>Send your save back</h1>
        <p>Your edits are encrypted and waiting. The PS5 won’t overwrite a save, so the old ones have to be deleted first. Every save of this account comes back, and the originals stay backed up on this computer.</p></section>
      <div class="stack">
        ${accountChoice(st)}
        ${summary || allList ? `<div class="send-lists">${summary}${allList}</div>` : ''}
        <ol class="how">
          <li><strong>Optional: upload your GTA VI save to PS Plus cloud storage.</strong><span class="path">That gives you a second backup. Turn off auto-sync for GTA VI until you know the edited save works.</span></li>
          <li><strong>${target ? 'Switch the PS5 to that account and delete its GTA VI save.' : 'Delete the GTA VI save on the PS5.'}</strong><span class="path">${PS5_DELETE}, then pick Grand Theft Auto VI.</span>
            <label class="check"><input type="checkbox" data-act="deleted" ${S.deleted ? 'checked' : ''}><span>I deleted the GTA VI save on my PS5</span></label></li>
          <li><strong>Click Send save to PS5, then start the transfer on the PS5.</strong><span class="path">${PS5_TRANSFER}, then pick “Save Garage” and choose Start Transfer.</span></li>
        </ol>
        <div class="row"><button class="btn primary" data-act="upload" ${S.deleted && !running() ? '' : 'disabled'}>${ic('send', 1)}Send save to PS5</button>
          <button class="btn danger" data-act="restore" ${running() ? 'disabled' : ''}>${ic('restore')}Undo all edits</button></div>
        ${jobBox('upload restore')}${stallSlot}
      </div>`;
  }
  // under the job box: the network checklist when the upload sits at "PS5 connected" (renderStall). The slot stays in
  // the page as a live region, so a screen reader reads the checklist out when it appears.
  const stallSlot = '<div class="stall-slot" data-stall role="status"></div>';

  // ---- Credits (issue #36): the projects Save Garage is built on and the people who helped make it, then where the GTA VI
  // artwork and the weapon and vehicle pictures come from, and the licences of the fonts and icons. The art is not covered
  // by the GPL (see art/CREDITS.md and NOTICE). Who did what follows CREDITS.md, in the plain words HelloMoon-1 asked for
  // on #36; the issue and pull request numbers are in CREDITS.md and the README. Names stay as they are (data-no-i18n) and
  // each description is one text, so it translates whole.
  const CREDIT_ART = ['place-leonida-keys-1600.webp', 'place-mount-kalaga-1600.webp', 'texture-sunset-palms-1600.webp', 'extra-vice-city-sign-1600.webp',
    'texture-night-city-1600.webp', 'place-port-gellhorn-1600.webp', 'lucia-portrait-1200.webp', 'jason-portrait-1200.webp'];
  // [project, its GitHub repository, its author, what Save Garage uses from it]; all three are GPL-3.0, as Save Garage is
  const MADE = [
    ['gta6-save-editor', 'https://github.com/CoreyLyu76/gta6-save-editor', 'CoreyLyu76',
      'Save Garage started from it: the local service, the money editor and the GarlicSaves client.'],
    ['GarlicTransfer', 'https://github.com/earthonion/GarlicTransfer', 'earthonion',
      'Save Garage uses its PS5 Data Transfer code and signs in to GarlicSaves the way it does.'],
    ['GTA-VI-61-CheatCodes-Unlocker', 'https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker', 'EizoVoid',
      'Save Garage unlocks the 61 story cheats with its list of where the save keeps each one.'],
    ['gta6-hash-database', 'https://github.com/NotHGM/gta6-hash-database', 'NotHGM',
      'MIT-licensed GTA VI mission, section, stat owner, and JSON key hash tables used for Safe Default story locks and Mission Flag Repair.'],
    ['Neon Tide', 'https://github.com/NeonTideVI/neon-tide', 'NeonTideVI',
      '$2M 4-box checking layout, muscle mass & lean physique keys, criminal profile Professional preset, pocket meds, 13 Fog of War cells, and 143 native stock vehicle builds.'],
    ['ViceHex', 'https://github.com/spk-c/ViceHex', 'spk-c',
      'Bed stash detection, empty checking box filling, missing ordinary ammo cloning, and CRC32 vehicle record inspection/editing.'],
    ['GTA6-SaveEditor', 'https://github.com/marcleon07/GTA6-SaveEditor', 'marcleon07',
      'Lucia ↔ Jason weapon inventory subtree cloning approach.'],
    ['gta-vi-save-tools', 'https://github.com/Twiggy4K/gta-vi-save-tools', 'Twiggy4K',
      'Public format research for bed-stash storage and mirrors (MIT).']];
  // [name, where to find them when it isn't GitHub, what they did]
  const PEOPLE = [
    ['HelloMoon-1', '', 'PS5 Pro send-back support, the PS5 menu names in every language, and troubleshooting for players in China.'],
    ['ImNotTom', '', 'the PS5 Pro findings behind the send-back fix.'],
    ['ShujiJaeger', '', 'the strength, cardio and focus levels and the capacity bars.'],
    ['slaysohard', '(on Discord)', 'the fully unlocked save used to research garages, clothing, properties and the bank tier.']];
  const outLink = (href, text) => `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(text)}</a>`;
  function viewCredits() {
    const pics = (kind, rows) => `<ul class="credit-list">${(rows || []).map(([name, file, page, by, pd]) => `<li><img src="art/${kind}/${esc(file)}" alt="" width="${kind === 'weapons' ? '192" height="96' : '320" height="180'}" loading="lazy" decoding="async">
      <a href="${esc(page)}" target="_blank" rel="noopener noreferrer" data-no-i18n>${esc(name)}</a><span class="by"><span data-no-i18n>${esc(by)}</span>${pd ? ', <em>public domain</em>' : ''}</span></li>`).join('')}</ul>`;
    const made = MADE.map(([name, repo, by, what]) => `<li>
            <h3><a href="${esc(repo)}" target="_blank" rel="noopener noreferrer"><span data-no-i18n>${esc(name)}</span>${ic('external', 1)}</a></h3>
            <p class="made-by">${ic('user')} <span data-no-i18n>${esc(by)}</span> · <span data-no-i18n>GNU GPL v3</span></p>
            <p>${what}</p></li>`).join('');
    // the colon after each name comes from the stylesheet (.people .what::before), in the reader's own punctuation
    const people = PEOPLE.map(([name, where, what]) => `<li><b data-no-i18n>${esc(name)}</b>${where ? ` <span>${where}</span>` : ''}<span class="what">${what}</span></li>`).join('');
    return `
      <section class="title-card"><h1>Credits</h1>
        <p>Save Garage builds on the work of the projects and people below.</p></section>
      <div class="credits">
        <section aria-labelledby="cr-code"><h2 id="cr-code">Built on</h2>
          <ul class="made">${made}</ul></section>
        <section aria-labelledby="cr-people"><h2 id="cr-people">Contributors</h2>
          <ul class="people">${people}</ul></section>
        <section aria-labelledby="cr-art"><h2 id="cr-art">GTA VI artwork</h2><p>From Rockstar Games’ GTA VI website, resized.</p>
          <ul class="src-links" data-no-i18n><li>${outLink('https://www.rockstargames.com/VI/media/artwork-wallpapers', 'rockstargames.com/VI/media/artwork-wallpapers')}</li>
            <li>${outLink('https://www.rockstargames.com/VI/media/screenshots', 'rockstargames.com/VI/media/screenshots')}</li></ul>
          <ul class="thumbs">${CREDIT_ART.map(f => `<li><img${f.includes('portrait') ? ' class="tall"' : ''} src="art/${f}" alt="" width="${f.includes('portrait') ? '900" height="1200' : '1600" height="900'}" loading="lazy" decoding="async"></li>`).join('')}</ul>
          <p class="note">GTA VI artwork © Rockstar Games. Save Garage is a fan-made tool, not made, approved or endorsed by Rockstar Games or Take-Two Interactive.</p></section>
        <section aria-labelledby="cr-pics"><h2 id="cr-pics">Weapons and vehicles</h2>
          <p>Pictures from GTA Wiki (gta.wiki), resized. They show GTA VI and are used as fair use: the wiki’s CC BY-NC-SA 3.0 licence covers its text, not these pictures. Each one links to its file page on the wiki and names who uploaded it.</p>
          <h3>Weapons</h3>${pics('weapons', ART.credits.weapons)}
          <h3>Vehicles</h3>${pics('vehicles', ART.credits.vehicles)}</section>
        <section aria-labelledby="cr-type"><h2 id="cr-type">Fonts and icons</h2>
          <p>Archivo and Onest, SIL Open Font License 1.1. Icons from Lucide, ISC licence, and the GitHub mark from Simple Icons, CC0. The wordmark, the app icon and the gun and ammo icons were drawn for Save Garage.</p>
          <ul class="src-links" data-no-i18n><li>${outLink('fonts/Archivo-OFL.txt', 'Archivo-OFL.txt')}</li><li>${outLink('fonts/Onest-OFL.txt', 'Onest-OFL.txt')}</li><li>${outLink('icons-LICENSE.txt', 'icons-LICENSE.txt')}</li></ul></section>
        <div class="row"><button class="btn primary" data-act="go" data-view="back">Continue${ic('arrow-right', 1)}</button></div>
      </div>`;
  }

  // ---- Help (issue #31): answers for every step, built into the page, so they work offline and in every language (from
  // China, GitHub and savegarage.dev can't always be reached). The answers come from the README's Troubleshooting table,
  // the website guide's troubleshooting and FAQ, and docs/transfer-network.md. Each is a <details> with an id that the
  // Help links on errors (HELP_ERR) and the "PS5 connected" callout (renderStall) open. Each text is whole sentences, so
  // the page translates it.
  const para = (...texts) => texts.map(t => `<p>${t}</p>`).join('');
  const quote = t => `<q>${t}</q>`;                 // a message the page shows, word for word
  const howList = list => `<ol class="how">${list.map(([lead, more]) => `<li><strong>${lead}</strong>${more ? `<div class="path">${more}</div>` : ''}</li>`).join('')}</ol>`;
  // a command to copy: left to right in every language, never translated
  const codeBox = (id, label, text) => `<div class="codebox"><div class="codebox-head"><span data-no-i18n>${label}</span>
      <button class="btn small quiet" type="button" data-act="copy-code" data-code="${id}" aria-describedby="${id}">${ic('copy')}Copy</button></div>
    <pre id="${id}" dir="ltr" data-no-i18n>${esc(text)}</pre></div>`;
  // the firewall rule from docs/transfer-network.md, for an administrator PowerShell in the Windows download's folder
  const PS_RULE = "$program = (Resolve-Path -LiteralPath '.\\app\\python\\python.exe' -ErrorAction Stop).Path\n"
    + "New-NetFirewallRule -DisplayName 'Save Garage PS5 data TCP 1005' -Direction Inbound -Action Allow -Program $program -Profile Private -Protocol TCP -LocalPort 1005 -RemoteAddress LocalSubnet";
  const PS_UNDO = "Remove-NetFirewallRule -DisplayName 'Save Garage PS5 data TCP 1005'";
  const LINUX_PORTS = 'sudo sysctl -w net.ipv4.ip_unprivileged_port_start=1004\nsudo sysctl -w net.ipv4.ip_unprivileged_port_start=1024';
  const osSteps = () => `<dl class="os-steps">${[['Windows', IPV6_HOW.win32], ['Mac', IPV6_HOW.darwin], ['Linux', IPV6_HOW.linux]]
    .map(([os, how]) => `<div><dt data-no-i18n>${os}</dt><dd>${how}</dd></div>`).join('')}</dl>`;
  // what to check when sending back fails with NW-102248-7 or NW-102264-5, or sits at "PS5 connected", in this order:
  // [the step, what Help says under it]. The callout under the job box lists the steps alone.
  const NW_CHECKS = [
    ['Update Save Garage.', para('Click Check for updates at the bottom of the page. An earlier update fixed NW-102248-7 on some consoles.')],
    ['Turn off any VPN or proxy on this computer, including the “TUN” and “system proxy” modes of proxy apps.',
      para('If you need it to reach GarlicSaves, set it to bypass the local network (LAN) instead.')],
    ['Keep the PS5 and this computer on the same home network, not guest Wi-Fi.',
      para('Check for guest Wi-Fi or client isolation. Connecting both to a phone’s hotspot is a quick test: if it works there, the router is the cause.')],
    ['Turn IPv6 on for the network adapter this computer uses.', osSteps()],
    ['On Windows, set the network to Private and allow Python through the firewall.',
      para('When Windows Firewall asks about Python, allow it on private networks. Or add this rule: open PowerShell as administrator in the Save Garage folder, the one with Start Save Garage.bat, and run:')
      + codeBox('ps-rule', 'PowerShell', PS_RULE) + para('To remove the rule later, run:') + codeBox('ps-undo', 'PowerShell', PS_UNDO)],
    ['If a security suite is installed, add an exception for Save Garage instead of turning it off.']];
  const AGAIN = 'Keep this page open. Search again on the PS5 and select Save Garage.';
  const AFTER_DELETE = `${PS5_DELETE}, then pick Grand Theft Auto VI.`;
  // [group, heading, icon, mirrored right to left, [[answer id, question, answer], ...]]
  const HELP = [
    ['connect', 'Connecting and pairing', 'console', 0, [
      ['not-found', 'Find my PS5 finds nothing', para('Check that the PS5 is on and that both devices are on the same home network, not a guest Wi-Fi network.',
        'Then type the PS5’s IP address instead. To find it on the PS5, open Settings, then Network, then Connection Status, then View Connection Status.',
        'When Windows Firewall asks about Python, allow it on private networks.')],
      ['not-listed', 'The PS5 doesn’t list Save Garage Pairing',
        para('Check that the PS5 and this computer are on the same network, and that your firewall allows TCP ports 1004 and 1005 and UDP port 1006 from the PS5.')],
      ['permission', 'Pairing or sending fails at once with a permission error',
        para('On Linux, ports below 1024 need permission. Allow them while you use Save Garage, and set them back afterwards:') + codeBox('linux-ports', 'Linux', LINUX_PORTS)],
      ['ports', quote('Ports 1004 to 1006 are already in use.'), para('Close any other save-transfer tool or another copy of Save Garage.')]]],
    ['signin', 'Signing in to GarlicSaves', 'sign-in', 1, [
      ['code-expired', quote('The code expired before the sign-in was approved.'),
        para('Click Sign in to GarlicSaves again for a new code, and enter it on GarlicSaves before the time shown runs out.')],
      ['refused', quote('GarlicSaves sign-in refused'),
        para('It may have been turned off, or it may have expired. Click Sign in again and approve Save Garage on GarlicSaves once more, then try again.')],
      ['offline', quote('Decryption service offline'), para('Check your internet connection, then try again. GarlicSaves may also be down for a while.')]]],
    ['download', 'Downloading', 'download', 0, [
      ['power', quote('The power-button wait timed out.'),
        para('Download again. When this page asks, hold the PS5 power button for about one second, then let go. It beeps after you let go. Holding it longer turns the PS5 off. You have about 5 minutes.')],
      ['key-busy', quote('GarlicSaves’ key service didn’t answer in time.'),
        para('The GarlicSaves consoles that work out the transfer keys were busy. Before the power prompt, Save Garage tries once more by itself. If that fails too, wait a minute and download again. Nothing is wrong with your PS5 or Save Garage.')],
      ['limited', quote('GarlicSaves is getting too many requests right now, so it is briefly limiting them.'),
        para('GarlicSaves takes only so many requests a minute from each sign-in. Before the power prompt, Save Garage waits as long as GarlicSaves asks, about a minute, and tries once more by itself. If that is limited too, wait a minute and try again. Nothing is wrong with your PS5 or Save Garage.')],
      ['no-answer', quote('The PS5 didn’t answer.'), para('Go back to the PS5 home screen, make sure no other tool is using Data Transfer, and try again.')],
      ['unreadable', 'Some saves couldn’t be read',
        para('GarlicSaves now and then sends back a damaged copy of a save. Save Garage asks for it again twice. Saves that are still damaged are left out. They stay on the PS5 as they are, and you can edit the other saves as usual. Downloading again later may help.')]]],
    ['edit', 'Editing', 'gauge', 0, [
      ['not-in-game', 'My edits don’t show when the game starts',
        para('Each save keeps its own values, and the game starts on the Autosave: it’s the one Continue loads. An edit to another save doesn’t show there.',
          'Load the save you edited in the game, or copy your edits to the Autosave:')
        + howList([['Click Copy to other saves in the bar at the bottom of the page.'], ['Tick the saves you want, or click Pick all, then click Copy edits.'], ['Save them all in one go.']])
        + para('Each edit goes to the same thing in each save, up to what that save allows.')],
      ['cheats', 'How do I use the cheats?',
        para('On the Completion tab, open Cheats and click Unlock all 61 cheats. Then save your edits and send the save back. The list there shows each cheat’s buttons, and an option lets you use them before the story ends.',
          'To use a cheat, press up on the D-pad to take out the phone, then hold L1 and R1 and press its buttons.',
          'Using a cheat in the game turns off trophies and saving for the rest of that session. The game has one more, Super Jump, that can’t be unlocked here yet.')],
      ['zero', 'A balance of 0 can’t be edited', para('The game doesn’t store an empty balance. Get a little money in the game, save, and download again.')],
      ['ammo', 'An ammo type isn’t listed', para('Only ammo a character is carrying is listed. Pick some up in the game, save, and download again.')],
      ['spend', 'Money I added can’t be spent, or the game nearly freezes when it pays',
        para('Older versions, and the experimental option on the Money tab, put money past the bank’s own boxes in extra stacks. The game may not let you spend them, and thousands of stacks make it nearly freeze whenever it pays. On the Money tab, click Make it spendable: it sets the bank to what its own boxes hold and empties the stacks.')]]],
    ['send', 'Sending back', 'send', 1, [
      ['nw', 'Sending back fails with NW-102248-7, NW-102264-5 or NW-102265-6, or stops after “PS5 connected”',
        para('This is nearly always caused by the network on this computer or at home. Check these, in this order:') + howList(NW_CHECKS)
        + para('Running Save Garage as administrator isn’t needed. Only adding the firewall rule needs an administrator PowerShell.', AGAIN)],
      ['ipv6', quote('This transfer needs IPv6 on the local network.'),
        para('Some PS5 consoles fetch the save over IPv6, even when everything else uses IPv4. The page names the network adapter this computer uses for the PS5 and says how to turn IPv6 on for it. Nothing needs to change on the router.', AGAIN)],
      ['nothing', 'The PS5 says there’s nothing to transfer',
        para('The PS5 still has a GTA VI save, so it has nothing to receive. Delete the save on the PS5, then open Data Transfer again.') + `<p class="path">${AFTER_DELETE}</p>`
        + para('If PS Plus auto-sync is on for GTA VI, it can put the save back from cloud storage after you delete it. Turn off auto-sync for GTA VI until you know the edited save works.')],
      ['user-data', 'The PS5 asks what to transfer', para('Pick user data. It’s the right option for sending your saves back.')],
      ['wont-load', 'If the save won’t load',
        howList([['Delete the GTA VI save on the PS5 again.', AFTER_DELETE], ['On the Send back step, click Put the originals back.', 'This swaps your untouched saves back in.'], ['Send the saves to the PS5 again.']])
        + para('Then try fewer edits, starting with ones labelled Tested on PS5.')]]],
    ['updates', 'Updates', 'refresh', 0, [
      ['update', 'How do I update Save Garage?',
        para('You don’t have to. Save Garage downloads new versions in the background, checks their signature and installs them the next time you start it. When an update is ready, Restart now at the bottom of the page installs it straight away.',
          'Updates never touch your saves, your backups or your sign-in. The version you have is shown at the bottom of the page.')],
      ['update-failed', 'The bottom of the page says “Update failed”',
        para('Nothing changed, and Save Garage stays on the version you have. A download that didn’t finish or failed a check is tried again at the next check, or when you click Check for updates. The file update/update.log in the data folder says what happened.')],
      ['github', quote('Couldn’t reach GitHub to check for updates.'),
        para('Save Garage keeps working on the version you have. It checks again when it starts and every 6 hours, or when you click Check for updates.')]]]];

  function viewHelp() {
    const toc = HELP.map(([g, name, icon, flip]) => `<li><a href="#help-${g}">${ic(icon, flip)}<span>${name}</span></a></li>`).join('');
    const groups = HELP.map(([g, name, icon, flip, list]) => `
        <section class="help-group" id="help-${g}" aria-labelledby="help-${g}-h">
          <h2 id="help-${g}-h" tabindex="-1"><span class="porthole" aria-hidden="true">${ic(icon, flip)}</span>${name}</h2>
          <div class="qa-list">${list.map(([id, q, a]) => `
            <details class="qa" id="help-${id}" data-keep="help-${id}" ${S.keep['help-' + id] ? 'open' : ''}><summary><span class="qa-q">${q}</span>${ic('chevron-down')}</summary>
              <div class="qa-a">${a}</div></details>`).join('')}</div>
        </section>`).join('');
    return `
      <section class="title-card"><h1>Help</h1>
        <p>Find the message or the problem you see. When a step fails, Show details lists what happened.</p></section>
      <div class="help">
        <nav class="help-toc" aria-label="Help"><ol>${toc}</ol></nav>
        <div class="help-groups">${groups}
          <p class="note help-more">More answers are on the Save Garage website: <a href="https://savegarage.dev/guide#troubleshooting" target="_blank" rel="noopener noreferrer" data-no-i18n>savegarage.dev</a></p>
          <div class="row"><button class="btn primary" data-act="go" data-view="back">Continue${ic('arrow-right', 1)}</button></div>
        </div>
      </div>`;
  }

  // a Help link: the Help view at a group, with one answer open; text: "Help" on an error, "More help" in a callout
  const helpLink = (group, entry, text = 'Help') => `<button class="link help-link" type="button" data-act="go" data-view="help" data-help="${group}"${entry ? ` data-entry="${entry}"` : ''}>${ic('help', 1)}${text}</button>`;
  // the Help an error has: [group, answer], by its code (a permission error on Linux has its own)
  const HELP_ERR = {
    console_not_found: ['connect', 'not-found'], pair_failed: ['connect', 'not-listed'], port_in_use: ['connect', 'ports'],
    garlic_unreachable: ['signin', 'offline'], garlic_unavailable: ['signin', 'offline'], key_disabled: ['signin', 'refused'], garlic_key_disabled: ['signin', 'refused'],
    power_timeout: ['download', 'power'], key_timeout: ['download', 'key-busy'], key_rate_limited: ['download', 'limited'], garlic_rate_limited: ['download', 'limited'],
    console_timeout: ['download', 'no-answer'], decrypt_bad: ['download', 'unreadable'], download_failed: ['download'], upload_failed: ['send', 'nw']};
  const errHelp = (code, perm) => { const t = perm ? ['connect', 'permission'] : HELP_ERR[code]; return t ? `<div class="row">${helpLink(...t)}</div>` : ''; };
  // the Help view's group, with the answer open, scrolled to and focused
  function helpGo(group, entry) {
    const d = entry && document.getElementById('help-' + entry), sec = document.getElementById('help-' + group);
    if (d) d.open = true;
    const to = d || sec;
    if (!to) return;
    to.scrollIntoView({block: 'start', behavior: motionOK() ? 'smooth' : 'auto'});
    (d ? d.querySelector('summary') : sec.querySelector('h2')).focus({preventScroll: true});
  }

  const changeLabel = c => c.label || ({bank: 'Bank account', savings: 'Family Savings', cash: 'Cash', stash: 'Bed stash', meds: 'Pocket meds', vehicle: 'Vehicle', mission: 'Mission'})[c.kind] || c.kind;
  // a saved save's changes (slot.changes) as the Send back step lists them: the engine names each cheat it unlocked
  // ("Cheat unlocked: Drunk", docs/API.md), up to 61 lines, so those are one line with their count
  const CHEAT_LINES = [['Cheat unlocked: ', 'Cheats unlocked'], ['Cheat tracker completed: ', 'Cheat trackers completed']];
  function sentChanges(list) {
    const out = [], group = {};
    for (const c of list || []) {
      const name = CHEAT_LINES.find(([pre]) => String(c.label || '').startsWith(pre))?.[1];
      if (!name) out.push(c);
      else if (group[name]) { group[name].count += c.count || 1; group[name].label = name; }
      else out.push(group[name] = {...c, count: c.count || 1});
    }
    return out;
  }
  const fmtChange = v => typeof v === 'boolean' ? (v ? 'yes' : 'no') : typeof v === 'number' ? (Number.isInteger(v) ? nf.format(v) : nf2.format(v)) : String(v);

  // ------------------------------------------------------------ job box
  // a PS5 asked for IPv6 data (issue #7) and the adapter carrying its connection has no link-local IPv6 address
  // (job.hint from upload_network_hint, PR #14): how to turn it on, for the computer's system. The upload keeps
  // waiting, so the player can turn IPv6 on and pick Save Garage on the PS5 again.
  function uploadNetworkHelp(hint) {
    if (hint?.code === 'ipv6_data_unreached') {
      return `<div class="callout ipv6" role="status"><strong>The PS5 connected, but the IPv6 data connection has not reached TCP port 1005.</strong>
        <div>Use the same home network on both devices. Check for guest Wi-Fi or client isolation.</div>
        ${hint.platform === 'win32' ? '<div>On Windows, see app/docs/transfer-network.md for the private-network firewall repair.</div>' : ''}
        <div>Keep this page open. Search again on the PS5 and select Save Garage.</div>
        <div class="row">${helpLink('send', 'nw', 'More help')}</div></div>`;
    }
    if (hint?.code !== 'local_ipv6') return '';
    const steps = IPV6_HOW[hint.platform] || IPV6_HOW.linux;
    return `<div class="callout ipv6" role="status"><div><strong>This transfer needs IPv6 on the local network.</strong>
      ${hint.adapter ? `<div><span>Network adapter</span>: <b data-no-i18n>${esc(hint.adapter)}</b></div>` : ''}
      <div>${esc(steps)}</div><div>Keep this page open. Search again on the PS5 and select Save Garage.</div>
      <div class="row">${helpLink('send', 'ipv6', 'More help')}</div></div></div>`;
  }

  // the upload has sat at "PS5 connected" for about a minute (trackStall): the PS5 has most likely shown NW-102248-7 or
  // NW-102264-5, which the network on this computer or at home nearly always causes. The checklist goes once the
  // transfer moves on.
  const STALL_MS = 60000;
  function renderStall() {
    const on = !!S.stall && Date.now() - S.stall.since >= STALL_MS;
    const html = on ? `<div class="callout stall"><strong>The PS5 connected, but the transfer hasn’t started.</strong>
        <div>If the PS5 shows NW-102248-7 or NW-102264-5, check these, in this order:</div>
        <ol>${NW_CHECKS.map(([lead]) => `<li>${lead}</li>`).join('')}</ol>
        <div>${AGAIN}</div>
        <div class="row">${helpLink('send', 'nw', 'More help')}</div></div>` : '';
    for (const box of $$('[data-stall]')) if (box.dataset.html !== html) { box.innerHTML = html; box.dataset.html = html; }
  }

  function renderJob() {
    const st = S.state;
    if (!st) return;
    const job = st.job || {};
    for (const box of $$('[data-job]')) {
      const kinds = box.dataset.job.split(' ');
      const err = S.localError;
      let html = '';
      if (err) {
        html = `<div class="job err"><div class="stage">${esc(ERR[err.code] || ERR.internal)}</div>${err.detail ? `<div class="detail">${esc(err.detail)}</div>` : ''}${signinFix(err.code, kinds[0])}${errHelp(err.code)}</div>`;
      } else if (kinds.includes(job.kind) && job.status !== 'idle') {
        const stage = STAGE[job.stage] || job.stage || '';
        if (job.status === 'running') {
          const p = job.progress;
          const pct = p && p.total ? Math.round(100 * p.files / p.total) : null;
          html = `<div class="job"><div class="stage">${esc(stage)}</div>
            ${p ? `<div class="detail">${p.total ? `File ${p.files} of ${p.total}` : `${p.files} files so far`}</div>` : ''}
            ${job.stage === 'key_rate_wait' && job.wait != null ? `<div class="detail">Trying again in ${esc(job.wait)} s</div>` : ''}
            <div class="bar ${pct != null ? 'fixed' : ''}"><span ${pct != null ? `style="width:${pct}%"` : ''}></span></div>
            ${stageList(job)}
            ${job.needPower ? `<div class="power"><svg viewBox="0 0 48 48" aria-hidden="true"><path d="M15 12a16 16 0 1 0 18 0"/><line x1="24" y1="5" x2="24" y2="22"/></svg>
              <div><strong>Hold the PS5 power button for about one second</strong>Then let go. The PS5 beeps and restarts into transfer mode. Holding it longer turns the PS5 off. You have about 5 minutes.</div></div>` : ''}
            ${job.stage === 'choose_account' && job.accounts ? `<div class="accounts"><strong>Which account’s save do you want to edit?</strong>
              <div class="row">${job.accounts.map(a => `<button class="btn primary" data-act="choose-account" data-owner="${esc(a.id)}">${ic('user')}<span data-no-i18n>${esc(a.name)}</span></button>`).join('')}</div>
              <div class="detail">These accounts each have a GTA VI save on this PS5.</div></div>` : ''}
            ${uploadNetworkHelp(job.hint)}
            ${job.hint === 'console_has_save' ? `<div class="callout">The PS5 still has a GTA VI save, so it has nothing to receive. Delete the save on the PS5, then open Data Transfer again.
              <div class="row">${helpLink('send', 'nothing', 'More help')}</div></div>` : ''}
            ${['waiting_console', 'pair_waiting_console', 'connecting', 'key_retry', 'key_rate_wait', 'need_power', 'choose_account'].includes(job.stage) ? '<div class="row"><button class="link" data-act="cancel">Cancel</button></div>' : ''}
            ${logBlock(job)}</div>`;
        } else if (job.status === 'error') {
          const code = job.error?.code || 'internal';
          const detail = job.error?.detail || '';
          const perm = /PermissionError/.test(detail);
          html = `<div class="job err"><div class="stage">${esc(ERR[code] || ERR.internal)}</div>
            ${perm ? '<div class="detail">This computer isn’t allowed to use ports 1004 to 1006. On Linux, run sudo sysctl -w net.ipv4.ip_unprivileged_port_start=1004 in a terminal, then try again.</div>' : ''}
            ${detail && !perm ? `<div class="detail">${esc(detail)}</div>` : ''}${signinFix(code, job.kind)}${errHelp(code, perm)}${logBlock(job)}</div>`;
        } else if (job.status === 'done') {
          html = `<div class="job ok"><div class="stage">${esc(stage)}</div></div>`;
        }
      }
      if (box.dataset.html !== html) {           // only real changes: the page translates what it shows, and keeps focus
        const open = box.querySelector('details')?.open;
        box.innerHTML = html; box.dataset.html = html;
        if (open && box.querySelector('details')) box.querySelector('details').open = true;
      }
    }
    renderStall();
  }

  // for an error a sign-in fixes: GarlicSaves refused the sign-in (Sign in again), or there is none yet; kind: the job's
  // kind or the step's job box, to come back to that step once signed in
  function signinFix(code, kind) {
    if (!S.state?.garlic) return '';
    const back = SIGNIN_BACK[kind] || '';
    if (['key_disabled', 'garlic_key_disabled'].includes(code)) return `<div class="row"><button class="btn small primary" data-act="signin" data-back="${back}">${ic('sign-in', 1)}Sign in again</button></div>`;
    if (code === 'not_signed_in') return `<div class="row"><button class="btn small primary" data-act="signin" data-back="${back}">${ic('sign-in', 1)}Sign in to GarlicSaves</button></div>`;
    return '';
  }

  // the stages a job goes through, using the job's own stage names: done, current, to come
  const STAGES = {pair: ['pair_waiting_console', 'pair_reading', 'paired'], download: ['connecting', 'need_power', 'reading_list', 'downloading', 'decrypting', 'ready'],
    patch: ['patching', 'encrypting', 'importing', 'ready_to_upload'], upload: ['preparing', 'waiting_console', 'console_connected', 'transferring', 'uploaded']};
  const STAGE_AT = {key_retry: 'connecting', key_rate_wait: 'connecting', choose_account: 'reading_list', resigning: 'preparing', resign_check: 'preparing'};
  function stageList(job) {
    const list = STAGES[job.kind], at = list ? list.indexOf(STAGE_AT[job.stage] || job.stage) : -1;
    if (at < 0) return '';
    return `<ol class="stages">${list.map((k, i) => `<li${i < at ? ' class="done"' : i === at ? ' aria-current="step"' : ''}>${esc(STAGE[k])}</li>`).join('')}</ol>`;
  }

  // tabindex: a long log scrolls inside its box, so the keyboard can scroll it too
  const logBlock = job => (job.log || []).length ? `<details class="log"><summary>Show details</summary><pre tabindex="0">${esc(job.log.map(l => l.m).join('\n'))}</pre></details>` : '';

  // ------------------------------------------------------------ pending bar
  // ---- copying one save's edits to others (issue #27): the server matches each edit to the same thing in each save
  const otherSlots = (st, s) => (st.slots || []).filter(x => x.file !== s.file);
  const dirtySlots = st => (st.slots || []).filter(x => S.drafts[x.file] && dirty(x) && editCount(draftOf(x.file), x.file));
  const copyButton = st => (st.slots || []).length > 1 ? ` <button class="btn" data-act="copy-open" aria-expanded="${S.copyOpen}">${ic('copy')}Copy to other saves</button>` : '';
  // one job for every save with edits not saved yet; on a save already saved it names the others
  function saveAllButton(st, busy) {
    const list = dirtySlots(st), k = list.length, here = list.some(x => x.file === S.slot), others = k - (here ? 1 : 0);
    const text = here ? (k > 1 ? `Save edits to all ${k} saves` : '') : others === 1 ? 'Save edits to the other save' : others > 1 ? `Save edits to the other ${others} saves` : '';
    return text ? ` <button class="btn" data-act="save-all" ${busy ? 'disabled' : ''}>${busy && !here && st.job.kind === 'patch' ? 'Saving…' : text}</button>` : '';
  }
  function copyPanel(st, s) {
    const rows = otherSlots(st, s).map(x => `<label class="copy-to"><input type="checkbox" data-copy-to="${esc(x.file)}" ${S.copyTo[x.file] ? 'checked' : ''}>
        <span class="k">${label(x)}</span> <span data-no-i18n>${esc(missionName(x))}</span></label>`).join('');
    return `<div class="copy-panel"><p><strong>Copy this save’s edits to:</strong> Each edit goes to the same thing in the other save: the bank, an ammo type, a stat or a World setting. Anything a save doesn’t have is left out.</p>
      <div class="copy-list">${rows}</div>
      <div class="row"><button class="btn small" data-act="copy-all">Pick all</button><button class="btn small quiet" data-act="copy-cancel">Cancel</button>
        <button class="btn" data-act="copy-run" ${S.copyBusy ? 'disabled aria-busy="true"' : ''}>${ic(S.copyBusy ? 'spinner' : 'copy')}${S.copyBusy ? 'Copying…' : 'Copy edits'}</button></div></div>`;
  }
  // the copied edits join what that save already has; the same field takes the copied value
  function mergeDraft(file, e) {
    const slot = slotOf(file);
    if (slot) seedDraft(slot);
    const d = draftOf(file);
    d.stacksOn = d.stacksOn || {}; d.repairOn = d.repairOn || {};
    for (const c of e.money || []) {
      const k = `${c.inv}:${c.idx}`;
      d.money[k] = c;
      if (c.stacks) d.stacksOn[k] = true;
      if (c.repair) d.repairOn[k] = true;
    }
    for (const c of e.ammo || []) d.ammo[`${c.inv}:${c.idx}`] = c;
    for (const c of e.meds || []) d.meds[`${c.inv}:${c.idx}`] = c;
    for (const c of e.stats || []) d.stats[`${c.group}:${c.row}`] = c;
    for (const [k, v] of Object.entries(e.world || {})) {
      if ((k === 'levels' || k === 'growth') && v && typeof v === 'object') {
        const cur = d.world[k] || {};
        for (const [who, c] of Object.entries(v)) cur[who] = {...(cur[who] || {}), ...c};
        d.world[k] = cur;
      } else if ((k === 'lucia' || k === 'jason') && v && typeof v === 'object') d.world[k] = {...(d.world[k] || {}), ...v};
      else d.world[k] = v;
    }
    d.completion = {...(d.completion || {}), ...(e.completion || {})};
    for (const [who, ids] of Object.entries(e.guns || {})) {
      if (who === 'clone' && ids && typeof ids === 'object') {
        d.guns.clone = d.guns.clone || {};
        for (const [w2, arr] of Object.entries(ids)) d.guns.clone[w2] = [...new Set([...(d.guns.clone[w2] || []), ...(arr || [])])];
      } else if (ids === 'all') d.guns[who] = 'all';
      else if (Array.isArray(ids)) d.guns[who] = [...new Set([...(Array.isArray(d.guns[who]) ? d.guns[who] : []), ...ids])];
    }
  }

  function renderPending() {
    const st = S.state;
    const s = slotOf(S.slot);
    if (!st || viewFor(st) !== 'edit' || !s) { hideBar(false); return; }
    const d = draftOf(s.file);
    const n = editCount(d, s.file);
    const isDirty = dirty(s);
    const busy = running();
    if (!n && !s.modified) { hideBar(true); return; }
    const w = d.world || {}, now = S.world[s.file], P = now?.player, F = now?.fog;
    const who = k => P?.characters?.find(x => x.key === k);
    const worldList = [w.time && {label: 'Time of day', value: now ? `${two(now.clock.hour)}:${two(now.clock.minute)}` : '', newValue: `${two(w.time.hour)}:${two(w.time.minute)}`},
      w.health != null && {label: 'Health', value: now ? now.health : '', newValue: w.health},
      w.armour && {label: 'Armour', value: now ? now.armour : '', newValue: 'full'},
      w.fog && {label: 'Map regions uncovered', value: F ? F.regions : '', newValue: F ? F.regions + F.missing : 'all known'},
      ...['lucia', 'jason'].flatMap(k => {
        const e = w[k], c = who(k), name = c?.name || (k === 'lucia' ? 'Lucia' : 'Jason');
        return !e ? [] : [e.meter && {label: `Special meter (${name})`, value: c?.meter ?? '', newValue: P?.meterFull ?? 100},
          e.skills != null && {label: `Skills (${name})`, value: c?.skills ? Math.min(...c.skills) : '', newValue: e.skills},
          e.profile != null && {label: `Criminal profile (${name})`, value: c?.profile ?? '', newValue: e.profile},
          e.profileLevel != null && {label: `Criminal profile level (${name})`, value: c?.profileLevel ?? '', newValue: e.profileLevel},
          e.vest && {label: `Vest (${name})`, value: c?.vest?.armour ?? '', newValue: P?.vestArmour ?? 150}];
      }),
      ...Object.entries(w.levels || {}).flatMap(([k, ch]) => {
        const c = now?.levels?.characters?.find(x => x.key === k), name = c?.name || (k === 'lucia' ? 'Lucia' : 'Jason');
        return Object.entries(ch || {}).map(([a, v]) => a === 'lean'
          ? {label: `Lean physique (${name})`, value: '', newValue: 'lean'}
          : {label: LEVEL_REVIEW[a] ? LEVEL_REVIEW[a](name) : a, value: c?.levels?.[a] ? c.levels[a].value + 1 : '', newValue: v + 1});
      }),
      ...Object.entries(w.growth || {}).flatMap(([k, ch]) => {
        const c = now?.growth?.characters?.find(x => x.key === k), name = c?.name || (k === 'lucia' ? 'Lucia' : 'Jason');
        return Object.entries(ch || {}).map(([q, v]) => ({label: `${CAPACITY_REVIEW[q] || q} (${name})`, value: c?.capacities?.[q]?.value ?? '', newValue: v}));
      }),
      w.relationship != null && {label: 'Relationship', value: P?.relationship?.value ?? '', newValue: w.relationship}].filter(Boolean);
    const cp = d.completion || {};
    const compList = [cp.compendium && {label: 'Compendium: ' + cp.compendium.groups.join(' and '), value: '', newValue: 'discovered'},
      cp.discovery && {label: 'Map: every shop and place', value: '', newValue: 'discovered'},
      cp.challenges && {label: 'Challenges: ' + (cp.challenges.categories === 'all' ? 'every category' : cp.challenges.categories.join(', ')), value: '', newValue: 'completed'},
      cp.gyms && {label: 'Gym memberships: ' + (cp.gyms.gyms === 'all' ? 'all' : cp.gyms.gyms.length), value: '', newValue: 'owned'},
      cp.activities && {label: 'Meditation spots: all, as ' + (cp.activities.character === 'jason' ? 'Jason' : 'Lucia'), value: '', newValue: 'completed'},
      cp.robberies && {label: 'Robberies: ' + cp.robberies.lines.join(', '), value: '', newValue: 'fully hit'},
      cp.fencing && {label: 'Fencing: ' + cp.fencing.lines.join(', '), value: '', newValue: 'completed'},
      cp.activities2 && {label: 'Activities: ' + cp.activities2.lines.join(', '), value: '', newValue: 'completed'},
      cp.hoops && {label: 'Basketball hoops: all', value: '', newValue: 'scored'},
      cp.vehicles && {label: 'Vehicle compendium: up to 200 base models', value: '', newValue: 'discovered'},
      cp.collectibles && {label: 'Collectibles: ' + cp.collectibles.categories.join(', '), value: '', newValue: 'found'},
      cp.postStory100 && {label: 'Safe Default: Post-Story 100% Checklist Only (story locked)', value: '', newValue: '100.0%'},
      ...cheatReview(cp.cheats, S.comp[s.file]?.cheats)].filter(Boolean);
    const missionList = Object.values(d.missions || {}).map(o => ({
      label: `Mission (${o.storyProtected ? 'Main Story' : 'Side/Optional'}): ${o.title || o.id}`,
      value: o.prevState || '',
      newValue: o.action === 'complete' ? 'Completed (+ blip clear & gate sync)' : 'Active/Re-Trigger (+ blip on)',
    }));
    const gunList = [
      ...Object.entries(d.guns || {}).filter(([k, v]) => k !== 'clone' && (v === 'all' || (v || []).length))
        .map(([k, v]) => ({label: `Guns added (${k === 'lucia' ? 'Lucia' : 'Jason'})`, value: '', newValue: v === 'all' ? 'all verified' : v.length})),
      ...Object.entries(d.guns?.clone || {}).filter(([, v]) => (v || []).length)
        .map(([k, v]) => ({label: `Guns cloned (${k === 'lucia' ? 'Lucia' : 'Jason'})`, value: '', newValue: v.length}))];
    const vehList = [
      ...Object.values(d.vehicles?.edits || {}).map(c => ({
        label: c.label || `Vehicle #${c.row + 1}`,
        value: c.newValue !== c.value ? (c.value ?? '') : '',
        newValue: [c.newValue !== c.value ? c.newValue : '', c.repairLights ? 'lights repaired' : '', c.resetCondition ? 'condition reset' : '', c.resetNormalized ? 'refueled' : ''].filter(Boolean).join(', ') || 'updated'
      })),
      ...(d.vehicles?.add || []).map(id => {
        const cat = (S.veh[s.file]?.catalog || []).find(x => x.id === id);
        return {label: `Add vehicle (${cat?.label || id})`, value: '', newValue: 'stock'};
      })];
    const list = [...Object.values(d.money), ...Object.values(d.ammo), ...Object.values(d.meds || {}), ...gunList, ...vehList, ...missionList, ...Object.values(d.stats), ...worldList, ...Object.values(d.raw || {}), ...compList];
    const html = !n && s.modified && !isDirty
      ? `<div class="sum"><span id="pending-title">Edits waiting to be sent</span><small><span data-no-i18n>${esc(missionName(s))}.</span> They were saved earlier. Send them to the PS5, or undo them on the Send back step.</small></div>
         <div class="row"><button class="btn primary" data-act="go" data-view="send">${ic('send', 1)}Go to send back</button></div>`
      : isDirty
      ? `<div class="sum"><span id="pending-title">${n === 1 ? '1 change not saved yet' : `${n} changes not saved yet`}</span><small><span data-no-i18n>${esc(missionName(s))}.</span> Saving encrypts the save through GarlicSaves and gets it ready to send.</small></div>
         <div class="row"><button class="btn quiet" data-act="review" aria-expanded="${S.reviewOpen}">${S.reviewOpen ? 'Hide list' : 'Review'}</button>
           <button class="btn quiet" data-act="discard">Discard</button>${copyButton(st)}${saveAllButton(st, busy)}
           <button class="btn primary" data-act="save" ${busy ? 'disabled' : ''}${busy && st.job.kind === 'patch' ? ' aria-busy="true"' : ''}>${ic(busy && st.job.kind === 'patch' ? 'spinner' : 'save')}${busy && st.job.kind === 'patch' ? 'Saving…' : 'Save edits to this save'}</button></div>`
      : `<div class="sum"><span id="pending-title">Edits saved</span><small><span data-no-i18n>${esc(missionName(s))}.</span> ${n === 1 ? '1 change.' : `${n} changes.`} Edit another save, or send them back to the PS5.</small></div>
         <div class="row"><button class="btn quiet" data-act="review" aria-expanded="${S.reviewOpen}">${S.reviewOpen ? 'Hide list' : 'Review'}</button>${copyButton(st)}${saveAllButton(st, busy)}
           <button class="btn primary" data-act="go" data-view="send">${ic('send', 1)}Go to send back</button></div>`;
    const review = S.reviewOpen ? `<ul class="review">${list.map(c => `<li><span>${esc(c.label || 'Change')}</span><span>${c.value === '' || c.value == null ? esc(fmtChange(c.newValue)) : `${esc(fmtChange(c.value))} to ${esc(fmtChange(c.newValue))}`}</span></li>`).join('')}</ul>` : '';
    const job = st.job || {};
    const jobLine = job.kind === 'patch' && job.status !== 'idle' && !(job.status === 'done' && !isDirty)
      ? `<div class="job-line">${job.status === 'error' ? `<span class="risk danger">${sign('danger')}${esc(ERR[job.error?.code] || ERR.internal)}</span>${signinFix(job.error?.code, 'patch')}` : `<span class="pill"><span class="dot ${job.status === 'done' ? 'ok' : 'wait'}"></span>${esc(STAGE[job.stage] || job.stage)}</span>${job.slotCount > 1 && job.slotIndex ? ` <small>Save ${job.slotIndex} of ${job.slotCount}</small>` : ''}`}</div>` : '';
    const full = html + jobLine + (S.copyOpen ? copyPanel(st, s) : '') + review;
    if (pendingEl.dataset.html !== full) { pendingEl.innerHTML = full; pendingEl.dataset.html = full; }
    const rising = pendingEl.hidden || pendingEl.classList.contains('is-leaving');
    pendingEl.classList.remove('is-leaving');
    pendingEl.hidden = false;
    if (rising && motionOK()) { pendingEl.classList.remove('is-rising'); void pendingEl.offsetWidth; pendingEl.classList.add('is-rising'); }   // the bar rises with the first change
    barHeight();
  }

  // the bar leaves when everything is saved or discarded (animated), or at once when the Edit step is left
  function hideBar(animate) {
    if (pendingEl.hidden) return;
    if (!animate || !motionOK()) { pendingEl.hidden = true; pendingEl.classList.remove('is-leaving'); barHeight(); return; }
    if (pendingEl.classList.contains('is-leaving')) return;
    pendingEl.classList.add('is-leaving');
    const done = () => { if (!pendingEl.classList.contains('is-leaving')) return; pendingEl.hidden = true; pendingEl.classList.remove('is-leaving'); barHeight(); };
    pendingEl.addEventListener('animationend', done, {once: true});
    setTimeout(done, 400);
  }
  // the page keeps room for the bar, and toasts sit above it
  const barHeight = () => document.documentElement.style.setProperty('--bar-h', pendingEl.hidden ? '0px' : pendingEl.offsetHeight + 'px');
  new ResizeObserver(barHeight).observe(pendingEl);

  // ------------------------------------------------------------ input handling
  function onEdit(el) {
    const s = slotOf(S.slot);
    if (!s) return;
    const kind = el.dataset.edit;
    const bucket = kind === 'stat' ? 'stats' : kind;
    const key = el.dataset.key;
    const d = draftOf(s.file);
    const cellEl = el.closest('.cell') || el.closest('tr');
    let newValue, orig = JSON.parse(el.dataset.orig ?? 'null'), same;
    if (el.type === 'checkbox') {
      newValue = el.checked;
      orig = el.dataset.orig === '1';
      same = newValue === orig;
      const lab = el.closest('label');
      if (lab && lab.lastChild && lab.lastChild.nodeType === 3) lab.lastChild.textContent = ' ' + (el.closest('table') ? String(newValue) : (newValue ? 'Yes' : 'No'));
    } else {
      newValue = fromDisplay(el.value, el.dataset.unit, el.dataset.type);
      same = el.value.trim() === el.dataset.init;
      const max = Number(el.max), min = Number(el.min);
      const bad = !same && (newValue === null || (el.max !== '' && newValue > max * (el.dataset.unit === 'ms' ? 3600000 : el.dataset.unit === 'distance' ? 1000 : 1)) || newValue < (Number.isFinite(min) ? min : 0));
      el.setAttribute('aria-invalid', bad ? 'true' : 'false');
      if (bad) { delete d[bucket][key]; mark(cellEl, false, el); renderPending(); renderCounts(); return; }
    }
    const fix = kind === 'money' && repairOn(s.file, key);
    if (same && !fix) delete d[bucket][key];
    else {
      const base = {value: orig, newValue: same ? orig : newValue, label: el.dataset.label || ''};
      d[bucket][key] = kind === 'stat'
        ? {group: el.dataset.group, row: +el.dataset.row, base: +el.dataset.base, qual: +el.dataset.qual, owner: +el.dataset.owner, ...base}
        : {inv: +el.dataset.inv, idx: +el.dataset.idx, ...base, ...(kind === 'money' && stacksOn(s.file, key) ? {stacks: true} : {}),
           ...(fix ? {repair: true} : {})};
    }
    mark(cellEl, !same, el);
    if (kind === 'stat') updateTotal(el);
    if (kind === 'money') { const f = $(`[data-face="${key}"]`); if (f) f.textContent = '$' + nf.format(same ? orig : newValue); }   // the bank card shows the new balance
    renderPending();
    renderCounts();
  }

  // a money amount that jumps (Max) rolls from the old value to the new one; typing never animates
  function roll(el, from, to) {
    if (!motionOK() || from === to) return;
    const t0 = performance.now(), dur = 420, ease = t => 1 - Math.pow(1 - t, 3);
    const tick = now => { const t = Math.min(1, (now - t0) / dur); el.textContent = '$' + nf.format(Math.round(from + (to - from) * ease(t))); if (t < 1) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }

  function mark(cellEl, changed, el) {
    if (!cellEl) return;
    cellEl.classList.toggle('changed', changed);
    const was = cellEl.querySelector('.was');
    if (was) was.textContent = changed ? (el.type === 'checkbox' ? 'was ' + (el.dataset.orig === '1' ? 'yes' : 'no') : 'was ' + (el.dataset.was || el.dataset.init)) : '';
  }

  function updateTotal(el) {
    const wrap = el.closest('[data-spec]');
    const total = wrap && wrap.querySelector('[data-total]');
    if (!total) return;
    const ins = $$('input[data-edit]', wrap);
    const unit = ins[0]?.dataset.unit;
    const sum = ins.reduce((a, x) => a + (fromDisplay(x.value, x.dataset.unit, x.dataset.type) ?? JSON.parse(x.dataset.orig)), 0);
    total.value = toDisplay(sum, unit);
  }

  // ------------------------------------------------------------ events
  document.addEventListener('toggle', e => { const k = e.target?.dataset?.keep; if (k) S.keep[k] = e.target.open; }, true);
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-act]');
    if (!b || b.disabled) return;
    const a = b.dataset.act;
    if (a === 'deleted') { S.deleted = b.checked; const up = $('[data-act="upload"]'); if (up) up.disabled = !(S.deleted && !running()); return; }
    if (a === 'pick-exp') {
      S.compExp[S.slot] = b.checked;
      const ps = draftOf(S.slot).completion?.postStory100;
      if (ps) { ps.include_experimental = b.checked; schedulePreview(S.slot); renderPending(); }
      return;
    }
    if (a === 'update-auto') {                  // saved in data/config.json as autoUpdate
      const on = b.checked;
      S.updAuto = on;
      api('/api/update/settings', {auto: on}).then(u => { if (S.state) S.state.update = u; })
        .catch(e => toast(ERR[e.code] || ERR.internal)).finally(() => { S.updAuto = null; renderUpdate(); });
      return;
    }
    if (b.tagName === 'A') return;
    e.preventDefault();
    if (a === 'go') {
      const v = b.dataset.view;
      if (SIDE.includes(v) && !SIDE.includes(S.manualView)) S.sideFrom = S.manualView;   // Credits and Help come back to this step
      S.localError = null; S.manualView = v === 'back' ? S.sideFrom || null : v; if (v !== 'signin') S.signinFor = null; S.mainKey = '';
      renderRoute(); renderMain(); renderSigninLeft(); renderJob(); renderPending();
      if (v === 'help' && b.dataset.help) { helpGo(b.dataset.help, b.dataset.entry); return; }   // a Help link: its answer, open
      const top = !!b.closest('.foot') || v === 'back';   // Credits, Help and back from the footer: from the bottom of the page to the top
      if (top) window.scrollTo({top: 0}); main.focus({preventScroll: !top}); return;
    }
    if (a === 'copy-code') {                    // a command in Help: to the clipboard, else selected for Ctrl+C
      const pre = document.getElementById(b.dataset.code), text = pre?.textContent || '';
      const done = () => toast('Copied.', 'ok');
      const select = () => { const r = document.createRange(); r.selectNodeContents(pre); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
        try { if (document.execCommand('copy')) done(); } catch { /* left selected */ } };
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(text).then(done, select); else select();
      return;
    }
    if (a === 'discover') {
      S.searching = true; S.consoles = null; renderMain();
      act('/api/discover', {}, out => { S.consoles = out.consoles || []; }).finally(() => { S.searching = false; S.mainKey = ''; renderMain(); renderJob(); });
      return;
    }
    if (a === 'pick') { act('/api/console', {host: b.dataset.host}, st => { S.manualView = null; onState(st); }); return; }
    if (a === 'signin') { goSignIn(b.dataset.back, true); return; }
    if (a === 'signin-cancel') {
      act('/api/signin/cancel', {}, g => { if (S.state) S.state.garlic = g; S.mainKey = ''; renderMain(); renderSigninLeft(); });
      return;
    }
    if (a === 'signin-done') { S.manualView = null; S.signinFor = null; S.mainKey = ''; renderRoute(); renderMain(); renderJob(); renderPending(); main.focus(); return; }
    if (a === 'signout') {                      // forgets the key on this computer (config.json); refused while a task runs
      if (!confirm(T('Sign out of GarlicSaves? Save Garage forgets its key on this computer, and you’ll need to sign in again to pair, download, save edits or send saves back.'))) return;
      act('/api/signout', {}, g => { if (S.state) S.state.garlic = g; S.signinFor = null; S.mainKey = ''; renderStatus(); renderRoute(); renderMain(); });
      return;
    }
    // pairing, downloading, saving edits and sending need the GarlicSaves sign-in: without it, the sign-in step comes first
    if (['pair', 'download', 'retry-decrypt', 'upload'].includes(a) && mustSignIn(S.state)) { goSignIn(SIGNIN_BACK[a]); return; }
    if (a === 'pair') { act('/api/pair'); return; }
    if (a === 'download') { act('/api/download'); return; }
    if (a === 'retry-decrypt') { act('/api/retry-decrypt'); return; }
    if (a === 'choose-account') { act('/api/choose-account', {owner: b.dataset.owner}); return; }
    if (a === 'cancel') { act('/api/cancel'); return; }
    if (a === 'update-check') {
      api('/api/update/check', {}).then(u => { if (S.state) { S.state.update = u; renderUpdate(); } }).catch(e => toast(ERR[e.code] || ERR.internal));
      return;
    }
    if (a === 'update-restart') {               // Save Garage starts again and installs the update; refused while a task runs
      if (running()) return;
      const unsaved = (S.state?.slots || []).some(x => editCount(draftOf(x.file), x.file) && dirty(x));
      if (unsaved && !confirm(T('Restart Save Garage now? Edits you haven’t saved here are lost.'))) return;
      const from = S.state?.version, host = S.state?.console?.host || null;
      api('/api/update/restart', {}).then(() => { S.restarting = {from, host, down: false, at: Date.now()}; renderUpdate(); renderStatus(); })
        .catch(e => toast(ERR[e.code] || ERR.internal));
      return;
    }
    if (a === 'upload') { const to = sendTarget(S.state); act('/api/upload', to ? {to: to.id} : {}); return; }
    if (a === 'restore') {
      if (confirm(T('Put the original saves back? Every edit you saved here is undone. You still need to send the save to the PS5 afterwards.'))) {
        act('/api/restore', {}, () => { S.drafts = {}; S.stuntSel = {}; S.stuntKeys = {}; S.preview = {}; });
      }
      return;
    }
    if (a === 'slot') { S.slot = b.dataset.file; S.reviewOpen = false; S.copyOpen = false; S.copyTo = {}; S.mainKey = ''; renderMain(); renderPending(); return; }
    if (a === 'sendto') { S.sendTo = b.dataset.user || null; S.mainKey = ''; renderMain(); return; }
    if (a === 'tab') {                         // a section, from its round button or from a card on the overview
      const was = S.tab;
      S.tab = b.dataset.tab;
      if (b.dataset.who) S.scrollTo = 'who-' + b.dataset.who;
      S.refocus = b.classList.contains('round') && document.activeElement === b;
      S.mainKey = ''; renderMain();
      if (was !== S.tab) ignite($(`.round[data-tab="${S.tab}"]`));
      return;
    }
    if (a === 'lvl-step') {                    // Lower and Raise: step the level's own input, as typing would
      const input = document.getElementById(b.dataset.for);
      if (!input) return;
      const v = Number(input.value), from = Number.isInteger(v) && input.getAttribute('aria-invalid') !== 'true' ? v : Number(input.dataset.init);
      input.value = Math.min(Number(input.max), Math.max(Number(input.min), from + Number(b.dataset.by)));
      input.dispatchEvent(new Event('input', {bubbles: true}));
      return;
    }
    if (a === 'unstick') {      // move bank money out of the Savings boxes an older version used: same or lower total, saved explicitly
      const s = slotOf(S.slot), d = draftOf(s.file);
      const key = `${b.dataset.inv}:${b.dataset.idx}`, fix = (slotOf(S.slot)?.items || []).some(x => `${x.inv}:${x.idx}` === key && x.foreignBoxes > 0);
      d.money[key] = {inv: +b.dataset.inv, idx: +b.dataset.idx, value: +b.dataset.value, newValue: +b.dataset.to, label: 'Bank account (made spendable)', ...(fix ? {repair: true} : {})};
      if (fix) (d.repairOn = d.repairOn || {})[key] = true;    // the Savings boxes go too, so BuckMe's limit is the game's again (issue #19)
      toast('The bank money will be moved into the bank’s own boxes when you save edits.');
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'repair' || a === 'repair-undo') {   // the BuckMe limit fix (issue #19): the bank's amount stays as it is
      const s = slotOf(S.slot), d = draftOf(s.file), key = a === 'repair' ? `${b.dataset.inv}:${b.dataset.idx}` : b.dataset.key;
      d.repairOn = d.repairOn || {};
      if (a === 'repair') {
        d.repairOn[key] = true;
        if (b.dataset.stacks === '1') (d.stacksOn = d.stacksOn || {})[key] = true;
        const cur = d.money[key];
        d.money[key] = cur ? {...cur, repair: true}
          : {inv: +b.dataset.inv, idx: +b.dataset.idx, value: +b.dataset.value, newValue: +b.dataset.value, label: 'Bank account (BuckMe limit fixed)', repair: true,
             ...(b.dataset.stacks === '1' ? {stacks: true} : {})};
        toast('The BuckMe limit will be fixed when you save edits.');
      } else {
        delete d.repairOn[key];
        const cur = d.money[key];
        if (cur) { delete cur.repair; if (cur.newValue === cur.value) delete d.money[key]; }
      }
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'unstack') {      // a bank past its own boxes, the rest in extra stacks: set it to what the boxes hold, stacks emptied
      const field = b.closest('.field'), input = field?.querySelector('input[data-edit="money"]'), box = field?.querySelector('[data-stacks]');
      if (!input) return;
      if (box?.checked) { box.checked = false; onStacks(box); }
      input.value = b.dataset.to; onEdit(input);
      const c = draftOf(S.slot).money[input.dataset.key];
      if (c) c.label = 'Bank account (made spendable)';
      toast(`The bank will be set to $${nf.format(+b.dataset.to)}, all in its own money boxes, when you save edits.`);
      return;
    }
    if (a === 'fill') {
      const input = b.parentElement.querySelector('input[type="number"]');
      const face = input && $(`[data-face="${input.dataset.key}"]`), from = face ? Number(face.textContent.replace(/[^0-9]/g, '')) : null;
      if (input) { input.value = b.dataset.to; onEdit(input); }
      if (face && from != null) roll(face, from, Number(b.dataset.to));   // Max: the balance rolls up on the card
      return;
    }
    if (a === 'line-pick') {
      const file = S.slot, key = b.dataset.line, on = !linePicked(file, key);
      if (LINE_PICK[key]?.[0] === 'stunts') { setStunts(file, on ? openStunts(file) : []); return; }
      setLine(file, key, on);
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'post-story-100') {
      const file = S.slot, d = draftOf(file).completion;
      if (d.postStory100) delete d.postStory100;
      else d.postStory100 = {include_experimental: !!S.compExp[file], set_overall_100: true};
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'mission-set' || a === 'mission-undo') {
      const file = S.slot, d = draftOf(file), M = S.missions[file];
      const id = b.dataset.id, mode = b.dataset.mode;
      const m = (M?.missions || []).find(x => x.id === id);
      if (a === 'mission-undo' || d.missions[id]?.action === mode) {
        delete d.missions[id];
      } else if (m) {
        d.missions[id] = {id: m.id, action: mode, title: m.title, kind: m.kind, storyProtected: !!m.storyProtected,
                          prevState: m.state, nextGateTitle: m.nextGateTitle || null};
        if (m.storyProtected) d.missionStoryConfirmed = false;
      }
      if (!hasStoryMissionOverride(d)) d.missionStoryConfirmed = false;
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'mission-more') { S.mfind.limit += 150; const box = $('#missionrows'); if (box) box.innerHTML = missionRows(slotOf(S.slot)); return; }
    if (a === 'story-modal-cancel') { closeStoryModal(); return; }
    if (a === 'story-modal-confirm') { const cb = S.storyModal?.onConfirm; closeStoryModal(); if (cb) cb(); return; }
    if (a === 'pick-all') { pickEverything(S.slot, !!S.compExp[S.slot]); return; }
    if (a === 'pick-none') { clearPicks(S.slot); return; }
    if (a === 'coll-add' || a === 'coll-undo') {
      const s = slotOf(S.slot), d = draftOf(s.file).completion, v = b.dataset.value;
      const cur = new Set(d.collectibles?.categories || []);
      if (a === 'coll-add') cur.add(v); else cur.delete(v);
      const exp = [...cur].filter(k => ['bookswaps', 'magazinestyles', 'flamingos'].includes(k));
      if (cur.size) d.collectibles = {categories: [...cur], card_items: 'skip', watch_items: 'skip', ...(exp.length ? {experimental: exp} : {})};
      else delete d.collectibles;
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'act-line' || a === 'act-line-undo') {
      const s = slotOf(S.slot), d = draftOf(s.file).completion, C = S.comp[s.file];
      const lines = C.activities2.lines, v = b.dataset.value;
      const cur = new Set(d.activities2?.lines || []);
      if (a === 'act-line') { if (v === 'all') lines.filter(l => l.counter < l.of && l.key !== 'bret').forEach(l => cur.add(l.key)); else cur.add(v); } else cur.delete(v);
      if (cur.size) {
        const level = {};
        for (const k of cur) level[k] = (lines.find(l => l.key === k) || {}).confidence === 'verified' ? 'full' : 'counter';
        d.activities2 = {lines: [...cur], level, unverified_ok: cur.has('bret')};
      } else delete d.activities2;
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'comp-line' || a === 'comp-line-undo') {
      const s = slotOf(S.slot), d = draftOf(s.file).completion, C = S.comp[s.file];
      const feat = b.dataset.feature, v = b.dataset.value, all = C[feat].lines.filter(l => !l.done).map(l => l.key);
      const cur = new Set(d[feat]?.lines || []);
      if (a === 'comp-line') { if (v === 'all') all.forEach(k => cur.add(k)); else cur.add(v); } else cur.delete(v);
      if (cur.size) d[feat] = feat === 'robberies' ? {lines: [...cur], vaults: 'large'} : {lines: [...cur], character: 'lucia'}; else delete d[feat];
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'comp-add' || a === 'comp-undo') {
      const s = slotOf(S.slot), d = draftOf(s.file).completion, C = S.comp[s.file];
      const [feat, sub] = (a === 'comp-add' ? b.dataset.feature : b.dataset.feature).split(':');
      const v = b.dataset.value;
      if (a === 'comp-add') {
        if (feat === 'compendium') { const g = new Set(d.compendium?.groups || []); g.add(v); d.compendium = {groups: [...g]}; }
        if (feat === 'discovery') d.discovery = {categories: 'all'};
        if (feat === 'gyms') d.gyms = {gyms: 'all'};
        if (feat === 'activities') d.activities = {spots: 'all', character: 'lucia'};
        if (feat === 'hoops') d.hoops = {hoops: 'all', scored: true, county_counters: 'update'};
        if (feat === 'vehicles') d.vehicles = {count: 'min'};
        if (feat === 'challenges') {
          if (v === 'all') d.challenges = {categories: 'all'};
          else { const cur = d.challenges ? (d.challenges.categories === 'all' ? C.challenges.categories.map(x => x.key) : d.challenges.categories) : [];
                 d.challenges = {categories: [...new Set([...cur, v])]}; }
        }
      } else {
        if (feat === 'compendium') { const g = (d.compendium?.groups || []).filter(x => x !== sub); if (g.length) d.compendium = {groups: g}; else delete d.compendium; }
        else if (feat === 'challenges') {
          const cur = d.challenges ? (d.challenges.categories === 'all' ? C.challenges.categories.map(x => x.key) : d.challenges.categories) : [];
          const left = cur.filter(x => x !== sub);
          if (left.length) d.challenges = {categories: left}; else delete d.challenges;
        } else delete d[feat];
      }
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'cheats-add' || a === 'cheats-undo') {   // all the cheats; the story option stays as it is
      const d = draftOf(S.slot).completion, flag = !!d.cheats?.story_flag;
      if (a === 'cheats-add') d.cheats = flag ? {cheats: 'all', story_flag: true} : {cheats: 'all'};
      else if (flag) d.cheats = {cheats: [], story_flag: true};
      else delete d.cheats;
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      $(`[data-act="${a === 'cheats-add' ? 'cheats-undo' : 'cheats-add'}"]`)?.focus({preventScroll: true});   // the keyboard stays on the pick
      return;
    }
    if (a === 'guns-verified' || a === 'guns-all' || a === 'guns-none') {
      const s = slotOf(S.slot), d = draftOf(s.file), who = b.dataset.who;
      const c = S.detail[s.file]?.guns?.characters?.find(x => x.key === who);
      if (a === 'guns-verified' && c?.offered?.length) {
        const ids = c.offered.filter(g => !g.experimental).map(g => g.id);
        if (ids.length) d.guns[who] = ids; else delete d.guns[who];
      } else if (a === 'guns-all' && c?.offered?.length) {
        d.guns[who] = c.offered.map(g => g.id);
      } else {
        delete d.guns[who];
        if (d.guns.clone) { delete d.guns.clone[who]; if (!Object.keys(d.guns.clone).length) delete d.guns.clone; }
      }
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'veh-action') {
      const s = slotOf(S.slot), V = S.veh[s.file], d = draftOf(s.file);
      const dv = d.vehicles || (d.vehicles = {edits: {}, add: []});
      const row = Number(b.dataset.row), mode = b.dataset.mode, rec = (V?.records || []).find(r => r.row === row);
      if (!rec) return;
      if (mode === 'undo') {
        delete dv.edits[row];
      } else {
        const cur = dv.edits[row] ? {...dv.edits[row]} : {row: rec.row, id: rec.id, crc: rec.crc, value: rec.plate, newValue: rec.plate, label: `Vehicle (${rec.label || rec.id})`};
        const wasOn = !!cur[mode];
        delete cur.repairLights; delete cur.resetCondition; delete cur.resetNormalized;
        if (!wasOn) cur[mode] = true;
        const hasReset = !!(cur.repairLights || cur.resetCondition || cur.resetNormalized);
        if (cur.newValue === rec.plate && !hasReset) delete dv.edits[row]; else dv.edits[row] = cur;
      }
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'sd-home') { S.sd[S.slot].cur = null; S.sd[S.slot].node = null; S.mainKey = ''; renderMain(); return; }
    if (a === 'sd-open') { sdOpen(S.slot, b.dataset.section, JSON.parse(b.dataset.path), b.dataset.label, false); return; }
    if (a === 'sd-more') { const c = S.sd[S.slot].cur; sdOpen(S.slot, c.section, c.path, null, true); return; }
    if (a === 'world-fill' || a === 'world-undo') {
      const s = slotOf(S.slot), w = S.world[s.file], d = draftOf(s.file).world, what = b.dataset.what, who = b.dataset.who;
      if (what === 'levels' || what === 'everything') {   // one character's strength, cardio and focus, to the highest
        const c = w.levels?.characters?.find(x => x.key === who), all = d.levels || {}, ch = {...(all[who] || {})};
        for (const a of LEVELS) { const x = c?.levels?.[a]; if (x && (x.value !== x.max || (x.stat != null && x.stat !== x.value))) ch[a] = x.max; }
        if (Object.keys(ch).length) all[who] = ch; else delete all[who];
        if (Object.keys(all).length) d.levels = all; else delete d.levels;
      } else if (what === 'lean') {
        const all = d.levels || {}, ch = {...(all[who] || {})};
        if (a === 'world-fill') ch.lean = true; else delete ch.lean;
        if (Object.keys(ch).length) all[who] = ch; else delete all[who];
        if (Object.keys(all).length) d.levels = all; else delete d.levels;
      } else if (what === 'capacities') {         // one character's four bars, each to the maximum the game writes
        const c = w.growth?.characters?.find(x => x.key === who), all = d.growth || {}, ch = {};
        if (a === 'world-fill') for (const q of CAPACITIES) { const x = c?.capacities?.[q]; if (x && (x.value !== x.max || x.consistent === false)) ch[q] = x.max; }
        if (Object.keys(ch).length) all[who] = ch; else delete all[who];
        if (Object.keys(all).length) d.growth = all; else delete d.growth;
      } else if (who) {                           // one character's special meter, skills, profile preset or vest
        const ch = d[who] || {}, c = w.player.characters.find(x => x.key === who);
        if (a === 'world-undo') delete ch[what];
        else if (what === 'profile-pro') {
          const pro = w.player?.profilePresets?.professional || {level: 0, progress: 9.0};
          if (Math.fround(pro.progress) !== Math.fround(c.profile)) ch.profile = pro.progress; else delete ch.profile;
          if (c.profileLevel != null && c.profileLevel !== pro.level) ch.profileLevel = pro.level; else delete ch.profileLevel;
        } else if (what === 'skills') { const to = Number(b.dataset.to); if (to > Math.min(...c.skills)) ch.skills = to; else delete ch.skills; }
        else ch[what] = what === 'meter' ? 'full' : true;
        if (Object.keys(ch).length) d[who] = ch; else delete d[who];
      } else if (what === 'fog') { if (a === 'world-fill') d.fog = 'known'; else delete d.fog; }
      else if (what === 'health') d.health = w.healthMax;
      else if (a === 'world-fill') d.armour = 'full';
      else delete d.armour;
      if (what === 'everything') {                // also fill the four bars and the special meter for that character
        const c = w.growth?.characters?.find(x => x.key === who), all = d.growth || {}, ch = {};
        for (const q of CAPACITIES) { const x = c?.capacities?.[q]; if (x && (x.value !== x.max || x.consistent === false)) ch[q] = x.max; }
        if (Object.keys(ch).length) all[who] = ch; else delete all[who];
        if (Object.keys(all).length) d.growth = all; else delete d.growth;
        const cur = w.player?.characters?.find(x => x.key === who);
        if (cur && cur.meter < (w.player.meterFull ?? 100)) {
          const pc = d[who] || {}; pc.meter = 'full'; d[who] = pc;
        }
      }
      S.mainKey = ''; renderMain(); renderPending(); renderCounts();
      return;
    }
    if (a === 'stunts' || a === 'stunts-undo') {
      const file = S.slot, sel = new Set(S.stuntSel[file] || []);
      const g = b.dataset.group;
      if (a === 'stunts-undo') sel.delete(g);
      else if (g === 'all') for (const x of S.comp[file].stunts.groups) { if (x.done < x.count) sel.add(x.id); }
      else sel.add(g);
      setStunts(file, [...sel]);
      return;
    }
    if (a === 'fillall') {                       // each ammo type with a known full load, to that load
      for (const w of $$(`.inputs[data-scope="${b.dataset.scope}"]`)) {
        const input = w.querySelector('input[type="number"]');
        const to = input && input.dataset.full;
        if (to) { input.value = to; onEdit(input); }
      }
      return;
    }
    if (a === 'reload') { const f = S.slot; delete S.detail[f]; delete S.stats[f]; delete S.comp[f]; delete S.missions[f]; delete S.world[f]; delete S.veh[f]; delete S.sd[f]; delete S.preview[f]; S.mainKey = ''; renderMain(); return; }
    if (a === 'more') { S.find.limit += 300; $('#allrows').innerHTML = allRows(slotOf(S.slot)); return; }
    if (a === 'review') { S.reviewOpen = !S.reviewOpen; renderPending(); return; }
    if (a === 'discard') {
      const s = slotOf(S.slot);
      delete S.drafts[s.file]; delete S.stuntSel[s.file]; delete S.stuntKeys[s.file]; seedDraft(s); S.mainKey = ''; renderMain(); renderPending(); return;
    }
    if (a === 'copy-open' || a === 'copy-cancel') { S.copyOpen = a === 'copy-open' && !S.copyOpen; renderPending(); return; }
    if (a === 'copy-all') { for (const x of otherSlots(S.state, slotOf(S.slot))) S.copyTo[x.file] = true; renderPending(); return; }
    if (a === 'copy-run') {
      const s = slotOf(S.slot), to = otherSlots(S.state, s).map(x => x.file).filter(f => S.copyTo[f]);
      if (!to.length) { toast('Pick at least one save to copy to.'); return; }
      S.copyBusy = true; renderPending();
      api('/api/copy-edits', {from: s.file, to, edits: draftList(draftOf(s.file))}).then(out => {
        let copied = 0, left = 0;
        for (const [f, r] of Object.entries(out.results || {})) {
          if (r.error || !r.count) { left += (r.skipped || []).length; continue; }
          mergeDraft(f, r.edits); copied++; left += (r.skipped || []).length;
        }
        S.copyBusy = false; S.copyOpen = false; S.copyTo = {};
        const leftOut = left === 1 ? ' 1 edit didn’t fit a save and was left out.' : left > 1 ? ` ${left} edits didn’t fit a save and were left out.` : '';
        toast(!copied ? 'Nothing to copy: those saves already have these edits, or don’t have what they change.'
          : (copied === 1 ? 'Copied to 1 save.' : `Copied to ${copied} saves.`) + leftOut);
        renderPending(); renderCounts();
      }).catch(e => { S.copyBusy = false; renderPending(); toast(ERR[e.code] || ERR.internal); });
      return;
    }
    if (a === 'save-all') {
      if (mustSignIn(S.state)) { goSignIn('edit'); return; }
      const dirtyList = dirtySlots(S.state);
      const storyItems = dirtyList.flatMap(x => Object.values(draftOf(x.file).missions || {}).filter(o => o.storyProtected));
      const runSaveAll = () => {
        const items = dirtyList.map(x => {
          const dr = draftOf(x.file);
          if (hasStoryMissionOverride(dr)) dr.missionStoryConfirmed = true;
          return {slot: x.file, ...draftList(dr)};
        });
        if (items.length) act('/api/patch-many', {items});
      };
      if (storyItems.length) { openStoryModal(storyItems, runSaveAll); return; }
      runSaveAll();
      return;
    }
    if (a === 'save') {
      const s = slotOf(S.slot);
      const dr = draftOf(s.file);
      const d = draftList(dr);
      const none = !d.money.length && !d.ammo.length && !(d.meds || []).length && !d.stats.length && !Object.keys(d.world).length && !d.raw.length && !compCount(d.completion, s.file) && !gunCount(d.guns) && !vehCount(d.vehicles) && !missionCount(d.missions);
      if (none && !s.modified) return;
      if (none) {
        if (confirm(T('You removed every edit for this save. Put its original back instead?'))) {
          act('/api/restore', {slot: s.file}, () => { delete S.drafts[s.file]; delete S.stuntSel[s.file]; delete S.stuntKeys[s.file]; delete S.preview[s.file]; });
        }
        return;
      }
      if (mustSignIn(S.state)) { goSignIn('edit'); return; }   // the drafts stay here while signing in
      const stuntKeys = S.stuntKeys[s.file] || new Set();
      const risky = d.stats.some(c => !stuntKeys.has(`${c.group}:${c.row}`) && !(S.detail[s.file]?.featured || []).some(f => f.entries.some(e => e.group === c.group && e.row === c.row)));
      if (risky && !confirm(T('Some of these edits come from All stats, where most values have unknown meanings and can break the save. Keep the originals backed up and check the save loads. Continue?'))) return;
      const storyItems = Object.values(dr.missions || {}).filter(o => o.storyProtected);
      if (storyItems.length) {
        openStoryModal(storyItems, () => {
          dr.missionStoryConfirmed = true;
          act('/api/patch', {slot: s.file, ...draftList(dr)});
        });
        return;
      }
      act('/api/patch', {slot: s.file, ...d});
    }
  });

  $('#passed').addEventListener('click', () => { $('#passed').hidden = true; });
  modalEl.addEventListener('click', e => { if (e.target === modalEl) closeStoryModal(); });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !modalEl.hidden) { closeStoryModal(); return; }
    if (e.key === 'Escape' && !$('#passed').hidden) { $('#passed').hidden = true; return; }   // "Edits saved" closes on Escape too
    // the section buttons are tabs: the arrow keys, Home and End move between them, Enter or Space opens one
    const t = e.target.closest?.('.round[role="tab"]');
    if (!t || !['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) return;
    const tabs = $$('.round[role="tab"]'), i = tabs.indexOf(t), back = (e.key === 'ArrowLeft') !== (document.documentElement.dir === 'rtl');
    const next = e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : (i + (back ? -1 : 1) + tabs.length) % tabs.length;
    e.preventDefault(); tabs[next].focus();
  });
  // pointer light: the bank card's sheen and the masthead's art follow a mouse (not touch, not under reduced motion)
  document.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse' || !motionOK()) return;
    const card = e.target.closest?.('[data-sheen]');
    if (card) { const r = card.getBoundingClientRect(); card.style.setProperty('--mx', ((e.clientX - r.left) / r.width * 100).toFixed(1) + '%'); card.style.setProperty('--my', ((e.clientY - r.top) / r.height * 100).toFixed(1) + '%'); }
  });
  (() => {
    const mast = $('#mast');
    let to = 0, x = 0, raf = 0;
    const step = () => { x += (to - x) * .12; mast.style.setProperty('--drift', x.toFixed(2) + 'px'); raf = Math.abs(to - x) > .05 ? requestAnimationFrame(step) : 0; };
    const aim = v => { to = v; if (!raf) raf = requestAnimationFrame(step); };
    mast.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse' || !motionOK()) return; const r = mast.getBoundingClientRect(); aim((.5 - (e.clientX - r.left) / r.width) * 16); });
    mast.addEventListener('pointerleave', () => aim(0));
  })();
  $('#quit').addEventListener('click', () => {
    if (!confirm(T('Quit Save Garage? Edits you haven\u2019t saved here are lost.'))) return;
    api('/api/quit', {}).then(() => { document.body.innerHTML = '<main id="main"><section class="title-card"><h1>Save Garage has closed</h1><p>You can close this tab.</p></section></main>'; })
      .catch(e => toast(ERR[e.code] || ERR.internal));
  });

  document.addEventListener('change', e => {
    const el = e.target;
    if (el.dataset && el.dataset.copyTo !== undefined) { S.copyTo[el.dataset.copyTo] = el.checked; }
    if (el.checked && el.nextElementSibling?.classList.contains('track')) ignite(el.nextElementSibling);   // a switch lights up when turned on
  });

  document.addEventListener('input', e => {
    const el = e.target;
    if (el.dataset.edit && el.type !== 'checkbox') onEdit(el);
    if (el.dataset.world) onWorld(el);
    if (el.dataset.raw && el.type !== 'checkbox') onRaw(el);
    if (el.dataset.vehPlate !== undefined) onVehPlate(el);
    if (el.dataset.vehFind) {
      S.vehFind = el.value;
      const box = $('#veh-catalog'), s = slotOf(S.slot), V = s && S.veh[s.file];
      if (box && V) box.innerHTML = vehCatalogHtml(V, draftOf(s.file).vehicles || {edits: {}, add: []});
    }
    if (el.dataset.find === 'q') {
      S.find.q = el.value; S.find.limit = 150;
      clearTimeout(S.findT);
      S.findT = setTimeout(() => { const box = $('#allrows'); if (box) box.innerHTML = allRows(slotOf(S.slot)); }, 160);
    }
    if (el.dataset.mfind === 'q') {
      S.mfind.q = el.value; S.mfind.limit = 150;
      clearTimeout(S.mfindT);
      S.mfindT = setTimeout(() => { const box = $('#missionrows'); if (box) box.innerHTML = missionRows(slotOf(S.slot)); }, 120);
    }
  });

  document.addEventListener('change', e => {
    const el = e.target;
    if (el.dataset.mfind === 'kind' || el.dataset.mfind === 'state') {
      S.mfind[el.dataset.mfind] = el.value; S.mfind.limit = 150;
      const box = $('#missionrows'); if (box) box.innerHTML = missionRows(slotOf(S.slot));
    }
    if (el.dataset.gun && el.type === 'checkbox') onGun(el);
    if (el.dataset.clone && el.type === 'checkbox') onClone(el);
    if (el.dataset.vehAdd && el.type === 'checkbox') onVehAdd(el);
    if (el.id === 'cheat-flag') onCheatFlag(el);
    if (el.dataset.stacks && el.type === 'checkbox') onStacks(el);
    if (el.dataset.edit && el.type === 'checkbox') onEdit(el);
    if (el.dataset.raw && el.type === 'checkbox') onRaw(el);
    if (el.dataset.find === 'varies' || el.dataset.find === 'named' || el.dataset.find === 'game') {
      S.find[el.dataset.find] = el.checked; S.find.limit = 150;
      const box = $('#allrows'); if (box) box.innerHTML = allRows(slotOf(S.slot));
    }
  });

  document.addEventListener('submit', e => {
    const f = e.target;
    if (f.dataset.form !== 'ip') return;
    e.preventDefault();
    const host = $('#ip').value.trim();
    if (!/^\d{1,3}(\.\d{1,3}){3}$/.test(host)) { S.localError = {code: 'console_not_found', detail: ''}; renderJob(); return; }
    act('/api/console', {host}, st => { S.manualView = null; onState(st); });
  });

  window.addEventListener('beforeunload', e => {
    const s = S.state?.slots?.find(x => editCount(draftOf(x.file), x.file) && dirty(x));
    if (s) { e.preventDefault(); e.returnValue = ''; }
  });

  // ------------------------------------------------------------ start
  api('/api/network', {}).catch(() => {});
  poll();
})();
