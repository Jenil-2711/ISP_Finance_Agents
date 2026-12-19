/* LoanPilot: one page, plain JavaScript, no build step. Screens 1 to 3 (portfolio, loan detail, event simulator) and the bar and footer every screen shares.
   Nothing is calculated here: every figure is the engine's own text, shown through Fmt (₹, Indian grouping, dates). Text from the server is always escaped. */
(function () {
  'use strict';
  const F = window.Fmt, C = window.Charts;
  const $ = (id) => document.getElementById(id);
  const main = () => $('main');

  const DEMO = {
    DC01: 'A switch that pays', DC02: 'A switch that does not pay', DC03: 'Expensive prepayment on a fixed loan', DC04: 'A bonus: prepay or invest',
    DC05: 'Tenure stretched after a rate hike', DC06: 'A low headline rate (a teaser)', DC07: 'Several loans: which first', DC08: 'A business loan with charges',
  };
  const STATE_TEXT = {
    new: 'Starting', analysing: 'The agents are working', waiting_for_approval: 'Waiting for your approval', approved: 'Approved', changed: 'Changed by you',
    rejected: 'Rejected', handed_over: 'Stopped: needs you', failed: 'Failed',
  };
  const STATE_CLASS = { waiting_for_approval: 'warn', handed_over: 'warn', approved: 'ok', changed: 'ok', rejected: 'bad', failed: 'bad' };

  const state = { borrower: null, loan: null, demo: [], health: null, cases: [], view: 'home', token: 0 };
  try { state.borrower = localStorage.getItem('lp.borrower'); } catch (e) { /* storage may be off: the page still works */ }

  // ---------------------------------------------------------------- talking to the backend
  async function api(path, body) {
    const res = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined);
    let data = null;
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    if (!res.ok) {
      const d = data && data.detail;
      const err = new Error(typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => x.msg).join('; ') : `The request failed (${res.status}).`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  const show = (html) => { main().innerHTML = html; };
  const loading = (what) => show(`<p class="muted">Loading ${F.esc(what)}…</p>`);
  function failure(err, retry) {
    show(`<div class="notice bad"><strong>That did not work.</strong> ${F.esc(err.message || err)}<br><span class="small">Nothing was changed. </span><button class="link" id="retry">Try again</button></div>
          <p><a href="#/">Back to the start</a></p>`);
    const b = $('retry');
    if (b) b.onclick = retry;
  }

  // ---------------------------------------------------------------- the bar and footer on every screen
  function renderNav() {
    const b = state.borrower, v = state.view;
    const items = [
      ['Portfolio', b ? `#/portfolio/${b}` : '#/', v === 'home' || v === 'portfolio'],
      ['Loan', state.loan ? `#/loan/${state.loan}` : null, v === 'loan'],
      ['Events', b ? `#/events/${b}` : null, v === 'events'],
      ['Upload a letter', '/upload', false],
    ];
    $('nav').innerHTML = items.map(([name, href, on]) => href
      ? `<a href="${F.esc(href)}" class="${on ? 'on' : ''}"${on ? ' aria-current="page"' : ''}>${name}</a>`
      : `<a class="off" aria-disabled="true">${name}</a>`).join('');
  }

  function renderPicker() {
    const sel = $('borrower-select');
    sel.innerHTML = '<option value="">Pick a demo borrower…</option>' + state.demo.map((d) =>
      `<option value="${F.esc(d.borrower_id)}">${F.esc(d.borrower_id)} · ${F.esc(d.demo_case_id)} · ${F.esc(DEMO[d.demo_case_id] || '')}</option>`).join('');
    if (state.borrower && state.demo.some((d) => d.borrower_id === state.borrower)) sel.value = state.borrower;
  }

  function renderFoot() {
    const h = state.health;
    const mode = h ? `<span class="mode ${h.mode === 'live' ? 'live' : ''}">${h.mode === 'live' ? 'Live AI' : 'Demo mode'}</span>: ${F.esc(h.mode_note.replace(/^(Demo|Live) mode: /, ''))} Rates and balances are as of ${F.esc(F.date(h.as_of))}.` : '';
    $('foot').innerHTML = `Educational project, not financial advice. All data is made up. Names, addresses and numbers are hidden before any AI reads anything. ${mode}`;
  }

  function setBorrower(id) {
    state.borrower = id;
    try { localStorage.setItem('lp.borrower', id); } catch (e) { /* ignore */ }
  }

  // ---------------------------------------------------------------- screen 1: the home page and the portfolio
  function home() {
    if (state.borrower) { location.hash = `#/portfolio/${state.borrower}`; return; }
    show(`<h1>Pick a borrower</h1><p class="muted">Each card is one of the eight demo cases. Or type any borrower id (B0001 to B1000) in the bar above.</p>
      <div class="cards">${state.demo.map((d) => `<button class="pick" data-b="${F.esc(d.borrower_id)}"><span class="dc">${F.esc(d.demo_case_id)}</span>
        <div class="story">${F.esc(DEMO[d.demo_case_id] || '')}</div><div class="muted small">${F.esc(d.borrower_id)} · ${F.esc(F.words(d.employment_type))} · ${d.open_loans} open ${d.open_loans === 1 ? 'loan' : 'loans'}</div></button>`).join('')}</div>`);
    main().querySelectorAll('.pick').forEach((b) => { b.onclick = () => { location.hash = `#/portfolio/${b.dataset.b}`; }; });
  }

  async function portfolio(id) {
    setBorrower(id);
    loading(`borrower ${id}`);
    const d = await api(`/api/borrowers/${encodeURIComponent(id)}`);
    const b = d.borrower, a = b.affordability, demo = state.demo.find((x) => x.borrower_id === id);
    const tone = a.status === 'ok' ? 'ok' : a.status === 'stretched' ? 'warn' : 'bad';
    const warnings = [];
    if (a.status !== 'ok') warnings.push(`Your EMIs are ${F.pct(a.emi_share_pct)} of your income, which the engine marks as <strong>${F.esc(a.status)}</strong>.`);
    d.loans.forEach((l) => {
      const s = l.rate_story;
      if (s.rate_type === 'floating' && Number(s.next_change_pct) !== 0) {
        warnings.push(`<strong>${F.esc(l.loan_id)}</strong>: the rate resets on ${F.esc(F.date(s.next_reset))} and will change from ${F.pct(s.rate_pct)} to ${F.pct(s.next_rate_pct)} (the benchmark held at today's value).`);
      }
    });
    show(`<h1>Borrower ${F.esc(id)}</h1>
      <p>${demo ? `<span class="chip">${F.esc(demo.demo_case_id)}</span> ${F.esc(DEMO[demo.demo_case_id] || '')} · ` : ''}<span class="chip">${F.esc(F.words(b.employment_type))}</span><span class="chip">Credit score ${F.esc(b.credit_score)}</span></p>
      <div class="grid">
        <div class="card"><div class="k">Monthly income</div><div class="v">${F.inr(b.monthly_net_income)}</div><div class="n">after tax</div></div>
        <div class="card"><div class="k">EMI burden</div><div class="v">${F.pct(a.emi_share_pct)}</div><div class="n">of income · EMIs ${F.inr(a.total_emi)} a month</div></div>
        <div class="card"><div class="k">Spare money</div><div class="v">${F.inr(a.spare_money)}</div><div class="n">a month, after EMIs and expenses</div></div>
        <div class="card"><div class="k">Savings</div><div class="v">${F.inr(b.liquid_savings)}</div><div class="n">ready to use</div></div>
        <div class="card"><div class="k">Affordability</div><div class="v"><span class="badge ${tone}">${F.esc(F.words(a.status))}</span></div><div class="n">the engine's own check</div></div>
      </div>
      ${warnings.map((w) => `<div class="notice warn">⚠ ${w}</div>`).join('')}
      <div class="panel"><h2>Loans</h2>${d.loans.length ? `<div class="table-wrap"><table><thead><tr><th>Loan</th><th>Type</th><th class="num">Rate now</th><th class="num">EMI</th><th class="num">Balance</th><th class="num">Months left</th><th></th></tr></thead><tbody>
        ${d.loans.map((l) => `<tr><td><a href="#/loan/${F.esc(l.loan_id)}">${F.esc(l.loan_id)}</a></td><td>${F.esc(F.words(l.loan_type))}, ${F.esc(l.rate_type)}</td>
          <td class="num">${F.pct(l.status.rate_now_pct)}</td><td class="num">${F.inr(l.status.emi)}</td><td class="num">${F.inr(l.status.balance)}</td>
          <td class="num" title="As rates stand today, with the EMI unchanged">${F.esc(l.status.months_left_projected)}</td><td><a href="#/loan/${F.esc(l.loan_id)}">Open →</a></td></tr>`).join('')}
        </tbody></table></div>` : '<p class="muted">This borrower has no open loans.</p>'}</div>
      <p><a href="#/events/${F.esc(id)}">Simulate an event for this borrower →</a></p>`);
  }

  // ---------------------------------------------------------------- screen 2: loan detail
  function rateStory(s) {
    if (s.rate_type === 'fixed') return `<div class="card"><div class="k">Rate now</div><div class="v">${F.pct(s.rate_pct)}</div><div class="n">fixed for the whole loan: it never resets</div></div>`;
    const bench = s.benchmark_type === 'repo' ? 'repo rate' : s.benchmark_type === 'mclr' ? "the lender's MCLR" : "the lender's reference rate";
    const moved = Number(s.benchmark_now) !== Number(s.benchmark_at_last_reset);
    return `<div class="card"><div class="k">Rate now</div><div class="v">${F.pct(s.rate_pct)}</div>
      <div class="n">${F.esc(bench)} ${F.pct(s.benchmark_at_last_reset)} + spread ${F.pct(s.spread_pct)}, set on ${F.esc(F.date(s.last_reset))}</div></div>
      <div class="card"><div class="k">Next reset</div><div class="v">${F.esc(F.date(s.next_reset))}</div>
      <div class="n">${moved ? `${F.esc(bench)} is now ${F.pct(s.benchmark_now)}, so the rate becomes ${F.pct(s.next_rate_pct)}` : `the rate stays ${F.pct(s.next_rate_pct)} while the benchmark holds`}</div></div>`;
  }

  async function loanView(id) {
    state.loan = id;
    loading(`loan ${id}`);
    const [d, ch] = await Promise.all([api(`/api/loans/${encodeURIComponent(id)}`), api(`/api/loans/${encodeURIComponent(id)}/charts`)]);
    const l = d.loan, s = l.status, owner = l.borrower_id;
    if (state.borrower !== owner) setBorrower(owner);
    renderNav(); renderPicker();
    const base = d.baseline;
    show(`<p><a href="#/portfolio/${F.esc(owner)}">← Borrower ${F.esc(owner)}</a></p>
      <h1>${F.esc(l.loan_id)} · ${F.esc(F.words(l.loan_type))} loan</h1>
      <p><span class="chip">${F.esc(F.words(l.rate_type))} rate</span><span class="chip">${F.esc(F.words(l.lender_type))}</span><span class="chip">Lender ${F.esc(l.lender_id)}</span>
        <span class="chip">Sanctioned ${F.esc(F.date(l.sanction_date))} for ${F.inr(l.sanctioned_amount)}</span></p>
      <div class="grid">${rateStory(d.rate_story)}
        <div class="card"><div class="k">EMI</div><div class="v">${F.inr(s.emi)}</div><div class="n">a month</div></div>
        <div class="card"><div class="k">Balance owed</div><div class="v">${F.inr(s.balance)}</div><div class="n">${F.esc(s.emis_paid)} EMIs paid</div></div>
        <div class="card"><div class="k">Months left</div><div class="v">${F.esc(s.months_left_projected)}</div><div class="n">as rates stand today, with the EMI unchanged</div></div>
        <div class="card"><div class="k">Interest paid so far</div><div class="v">${F.inr(s.interest_paid_so_far)}</div><div class="n">over the whole loan: ${F.inr(ch.total_interest)}</div></div>
      </div>
      ${base ? `<div class="notice ok"><strong>Your approved plan:</strong> ${F.esc(base.plan.chosen)} <span class="muted small">(saved ${F.esc(F.date(base.saved_at))}, decision ${F.esc(base.decision_id)})</span></div>` : ''}
      <div class="charts">
        <div><h2>Balance over time</h2><div class="slot" id="chart-balance"></div></div>
        <div><h2>Interest against principal</h2><div class="slot" id="chart-split"></div></div>
        <div><h2>EMI against tenure</h2><div class="slot" id="chart-tenure"></div></div>
      </div>
      <p class="muted small">${F.esc(ch.assumption)} Rule category: ${F.esc(l.rule_category)}.</p>
      <p><a href="#/events/${F.esc(owner)}">Simulate an event for this borrower →</a></p>`);
    state.charts = { ch, startLabel: F.date(l.sanction_date) };
    drawCharts();
  }

  /* The charts are drawn at the real width of their box, so text is its true size on a laptop and on a phone. */
  function drawCharts() {
    const data = state.charts, slot = $('chart-balance');
    if (!data || !slot) return;
    C.size(slot.clientWidth);
    $('chart-balance').innerHTML = C.balance(data.ch.balance, data.ch.emis_paid, data.startLabel);
    $('chart-split').innerHTML = C.interestPrincipal(data.ch.interest_principal, data.ch.emis_paid);
    $('chart-tenure').innerHTML = C.emiTenure(data.ch.emi_vs_tenure);
  }
  let resizing = null;
  window.addEventListener('resize', () => { clearTimeout(resizing); resizing = setTimeout(() => { if (state.view === 'loan') drawCharts(); }, 150); });

  // ---------------------------------------------------------------- screen 3: the event simulator
  async function events(id) {
    setBorrower(id);
    loading('the event simulator');
    const token = state.token;
    const [d, moves] = await Promise.all([api(`/api/borrowers/${encodeURIComponent(id)}`), api('/api/benchmark-changes?limit=20')]);
    const loans = d.loans;
    const options = (pick) => loans.map((l) => `<option value="${F.esc(l.loan_id)}"${l.loan_id === pick ? ' selected' : ''}>${F.esc(l.loan_id)} · ${F.esc(F.words(l.loan_type))} · ${F.pct(l.status.rate_now_pct)}</option>`).join('');
    const noLoans = !loans.length;
    show(`<p><a href="#/portfolio/${F.esc(id)}">← Borrower ${F.esc(id)}</a></p>
      <h1>Event simulator</h1>
      <p class="muted">Each button starts a case: the agents work on it and stop at your approval. Nothing is decided without you, and nothing here can move money or switch a loan.</p>
      ${noLoans ? '<div class="notice warn">This borrower has no open loans, so there is nothing to simulate.</div>' : ''}
      <div class="sim">
        <div class="panel wide"><h2>A rate change the engine found</h2>
          <label class="small muted">For which loan? <select id="rate-loan">${options(state.loan)}</select></label>
          <div id="moves" class="table-wrap"></div><div class="err" id="err-rate"></div></div>
        <div class="panel"><h2>Income changed</h2><p class="muted small">Tell me the new monthly income.</p>
          <div class="row"><label>New monthly income (₹)<input id="income" inputmode="decimal" placeholder="e.g. 120000"></label><button class="go" id="go-income"${noLoans ? ' disabled' : ''}>Start</button></div><div class="err" id="err-income"></div></div>
        <div class="panel"><h2>A bonus: prepay or invest?</h2><p class="muted small">The expected return is yours to give. It is never assumed, not even zero.</p>
          <div class="row"><label>Loan<select id="bonus-loan">${options(state.loan)}</select></label><label>Bonus amount (₹)<input id="bonus" inputmode="decimal" placeholder="e.g. 200000"></label>
            <label>Expected return (% a year)<input id="ret" inputmode="decimal" placeholder="e.g. 8"></label>
            <label>Return is<select id="basis"><option>before tax</option><option>after tax</option></select></label><button class="go" id="go-bonus"${noLoans ? ' disabled' : ''}>Start</button></div><div class="err" id="err-bonus"></div></div>
        <div class="panel"><h2>Should I switch lenders?</h2><p class="muted small">The engine checks every current offer for the loan and answers Switch, Stay, Negotiate or Wait.</p>
          <div class="row"><label>Loan<select id="offer-loan">${options(state.loan)}</select></label><button class="go" id="go-offer"${noLoans ? ' disabled' : ''}>Check offers for this loan</button></div><div class="err" id="err-offer"></div></div>
        <div class="panel"><h2>Which loan should I pay down first?</h2><p class="muted small">${loans.length > 1 ? 'Give the amount you could put towards your loans.' : 'This needs at least two loans to compare.'}</p>
          <div class="row"><label>Amount (₹)<input id="order" inputmode="decimal" placeholder="e.g. 300000"></label><button class="go" id="go-order"${loans.length > 1 ? '' : ' disabled'}>Start</button></div><div class="err" id="err-order"></div></div>
        <div class="panel"><h2>Upload a sanction letter</h2><p class="muted small">Read a PDF letter, check each detail, and confirm it.</p><p><a href="/upload">Open the upload screen →</a></p></div>
      </div>
      <div class="panel" id="cases-panel" style="margin-top:1.1rem"><h2>Cases you started</h2><div id="cases"></div>
        <p class="muted small">The full agent trace, the comparison and the approval buttons are the next screens. A case waits for your decision.</p></div>`);

    const loanOf = (sel) => $(sel).value;
    function drawMoves() {
      const loan = loans.find((l) => l.loan_id === loanOf('rate-loan'));
      const box = $('moves');
      if (!loan) { box.innerHTML = '<p class="muted">No loan to look at.</p>'; return; }
      const story = loan.rate_story;
      if (story.rate_type === 'fixed') { box.innerHTML = '<p class="muted">This loan has a fixed rate, so benchmark changes do not affect it.</p>'; return; }
      const mine = moves.changes.filter((c) => c.benchmark_type === story.benchmark_type && (c.lender_id == null || c.lender_id === loan.lender_id));
      box.innerHTML = mine.length ? `<table><thead><tr><th>Date</th><th>Benchmark</th><th class="num">Change</th><th class="num">Loans reached</th><th></th></tr></thead><tbody>
        ${mine.map((c) => `<tr><td>${F.esc(F.date(c.effective_date))}</td><td>${F.esc(c.benchmark_type === 'repo' ? 'Repo rate' : F.words(c.benchmark_type))}</td>
          <td class="num">${F.pct(c.old_pct)} → ${F.pct(c.new_pct)}</td><td class="num">${F.plain(c.loans_affected)}</td>
          <td><button class="go" data-date="${F.esc(c.effective_date)}">Analyse this change</button></td></tr>`).join('')}</tbody></table>`
        : '<p class="muted">The engine found no change to this loan\'s benchmark since the start of the year.</p>';
      box.querySelectorAll('button[data-date]').forEach((b) => {
        b.onclick = () => startCase('rate', `Rate change of ${F.date(b.dataset.date)} on ${loan.loan_id}`, { event_type: 'rate_change', borrower_id: id, loan_id: loan.loan_id, detail: { effective_date: b.dataset.date } });
      });
    }

    async function startCase(which, label, body, before) {
      const err = $('err-' + which);
      err.textContent = '';
      try {
        if (before) await before();
        const r = await api('/api/events', body);
        state.cases.unshift({ id: r.case_id, borrower: id, label, state: r.state, note: '' });
        drawCases();
        poll(r.case_id);
      } catch (e) { err.textContent = e.message; }
    }

    function drawCases() {
      const mine = state.cases.filter((c) => c.borrower === id);
      $('cases').innerHTML = mine.length ? `<div class="table-wrap"><table><thead><tr><th>Case</th><th>What</th><th>State</th><th>Where it stands</th></tr></thead><tbody>${mine.map((c) =>
        `<tr><td>${F.esc(c.id)}</td><td>${F.esc(c.label)}</td><td><span class="badge ${STATE_CLASS[c.state] || ''}">${F.esc(STATE_TEXT[c.state] || c.state)}</span></td><td style="white-space:normal">${F.esc(c.note)}</td></tr>`).join('')}</tbody></table></div>`
        : '<p class="muted">None yet. Press a button above.</p>';
    }

    async function poll(caseId) {
      for (let i = 0; i < 400 && state.token === token; i++) {
        let c;
        try { c = await api(`/api/cases/${caseId}`); } catch (e) { return; }
        const row = state.cases.find((x) => x.id === caseId);
        if (row) {
          row.state = c.case.state;
          const last = c.case.history[c.case.history.length - 1];
          row.note = c.case.state === 'waiting_for_approval' ? `Recommended: ${c.case.proposal.recommended}` : c.case.state === 'handed_over' ? last.note : c.case.state === 'failed' ? last.note : '';
          if (state.token === token && $('cases')) drawCases();
        }
        if (!c.running && !['new', 'analysing'].includes(c.case.state)) return;
        await new Promise((r) => setTimeout(r, 700));
      }
    }

    $('rate-loan').onchange = drawMoves;
    drawMoves(); drawCases();
    state.cases.filter((c) => c.borrower === id && ['new', 'analysing'].includes(c.state)).forEach((c) => poll(c.id));

    $('go-income').onclick = () => startCase('income', 'Income changed', { event_type: 'income_change', borrower_id: id, detail: { new_monthly_income: $('income').value.trim() } });
    $('go-bonus').onclick = () => {
      const amount = $('bonus').value.trim(), ret = $('ret').value.trim(), loan = loanOf('bonus-loan');
      if (!ret) { $('err-bonus').textContent = 'Please give the return you expect. It is never assumed.'; return; }
      startCase('bonus', `A bonus of ${F.inr(amount)} on ${loan}`, { event_type: 'bonus', borrower_id: id, loan_id: loan, detail: { amount } },
        () => api('/api/facts/investment-return', { borrower_id: id, annual_return_pct: ret, return_basis: $('basis').value }));
    };
    $('go-offer').onclick = () => { const loan = loanOf('offer-loan'); startCase('offer', `Switch or stay for ${loan}`, { event_type: 'new_offer', borrower_id: id, loan_id: loan, detail: {} }); };
    $('go-order').onclick = () => { const amount = $('order').value.trim(); startCase('order', `Which loan first, with ${F.inr(amount)}`, { event_type: 'borrower_question', borrower_id: id, detail: { topic: 'loan_order', amount } }); };
  }

  // ---------------------------------------------------------------- routing
  const routes = {
    home: () => home(),
    portfolio: (id) => portfolio(id),
    loan: (id) => loanView(id),
    events: (id) => events(id),
  };

  async function route() {
    state.token += 1;
    const [view, rawId] = location.hash.replace(/^#\/?/, '').split('/');
    const id = rawId ? decodeURIComponent(rawId) : null;
    state.view = routes[view] ? view : 'home';
    if (state.view !== 'home' && !id) state.view = 'home';
    if (state.view === 'portfolio' || state.view === 'events') { state.borrower = id; }
    renderNav();
    const go = () => routes[state.view](id);
    try { await go(); } catch (err) {
      if (err.status === 404 && (state.view === 'portfolio' || state.view === 'events')) {  // an unknown borrower: forget it, so "back to the start" does not loop
        state.borrower = null;
        try { localStorage.removeItem('lp.borrower'); } catch (e) { /* ignore */ }
      }
      failure(err, route);
    }
    renderNav(); renderPicker();
  }

  async function boot() {
    $('picker').addEventListener('submit', (e) => {
      e.preventDefault();
      const typed = $('borrower-id').value.trim().toUpperCase();
      const id = typed || $('borrower-select').value;
      if (!id) return;
      if (!/^B\d{4}$/.test(id)) { failure(new Error('A borrower id looks like B0005.'), route); return; }
      $('borrower-id').value = '';
      location.hash = `#/portfolio/${id}`;
    });
    $('borrower-select').addEventListener('change', (e) => { if (e.target.value) location.hash = `#/portfolio/${e.target.value}`; });
    try {
      const [demo, health] = await Promise.all([api('/api/borrowers?demo_only=true'), api('/api/health')]);
      state.demo = demo.borrowers; state.health = health;
    } catch (err) { /* the screens show their own errors */ }
    renderPicker(); renderFoot();
    window.addEventListener('hashchange', route);
    route();
  }
  boot();
})();
