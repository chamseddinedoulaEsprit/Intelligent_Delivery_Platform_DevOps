/* Reactive pages without a framework.
   - Navigation and forms use fetch, and the new page is merged into the current one (morph):
     open sections, text being typed, focus and scroll position are kept.
   - Each page listens to a read-only WebSocket. When something it shows changes on the server,
     the page is re-read and merged in the same way. Nothing is ever triggered by the socket.
   - The only automatic submission is the existing orchestration form, and only when the user keeps
     "Continuer automatiquement" checked AND the server reports work_available.
   - Visual layer (command palette, live indicator, dependency graph, health panel, stepper...) only
     reads what the server rendered. Its elements carry data-js and the morph leaves them alone. */
(() => {
  'use strict';
  if (window.__idpUi) return; window.__idpUi = true;
  const $ = (s, root = document) => root.querySelector(s);
  const all = (s, root = document) => [...root.querySelectorAll(s)];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const el = (tag, props = {}, ...children) => { const n = document.createElement(tag); for(const [k, v] of Object.entries(props)) { if(k === 'class') n.className = v; else if(k === 'text') n.textContent = v; else n.setAttribute(k, v); } n.append(...children); return n; };
  // The portal pages load ui.css; the lab pages have their own inline style and keep their simple look.
  const skinned = () => !!$('link[rel="stylesheet"][href*="idp/ui.css"]');
  try { const saved = localStorage.getItem('idp-theme'); if (['dark','light'].includes(saved)) document.documentElement.dataset.theme = saved; } catch (_) {}

  function themeLabel() { const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; all('[data-theme-toggle]').forEach(b => b.setAttribute('aria-pressed', String(dark))); }
  function toggleTheme(origin) {
    const dark = $('[data-theme-toggle]')?.getAttribute('aria-pressed') === 'true';
    const apply = () => { document.documentElement.dataset.theme = dark ? 'light' : 'dark'; try { localStorage.setItem('idp-theme', dark ? 'light' : 'dark'); } catch (_) {} themeLabel(); };
    if(!document.startViewTransition || reduced.matches) { apply(); return; }
    // The new theme spreads as a circle from the button that was clicked.
    const box = origin?.getBoundingClientRect(), root = document.documentElement;
    root.style.setProperty('--tx', box ? box.left + box.width / 2 + 'px' : '50%');
    root.style.setProperty('--ty', box ? box.top + box.height / 2 + 'px' : '0px');
    root.classList.add('theme-switch');
    document.startViewTransition(apply).finished.finally(() => root.classList.remove('theme-switch'));
  }

  /* ---------- Notifications: stacked toasts + an activity log of what changed live ---------- */
  const KIND = {success: ['SUCCEEDED', '✓'], failure: ['FAILED', '×'], running: ['RUNNING', '↻'], info: ['', 'i']};
  const kindOf = status => ['SUCCEEDED','COMPLETED'].includes(status) ? 'success' : ['FAILED','TIMED_OUT','COMPLETED_WITH_ERRORS','BLOCKED'].includes(status) ? 'failure' : ['RUNNING','REQUESTING','WAITING_RESULTS','QUEUED'].includes(status) ? 'running' : 'info';
  const activity = []; let unread = 0;
  function logActivity(text, kind = 'info') {
    activity.unshift({text, kind, at: new Date()}); activity.length = Math.min(activity.length, 40);
    if(!$('.activity')) unread++;
    updatePill(); renderActivity();
  }
  function toast(text, kind = 'info') {
    const box = $('#ui-toast'); if(!box) return;
    logActivity(text, kind);
    if(!skinned()) { box.textContent = text; clearTimeout(box._timer); box._timer = setTimeout(() => { box.textContent = ''; }, 6000); return; }
    const [status, icon] = KIND[kind] || KIND.info;
    const item = el('div', {class: 'toast-item', 'data-js': 'toast'}, el('i', {'aria-hidden': 'true', text: icon}), el('span', {text}));
    if(status) item.setAttribute('data-status', status);
    box.append(item);
    while(box.children.length > 4) box.firstElementChild.remove();
    setTimeout(() => { item.classList.add('out'); setTimeout(() => item.remove(), reduced.matches ? 0 : 260); }, 6000);
  }

  function enhance(root = document) {
    // Copy buttons are added by the browser only (data-js): the page updater leaves them alone.
    all('pre:not([data-copy-ready])', root).forEach(pre => { pre.dataset.copyReady = 'true'; const button = document.createElement('button'); button.type = 'button'; button.className = 'copy-button'; button.dataset.js = 'copy'; button.textContent = 'Copier'; pre.before(button); });
    all('[data-ring]:not([data-ring-ready])', root).forEach(el => { el.dataset.ringReady = 'true'; const n = Math.min(100, 100 * Number(el.dataset.value) / Math.max(1, Number(el.dataset.total))); if(reduced.matches) el.style.setProperty('--progress', n); else { const from = Number(el.style.getPropertyValue('--progress')) || 0; const start = performance.now(); const tick = now => { const p = Math.min(1,(now-start)/650); el.style.setProperty('--progress', from+(n-from)*p); if(p<1) requestAnimationFrame(tick); }; requestAnimationFrame(tick); } });
    // A copy button whose block disappeared is removed.
    all('[data-js="copy"]', root).forEach(b => { if(!b.nextElementSibling?.matches('pre[data-copy-ready]')) b.remove(); });
  }

  /* ---------- Morph: apply the server's new HTML as a minimal set of DOM changes ---------- */
  let flashing = false;
  const flashed = new Set();
  function flash(el) { if(flashing && el && el.nodeType === 1 && !reduced.matches) flashed.add(el); }
  const SPOT = '.card,.result-card,.timeline>li';
  function keepAttr(el, name) {
    if(name === 'open' && (el.tagName === 'DETAILS' || el.tagName === 'DIALOG')) return true;   // the user's choice
    if(name === 'data-copy-ready' || name === 'data-ring-ready' || name === 'data-pending') return true;
    if(name.startsWith('data-ui-')) return true;                                                 // set by the visual layer
    if(name === 'style' && (el.hasAttribute('data-ring') || el.matches(SPOT))) return true;
    if(name === 'aria-pressed' && el.matches('[data-filter],[data-theme-toggle]')) return true;
    if(name === 'hidden' && el.matches('[data-pipeline-card]')) return true;                     // current filter
    if(name === 'disabled' || name === 'aria-busy') return el.closest('form')?.dataset.pending === 'true';
    return false;
  }
  function syncAttrs(el, fresh) {
    let changed = false;
    for(const {name} of [...el.attributes]) if(!fresh.hasAttribute(name) && !keepAttr(el, name)) { el.removeAttribute(name); changed = true; }
    for(const {name, value} of [...fresh.attributes]) if(!keepAttr(el, name) && el.getAttribute(name) !== value) { el.setAttribute(name, value); changed = true; if(name === 'data-value' && el.hasAttribute('data-ring')) delete el.dataset.ringReady; }
    if(changed && (el.hasAttribute('data-status') || el.classList.contains('badge'))) flash(el);
  }
  const key = n => n.nodeType === 1 ? (n.id || n.getAttribute('data-record-id') || '') : '';
  const isJs = n => n.nodeType === 1 && n.hasAttribute('data-js');
  const compatible = (a, b) => a.nodeType === b.nodeType && (a.nodeType !== 1 || (a.tagName === b.tagName && key(a) === key(b) && (a.tagName !== 'INPUT' || a.type === b.type)));
  function morphNode(cur, fresh) {
    if(cur.nodeType !== 1) { if(cur.nodeValue !== fresh.nodeValue) { cur.nodeValue = fresh.nodeValue; if(cur.parentElement && cur.nodeType === 3 && fresh.nodeValue.trim()) flash(cur.parentElement); } return; }
    if(cur.id === 'ui-toast') return;
    syncAttrs(cur, fresh);
    if(cur.tagName === 'DIALOG' && cur.open) return;                         // the drawer shows a copy the user is reading
    if(cur.tagName === 'TEXTAREA') { if(cur.defaultValue !== fresh.textContent) cur.defaultValue = fresh.textContent; return; }   // typed text is kept
    if(cur.tagName === 'SCRIPT' || cur.tagName === 'STYLE') { if(cur.textContent !== fresh.textContent) cur.textContent = fresh.textContent; return; }
    morphChildren(cur, fresh);
  }
  function morphChildren(parent, freshParent) {
    let cur = parent.firstChild;
    for(const fresh of [...freshParent.childNodes]) {
      while(cur && isJs(cur)) cur = cur.nextSibling;
      let match = cur && compatible(cur, fresh) ? cur : null;
      if(!match && key(fresh)) {   // a keyed element moved: reuse it so its state survives
        for(let n = cur?.nextSibling; n; n = n.nextSibling) if(n.nodeType === 1 && key(n) === key(fresh) && n.tagName === fresh.tagName) { match = n; break; }
        if(match) parent.insertBefore(match, cur);
      }
      if(match) { morphNode(match, fresh); cur = match.nextSibling; }
      else { const node = document.importNode(fresh, true); parent.insertBefore(node, cur); if(node.nodeType === 1) flash(node); else if(node.nodeType === 3 && node.nodeValue.trim()) flash(parent); }
    }
    while(cur) { const next = cur.nextSibling; if(!isJs(cur)) cur.remove(); cur = next; }
  }
  function signature(doc) { return all('link[rel="stylesheet"],script[src],head style', doc).map(n => n.getAttribute('href') || n.getAttribute('src') || n.textContent.length).join('|'); }
  function render(doc, live) {
    flashing = live; flashed.clear();
    document.title = doc.title;
    morphNode(document.body, doc.body);
    flashing = false;
    if(live && flashed.size) logActivity('Mise à jour en direct : ' + flashed.size + (flashed.size > 1 ? ' éléments modifiés' : ' élément modifié'));
    flashed.forEach(el => { el.classList.remove('live-updated'); void el.offsetWidth; el.classList.add('live-updated'); setTimeout(() => el.classList.remove('live-updated'), 1600); });
    enhance(document); initPage();
  }

  /* ---------- Navigation and forms without a full reload ---------- */
  let navigation = null, posting = false, fromPost = false;
  const sameOrigin = url => { try { return new URL(url, location.href).origin === location.origin; } catch (_) { return false; } };
  function plainLink(a, event) {
    if(event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return false;
    if(!a.href || a.hasAttribute('download') || (a.target && a.target !== '_self') || a.closest('[data-no-spa]') || !sameOrigin(a.href)) return false;
    const url = new URL(a.href);
    if(/^\/(static|media|admin)\//.test(url.pathname) || /\.(json|csv|zip|txt|log|pdf|xml)$/i.test(url.pathname)) return false;
    if(url.pathname === location.pathname && url.search === location.search && url.hash) return false;   // same-page anchor
    return true;
  }
  async function visit(url, {method = 'GET', body = null, push = true, form = null} = {}) {
    navigation?.abort(); navigation = new AbortController();
    const before = location.pathname;
    document.documentElement.classList.add('is-loading');
    if(method !== 'GET') posting = true;
    let res;
    try {
      res = await fetch(url, {method, body, credentials: 'same-origin', redirect: 'follow', signal: navigation.signal, headers: {'X-Requested-With': 'fetch'}});
    } catch (error) {
      if(error.name === 'AbortError') return;
      // The request never reached the server: let the browser do it the classic way.
      if(form) { delete form.dataset.pending; HTMLFormElement.prototype.submit.call(form); } else location.assign(url);
      return;
    } finally { if(method !== 'GET') posting = false; document.documentElement.classList.remove('is-loading'); }
    // The server has answered: the form is no longer being sent. Cleared BEFORE the merge, because the
    // merged page may submit it again at once (Agent automatic continuation); otherwise that submission
    // was ignored as a double click and the Agent stopped until its time budget ran out.
    if(form) delete form.dataset.pending;
    if(!(res.headers.get('content-type') || '').includes('text/html')) {
      if(method === 'GET') location.assign(res.url); else { toast('Réponse reçue. Actualisation de la page.'); location.reload(); }
      return;
    }
    const html = await res.text();
    const doc = new DOMParser().parseFromString(html, 'text/html');
    if(signature(doc) !== signature(document)) {   // another layout (lab pages): load it normally
      if(method === 'GET') location.assign(res.url); else { document.open(); document.write(html); document.close(); }
      return;
    }
    stopLive();
    const target = new URL(res.url);
    if(push) history.pushState({idp: true}, '', res.url); else history.replaceState({idp: true}, '', res.url);
    // A page produced by a POST without redirect cannot be re-read with GET: it is not refreshed live.
    fromPost = method !== 'GET' && !res.redirected;
    const update = () => render(doc, false);
    // Moving to another page: a short cross-fade (View Transitions) where the browser supports it.
    if(document.startViewTransition && !reduced.matches && method === 'GET' && target.pathname !== before && document.visibilityState === 'visible')
      await document.startViewTransition(update).updateCallbackDone.catch(() => {});
    else update();
    if(target.hash) document.getElementById(decodeURIComponent(target.hash.slice(1)))?.scrollIntoView();
    else if(target.pathname !== before) { window.scrollTo(0, 0); ($('h1') || $('main'))?.setAttribute('tabindex', '-1'); ($('h1') || $('main'))?.focus({preventScroll: true}); }
  }
  history.replaceState({idp: true}, '', location.href);
  let shown = location.pathname + location.search;
  window.addEventListener('popstate', () => { const now = location.pathname + location.search; if(now === shown) return; shown = now; visit(location.href, {push: false}); });
  const recordShown = () => { shown = location.pathname + location.search; };
  const go = url => { if(sameOrigin(url)) visit(new URL(url, location.href).href).then(recordShown); else location.assign(url); };

  document.addEventListener('click', event => {
    const theme = event.target.closest('[data-theme-toggle]');
    if(theme) { toggleTheme(theme); return; }
    if(event.target.closest('[data-palette-open]')) { openPalette(); return; }
    if(event.target.closest('[data-js="live-pill"]')) { toggleActivity(); return; }
    if($('.activity') && !event.target.closest('.activity')) toggleActivity(false);
    const copy = event.target.closest('[data-js="copy"]');
    if(copy) { const pre = copy.nextElementSibling; navigator.clipboard.writeText(pre.textContent).then(() => toast('Texte copié', 'success'), () => toast('Copie indisponible : sélectionnez le texte du bloc.')); return; }
    const open = event.target.closest('[data-drawer]');
    if(open) { const source = document.getElementById(open.dataset.drawer); const dialog = $('#job-drawer'); if(source && dialog) { $('#drawer-body').replaceChildren(source.cloneNode(true)); $('#drawer-body').firstElementChild.hidden = false; enhance(dialog); dialog._opener = open; dialog.showModal(); } return; }
    if(event.target.closest('[data-close-drawer]')) { const dialog = $('#job-drawer'); dialog.close(); dialog._opener?.focus(); return; }
    const objective = event.target.closest('[data-objective]'); if(objective) { const details = document.getElementById(objective.dataset.objective); if(details) { const parent=details.parentElement.closest('details'); if(parent) parent.open=true; details.open=true; $('summary',details)?.focus(); details.scrollIntoView({block:'nearest',behavior:reduced.matches?'instant':'smooth'}); } return; }
    const filter = event.target.closest('[data-filter],[data-health-filter]'); if(filter) { currentFilter = filter.dataset.filter || filter.dataset.healthFilter; applyFilter(); return; }
    const link = event.target.closest('a[href]');
    if(link && plainLink(link, event)) { event.preventDefault(); visit(link.href).then(recordShown); }
  });

  document.addEventListener('submit', event => {
    const form = event.target, button = event.submitter;
    if(form.matches('[data-confirm]') && !window.confirm(form.dataset.confirm)) { event.preventDefault(); return; }
    const method = (form.getAttribute('method') || 'GET').toUpperCase();
    // Read attributes, not form.action / form.target: a field named "action" (the login form has one)
    // shadows those properties and would send the form to "/[object HTMLInputElement]".
    const action = new URL(form.getAttribute('action') || location.href, location.href).href;
    const target = form.getAttribute('target');
    if(target && target !== '_self' || form.closest('[data-no-spa]') || !sameOrigin(action) || !['GET','POST'].includes(method)) return;
    event.preventDefault();
    if(form.dataset.pending === 'true' || (posting && method === 'POST')) return;   // no double submission
    let data; try { data = new FormData(form, button || undefined); } catch (_) { data = new FormData(form); if(button?.name) data.append(button.name, button.value); }
    form.dataset.pending = 'true';
    if(button) { button.disabled = true; button.setAttribute('aria-busy', 'true'); if(form.matches('[data-loading]')) { const icon=document.createElement('span'); icon.className='spinner'; icon.setAttribute('aria-hidden','true'); button.replaceChildren(icon, document.createTextNode('L’Agent analyse…')); } }
    const done = () => { if(form.isConnected && form.dataset.pending === 'true') { delete form.dataset.pending; if(button) { button.disabled = false; button.removeAttribute('aria-busy'); } } recordShown(); };
    if(method === 'GET') { const url = new URL(action); url.search = new URLSearchParams(data).toString(); visit(url.href).finally(done); }
    else visit(action, {method, body: data, form}).finally(done);
  });

  /* ---------- Per-page behaviour (runs on the first load and after every merge) ---------- */
  const FAILED = ['FAILED','TIMED_OUT','COMPLETED_WITH_ERRORS'], ACTIVE = ['QUEUED','RUNNING'];
  const matchesFilter = (state, filter) => filter==='all' || (filter==='FAILED' ? FAILED.includes(state) : filter==='RUNNING' ? ACTIVE.includes(state) : state===filter);
  let currentFilter = 'all';
  function applyFilter() {
    if(!all('[data-filter]').some(b => b.dataset.filter === currentFilter)) currentFilter = 'all';
    all('[data-filter]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.filter === currentFilter)));
    all('[data-pipeline-card]').forEach(card => { card.hidden = !matchesFilter(card.dataset.status, currentFilter); });
    const status = $('[data-filter-status]'); if(status && all('[data-filter]').length) status.textContent = all('[data-pipeline-card]:not([hidden])').length + ' pipelines affichés';
  }
  const counted = new Map();
  function tween(from, to, ms, step) { if(reduced.matches || from === to) { step(to); return; } const start = performance.now(); const tick = now => { const p = Math.min(1, (now - start) / ms), e = 1 - Math.pow(1 - p, 3); step(from + (to - from) * e); if(p < 1) requestAnimationFrame(tick); }; requestAnimationFrame(tick); }
  function countUp() {
    all('[data-count]').forEach(node => { const n = all('[data-pipeline-card]').filter(card => matchesFilter(card.dataset.status, node.dataset.count)).length; const from = counted.get(node.dataset.count) ?? 0; counted.set(node.dataset.count, n); if(from === n) { node.textContent = n; return; } tween(from, n, 500, v => { node.textContent = Math.round(v); }); });
  }

  /* ---------- Visual layer ---------- */
  // Dashboard: success rate, split of states and the pulse of recent pipelines, read from the cards.
  function health() {
    const box = $('[data-health]'); if(!box) return;
    const cards = all('[data-pipeline-card]');
    let view = $(':scope > [data-js="health"]', box);
    if(!cards.length) { view?.remove(); return; }
    const count = test => cards.filter(c => test(c.dataset.status)).length;
    const ok = count(s => s === 'SUCCEEDED'), ko = count(s => FAILED.includes(s)), run = count(s => ACTIVE.includes(s)), other = cards.length - ok - ko - run;
    const rate = ok + ko ? Math.round(100 * ok / (ok + ko)) : null;
    if(!view) {
      view = el('div', {'data-js': 'health', style: 'display:contents'});
      const donut = el('div', {class: 'donut', role: 'img'}, el('div', {}, el('span', {}, el('strong', {'data-h': 'rate'}), el('br'), el('small', {text: 'de réussite'}))));
      const legend = el('div', {class: 'legend', role: 'group', 'aria-label': 'Filtrer par état'});
      [['SUCCEEDED', '✓', 'Réussis', 'SUCCEEDED'], ['FAILED', '×', 'En échec', 'FAILED'], ['RUNNING', '↻', 'En cours', 'RUNNING'], ['SKIPPED', '–', 'Autres', 'all']].forEach(([status, icon, label, f]) =>
        legend.append(el('button', {type: 'button', 'data-status': status, 'data-health-filter': f, 'data-h': status}, el('i', {'aria-hidden': 'true', text: icon}), el('span', {text: label}), el('b'))));
      view.append(donut, el('div', {}, el('strong', {text: 'Santé des pipelines récents'}), el('div', {class: 'stack', 'aria-hidden': 'true'}), legend, el('div', {class: 'pulse'})));
      box.append(view);
    }
    const donut = $('.donut', view);
    const prev = donut._v || {ok: 0, ko: 0}, next = {ok: 100 * ok / cards.length, ko: 100 * ko / cards.length};
    donut._v = next;
    tween(0, 1, 700, p => { donut.style.setProperty('--ok', prev.ok + (next.ok - prev.ok) * p); donut.style.setProperty('--ko', prev.ko + (next.ko - prev.ko) * p); });
    $('[data-h="rate"]', view).textContent = rate === null ? '—' : rate + ' %';
    donut.setAttribute('aria-label', rate === null ? 'Aucun pipeline terminé' : `Taux de réussite ${rate} % : ${ok} réussis, ${ko} en échec`);
    const values = {SUCCEEDED: ok, FAILED: ko, RUNNING: run, SKIPPED: other};
    for(const [status, n] of Object.entries(values)) { const b = $(`[data-h="${status}"]`, view); $('b', b).textContent = n; b.hidden = !n && status === 'SKIPPED'; }
    $('.stack', view).replaceChildren(...Object.entries(values).filter(([, n]) => n).map(([status, n]) => { const s = el('span', {'data-status': status}); s.style.flexGrow = n; return s; }));
    const glyph = s => s === 'SUCCEEDED' ? '✓' : FAILED.includes(s) ? '×' : ACTIVE.includes(s) ? '↻' : '–';
    $('.pulse', view).replaceChildren(el('small', {text: 'Plus ancien → récent'}), ...cards.slice().reverse().map(card => {
      const a = $('h3 a', card), label = $('.badge', card)?.textContent.trim() || '';
      const s = card.dataset.status, dot = el('a', {href: a?.getAttribute('href') || '#', 'data-status': ['SUCCEEDED', ...FAILED, ...ACTIVE].includes(s) ? s : 'SKIPPED', title: (a?.textContent || '') + ' · ' + label, 'aria-label': (a?.textContent || 'Pipeline') + ' : ' + label, text: glyph(s)});
      return dot;
    }));
  }

  // Relative dates ("il y a 5 min") next to the server's absolute date.
  const rtf = 'Intl' in window && Intl.RelativeTimeFormat ? new Intl.RelativeTimeFormat('fr', {numeric: 'auto'}) : null;
  function ago(date) {
    if(!rtf || isNaN(date)) return '';
    const s = (date - Date.now()) / 1000, abs = Math.abs(s);
    const [v, unit] = abs < 60 ? [s, 'second'] : abs < 3600 ? [s / 60, 'minute'] : abs < 86400 ? [s / 3600, 'hour'] : [s / 86400, 'day'];
    return rtf.format(Math.round(v), unit);
  }
  function relativeTimes() {
    if(!skinned()) return;
    all('main time[datetime]').forEach(t => {
      let tag = t.nextElementSibling?.matches('[data-js="ago"]') ? t.nextElementSibling : null;
      if(!tag) { tag = el('span', {class: 'ago', 'data-js': 'ago'}); t.after(tag); }
      tag.textContent = ' (' + ago(new Date(t.getAttribute('datetime'))) + ')';
    });
  }
  setInterval(relativeTimes, 30000);

  // Pipeline: progress of the steps and a graph of the declared dependencies ("needs").
  function runProgress() {
    const ol = $('#jobs ol.timeline'); if(!ol) return;
    const jobs = all(':scope > li[data-status]', ol);
    let box = ol.previousElementSibling?.matches('[data-js="progress"]') ? ol.previousElementSibling : null;
    if(!jobs.length) { box?.remove(); return; }
    if(!box) { box = el('div', {class: 'run-progress', 'data-js': 'progress'}, el('div', {class: 'bar', 'aria-hidden': 'true'}), el('p')); ol.before(box); }
    const done = ['SUCCEEDED','FAILED','SKIPPED','CANCELLED','TIMED_OUT'];
    $('.bar', box).replaceChildren(...jobs.map(li => el('span', {'data-status': li.dataset.status, title: ($('strong', li)?.textContent || '') + ' : ' + ($('.badge', li)?.textContent || '')})));
    const finished = jobs.filter(li => done.includes(li.dataset.status)).length, failed = jobs.filter(li => FAILED.includes(li.dataset.status)).length;
    const running = jobs.filter(li => li.dataset.status === 'RUNNING').length;
    $('p', box).textContent = `${finished}/${jobs.length} étapes terminées` + (running ? ` · ${running} en cours` : '') + (failed ? ` · ${failed} en échec` : '');
  }
  const SVG = 'http://www.w3.org/2000/svg';
  function drawDag() {
    all('ol.timeline').forEach(ol => {
      const items = all(':scope > li[data-job]', ol), byKey = new Map(items.map(li => [li.dataset.job, li]));
      const edges = [];
      items.forEach(li => (li.dataset.parents || '').split('|').filter(Boolean).forEach(p => { if(byKey.has(p)) edges.push([byKey.get(p), li]); }));
      let svg = $(':scope > svg.dag', ol);
      if(!edges.length) { svg?.remove(); ol.removeAttribute('data-ui-arcs'); return; }
      const arcs = edges.some(([a, b]) => items.indexOf(b) !== items.indexOf(a) + 1);
      if(arcs) ol.setAttribute('data-ui-arcs', ''); else ol.removeAttribute('data-ui-arcs');
      if(!svg) {
        svg = document.createElementNS(SVG, 'svg'); svg.setAttribute('class', 'dag'); svg.setAttribute('aria-hidden', 'true'); svg.setAttribute('data-js', 'dag');
        svg.innerHTML = '<defs><marker id="dag-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs><g></g>';
        ol.prepend(svg);
      }
      svg.setAttribute('width', 0); svg.setAttribute('height', 0);   // measured without the old drawing
      svg.setAttribute('width', ol.scrollWidth); svg.setAttribute('height', ol.scrollHeight);
      const g = $('g', svg);
      g.replaceChildren(...edges.map(([from, to]) => {
        const path = document.createElementNS(SVG, 'path');
        const ax = from.offsetLeft, ay = from.offsetTop, bx = to.offsetLeft, by = to.offsetTop;
        let d;
        if(items.indexOf(to) === items.indexOf(from) + 1) { const y = Math.min(ay, by) + 30; d = `M${ax + from.offsetWidth + 2} ${y} L${bx - 3} ${y}`; }
        else { const x1 = ax + from.offsetWidth / 2, x2 = bx + to.offsetWidth / 2, h = Math.min(44, 18 + Math.abs(x2 - x1) / 12); d = `M${x1} ${ay - 1} C${x1} ${ay - h}, ${x2} ${by - h}, ${x2} ${by - 4}`; }
        path.setAttribute('d', d); path.setAttribute('marker-end', 'url(#dag-arrow)');
        const s = to.dataset.status, cls = [];
        if(s === 'RUNNING') cls.push('flow');
        if(from.classList.contains('critical') && to.classList.contains('critical')) cls.push('on-path');
        path.setAttribute('class', cls.join(' '));
        path.style.setProperty('--edge', s === 'SUCCEEDED' ? 'color-mix(in srgb,var(--success) 70%,transparent)' : FAILED.includes(s) ? 'var(--failure)' : s === 'RUNNING' ? 'var(--running)' : 'var(--line-strong)');
        path._ends = [from, to];
        return path;
      }));
      if(!ol._observed && 'ResizeObserver' in window) { ol._observed = true; new ResizeObserver(() => requestAnimationFrame(drawDag)).observe(ol); }
    });
  }
  // Hovering a step highlights its direct dependencies and dependents.
  document.addEventListener('pointerover', event => {
    const li = event.target.closest?.('ol.timeline > li[data-job]');
    const ol = li?.parentElement || event.target.closest?.('ol.timeline');
    all('ol.timeline > li[data-ui-hl]').forEach(n => { if(n !== li) n.removeAttribute('data-ui-hl'); });
    all('svg.dag path').forEach(p => { if(!p._ends) return; const on = li && p._ends.includes(li); p.classList.toggle('hot', !!on); p.classList.toggle('dim', !!li && !on); if(on) p._ends.forEach(n => n !== li && n.setAttribute('data-ui-hl', '')); });
    if(!ol) all('svg.dag path').forEach(p => p.classList.remove('dim', 'hot'));
  });

  // Agent: the recorded trace drawn as a stepper (Plan → ... → Réponse).
  const STAGES = [['plan', 'Plan', '◇'], ['delegate', 'Délégation', '⇢'], ['observe', 'Observation', '◉'], ['explain', 'Explication', '✎'], ['evaluate', 'Évaluation', '≋'], ['judge', 'Juge', '⚑'], ['decide', 'Décision', '◆'], ['final', 'Réponse', '✓']];
  function stepper() {
    const trace = $('#agent-trace ol.trace'); if(!trace) return;
    const kinds = new Set(all(':scope > li[data-kind]', trace).map(li => li.dataset.kind === 'explanation' ? 'explain' : li.dataset.kind));
    // The final answer is stored with the run, not always as a trace entry.
    try { if(JSON.parse($('#live-snapshot')?.textContent || '{}').has_agent_answer) kinds.add('final'); } catch (_) {}
    let box = trace.previousElementSibling?.matches('[data-js="stepper"]') ? trace.previousElementSibling : null;
    if(!box) { box = el('ol', {class: 'stepper', 'data-js': 'stepper', 'aria-label': 'Étapes du raisonnement'}, ...STAGES.map(([k, label, icon]) => el('li', {'data-stage': k, 'data-icon': icon, text: label}))); trace.before(box); }
    const running = !!$(':scope > li.current', trace);
    const reached = STAGES.filter(([k]) => kinds.has(k)).map(([k]) => k), last = reached[reached.length - 1];
    all('li', box).forEach(li => { const on = kinds.has(li.dataset.stage); li.classList.toggle('done', on); li.classList.toggle('now', running && li.dataset.stage === last); li.setAttribute('aria-current', running && li.dataset.stage === last ? 'step' : 'false'); });
  }

  // Celebration when a run turns green while the user watches.
  function celebrate() {
    if(reduced.matches || !skinned()) return;
    const canvas = el('canvas', {class: 'toast-confetti', 'data-js': 'confetti', 'aria-hidden': 'true'}); document.body.append(canvas);
    const ctx = canvas.getContext('2d'), w = canvas.width = innerWidth, h = canvas.height = innerHeight;
    const css = getComputedStyle(document.documentElement), colors = ['--accent', '--accent-2', '--success', '--insufficient'].map(v => css.getPropertyValue(v).trim() || '#3552d4');
    const bits = Array.from({length: 140}, () => ({x: w / 2 + (Math.random() - .5) * 200, y: h * .35, vx: (Math.random() - .5) * 14, vy: -Math.random() * 13 - 4, r: Math.random() * 6 + 3, a: Math.random() * 6, c: colors[Math.floor(Math.random() * colors.length)]}));
    const start = performance.now();
    const frame = now => {
      ctx.clearRect(0, 0, w, h);
      for(const b of bits) { b.vy += .35; b.x += b.vx; b.y += b.vy; b.a += .2; ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(b.a); ctx.fillStyle = b.c; ctx.fillRect(-b.r / 2, -b.r / 4, b.r, b.r / 2); ctx.restore(); }
      if(now - start < 2600) requestAnimationFrame(frame); else canvas.remove();
    };
    requestAnimationFrame(frame);
  }

  // Active link in the header and the workspace menu.
  function currentLinks() {
    const links = all('header a[href]:not(.brand), .workspace-nav a[href]');
    let best = null, size = 0;
    for(const a of links) { const p = new URL(a.href).pathname; if(p === '/' ) continue; if((location.pathname === p || location.pathname.startsWith(p)) && p.length > size) { best = p; size = p.length; } }
    links.forEach(a => { if(best && new URL(a.href).pathname === best) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  }

  // Sections fade in the first time they scroll into view.
  let revealer = null;
  function reveal() {
    if(!skinned() || reduced.matches || !('IntersectionObserver' in window)) return;
    if(!revealer) { revealer = new IntersectionObserver(entries => entries.forEach(e => { if(e.isIntersecting) { e.target.setAttribute('data-ui-seen', ''); revealer.unobserve(e.target); } }), {rootMargin: '0px 0px -40px 0px'}); document.documentElement.classList.add('reveal'); }
    all('main section:not([data-ui-seen])').forEach(s => revealer.observe(s));
  }

  // Pages the user opened recently (palette).
  function remember() {
    const title = ($('main h1')?.textContent || document.title).trim(); if(!title) return;
    try {
      const url = location.pathname + location.search, list = JSON.parse(localStorage.getItem('idp-recent') || '[]').filter(r => r.url !== url);
      list.unshift({url, title: title.slice(0, 90), at: Date.now()}); localStorage.setItem('idp-recent', JSON.stringify(list.slice(0, 8)));
    } catch (_) {}
  }
  const recent = () => { try { return JSON.parse(localStorage.getItem('idp-recent') || '[]'); } catch (_) { return []; } };

  /* ---------- Live indicator and activity log ---------- */
  let liveOn = false;
  function updatePill() {
    const header = $('header'); if(!header || !skinned() || !document.body.dataset.live) return;
    let pill = $('[data-js="live-pill"]', header);
    if(!pill) { pill = el('button', {type: 'button', class: 'live-pill', 'data-js': 'live-pill', 'aria-haspopup': 'dialog'}, el('i', {'aria-hidden': 'true'}), el('span'), el('b')); ($('[data-palette-open]', header) || $('[data-theme-toggle]', header))?.before(pill); }
    pill.dataset.state = liveOn ? 'on' : 'off';
    $('span', pill).textContent = liveOn ? 'En direct' : 'Hors ligne';
    $('b', pill).textContent = unread ? String(Math.min(unread, 99)) : '';
    pill.setAttribute('aria-label', (liveOn ? 'Connecté en temps réel' : 'Temps réel déconnecté') + (unread ? `, ${unread} nouveaux événements` : '') + '. Ouvrir le journal d’activité');
  }
  function setLive(on) { if(liveOn !== on) { liveOn = on; updatePill(); } }
  function renderActivity() {
    const panel = $('.activity'); if(!panel) return;
    const list = $('ol', panel);
    list.replaceChildren(...(activity.length ? activity.map(a => { const [status, icon] = KIND[a.kind] || KIND.info; const li = el('li', status ? {'data-status': status} : {}, el('i', {'aria-hidden': 'true', text: icon, style: 'font-style:normal;color:var(--state,var(--accent));font-weight:800'}), el('div', {}, el('span', {text: a.text}), el('time', {datetime: a.at.toISOString(), text: a.at.toLocaleTimeString('fr-FR')}))); return li; })
      : [el('li', {}, el('i', {text: '·'}), el('span', {class: 'muted', text: 'Aucun événement depuis l’ouverture de la page. Les changements reçus en direct s’afficheront ici.'}))]));
  }
  function toggleActivity(force) {
    let panel = $('.activity');
    const open = force ?? !panel;
    if(!open) { panel?.remove(); $('[data-js="live-pill"]')?.setAttribute('aria-expanded', 'false'); return; }
    if(!panel) { panel = el('div', {class: 'activity', 'data-js': 'activity', role: 'dialog', 'aria-label': 'Journal d’activité en direct'}, el('h2', {text: 'Activité en direct'}), el('ol')); document.body.append(panel); }
    unread = 0; updatePill(); renderActivity();
    $('[data-js="live-pill"]')?.setAttribute('aria-expanded', 'true');
  }

  /* ---------- Command palette (Ctrl+K) ---------- */
  const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  function paletteItems() {
    const items = [], seen = new Set();
    const add = (group, icon, label, hint, run, id) => { label = (label || '').replace(/\s+/g, ' ').trim(); const k = id || group + label; if(!label || seen.has(k)) return; seen.add(k); items.push({group, icon, label, hint, run}); };
    const path = href => new URL(href, location.href).pathname;
    add('Actions', '◐', 'Basculer le thème clair / sombre', 'T', () => toggleTheme($('[data-theme-toggle]')));
    add('Actions', '↻', 'Relire les données de cette page', '', () => { refresh(); toast('Page relue depuis le serveur.'); });
    add('Actions', '◉', 'Ouvrir le journal d’activité en direct', '', () => toggleActivity(true));
    add('Actions', '⇡', 'Revenir en haut de la page', '', () => scrollTo({top: 0, behavior: reduced.matches ? 'instant' : 'smooth'}));
    all('header a[href]:not(.brand), .workspace-nav a[href]').forEach(a => add('Navigation', '→', a.textContent, path(a.href), () => go(a.href), 'nav' + path(a.href)));
    all('[data-pipeline-card]').forEach(card => { const a = $('h3 a', card); if(a) add('Pipelines', card.dataset.status === 'SUCCEEDED' ? '✓' : FAILED.includes(card.dataset.status) ? '×' : '▸', a.textContent + ' · ' + ($('code', card)?.textContent || ''), $('.badge', card)?.textContent.trim(), () => go(a.href), 'nav' + path(a.href)); });
    all('main section h2').forEach(h => { const s = h.closest('section'); add('Sur cette page', '§', h.textContent, '', () => { s.scrollIntoView({behavior: reduced.matches ? 'instant' : 'smooth', block: 'start'}); s.classList.remove('live-updated'); void s.offsetWidth; s.classList.add('live-updated'); }); });
    recent().forEach(r => add('Récemment ouverts', '◷', r.title, ago(new Date(r.at)), () => go(r.url), 'nav' + new URL(r.url, location.href).pathname));
    return items;
  }
  function highlight(label, q) {
    const i = norm(label).indexOf(q);
    if(!q || i < 0) return [document.createTextNode(label)];
    return [document.createTextNode(label.slice(0, i)), el('mark', {text: label.slice(i, i + q.length)}), document.createTextNode(label.slice(i + q.length))];
  }
  function score(label, q) {
    if(!q) return 1;
    const t = norm(label), i = t.indexOf(q);
    if(i >= 0) return 100 - i + (i === 0 || t[i - 1] === ' ' ? 50 : 0);
    let j = 0; for(const c of t) if(c === q[j]) j++;          // letters in order ("pip ec" → "Pipelines en échec")
    return j === q.length ? 10 : 0;
  }
  function openPalette(initial = '') {
    if(!skinned() || $('.palette')) return;
    const restore = document.activeElement;
    const items = paletteItems();
    const input = el('input', {type: 'text', role: 'combobox', 'aria-expanded': 'true', 'aria-controls': 'palette-list', 'aria-autocomplete': 'list', placeholder: 'Rechercher une page, un pipeline, une action…', autocomplete: 'off', spellcheck: 'false'});
    const list = el('ul', {id: 'palette-list', role: 'listbox', 'aria-label': 'Résultats'});
    const foot = el('footer', {}, el('span', {}, el('kbd', {text: '↑↓'}), ' naviguer'), el('span', {}, el('kbd', {text: 'Entrée'}), ' ouvrir'), el('span', {}, el('kbd', {text: 'Échap'}), ' fermer'), el('span', {}, el('kbd', {text: 'g'}), ' puis ', el('kbd', {text: 'd'}), ' espace DevOps · ', el('kbd', {text: 'p'}), ' projets · ', el('kbd', {text: 'c'}), ' CI'), el('span', {}, el('kbd', {text: 't'}), ' thème'));
    const overlay = el('div', {class: 'palette', 'data-js': 'palette', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Recherche rapide'}, el('div', {}, input, list, foot));
    let shown = [], active = 0;
    const close = () => { overlay.remove(); restore?.focus?.({preventScroll: true}); };
    const choose = i => { const item = shown[i]; if(!item) return; close(); item.run(); };
    const select = i => { active = Math.max(0, Math.min(shown.length - 1, i)); all('[role=option]', list).forEach((li, n) => { li.setAttribute('aria-selected', String(n === active)); if(n === active) { input.setAttribute('aria-activedescendant', li.id); li.scrollIntoView({block: 'nearest'}); } }); };
    const draw = () => {
      const q = norm(input.value.trim());
      shown = items.map(it => ({...it, s: score(it.label, q) || (it.hint && score(it.hint, q) / 2) || 0})).filter(it => it.s > 0);
      if(q) shown.sort((a, b) => b.s - a.s);
      shown = shown.slice(0, 40);
      const rows = []; let group = null;
      shown.forEach((it, n) => {
        if(!q && it.group !== group) { group = it.group; rows.push(el('li', {class: 'group', role: 'presentation', text: group})); }
        const li = el('li', {role: 'option', id: 'palette-' + n, 'aria-selected': 'false'}, el('i', {'aria-hidden': 'true', text: it.icon}), el('span', {}, ...highlight(it.label, q)), el('small', {class: 'muted', text: it.hint || ''}));
        li.addEventListener('click', () => choose(n)); li.addEventListener('pointermove', () => { if(active !== n) select(n); });
        rows.push(li);
      });
      list.replaceChildren(...(rows.length ? rows : [el('li', {class: 'group', role: 'presentation', text: 'Aucun résultat'})]));
      select(0);
    };
    input.addEventListener('input', draw);
    input.addEventListener('keydown', e => {
      if(e.key === 'ArrowDown') { e.preventDefault(); select(active + 1); }
      else if(e.key === 'ArrowUp') { e.preventDefault(); select(active - 1); }
      else if(e.key === 'Enter') { e.preventDefault(); choose(active); }
      else if(e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); close(); }
    });
    overlay.addEventListener('pointerdown', e => { if(e.target === overlay) close(); });
    document.body.append(overlay);
    input.value = initial; draw(); input.focus();
  }

  // Keyboard shortcuts. Never active while the user types in a field.
  let leader = 0;
  document.addEventListener('keydown', e => {
    const k = (e.key || '').toLowerCase();
    if((e.ctrlKey || e.metaKey) && k === 'k') { e.preventDefault(); $('.palette') ? $('.palette').remove() : openPalette(); return; }
    if(e.key === 'Escape') { toggleActivity(false); return; }
    const typing = e.target.closest?.('input,textarea,select,[contenteditable=""],[contenteditable=true]');
    if(typing || e.ctrlKey || e.metaKey || e.altKey || $('.palette') || $('dialog[open]')) return;
    if(Date.now() - leader < 1200) {
      leader = 0;
      const target = {d: '/workspace/', p: '/projects/', c: '/ci/', h: '/'}[k];
      if(target) { e.preventDefault(); go(target); }
      return;
    }
    if(k === 'g') { leader = Date.now(); return; }
    if(e.key === '/' || e.key === '?') { e.preventDefault(); openPalette(); return; }
    if(k === 't') { toggleTheme($('[data-theme-toggle]')); }
  });

  // Pointer effects: a spotlight following the pointer on cards, a ripple on buttons.
  let spotFrame = 0;
  document.addEventListener('pointermove', e => {
    if(spotFrame || reduced.matches) return;
    spotFrame = requestAnimationFrame(() => { spotFrame = 0; const card = e.target.closest?.(SPOT); if(!card) return; const r = card.getBoundingClientRect(); card.style.setProperty('--mx', e.clientX - r.left + 'px'); card.style.setProperty('--my', e.clientY - r.top + 'px'); });
  }, {passive: true});
  document.addEventListener('pointerdown', e => {
    const b = e.target.closest?.('button:not([disabled]),.button'); if(!b || reduced.matches || !skinned()) return;
    const r = b.getBoundingClientRect(), size = Math.max(r.width, r.height);
    const dot = el('span', {class: 'ripple', 'data-js': 'ripple', 'aria-hidden': 'true'});
    dot.style.width = dot.style.height = size + 'px'; dot.style.left = e.clientX - r.left - size / 2 + 'px'; dot.style.top = e.clientY - r.top - size / 2 + 'px';
    b.append(dot); setTimeout(() => dot.remove(), 650);
  }, {passive: true});
  addEventListener('scroll', () => document.documentElement.classList.toggle('scrolled', scrollY > 8), {passive: true});

  let live = null;
  function stopLive() { if(live) { live.stop(); live = null; } }
  function initPage() {
    themeLabel(); applyFilter(); countUp();
    if(skinned()) { currentLinks(); health(); relativeTimes(); runProgress(); drawDag(); stepper(); reveal(); updatePill(); remember(); }
    if(!live) live = startLive();
    else live.sync?.();
  }

  // Re-read the current page and merge it. Coalesced: one request at a time, at most one queued.
  let reading = false, again = false;
  async function refresh() {
    if(fromPost) return;
    if(reading || posting) { again = true; return; }
    reading = true;
    try {
      const res = await fetch(location.href, {credentials: 'same-origin', cache: 'no-store', headers: {'X-Requested-With': 'fetch'}});
      if(!res.ok || res.redirected || !(res.headers.get('content-type') || '').includes('text/html')) return;
      const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
      if(signature(doc) === signature(document)) render(doc, true);
    } catch (_) { /* the next change will try again */ }
    finally { reading = false; if(again) { again = false; setTimeout(refresh, 300); } }
  }

  function openSocket(path, onData, onClose) {
    if(!path || !('WebSocket' in window)) return null;
    let socket;
    try { socket = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + path); } catch (_) { return null; }
    socket.addEventListener('open', () => setLive(true));
    socket.addEventListener('message', event => { let data; try { data = JSON.parse(event.data); } catch (_) { return; } onData(data); });
    socket.addEventListener('close', event => { setLive(false); onClose?.(event); });
    return socket;
  }

  function startLive() {
    const container = $('[data-status-url]'), initial = $('#live-snapshot');
    if(container && initial) return trackRun(container, initial);
    // Any other page of a signed-in user: re-read the page when the user's data changes.
    const path = document.body.dataset.live;
    if(!path) return null;
    let version = null, stopped = false, socket = null, retry = null, delay = 2000;
    const connect = () => {
      socket = openSocket(path, data => { delay = 2000; if(version !== null && data.version !== version) refresh(); version = data.version; },
        () => { socket = null; if(!stopped) { retry = setTimeout(connect, delay); delay = Math.min(delay * 2, 30000); } });
    };
    connect();
    // Coming back to a hidden tab: one re-read catches anything missed while the socket was closed.
    const visible = () => { if(document.visibilityState === 'visible' && !socket && !stopped) { clearTimeout(retry); connect(); refresh(); } };
    document.addEventListener('visibilitychange', visible);
    return {stop() { stopped = true; clearTimeout(retry); socket?.close(); document.removeEventListener('visibilitychange', visible); }};
  }

  // Pipeline and Agent pages: the socket also carries states (toasts, automatic continuation).
  function trackRun(container, initial) {
    let previous; try { previous = JSON.parse(initial.textContent); } catch (_) { return null; }
    const deadline = Date.now() + 600000; let timer, busy = false, stopped = false, submitting = false, socket = null, connected = false;
    const notice = () => $('[data-live-note]');
    const say = text => { const n = notice(); if(n) n.textContent = text; };
    const auto = () => $('#auto-continue');
    const syncContinueButton = () => { const button = $('#agent-continue button'); if(button) button.hidden = !!auto()?.checked; };
    const box = auto();
    if(box) { try { box.checked = localStorage.getItem('idp-auto-continue') !== 'off'; } catch (_) {} }
    const onToggle = event => { if(event.target.id !== 'auto-continue') return; try { localStorage.setItem('idp-auto-continue', event.target.checked ? 'on' : 'off'); } catch (_) {} syncContinueButton(); if(event.target.checked) continueIfReady(previous); };
    document.addEventListener('change', onToggle);
    syncContinueButton();
    // Time budget shown second by second between two server snapshots (display only; the server decides).
    let budgetAt = Date.now();
    const showBudget = () => {
      const budget = $('[data-time-budget]'); if(!budget || previous.remaining_seconds === undefined) return;
      const left = previous.active ? Math.max(0, Math.round(previous.remaining_seconds - (Date.now() - budgetAt) / 1000)) : previous.remaining_seconds;
      budget.value = left; const value = $('[data-time-left]'); if(value && value.textContent !== String(left)) value.textContent = left;
      const wrap = budget.closest('.budget'); if(wrap) { if(previous.active && left < 30) wrap.setAttribute('data-ui-low', ''); else wrap.removeAttribute('data-ui-low'); }
    };
    const ticker = setInterval(showBudget, 1000);
    function continueIfReady(data) {
      const form = $('#agent-continue');
      if(!data.work_available || !form || !auto()?.checked || submitting) return false;
      submitting = true; say('Résultat prêt : l’Agent poursuit automatiquement.');
      form.requestSubmit(); return true;
    }
    async function apply(data) {
      if(data.version !== previous.version) {
        for(const item of data.analyses || []) { const old = (previous.analyses || []).find(x => x.id === item.id); if(old && old.status !== item.status) toast((item.name || item.idea) + ' : ' + item.label, kindOf(item.status)); }
        if(previous.status && data.status !== previous.status && data.label) toast('Pipeline : ' + data.label, kindOf(data.status));
        if(previous.status && data.status !== previous.status && ['SUCCEEDED','COMPLETED'].includes(data.status)) celebrate();
        if(!previous.has_agent_answer && data.has_agent_answer) { toast('L’Agent a terminé : réponse finale disponible.', 'success'); $('#agent-final')?.setAttribute('data-ui-reveal', ''); }
        previous = data;
        await refresh();
      }
      previous = data; budgetAt = Date.now();
      if(continueIfReady(data)) return true;
      // Manual prompt only when no turn is already being sent.
      if(data.work_available && !submitting) { const form = $('#agent-continue'); if(form) { form.hidden = false; $('button', form)?.classList.add('primary'); say('Un résultat est prêt. Cliquez sur « Continuer l’orchestration » pour l’examiner.'); } }
      showBudget();
      if(!data.active && !connected) { stopped = true; if(!data.results_arrived) say('Affichage à jour. Aucune exécution en cours.'); }
      return false;
    }
    function connect() {
      socket = openSocket(container.dataset.wsUrl, data => apply(data).catch(() => {}), () => { const was = connected; connected = false; socket = null;
        if(!stopped && !submitting) { if(was) say('Temps réel interrompu : suivi périodique en secours.'); schedule(); } });
      if(socket) socket.addEventListener('open', () => { connected = true; clearTimeout(timer); say('Connecté en temps réel : la page se met à jour dès qu’un résultat change.'); });
      return !!socket;
    }
    async function poll() {
      if(stopped || busy || connected || document.visibilityState === 'hidden') return;
      if(Date.now() >= deadline) { stopped = true; say('Suivi automatique arrêté après dix minutes. Rechargez la page pour le reprendre.'); return; }
      busy = true;
      try {
        const res = await fetch(container.dataset.statusUrl, {credentials: 'same-origin', cache: 'no-store'});
        if(!res.ok || res.redirected) throw Error('unavailable');
        if(await apply(await res.json())) return;
      } catch (_) { stopped = true; say('Suivi indisponible. Rechargez la page.'); }
      finally { busy = false; schedule(); }
    }
    function schedule() { clearTimeout(timer); if(!stopped && !connected && previous.active && document.visibilityState !== 'hidden') timer = setTimeout(poll, 4000); }
    const visible = () => { clearTimeout(timer); if(document.visibilityState === 'visible') schedule(); };
    document.addEventListener('visibilitychange', visible);
    if(!continueIfReady(previous) && !connect()) schedule();
    return {
      sync: syncContinueButton,   // a merged page brings the button back: keep it hidden in automatic mode
      stop() { stopped = true; clearTimeout(timer); clearInterval(ticker); socket?.close(); document.removeEventListener('visibilitychange', visible); document.removeEventListener('change', onToggle); },
    };
  }

  window.addEventListener('pagehide', stopLive);
  window.idpRefresh = refresh;   // same re-read the socket triggers (GET only); used by the browser checks
  enhance(); initPage();
})();
