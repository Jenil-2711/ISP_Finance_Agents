/* LoanPilot: one page, plain JavaScript, no build step. Screens 1 to 3 (portfolio, loan detail, event simulator) and the bar and footer every screen shares.
   Nothing is calculated here: every figure is the engine's own text, shown through Fmt (₹, Indian grouping, dates). Text from the server is always escaped. */
(function () {
  'use strict';
  const F = window.Fmt, C = window.Charts, Shell = window.Shell, CaseLogic = window.CaseLogic;
  const $ = (id) => document.getElementById(id);
  const main = () => $('main');

  const DEMO = Shell.DEMO;
  const STATE_TEXT = CaseLogic.STATE_TEXT, STATE_CLASS = CaseLogic.STATE_TONE;

  const state = { view: 'home', token: 0, resizers: [] };  /* the borrower, the loan and the demo list belong to the shared shell: Shell.state */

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

  /* every case of a borrower, each leading to its trace; a case waiting for you leads to its approval page */
  function casesTable(list) {
    if (!list.length) return '<p class="muted">No cases yet.</p>';
    return `<div class="table-wrap"><table><thead><tr><th>Case</th><th>What</th><th>State</th><th></th></tr></thead><tbody>${list.map((c) => `<tr><td>${F.esc(c.case_id)}</td>
      <td>${F.esc(F.words(c.event_type))}${c.loan_id ? ' · ' + F.esc(c.loan_id) : ''}</td><td><span class="badge ${STATE_CLASS[c.state] || ''}">${F.esc(STATE_TEXT[c.state] || c.state)}</span></td>
      <td>${c.state === 'waiting_for_approval' ? `<a href="#/approval/${F.esc(c.case_id)}">Decide →</a> · ` : ''}<a href="#/trace/${F.esc(c.case_id)}">Open →</a></td></tr>`).join('')}</tbody></table></div>`;
  }

  // ---------------------------------------------------------------- screen 1: the home page and the portfolio
  function home() {
    if (Shell.state.borrower) { location.hash = `#/portfolio/${Shell.state.borrower}`; return; }
    show(`<h1>Pick a borrower</h1><p class="muted">Each card is one of the eight demo cases. Or type any borrower id (B0001 to B1000) in the bar above.</p>
      <div class="cards">${Shell.state.demo.map((d) => `<button class="pick" data-b="${F.esc(d.borrower_id)}"><span class="dc">${F.esc(d.demo_case_id)}</span>
        <div class="story">${F.esc(DEMO[d.demo_case_id] || '')}</div><div class="muted small">${F.esc(d.borrower_id)} · ${F.esc(F.words(d.employment_type))} · ${d.open_loans} open ${d.open_loans === 1 ? 'loan' : 'loans'}</div></button>`).join('')}</div>`);
    main().querySelectorAll('.pick').forEach((b) => { b.onclick = () => { location.hash = `#/portfolio/${b.dataset.b}`; }; });
  }

  async function portfolio(id) {
    Shell.setBorrower(id);
    loading(`borrower ${id}`);
    const [d, banners] = await Promise.all([api(`/api/borrowers/${encodeURIComponent(id)}`), newsBanners(`borrower_id=${encodeURIComponent(id)}`)]);
    const b = d.borrower, a = b.affordability, demo = Shell.state.demo.find((x) => x.borrower_id === id);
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
      ${banners}
      ${warnings.map((w) => `<div class="notice warn">⚠ ${w}</div>`).join('')}
      <div class="panel"><h2>Loans</h2>${d.loans.length ? `<div class="table-wrap"><table><thead><tr><th>Loan</th><th>Type</th><th class="num">Rate now</th><th class="num">EMI</th><th class="num">Balance</th><th class="num">Months left</th><th></th></tr></thead><tbody>
        ${d.loans.map((l) => `<tr><td><a href="#/loan/${F.esc(l.loan_id)}">${F.esc(l.loan_id)}</a></td><td>${F.esc(F.words(l.loan_type))}, ${F.esc(l.rate_type)}</td>
          <td class="num">${F.pct(l.status.rate_now_pct)}</td><td class="num">${F.inr(l.status.emi)}</td><td class="num">${F.inr(l.status.balance)}</td>
          <td class="num" title="As rates stand today, with the EMI unchanged">${F.esc(l.status.months_left_projected)}</td><td><a href="#/loan/${F.esc(l.loan_id)}">Open →</a></td></tr>`).join('')}
        </tbody></table></div>` : '<p class="muted">This borrower has no open loans.</p>'}</div>
      <div class="panel"><h2>Cases</h2>${casesTable(d.cases)}</div>
      <p><a href="#/events/${F.esc(id)}">Simulate an event for this borrower →</a></p>`);
    wireDismiss();
  }

  // ---------------------------------------------------------------- news banners (the news search engine, on screens 1 and 2)
  /* One banner per notice. Every figure is the engine's own (from the notice's `figures`); the article's sentence is shown only on request,
     marked as the source's own words, with its link. The banner never shows a number taken from the article. */
  async function newsBanners(query) {
    try {
      const r = await fetch(`/api/news/notices?${query}`);
      if (!r.ok) return '';
      return ((await r.json()).notices || []).map(newsBanner).join('');
    } catch (e) { return ''; }
  }

  function newsBanner(n) {
    const f = n.figures || {}, s = n.news || {};
    const chips = [s.recorded ? '<span class="chip warn">Recorded news</span>' : '', s.confidence === 'low' ? '<span class="chip warn">Low confidence: a published "starting from" rate</span>' : '',
      s.tier === 2 ? '<span class="chip">Newspaper only (lower priority)</span>' : '<span class="chip">Official source</span>'].join('');
    const engine = f.kind === 'rate'
      ? `The engine says: your rate is ${F.pct(f.rate_now_pct)} now; at its next reset on ${F.esc(F.date(f.next_reset))} it becomes ${F.pct(f.next_rate_with_news_pct)} with this change (${F.pct(f.next_rate_without_news_pct)} without it).`
      : `The engine says: offer ${F.esc(f.offer_id)} at ${F.pct(f.offer_rate_pct)} would now save ${F.inr(f.net_saving)} after switching costs of ${F.inr(f.switching_cost)} (your rate is ${F.pct(f.current_rate_pct)}).`;
    return `<div class="notice warn news-banner" data-notice="${F.esc(n.notice_id)}">
      <strong>📰 ${F.esc(n.message)}</strong> ${chips}<br>
      <span>${F.esc(n.loan_id)}: ${F.esc(s.title)} <span class="muted">(${F.esc(s.source_name)})</span></span><br>
      <span>${engine}</span>
      ${s.conflict ? `<br><span class="muted small">Sources disagree: ${F.esc(s.conflict)}</span>` : ''}
      <details class="small"><summary>Show the source's own sentence</summary><blockquote>${F.esc(s.quote)}</blockquote>
        <a href="${F.esc(/^https?:\/\//.test(s.url || '') ? s.url : '#')}" target="_blank" rel="noopener noreferrer">Open the source</a></details>
      <a href="#/trace/${F.esc(n.case_id)}">Open the case and decide →</a>
      <button type="button" class="linkish" data-dismiss="${F.esc(n.notice_id)}">Dismiss</button></div>`;
  }

  function wireDismiss() {
    document.querySelectorAll('[data-dismiss]').forEach((b) => b.addEventListener('click', async () => {
      const id = b.getAttribute('data-dismiss');
      try { await fetch(`/api/news/notices/${encodeURIComponent(id)}/dismiss`, { method: 'POST' }); } catch (e) { return; }
      const box = document.querySelector(`[data-notice="${CSS.escape(id)}"]`);
      if (box) box.remove();
    }));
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
    Shell.setLoan(id);
    loading(`loan ${id}`);
    const [d, ch, banners] = await Promise.all([api(`/api/loans/${encodeURIComponent(id)}`), api(`/api/loans/${encodeURIComponent(id)}/charts`), newsBanners(`loan_id=${encodeURIComponent(id)}`)]);
    const l = d.loan, s = l.status, owner = l.borrower_id;
    if (Shell.state.borrower !== owner) Shell.setBorrower(owner);
    Shell.update({ active: 'loan', borrower: owner, loan: id });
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
      ${banners}
      ${base ? `<div class="notice ok"><strong>Your approved plan:</strong> ${F.esc(base.plan.chosen)} <span class="muted small">(saved ${F.esc(F.date(base.saved_at))}, decision ${F.esc(base.decision_id)})</span></div>` : ''}
      <div class="charts">
        <div><h2>Balance over time</h2><div class="slot" id="chart-balance"></div></div>
        <div><h2>Interest against principal</h2><div class="slot" id="chart-split"></div></div>
        <div><h2>EMI against tenure</h2><div class="slot" id="chart-tenure"></div></div>
      </div>
      <p class="muted small">${F.esc(ch.assumption)} Rule category: ${F.esc(l.rule_category)}. <a href="#/rules/${F.esc(id)}">See the rules for this loan →</a></p>
      <p><a href="#/events/${F.esc(owner)}">Simulate an event for this borrower →</a></p>`);
    wireDismiss();
    state.charts = { ch, startLabel: F.date(l.sanction_date) };
    drawCharts();
    onResize(drawCharts);
  }

  // ---------------------------------------------------------------- screen 12: the disclaimer and privacy note (the short form is in every footer)
  async function about() {
    loading('the disclaimer and privacy note');
    const h = await api('/api/health');
    const live = h.mode === 'live';
    show(`<h1>Disclaimer and privacy</h1>
      <div class="notice warn"><strong>Educational project, not financial advice.</strong> LoanPilot is not a bank, a lender or a broker. Every answer is an estimate: confirm every number with your bank before you act.</div>
      <div class="panel"><h2>What LoanPilot does, and does not do</h2><ul>
        <li>It suggests. Only you decide: nothing happens without your approval, and your decision is only recorded.</li>
        <li>It cannot move money, apply for a loan or switch a loan. No part of it can.</li>
        <li>When it is unsure or something fails, it stops and hands over to you. It never guesses a value only you can give.</li></ul></div>
      <div class="panel"><h2>Where the numbers come from</h2><ul>
        <li>Every figure comes from the tested calculation engine, never from the AI. Each figure in an explanation is checked against the engine, and the text is rejected if one does not match.</li>
        <li>Floating rates are assumed to stay at today's benchmark for the rest of the loan. A switch answer is an estimate, not an offer.</li>
        <li>RBI rules R1 to R7 were checked against RBI sources. R8 (GST at 18%) rests on secondary sources only.</li></ul></div>
      <div class="panel"><h2>The data</h2><p>Every borrower, loan, lender and offer here is made up (dataset ${F.esc(h.dataset_version)}). Rates and balances are as of ${F.esc(F.date(h.as_of))}.</p></div>
      <div class="panel"><h2>Privacy</h2><ul>
        <li>Before any text reaches the AI or a log, code hides personal data: names and addresses, PAN, Aadhaar, mobile and landline numbers, email and UPI IDs, account numbers, IFSC codes, GSTINs and PIN codes. The AI sees placeholders such as [PAN-1].</li>
        <li>The table that links a placeholder to the real value stays in the code. It is never shown, logged or sent to the AI.</li>
        <li>${live ? 'This app is in live mode: the masked text is sent to the Claude API (Anthropic).' : 'This app is in demo mode: no AI is called, and nothing is sent anywhere.'}</li>
        <li>Cases, decisions and the run log are saved on the computer that runs LoanPilot. A letter you upload is read in a temporary folder on that computer.</li></ul></div>`);
  }

  // ---------------------------------------------------------------- screen 10: the rules panel
  async function rulesView(id) {
    Shell.setLoan(id);
    loading(`the rules for ${id}`);
    const [r, d] = await Promise.all([api(`/api/rules/${encodeURIComponent(id)}`), api(`/api/loans/${encodeURIComponent(id)}`)]);
    const l = d.loan, a = r.allowed, c = r.contract, owner = l.borrower_id;
    if (Shell.state.borrower !== owner) Shell.setBorrower(owner);
    Shell.update({ active: 'rules', borrower: owner, loan: id });
    const lock = (months) => (String(months) === '0' ? 'none' : `${months} months`);
    const status = (st) => `<span class="chip ${st === 'verified' ? 'ok' : 'warn'}">${F.esc(st)}</span>`;
    const breaches = r.breaches;
    const flag = breaches.length
      ? `<div class="notice bad"><strong>${breaches.length === 1 ? 'One term in the contract is' : `${F.plain(breaches.length)} terms in the contract are`} not allowed by the rules.</strong> These are flags for you, not legal findings. The plans use what the rules allow, not what the contract says.</div>`
      : '<div class="notice ok"><strong>Nothing in the contract goes against the rules.</strong> The charges and lock-in it states are ones the rules allow for this loan.</div>';
    show(`<p><a href="#/loan/${F.esc(id)}">← Loan ${F.esc(id)}</a></p>
      <h1>Rules for ${F.esc(id)} · ${F.esc(F.words(l.loan_type))} loan</h1>
      <p><span class="chip">${F.esc(F.words(l.rate_type))} rate</span><span class="chip">${r.nbfc_layer ? `NBFC · ${F.esc(r.nbfc_layer)}` : F.esc(F.words(r.lender_type))}</span><span class="chip">Lender ${F.esc(r.lender_id)}</span>
        <span class="chip">Sanctioned ${F.esc(F.date(l.sanction_date))} for ${F.inr(l.sanctioned_amount)}</span></p>
      <p class="muted">Which RBI rule applies to this loan, what it allows, and how sure we are about the rule. Category: ${F.esc(r.category)}.</p>
      ${flag}
      <div class="rulegrid">
        <div class="panel"><h2>What the rules allow</h2>
          <div class="rrow"><span>Part-prepayment charge</span><strong>${F.pct(a.part_prepayment_pct)}</strong></div>
          <div class="rrow"><span>Foreclosure charge</span><strong>${F.pct(a.foreclosure_pct)}</strong></div>
          <div class="rrow"><span>Lock-in</span><strong>${a.lock_in_end ? `until ${F.esc(F.date(a.lock_in_end))}` : 'none'}</strong></div>
          <p class="muted small">${F.esc(a.reason)}</p></div>
        <div class="panel"><h2>What the contract says</h2>
          <div class="rrow"><span>Part-prepayment charge</span><strong>${F.pct(c.part_prepayment_charge_pct)}</strong></div>
          <div class="rrow"><span>Foreclosure charge</span><strong>${F.pct(c.foreclosure_charge_pct)}</strong></div>
          <div class="rrow"><span>Lock-in</span><strong>${F.esc(lock(c.lock_in_months))}</strong></div>
          <p class="muted small">From the loan's own papers.</p></div>
      </div>
      <div class="panel"><h2>The rule that decided this</h2>
        ${a.rules.map((x) => `<div class="rulecard"><div><span class="chip">${F.esc(x.rule_id)}</span> ${status(x.status)}</div><p>${F.esc(x.text)}</p></div>`).join('')}</div>
      ${breaches.length ? `<div class="panel"><h2>Contract terms the rules do not allow</h2>
        ${breaches.map((b) => `<div class="rulecard breach"><div><strong>${F.esc(b.term)}</strong></div><div class="muted small">Rule ${F.esc(b.rule_id)} ${status(b.status)}</div><p>${F.esc(b.detail)}</p></div>`).join('')}</div>` : ''}
      <div class="panel"><h2>All the rules, and how sure we are</h2>
        ${r.rules.map((x) => `<div class="rulecard${x.used_for_this_loan ? ' used' : ''}"><div><span class="chip">${F.esc(x.rule_id)}</span> ${status(x.status)} ${x.used_for_this_loan ? '<span class="chip">used for this loan</span>' : ''}</div><p>${F.esc(x.text)}</p></div>`).join('')}
        <p class="muted small">"Verified" means checked against the official RBI text. "Secondary sources only" means the rule comes from lenders' and tax sites, and an official notification is still to be checked.</p></div>
      <p><a href="#/events/${F.esc(owner)}">Simulate an event for this borrower →</a></p>`);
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
  /* pages that draw charts ask to be redrawn when the window changes size; the list is cleared whenever the page changes */
  const onResize = (fn) => { state.resizers.push(fn); };
  let resizing = null;
  window.addEventListener('resize', () => { clearTimeout(resizing); resizing = setTimeout(() => { state.resizers.forEach((f) => f()); }, 150); });

  // ---------------------------------------------------------------- screen 3: the event simulator
  async function events(id) {
    Shell.setBorrower(id);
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
          <label class="small muted">For which loan? <select id="rate-loan">${options(Shell.state.loan)}</select></label>
          <div id="moves" class="table-wrap"></div><div class="err" id="err-rate"></div></div>
        <div class="panel"><h2>Income changed</h2><p class="muted small">Tell me the new monthly income.</p>
          <div class="row"><label>New monthly income (₹)<input id="income" inputmode="decimal" placeholder="e.g. 120000"></label><button class="go" id="go-income"${noLoans ? ' disabled' : ''}>Start</button></div><div class="err" id="err-income"></div></div>
        <div class="panel"><h2>A bonus: prepay or invest?</h2><p class="muted small">The expected return is yours to give. It is never assumed, not even zero.</p>
          <div class="row"><label>Loan<select id="bonus-loan">${options(Shell.state.loan)}</select></label><label>Bonus amount (₹)<input id="bonus" inputmode="decimal" placeholder="e.g. 200000"></label>
            <label>Expected return (% a year)<input id="ret" inputmode="decimal" placeholder="e.g. 8"></label>
            <label>Return is<select id="basis"><option>before tax</option><option>after tax</option></select></label><button class="go" id="go-bonus"${noLoans ? ' disabled' : ''}>Start</button></div><div class="err" id="err-bonus"></div></div>
        <div class="panel"><h2>Should I switch lenders?</h2><p class="muted small">The engine checks every current offer for the loan and answers Switch, Stay, Negotiate or Wait.</p>
          <div class="row"><label>Loan<select id="offer-loan">${options(Shell.state.loan)}</select></label><button class="go" id="go-offer"${noLoans ? ' disabled' : ''}>Check offers for this loan</button></div><div class="err" id="err-offer"></div></div>
        <div class="panel"><h2>Which loan should I pay down first?</h2><p class="muted small">${loans.length > 1 ? 'Give the amount you could put towards your loans.' : 'This needs at least two loans to compare.'}</p>
          <div class="row"><label>Amount (₹)<input id="order" inputmode="decimal" placeholder="e.g. 300000"></label><button class="go" id="go-order"${loans.length > 1 ? '' : ' disabled'}>Start</button></div><div class="err" id="err-order"></div></div>
        <div class="panel"><h2>Upload a sanction letter</h2><p class="muted small">Read a PDF letter, check each detail, and confirm it.</p><p><a href="/upload">Open the upload screen →</a></p></div>
      </div>
      <div class="panel" id="cases-panel" style="margin-top:1.1rem"><h2>Your cases</h2><div id="cases">${casesTable(d.cases)}</div>
        <p class="muted small">Starting a case opens its live trace. A case waits for your decision before anything is saved.</p></div>`);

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
        Shell.setCase(r.case_id);
        location.hash = `#/trace/${r.case_id}`;  /* the case starts running: watch the agents work */
      } catch (e) { err.textContent = e.message; }
    }

    drawMoves();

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

  const Cases = window.CasePages({ api, show, failure, loading, token: () => state.token, onResize });

  // ---------------------------------------------------------------- routing
  const routes = {
    home: () => home(),
    portfolio: (id) => portfolio(id),
    loan: (id) => loanView(id),
    rules: (id) => rulesView(id),
    events: (id) => events(id),
    trace: (id) => Cases.trace(id),
    scenarios: (id) => Cases.scenarios(id),
    refinance: (id) => Cases.refinance(id),
    explanation: (id) => Cases.explanation(id),
    approval: (id) => Cases.approval(id),
    about: () => about(),
  };
  const NO_ID = ['home', 'about'];  /* pages that need no borrower, loan or case id */
  const CASE_VIEWS = ['trace', 'scenarios', 'refinance', 'explanation', 'approval'];  /* the five pages of a case share one place in the bar */

  async function route() {
    state.token += 1;
    state.resizers = [];
    const [view, rawId] = location.hash.replace(/^#\/?/, '').split('/');
    const id = rawId ? decodeURIComponent(rawId) : null;
    state.view = routes[view] ? view : 'home';
    if (!NO_ID.includes(state.view) && !id) state.view = 'home';
    if (state.view === 'portfolio' || state.view === 'events') Shell.state.borrower = id;
    Shell.update({ active: CASE_VIEWS.includes(state.view) ? 'case' : state.view });
    try { await routes[state.view](id); } catch (err) {
      if (err.status === 404 && CASE_VIEWS.includes(state.view)) Shell.clearCase();
      if (err.status === 404 && (state.view === 'portfolio' || state.view === 'events')) {  // an unknown borrower: forget it, so "back to the start" does not loop
        Shell.clearBorrower();
      }
      failure(err, route);
    }
    Shell.update({ active: CASE_VIEWS.includes(state.view) ? 'case' : state.view });
  }

  async function boot() {
    await Shell.mount({ active: 'home' });  // the bar and footer, shared with every screen; resolves when the demo borrowers are known
    window.addEventListener('hashchange', route);
    route();
  }
  boot();
})();
