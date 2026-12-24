/* The parts every screen shares: the header (wordmark, quick nav, borrower picker, menu button), the full-screen menu, the footer, toasts, the loading
   line and the "can't reach the server" bar. It keeps the old website's Shell API (setBorrower, setLoan, setCase, update, state …) and the same browser
   storage keys (lp.borrower, lp.loan, lp.case), so the screens ported from the old site work unchanged and both sites agree on what you were looking at. */
(function (root) {
  'use strict';
  const F = root.Fmt;
  const DEMO = {
    DC01: 'A switch that pays', DC02: 'A switch that does not pay', DC03: 'Expensive prepayment on a fixed loan', DC04: 'A bonus: prepay or invest',
    DC05: 'Tenure stretched after a rate hike', DC06: 'A low headline rate (a teaser)', DC07: 'Several loans: which first', DC08: 'A business loan with charges',
  };
  const state = { borrower: null, loan: null, case: null, demo: [], health: null, news: null, active: 'home', me: null };
  const DEMO_FLAG = 'lp.demo';  /* this browser tab is looking at the demo */
  const tab = {
    get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { sessionStorage.setItem(k, v); } catch (e) { /* ignore */ } },
    del(k) { try { sessionStorage.removeItem(k); } catch (e) { /* ignore */ } },
  };
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* storage may be off: the site still works */ } },
    del(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } },
  };
  const $ = (id) => document.getElementById(id);

  // ---------------------------------------------------------------- your own account, or the demo (D-085)
  /* The demo borrowers and their cases are only ever shown in the demo: opened by anyone, signed in or not, and always on in the preview without a login.
     Signed in and outside the demo, a person sees their own loans and cases only, and nothing at all until they have added a letter. A local backend with no
     accounts (a laptop) has nobody's own loans to show, so it stays in the demo. */
  const preview = () => !!(root.Auth && root.Auth.user && root.Auth.user.preview);
  const demoOn = () => tab.get(DEMO_FLAG) === '1';
  const inDemo = () => demoOn() || !root.Auth.user || preview() || !!(state.me && !state.me.signed_in);
  const isOwnId = (id) => /^(B9\d{3}|LN9\d{4})$/.test(String(id || ''));
  const label = (id) => (isOwnId(id) ? 'Your portfolio' : `Borrower ${id}`);

  function forget() { clearBorrower(); clearLoan(); clearCase(); }

  /* the signed-in person's own loans, letters and cases (GET /api/me); asked again when something of theirs changed */
  async function loadMe(again) {
    if (!root.Auth.user || preview()) { state.me = null; return null; }
    if (!state.me || again) {
      const me = await root.API.me();
      if (!me.signed_in && root.LP_CONFIG.SERVER) throw new Error("Can't check your sign-in right now. Please try again in a minute, or sign out and in again.");  /* never the demo instead */
      state.me = me;
    }
    if (!inDemo()) {
      if (!isOwnId(state.borrower)) forget();
      if (state.me.borrower_id && state.borrower !== state.me.borrower_id) setBorrower(state.me.borrower_id);
    }
    return state.me;
  }

  function enterDemo(hash) {
    if (!inDemo()) forget();
    tab.set(DEMO_FLAG, '1');
    renderUser(); renderNav(); renderPicker();
    if (hash) { if (location.hash === hash) root.dispatchEvent(new HashChangeEvent('hashchange')); else location.hash = hash; }
  }
  /* back to the person's own pages, or to the login page for a visitor */
  function exitDemo() {
    tab.del(DEMO_FLAG);
    forget();
    renderUser(); renderNav(); renderPicker();
    const to = root.Auth.user ? '#/' : '#/login';
    if (location.hash === to) root.dispatchEvent(new HashChangeEvent('hashchange')); else location.hash = to;
  }
  function endDemo() { tab.del(DEMO_FLAG); }

  /* the quick nav for a given state: [name, where it goes, is it the page you are on]. Every item always works: with no borrower, loan or case
     chosen yet, it opens a page that says so and lets you choose one (router.js, "choose"), so nothing is ever greyed out. */
  function navItems(st) {
    const b = st.borrower, l = st.loan, c = st.case, a = st.active;
    return [
      ['Portfolio', b ? `#/portfolio/${b}` : '#/', a === 'home' || a === 'portfolio'],
      ['Loan', l ? `#/loan/${l}` : '#/loan', a === 'loan'],
      ['Rules', l ? `#/rules/${l}` : '#/rules', a === 'rules'],
      ['Events', b ? `#/events/${b}` : '#/events', a === 'events'],
      ['Trace', c ? `#/trace/${c}` : '#/trace', a === 'case'],
      ['Upload', '#/upload', a === 'upload'],
    ];
  }

  function navHtml(items) {
    return items.map(([name, href, on]) => `<a href="${F.esc(href)}" class="${on ? 'on' : ''}"${on ? ' aria-current="page"' : ''}>${name}</a>`).join('');
  }

  function renderNav() {
    const items = navItems(state);
    $('qnav').innerHTML = navHtml(items);
    $('mnav').innerHTML = navHtml(items);
    /* the big menu: Events needs a borrower; mark the page you are on */
    document.querySelectorAll('#menu nav.big a').forEach((a) => {
      if (a.dataset.needs === 'borrower') a.setAttribute('href', state.borrower ? `#/events/${state.borrower}` : '#/events');
      const here = (location.hash || '#/').split('/').slice(0, 2).join('/');
      const target = a.getAttribute('href').split('/').slice(0, 2).join('/');
      a.classList.toggle('on', here === target || (target === '#/' && (here === '#/' || here === '#')));
    });
  }

  function renderPicker() {
    const opts = '<option value="">Pick a demo borrower…</option>' + state.demo.map((d) =>
      `<option value="${F.esc(d.borrower_id)}">${F.esc(d.borrower_id)} · ${F.esc(d.demo_case_id)} · ${F.esc(DEMO[d.demo_case_id] || '')}</option>`).join('');
    ['lp-select', 'm-select'].forEach((id) => {
      const sel = $(id);
      sel.innerHTML = opts;
      if (state.borrower && state.demo.some((d) => d.borrower_id === state.borrower)) sel.value = state.borrower;
    });
  }

  function providerName(h) {
    if (!h || h.mode !== 'live') return null;
    return h.provider === 'gemini' ? 'Google Gemini' : h.provider === 'anthropic' ? 'Claude (Anthropic)' : 'a live AI';
  }

  function renderFoot() {
    const h = state.health;
    const mode = h ? ` <span class="lp-mode ${h.mode === 'live' ? 'live' : ''}">${h.mode === 'live' ? 'Live AI' : 'Demo mode'}</span> ${F.esc(String(h.mode_note || '').replace(/^(Demo|Live) mode: /, ''))}${h.fallback ? ` <strong>${F.esc(h.fallback)}</strong>` : ''}${h.requests_per_day ? ` AI requests today: ${F.esc(h.requests_today)} of ${F.esc(h.requests_per_day)}.` : ''} Rates and balances are as of ${F.esc(F.date(h.as_of))}.` : '';
    const n = state.news;
    const news = n ? ` <span class="lp-news ${n.state === 'running' ? 'ok' : ''}">${F.esc(n.message)}</span> The news is real; the loans and rates it is applied to are synthetic.` : '';
    $('foot').innerHTML = `All data are synthetic. Names, addresses and numbers are hidden before any AI reads anything.${mode}${news} <a href="#/about">Disclaimer and privacy</a> · <a href="#/team">Team</a>`;
    $('colophon').textContent = `Synthetic data · ${h ? (h.mode === 'live' ? 'Live AI' : 'Demo mode') : ''}`;
  }

  function renderUser() {
    const u = root.Auth && root.Auth.user;
    $('user').textContent = u ? (u.preview ? 'Preview' : (u.name || u.email || '')) : '';
    $('signout').textContent = u && u.preview ? 'Leave the preview' : 'Sign out';
    const demo = inDemo();
    document.body.dataset.mode = demo ? 'demo' : 'own';
    $('signout').hidden = !u;
    $('signin').hidden = !!u;
    $('user').hidden = demoOn();
    $('demoExit').hidden = !demoOn();  /* the preview without a login has nothing else to go back to */
    $('mdemo').hidden = preview();
    $('mdemo').textContent = demo ? 'Exit the demo' : 'See the demo';
    document.querySelectorAll('#menu [data-demo-only]').forEach((a) => { a.hidden = !demo; });
  }

  /* "b0007 " -> "B0007"; anything that is not a borrower id -> null (the old borrowerId) */
  function borrowerId(raw) {
    const id = String(raw == null ? '' : raw).trim().toUpperCase();
    return /^B\d{4}$/.test(id) ? id : null;
  }

  function openBorrower(raw, errId) {
    const id = borrowerId(raw);
    const err = $(errId || 'lp-err');
    if (!id) { err.textContent = 'A borrower id looks like B0005.'; return false; }
    err.textContent = '';
    setBorrower(id);
    setMenu(false);
    location.hash = `#/portfolio/${id}`;
    return true;
  }

  /* a different borrower: forget the previous borrower's loan and case, so Loan, Rules and Trace never show someone else's (pages that open a loan
     or a case set it again after the borrower) */
  function setBorrower(id) {
    if (id !== state.borrower) { state.loan = null; store.del('lp.loan'); state.case = null; store.del('lp.case'); }
    state.borrower = id; store.set('lp.borrower', id);
  }
  function setLoan(id) { state.loan = id; store.set('lp.loan', id); }
  function setCase(id) { state.case = id; store.set('lp.case', id); }
  function clearCase() { state.case = null; store.del('lp.case'); }
  function clearBorrower() { state.borrower = null; store.del('lp.borrower'); }
  function clearLoan() { state.loan = null; store.del('lp.loan'); }

  function update(next) { Object.assign(state, next || {}); renderNav(); renderPicker(); }

  // ---------------------------------------------------------------- the menu
  function setMenu(on) {
    document.body.classList.toggle('menu', on);
    const b = $('menuBtn');
    b.setAttribute('aria-expanded', String(on));
    b.setAttribute('aria-label', on ? 'Close menu' : 'Open menu');
    $('menu').setAttribute('aria-hidden', String(!on));
    if (on) { renderNav(); const first = document.querySelector('#menu nav.big a'); if (first) setTimeout(() => first.focus({ preventScroll: true }), 300); }
  }

  // ---------------------------------------------------------------- toasts, the loading line, the connection bar
  let toastTimer = null;
  function toast(text, ms) {
    const t = $('toast');
    t.textContent = text;
    t.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove('on'), ms || 3200);
  }
  let busy = 0, busyTimer = null;
  function loading(on) {
    const p = $('progress');
    busy = Math.max(0, busy + (on ? 1 : -1));
    clearTimeout(busyTimer);
    if (busy > 0) { p.classList.add('on'); p.style.width = '62%'; }
    else { p.style.width = '100%'; busyTimer = setTimeout(() => { p.classList.remove('on'); p.style.width = '0'; }, 380); }
  }
  let retryFn = null;
  function setOffline(off, retry) {
    $('netbar').hidden = !off;
    if (retry) retryFn = retry;
  }

  // ---------------------------------------------------------------- start
  function wire() {
    $('picker').addEventListener('submit', (e) => { e.preventDefault(); const typed = $('lp-id').value.trim(); if (openBorrower(typed || $('lp-select').value) && typed) $('lp-id').value = ''; });
    $('lp-select').addEventListener('change', (e) => { if (e.target.value) openBorrower(e.target.value); });
    $('mpicker').addEventListener('submit', (e) => { e.preventDefault(); const typed = $('m-id').value.trim(); if (openBorrower(typed || $('m-select').value, 'm-err') && typed) $('m-id').value = ''; });
    $('m-select').addEventListener('change', (e) => { if (e.target.value) openBorrower(e.target.value, 'm-err'); });
    $('menuBtn').addEventListener('click', () => setMenu(!document.body.classList.contains('menu')));
    $('menu').addEventListener('click', (e) => { if (e.target.closest('a[href]')) setMenu(false); });
    $('signout').addEventListener('click', async () => { setMenu(false); await root.Auth.signOut(); toast('Signed out.'); location.hash = '#/login'; });
    $('demoExit').addEventListener('click', exitDemo);
    $('mdemo').addEventListener('click', () => { setMenu(false); if (inDemo()) exitDemo(); else enterDemo('#/'); });
    $('netretry').addEventListener('click', () => { if (retryFn) retryFn(); });
    ['tourBtn', 'mtour'].forEach((id) => $(id).addEventListener('click', () => { setMenu(false); if (root.Tour) root.Tour.start(); }));
    root.API.onReachable((ok) => { if (ok) setOffline(false); });
    root.Auth.onChange((u) => { if (!u || (state.who && state.who !== u.id)) { state.me = null; } state.who = u ? u.id : null; renderUser(); });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      if (document.body.classList.contains('menu')) { setMenu(false); $('menuBtn').focus(); }
    });
  }

  /* load the demo borrowers, the app's mode and the news status (the bar and footer still work if any of them fails) */
  async function load() {
    try {
      const [demo, health] = await Promise.all([root.API.demoBorrowers(), root.API.health()]);
      state.demo = demo.borrowers || []; state.health = health;
      try { state.news = await root.API.newsStatus(); } catch (e) { /* the footer works without it */ }
    } catch (e) { /* the screens show their own errors; the bar still works */ }
    renderNav(); renderPicker(); renderFoot();
    return state;
  }

  function mount() {
    $('emptyDemo').addEventListener('click', () => enterDemo('#/'));
    state.borrower = store.get('lp.borrower');
    state.loan = store.get('lp.loan');
    state.case = store.get('lp.case');
    wire();
    renderNav(); renderPicker(); renderUser();
  }

  root.Shell = { mount, load, update, state, DEMO, setBorrower, setLoan, setCase, clearCase, clearBorrower, clearLoan, openBorrower, navItems, borrowerId,
    inDemo, demoOn, enterDemo, exitDemo, endDemo, loadMe, isOwnId, label,
    setMenu, toast, loading, setOffline, renderFoot, renderUser, providerName };
})(window);
