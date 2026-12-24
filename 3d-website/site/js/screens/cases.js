/* Ported from the old prototype (src/loanpilot/screens/cases.js) with only these changes: the live stream goes through api.js (the server's address),
   new step cards arrive from depth (only the new ones), the trace has a line of light, and the old emoji mark is typographic.
   Screens 4 to 8: the live agent trace, scenario comparison, refinance view, explanation panel and approval (page and bar).
   Every page of a case has the same header and the same row of links, so a case reads as one continuous thing, and the approval bar stays at the bottom
   of every page while a proposal waits for you. Nothing is calculated here: every figure is the engine's own text; the explanation's figures come from the
   engine's figure list, each one marked as such. Text from the server is always escaped. */
(function (root, factory) {
  root.CasePages = factory(root.Fmt, root.CaseLogic, root.Charts, root.Shell);
})(this, function (F, L, C, Shell) {
  const esc = F.esc;

  return function create(env) {
    const $ = (id) => document.getElementById(id);
    const toneClass = (state) => L.STATE_TONE[state] || '';
    const badge = (state) => `<span class="badge ${toneClass(state)}">${esc(L.STATE_TEXT[state] || state)}</span>`;

    // ---------------------------------------------------------------- shared: loading a case, the header, the links, the approval bar
    /* `mine`: the approval page reads the case with the person's login, so the server can say whether it is theirs to decide */
    async function loadCase(id, mine) {
      const d = await (mine ? window.API.caseAsMe(id) : env.api(`/api/cases/${encodeURIComponent(id)}`));
      Shell.setBorrower(d.case.borrower_id);  /* first: a new borrower forgets the previous loan and case */
      Shell.setCase(id);
      if (d.case.loan_id) Shell.setLoan(d.case.loan_id);
      Shell.update({ active: 'case' });
      return d;
    }

    function head(d, active) {
      const c = d.case, nav = L.caseNav(c, d.extra);
      return `<div class="casehead">
        <div class="casetitle"><div><div class="muted small">Case ${esc(c.case_id)} · ${esc((c.detail || {}).full_check ? 'Every agent' : F.words(c.event_type))}</div><h1>${esc(L.eventLabel(c))}</h1></div><div>${badge(c.state)}</div></div>
        <p class="casechips"><a class="chip" href="#/portfolio/${esc(c.borrower_id)}">${esc(Shell.label(c.borrower_id))}</a>${c.loan_id ? `<a class="chip" href="#/loan/${esc(c.loan_id)}">Loan ${esc(c.loan_id)}</a><a class="chip" href="#/rules/${esc(c.loan_id)}">Rules for ${esc(c.loan_id)}</a>` : ''}
          ${aiChip(d)}</p>
        <nav class="subnav" aria-label="This case">${nav.map((i) => /* every page of a case opens; one this case does not use says so on the page */
          `<a href="${esc(i.href)}" class="${i.key === active ? 'on' : ''}"${i.key === active ? ' aria-current="page"' : ''}${i.enabled ? '' : ` title="${esc(i.why)}"`}>${esc(i.label)}</a>`).join('')}</nav></div>`;
    }

    function handoverNotice(d, active) {
      const c = d.case;
      if (c.state !== 'handed_over' || active === 'trace') return '';
      return `<div class="notice warn"><strong>This case stopped and needs you.</strong> ${esc(c.history[c.history.length - 1].note)} <a href="#/trace/${esc(c.case_id)}">See why and what to do →</a></div>`;
    }

    /* D-066: today's AI requests ran out; the work so far is saved and the case continues by itself when the limit resets */
    function pausedNotice(d) {
      const c = d.case, p = (d.extra || {}).paused;
      if (c.state !== 'paused') return '';
      const when = p && p.resets_at ? new Date(p.resets_at).toLocaleString([], { weekday: 'short', hour: 'numeric', minute: '2-digit' }) : '';
      const saved = p ? ` (${p.answers_saved} AI ${p.answers_saved === 1 ? 'answer' : 'answers'})` : '';
      const done = p && p.steps_done && p.steps_done.length ? ` Steps already done: ${p.steps_done.map((s) => esc(L.AGENTS[s] || F.words(s))).join(', ')}.` : '';
      return `<div class="notice warn paused" role="status"><strong>Paused: today's AI requests are used up.</strong> The work so far is saved${saved}.${done}
        It continues by itself ${when ? `after the limit resets (${esc(when)}, your time)` : 'when the limit resets'}, from where it stopped, and nothing is asked of the AI twice.
        Nothing has been decided. You can close this page.</div>`;
    }

    function approvalBar(d, active) {
      const s = L.decisionState(d.case, d.extra);
      if (s.mode !== 'waiting' || active === 'approval') return '';
      return `<div class="approvebar" role="region" aria-label="Waiting for your decision"><div><strong>Waiting for your decision.</strong> <span class="muted">Recommended:</span> ${esc(s.recommended)}</div>
        <a class="go accent" href="#/approval/${esc(d.case.case_id)}">Review and decide →</a></div>`;
    }

    function pageShell(d, active, body) {
      const bar = approvalBar(d, active);
      env.show(`${head(d, active)}${pausedNotice(d)}${handoverNotice(d, active)}${body}${bar ? '<div class="barspace"></div>' + bar : ''}`);
    }

    const empty = (title, text, link) => `<div class="panel empty"><h2>${esc(title)}</h2><p class="muted">${esc(text)}</p>${link || ''}</div>`;

    // ================================================================ screen 4: the live agent trace
    const KINDS = ['case_state', 'step', 'model_call', 'tool_call', 'tool_result', 'tool_error', 'blocked', 'answer', 'number_check', 'cost'];

    /* which AI answered this case: the demo model, a live AI, or the demo model because the live AI failed at the start (D-061) */
    function aiChip(d) {
      const ai = (d.extra && d.extra.ai) || {};
      if (ai.fallback) return `<span class="chip warn" title="${esc(`The live AI (${ai.asked}) could not be used at the start of this case, so it ran on the demo model: ${ai.fallback}. Every figure still comes from the engine.`)}">Demo mode (${esc(ai.asked === 'gemini' ? 'Gemini' : 'live AI')} unavailable)</span>`;
      if (d.mode === 'demo') return '<span class="chip warn" title="No live AI is set: the agents run on a scripted stand-in. Every figure still comes from the engine.">Demo mode</span>';
      return `<span class="chip ok">Live AI${ai.provider === 'gemini' ? ': Gemini' : ai.provider === 'anthropic' ? ': Claude' : ''}</span>`;
    }

    function costBox(cost) {
      const demo = Shell.state.health && Shell.state.health.mode !== 'live';
      if (!cost) return `<div class="panel costbox"><h2>Cost</h2><p class="muted">Nothing has been spent yet.</p></div>`;
      return `<div class="panel costbox"><h2>Cost, in rupees</h2>
        <div class="coststat"><div><div class="k">This run so far</div><div class="v">${F.inr(cost.run_total)}</div><div class="n">cap ${F.inr(cost.cap_per_run)} a run</div>
          <div class="meter" role="img" aria-label="Share of the cap for this run used"><span style="width:${L.share(cost.run_total, cost.cap_per_run)}%"></span></div></div>
        <div><div class="k">Today so far</div><div class="v">${F.inr(cost.day_total)}</div><div class="n">cap ${F.inr(cost.cap_per_day)} a day</div>
          <div class="meter" role="img" aria-label="Share of the daily cap used"><span style="width:${L.share(cost.day_total, cost.cap_per_day)}%"></span></div></div></div>
        ${cost.requests_per_day ? `<p class="small${cost.requests_warning ? ' warnline' : ''}"><strong>AI requests today: ${esc(cost.requests_today)} of ${esc(cost.requests_per_day)}</strong> (Gemini's free tier counts requests, not rupees${cost.requests_warning ? '; most of today\'s are used' : ''}).</p>` : ''}
        ${demo ? '<p class="muted small">Demo mode: no AI is called, so this is not real spending. With the live AI, the same meters count what each call really costs.</p>' : ''}</div>`;
    }

    function toolRow(t, step, open) {
      const offset = L.seconds(step.startedAt, t.at);
      const result = t.status === 'ok' ? L.prettyJson(t.result) : null;
      const args = t.args && Object.keys(t.args).length ? Object.entries(t.args).map(([k, v]) => `${k}: ${typeof v === 'object' ? JSON.stringify(v) : v}`).join(', ') : '';
      return `<li class="tool ${t.status}"><div class="toolhead"><code>${esc(t.name)}</code>
          <span class="chip ${t.status === 'ok' ? 'ok' : t.status === 'refused' ? 'warn' : ''}">${t.status === 'ok' ? 'answered' : t.status === 'refused' ? 'refused' : 'running'}</span>
          ${offset !== null ? `<span class="muted small">+${offset} s</span>` : ''}
          ${result ? `<button class="link" data-tool="${esc(t.seq)}" aria-expanded="${open ? 'true' : 'false'}">${open ? 'Hide' : 'Show'} the engine's result</button>` : ''}</div>
        ${args ? `<div class="muted small toolargs">${esc(args)}</div>` : ''}
        ${t.status === 'refused' ? `<div class="toolerr">${esc(t.error)}</div>` : ''}
        ${result && open ? `<pre class="result" tabindex="0">${esc(result.text)}</pre>${result.cut ? `<p class="muted small">Shortened for the page: ${F.plain(result.cut)} more characters.</p>` : ''}` : ''}</li>`;
    }

    function stepCard(s, n, open) {
      const dur = s.doneAt ? L.seconds(s.startedAt, s.doneAt) : null;
      return `<div class="stepcard ${s.status}"><div class="stephead"><span class="stepn">${n}</span><strong>${esc(s.label)}</strong>
          <span class="chip ${s.status === 'done' ? 'ok' : s.status === 'stopped' ? 'bad' : s.status === 'paused' ? 'warn' : ''}">${s.status === 'done' ? 'done' : s.status === 'stopped' ? 'stopped' : s.status === 'paused' ? 'paused: continues later' : 'working…'}</span>
          ${dur !== null ? `<span class="muted small">${dur} s</span>` : ''}${s.models ? `<span class="muted small">${s.models} AI ${s.models === 1 ? 'call' : 'calls'}</span>` : ''}</div>
        ${s.blocked.map((b) => `<div class="blocked">Blocked: text aimed at the AI was found${b.tool ? ' in the result of ' + esc(b.tool) : ''} and removed before the AI saw it. ${esc(Array.isArray(b.reasons) ? b.reasons.join('; ') : '')}</div>`).join('')}
        ${s.tools.length ? `<ul class="tools">${s.tools.map((t) => toolRow(t, s, open.has(String(t.seq)))).join('')}</ul>` : (s.status === 'running' ? '<p class="muted small">Starting…</p>' : '')}</div>`;
    }

    function renderTrace(g, open, first = 1) {
      const runs = g.runs.map((run, i) => `${g.runs.length > 1 ? `<h2 class="rundiv">${i === 0 ? 'First run' : `Run ${i + 1}, after you resumed the case`}</h2>` : ''}
        ${(run.steps.filter((s) => !(s.step === 'number_check' && run.numberCheck))).map((s, k) => stepCard(s, k + first, open)).join('') || '<p class="muted">Waiting for the first agent…</p>'}
        ${run.numberCheck ? `<div class="stepcard ${run.numberCheck.passed ? 'done' : 'stopped'}"><div class="stephead"><span class="stepn">${run.steps.filter((s) => s.step !== 'number_check').length + first}</span><strong>Number check</strong>
            <span class="chip ${run.numberCheck.passed ? 'ok' : 'bad'}">${run.numberCheck.passed ? 'every figure matches the engine' : 'did not pass'}</span></div>
          ${run.numberCheck.problems.length ? `<ul class="toolerr">${run.numberCheck.problems.map((p) => `<li>${esc(p)}</li>`).join('')}</ul>` : ''}</div>` : ''}`).join('');
      const states = g.states.length ? `<ol class="states">${g.states.map((s) => `<li><span class="badge ${toneClass(s.to)}">${esc(L.STATE_TEXT[s.to] || s.to)}</span><span class="muted small">${esc(s.by)}${s.note && (s.to !== 'analysing' || s.from === 'paused' || s.from === 'handed_over') ? ' · ' + esc(s.note) : ''}</span></li>`).join('')}</ol>` : '';
      return { runs, states, cost: costBox(g.cost) };
    }

    // ---- the form for a value only the person can give, and the Resume button
    function handoverPanel(d) {
      const c = d.case, x = d.extra || {};
      if (c.state !== 'handed_over') return '';
      const forms = L.needForms(c, x);
      const reason = (x.handover && x.handover.reason) || c.history[c.history.length - 1].note;
      const form = (n) => {
        if (n.kind === 'investment_return') return `<form class="needform" data-kind="investment_return"><h3>Your expected return</h3><p class="muted small">${esc(n.what)}. It is never assumed, not even zero.</p>
          <div class="row"><label>Expected return (% a year)<input name="pct" inputmode="decimal" placeholder="e.g. 8" required></label>
          <label>The return is<select name="basis"><option>before tax</option><option>after tax</option></select></label><button class="go" type="submit">Save</button></div><div class="err" role="alert"></div></form>`;
        if (n.kind === 'conversion_fee') return `<form class="needform" data-kind="conversion_fee"><h3>The lender's fee</h3><p class="muted small">${esc(n.what)}. It is never assumed.</p>
          <div class="row"><label>Fee (₹)<input name="fee" inputmode="decimal" placeholder="e.g. 5000" required></label><button class="go" type="submit">Save</button></div><div class="err" role="alert"></div></form>`;
        if (n.kind === 'event_detail') return `<div class="needform"><h3>A detail is missing</h3><p>${esc(n.what)}.</p><p><a class="go" href="#/events/${esc(c.borrower_id)}">Start a new case from the Events screen →</a></p></div>`;
        return `<div class="needform"><h3>Something only you can give</h3><p>${esc(n.what)}${n.why ? ' (' + esc(n.why) + ')' : ''}</p></div>`;
      };
      const fixable = forms.some((n) => n.kind === 'investment_return' || n.kind === 'conversion_fee');
      return `<div class="panel handover" role="region" aria-label="This case stopped"><h2>I stopped and need you to take over</h2>
        <p>${esc(reason)}</p>
        ${x.handover && x.handover.checkpoint_id ? `<p class="muted small">Nothing was decided and nothing was guessed. The case is saved at checkpoint ${esc(x.handover.checkpoint_id)}.</p>` : ''}
        ${forms.map(form).join('')}
        ${x.engine_figures ? `<p>The explanation could not be written, so the engine's own figures are on the <a href="#/explanation/${esc(c.case_id)}">Explanation page</a>.</p>` : ''}
        <div class="row resumerow"><button class="go" id="resume">${fixable ? 'Resume with this' : 'Try again'}</button>
          <span class="muted small">${fixable ? 'The analysis starts again from the start, now with what you gave.' : forms.length && forms[0].kind === 'event_detail' ? 'Trying again will stop in the same place until the missing detail is given.' : 'Nothing you can type fixes this. Trying again runs the analysis again from the start.'}</span></div>
        <div class="err" id="resume-err" role="alert"></div></div>`;
    }

    async function trace(id) {
      const token = env.token();
      env.loading('the case');
      let d = await loadCase(id);
      if (env.token() !== token) return;  /* you moved on while the case was loading */
      let letter = null;  /* the letter this loan came from, so the chain starts with the Document Reader; a demo loan has none */
      if (Shell.isOwnId(d.case.loan_id)) { try { letter = ((await Shell.loadMe(true)) || { letters: [] }).letters.find((l) => l.loan_id === d.case.loan_id) || null; } catch (e) { /* the trace works without it */ } }
      if (env.token() !== token) return;
      const events = [], seen = new Set(), open = new Set();
      let es = null, retryNote = false, lastSeq = 0, shown = 0, poll = null;
      const stop = () => { if (es) { es.close(); es = null; } clearTimeout(poll); };
      const alive = () => env.token() === token;

      function paint() {
        if (!alive()) return;
        const g = L.groupTrace(events), r = renderTrace(g, open, letter ? 2 : 1);
        const box = $('trace-body');
        if (!box) return;
        const chain = $('trace-chain');
        if (chain) chain.innerHTML = window.Chain.forCase(d.case, g, letter);
        box.innerHTML = `<div class="tracewrap">${letter ? window.Chain.readerCard(letter) : ''}${r.runs}</div><div class="panel"><h2>What happened</h2>${r.states || '<p class="muted">Waiting for the first event…</p>'}</div>${r.cost}`;
        const stepEls = box.querySelectorAll('.stepcard');
        stepEls.forEach((el, k) => { if (k >= shown) el.classList.add('fresh'); });
        shown = stepEls.length;
        const live = $('trace-live');
        if (live) live.textContent = L.isBusy(d.case) ? (retryNote ? 'Reconnecting to the live trace…' : 'Live: the agents are working') : d.case.state === 'paused' ? 'Paused: it continues by itself when the AI limit resets' : 'Finished';
      }

      function drawAll() {
        pageShell(d, 'trace', `<p class="muted" id="trace-live" aria-live="polite"></p><div id="trace-chain"></div><div id="handover">${handoverPanel(d)}</div><div id="trace-body" aria-live="polite"></div>`);
        paint();
        wire();
      }

      function wire() {
        const body = $('trace-body');
        if (body) body.onclick = (e) => {
          const b = e.target.closest('button[data-tool]');
          if (!b) return;
          const k = b.dataset.tool;
          if (open.has(k)) open.delete(k); else open.add(k);
          paint();
        };
        const resume = $('resume');
        if (resume) resume.onclick = async () => {
          resume.disabled = true; $('resume-err').textContent = '';
          try { await env.api(`/api/cases/${encodeURIComponent(id)}/resume`, {}); d = await loadCase(id); if (!alive()) return; drawAll(); openStream(); } catch (e) { if (!alive()) return; $('resume-err').textContent = e.message; resume.disabled = false; }
        };
        document.querySelectorAll('.needform[data-kind]').forEach((f) => {
          f.onsubmit = async (e) => {
            e.preventDefault();
            const err = f.querySelector('.err'); err.textContent = '';
            try {
              if (f.dataset.kind === 'investment_return') await env.api('/api/facts/investment-return', { borrower_id: d.case.borrower_id, annual_return_pct: f.pct.value.trim(), return_basis: f.basis.value });
              else await env.api('/api/facts/conversion-fee', { loan_id: d.case.loan_id, fee: f.fee.value.trim() });
              err.textContent = ''; err.className = 'ok small'; err.textContent = 'Saved. Press Resume to carry on.';
            } catch (x) { err.className = 'err'; err.textContent = x.message; }
          };
        });
      }

      function openStream() {
        stop();
        retryNote = false;
        es = window.API.stream(id, lastSeq, d.stream_key);
        const take = (e) => {
          if (!alive()) { stop(); return; }
          let data; try { data = JSON.parse(e.data); } catch (x) { return; }
          if (seen.has(data.seq)) return;
          seen.add(data.seq); events.push(data); if (data.seq > lastSeq) lastSeq = data.seq;
          retryNote = false;
          if (!paint.queued) { paint.queued = true; requestAnimationFrame(() => { paint.queued = false; paint(); }); }
        };
        KINDS.forEach((k) => es.addEventListener(k, take));
        es.addEventListener('end', async () => {
          stop();
          if (!alive()) return;
          try { d = await loadCase(id); if (!alive()) return; drawAll(); watchPaused(); } catch (x) { if (alive()) env.failure(x, () => trace(id)); }
        });
        es.onerror = () => {  /* the browser reconnects by itself and resumes where it stopped */
          if (!alive() || !es) return;
          retryNote = true; paint();
          if (es.readyState === 2) again();  /* it gave up, because the server answered with an error (while restarting, say): read the case again, then its trace */
        };
      }

      function again() {
        stop();
        clearTimeout(poll);
        poll = setTimeout(async () => {
          if (!alive()) return;
          try { d = await loadCase(id); if (!alive()) return; drawAll(); openStream(); } catch (x) { if (!alive()) return; if (x.offline || x.status >= 500) again(); else env.failure(x, () => trace(id)); }
        }, 3000);
      }

      /* a paused case: look again every minute, and when it has continued, show the live trace from where it was */
      function watchPaused() {
        clearTimeout(poll);
        if (!alive() || d.case.state !== 'paused') return;
        poll = setTimeout(async () => {
          if (!alive()) return;
          try {
            const now = await env.api(`/api/cases/${encodeURIComponent(id)}`);
            if (!alive()) return;
            if (now.case.state === 'paused') { watchPaused(); return; }
            d = await loadCase(id); if (!alive()) return; drawAll(); openStream();
          } catch (x) { watchPaused(); }
        }, window.LP_PAUSE_POLL_MS || 60000);
      }

      drawAll();
      openStream();  /* a finished case replays its trace from the saved record and ends at once */
      window.addEventListener('hashchange', stop, { once: true });
    }

    // ================================================================ screen 5: scenario comparison
    function scenarioTable(rows, recommended, withChange) {
      return `<div class="table-wrap"><table class="scn"><thead><tr><th>Scenario</th><th class="num">EMI</th><th class="num">Months left</th><th class="num">Interest to pay</th>${withChange ? '<th class="num">Change in interest</th><th class="num">Change in months</th>' : '<th class="num">Charges now</th>'}<th>Affordable?</th></tr></thead><tbody>
        ${rows.map((o) => `<tr class="${recommended.includes(o.name) ? 'rec' : ''}"><td>${esc(o.name)}${recommended.includes(o.name) ? ' <span class="chip ok">recommended</span>' : ''}${o.loan_id ? `<div class="muted small">${esc(o.loan_id)}</div>` : ''}</td>
          <td class="num">${F.inr(o.emi)}</td><td class="num">${F.plain(o.months)}</td><td class="num">${F.inr(o.total_interest)}</td>
          ${withChange ? `<td class="num">${o.change_from_base ? L.signed(o.change_from_base.interest) : '—'}</td><td class="num">${o.change_from_base ? L.signed(o.change_from_base.months, 'months') : '—'}</td>` : `<td class="num">${F.inr(o.extra_cost)}</td>`}
          <td>${o.affordability ? `<span class="badge ${o.affordability === 'ok' ? 'ok' : o.affordability === 'stretched' ? 'warn' : 'bad'}">${esc(F.words(o.affordability))}</span>` : '<span class="muted">not checked</span>'}${o.note ? `<div class="muted small">${esc(o.note)}</div>` : ''}</td></tr>`).join('')}</tbody></table></div>`;
    }

    /* Prepay or invest, side by side: the engine's two end values and what prepaying does, with the person's own expected return shown beside them. */
    function prepayOrInvest(c, i) {
      const x = c.comparison;
      return `<div class="panel"><h2>Prepay or invest: side by side</h2>
        <p>The expected return is <strong>${F.pct(c.assumed_return_pct)} a year, ${esc(c.return_basis)}</strong>. That is the figure you gave; LoanPilot did not choose it, and it is not a promise.</p>
        <div class="two"><div><h3>If you prepay ${F.inr(x.usable)} on ${esc(c.loan_id)}</h3><table class="costs"><tbody>
            ${costLine('Charge for prepaying', x.charge)}${costLine('Interest saved', x.interest_saved)}<tr><td>Months saved</td><td class="num">${F.plain(x.months_saved)}</td></tr>
            <tr class="total"><td>What you have at the end of the loan</td><td class="num">${F.inr(x.prepay_value)}</td></tr></tbody></table>
            <p class="muted small">The freed-up EMI is invested at the same return once the loan is over.</p></div>
          <div><h3>If you invest ${F.inr(x.usable)} instead</h3><table class="costs"><tbody>
            <tr><td>Time to grow</td><td class="num">${F.months(x.horizon_months)}</td></tr>
            <tr class="total"><td>What you have at the end of the loan</td><td class="num">${F.inr(x.invest_value)}</td></tr></tbody></table>
            <p class="muted small">The loan keeps running as it is.</p></div></div>
        <h3>The two end values</h3><div class="slot" data-chart="pvi-${i}"></div>
        <p class="muted small">Both are valued at the end of the loan as it stands today (after ${F.months(x.horizon_months)}). The page does not pick one for you: you decide.</p></div>`;
    }

    async function scenarios(id) {
      env.loading('the case');
      const t0 = env.token();
      const d = await loadCase(id), x = d.extra || {};
      if (env.token() !== t0) return;
      const sc = x.scenarios;
      if (!sc || !sc.options || !sc.options.length) {
        pageShell(d, 'scenarios', empty('No scenarios were priced for this case', 'The Scenario agent runs for a rate change, an income change or a bonus. A switch-or-stay or which-loan-first question does not need it.', `<p><a href="#/trace/${esc(id)}">Back to the trace</a></p>`));
        return;
      }
      const { choices, whatIf } = L.splitScenarios(sc.options);
      const rec = ((x.planner && x.planner.items) || []).map((i) => i.recommended);
      const bars = (rows, key, title, text) => C.hbars(rows.map((o) => ({ label: o.name, value: o[key], text: text(o[key]), mark: rec.includes(o.name) || o.name === 'base case' })), title);
      pageShell(d, 'scenarios', `<p class="muted">Every figure below is the calculation engine's, priced by the Scenario agent. The page only lays them side by side.</p>
        ${choices.length ? `<div class="panel"><h2>The options you can choose</h2>${scenarioTable(choices, rec, false)}
          ${choices.length > 1 ? `<div class="charts two"><div><h3>Interest to pay</h3><div class="slot" data-chart="choice-interest"></div></div><div><h3>Months left</h3><div class="slot" data-chart="choice-months"></div></div></div>` : ''}</div>` : ''}
        ${whatIf.length ? `<div class="panel"><h2>What if things change</h2><p class="muted small">The base case first, then each change measured against it.</p>${scenarioTable(whatIf, [], true)}
          ${whatIf.length > 1 ? `<div class="charts two"><div><h3>Interest to pay</h3><div class="slot" data-chart="wi-interest"></div></div><div><h3>Months left</h3><div class="slot" data-chart="wi-months"></div></div></div>` : ''}</div>` : ''}
        ${(sc.comparisons || []).map((c, i) => prepayOrInvest(c, i)).join('')}
        ${(sc.warnings || []).map((w) => `<div class="notice warn"><span class="mark-t">Note</span>${esc(w)}</div>`).join('')}
        ${(sc.failed || []).length ? `<div class="notice"><strong>Not priced:</strong><ul>${sc.failed.map((f) => `<li>${esc(f[0])}: ${esc(f[1])}</li>`).join('')}</ul></div>` : ''}
        ${(sc.assumptions || []).length ? `<div class="panel"><h2>What this assumes</h2><ul>${sc.assumptions.map((a) => `<li>${esc(a)}</li>`).join('')}</ul></div>` : ''}`);
      const draw = () => {
        /* each chart is drawn at the real width of its own box: the size is set first, then the chart is built */
        const set = (key, build) => { const el = document.querySelector(`[data-chart="${key}"]`); if (el) { C.size(el.clientWidth); el.innerHTML = build(); } };
        if (choices.length > 1) { set('choice-interest', () => bars(choices, 'total_interest', 'Interest to pay, per option', F.inr)); set('choice-months', () => bars(choices, 'months', 'Months left, per option', (v) => F.months(v))); }
        (sc.comparisons || []).forEach((c, i) => set(`pvi-${i}`, () => C.hbars([{ label: 'Prepay', value: c.comparison.prepay_value, text: F.inr(c.comparison.prepay_value) }, { label: 'Invest', value: c.comparison.invest_value, text: F.inr(c.comparison.invest_value) }], 'Prepay against invest')));
        if (whatIf.length > 1) { set('wi-interest', () => bars(whatIf, 'total_interest', 'Interest to pay, per scenario', F.inr)); set('wi-months', () => bars(whatIf, 'months', 'Months left, per scenario', (v) => F.months(v))); }
      };
      draw();
      env.onResize(draw);
    }

    // ================================================================ screen 6: refinance view
    function costLine(label, value, note) { return `<tr><td>${esc(label)}${note ? `<div class="muted small">${esc(note)}</div>` : ''}</td><td class="num">${F.inr(value)}</td></tr>`; }

    async function refinance(id) {
      env.loading('the case');
      const t0 = env.token();
      const d = await loadCase(id), x = d.extra || {};
      if (env.token() !== t0) return;
      const verdicts = (x.monitor && x.monitor.verdicts) || [];
      if (!verdicts.length) {
        pageShell(d, 'refinance', empty('This case has no switch-or-stay answer', 'The Refinance Monitor answers Switch, Stay, Negotiate or Wait for a new offer or a switch-or-stay question.', `<p><a href="#/trace/${esc(id)}">Back to the trace</a></p>`));
        return;
      }
      const charts = [];
      const blocks = verdicts.map((v, i) => {
        const o = v.best_offer, be = o && o.break_even;
        const tone = v.verdict === 'Switch' ? 'ok' : v.verdict === 'Stay' ? '' : 'warn';
        if (o) charts.push({ i, loan: v.loan_id, offer: o.offer_id });
        return `<div class="panel verdictpanel"><div class="verdicthead"><div><div class="k">The answer for <a href="#/loan/${esc(v.loan_id)}">${esc(v.loan_id)}</a></div><div class="verdict ${tone}">${esc(v.verdict)}</div><div class="verdict-est">An estimate: confirm with your bank before you act.</div></div>
            ${o ? `<div>${o.is_teaser ? '<span class="chip warn">Teaser offer</span> ' : ''}<span class="chip">Offer ${esc(o.offer_id)}</span> <span class="chip">${F.pct(o.rate_pct)} a year</span></div>` : ''}</div>
          <ul class="reasons">${v.reasons.map((r) => `<li>${esc(r)}</li>`).join('')}</ul>
          ${v.lock_in_end ? `<p>The loan's lock-in ends on <strong>${esc(F.date(v.lock_in_end))}</strong>.</p>` : ''}
          ${v.teaser_note ? `<div class="notice warn"><strong>About this offer:</strong> ${esc(v.teaser_note)}</div>` : ''}
          ${v.incomplete ? `<div class="notice warn"><strong>This answer is not complete yet.</strong> ${v.needs.map((n) => esc(n[0])).join('; ')}.</div>` : ''}
          ${o ? `<div class="two"><div><h2>What switching costs</h2><table class="costs"><tbody>
              ${costLine('Processing fee', o.cost.processing_fee)}${costLine('Other charges', o.cost.other_charges)}${costLine('Foreclosure charge on the old loan', o.cost.foreclosure_charge)}${costLine('GST', o.cost.gst, o.cost.gst_included ? 'included in the total below' : '')}
              <tr class="total"><td>Total cost of switching</td><td class="num">${F.inr(be.switching_cost)}</td></tr></tbody></table></div>
            <div><h2>What you get back</h2><table class="costs"><tbody>
              ${costLine('EMI now', be.old_emi)}${costLine('EMI after switching', be.new_emi)}${costLine('Saved in the first month', be.first_month_saving)}
              <tr><td>Break-even</td><td class="num">month ${esc(be.break_even_month)} of ${esc(be.months_left)}</td></tr>${costLine('Saved by the end of the loan', be.total_saving)}</tbody></table></div></div>
            <div class="checkrow ${o.margin.passed ? 'pass' : 'fail'}"><strong>Margin check: ${o.margin.passed ? 'passed' : 'not passed'}.</strong> ${esc(o.margin.reason || '')}</div>
            <h2>The saving against the cost</h2><div class="slot" data-be="${i}"><p class="muted">Loading the curve…</p></div>` : `<p class="muted">No offer passes the break-even check, so there is no cost or saving to show.</p>`}
          <div class="notice">${esc(v.estimate)}</div></div>`;
      });
      pageShell(d, 'refinance', blocks.join(''));
      for (const item of charts) {
        const slot = document.querySelector(`[data-be="${item.i}"]`);
        try {
          const ch = await env.api(`/api/loans/${encodeURIComponent(item.loan)}/charts/refinance/${encodeURIComponent(item.offer)}`);
          if (env.token() !== t0) return;
          const draw = () => { const el = document.querySelector(`[data-be="${item.i}"]`); if (el) { C.size(el.clientWidth); el.innerHTML = C.breakeven(ch.series, { switchingCost: ch.switching_cost, breakEvenMonth: ch.break_even_month }); } };
          draw(); env.onResize(draw);
        } catch (e) { if (slot) slot.innerHTML = `<p class="muted">The curve could not be loaded: ${esc(e.message)}</p>`; }
      }
    }

    // ================================================================ screen 7: explanation panel
    function figureChip(f) {
      return `<span class="fig" tabindex="0" title="From the calculation engine: ${esc(f.source)}">${esc(f.display)}<small>✓ engine</small></span>`;
    }

    function explanationText(x) {
      const figs = Object.fromEntries((x.figures || []).map((f) => [f.n, f]));
      return (x.paragraph_parts || []).map((p) => `<div class="para"><div class="paratag">${esc(p.title)}</div><p>${p.parts.map(([kind, value]) => kind === 'figure' ? (figs[value] ? figureChip(figs[value]) : '') : kind === 'term' ? `<span class="term">${esc(value)}</span>` : esc(value)).join('')}</p></div>`).join('');
    }

    function figureTable(tables) {
      return tables.map((t) => `<div class="panel"><h2>${esc(t.title)}</h2><p class="muted small">From ${esc(t.source)}.</p>
        <div class="table-wrap"><table class="scn"><thead><tr>${Object.keys(t.rows[0] || {}).filter((k) => typeof t.rows[0][k] !== 'object').map((k) => `<th>${esc(F.words(k))}</th>`).join('')}</tr></thead><tbody>
        ${t.rows.map((r) => `<tr>${Object.keys(t.rows[0]).filter((k) => typeof t.rows[0][k] !== 'object').map((k) => `<td>${esc(r[k])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
        ${(t.reasons || []).length ? `<ul>${t.reasons.map((r) => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}</div>`).join('');
    }

    /* Which loan to pay down first: the engine's own ranking of the loans, best first, with its figures (the return a year is after the charge). */
    function rankingTable(rows) {
      if (!rows || !rows.length) return '';
      return `<div class="table-wrap"><table class="scn"><thead><tr><th>#</th><th>Loan</th><th class="num">Return a year</th><th class="num">Charge</th><th class="num">Interest saved</th><th class="num">Money that goes in</th></tr></thead><tbody>
        ${rows.map((r, n) => `<tr><td>${n + 1}</td><td><a href="#/loan/${esc(r.loan_id)}">${esc(r.loan_id)}</a> <a class="small" href="#/rules/${esc(r.loan_id)}">rules</a>${r.flagged ? ` <span class="chip warn">${esc(r.flagged)}</span>` : ''}</td>
          <td class="num">${F.pct(r.figures.return_pct)}</td><td class="num">${F.inr(r.figures.charge)}</td><td class="num">${F.inr(r.figures.interest_saved)}</td><td class="num">${F.inr(r.figures.prepaid)}</td></tr>`).join('')}</tbody></table></div>
        <p class="muted small">The engine ranks the loans by what each rupee earns by paying that loan down, after any charge. When two loans are within 0.10 points of each other, the one with no charge goes first. The first one is the recommendation.</p>`;
    }

    async function explanation(id) {
      env.loading('the case');
      const t0 = env.token();
      const d = await loadCase(id), x = d.extra || {}, c = d.case;
      if (env.token() !== t0) return;
      if (!x.paragraph_parts && !x.engine_figures) {
        pageShell(d, 'explanation', empty('There is no explanation yet', L.isBusy(c) ? 'The agents are still working. Watch them on the trace page, then open this page again to read the explanation.' : 'This case stopped before an explanation was written.', `<p><a href="#/trace/${esc(id)}">Back to the trace</a></p>`));
        return;
      }
      if (!x.paragraph_parts) {
        pageShell(d, 'explanation', `<div class="notice warn"><strong>The explanation could not be written.</strong> It did not pass the number check, so nothing the AI wrote is shown. These are the calculation engine's own figures.</div>${figureTable(x.engine_figures)}`);
        return;
      }
      const planner = x.planner;
      pageShell(d, 'explanation', `<div class="panel explain"><h2>In plain words</h2><p class="muted small">Each figure is marked <span class="fig demo">₹ <small>✓ engine</small></span> because it comes straight from the calculation engine. The AI chose the words around them, never the numbers.</p>${explanationText(x)}</div>
        ${(x.notes || []).length ? `<div class="panel"><h2>Worth knowing</h2><ul>${x.notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul></div>` : ''}
        ${(x.assumptions || []).length ? `<div class="panel"><h2>What this assumes</h2><ul>${x.assumptions.map((a) => `<li>${esc(a)}</li>`).join('')}</ul></div>` : ''}
        ${planner ? `<div class="panel"><h2>Why this is recommended</h2>${planner.goal_note ? `<p>${esc(planner.goal_note)}</p>` : `<p>Goal: ${esc(planner.goal)}.</p>`}
          ${planner.items.map((i) => `<div class="why"><strong>${esc(i.title)}</strong><div>Recommended: ${esc(i.recommended)}</div>${rankingTable(i.ranking)}${i.reasons.length ? `<ul>${i.reasons.map((r) => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}
            ${i.would_change_if.length ? `<div class="muted small">What would change it:</div><ul>${i.would_change_if.map((r) => `<li>${esc(r)}</li>`).join('')}</ul>` : ''}
            ${i.close_with.length ? `<div class="muted small">Close in total cost: ${i.close_with.map(esc).join('; ')}.</div>` : ''}</div>`).join('')}
          ${planner.rule_notes.length ? `<div class="notice warn"><strong>Rule flags for you</strong> (flags, not legal findings):<ul>${planner.rule_notes.map((r) => `<li>${esc(r)}</li>`).join('')}</ul></div>` : ''}</div>` : ''}
        <div class="notice">${esc(x.estimate)}</div>
        <div class="panel"><h2>How these numbers were checked</h2><p>Every figure above was compared with the calculation engine's own value. If one had not matched exactly, the text would have been rejected and written again; after 3 tries it would have been handed to you. ${x.tries === 1 ? 'This one passed at the first try.' : `This one passed at try ${esc(x.tries)}.`}</p>
          <details><summary>All ${(x.figures || []).length} figures and where each came from</summary><div class="table-wrap"><table class="scn"><thead><tr><th>Shown</th><th>Source</th></tr></thead><tbody>${(x.figures || []).map((f) => `<tr><td>${esc(f.display)}</td><td>${esc(f.source)}</td></tr>`).join('')}</tbody></table></div></details></div>`);
    }

    // ================================================================ screen 8: approval
    function optionCard(name, x, recommended) {
      const o = (x.options || {})[name];
      const items = o ? o.decisions : [];
      return `<div class="optioncard ${recommended ? 'rec' : ''}"><div class="opthead"><strong>${esc(name)}</strong>${recommended ? ' <span class="chip ok">recommended</span>' : ''}</div>
        ${items.map((i) => { const rows = L.figureRows(i.figures); return `<div class="optdec"><div class="muted small">${esc(i.decision)}</div>${rows.length ? `<dl class="figs">${rows.map((r) => `<div><dt>${esc(r.label)}</dt><dd>${r.text}</dd></div>`).join('')}</dl>` : `<div>${esc(i.choice)}</div>`}</div>`; }).join('')}</div>`;
    }

    function decisionRecord(d, x) {
      const c = d.case, dec = c.decision;
      const loans = [...new Set(((x.options || {})[dec.chosen] ? x.options[dec.chosen].decisions : []).map((i) => i.loan_id).filter(Boolean).concat(c.loan_id ? [c.loan_id] : []))];
      return `<div class="panel recorded"><h2>${c.state === 'rejected' ? 'You rejected this proposal' : c.state === 'changed' ? 'You chose a different plan' : 'You approved this proposal'}</h2>
        <dl class="figs"><div><dt>Your choice</dt><dd>${esc(dec.chosen === 'rejected' ? 'Rejected' : dec.chosen)}</dd></div><div><dt>Recommended was</dt><dd>${esc(dec.recommended)}</dd></div>
          ${dec.reason ? `<div><dt>Your reason</dt><dd>${esc(dec.reason)}</dd></div>` : ''}<div><dt>Decision record</dt><dd>${esc(dec.decision_id || '—')}</dd></div>
          ${dec.decided_by ? `<div><dt>Decided by</dt><dd>${esc(dec.decided_by)}</dd></div>` : ''}
          <div><dt>Saved as your plan</dt><dd>${(dec.baselines || []).length ? esc(dec.baselines.join(', ')) : 'nothing (no plan was saved)'}</dd></div></dl>
        ${(dec.baselines || []).length ? `<p>${loans.map((l) => `<a href="#/loan/${esc(l)}">See it on loan ${esc(l)} →</a>`).join(' ')}</p>` : ''}
        <p class="muted small">Only your decision was recorded. LoanPilot never moves money, applies for, signs or switches a loan.</p></div>`;
    }

    async function approval(id) {
      env.loading('the case');
      const t0 = env.token();
      let d = await loadCase(id, true);
      if (env.token() !== t0) return;
      const draw = () => {
        const x = d.extra || {}, c = d.case, s = L.decisionState(c, x);
        if (s.mode === 'none') {
          pageShell(d, 'approval', empty('There is nothing to decide', L.isBusy(c) ? 'The agents are still working. Watch them on the trace page, then open this page again to decide.' : 'This case stopped before a proposal was made.', `<p><a href="#/trace/${esc(id)}">Back to the trace</a></p>`));
          return;
        }
        const picks = s.others;
        pageShell(d, 'approval', `<div class="panel"><h2>${s.mode === 'waiting' ? 'The recommendation' : 'What was recommended'}</h2>${optionCard(s.recommended, x, true)}
            ${x.estimate ? `<div class="notice">${esc(x.estimate)}</div>` : ''}<p><a href="#/explanation/${esc(id)}">Read the explanation →</a></p></div>
          ${picks.length ? `<div class="panel"><h2>The other options</h2><div class="optgrid">${picks.map((n) => optionCard(n, x, false)).join('')}</div></div>` : ''}
          ${s.mode === 'decided' ? decisionRecord(d, x) : (d.approval || {}).can_decide === false ? `<div class="notice warn" id="not-yours">${esc(d.approval.why)}</div>` : `<div class="panel decide" role="region" aria-label="Your decision"><h2>Your decision</h2>
            <p>Only you can decide. Nothing happens to your loans: the decision is recorded, and an approved plan is saved as your baseline.</p>
            ${s.canApprove ? '' : `<div class="notice bad">${esc(s.why)}</div>`}
            <div class="row"><button class="go" data-act="approve">Approve</button>
              <button class="go sec" data-act="change"${picks.length ? '' : ' title="There is no other option shown"'}>Change…</button>
              <button class="go sec danger" data-act="reject">Reject…</button></div>
            <div id="decision-form"></div><div class="err" id="decision-err" role="alert"></div></div>`}`);
        if (s.mode === 'waiting' && (d.approval || {}).can_decide !== false) wire(s);
      };

      function wire(s) {
        const form = $('decision-form'), err = $('decision-err');
        const ask = (outcome, label, body, extra) => {
          err.textContent = '';
          const pin = (d.approval || {}).pin_needed ? '<label class="block">Approval PIN (it shows a person is deciding)<input name="pin" type="password" autocomplete="off" maxlength="64"></label>' : '';
          form.innerHTML = `<div class="confirmbox" role="group" aria-label="Please confirm"><p><strong>${esc(label)}</strong></p>${body}${pin}
            <p class="muted small">Please don't write names, addresses or phone or account numbers in your words: they are refused.</p>
            <div class="row"><button class="go" id="confirm">${esc(extra.button)}</button><button class="go sec" id="back">Go back</button></div></div>`;
          const first = form.querySelector('textarea, select, input'); if (first) first.focus(); else $('confirm').focus();
          $('back').onclick = () => { form.innerHTML = ''; };
          $('confirm').onclick = async () => {
            const payload = extra.payload(form);
            if (payload.error) { err.textContent = payload.error; return; }
            if (pin) payload.body.pin = form.querySelector('[name=pin]').value;
            $('confirm').disabled = true;
            try { await env.api(`/api/cases/${encodeURIComponent(id)}/decision`, payload.body); d = await loadCase(id, true); if (env.token() !== t0) return; draw(); window.scrollTo(0, 0); } catch (e) { err.textContent = e.message; $('confirm').disabled = false; }
          };
        };
        document.querySelectorAll('[data-act]').forEach((b) => {
          b.onclick = () => {
            const act = b.dataset.act;
            /* the rule stays (numbers the engine did not verify cannot be approved, and the server refuses it too); the button says why instead of being greyed out */
            if ((act === 'approve' || act === 'change') && !s.canApprove) { form.innerHTML = ''; err.textContent = s.why; return; }
            if (act === 'approve') ask('approve', `Approve: ${s.recommended}`, '<p>This records your approval and saves the plan as your baseline. It does not move money or switch anything.</p>', { button: 'Confirm approval', payload: () => ({ body: { outcome: 'approve' } }) });
            if (act === 'change') ask('change', 'Choose a different plan', `<label class="block">Which option?<select name="pick">${s.others.map((n) => `<option>${esc(n)}</option>`).join('')}<option value="__own">None of these: I will describe my own plan</option></select></label>
              <label class="block">Your own plan, or your reason (needed for your own plan)<textarea name="reason" rows="3" maxlength="400"></textarea></label>`,
              { button: 'Confirm my choice', payload: (f) => { const pick = f.querySelector('[name=pick]').value, reason = f.querySelector('[name=reason]').value.trim(); if (pick === '__own') { if (!reason) return { error: 'Please describe your own plan in the box.' }; return { body: { outcome: 'change', chosen: reason.slice(0, 120), reason } }; } return { body: { outcome: 'change', chosen: pick, reason } }; } });
            if (act === 'reject') ask('reject', 'Reject this proposal', '<label class="block">Why? (needed)<textarea name="reason" rows="3" maxlength="400"></textarea></label>',
              { button: 'Confirm rejection', payload: (f) => { const reason = f.querySelector('[name=reason]').value.trim(); return reason ? { body: { outcome: 'reject', reason } } : { error: 'A rejection needs a reason.' }; } });
          };
        });
      }
      draw();
    }

    return { trace, scenarios, refinance, explanation, approval };
  };
});
