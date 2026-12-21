/* Trust (guideline 5): how LoanPilot was tested, its accuracy, speed and cost, what it gets wrong, its controls and limits, and the disclaimer.
   Every figure here is a measured result from the repository, with its source; the live mode and today's usage come from /api/health. */
(function (root) {
  'use strict';
  root.TrustView = function create(env) {
    const F = root.Fmt, esc = F.esc;
    const VERDICTS = [  /* Agents/refinance-monitor/reports/batch-run.md: 1,483 open loans through the whole app */
      { label: 'Stay', count: 1054, color: '#cfcac4' },
      { label: 'Wait (a lock-in is still running)', count: 278, color: '#e7b765' },
      { label: 'Handed over: asks for the lender\'s fee', count: 129, color: '#9db7ff' },
      { label: 'Switch', count: 22, color: '#7fd4a8' },
    ];
    let field = null;

    async function show() {
      env.loading('the test results');
      let h = root.Shell.state.health;
      const t0 = env.token();
      try { h = await root.API.health(); } catch (e) { /* the page works without the live line */ }
      if (env.token() !== t0) return;
      const live = h ? (h.mode === 'live' ? `Live AI: ${esc(root.Shell.providerName(h))}${h.requests_per_day ? `, ${esc(h.requests_today)} of ${esc(h.requests_per_day)} free requests used today` : ''}.` : 'Demo mode right now: no AI is called, so nothing is spent.') : 'The server could not be reached just now.';
      env.show(`<p class="muted small" style="letter-spacing:.2em;text-transform:uppercase">Trust</p>
        <h1>A good demo is not enough. Here is the work.</h1>
        <p class="lead">Every figure on this page is a measured result from our repository, with the file it comes from. We also say plainly what LoanPilot gets wrong.</p>
        <h2 style="margin-top:28px">How we tested it</h2>
        <div class="stats">
          <div class="stat"><div class="big acc">1,371</div><p>automated tests, all passing: the engine, the rules, the guards, the five agents, the orchestrator, the backend, the screens' logic and the eight demo cases.</p><div class="src">pytest, 20 Dec 2026</div></div>
          <div class="stat"><div class="big">8 of 8</div><p>demo cases re-run end to end through the real app and compared with their stored records, every figure equal.</p><div class="src">tests/demo_cases, demo-cases/</div></div>
          <div class="stat"><div class="big">Reviewed</div><p>independently: the engine and skills, the Document Reader, the foundations, the tools, and each agent. Every finding was fixed with a test.</p><div class="src">docs/reviews/, Agents/*/reports/review.md</div></div>
        </div>
        <h2>Accuracy</h2>
        <div class="stats">
          <div class="stat"><div class="big acc">21,302</div><p>figures in 2,476 explanations, over all 1,483 loans and 1,000 borrowers, checked against the engine. None differ. 2,967 corrupted texts were each refused for the right reason.</p><div class="src">Agents/explainer/reports/accuracy-report.md</div></div>
          <div class="stat"><div class="big">960 of 960</div><p>details read correctly from the 60 sample sanction letters, and 307 of 307 difficult letters handed to a person instead of guessed.</p><div class="src">Agents/document-reader/reports/accuracy-report.md</div></div>
          <div class="stat"><div class="big">936 of 944</div><p>details read correctly from clean scans (957 of 960 from rough phone photos). No wrong value was ever shown as found.</p><div class="src">Agents/document-reader/scanned-letters/accuracy-report.md</div></div>
          <div class="stat"><div class="big">11,188</div><p>priced options across all 1,483 loans, each equal to the engine's own figure.</p><div class="src">Agents/scenario/reports/accuracy-report.md</div></div>
        </div>
        <h2>Speed, over every loan</h2>
        <div class="two" style="align-items:center">
          <div class="field3d" id="field"><div class="legend">${VERDICTS.map((v) => `<span><i style="background:${v.color}"></i>${esc(v.label)} ${F.plain(String(v.count))}</span>`).join('')}</div></div>
          <div><div class="stats" style="grid-template-columns:1fr 1fr">
            <div class="stat"><div class="big">1,483</div><p>open loans run through the whole app as "Should I switch lenders?"</p></div>
            <div class="stat"><div class="big">0</div><p>crashes, and no unexplained Switch or alert.</p></div>
            <div class="stat"><div class="big">44 ms</div><p>a case, the median (95th percentile 163 ms).</p></div>
            <div class="stat"><div class="big">94 s</div><p>for all 1,483 loans.</p></div></div>
            <p class="muted small">Each point on the left is one loan, coloured by its verdict. Agents/refinance-monitor/reports/batch-run.md (run on the demo model).</p></div>
        </div>
        <h2>Cost</h2>
        <div class="stats">
          <div class="stat"><div class="big">₹50</div><p>the most one case may spend on the AI, and <strong>₹500</strong> a day. A run stops at the cap and hands over.</p><div class="src">src/loanpilot/backend/app.py (D-055)</div></div>
          <div class="stat"><div class="big">₹0</div><p>on Google Gemini's free tier, our live AI. The limit there is 500 requests a day, shown in the footer and on each case's cost box.</p><div class="src">D-061</div></div>
          <div class="stat"><div class="big" style="font-size:22px;line-height:1.3">Right now</div><p>${live}</p><div class="src">/api/health</div></div>
        </div>
        <div class="two">
          <div class="panel"><h2>What it gets wrong, or cannot do</h2><ul class="limits">
            <li>The accuracy figures above were measured with a scripted stand-in for the AI, not the live model. A smoke test ran on Gemini; the full live runs are still to be measured.</li>
            <li>The loans, lenders and offers are synthetic. The rate news is real; the loans it is applied to are made up.</li>
            <li>A Negotiate verdict cannot be shown on this data: no loan's repricing passes the margin check.</li>
            <li>Dates are limited to days 1 to 28 of a month.</li>
            <li>GST at 18% rests on secondary sources until an official notification is checked.</li>
            <li>Scanned letters were measured on pictures made in code; real phone photos are harder, and handwriting is not read.</li>
            <li>No code can fully check that the AI's words are true; that is why the AI writes no figure, and you decide.</li></ul></div>
          <div class="panel"><h2>The controls, and the limits on what it can do</h2><ul class="limits">
            <li>Every tool is read-only; impossible results are refused before an agent sees them.</li>
            <li>The number check runs before any proposal reaches you.</li>
            <li>Names, PAN, Aadhaar, phone and account numbers are hidden before any AI reads anything.</li>
            <li>Hidden instructions in a letter, or in news, are stopped.</li>
            <li>Every failure hands over to you with a saved checkpoint; nothing is guessed.</li>
            <li>Cost caps per case and per day.</li>
            <li>Nothing happens without your approval. LoanPilot cannot move money, apply for, sign or switch a loan.</li></ul></div>
        </div>
        <div class="notice warn"><strong>Not financial advice.</strong> LoanPilot is an educational project. Every result is an estimate: confirm with your bank and a qualified adviser before you act. <a href="#/about">The full disclaimer and privacy note</a></div>`);
      if (field) field.dispose();
      field = null;
      const host = document.getElementById('field');
      const start = () => { if (root.Scene && root.Scene.ok && document.body.contains(host)) field = root.Scene.verdictField(host, VERDICTS); };
      if (root.Scene) start(); else addEventListener('scene-ready', start, { once: true });
    }
    function leave() { if (field) { field.dispose(); field = null; } }
    return { show, leave };
  };
})(window);
