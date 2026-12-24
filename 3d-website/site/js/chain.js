/* The chain of agents, drawn as one line of steps: from the letter to the person's approval (D-087). It only shows what really happened: a step lights up
   from the case's own trace, and the Document Reader's from the letter the person confirmed. Used by the Upload page and the live trace. */
(function (root) {
  'use strict';
  const F = root.Fmt, L = root.CaseLogic;
  const READER = 'document_reader';
  const NAMES = { [READER]: 'Document Reader', monitor: 'Refinance Monitor', scenario: 'Scenario agent', planner: 'Planner', explainer: 'Explainer', number_check: 'Number check', approval: 'You approve' };
  const DOES = { [READER]: 'reads your letter', monitor: 'checks what changed', scenario: 'prices the options', planner: 'picks the best one', explainer: 'says it in plain words', number_check: 'checks every figure', approval: 'nothing happens without you' };
  /* the steps each kind of case goes through (src/loanpilot/workflow/orchestrator.py) */
  const ROUTES = { rate_change: ['monitor', 'scenario', 'planner', 'explainer'], income_change: ['scenario', 'planner', 'explainer'], bonus: ['scenario', 'planner', 'explainer'], new_offer: ['monitor', 'explainer'] };
  const FULL = [READER, ...ROUTES.rate_change, 'number_check', 'approval'];
  const SAYS = { done: 'done', running: 'working…', stopped: 'stopped', paused: 'paused', waiting: 'your turn', todo: '' };

  function html(steps) {
    return `<ol class="chain" aria-label="The agents, in order">${steps.map((s) => {
      const inner = `<span class="cdot" aria-hidden="true"></span><b>${F.esc(NAMES[s.key])}</b><span class="csay">${F.esc(SAYS[s.state] || DOES[s.key])}</span>`;
      return `<li class="${s.state}">${s.href ? `<a href="${F.esc(s.href)}">${inner}</a>` : inner}</li>`;
    }).join('')}</ol>`;
  }

  /* on the Upload page: only the Document Reader has anything to do yet */
  const reading = (state) => html(FULL.map((key) => ({ key, state: key === READER ? state : 'todo' })));

  /* for a case: `g` is the grouped trace, `letter` the letter this loan came from (null for a demo loan, which has none) */
  function forCase(c, g, letter) {
    const route = c.event_type === 'borrower_question' ? ((c.detail || {}).topic === 'refinance' ? ROUTES.new_offer : ['planner', 'explainer']) : ROUTES[c.event_type];
    if (!route) return '';
    const run = g.runs[g.runs.length - 1], decided = L.DECIDED.includes(c.state);
    const state = (key) => {
      if (key === 'number_check') return run && run.numberCheck ? (run.numberCheck.passed ? 'done' : 'stopped') : 'todo';
      const s = run && [...run.steps].reverse().find((x) => x.step === key);
      return s ? s.status : 'todo';
    };
    const steps = [...(letter ? [{ key: READER, state: 'done' }] : []), ...[...route, 'number_check'].map((key) => ({ key, state: state(key) }))];
    const waiting = c.state === 'waiting_for_approval';
    steps.push({ key: 'approval', state: decided ? 'done' : waiting ? 'waiting' : 'todo', href: waiting || decided ? `#/approval/${c.case_id}` : '' });
    return html(steps);
  }

  /* the Document Reader's own card on the trace: what it read, from the letter the person confirmed */
  const LABELS = [['lender', 'Lender'], ['loan_type', 'Loan type'], ['amount', 'Amount'], ['rate_type', 'Rate type'], ['benchmark', 'Benchmark'], ['rate', 'Spread or fixed rate'], ['tenure', 'Tenure'], ['reset', 'Rate reset'],
    ['sanction_date', 'Sanctioned'], ['first_emi_date', 'First EMI'], ['processing_fee', 'Processing fee'], ['part_prepayment_charge', 'Part-prepayment charge'], ['foreclosure_charge', 'Foreclosure charge'], ['lock_in', 'Lock-in']];
  const UNIT = { amount: (v) => F.inr(v), processing_fee: (v) => F.inr(v), rate: (v) => `${v}%`, part_prepayment_charge: (v) => `${v}%`, foreclosure_charge: (v) => `${v}%`, tenure: (v) => `${v} months`, reset: (v) => `every ${v} months`, lock_in: (v) => `${v} months`,
    sanction_date: (v) => F.date(v), first_emi_date: (v) => F.date(v), loan_type: (v) => F.words(v), rate_type: (v) => F.words(v), benchmark: (v) => F.words(v) };
  function readerCard(letter) {
    const t = letter.terms || {}, r = letter.reader, rows = LABELS.filter(([k]) => t[k]);
    return `<div class="stepcard done readercard"><div class="stephead"><span class="stepn">1</span><strong>Document Reader</strong><span class="chip ok">done</span>
        <span class="muted small">${r ? `${F.esc(r.read)} details read from your letter${Number(r.changed) ? `, ${F.esc(r.changed)} typed or changed by you` : ''}` : 'read your letter'} · you confirmed them</span></div>
      <dl class="readfacts">${rows.map(([k, label]) => `<div><dt>${F.esc(label)}</dt><dd>${F.esc(UNIT[k] ? UNIT[k](t[k]) : t[k])}</dd></div>`).join('')}</dl></div>`;
  }

  root.Chain = { reading, forCase, readerCard };
})(window);
