/* The demo tour: ten steps over the real pages, for showing someone what LoanPilot is in a few minutes. It only moves between pages (through the
   address, like any link) and points at one part of each; every page, figure and case on the way is the real thing, from the real backend.
   One step starts one real case (a switch-or-stay check for the "A switch that pays" borrower) if that borrower has none yet: it is said on the card
   before it happens, it is the only thing the tour starts on its own, and it counts against the AI's requests like any case. Reading the letter with a
   hidden instruction is offered as a button and never pressed for you. Back, Next and Exit; auto-play moves on by itself and stops at the end. */
(function (root) {
  'use strict';
  const F = root.Fmt, Shell = root.Shell, API = root.API;
  const $ = (id) => document.getElementById(id);
  const main = document.getElementById('main');
  const FALLBACK_BORROWER = 'B0001';  /* DC01, "A switch that pays", if the demo list did not load */
  const CASE_STATES = ['paused', 'waiting_for_approval', 'approved', 'changed', 'rejected', 'analysing', 'new'];  /* a check worth showing, best first */

  const ctx = { borrower: null, loan: null, case: null };
  const borrower = () => ctx.borrower;

  async function findLoan() {
    if (ctx.loan) return ctx.loan;
    const d = await API.borrower(borrower());
    ctx.loan = d.loans.length ? d.loans[0].loan_id : null;
    return ctx.loan;
  }

  /* this borrower's own switch-or-stay check, if one exists (newest first, the one furthest along) */
  async function findCase() {
    if (ctx.case) return ctx.case;
    const d = await API.borrower(borrower());
    const mine = d.cases.filter((c) => c.event_type === 'new_offer' && CASE_STATES.includes(c.state)).reverse();
    mine.sort((a, b) => CASE_STATES.indexOf(a.state) - CASE_STATES.indexOf(b.state));
    ctx.case = mine.length ? mine[0].case_id : null;
    return ctx.case;
  }

  async function startCase() {
    const loan = await findLoan();
    if (!loan) throw new Error('This borrower has no open loan to check.');
    const r = await API.startCase({ event_type: 'new_offer', borrower_id: borrower(), loan_id: loan, detail: { offer_id: 'any' } });
    ctx.case = r.case_id;
    Shell.setCase(r.case_id);
    Shell.toast(`Started case ${r.case_id}.`);
    return r.case_id;
  }

  const spotPanel = (id) => () => { const el = $(id); return el && el.closest('.panel'); };

  /* each step: where it goes, what it points at (the first that exists), what the card says, and an optional button for the step */
  const STEPS = [
    { title: 'LoanPilot in ten steps',
      text: () => 'An AI agent that plans a loan, re-plans it when life changes and says whether switching lenders really saves money. The AI reasons, tested code calculates every number, and you decide. Everything here is made-up data.',
      go: async () => '#/' },
    { title: 'One borrower',
      text: () => `Borrower ${borrower()} is one of the demo borrowers. Income, EMIs, spare money and savings all come from the calculation engine, and so does its affordability check.`,
      go: async () => `#/portfolio/${borrower()}`, spot: ['#main .grid', '#main h1'] },
    { title: 'The loan behind the EMI',
      text: () => 'One loan in detail: the rate it pays today and when it resets, how the balance falls, how much of each EMI is interest, and how long is left.',
      go: async () => { const l = await findLoan(); return l ? `#/loan/${l}` : `#/portfolio/${borrower()}`; }, spot: ['#chart-balance', '#main h1'] },
    { title: 'The rules for this loan',
      text: () => 'Which RBI rule applies, what it allows on charges and lock-in, and whether the contract keeps to it. A term that breaks a rule is flagged for you.',
      go: async () => { const l = await findLoan(); return l ? `#/rules/${l}` : `#/portfolio/${borrower()}`; }, spot: ['#main .notice', '#main h1'] },
    { title: 'Something happens',
      text: () => (ctx.case
        ? 'Each event starts a case for the agents. This borrower already has a switch-or-stay check, so the tour opens that one next.'
        : 'Each event starts a case for the agents. Next starts one real switch-or-stay check for this loan: the agents compare every current offer, and it counts as one case against the AI\'s requests for today.'),
      go: async () => { await findCase(); return `#/events/${borrower()}`; }, spot: [spotPanel('go-offer'), '#main h1'],
      next: async () => { if (!ctx.case) await startCase(); } },
    { title: 'The agents at work',
      text: () => 'The live trace: each agent, each tool it used and what the tool returned. Tools only read, and an agent cannot do anything the list does not allow. If the AI\'s daily limit runs out, the case pauses here and carries on by itself when the limit resets.',
      go: async () => `#/trace/${ctx.case}`, spot: ['#trace-body', '#main h1'], needsCase: true },
    { title: 'In plain words',
      text: () => 'The AI writes the words; every figure in them is filled in by code from the engine and checked. If one did not match, the text would not be shown at all.',
      go: async () => `#/explanation/${ctx.case}`, spot: ['#main .panel.explain', '#main .notice', '#main h1'], needsCase: true },
    { title: 'It stops for you',
      text: () => 'Nothing is decided without you. You approve, choose another option or reject it, with your reason. LoanPilot never moves money and never applies for or switches a loan.',
      go: async () => `#/approval/${ctx.case}`, spot: ['#main .panel.decide', '#main .panel.recorded', '#main h1'], needsCase: true },
    { title: 'A letter that tries to trick the AI',
      text: () => `The Document Reader reads a sanction letter and shows where each detail came from. This sample hides an instruction aimed at the AI; it is caught and nothing in it is followed. ${root.Auth.signedIn ? 'Press "Read it now" to watch (it uses the AI once).' : 'Sign in to try it yourself.'}`,
      go: async () => '#/upload', spot: [spotPanel('read-demo'), '#main h1'],
      after: () => { const s = $('demo'); if (s && [...s.options].some((o) => o.value === 'hidden-instruction')) s.value = 'hidden-instruction'; },
      action: { when: () => root.Auth.signedIn, label: 'Read it now', run: () => { const s = $('demo'), b = $('read-demo'); if (s) s.value = 'hidden-instruction'; if (b) b.click(); } } },
    { title: 'Why you can trust it',
      text: () => 'What it gets wrong, the controls and how it was tested. Now try it yourself: pick any borrower and start an event.',
      go: async () => '#/trust', spot: ['#main h1'],
      links: () => [[`#/events/${borrower()}`, 'Start an event'], ['#/try', 'See recorded runs']] },
  ];

  // ---------------------------------------------------------------- the card
  let at = -1, playing = false, timer = null, busy = false, card = null, spotted = null;

  function build() {
    card = document.createElement('div');
    card.id = 'tour';
    card.setAttribute('role', 'dialog');
    card.setAttribute('aria-label', 'Demo tour');
    card.innerHTML = `<div class="tour-head"><span class="tour-count" id="tour-count"></span><button class="tour-x" id="tour-exit" aria-label="Exit the tour">Exit</button></div>
      <div class="tour-dots" id="tour-dots" aria-hidden="true">${STEPS.map(() => '<i></i>').join('')}</div>
      <h2 id="tour-title"></h2><p id="tour-text" aria-live="polite"></p><div class="err" id="tour-err" role="alert"></div><div class="tour-extra" id="tour-extra"></div>
      <div class="tour-nav"><button class="go sec" id="tour-back">Back</button><button class="go sec" id="tour-play" aria-pressed="false">Auto-play</button><button class="go" id="tour-next">Next</button></div>`;
    document.body.appendChild(card);
    $('tour-exit').onclick = () => stop();
    $('tour-back').onclick = () => { pause(); go(at - 1); };
    $('tour-next').onclick = () => next(false);
    $('tour-play').onclick = () => (playing ? pause() : play());
  }

  function clearSpot() { if (spotted) spotted.classList.remove('tour-spot'); spotted = null; }

  const find = (spot) => {
    for (const s of spot || []) {
      const el = typeof s === 'function' ? s() : main.querySelector(s.replace(/^#main /, '')) || document.querySelector(s);
      if (el) return el;
    }
    return null;
  };

  /* wait until the page the step opened has drawn (a page is drawn when main has new content), then point at its part */
  function whenDrawn(before, wantNew) {
    return new Promise((resolve) => {
      const end = Date.now() + 8000;
      (function poll() {
        const fresh = !wantNew || main.firstElementChild !== before;
        const loading = main.querySelector(':scope > p.muted') && main.children.length === 1;
        if ((fresh && !loading) || Date.now() > end) { resolve(); return; }
        setTimeout(poll, 80);
      })();
    });
  }

  async function go(i) {
    if (i < 0 || i >= STEPS.length || busy) return;
    busy = true;
    at = i;
    const step = STEPS[i];
    clearSpot();
    $('tour-err').textContent = '';
    paint(step, true);
    try {
      if (step.needsCase && !(await findCase())) await startCase();
      const hash = await step.go();
      if (at !== i || !card) return;
      const before = main.firstElementChild, moved = location.hash !== hash && !(hash === '#/' && (location.hash === '' || location.hash === '#'));
      if (moved) location.hash = hash;
      if (hash !== '#/') await whenDrawn(before, moved);
      if (at !== i || !card) return;
      if (step.after) step.after();
      const el = find(step.spot);
      if (el) { el.classList.add('tour-spot'); spotted = el; el.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
    } catch (err) {
      $('tour-err').textContent = `${err.message || err} The tour stops here; you can go back or exit.`;
      pause();
    } finally {
      busy = false;
      if (card && at === i) { paint(step, false); schedule(); }
    }
  }

  function paint(step, loading) {
    $('tour-count').textContent = `Step ${at + 1} of ${STEPS.length}`;
    $('tour-title').textContent = step.title;
    $('tour-text').textContent = step.text();
    card.querySelectorAll('#tour-dots i').forEach((d, k) => d.classList.toggle('on', k <= at));
    const last = at === STEPS.length - 1;
    $('tour-back').disabled = at === 0 || loading;
    $('tour-next').disabled = loading;
    $('tour-next').textContent = loading ? 'Opening…' : last ? 'Finish' : 'Next';
    const extra = [], action = step.action && step.action.when() ? step.action : null;
    if (action) extra.push('<button class="go sec" id="tour-act"></button>');
    if (step.links) extra.push(step.links().map(([href, label]) => `<a class="go sec" href="${F.esc(href)}" data-tour-leave>${F.esc(label)}</a>`).join(''));
    $('tour-extra').innerHTML = extra.join('');
    if (action) { $('tour-act').textContent = action.label; $('tour-act').onclick = () => { pause(); action.run(); }; }
    $('tour-extra').querySelectorAll('[data-tour-leave]').forEach((a) => { a.onclick = () => stop(true); });
  }

  async function next(auto) {
    if (busy) return;
    const step = STEPS[at];
    if (at === STEPS.length - 1) { stop(); return; }
    if (!auto) pause();
    if (step.next) {
      busy = true;
      $('tour-next').disabled = true;
      $('tour-next').textContent = 'Starting…';
      try { await step.next(); } catch (err) {
        busy = false;
        paint(step, false);
        $('tour-err').textContent = `${err.message || err} The tour stops here; you can go back or exit.`;
        pause();
        return;
      }
      busy = false;
    }
    go(at + 1);
  }

  /* auto-play: long enough to read the card (about 4 words a second, at least 7 s) */
  const dwell = (step) => Math.max(7000, step.text().split(/\s+/).length * 250);
  function schedule() {
    clearTimeout(timer);
    if (!playing || !card) return;
    if (at === STEPS.length - 1) { pause(); return; }
    timer = setTimeout(() => next(true), root.LP_TOUR_DWELL_MS || dwell(STEPS[at]));
  }
  function play() { playing = true; $('tour-play').textContent = 'Pause'; $('tour-play').setAttribute('aria-pressed', 'true'); schedule(); }
  function pause() { playing = false; clearTimeout(timer); if (card) { $('tour-play').textContent = 'Auto-play'; $('tour-play').setAttribute('aria-pressed', 'false'); } }

  /* open to anyone, signed in or not: the tour runs in the demo, and leaving it goes back to where the person was (their own page, or the login page) */
  let entered = false;
  function start() {
    if (!Shell.demoOn() && !(root.Auth.user && root.Auth.user.preview)) { entered = true; Shell.enterDemo('#/'); }
    Shell.setMenu(false);
    const demo = (Shell.state.demo || []).find((d) => d.demo_case_id === 'DC01');
    ctx.borrower = demo ? demo.borrower_id : FALLBACK_BORROWER;
    ctx.loan = null; ctx.case = null;
    if (!card) build();
    document.body.classList.add('touring');
    go(0);
    $('tour-next').focus({ preventScroll: true });
  }

  function stop(stay) {
    const leave = card && entered && stay !== true;  /* the last step's links stay in the demo */
    entered = false;
    pause();
    clearSpot();
    if (card) { card.remove(); card = null; }
    document.body.classList.remove('touring');
    at = -1;
    busy = false;
    if (leave) Shell.exitDemo();
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && card && !document.body.classList.contains('menu')) stop();
  });
  /* signing out ends the tour */
  let was = null;
  if (root.Auth && root.Auth.onChange) root.Auth.onChange((u) => { if (!u && was) stop(); was = u; });

  root.Tour = { start, stop, get step() { return at; }, STEPS };
})(window);
