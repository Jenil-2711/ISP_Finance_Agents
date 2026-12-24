/* Screens 1, 2, 3, 10 and 12 of the old prototype (src/loanpilot/screens/app.js), in the new look: the borrower's portfolio, the loan detail, the event
   simulator, the rules panel and the disclaimer. The same API calls, the same request bodies, the same figures and the same wording; only the markup's
   look changes (and the old emoji marks become typographic ones). Nothing is calculated here: every figure is the engine's own text, shown through Fmt. */
(function (root) {
  'use strict';
  root.BorrowerScreens = function create(env) {
    const F = root.Fmt, C = root.Charts, Shell = root.Shell, L = root.CaseLogic, API = root.API;
    const $ = (id) => document.getElementById(id);
    const DEMO = Shell.DEMO, STATE_TEXT = L.STATE_TEXT, STATE_CLASS = L.STATE_TONE;
    const who = (id) => (Shell.isOwnId(id) ? 'You have' : `Borrower ${id} has`);
    const api = env.api, show = env.show, loading = env.loading;

    /* every case of a borrower, each leading to its trace; a case waiting for you leads to its approval page (the old casesTable) */
    function casesTable(list) {
      if (!list.length) return '<p class="muted">No cases yet.</p>';
      return `<div class="table-wrap"><table><thead><tr><th>Case</th><th>What</th><th>State</th><th></th></tr></thead><tbody>${list.map((c) => `<tr><td>${F.esc(c.case_id)}</td>
        <td>${F.esc(F.words(c.event_type))}${c.loan_id ? ' · ' + F.esc(c.loan_id) : ''}</td><td><span class="badge ${STATE_CLASS[c.state] || ''}">${F.esc(STATE_TEXT[c.state] || c.state)}</span></td>
        <td class="num">${c.state === 'waiting_for_approval' ? `<a href="#/approval/${F.esc(c.case_id)}">Decide →</a> · ` : ''}<a href="#/trace/${F.esc(c.case_id)}">Open →</a></td></tr>`).join('')}</tbody></table></div>`;
    }

    /* a gentle 3D tilt of the figure cards toward the pointer (layout only; off under reduced motion and on touch screens) */
    function tilt(scope) {
      if (matchMedia('(prefers-reduced-motion: reduce), (pointer: coarse)').matches) return;
      scope.querySelectorAll('.grid .card').forEach((card) => {
        card.addEventListener('pointermove', (e) => {
          const r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
          card.style.transform = `perspective(700px) rotateY(${(x * 8).toFixed(2)}deg) rotateX(${(-y * 8).toFixed(2)}deg) translateZ(6px)`;
        });
        card.addEventListener('pointerleave', () => { card.style.transform = ''; });
      });
    }

    // ---------------------------------------------------------------- screen 1: the borrower's portfolio
    async function portfolio(id) {
      Shell.setBorrower(id);
      loading(Shell.isOwnId(id) ? 'your portfolio' : `borrower ${id}`);
      const t0 = env.token();
      const [d, banners] = await Promise.all([api(`/api/borrowers/${encodeURIComponent(id)}`), newsBanners(`borrower_id=${encodeURIComponent(id)}`)]);
      if (env.token() !== t0) return;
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
      show(`<a class="back" href="#/">← The portfolio sphere</a>
        <h1>${F.esc(Shell.label(id))}</h1>
        <p>${demo ? `<span class="chip">${F.esc(demo.demo_case_id)}</span> <span class="muted">${F.esc(DEMO[demo.demo_case_id] || '')}</span> · ` : ''}<span class="chip">${F.esc(F.words(b.employment_type))}</span><span class="chip">Credit score ${F.esc(b.credit_score)}</span></p>
        <div class="grid">
          <div class="card"><div class="k">Monthly income</div><div class="v">${F.inr(b.monthly_net_income)}</div><div class="n">after tax</div></div>
          <div class="card"><div class="k">EMI burden</div><div class="v">${F.pct(a.emi_share_pct)}</div><div class="n">of income · EMIs ${F.inr(a.total_emi)} a month</div></div>
          <div class="card"><div class="k">Spare money</div><div class="v">${F.inr(a.spare_money)}</div><div class="n">a month, after EMIs and expenses</div></div>
          <div class="card"><div class="k">Savings</div><div class="v">${F.inr(b.liquid_savings)}</div><div class="n">ready to use</div></div>
          <div class="card"><div class="k">Affordability</div><div class="v"><span class="badge ${tone}">${F.esc(F.words(a.status))}</span></div><div class="n">the engine's own check</div></div>
        </div>
        ${banners}
        ${warnings.map((w) => `<div class="notice warn"><span class="mark-t">Note</span>${w}</div>`).join('')}
        <div class="panel"><h2>Loans</h2>${d.loans.length ? `<div class="table-wrap"><table><thead><tr><th>Loan</th><th>Type</th><th class="num">Rate now</th><th class="num">EMI</th><th class="num">Balance</th><th class="num">Months left</th><th></th></tr></thead><tbody>
          ${d.loans.map((l) => `<tr><td><a href="#/loan/${F.esc(l.loan_id)}">${F.esc(l.loan_id)}</a></td><td>${F.esc(F.words(l.loan_type))}, ${F.esc(l.rate_type)}</td>
            <td class="num">${F.pct(l.status.rate_now_pct)}</td><td class="num">${F.inr(l.status.emi)}</td><td class="num">${F.inr(l.status.balance)}</td>
            <td class="num" title="As rates stand today, with the EMI unchanged">${F.esc(l.status.months_left_projected)}</td><td class="num"><a href="#/loan/${F.esc(l.loan_id)}">Open →</a></td></tr>`).join('')}
          </tbody></table></div>` : '<p class="muted">This borrower has no open loans.</p>'}</div>
        <div class="panel"><h2>Cases</h2>${casesTable(d.cases)}</div>
        <p><a class="go" href="#/events/${F.esc(id)}">${Shell.inDemo() ? 'Simulate an event for this borrower' : 'Start a case'} →</a>${Shell.isOwnId(id) ? ' <a class="go sec" href="#/upload">Add another loan letter</a>' : ''}</p>`);
      wireDismiss();
      tilt($('main'));
    }

    // ---------------------------------------------------------------- news banners (the news search engine, on screens 1 and 2)
    /* One banner per notice. Every figure is the engine's own (from the notice's `figures`); the article's sentence is shown only on request,
       marked as the source's own words, with its link. The banner never shows a number taken from the article. */
    async function newsBanners(query) {
      try { return ((await API.notices(query)).notices || []).map(newsBanner).join(''); } catch (e) { return ''; }
    }

    function newsBanner(n) {
      const f = n.figures || {}, s = n.news || {};
      const chips = [s.recorded ? '<span class="chip warn">Recorded news</span>' : '', s.confidence === 'low' ? '<span class="chip warn">Low confidence: a published "starting from" rate</span>' : '',
        s.tier === 2 ? '<span class="chip">Newspaper only (lower priority)</span>' : '<span class="chip">Official source</span>'].join('');
      const engine = f.kind === 'rate'
        ? `The engine says: your rate is ${F.pct(f.rate_now_pct)} now; at its next reset on ${F.esc(F.date(f.next_reset))} it becomes ${F.pct(f.next_rate_with_news_pct)} with this change (${F.pct(f.next_rate_without_news_pct)} without it).`
        : `The engine says: offer ${F.esc(f.offer_id)} at ${F.pct(f.offer_rate_pct)} would now save ${F.inr(f.net_saving)} after switching costs of ${F.inr(f.switching_cost)} (your rate is ${F.pct(f.current_rate_pct)}).`;
      return `<div class="notice warn news-banner" data-notice="${F.esc(n.notice_id)}">
        <span class="k-news">News</span><strong>${F.esc(n.message)}</strong> ${chips}<br>
        <span>${F.esc(n.loan_id)}: ${F.esc(s.title)} <span class="muted">(${F.esc(s.source_name)})</span></span><br>
        <span>${engine}</span>
        ${s.conflict ? `<br><span class="muted small">Sources disagree: ${F.esc(s.conflict)}</span>` : ''}
        <details class="small"><summary>Show the source's own sentence</summary><blockquote>${F.esc(s.quote)}</blockquote>
          <a href="${F.esc(/^https?:\/\//.test(s.url || '') ? s.url : '#')}" target="_blank" rel="noopener noreferrer">Open the source</a></details>
        <div class="bact"><a class="go sec" href="#/trace/${F.esc(n.case_id)}">Open the case and decide →</a>
        <button type="button" class="linkish" data-dismiss="${F.esc(n.notice_id)}">Dismiss</button></div></div>`;
    }

    function wireDismiss() {
      document.querySelectorAll('[data-dismiss]').forEach((b) => b.addEventListener('click', async () => {
        const id = b.getAttribute('data-dismiss');
        try { await API.dismiss(id); } catch (e) { Shell.toast(e.message); return; }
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

    let charts = null;
    function drawCharts() {
      const slot = $('chart-balance');
      if (!charts || !slot) return;
      C.size(slot.clientWidth);
      $('chart-balance').innerHTML = C.balance(charts.ch.balance, charts.ch.emis_paid, charts.startLabel);
      C.size($('chart-split').clientWidth);
      $('chart-split').innerHTML = C.interestPrincipal(charts.ch.interest_principal, charts.ch.emis_paid);
      C.size($('chart-tenure').clientWidth);
      $('chart-tenure').innerHTML = C.emiTenure(charts.ch.emi_vs_tenure);
    }

    async function loanView(id) {
      Shell.setLoan(id);
      loading(`loan ${id}`);
      const t0 = env.token();
      const [d, ch, banners] = await Promise.all([api(`/api/loans/${encodeURIComponent(id)}`), api(`/api/loans/${encodeURIComponent(id)}/charts`), newsBanners(`loan_id=${encodeURIComponent(id)}`)]);
      if (env.token() !== t0) return;
      const l = d.loan, s = l.status, owner = l.borrower_id;
      if (Shell.state.borrower !== owner) Shell.setBorrower(owner);
      Shell.setLoan(id);  /* again: a new borrower forgets the loan */
      Shell.update({ active: 'loan', borrower: owner, loan: id });
      const base = d.baseline;
      show(`<a class="back" href="#/portfolio/${F.esc(owner)}">← ${F.esc(Shell.label(owner))}</a>
        <h1>${F.esc(l.loan_id)} · ${F.esc(F.words(l.loan_type))} loan</h1>
        <p><span class="chip">${F.esc(F.words(l.rate_type))} rate</span><span class="chip">${F.esc(F.words(l.lender_type))}</span><span class="chip">${d.lender_name ? F.esc(d.lender_name) : `Lender ${F.esc(l.lender_id)}`}</span>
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
        <p><a class="go" href="#/events/${F.esc(owner)}">${Shell.inDemo() ? 'Simulate an event for this borrower' : 'Start a case'} →</a></p>`);
      wireDismiss();
      tilt($('main'));
      charts = { ch, startLabel: F.date(l.sanction_date) };
      drawCharts();
      env.onResize(drawCharts);
    }

    // ---------------------------------------------------------------- screen 12: disclaimer and privacy
    async function about() {
      loading('the disclaimer and privacy note');
      const t0 = env.token();
      let h = Shell.state.health;
      try { h = await api('/api/health'); } catch (e) { if (!h) throw e; }
      if (env.token() !== t0) return;
      const live = h.mode === 'live';
      const who = Shell.providerName(h);
      show(`<h1>Disclaimer and privacy</h1>
        <div class="notice warn">LoanPilot is not a bank, a lender or a broker. Every answer is an estimate: confirm every number with your bank before you act.</div>
        <div class="panel"><h2>What LoanPilot does, and does not do</h2><ul>
          <li>It suggests. Only you decide: nothing happens without your approval, and your decision is only recorded.</li>
          <li>It cannot move money, apply for a loan or switch a loan. No part of it can.</li>
          <li>When it is unsure or something fails, it stops and hands over to you. It never guesses a value only you can give.</li></ul></div>
        <div class="panel"><h2>Where the numbers come from</h2><ul>
          <li>Every figure comes from the tested calculation engine, never from the AI. Each figure in an explanation is checked against the engine, and the text is rejected if one does not match.</li>
          <li>Floating rates are assumed to stay at today's benchmark for the rest of the loan. A switch answer is an estimate, not an offer.</li>
          <li>RBI rules R1 to R7 were checked against RBI sources. R8 (GST at 18%) rests on secondary sources only.</li></ul></div>
        <div class="panel"><h2>The data</h2><p>Every borrower, loan, lender and offer here is synthetic (dataset ${F.esc(h.dataset_version)}). Rates and balances are as of ${F.esc(F.date(h.as_of))}.</p></div>
        <div class="panel"><h2>Privacy</h2><ul>
          <li>Before any text reaches the AI or a log, code hides personal data: names and addresses, PAN, Aadhaar, mobile and landline numbers, email and UPI IDs, account numbers, IFSC codes, GSTINs and PIN codes. The AI sees placeholders such as [PAN-1].</li>
          <li>The table that links a placeholder to the real value stays in the code. It is never shown, logged or sent to the AI.</li>
          <li>${live ? `This app is in live mode: the masked text is sent to ${F.esc(who)}.` : 'This app is in demo mode: no AI is called, and nothing is sent anywhere.'}</li>
          <li>Cases, decisions and the run log are saved on the computer that runs LoanPilot. A letter you upload is read in a temporary folder on that computer.</li>
          <li>The login keeps only your email, your name if you gave one, and a scrambled form of your password, in the login service. Your loans and cases are never stored there.</li>
          <li>A loan you add from a letter, with the income, expenses, savings and credit score you give, is saved in LoanPilot's own database under your account's ID and is shown to nobody but you. The figures, never your name, are sent to the AI when you start a case. Please use made-up figures.</li></ul></div>`);
    }

    // ---------------------------------------------------------------- screen 10: the rules panel
    async function rulesView(id) {
      Shell.setLoan(id);
      loading(`the rules for ${id}`);
      const t0 = env.token();
      const [r, d] = await Promise.all([api(`/api/rules/${encodeURIComponent(id)}`), api(`/api/loans/${encodeURIComponent(id)}`)]);
      if (env.token() !== t0) return;
      const l = d.loan, a = r.allowed, c = r.contract, owner = l.borrower_id;
      if (Shell.state.borrower !== owner) Shell.setBorrower(owner);
      Shell.setLoan(id);  /* again: a new borrower forgets the loan */
      Shell.update({ active: 'rules', borrower: owner, loan: id });
      const lock = (months) => (String(months) === '0' ? 'none' : `${months} months`);
      const status = (st) => `<span class="chip ${st === 'verified' ? 'ok' : 'warn'}">${F.esc(st)}</span>`;
      const breaches = r.breaches;
      const flag = breaches.length
        ? `<div class="notice bad"><strong>${breaches.length === 1 ? 'One term in the contract is' : `${F.plain(breaches.length)} terms in the contract are`} not allowed by the rules.</strong> These are flags for you, not legal findings. The plans use what the rules allow, not what the contract says.</div>`
        : '<div class="notice ok"><strong>Nothing in the contract goes against the rules.</strong> The charges and lock-in it states are ones the rules allow for this loan.</div>';
      show(`<a class="back" href="#/loan/${F.esc(id)}">← Loan ${F.esc(id)}</a>
        <h1>Rules for ${F.esc(id)} · ${F.esc(F.words(l.loan_type))} loan</h1>
        <p><span class="chip">${F.esc(F.words(l.rate_type))} rate</span><span class="chip">${r.nbfc_layer ? `NBFC · ${F.esc(r.nbfc_layer)}` : F.esc(F.words(r.lender_type))}</span><span class="chip">${d.lender_name ? F.esc(d.lender_name) : `Lender ${F.esc(r.lender_id)}`}</span>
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
          ${r.rules.map((x) => `<div class="rulecard${x.used_for_this_loan ? ' used' : ''}"><div><span class="chip">${F.esc(x.rule_id)}</span> ${status(x.status)} ${x.used_for_this_loan ? '<span class="chip ok">used for this loan</span>' : ''}</div><p>${F.esc(x.text)}</p></div>`).join('')}
          <p class="muted small">"Verified" means checked against the official RBI text. "Secondary sources only" means the rule comes from lenders' and tax sites, and an official notification is still to be checked.</p></div>
        <p><a class="go" href="#/events/${F.esc(owner)}">${Shell.inDemo() ? 'Simulate an event for this borrower' : 'Start a case'} →</a></p>`);
    }

    // ---------------------------------------------------------------- screen 3: the event simulator
    async function events(id) {
      Shell.setBorrower(id);
      loading('the event simulator');
      const t0 = env.token();
      const [d, moves] = await Promise.all([api(`/api/borrowers/${encodeURIComponent(id)}`), api('/api/benchmark-changes?limit=20')]);
      if (env.token() !== t0) return;
      const loans = d.loans;
      const options = (pick) => loans.map((l) => `<option value="${F.esc(l.loan_id)}"${l.loan_id === pick ? ' selected' : ''}>${F.esc(l.loan_id)} · ${F.esc(F.words(l.loan_type))} · ${F.pct(l.status.rate_now_pct)}</option>`).join('');
      const noLoans = !loans.length;
      show(`<a class="back" href="#/portfolio/${F.esc(id)}">← ${F.esc(Shell.label(id))}</a>
        <h1>Event simulator</h1>
        <p class="lead">Each button starts a case: the agents work on it and stop at your approval. Nothing is decided without you, and nothing here can move money or switch a loan.</p>
        ${noLoans ? '<div class="notice warn">This borrower has no open loans, so there is nothing to simulate.</div>' : ''}
        ${Shell.isOwnId(id) && !noLoans ? `<div class="panel wide fullcheck"><h2>Run every agent on your loan</h2><p class="muted small">The Refinance Monitor, the Scenario agent, the Planner and the Explainer work one after another on what the Document Reader read, and stop at your approval.</p>
          <div class="row"><label>Loan<select id="full-loan">${options(Shell.state.loan)}</select></label><button class="go accent" id="go-full">Run all the agents</button></div><div class="err" id="err-full" role="alert"></div></div>` : ''}
        <div class="sim">
          <div class="panel wide"><h2>A rate change the engine found</h2>
            <label class="small" style="max-width:420px">For which loan? <select id="rate-loan">${options(Shell.state.loan)}</select></label>
            <div id="timeline"></div>
            <div id="moves" class="table-wrap"></div><div class="err" id="err-rate" role="alert"></div></div>
          <div class="panel"><h2>Income changed</h2><p class="muted small">Tell me the new monthly income.</p>
            <div class="row"><label>New monthly income (₹)<input id="income" inputmode="decimal" placeholder="e.g. 120000"></label><button class="go" id="go-income">Start</button></div><div class="err" id="err-income" role="alert"></div></div>
          <div class="panel"><h2>A bonus: prepay or invest?</h2><p class="muted small">The expected return is yours to give. It is never assumed, not even zero.</p>
            <div class="row"><label>Loan<select id="bonus-loan">${options(Shell.state.loan)}</select></label><label>Bonus amount (₹)<input id="bonus" inputmode="decimal" placeholder="e.g. 200000"></label></div>
            <div class="row"><label>Expected return (% a year)<input id="ret" inputmode="decimal" placeholder="e.g. 8"></label>
              <label>Return is<select id="basis"><option>before tax</option><option>after tax</option></select></label><button class="go" id="go-bonus">Start</button></div><div class="err" id="err-bonus" role="alert"></div></div>
          <div class="panel"><h2>Should I switch lenders?</h2><p class="muted small">The engine checks every current offer for the loan and answers Switch, Stay, Negotiate or Wait.</p>
            <div class="row"><label>Loan<select id="offer-loan">${options(Shell.state.loan)}</select></label><button class="go" id="go-offer">Check offers for this loan</button></div><div class="err" id="err-offer" role="alert"></div></div>
          <div class="panel"><h2>Which loan should I pay down first?</h2><p class="muted small">${loans.length > 1 ? 'Give the amount you could put towards your loans.' : 'This needs at least two loans to compare.'}</p>
            <div class="row"><label>Amount (₹)<input id="order" inputmode="decimal" placeholder="e.g. 300000"></label><button class="go" id="go-order">Start</button></div><div class="err" id="err-order" role="alert"></div></div>
          <div class="panel"><h2>Upload a sanction letter</h2><p class="muted small">Read a PDF letter or photos of it, check each detail, and confirm it.</p><p><a class="go sec" href="#/upload">Open the upload screen →</a></p></div>
        </div>
        <div class="panel" id="cases-panel" style="margin-top:1.1rem"><h2>Your cases</h2><div id="cases">${casesTable(d.cases)}</div>
          <p class="muted small">Starting a case opens its live trace. A case waits for your decision before anything is saved.</p></div>`);

      const loanOf = (sel) => $(sel).value;
      function drawMoves() {
        const loan = loans.find((l) => l.loan_id === loanOf('rate-loan'));
        const box = $('moves'), tl = $('timeline');
        tl.innerHTML = '';
        if (!loan) { box.innerHTML = '<p class="muted">No loan to look at.</p>'; return; }
        const story = loan.rate_story;
        if (story.rate_type === 'fixed') { box.innerHTML = '<p class="muted">This loan has a fixed rate, so benchmark changes do not affect it.</p>'; return; }
        const mine = moves.changes.filter((c) => c.benchmark_type === story.benchmark_type && (c.lender_id == null || c.lender_id === loan.lender_id));
        if (mine.length > 1) {
          /* the moves as dots on a line in depth (layout only: each dot is placed by its order, labelled with the engine's own date) */
          const list = mine.slice().reverse();
          tl.innerHTML = `<div class="timeline" aria-hidden="true"><div class="rail"></div>${list.map((c, k) => `<span class="dot ${Number(c.new_pct) > Number(c.old_pct) ? 'up' : ''}" style="left:${(6 + (88 * k) / (list.length - 1)).toFixed(1)}%"><span>${F.esc(F.date(c.effective_date))}</span></span>`).join('')}</div>`;
        }
        box.innerHTML = mine.length ? `<table><thead><tr><th>Date</th><th>Benchmark</th><th class="num">Change</th><th class="num">Loans reached</th><th></th></tr></thead><tbody>
          ${mine.map((c) => `<tr><td>${F.esc(F.date(c.effective_date))}</td><td>${F.esc(c.benchmark_type === 'repo' ? 'Repo rate' : F.words(c.benchmark_type))}</td>
            <td class="num">${F.pct(c.old_pct)} → ${F.pct(c.new_pct)}</td><td class="num">${F.plain(c.loans_affected)}</td>
            <td class="num"><button class="go sec" data-date="${F.esc(c.effective_date)}">Analyse this change</button></td></tr>`).join('')}</tbody></table>`
          : '<p class="muted">The engine found no change to this loan\'s benchmark since the start of the year.</p>';
        box.querySelectorAll('button[data-date]').forEach((b) => {
          b.onclick = () => startCase('rate', { event_type: 'rate_change', borrower_id: id, loan_id: loan.loan_id, detail: { effective_date: b.dataset.date } });
        });
      }

      async function startCase(which, body, before) {
        const err = $('err-' + which);
        err.textContent = '';
        const buttons = document.querySelectorAll('.sim button.go');
        buttons.forEach((b) => { b.dataset.was = b.disabled ? '1' : ''; b.disabled = true; });
        try {
          if (before) await before();
          const r = await api('/api/events', body);
          Shell.setCase(r.case_id);
          location.hash = `#/trace/${r.case_id}`;  /* the case starts running: watch the agents work */
        } catch (e) {
          err.textContent = e.message;
          buttons.forEach((b) => { b.disabled = b.dataset.was === '1'; });
        }
      }

      /* every button works; when it does not apply to this borrower, it says why in its own box, and nothing is started */
      const NO_LOANS = `${who(id)} no open loans, so there is nothing to simulate.`;
      const notFor = (which, why) => { $('err-' + which).textContent = why; };
      drawMoves();
      $('rate-loan').onchange = drawMoves;
      $('go-income').onclick = () => noLoans ? notFor('income', NO_LOANS) : startCase('income', { event_type: 'income_change', borrower_id: id, detail: { new_monthly_income: $('income').value.trim() } });
      $('go-bonus').onclick = () => {
        if (noLoans) { notFor('bonus', NO_LOANS); return; }
        const amount = $('bonus').value.trim(), ret = $('ret').value.trim(), loan = loanOf('bonus-loan');
        if (!ret) { $('err-bonus').textContent = 'Please give the return you expect. It is never assumed.'; return; }
        startCase('bonus', { event_type: 'bonus', borrower_id: id, loan_id: loan, detail: { amount } },
          () => api('/api/facts/investment-return', { borrower_id: id, annual_return_pct: ret, return_basis: $('basis').value }));
      };
      if ($('go-full')) $('go-full').onclick = async () => {
        $('go-full').disabled = true; $('err-full').textContent = '';
        try { const r = await API.fullCheck(id, $('full-loan').value); Shell.setCase(r.case_id); location.hash = `#/trace/${r.case_id}`; } catch (e) { if ($('err-full')) { $('err-full').textContent = e.message; $('go-full').disabled = false; } }
      };
      $('go-offer').onclick = () => { if (noLoans) { notFor('offer', NO_LOANS); return; } const loan = loanOf('offer-loan'); startCase('offer', { event_type: 'new_offer', borrower_id: id, loan_id: loan, detail: {} }); };
      $('go-order').onclick = () => { if (loans.length < 2) { notFor('order', noLoans ? NO_LOANS : `${who(id)} only one loan, so there is nothing to compare. Which loan first needs at least two loans.`); return; } const amount = $('order').value.trim(); startCase('order', { event_type: 'borrower_question', borrower_id: id, detail: { topic: 'loan_order', amount } }); };
    }


    // ---------------------------------------------------------------- a menu item with nothing chosen yet (Loan, Rules, Events, Trace): never greyed out
    /* It says plainly what is missing and offers the real choices: the demo borrowers, this borrower's loans or this borrower's cases. Nothing is made up. */
    const CHOOSE = {
      loan: { title: 'Loan', what: 'a loan' },
      rules: { title: 'Rules', what: 'a loan\'s rules' },
      events: { title: 'Event simulator', what: 'events to simulate' },
      trace: { title: 'Trace', what: 'a case' },
    };
    async function choose(kind) {
      const c = CHOOSE[kind];
      if (!c) { show('<h1>There is nothing here.</h1><p><a class="go sec" href="#/">Back to the portfolio</a></p>'); return; }
      const b = Shell.state.borrower;
      if (!b && !Shell.inDemo()) {
        show(`<h1>${F.esc(c.title)}</h1><div class="notice"><strong>You have not added a loan yet</strong>, so there is no ${F.esc(c.what)} to show. Upload your loan letter, check the details and add it: then it appears here.</div>
          <p><a class="go" href="#/upload">Upload a loan letter</a></p>`);
        return;
      }
      if (!b) {
        const where = kind === 'events' ? 'events' : 'portfolio';
        show(`<h1>${F.esc(c.title)}</h1>
          <div class="notice"><strong>No borrower is open yet</strong>, so there is no ${F.esc(c.what)} to show. Choose a borrower below, or type an ID such as B0123 in the box at the top.</div>
          ${pickList(where)}`);
        return;
      }
      if (kind === 'events') { location.replace(`#/events/${encodeURIComponent(b)}`); return; }
      loading(Shell.isOwnId(b) ? 'your portfolio' : `borrower ${b}`);
      const t0 = env.token();
      const d = await api(`/api/borrowers/${encodeURIComponent(b)}`);
      if (env.token() !== t0) return;
      const back = `<a class="back" href="#/portfolio/${F.esc(b)}">← ${F.esc(Shell.label(b))}</a>`;
      if (kind === 'trace') {
        show(`${back}<h1>Trace</h1>${d.cases.length
          ? `<p class="lead">Choose one of ${Shell.isOwnId(b) ? 'your' : `borrower ${F.esc(b)}'s`} cases to see its live trace.</p><div class="panel">${casesTable(d.cases)}</div>`
          : `<div class="notice"><strong>${F.esc(who(b))} no case yet</strong>, so there is no trace to show. A case starts when you simulate an event.</div>
             <p><a class="go" href="#/events/${F.esc(b)}">${Shell.isOwnId(b) ? 'Start a case' : `Simulate an event for ${F.esc(b)}`} →</a></p>`}`);
        return;
      }
      if (!d.loans.length) {
        show(`${back}<h1>${F.esc(c.title)}</h1><div class="notice"><strong>${F.esc(who(b))} no open loans</strong>, so there is no ${F.esc(c.what)} to show.</div>`);
        return;
      }
      if (d.loans.length === 1) { location.replace(`#/${kind}/${encodeURIComponent(d.loans[0].loan_id)}`); return; }
      show(`${back}<h1>${F.esc(c.title)}</h1><p class="lead">${F.esc(who(b))} ${d.loans.length} loans. Choose one.</p>
        <div class="panel"><div class="table-wrap"><table><thead><tr><th>Loan</th><th>Type</th><th class="num">Rate now</th><th class="num">Balance</th><th></th></tr></thead><tbody>
        ${d.loans.map((l) => `<tr><td><a href="#/${kind}/${F.esc(l.loan_id)}">${F.esc(l.loan_id)}</a></td><td>${F.esc(F.words(l.loan_type))}, ${F.esc(l.rate_type)}</td>
          <td class="num">${F.pct(l.status.rate_now_pct)}</td><td class="num">${F.inr(l.status.balance)}</td>
          <td class="num"><a href="#/${kind}/${F.esc(l.loan_id)}">${kind === 'rules' ? 'See the rules' : 'Open'} →</a></td></tr>`).join('')}</tbody></table></div></div>`);
    }

    /* the old home page (a borrower to pick), kept for when the sphere cannot be shown (no 3D support is not a reason to lose the start);
       also the choice offered by a menu item with no borrower open yet ("where": the page each card opens) */
    function pickList(where) {
      return `<div class="cards">${Shell.state.demo.map((d) => `<a class="pick" href="#/${where || 'portfolio'}/${F.esc(d.borrower_id)}"><span class="dc">${F.esc(d.demo_case_id)}</span>
        <div class="story">${F.esc(DEMO[d.demo_case_id] || '')}</div><div class="muted small">${F.esc(d.borrower_id)} · ${F.esc(F.words(d.employment_type))} · ${d.open_loans} open ${d.open_loans === 1 ? 'loan' : 'loans'}</div></a>`).join('')}</div>`;
    }

    return { portfolio, loanView, rulesView, events, about, casesTable, pickList, choose };
  };
})(window);
