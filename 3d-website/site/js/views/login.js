/* The login page (guideline 7), which is also the first page anyone sees, so it advertises too (guideline 2): the one-sentence pitch, a short loop of real
   screens, the team, a Try it button, and links to the pages anyone may read without an account. Sign in, create an account (name optional), forgot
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
        <section class="pitch" aria-label="What LoanPilot is">
          <h1>See the loan behind the <em>EMI</em>.</h1>
          <p class="lead">LoanPilot is an AI agent that plans your loan, re-plans it when life changes, and tells you when switching lenders really saves money: built for Indian borrowers with home, car, education, personal and small-business loans.</p>
          <div class="loop" id="loop" aria-hidden="true">${LOOP.map((f, i) => `<img src="img/cards/${f}.webp" alt="" class="${i === 0 ? 'on' : ''}">`).join('')}</div>
          <p class="loop-cap">Real screens from LoanPilot, on synthetic data.</p>
          <p class="team-line">Team LoanPilot · Jenil Charadva and Jay Patel · Ahmedabad University</p>
          <div class="row"><button class="go accent" id="tryit" type="button">Try it</button><a class="go sec" href="#/how">How it works</a></div>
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
            <label id="namerow"${tab === 'up' ? '' : ' hidden'}>Name (optional)<input id="name" autocomplete="name" maxlength="60"></label>
            <label>Email<input id="email" type="email" autocomplete="email" required inputmode="email"></label>
            <label>Password<span class="pw"><input id="password" type="password" autocomplete="${tab === 'up' ? 'new' : 'current'}-password" required minlength="6"><button type="button" id="showpw" aria-pressed="false">Show</button></span></label>
            <button class="go" type="submit" id="submit">${tab === 'up' ? 'Create account' : 'Sign in'}</button>
            <button class="linkish" type="button" id="forgot"${tab === 'up' ? ' hidden' : ''}>Forgot password?</button>
            <p class="msg" id="msg" role="alert"></p>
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
      $('showpw').onclick = () => { const p = $('password'), on = p.type === 'password'; p.type = on ? 'text' : 'password'; $('showpw').textContent = on ? 'Hide' : 'Show'; $('showpw').setAttribute('aria-pressed', String(on)); };
      if ($('preview')) $('preview').onclick = () => { A.preview(); stop(); onDone(); };
      const msg = (text, ok) => { $('msg').textContent = text; $('msg').className = 'msg ' + (ok ? 'ok' : 'bad'); };
      $('forgot').onclick = async () => {
        try { await A.reset($('email').value); msg('If an account exists for this email, a reset link is on its way.', true); } catch (e) { msg(e.message); }
      };
      $('authform').onsubmit = async (e) => {
        e.preventDefault();
        const email = $('email').value.trim(), pw = $('password').value;
        if (!email || !/^\S+@\S+\.\S+$/.test(email)) { msg('Please enter a valid email address.'); $('email').focus(); return; }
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
