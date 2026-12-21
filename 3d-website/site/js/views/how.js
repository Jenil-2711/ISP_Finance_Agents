/* How it works (guideline 3), written for someone outside finance: the task in plain words, the agents' route as a 3D ring that turns to each agent as you
   scroll (CSS 3D, like the sphere), the routes per event, the tools and data, where a person must approve, and the principle. */
(function (root) {
  'use strict';
  root.HowView = function create(env) {
    const esc = root.Fmt.esc;
    const NODES = [
      ['Agent 1', 'Document Reader', 'Reads your sanction letter, quotes the sentence each detail came from, and stops to ask when anything is missing. You confirm every value.'],
      ['Agent 2', 'Refinance Monitor', 'Watches the benchmark rate and real rate news, and answers Switch, Stay, Negotiate or Wait from the engine\'s checks.'],
      ['Agent 3', 'Scenario', 'Prices the what-ifs: keep the EMI or the end date, prepay or invest, a higher or lower rate. Every figure is the engine\'s.'],
      ['Agent 4', 'Planner', 'Recommends only the engine\'s first choice among the options it does not flag, and says what would change its mind.'],
      ['Agent 5', 'Explainer', 'Writes the explanation in plain words. Code fills in every figure; the AI never types a number.'],
      ['Code', 'Number check', 'Compares every figure in the explanation with the engine\'s own value. One mismatch and the text is rejected.'],
      ['You', 'Your approval', 'Approve, change or reject. Nothing happens until you decide, and LoanPilot cannot move money or switch a loan.'],
    ];
    let io = null;

    function show() {
      env.show(`<section class="how-hero">
          <p class="muted small" style="letter-spacing:.2em;text-transform:uppercase">How LoanPilot works</p>
          <h1>Your EMI is not the cost of your loan.</h1>
          <div class="big-lines"><p>When the rate, your income or the market changes, the right plan changes too.</p>
          <p>LoanPilot works out the new plan, and whether switching lenders really pays once every fee is counted.</p></div>
        </section>
        <div class="two" style="align-items:start">
          <div class="how-steps">${NODES.map((n, i) => `<div class="how-step" data-step="${i}"><div class="panel"><div class="muted small">${esc(n[0])}</div><h2>${esc(n[1])}</h2><p>${esc(n[2])}</p>
            ${i === 0 ? '<p class="small muted">Then it hands the confirmed details to the agents below. A letter with a hidden instruction for the AI is stopped here.</p>' : ''}
            ${i === 5 ? '<p class="small muted">After three rejected tries the case is handed to you with the engine\'s own figures as a plain table.</p>' : ''}</div></div>`).join('')}</div>
          <div class="ringstage" aria-hidden="true"><div class="ring" id="ring">${NODES.map((n, i) => `<div class="node${i === 6 ? ' you' : ''}" data-node="${i}"><div class="nk">${esc(n[0])}</div><h3>${esc(n[1])}</h3></div>`).join('')}</div></div>
        </div>
        <div class="panel routes"><h2>Which agents run, for each kind of event</h2>
          <div class="rt"><b>A rate change</b><span>Refinance Monitor</span><i>→</i><span>Scenario</span><i>→</i><span>Planner</span><i>→</i><span>Explainer</span><i>→</i><span>Number check</span><i>→</i><span class="you">You</span></div>
          <div class="rt"><b>A bonus, or an income change</b><span>Scenario</span><i>→</i><span>Planner</span><i>→</i><span>Explainer</span><i>→</i><span>Number check</span><i>→</i><span class="you">You</span></div>
          <div class="rt"><b>Should I switch lenders?</b><span>Refinance Monitor</span><i>→</i><span>Explainer</span><i>→</i><span>Number check</span><i>→</i><span class="you">You</span></div>
          <div class="rt"><b>Which loan first?</b><span>Planner</span><i>→</i><span>Explainer</span><i>→</i><span>Number check</span><i>→</i><span class="you">You</span></div>
          <div class="rt"><b>A sanction letter</b><span>Document Reader</span><i>→</i><span class="you">You confirm</span></div>
          <p class="muted small">The route is fixed in code for each event. If any step fails, the case stops and hands over to you with a saved checkpoint; it never guesses.</p></div>
        <div class="two">
          <div class="panel"><h2>The tools and the data</h2><ul>
            <li><strong>26 read-only tools</strong>: EMI, the month-by-month schedule, total cost, switching cost, break-even, the RBI rule checks and more. A tool can only read; none can write, pay or apply.</li>
            <li><strong>49 skills</strong>: the repeated tasks the agents follow step by step.</li>
            <li><strong>The calculation engine</strong>: exact decimal arithmetic, tested on every loan. Every number you see comes from it.</li>
            <li><strong>The data</strong>: 1,000 borrowers, 1,483 loans, 16 lenders and 216 offers, all synthetic; the real RBI repo-rate history as the benchmark.</li>
            <li><strong>The news search engine</strong>: reads 29 official and newspaper sources; code checks every number before the engine uses it.</li></ul></div>
          <div class="panel"><h2>Where a person must decide</h2><ul>
            <li>Nothing happens until you <strong>approve</strong>, <strong>change</strong> or <strong>reject</strong> the proposal.</li>
            <li>LoanPilot cannot move money, apply for a loan, sign anything or switch a lender. No part of it can.</li>
            <li>A value only you can give, such as the return you expect on invested money or your lender's fee, is <strong>asked for, never guessed</strong>.</li>
            <li>Your personal details are hidden before any AI reads anything.</li></ul>
            <p><a class="go sec" href="#/try">Try a case yourself →</a></p></div>
        </div>
        <p class="principle">The AI <em>reasons</em>. Code <em>enforces</em>. You <em>decide</em>.</p>`);
      const ring = document.getElementById('ring');
      const nodes = [...ring.querySelectorAll('.node')];
      const R = Math.min(330, Math.max(170, innerWidth * 0.2));
      nodes.forEach((n, i) => { const a = (i / nodes.length) * 360; n.style.transform = `rotateY(${a}deg) translateZ(${R}px)`; n.dataset.a = a; });
      const focus = (i) => {
        ring.style.transform = `rotateX(-8deg) rotateY(${-(i / nodes.length) * 360}deg)`;
        nodes.forEach((n, k) => { n.classList.toggle('on', k === i); n.style.opacity = k === i ? '1' : '0.42'; });
      };
      focus(0);
      if (io) io.disconnect();
      io = new IntersectionObserver((entries) => {
        entries.forEach((e) => { if (e.isIntersecting) focus(+e.target.dataset.step); });
      }, { rootMargin: '-45% 0px -45% 0px' });
      document.querySelectorAll('.how-step').forEach((s) => io.observe(s));
    }
    function leave() { if (io) { io.disconnect(); io = null; } }
    return { show, leave };
  };
})(window);
