/* The logic behind screens 4 to 8 (trace, scenarios, refinance, explanation, approval), kept apart from the page code so it can be tested on its own.
   Nothing here calculates: every figure is the engine's own text, passed through Fmt for display. The one thing that turns text into a number is
   `share`, which only sizes a bar (layout), and `seconds`, which measures time between two events. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./format.js'));
  else root.CaseLogic = factory(root.Fmt);
})(this, function (Fmt) {
  const AGENTS = {
    monitor: 'Refinance Monitor', scenario: 'Scenario agent', planner: 'Planner', explainer: 'Explainer', number_check: 'Number check', approval: 'Your approval',
  };
  const STATE_TEXT = {
    new: 'Starting', analysing: 'The agents are working', waiting_for_approval: 'Waiting for your approval', approved: 'Approved', changed: 'Changed by you',
    rejected: 'Rejected', handed_over: 'Stopped: needs you', failed: 'Failed', paused: 'Paused: AI limit for today',
  };
  const STATE_TONE = { waiting_for_approval: 'warn', handed_over: 'warn', paused: 'warn', approved: 'ok', changed: 'ok', rejected: 'bad', failed: 'bad' };
  const BUSY = ['new', 'analysing'];
  const DECIDED = ['approved', 'changed', 'rejected'];

  /* ---------------------------------------------------------------- what the case is about, in words */
  function eventLabel(c) {
    const d = c.detail || {}, loan = c.loan_id ? ` on ${c.loan_id}` : '';
    switch (c.event_type) {
      case 'rate_change': if (d.full_check) return `Full check${loan}`;
        return `Rate change of ${d.effective_date ? Fmt.date(d.effective_date) : 'a date not given'}${loan}`;
      case 'income_change': return `Income changed${d.new_monthly_income ? ' to ' + Fmt.inr(d.new_monthly_income) + ' a month' : ''}`;
      case 'bonus': return `A bonus${d.amount ? ' of ' + Fmt.inr(d.amount) : ''}${loan}`;
      case 'new_offer': return `Switch or stay${c.loan_id ? ' for ' + c.loan_id : ''}`;
      case 'borrower_question':
        if (d.topic === 'loan_order') return `Which loan first${d.amount ? ', with ' + Fmt.inr(d.amount) : ''}`;
        if (d.topic === 'refinance') return `Switch or stay${c.loan_id ? ' for ' + c.loan_id : ''}`;
        return 'A question';
      default: return Fmt.words(c.event_type);
    }
  }

  /* ---------------------------------------------------------------- the five pages of a case, and which of them have something to show */
  function caseNav(c, extra) {
    const x = extra || {};
    const hasScenarios = !!(x.scenarios && x.scenarios.options && x.scenarios.options.length);
    const hasVerdicts = !!(x.monitor && x.monitor.verdicts && x.monitor.verdicts.length);
    const hasText = !!(x.paragraph_parts || x.engine_figures);
    return [
      { key: 'trace', label: 'Trace', enabled: true, why: '' },
      { key: 'scenarios', label: 'Scenarios', enabled: hasScenarios, why: 'No scenarios were priced for this case.' },
      { key: 'refinance', label: 'Refinance', enabled: hasVerdicts, why: 'This case has no switch-or-stay answer.' },
      { key: 'explanation', label: 'Explanation', enabled: hasText, why: 'There is no explanation yet.' },
      { key: 'approval', label: 'Approval', enabled: !!c.proposal, why: 'There is nothing to approve yet.' },
    ].map((i) => Object.assign(i, { href: `#/${i.key}/${c.case_id}` }));
  }

  function isBusy(c) { return BUSY.includes(c.state); }

  /* ---------------------------------------------------------------- the live trace: raw events in, steps out */
  function seconds(a, b) {
    const x = Date.parse(a), y = Date.parse(b);
    return Number.isNaN(x) || Number.isNaN(y) ? null : Math.max(0, Math.round((y - x) / 1000));
  }

  function groupTrace(events) {
    const out = { runs: [], states: [], lastSeq: 0, ended: false, cost: null };
    let run = null, step = null;
    const startRun = (at) => { run = { startedAt: at, steps: [], numberCheck: null }; out.runs.push(run); step = null; };
    for (const e of events) {
      if (e.seq && e.seq > out.lastSeq) out.lastSeq = e.seq;
      if (e.kind === 'case_state') {
        out.states.push({ from: e.from, to: e.to, by: e.by, note: e.note, at: e.at });
        if (e.to === 'analysing') startRun(e.at);
        if (e.to === 'handed_over' || e.to === 'failed') { if (step && step.status === 'running') step.status = 'stopped'; step = null; }
        if (e.to === 'paused') { if (step && step.status === 'running') step.status = 'paused'; step = null; }  /* the AI's daily limit (D-066): it continues later */
        continue;
      }
      if (!run) startRun(e.at);
      if (e.kind === 'step') {
        if (e.status === 'started') { step = { step: e.step, label: AGENTS[e.step] || Fmt.words(e.step), status: 'running', startedAt: e.at, doneAt: null, tools: [], models: 0, blocked: [], answer: null }; run.steps.push(step); }
        else { const s = [...run.steps].reverse().find((x) => x.step === e.step && x.status === 'running'); if (s) { s.status = 'done'; s.doneAt = e.at; } }
        continue;
      }
      if (e.kind === 'cost') { out.cost = e; continue; }
      if (e.kind === 'number_check') { run.numberCheck = { passed: !!e.passed, problems: e.problems || [], at: e.at }; continue; }
      const s = (e.agent && [...run.steps].reverse().find((x) => x.step === (e.agent === 'refinance-monitor' ? 'monitor' : e.agent))) || step;
      if (!s) continue;
      if (e.kind === 'model_call') s.models += 1;
      else if (e.kind === 'tool_call') s.tools.push({ name: e.tool, args: e.arguments, at: e.at, seq: e.seq, status: 'running', result: undefined, error: null });
      else if (e.kind === 'tool_result') { const t = s.tools.find((x) => x.name === e.tool && x.status === 'running'); if (t) { t.status = 'ok'; t.result = e.result; t.doneAt = e.at; } }
      else if (e.kind === 'tool_error') { const t = s.tools.find((x) => x.name === e.tool && x.status === 'running'); if (t) { t.status = 'refused'; t.error = e.error; t.needs = e.needs || null; t.doneAt = e.at; } }
      else if (e.kind === 'blocked') s.blocked.push({ tool: e.tool || null, reasons: e.reasons || e.found || [] });
      else if (e.kind === 'answer') s.answer = { text: e.text, cost: e.cost };
    }
    return out;
  }

  /* ---------------------------------------------------------------- layout only: how wide a bar is (a share between 0 and 100) */
  function share(partText, wholeText) {
    const p = Number(partText), w = Number(wholeText);
    if (!Number.isFinite(p) || !Number.isFinite(w) || w <= 0) return '0.0';
    return (Math.round(Math.min(100, Math.max(0, (p / w) * 100)) * 10) / 10).toFixed(1);  /* a text such as "37.5", for a bar's width */
  }

  /* ---------------------------------------------------------------- the figures of one option, labelled (only the engine's text, formatted) */
  const FIELDS = [
    ['emi', 'EMI', 'money'], ['months', 'Months left', 'count'], ['end_date', 'Last EMI', 'date'], ['total_interest', 'Interest to pay', 'money'],
    ['extra_cost', 'Charges now', 'money'], ['total_cost', 'Total cost', 'money'], ['total_emi', 'All EMIs a month', 'money'], ['emi_share_pct', 'EMIs as a share of income', 'pct'],
    ['spare_money', 'Spare money a month', 'money'], ['affordability', 'Affordability', 'text'], ['stretches', 'Stretches the tenure', 'yesno'],
    ['prepaid', 'Put towards the loan', 'money'], ['charge', 'Prepayment charge', 'money'], ['interest_saved', 'Interest saved', 'money'], ['return_pct', 'Return a year, after the charge', 'pct'],
    ['closes_loan', 'Closes the loan', 'yesno'],
  ];
  function show(kind, value) {
    switch (kind) {
      case 'money': return Fmt.inr(value);
      case 'count': return Fmt.plain(value);
      case 'date': return Fmt.date(value);
      case 'pct': return Fmt.pct(value);
      case 'yesno': return value === true || value === 'true' ? 'Yes' : 'No';
      default: return Fmt.esc(Fmt.words(value));
    }
  }
  function figureRows(figures) {
    const f = figures || {};
    return FIELDS.filter(([key]) => f[key] !== undefined && f[key] !== null && typeof f[key] !== 'object').map(([key, label, kind]) => ({ key, label, value: f[key], text: show(kind, f[key]) }));
  }

  /* a change from the base case, written with its sign: "+₹3,136.13", "-28 months", "no change" */
  function signed(value, kind) {
    if (value === null || value === undefined || value === '') return '—';
    const s = String(value).trim();
    if (!Fmt.NUMBER.test(s)) return Fmt.esc(s);
    const zero = /^-?0+(\.0+)?$/.test(s);
    const neg = s.startsWith('-');
    const body = kind === 'months' ? Fmt.months(neg ? s.slice(1) : s) : Fmt.inr(neg ? s.slice(1) : s);
    if (zero) return 'no change';
    return (neg ? '-' : '+') + body;
  }

  /* ---------------------------------------------------------------- scenarios: the choices, and the "what if" rows */
  function splitScenarios(options) {
    const rows = options || [];
    const whatIf = rows.filter((o) => o.source === 'run_standard_scenarios' || o.source === 'run_custom_scenario');
    const choices = rows.filter((o) => !whatIf.includes(o));
    const base = whatIf.findIndex((o) => o.name === 'base case');
    if (base > 0) whatIf.unshift(whatIf.splice(base, 1)[0]);  /* the base case comes first */
    return { choices, whatIf };
  }

  /* ---------------------------------------------------------------- approval: what the person may do, and why not */
  function decisionState(c, extra) {
    const p = c.proposal;
    if (!p) return { mode: 'none', recommended: null, others: [], canApprove: false, why: 'There is nothing to decide yet.' };
    const decided = DECIDED.includes(c.state);
    return {
      mode: decided ? 'decided' : c.state === 'waiting_for_approval' ? 'waiting' : 'none',
      recommended: p.recommended, others: p.options.filter((o) => o !== p.recommended),
      canApprove: c.state === 'waiting_for_approval' && p.numbers_verified === true,
      why: p.numbers_verified === true ? '' : 'The numbers in this proposal were not verified against the engine, so it cannot be approved. It can only be rejected.',
    };
  }

  /* what a person must give for a handed-over case, as forms (each need names its own kind) */
  function needForms(c, extra) {
    const needs = (extra && extra.needs) || [];
    return needs.map((n) => ({ kind: n.kind, what: n.what, why: n.why, borrower_id: c.borrower_id, loan_id: c.loan_id }));
  }

  /* a tool result, written out exactly as the engine gave it (cut only if it is very long, and says so) */
  function prettyJson(value, limit) {
    const text = JSON.stringify(value, null, 2);
    const max = limit || 20000;
    return text.length > max ? { text: text.slice(0, max), cut: text.length - max } : { text, cut: 0 };
  }

  return { AGENTS, STATE_TEXT, STATE_TONE, BUSY, DECIDED, eventLabel, caseNav, isBusy, seconds, groupTrace, share, figureRows, signed, splitScenarios, decisionState, needForms, prettyJson };
});
