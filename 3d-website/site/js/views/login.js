/* The login page (guideline 7), which is also the first page anyone sees, so it advertises too (guideline 2): the one-sentence pitch, a short loop of real
   screens, the team, a Try it button, and links to the pages anyone may read without an account. Sign in, create an account (name required), sign in with Google, forgot
   password; plain words for every error. While login is not set up (js/config.js), a clearly marked preview without login. */
(function (root) {
  'use strict';
  root.LoginView = function create(env) {
    const F = root.Fmt, A = root.Auth, esc = F.esc;
    const $ = (id) => document.getElementById(id);
    const LOOP = ['DC05-explanation', 'DC01-refinance', 'DC04-scenarios', 'DC07-explanation', 'DC01-approval'];
    let timer = null, tab = 'in';

    function show(onDone) {
      clearInterval(timer);
      env.show(`<div class="login-wrap">
        <a class="filmlink" id="film" href="files/LoanPilot_Intro.mp4" target="_blank" rel="noopener">
          <span class="play" aria-hidden="true"><svg viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" d="M8 5.2v13.6a.6.6 0 0 0 .92.5l10.6-6.8a.6.6 0 0 0 0-1L8.92 4.7A.6.6 0 0 0 8 5.2z"/></svg></span>
          <span class="ft"><b>Watch the LoanPilot film</b><span>See what it does in 2 minutes. No sign-in needed.</span></span>
          <span class="fgo" aria-hidden="true">Play video →</span></a>
        <section class="pitch" aria-label="What LoanPilot is">
          <p class="eyebrow"><span class="pulse" aria-hidden="true"></span>Your AI loan co-pilot · built for Indian borrowers</p>
          <h1>See the loan behind the <em>EMI</em>.</h1>
          <p class="lead">LoanPilot is an AI agent that plans your loan, re-plans it when life changes, and tells you when switching lenders really saves money: built for Indian borrowers with home, car, education, personal and small-business loans.</p>
          <ul class="wins">
            <li><b>Rate went up?</b><span>See the new EMI, the new end date and every option, in seconds.</span></li>
            <li><b>Got a bonus?</b><span>Prepay or invest, compared at the return you choose.</span></li>
            <li><b>A better offer?</b><span>Know if switching really pays once every fee is counted.</span></li>
          </ul>
          <div class="row"><button class="go accent" id="tryit" type="button">Try it free</button><button class="go sec" id="tourit" type="button">Demo tour</button><button class="go sec" id="seedemo" type="button">Look around the demo</button><a class="go sec" href="#/how">How it works</a></div>
          <div class="showcase" aria-hidden="true"><div class="glow"></div>
            <div class="loop" id="loop">${LOOP.map((f, i) => `<img src="img/cards/${f}.webp" alt="" class="${i === 0 ? 'on' : ''}">`).join('')}</div>
            <div class="float f1"><b>✓ Every number</b><span>from tested code</span></div>
            <div class="float f2"><b>5 AI agents</b><span>one plan</span></div>
            <div class="float f3"><b>You decide</b><span>nothing moves without you</span></div>
          </div>
          <p class="loop-cap">Real screens from LoanPilot, on synthetic data.</p>
          <div class="statrow"><span><b>5</b> AI agents</span><span><b>26</b> read-only tools</span><span><b>1,000</b> synthetic borrowers</span><span><b>29</b> news sources</span></div>
          <p class="team-line">Team LoanPilot · Jenil Charadva and Jay Patel · Ahmedabad University</p>
          <div class="publinks"><a href="#/trust">How we tested it</a><a href="#/team">Team and resources</a><a href="#/about">Disclaimer and privacy</a></div>
        </section>
        <section class="formcard" aria-label="Sign in">
          ${A.configured ? '' : `<div class="setup"><strong>Login is not set up yet.</strong> Paste the Supabase project URL and publishable key into <code>js/config.js</code>. Until then you can look around in a preview.
            <div class="row" style="margin-top:10px"><button class="go sec" id="preview" type="button">Preview without login (setup only)</button></div></div>`}
          <div class="tabs" role="tablist">
            <button type="button" role="tab" id="tab-in" aria-selected="${tab === 'in'}" aria-controls="authform">Sign in</button>
            <button type="button" role="tab" id="tab-up" aria-selected="${tab === 'up'}" aria-controls="authform">Create account</button>
          </div>
          <form id="authform" novalidate>
            <label id="namerow"${tab === 'up' ? '' : ' hidden'}>Name<input id="name" autocomplete="name" maxlength="60"${tab === 'up' ? ' required' : ''}></label>
            <label>Email<input id="email" type="email" autocomplete="email" required inputmode="email"></label>
            <label>Password<span class="pw"><input id="password" type="password" autocomplete="${tab === 'up' ? 'new' : 'current'}-password" required minlength="6"><button type="button" id="showpw" aria-pressed="false">Show</button></span></label>
            <button class="go" type="submit" id="submit">${tab === 'up' ? 'Create account' : 'Sign in'}</button>
            <button class="linkish" type="button" id="forgot"${tab === 'up' ? ' hidden' : ''}>Forgot password?</button>
            <p class="msg" id="msg" role="alert"></p>
            <div class="orline" aria-hidden="true"><span>or</span></div>
            <button class="go sec google" type="button" id="google"><svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true"><path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62z"/><path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.32-1.58-5.03-3.7H.96v2.33A9 9 0 0 0 9 18z"/><path fill="#FBBC05" d="M3.97 10.72A5.4 5.4 0 0 1 3.68 9c0-.6.1-1.18.29-1.72V4.95H.96A9 9 0 0 0 0 9c0 1.45.35 2.83.96 4.05l3.01-2.33z"/><path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58A9 9 0 0 0 .96 4.95l3.01 2.33C4.68 5.16 6.66 3.58 9 3.58z"/></svg>Continue with Google</button>
            <p class="note">Use any email. Never enter real loan or account details anywhere on this site: everything here is synthetic.</p>
          </form>
        </section></div>`);
      const imgs = [...document.querySelectorAll('#loop img')];
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
        let k = 0;
        timer = setInterval(() => { if (!document.getElementById('loop')) { clearInterval(timer); return; } imgs[k].classList.remove('on'); k = (k + 1) % imgs.length; imgs[k].classList.add('on'); }, 1600);
      }
      const setTab = (t) => { tab = t; show(onDone); setTimeout(() => $(t === 'up' ? 'name' : 'email').focus(), 30); };
      $('tab-in').onclick = () => setTab('in');
      $('tab-up').onclick = () => setTab('up');
      $('tryit').onclick = () => setTab('up');
      $('tourit').onclick = () => root.Tour.start();
      $('seedemo').onclick = () => root.Shell.enterDemo('#/');
      $('showpw').onclick = () => { const p = $('password'), on = p.type === 'password'; p.type = on ? 'text' : 'password'; $('showpw').textContent = on ? 'Hide' : 'Show'; $('showpw').setAttribute('aria-pressed', String(on)); };
      if ($('preview')) $('preview').onclick = () => { A.preview(); stop(); onDone(); };
      const msg = (text, ok) => { $('msg').textContent = text; $('msg').className = 'msg ' + (ok ? 'ok' : 'bad'); };
      $('forgot').onclick = async () => {
        try { await A.reset($('email').value); msg('If an account exists for this email, a reset link is on its way.', true); } catch (e) { msg(e.message); }
      };
      $('google').onclick = async () => {  /* leaves for Google's page and comes back signed in (Supabase finishes the sign-in on return) */
        msg('Opening Google…', true);
        try { await A.signInWithGoogle(); } catch (err) { msg(err.message); }
      };
      $('authform').onsubmit = async (e) => {
        e.preventDefault();
        const email = $('email').value.trim(), pw = $('password').value;
        if (!email || !/^\S+@\S+\.\S+$/.test(email)) { msg('Please enter a valid email address.'); $('email').focus(); return; }
        if (tab === 'up' && !$('name').value.trim()) { msg('Please enter your name.'); $('name').focus(); return; }
        if (pw.length < 6) { msg('Please enter a password of at least 6 characters.'); $('password').focus(); return; }
        const btn = $('submit'); btn.disabled = true; msg(tab === 'up' ? 'Creating your account…' : 'Signing in…', true);
        try {
          if (tab === 'up') {
            const r = await A.signUp($('name').value, email, pw);
            if (r.needsConfirm) { msg('Account created. Check your inbox and open the link to confirm your email, then sign in.', true); btn.disabled = false; return; }
          } else await A.signIn(email, pw);
          stop(); onDone();
        } catch (err) { msg(err.message); btn.disabled = false; }
      };
    }
    function stop() { clearInterval(timer); }
    return { show, stop };
  };
})(window);
