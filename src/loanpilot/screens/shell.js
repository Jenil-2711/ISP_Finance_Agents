/* The bar and footer every screen shares (one piece of code, so every screen, now and later, gets the same navigation).
   Shell.mount({ active }) puts the top bar (Portfolio, Loan, Events, Upload a letter, and a borrower picker) at the top of the page and the
   footer at the bottom. It remembers the borrower and the loan between pages, so the bar works the same on every screen. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./format.js'));
  else root.Shell = factory(root.Fmt);
})(this, function (Fmt) {
  const DEMO = {
    DC01: 'A switch that pays', DC02: 'A switch that does not pay', DC03: 'Expensive prepayment on a fixed loan', DC04: 'A bonus: prepay or invest',
    DC05: 'Tenure stretched after a rate hike', DC06: 'A low headline rate (a teaser)', DC07: 'Several loans: which first', DC08: 'A business loan with charges',
  };
  const state = { borrower: null, loan: null, case: null, demo: [], health: null, active: 'home' };
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },  /* storage may be off: the bar still works */
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* ignore */ } },
    del(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } },
  };
  const $ = (id) => document.getElementById(id);
  const ABOUT = '<a href="/#/about">Disclaimer and privacy</a>';  /* screen 12, linked from every footer */

  function ensure(id, tag, atStart) {
    let el = $(id);
    if (!el) {
      el = document.createElement(tag);
      el.id = id;
      if (atStart) document.body.insertBefore(el, document.body.firstChild); else document.body.appendChild(el);
    }
    return el;
  }

  /* the bar's links for a given state: [name, where it goes (null: not available yet), is it the page you are on] */
  function navItems(st) {
    const b = st.borrower, l = st.loan, c = st.case, a = st.active;
    return [
      ['Portfolio', b ? `/#/portfolio/${b}` : '/#/', a === 'home' || a === 'portfolio'],
      ['Loan', l ? `/#/loan/${l}` : null, a === 'loan'],
      ['Rules', l ? `/#/rules/${l}` : null, a === 'rules'],
      ['Events', b ? `/#/events/${b}` : null, a === 'events'],
      ['Trace', c ? `/#/trace/${c}` : null, a === 'case'],  /* the latest case; every case page (trace, scenarios, refinance, explanation, approval) marks it */
      ['Upload a letter', '/upload', a === 'upload'],
    ];
  }

  function renderNav() {
    $('lp-nav').innerHTML = navItems(state).map(([name, href, on]) => href
      ? `<a href="${Fmt.esc(href)}" class="${on ? 'on' : ''}"${on ? ' aria-current="page"' : ''}>${name}</a>`
      : `<a class="off" aria-disabled="true">${name}</a>`).join('');
  }

  function renderPicker() {
    const sel = $('lp-select');
    sel.innerHTML = '<option value="">Pick a demo borrower…</option>' + state.demo.map((d) =>
      `<option value="${Fmt.esc(d.borrower_id)}">${Fmt.esc(d.borrower_id)} · ${Fmt.esc(d.demo_case_id)} · ${Fmt.esc(DEMO[d.demo_case_id] || '')}</option>`).join('');
    if (state.borrower && state.demo.some((d) => d.borrower_id === state.borrower)) sel.value = state.borrower;
  }

  function renderFoot() {
    const h = state.health;
    const mode = h ? `<span class="lp-mode ${h.mode === 'live' ? 'live' : ''}">${h.mode === 'live' ? 'Live AI' : 'Demo mode'}</span>: ${Fmt.esc(h.mode_note.replace(/^(Demo|Live) mode: /, ''))}${h.fallback ? ` <strong>${Fmt.esc(h.fallback)}</strong>` : ''}${h.requests_per_day ? ` AI requests today: ${Fmt.esc(h.requests_today)} of ${Fmt.esc(h.requests_per_day)}.` : ''} Rates and balances are as of ${Fmt.esc(Fmt.date(h.as_of))}.` : '';
    const n = state.news;
    const news = n ? ` <span class="lp-news ${n.state === 'running' ? 'ok' : ''}">${Fmt.esc(n.message)}</span> The news is real; the loans and rates it is applied to are made up.` : '';
    $('lp-foot').innerHTML = `Educational project, not financial advice. All data is made up. Names, addresses and numbers are hidden before any AI reads anything. ${mode}${news} ${ABOUT}`;
  }

  /* "b0007 " -> "B0007"; anything that is not a borrower id -> null */
  function borrowerId(raw) {
    const id = String(raw == null ? '' : raw).trim().toUpperCase();
    return /^B\d{4}$/.test(id) ? id : null;
  }

  /* open a borrower's portfolio from any page */
  function openBorrower(raw) {
    const id = borrowerId(raw);
    const err = $('lp-err');
    if (!id) { err.textContent = 'A borrower id looks like B0005.'; return false; }
    err.textContent = '';
    setBorrower(id);
    if (location.pathname === '/') location.hash = `#/portfolio/${id}`;
    else location.href = `/#/portfolio/${id}`;
    return true;
  }

  function setBorrower(id) { state.borrower = id; store.set('lp.borrower', id); }
  function setLoan(id) { state.loan = id; store.set('lp.loan', id); }
  function setCase(id) { state.case = id; store.set('lp.case', id); }
  function clearCase() { state.case = null; store.del('lp.case'); }
  function clearBorrower() { state.borrower = null; store.del('lp.borrower'); }

  /* change what the bar shows (the active screen, the borrower, the loan) without rebuilding it */
  function update(next) {
    Object.assign(state, next || {});
    renderNav(); renderPicker();
  }

  /* build the bar and footer; resolves when the demo borrowers and the app's mode are known */
  async function mount(opts) {
    state.active = (opts && opts.active) || 'home';
    state.borrower = store.get('lp.borrower');
    state.loan = store.get('lp.loan');
    state.case = store.get('lp.case');
    const top = ensure('lp-top', 'header', true), foot = ensure('lp-foot', 'footer', false);
    top.className = 'lp-top'; foot.className = 'lp-foot';
    top.innerHTML = `<a class="lp-brand" href="/#/">LoanPilot</a><nav id="lp-nav" aria-label="Main"></nav>
      <form class="lp-picker" id="lp-picker" autocomplete="off"><label for="lp-select">Borrower</label>
        <select id="lp-select" aria-label="Pick a demo borrower"></select>
        <input id="lp-id" placeholder="or type B0123" aria-label="Type a borrower id" maxlength="8"><button type="submit">Go</button><span class="lp-err" id="lp-err" role="alert"></span></form>`;
    foot.innerHTML = `Educational project, not financial advice. All data is made up. ${ABOUT}`;
    $('lp-picker').addEventListener('submit', (e) => { e.preventDefault(); const typed = $('lp-id').value.trim(); if (openBorrower(typed || $('lp-select').value) && typed) $('lp-id').value = ''; });
    $('lp-select').addEventListener('change', (e) => { if (e.target.value) openBorrower(e.target.value); });
    renderNav(); renderPicker();
    try {
      const [demo, health] = await Promise.all([fetch('/api/borrowers?demo_only=true').then((r) => r.json()), fetch('/api/health').then((r) => r.json())]);
      state.demo = demo.borrowers || []; state.health = health;
      try { const r = await fetch('/api/news/status'); if (r.ok) state.news = await r.json(); } catch (e) { /* the footer works without it */ }
    } catch (e) { /* the page shows its own errors; the bar still works */ }
    renderNav(); renderPicker(); renderFoot();
  }

  return { mount, update, state, DEMO, setBorrower, setLoan, setCase, clearCase, clearBorrower, openBorrower, navItems, borrowerId };
});
