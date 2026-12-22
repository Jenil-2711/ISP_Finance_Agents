/* Try it (guideline 4): the eight demo cases on synthetic data. "Run it live" sends exactly the event in demo-cases/cases.json to the real API (after the
   person's own expected return, for the two bonus cases, as the Events screen does) and opens the live trace, where the real agents work. "See the
   recorded run" shows the run stored from the app (data/DC0x.json): its input, its steps and its output, read-only and labelled as recorded. */
(function (root) {
  'use strict';
  root.TryView = function create(env) {
    const F = root.Fmt, API = root.API, L = root.CaseLogic, esc = F.esc;
    const $ = (id) => document.getElementById(id);
    const IMG = { DC01: 'DC01-refinance', DC02: 'DC02-refinance', DC03: 'DC03-scenarios', DC04: 'DC04-scenarios', DC05: 'DC05-explanation', DC06: 'DC06-refinance', DC07: 'DC07-explanation', DC08: 'DC08-rules-LN00010' };
    let data = null;

    async function load() {
      if (data) return data;
      const res = await fetch('data/cases.json');
      if (!res.ok) throw new Error('The demo cases could not be loaded.');
      data = await res.json();
      return data;
    }

    async function show() {
      env.loading('the demo cases');
      const t0 = env.token();
      const d = await load();
      if (env.token() !== t0) return;
      env.show(`<h1>Try it</h1>
        <div class="synth" role="note"><strong>Synthetic data only.</strong> These borrowers and loans are synthetic. Never enter real account or loan details anywhere on this site.</div>
        <p class="lead">Eight cases our team built to show what LoanPilot does. <strong>Run it live</strong> starts the case through the real agents and the real calculation engine, and you watch every step. The agents stop at your approval; nothing moves money.</p>
        <div class="casecards">${d.cases.map((c) => `<article class="ccard" data-id="${esc(c.id)}">
            <img src="img/cards/${IMG[c.id]}-s.webp" alt="" loading="lazy">
            <div class="cbody"><div class="dc">${esc(c.id)} · borrower ${esc(c.borrower_id)}${c.loan_id ? ' · ' + esc(c.loan_id) : ''}</div>
              <h3>${esc(c.title)}</h3><p class="small muted">${esc(c.story)}</p><p class="key">${esc(c.should_conclude)}</p>
              ${c.person_gives && c.person_gives.investment_return_pct ? `<p class="small muted">The person's own figures: ${F.inr(c.person_gives.amount_inr)} and an expected return of ${F.pct(c.person_gives.investment_return_pct)} a year ${esc(c.person_gives.return_basis)}.</p>` : c.person_gives && c.person_gives.amount_inr ? `<p class="small muted">The person's own amount: ${F.inr(c.person_gives.amount_inr)}.</p>` : ''}
              <div class="row"><button class="go accent" data-live="${esc(c.id)}">Run it live</button><button class="go sec" data-rec="${esc(c.id)}">See the recorded run</button></div>
              <div class="err" role="alert" id="err-${esc(c.id)}"></div></div></article>`).join('')}</div>
        <div id="replay"></div>
        <div class="panel"><h2>Read a letter</h2><p>The Document Reader reads a sanction letter and quotes where each detail came from. Try the letter that hides an instruction aimed at the AI: it is stopped, and nothing reaches a decision.</p>
          <p><a class="go sec" href="#/upload" id="hidden-demo">Open the letter with a hidden instruction →</a></p></div>
        <p class="muted small">Every figure comes from the calculation engine. The agents stop at your approval; nothing moves money, applies for or switches a loan.</p>`);
      document.querySelectorAll('[data-live]').forEach((b) => { b.onclick = () => live(b.dataset.live, b); });
      document.querySelectorAll('[data-rec]').forEach((b) => { b.onclick = () => recorded(b.dataset.rec); });
      $('hidden-demo').onclick = () => { root.__uploadPreset = 'hidden-instruction'; };
    }

    async function live(id, btn) {
      const c = data.cases.find((x) => x.id === id), err = $('err-' + id);
      err.textContent = '';
      btn.disabled = true;
      try {
        const g = c.person_gives || {};
        if (g.investment_return_pct) await API.giveReturn({ borrower_id: c.borrower_id, annual_return_pct: g.investment_return_pct, return_basis: g.return_basis });
        const r = await API.startCase(c.event);
        root.Shell.setBorrower(c.borrower_id);
        if (c.loan_id) root.Shell.setLoan(c.loan_id);
        root.Shell.setCase(r.case_id);
        location.hash = `#/trace/${r.case_id}`;
      } catch (e) { err.textContent = e.message; btn.disabled = false; }
    }

    async function recorded(id) {
      const box = $('replay');
      box.innerHTML = '<p class="muted">Loading the recorded run…</p>';
      try {
        const res = await fetch(`data/${id}.json`);
        if (!res.ok) throw new Error('The recorded run could not be loaded.');
        const r = await res.json(), x = r.extra || {}, c = data.cases.find((k) => k.id === id);
        const ev = { event_type: r.event.event_type, loan_id: r.event.loan_id, detail: r.event.detail };
        const g = r.person_gives || {};
        box.innerHTML = `<div class="panel replay" id="replay-panel"><h2>Recorded run · ${esc(id)}: ${esc(r.title)}</h2>
          <p class="muted small">Stored from the app (${esc(r.mode === 'demo' ? 'the demo model, a scripted stand-in for the AI' : 'the live AI')}). Read-only: nothing here runs again. Every figure is the calculation engine's.</p>
          <div class="cols">
            <div><h3>Input</h3><ul><li>Borrower ${esc(r.event.borrower_id)}${r.event.loan_id ? ', loan ' + esc(r.event.loan_id) : ''}</li><li>${esc(L.eventLabel(ev))}</li>
              ${g.investment_return_pct ? `<li>The person's expected return: ${F.pct(g.investment_return_pct)} a year ${esc(g.return_basis)}</li>` : ''}</ul>
              <h3>The agents' route</h3><p>${(x.route || []).map((s) => `<span class="chip">${esc(L.AGENTS[s] || F.words(s))}</span>`).join(' → ')}</p></div>
            <div><h3>The steps</h3><ol>${(r.trace || []).map((t) => `<li>${esc(t.note || '')}${t.state && t.state.includes('->') ? ` <span class="muted small">(${esc(t.state)})</span>` : ''}</li>`).join('')}</ol></div>
            <div><h3>The output</h3><p><span class="badge warn">${esc(L.STATE_TEXT[r.state] || r.state)}</span></p><p>Recommended: <strong>${esc(x.recommended || (r.proposal && r.proposal.recommended) || '')}</strong></p>
              ${(x.paragraphs || []).map((p) => `<p class="small">${esc(p)}</p>`).join('')}
              <p class="muted small">${esc(x.estimate || '')}</p>
              <button class="go accent" data-live2="${esc(id)}">Run it live now</button></div>
          </div></div>`;
        box.querySelector('[data-live2]').onclick = (e) => live(id, e.currentTarget);
        $('replay-panel').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
        if (!c) throw new Error('Unknown case.');
      } catch (e) { box.innerHTML = `<div class="notice bad"><strong>That did not work.</strong> ${esc(e.message)}</div>`; }
    }

    return { show };
  };
})(window);
