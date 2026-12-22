/* The portfolio sphere (home): the approved reference's archive (3d-website/recreation/index.html), with LoanPilot's content.
   21 cards on a Fibonacci sphere, each a real screen from one of the 8 demo borrowers' cases; drag to rotate (momentum, ±32° pitch), scroll 16vh to move
   closer, a flat grid, and a lightbox that grows from the card and shows that borrower's portfolio, live from the API (/api/borrowers/{id}).
   The headline sits on the sphere's origin and is counter-rotated every frame, exactly as in the reference.
   What floats depends on who is looking (D-070): a signed-in person's own cases and confirmed letters come first (the rest of the sphere is filled
   with what LoanPilot can do); someone signed in with nothing of their own yet sees that general sphere; the demo screens float in demo mode. */
(function (root) {
  'use strict';
  const F = root.Fmt;
  const CARDS = [
    ['DC01-refinance', 'DC01', 'refinance'], ['DC01-explanation', 'DC01', 'explanation'], ['DC01-approval', 'DC01', 'approval'],
    ['DC02-refinance', 'DC02', 'refinance'], ['DC02-explanation', 'DC02', 'explanation'],
    ['DC03-scenarios', 'DC03', 'scenarios'], ['DC03-explanation', 'DC03', 'explanation'], ['DC03-rules-LN00003', 'DC03', 'rules'],
    ['DC04-scenarios', 'DC04', 'scenarios'], ['DC04-explanation', 'DC04', 'explanation'], ['DC04-approval', 'DC04', 'approval'],
    ['DC05-scenarios', 'DC05', 'scenarios'], ['DC05-explanation', 'DC05', 'explanation'],
    ['DC06-refinance', 'DC06', 'refinance'], ['DC06-explanation', 'DC06', 'explanation'],
    ['DC07-explanation', 'DC07', 'explanation'], ['DC07-rules-LN00009', 'DC07', 'rules'], ['DC07-approval', 'DC07', 'approval'],
    ['DC08-rules-LN00010', 'DC08', 'rules'], ['DC05-trace-tall', 'DC05', 'trace', true], ['DC08-explanation', 'DC08', 'explanation'],
  ].map(([file, dc, screen, tall]) => ({ file, dc, screen, tall: !!tall, borrower: 'B000' + dc.slice(3) }));
  const SCREEN = { refinance: 'the refinance verdict', explanation: 'the explanation', approval: 'the approval', scenarios: 'the scenarios', rules: 'the rules panel', trace: 'the live trace' };
  const STORY = ['The rate rose on 4 December.', 'The EMI stayed the same.', 'LoanPilot found 171 months left, not 162.'];  /* DC05: the engine's own figures (demo-cases/DC05) */
  /* the general sphere: what LoanPilot can do, each card opening that part of the site */
  const GENERAL = [
    ['Start a case', 'Should I switch lenders?', 'Every current offer checked: Switch, Stay, Negotiate or Wait.', '#/events'],
    ['Start a case', 'A rate change', 'What a benchmark move does to your EMI and your end date.', '#/events'],
    ['Start a case', 'A bonus: prepay or invest?', 'Paying down the loan against investing, at the return you give.', '#/events'],
    ['Start a case', 'Income changed', 'Every loan re-planned around your new monthly income.', '#/events'],
    ['Start a case', 'Which loan first?', 'With several loans, which one to pay down first.', '#/events'],
    ['Your papers', 'Upload your sanction letter', 'Each detail shown with the sentence it came from.', '#/upload'],
    ['Agent 1', 'Document Reader', 'Reads your letter and stops to ask when anything is missing.', '#/how'],
    ['Agent 2', 'Refinance Monitor', 'Watches the rates and the news, and checks if switching pays.', '#/how'],
    ['Agent 3', 'Scenario', 'Prices every what-if with the calculation engine.', '#/how'],
    ['Agent 4', 'Planner', 'Picks the engine\'s first choice among the safe options.', '#/how'],
    ['Agent 5', 'Explainer', 'Plain words; code fills in every figure.', '#/how'],
    ['Code', 'Number check', 'One wrong figure and the explanation is rejected.', '#/how'],
    ['You', 'You decide', 'Nothing happens until you approve, change or reject.', '#/how'],
    ['The data', '1,000 borrowers', '1,483 synthetic loans from 16 lenders.', '#/trust'],
    ['The news', '29 news sources', 'Real rate news, checked by code before it is used.', '#/trust'],
    ['The tools', '26 read-only tools', 'None can write, pay, apply or switch.', '#/how'],
    ['The engine', 'Every figure from tested code', 'Exact decimal arithmetic, tested on every loan.', '#/trust'],
    ['Try it', 'The 8 demo cases', 'Run them live, or read the recorded runs.', '#/try'],
    ['Trust', 'How we tested it', 'What it gets wrong, and the controls.', '#/trust'],
    ['The daily limit', 'Pauses, never guesses', 'At the AI\'s limit a case waits and carries on by itself.', '#/how'],
    ['Privacy', 'Your details stay hidden', 'Names and numbers are masked before any AI reads anything.', '#/about'],
  ].map(([kicker, title, line, href]) => ({ kicker, title, line, href }));
  const EVENT_TITLE = { new_offer: 'Should I switch lenders?', rate_change: 'A rate change', bonus: 'A bonus: prepay or invest?', income_change: 'Income changed',
    borrower_question: 'A question about your loans', sanction_letter: 'A sanction letter' };
  let tiles = null, storyLines = STORY, shown = 'demo';

  const N = CARDS.length;
  const doc = document.documentElement, body = document.body;
  const $ = (s) => document.querySelector(s);
  let stage, world, orb, headline, gridRows, gridBtn, lit, plate;
  const cards = [], gridFigs = [];
  const coarse = matchMedia('(pointer:coarse)');
  const small = () => innerWidth < 700;

  // ---------------------------------------------------------------- build
  function build() {
    stage = $('#stage'); world = $('#world'); orb = $('#orb'); headline = $('#headline');
    gridRows = $('#grid .rows'); gridBtn = $('#gridBtn'); lit = $('#lit'); plate = $('#plate');
    const GA = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < N; i++) {
      const y = 1 - (i / (N - 1)) * 2, rad = Math.sqrt(Math.max(0, 1 - y * y)), theta = i * GA;
      const x = Math.cos(theta) * rad, z = Math.sin(theta) * rad;
      const lat = Math.asin(y) * 180 / Math.PI, lon = Math.atan2(x, z) * 180 / Math.PI;
      const c = CARDS[i];
      const label = `${c.borrower} · ${root.Shell.DEMO[c.dc]} (${SCREEN[c.screen]})`;
      const el = document.createElement('div');
      el.className = 'card3' + (c.tall ? ' tall' : '');
      el.dataset.idx = i;
      el.tabIndex = 0;
      el.setAttribute('role', 'button');
      el.setAttribute('aria-label', `Open borrower ${label}`);
      const fig = document.createElement('figure');
      const img = document.createElement('img');
      img.alt = '';
      img.decoding = 'async';
      img.draggable = false;
      img.addEventListener('load', () => img.classList.add('in'));
      fig.appendChild(img); el.appendChild(fig); orb.appendChild(el);
      cards.push({ el, img, x, y, z, lat, lon, tall: c.tall, op: -1, d: -1 });

      const gf = document.createElement('figure');
      gf.dataset.idx = i; gf.tabIndex = 0; gf.setAttribute('role', 'button'); gf.setAttribute('aria-label', `Open borrower ${label}`);
      const gi = document.createElement('img'); gi.alt = ''; gi.decoding = 'async'; gi.loading = 'lazy';
      const cap = document.createElement('figcaption');
      cap.innerHTML = `${F.esc(c.borrower)} · ${F.esc(root.Shell.DEMO[c.dc])}<small>${F.esc(c.dc)} · ${F.esc(SCREEN[c.screen])}</small>`;
      gf.append(gi, cap); gridRows.appendChild(gf); gridFigs.push({ el: gf, img: gi });
    }
    layout(true);
    addEventListener('resize', () => layout(false));
    addEventListener('orientationchange', () => setTimeout(() => layout(true), 220));
    if (root.visualViewport) { visualViewport.addEventListener('resize', () => layout(false)); visualViewport.addEventListener('scroll', () => layout(false)); }
    wire();
    frame();
    (function loop() { if (body.classList.contains('home')) frame(); requestAnimationFrame(loop); })();
  }

  /* load the 21 card images (smaller files on phones); onEach is told each one, for the splash's loading bar */
  function load(onEach) {
    const suffix = small() ? '-s' : '';
    return Promise.all(CARDS.map((c, i) => new Promise((done) => {
      const src = `img/cards/${c.file}${suffix}.webp`;
      const probe = new Image();
      probe.onload = probe.onerror = () => { cards[i].img.src = src; gridFigs[i].img.src = src; if (onEach) onEach(); done(); };
      probe.src = src;
    })));
  }

  // ---------------------------------------------------------------- layout (the reference's numbers)
  let R = 300, persp = 1150, lastW = 0, lastH = 0;
  function layout(force) {
    const w = innerWidth, h = innerHeight;
    if (!force && Math.abs(w - lastW) < 20 && Math.abs(h - lastH) < 20) return;
    lastW = w; lastH = h;
    const hr = w <= 380 ? 0.38 : w <= 640 ? 0.42 : 0.46;
    const wr = w <= 380 ? 0.48 : w <= 640 ? 0.52 : 0.58;
    const floor = w <= 380 ? 108 : w <= 640 ? 120 : 155;
    R = Math.max(floor, Math.min(480, h * hr, w * wr));
    const scale = w <= 380 ? 0.44 : w <= 640 ? 0.46 : 0.47;
    const cw = Math.round(Math.max(72, R * scale));
    persp = w <= 380 ? 620 : w <= 640 ? 760 : w <= 900 ? 920 : 1150;
    doc.style.setProperty('--persp', persp + 'px');
    for (const c of cards) {
      const st = c.el.style;
      st.width = cw + 'px';
      st.marginLeft = (-cw / 2) + 'px';
      if (c.tall) { st.height = (cw * 1.25) + 'px'; st.marginTop = (cw * -0.625) + 'px'; }
      else { st.height = (cw / 1.5) + 'px'; st.marginTop = (-cw / 3) + 'px'; }
      st.transform = `translate3d(${c.x * R}px, ${-c.y * R}px, ${c.z * R}px) rotateY(${c.lon}deg) rotateX(${c.lat}deg)`;
    }
  }

  // ---------------------------------------------------------------- the camera loop
  let spin = 0, tilt = -4, camZ = 0, dragX = 0, dragY = 0, velX = 0, velY = 0, focused = -1, dragging = false, deep = false;
  const PITCH = 32;
  const clampPitch = () => { dragY = Math.max(-PITCH - tilt, Math.min(PITCH - tilt, dragY)); };
  function frame() {
    const isLit = focused >= 0;
    if (!dragging && !isLit) {
      dragX += velX; dragY += velY; velX *= 0.94; velY *= 0.94;
      if (Math.abs(velX) < 0.002) velX = 0;
      if (Math.abs(velY) < 0.002) velY = 0;
      clampPitch();
    }
    const p = body.classList.contains('home') ? Math.max(0, Math.min(1, scrollY / (innerHeight * 0.16))) : 0;
    camZ += (p * Math.min(64, R * 0.12) - camZ) * 0.075;
    const sx = tilt + dragY, sy = spin + dragX;
    world.style.transform = `translateZ(${camZ}px) rotateY(${sy}deg) rotateX(${sx}deg)`;
    headline.style.transform = `rotateX(${-sx}deg) rotateY(${-sy}deg) translateZ(${R * 0.62}px)`;
    headline.style.opacity = String(Math.max(0, 1 - p * 0.55));
    const wantDeep = p > 0.35;
    if (wantDeep !== deep) { deep = wantDeep; body.classList.toggle('deep', deep); }
    const ax = sx * Math.PI / 180, ay = sy * Math.PI / 180;
    const cX = Math.cos(ax), sX = Math.sin(ax), cY = Math.cos(ay), sY = Math.sin(ay);
    const shade = 1 - Math.min(1, p * 1.6), near = persp * 0.66;
    for (let i = 0; i < N; i++) {
      const c = cards[i];
      const zf = -c.x * sY + ((-c.y) * sX + c.z * cX) * cY;
      c.zf = zf;
      const base = 0.14 + 0.86 * Math.pow((zf + 1) / 2, 0.85);
      let dim = shade * (1 - base), fade = 1;
      const absZ = zf * R + camZ;
      if (absZ > near) fade = Math.max(0, 1 - (absZ - near) / 190);
      if (isLit) { dim = Math.min(1, dim + 0.78); if (i === focused) fade = 0; }
      const op = Math.round(fade * 1000) / 1000, d = Math.round(dim * 1000) / 1000;
      if (op !== c.op) { c.op = op; c.el.style.opacity = op; }
      if (d !== c.d) { c.d = d; c.el.style.setProperty('--d', d); }
      const back = zf < 0.15;  /* behind the sphere, or edge-on at its rim and poles */
      if (back !== c.back) { c.back = back; c.el.classList.toggle('back', back); }
    }
  }

  // ---------------------------------------------------------------- input: drag, keys, scroll, grid
  function wire() {
    addEventListener('scroll', () => { if (!body.classList.contains('home')) return; const max = innerHeight * 0.16; if (scrollY > max) scrollTo(0, max); }, { passive: true });
    let drag = null;
    stage.addEventListener('pointerdown', (e) => {
      if (focused >= 0 || body.classList.contains('lit')) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      const card = e.target.closest('.card3');
      drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, t: performance.now(), card, active: false };
      if (e.pointerType !== 'touch') { drag.active = true; dragging = true; velX = velY = 0; try { stage.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ } }
    });
    stage.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.active) {
        const tx = e.clientX - drag.x0, ty = e.clientY - drag.y0;
        if (Math.hypot(tx, ty) < 10) return;
        if (Math.abs(ty) > Math.abs(tx) * 1.15) { drag = null; return; }  /* a vertical swipe scrolls the page */
        drag.active = true; dragging = true; velX = velY = 0;
        try { stage.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      }
      drag.x = e.clientX; drag.y = e.clientY; drag.t = performance.now();
      const ix = dx * 0.13, iy = -dy * 0.13;
      dragX += ix; dragY += iy; clampPitch(); velX = ix; velY = iy;
    });
    const end = (e, cancelled) => {
      if (!drag || e.pointerId !== drag.id) return;
      const d = drag; drag = null; dragging = false;
      if (performance.now() - d.t > 90) { velX = 0; velY = 0; }
      try { stage.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      if (cancelled) return;
      const moved = Math.hypot(e.clientX - d.x0, e.clientY - d.y0);
      if (moved <= (coarse.matches ? 14 : 6) && d.card) { velX = velY = 0; open(+d.card.dataset.idx, d.card); }
    };
    stage.addEventListener('pointerup', (e) => end(e, false));
    stage.addEventListener('pointercancel', (e) => end(e, true));

    /* keyboard: the arrow keys turn the sphere; Enter or Space opens the focused card, or the one nearest the front */
    document.addEventListener('keydown', (e) => {
      if (!body.classList.contains('home') || body.classList.contains('lit') || body.classList.contains('menu') || body.classList.contains('gridview')) return;
      if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
      const step = 9;
      if (e.key === 'ArrowLeft') { velX = -step * 0.12; e.preventDefault(); }
      else if (e.key === 'ArrowRight') { velX = step * 0.12; e.preventDefault(); }
      else if (e.key === 'ArrowUp') { velY = step * 0.08; e.preventDefault(); }
      else if (e.key === 'ArrowDown') { velY = -step * 0.08; e.preventDefault(); }
      else if (e.key === 'Enter' || e.key === ' ') {
        const card = e.target.closest && e.target.closest('.card3');
        if (card) { e.preventDefault(); open(+card.dataset.idx, card); }
        else if (e.target === document.body || e.target === stage) { e.preventDefault(); const front = cards.reduce((a, c, i) => (c.zf > cards[a].zf ? i : a), 0); open(front, cards[front].el); }
      }
    });
    gridBtn.addEventListener('click', () => setGrid(!body.classList.contains('gridview')));
    gridRows.addEventListener('click', (e) => { const f = e.target.closest('figure'); if (f) open(+f.dataset.idx, f); });
    gridRows.addEventListener('keydown', (e) => { if (e.key !== 'Enter' && e.key !== ' ') return; const f = e.target.closest('figure'); if (f) { e.preventDefault(); open(+f.dataset.idx, f); } });
    lit.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) close(); });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      if (body.classList.contains('lit')) close();
      else if (body.classList.contains('gridview') && !body.classList.contains('menu')) setGrid(false);
    });
  }

  function setGrid(on) { body.classList.toggle('gridview', on); }

  // ---------------------------------------------------------------- the lightbox: a borrower's portfolio (FLIP from the card)
  let openToken = 0, source = null, lastFocus = null;
  function flipFrom(el) {
    const a = el.getBoundingClientRect(), b = plate.getBoundingClientRect();
    const shot = plate.querySelector('.shot');
    const s0 = shot ? shot.getBoundingClientRect() : b;
    const dx = (a.left + a.width / 2) - (s0.left + s0.width / 2), dy = (a.top + a.height / 2) - (s0.top + s0.height / 2);
    const s = Math.max(0.04, a.width / s0.width);
    return `translate(${dx}px, ${dy}px) scale(${s})`;
  }

  function pfFigures(d) {
    const b = d.borrower, a = b.affordability, tone = a.status === 'ok' ? 'ok' : a.status === 'stretched' ? 'warn' : 'bad';
    return `<div class="figs5">
      <div class="card"><div class="k">Monthly income</div><div class="v">${F.inr(b.monthly_net_income)}</div><div class="n">after tax</div></div>
      <div class="card"><div class="k">EMI burden</div><div class="v">${F.pct(a.emi_share_pct)}</div><div class="n">EMIs ${F.inr(a.total_emi)} a month</div></div>
      <div class="card"><div class="k">Spare money</div><div class="v">${F.inr(a.spare_money)}</div><div class="n">a month</div></div>
      <div class="card"><div class="k">Affordability</div><div class="v"><span class="badge ${tone}">${F.esc(F.words(a.status))}</span></div><div class="n">the engine's own check</div></div>
    </div>`;
  }
  function pfLoans(d) {
    return `<div class="table-wrap"><table><thead><tr><th>Loan</th><th class="num">Rate now</th><th class="num">EMI</th><th class="num">Balance</th><th class="num">Months left</th></tr></thead><tbody>
      ${d.loans.map((l) => `<tr><td>${F.esc(l.loan_id)}<div class="muted small">${F.esc(F.words(l.loan_type))}, ${F.esc(l.rate_type)}</div></td><td class="num">${F.pct(l.status.rate_now_pct)}</td>
        <td class="num">${F.inr(l.status.emi)}</td><td class="num">${F.inr(l.status.balance)}</td><td class="num">${F.esc(l.status.months_left_projected)}</td></tr>`).join('')}</tbody></table></div>`;
  }

  async function open(i, fromEl) {
    if (tiles && tiles[i]) { location.hash = tiles[i].href; return; }  /* a card of the personal or general sphere opens its page */
    const c = CARDS[i];
    const ticket = ++openToken;
    source = fromEl; lastFocus = document.activeElement;
    const demo = root.Shell.DEMO[c.dc];
    const src = cards[i].img.src || `img/cards/${c.file}.webp`;
    plate.innerHTML = `<div class="layout">
        <div class="shot${c.tall ? ' tall' : ''}"><img src="${F.esc(src)}" alt="A real screen from LoanPilot: ${F.esc(SCREEN[c.screen])} for ${F.esc(c.borrower)}"><button class="close" data-close>Close</button></div>
        <div class="pf"><h2 id="pfTitle">Borrower ${F.esc(c.borrower)}</h2>
          <div class="where"><span class="chip">${F.esc(c.dc)}</span>${F.esc(demo)} · this card shows ${F.esc(SCREEN[c.screen])}</div>
          <div id="pfBody"><p class="muted">Loading this borrower's portfolio…</p></div>
          <div class="act"><a class="go" href="#/portfolio/${F.esc(c.borrower)}" data-go>Open full portfolio</a><a class="go sec" href="#/events/${F.esc(c.borrower)}" data-go>Start a case</a></div>
          <p class="muted small" style="margin-top:12px">Synthetic data. Every figure comes from the calculation engine.</p></div></div>
        <div class="pf-loans" id="pfLoans"><p class="muted small">Loading the loans…</p></div>`;
    focused = i;
    body.classList.add('lit');
    lit.setAttribute('aria-hidden', 'false');
    doc.style.overflow = 'hidden';
    lit.scrollTop = 0;
    plate.style.transition = 'none'; plate.style.transform = 'none'; plate.style.opacity = '';
    plate.style.transform = flipFrom(fromEl); plate.style.opacity = '0';
    void plate.offsetWidth;
    plate.style.transition = ''; plate.style.transform = ''; plate.style.opacity = '';
    plate.querySelectorAll('[data-go]').forEach((a) => a.addEventListener('click', () => { closeNow(); }));
    setTimeout(() => { const b = plate.querySelector('.close'); if (b && ticket === openToken) b.focus({ preventScroll: true }); }, 380);
    try {
      root.Shell.loading(true);
      const d = await root.API.borrower(c.borrower);
      if (ticket !== openToken) return;
      const box = document.getElementById('pfBody');
      if (box) box.innerHTML = `<p class="small" style="margin:0 0 6px"><span class="chip">${F.esc(F.words(d.borrower.employment_type))}</span><span class="chip">Credit score ${F.esc(d.borrower.credit_score)}</span></p>${pfFigures(d)}`;
      const lb = document.getElementById('pfLoans');
      if (lb) lb.innerHTML = pfLoans(d);
    } catch (e) {
      const box = document.getElementById('pfBody');
      if (box && ticket === openToken) {
        box.innerHTML = `<div class="notice bad"><strong>That did not work.</strong> ${F.esc(e.message)} <button class="link" id="pfRetry">Try again</button></div>`;
        document.getElementById('pfRetry').onclick = () => open(i, fromEl);
        const lb = document.getElementById('pfLoans'); if (lb) lb.innerHTML = '';
      }
    } finally { root.Shell.loading(false); }
  }

  function closeNow() {
    focused = -1; body.classList.remove('lit'); lit.setAttribute('aria-hidden', 'true'); doc.style.overflow = '';
    plate.style.transition = 'none'; plate.style.transform = ''; plate.style.opacity = '';
  }

  function close() {
    if (!body.classList.contains('lit')) return;
    const idx = focused;
    focused = -1;
    body.classList.remove('lit');
    lit.setAttribute('aria-hidden', 'true');
    doc.style.overflow = '';
    const target = body.classList.contains('gridview') ? gridFigs[idx] && gridFigs[idx].el : cards[idx] && cards[idx].el;
    const el = target || source;
    if (el) { plate.style.transform = flipFrom(el); plate.style.opacity = '0'; }
    const ticket = openToken;
    setTimeout(() => {
      if (ticket !== openToken || body.classList.contains('lit')) return;
      plate.style.transition = 'none'; plate.style.transform = ''; plate.style.opacity = '';
      void plate.offsetWidth; plate.style.transition = '';
    }, 640);
    if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- the three-line story under the cue
  let storyTimer = null;
  function story(on) {
    const box = document.getElementById('story');
    clearInterval(storyTimer);
    if (!on || matchMedia('(prefers-reduced-motion: reduce)').matches) { box.innerHTML = on ? `<span class="on">${F.esc(storyLines[storyLines.length - 1])}</span>` : ''; return; }
    box.innerHTML = storyLines.map((s) => `<span>${F.esc(s)}</span>`).join('');
    const spans = box.querySelectorAll('span');
    let k = 0;
    const show = () => { spans.forEach((s, j) => s.classList.toggle('on', j === k)); k = (k + 1) % spans.length; };
    setTimeout(show, 2200);
    storyTimer = setInterval(show, 3600);
  }

  // ---------------------------------------------------------------- who is looking: their own cards, the general sphere, or the demo screens
  function caseTile(c) {
    const L = root.CaseLogic;
    return { mine: true, kicker: `Your case · ${c.case_id}`, title: EVENT_TITLE[c.event_type] || F.words(c.event_type),
      line: (L && L.STATE_TEXT[c.state]) || F.words(c.state), tone: (L && L.STATE_TONE[c.state]) || '',
      foot: [c.borrower_id, c.loan_id, c.recommended ? `recommended: ${c.recommended}` : ''].filter(Boolean).join(' · '),
      href: c.state === 'waiting_for_approval' ? `#/approval/${c.case_id}` : `#/trace/${c.case_id}` };
  }
  function letterTile(l) {
    const t = l.terms || {};
    const rate = t.rate ? `${t.rate}%${t.rate_type ? ' ' + t.rate_type : ''}` : '';
    return { mine: true, kicker: 'Your sanction letter', title: t.lender || 'Your loan', tone: 'ok',
      line: [t.loan_type ? `${F.words(t.loan_type)} loan` : '', t.amount ? F.inr(t.amount) : ''].filter(Boolean).join(' · ') || 'Confirmed by you',
      foot: [rate, t.tenure ? `${t.tenure} months` : ''].filter(Boolean).join(' · '), href: '#/upload' };
  }

  function tileHtml(t) {
    return `<div class="tile${t.mine ? ' mine' : ''}"><div class="tk">${F.esc(t.kicker)}</div><div class="tt">${F.esc(t.title)}</div>`
      + `<div class="tl${t.tone ? ' ' + t.tone : ''}">${F.esc(t.line)}</div>${t.foot ? `<div class="tf">${F.esc(t.foot)}</div>` : ''}</div>`;
  }

  /* put a set of cards on the sphere (null: the demo screens) */
  function setTiles(list) {
    tiles = list;
    cards.forEach((c, i) => {
      const fig = c.el.querySelector('figure'), old = fig.querySelector('.tile'), t = list && list[i];
      if (old) old.remove();
      c.img.hidden = !!t;
      if (t) fig.insertAdjacentHTML('beforeend', tileHtml(t));
      c.el.classList.toggle('mine', !!(t && t.mine));
      const label = t ? `${t.kicker}: ${t.title}` : `Open borrower ${CARDS[i].borrower} · ${root.Shell.DEMO[CARDS[i].dc]} (${SCREEN[CARDS[i].screen]})`;
      c.el.setAttribute('aria-label', label);
      const g = gridFigs[i], gold = g.el.querySelector('.tile');
      if (gold) gold.remove();
      g.img.hidden = !!t;
      if (t) g.el.insertAdjacentHTML('afterbegin', tileHtml(t));
      g.el.querySelector('figcaption').hidden = !!t;
      g.el.setAttribute('aria-label', label);
    });
  }

  let asking = 0;
  async function personalise() {
    const ticket = ++asking, A = root.Auth, h = root.Shell.state.health;
    let me = null, token = null;
    try {
      token = A && A.user ? await A.accessToken() : null;
      if (token) me = await root.API.me();
    } catch (e) { me = null; }
    if (ticket !== asking) return shown;
    const mine = me && me.signed_in ? [...me.letters.map(letterTile), ...me.cases.map(caseTile)] : [];
    const kind = mine.length ? 'mine' : (token && h && h.mode === 'live') ? 'general' : 'demo';
    if (kind === 'demo') { setTiles(null); storyLines = STORY; }
    else {
      /* the person's own cards take the slots that face the viewer first (the front of the sphere, near its equator) */
      const order = cards.map((c, i) => i).sort((a, b) => (cards[b].z - Math.abs(cards[b].y) * 0.7) - (cards[a].z - Math.abs(cards[a].y) * 0.7));
      const queue = mine.slice(0, N).concat(GENERAL.slice(0, Math.max(0, N - mine.length)));
      const list = new Array(N);
      order.forEach((slot, k) => { list[slot] = queue[k]; });
      setTiles(list);
      const nc = me ? me.cases.length : 0, nl = me ? me.letters.length : 0;
      storyLines = kind === 'mine'
        ? [`Your ${nc ? `${nc} case${nc === 1 ? '' : 's'}` : ''}${nc && nl ? ' and ' : ''}${nl ? `${nl} letter${nl === 1 ? '' : 's'}` : ''}, floating first.`, 'Open a card to see where it stands.', 'Every figure comes from the calculation engine.']
        : ['Nothing of yours here yet.', 'Start a case, or upload your sanction letter.', 'Every card opens a part of LoanPilot.'];
    }
    shown = kind;
    body.dataset.sphere = kind;
    if (body.classList.contains('home')) story(true);
    return kind;
  }

  /* entering and leaving home */
  function enter() { layout(true); personalise(); setTimeout(() => story(true), 600); }
  function leave() { if (body.classList.contains('lit')) closeNow(); setGrid(false); story(false); body.classList.remove('deep'); }

  root.Sphere = { build, load, enter, leave, close, setGrid, personalise, CARDS, GENERAL, get shown() { return shown; }, get radius() { return R; } };
})(window);
