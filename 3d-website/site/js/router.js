/* The router and the start of the site: the splash (a real loading bar), the login guard, the 3D intro after sign-in, and every route. The route names are
   the old website's (#/portfolio/B0005, #/trace/<case> …) plus the new pages. Each route change cancels the previous screen's live work. The routing rules of
   the old site are kept: a 404 on a case forgets the stored case, a 404 on a borrower forgets the borrower (and a 404 on a loan forgets the loan). A route
   that needs an id but has none opens what you chose last, or else a page that says nothing is chosen yet and lets you choose (never greyed out). */
(function (root) {
  'use strict';
  const F = root.Fmt, Shell = root.Shell, API = root.API, Auth = root.Auth;
  const body = document.body, main = document.getElementById('main');
  const $ = (id) => document.getElementById(id);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');

  // ---------------------------------------------------------------- what every screen is given (the old app.js env, unchanged in meaning)
  let token = 0, resizers = [], pending = false;
  const env = {
    api: (path, b) => API.api(path, b),
    show(html) { main.innerHTML = html; if (pending) { pending = false; Shell.loading(false); } },
    loading(what) { main.innerHTML = `<p class="muted" style="margin-top:20px">Loading ${F.esc(what)}…</p>`; if (!pending) { pending = true; Shell.loading(true); } },
    failure(err, retry) {
      if (pending) { pending = false; Shell.loading(false); }
      main.innerHTML = `<div class="notice bad" style="margin-top:20px"><strong>That did not work.</strong> ${F.esc(err.message || err)}<br><span class="small">Nothing was changed. </span><button class="link" id="retry">Try again</button></div>
        <p><a href="#/">Back to the start</a></p>`;
      const b = $('retry');
      if (b) b.onclick = retry;
      if (err.offline) Shell.setOffline(true, retry);
    },
    token: () => token,
    onResize: (fn) => { resizers.push(fn); },
    busy: (on) => Shell.loading(on),
  };
  let resizing = null;
  addEventListener('resize', () => { clearTimeout(resizing); resizing = setTimeout(() => resizers.forEach((f) => f()), 150); });

  const B = root.BorrowerScreens(env), Cases = root.CasePages(env), Up = root.UploadScreen(env);
  const Login = root.LoginView(env), Try = root.TryView(env), How = root.HowView(env), Trust = root.TrustView(env), Team = root.TeamView(env);

  function notFound() {
    env.show('<div style="min-height:50vh;display:grid;place-items:center;text-align:center"><div><h1>There is nothing here.</h1><p><a class="go sec" href="#/">Back to the portfolio</a></p></div></div>');
  }

  // ---------------------------------------------------------------- the routes
  const routes = {
    home: () => home(),
    login: () => Login.show(afterSignIn),
    portfolio: (id) => B.portfolio(id),
    loan: (id) => B.loanView(id),
    rules: (id) => B.rulesView(id),
    events: (id) => B.events(id),
    trace: (id) => Cases.trace(id),
    scenarios: (id) => Cases.scenarios(id),
    refinance: (id) => Cases.refinance(id),
    explanation: (id) => Cases.explanation(id),
    approval: (id) => Cases.approval(id),
    upload: (id) => Up.show(id),
    about: () => B.about(),
    try: () => Try.show(),
    how: () => How.show(),
    trust: () => Trust.show(),
    team: () => Team.show(),
    choose: (kind) => B.choose(kind),
    notfound: () => notFound(),
  };
  const NEEDS_ID = ['portfolio', 'loan', 'rules', 'events', 'trace', 'scenarios', 'refinance', 'explanation', 'approval'];
  const PUBLIC = ['login', 'about', 'how', 'trust', 'team', 'notfound'];
  const CASE_VIEWS = ['trace', 'scenarios', 'refinance', 'explanation', 'approval'];
  let current = null, wanted = null;

  function home() {
    body.classList.add('revealed');
    root.Sphere.enter();
    main.innerHTML = '';
    if (pending) { pending = false; Shell.loading(false); }
  }

  function leave(view) {
    if (view === 'home') root.Sphere.leave();
    if (view === 'how') How.leave();
    if (view === 'trust') Trust.leave();
    if (view === 'login') Login.stop();
  }

  function parse() {
    const [v, rawId] = location.hash.replace(/^#\/?/, '').split('/');
    const id = rawId ? decodeURIComponent(rawId) : null;
    let view = v === '' || v === undefined ? 'home' : routes[v] ? v : 'notfound';
    if (NEEDS_ID.includes(view) && !id) {
      const S = Shell.state;
      const last = view === 'portfolio' || view === 'events' ? S.borrower : view === 'loan' || view === 'rules' ? S.loan : S.case;
      if (last) return { redirect: `#/${view}/${encodeURIComponent(last)}` };
      if (view === 'portfolio') return { view: 'home', id: null };
      return { view: 'choose', id: CASE_VIEWS.includes(view) ? 'trace' : view };  /* nothing chosen yet: say so, and offer the choice */
    }
    return { view, id };
  }

  /* outside the demo a signed-in person sees their own loans and cases only: anything of the demo's asks to be opened there (D-085) */
  async function ownPagesOnly(view, id) {
    const before = Shell.state.borrower;
    await Shell.loadMe();
    Shell.renderUser();
    if (Shell.inDemo()) return null;
    if (view === 'choose' && !before && Shell.state.borrower) return 'again';  /* their own borrower is known now: open it */
    let theirs = true;
    if (view === 'try') theirs = false;
    else if (['portfolio', 'events', 'loan', 'rules'].includes(view)) theirs = Shell.isOwnId(id);
    else if (CASE_VIEWS.includes(view)) theirs = Shell.isOwnId((await API.caseAsMe(id)).case.borrower_id);
    return theirs ? null : () => {
      env.show(`<h1>This is part of the demo</h1><div class="notice">The demo's borrowers, loans and cases are made up and are not yours, so they are shown in the demo only.</div>
        <p class="row"><button type="button" class="go" id="open-demo">Open it in the demo</button><a class="go sec" href="#/">Back to your own page</a></p>`);
      $('open-demo').onclick = () => Shell.enterDemo(location.hash);
    };
  }

  async function route() {
    const p = parse();
    if (p.redirect) { location.replace(p.redirect); return; }
    const { view, id } = p;
    if (!PUBLIC.includes(view) && !Auth.signedIn && !Shell.demoOn()) { wanted = location.hash && location.hash !== '#/login' ? location.hash : null; location.replace('#/login'); return; }
    if (view === 'login' && Auth.signedIn) { location.replace('#/'); return; }
    token += 1;
    resizers = [];
    if (current && current !== view) leave(current);
    current = view;
    Shell.setMenu(false);
    Shell.setOffline(false);
    body.classList.toggle('home', view === 'home');
    body.classList.toggle('content', view !== 'home' && view !== 'login');
    body.classList.toggle('login', view === 'login');
    if (root.Scene) root.Scene.setMode(view === 'home' ? 'off' : view === 'login' ? 'login' : 'content');
    if (view !== 'home') scrollTo(0, 0); else scrollTo(0, 0);
    if ((view === 'portfolio' || view === 'events') && Shell.isOwnId(id) !== Shell.inDemo()) Shell.setBorrower(id);  /* through setBorrower, so a new borrower forgets the old loan and case */
    let stop = null;
    if (Auth.signedIn && !PUBLIC.includes(view)) {
      const t0 = token;
      try { stop = await ownPagesOnly(view, id); } catch (err) { if (t0 !== token) return; env.failure(err, route); return; }
      if (t0 !== token) return;
    }
    if (stop === 'again') { route(); return; }
    const active = () => (CASE_VIEWS.includes(view) || (view === 'choose' && id === 'trace') ? 'case' : view === 'choose' ? id : view);
    Shell.update({ active: active() });
    try { if (stop) stop(); else await routes[view](id); } catch (err) {
      if (err.status === 404 && CASE_VIEWS.includes(view)) Shell.clearCase();
      if (err.status === 404 && (view === 'portfolio' || view === 'events')) Shell.clearBorrower();
      if (err.status === 404 && (view === 'loan' || view === 'rules')) Shell.clearLoan();
      env.failure(err, route);
    }
    Shell.update({ active: active() });
    if (view !== 'home' && view !== 'login' && document.activeElement === document.body) main.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- the intro (once per browser tab, after sign-in)
  const INTRO = 'lp.introSeen';
  const introSeen = () => { try { return sessionStorage.getItem(INTRO) === '1'; } catch (e) { return false; } };
  const markIntro = () => { try { sessionStorage.setItem(INTRO, '1'); } catch (e) { /* ignore */ } };

  function playIntro() {
    return new Promise((resolve) => {
      const intro = $('intro'), title = $('ititle');
      if (reduce.matches) { markIntro(); resolve(); return; }
      body.classList.add('intro');
      intro.classList.remove('closing', 'gone', 'nogl');
      title.classList.remove('on');
      let finished = null, ended = false;
      const end = () => {
        if (ended) return;
        ended = true;
        intro.classList.add('closing');
        setTimeout(() => {
          if (finished) finished();
          intro.classList.add('gone');
          title.classList.remove('on');
          body.classList.remove('intro');
          setTimeout(() => intro.classList.remove('gone', 'closing'), 600);
          markIntro();
          resolve();
        }, 1050);
      };
      $('skip').onclick = end;
      setTimeout(end, 9000);  /* a backstop: the intro never holds the site */
      if (!root.Scene || !root.Scene.ok) {  /* no WebGL: a still gradient, then the reveal */
        intro.classList.add('nogl');
        title.classList.add('on');
        setTimeout(end, 1600);
        return;
      }
      root.Scene.playIntro({ onTitle: () => title.classList.add('on'), onEnd: end, registerSkip: (fn) => { $('skip').onclick = () => { fn(); end(); }; }, whenFinished: (fn) => { finished = fn; } })
        .then((played) => { if (!played) end(); });
    });
  }

  async function afterSignIn() {
    Shell.endDemo();  /* a visitor who looked at the demo and then signed in starts on their own page */
    Shell.renderUser();
    if (!introSeen()) { body.classList.remove('login'); await playIntro(); }
    const go = wanted && wanted !== '#/login' ? wanted : '#/';
    wanted = null;
    if (location.hash === go) route(); else location.hash = go;
  }

  // ---------------------------------------------------------------- the splash (holds until the cards, fonts, data and 3D are ready; 1.15 s to 9 s)
  function splash() {
    return new Promise((resolve) => {
      const born = performance.now(), bar = $('bar'), TOTAL = 24;  /* 21 cards, the fonts, the borrowers and health, the 3D layer */
      let n = 0, done = false, finishing = false;
      const tick = () => { n += 1; bar.style.transform = `scaleX(${Math.min(1, n / TOTAL)})`; if (n >= TOTAL) finish(); };
      const finish = () => {
        if (done || finishing) return;
        finishing = true;
        const wait = Math.max(0, 1150 - (performance.now() - born));
        setTimeout(() => {
          if (done) return;
          done = true;
          bar.style.transform = 'scaleX(1)';
          setTimeout(() => { $('splash').classList.add('out'); body.classList.remove('locked'); setTimeout(() => $('splash').remove(), 950); resolve(); }, 450);
        }, wait);
      };
      setTimeout(finish, 9000);  /* a backstop: the splash never holds the site */
      root.Sphere.load(tick);
      (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(tick, tick);
      Shell.load().then(tick, tick);
      if (root.Scene) tick(); else { addEventListener('scene-ready', tick, { once: true }); setTimeout(() => { if (!root.Scene) tick(); }, 4000); }
    });
  }

  // ---------------------------------------------------------------- the cursor (fine pointers only)
  function cursor() {
    const dot = $('dot');
    if (!matchMedia('(hover:hover) and (pointer:fine)').matches) { dot.style.display = 'none'; return; }
    let mx = innerWidth / 2, my = innerHeight / 2, cx = mx, cy = my;
    addEventListener('pointermove', (e) => {
      mx = e.clientX; my = e.clientY;
      const t = e.target;
      dot.classList.toggle('wide', !!(t && t.closest && t.closest('.card3, a, button, #grid figure, select, summary, [role="button"]')));
    }, { passive: true });
    (function follow() { cx += (mx - cx) * 0.2; cy += (my - cy) * 0.2; dot.style.transform = `translate3d(${cx}px, ${cy}px, 0)`; requestAnimationFrame(follow); })();
  }

  // ---------------------------------------------------------------- start
  async function boot() {
    Shell.mount();
    root.Sphere.build();
    cursor();
    const [user] = await Promise.all([Auth.init(), splash()]);
    if (user && !user.preview) { try { await Shell.loadMe(); } catch (e) { /* the page asks again and shows the problem */ } }
    Shell.renderUser();
    addEventListener('hashchange', route);
    Auth.onChange((u) => { if (!u && current && !PUBLIC.includes(current) && !Shell.demoOn()) location.replace('#/login'); });
    const first = parse();
    if (user && !introSeen() && first.view !== 'login') { await playIntro(); }
    route();
  }
  boot();
})(window);
