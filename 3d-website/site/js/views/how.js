/* How it works (guideline 3), written for someone outside finance: the task in plain words, the agents' route as a 3D ring that turns to each agent as you
   scroll (CSS 3D, like the sphere), the routes per event, the tools and data, where a person must approve, and the principle. */
(function (root) {
  'use strict';
  root.HowView = function create(env) {
    const esc = root.Fmt.esc;
    /* each agent: who, name, the one-line job, what it reads, what it does step by step, and what it is never allowed to do */
    const NODES = [
      ['Agent 1', 'Document Reader', 'Reads your sanction letter and turns it into checked loan details.',
        'A PDF of your sanction letter, or up to 5 photos of its pages.',
        ['Finds the amount, rate, tenure, EMI date, charges and lock-in, and quotes the exact sentence each one came from.',
          'Marks anything missing or unclear and stops to ask you, instead of guessing.',
          'Checks the letter for hidden instructions aimed at the AI and stops the letter if it finds one.',
          'Shows you every value next to its sentence; you edit or confirm each one.'],
        'It never fills in a value the letter does not state, and nothing is saved until you confirm.'],
      ['Agent 2', 'Refinance Monitor', 'Watches the market and tells you whether switching lenders really pays.',
        'Your loan, the benchmark rate history, every current offer and real rate news from 29 sources.',
        ['Finds the benchmark changes that reach your loan and when your rate next resets.',
          'Scans every current offer, and checks the switching cost: fees, charges and GST.',
          'Works out the break-even month and the saving after every cost, with the calculation engine.',
          'Records one answer from the engine\'s checks: Switch, Stay, Negotiate with your lender, or Wait for the lock-in to end.'],
        'It cannot pick the answer itself: code derives it from the engine\'s checks, and the AI can only record it.'],
      ['Agent 3', 'Scenario', 'Prices every what-if when your rate, income or savings change.',
        'The event (a rate change, a bonus, a new income) and the values only you can give, such as the return you expect on invested money.',
        ['Runs the standard options: keep the EMI and change the tenure, keep the end date and change the EMI, or a mix.',
          'Compares prepaying with investing, at the return you give.',
          'Runs your own what-if: a different EMI, a rate move from a date, an income change.',
          'Builds the options table from the engine\'s results, never from the AI\'s words.'],
        'It writes no figures and no text of its own; a value only you can give is asked for, never assumed, not even zero.'],
      ['Agent 4', 'Planner', 'Chooses the plan: always the engine\'s first choice among the safe options.',
        'The Scenario agent\'s options, the engine\'s ranking and affordability check, and your goal (lowest total cost if you name none).',
        ['Leaves out every option the engine marks as stretched or not affordable, and says why.',
          'Records the engine\'s first choice among the rest, under your goal.',
          'Writes its reasons in words only, and says what would change its mind.',
          'With several loans, says which loan to pay down first, by the yearly return after charges.'],
        'It may not recommend anything but the engine\'s first choice, and if nothing is affordable it hands the case to you.'],
      ['Agent 5', 'Explainer', 'Explains the plan in plain words, with every figure filled in by code.',
        'The Planner\'s or the Refinance Monitor\'s result, and a list of slots, one per engine figure.',
        ['Writes short sentences with a slot for each figure, such as {your new EMI}.',
          'Code fills every slot with the engine\'s exact value and marks it as an engine figure.',
          'Adds what the plan assumes and what you should confirm with your bank.'],
        'It never types a number: any digit, number word or percent sign it writes is refused, and so are promises like "guaranteed".'],
      ['Code', 'Number check', 'Checks every figure in the explanation against the engine before you see it.',
        'The written explanation and the engine\'s own values.',
        ['Compares each figure, its unit and its source with the engine\'s value.',
          'One mismatch and the text is rejected and written again, up to three tries.',
          'After three failed tries, you get the engine\'s figures as a plain table instead.'],
        'No explanation reaches you, and nothing can be approved, unless every number in it passed.'],
      ['You', 'Your approval', 'You decide. Nothing happens until you do.',
        'The recommendation, the other options and the explanation, with every figure marked as the engine\'s.',
        ['Approve the recommended plan; it is saved as your new baseline.',
          'Or choose another option shown, or reject it, with your reason.',
          'Every decision is recorded with what was recommended and why.'],
        'LoanPilot cannot move money, apply for a loan, sign anything or switch a lender. No part of it can.'],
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
          <div class="how-steps">${NODES.map((n, i) => `<div class="how-step" data-step="${i}"><div class="panel agentbox"><div class="muted small">${esc(n[0])}</div><h2>${esc(n[1])}</h2><p class="job">${esc(n[2])}</p>
            <dl><dt>What it reads</dt><dd>${esc(n[3])}</dd><dt>What it does</dt><dd><ul>${n[4].map((x) => `<li>${esc(x)}</li>`).join('')}</ul></dd><dt>What it can never do</dt><dd class="never">${esc(n[5])}</dd></dl>
            ${i === 0 ? '<p class="small muted">Then it hands the confirmed details to the agents below. A letter with a hidden instruction for the AI is stopped here.</p>' : ''}
            ${i === 5 ? '<p class="small muted">After three rejected tries the case is handed to you with the engine\'s own figures as a plain table.</p>' : ''}</div></div>`).join('')}</div>
          <div class="ringstage" aria-hidden="true"><div class="ring" id="ring">${NODES.map((n, i) => `<div class="node${i === 6 ? ' you' : ''}" data-node="${i}"><div class="nk">${esc(n[0])}</div><h3>${esc(n[1])}</h3><p>${esc(n[2])}</p></div>`).join('')}</div></div>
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
