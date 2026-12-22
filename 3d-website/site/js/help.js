/* LoanPilot Help (D-073): a small help chat for signed-in people only. It answers questions about using LoanPilot from the project's own
   help guide, and refuses anything outside the app. The button shows only once a real login exists (never in the preview without login,
   never on the login page); the backend refuses every help request without a checked login too. The chat history is the person's own,
   kept under their account and deleted 3 months after each message; Clear history deletes it at once. */
(function (root) {
  'use strict';
  const F = root.Fmt, API = root.API;
  const $ = (id) => document.getElementById(id);
  let fab = null, panel = null, open = false, loaded = false, sending = false;

  function build() {
    fab = document.createElement('button');
    fab.id = 'helpFab'; fab.className = 'help-fab'; fab.type = 'button'; fab.hidden = true;
    fab.setAttribute('aria-expanded', 'false'); fab.setAttribute('aria-controls', 'helpPanel');
    fab.innerHTML = '<span class="hdot" aria-hidden="true"></span>Ask LoanPilot';
    panel = document.createElement('section');
    panel.id = 'helpPanel'; panel.className = 'help-panel'; panel.hidden = true;
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'LoanPilot Help');
    panel.innerHTML = `<div class="hp-head"><div><b>LoanPilot Help</b><span>Questions about using LoanPilot. History kept for 3 months.</span></div>
        <button type="button" class="hp-x" id="helpClose" aria-label="Close LoanPilot Help">Close</button></div>
      <div class="hp-log" id="helpLog" aria-live="polite"></div>
      <form class="hp-form" id="helpForm" autocomplete="off"><label class="sr" for="helpInput">Your question</label>
        <textarea id="helpInput" rows="2" maxlength="800" placeholder="e.g. Why is my case paused?"></textarea><button class="go" type="submit" id="helpSend">Send</button></form>
      <div class="hp-foot"><span id="helpLeft"></span><button type="button" class="linkish" id="helpClear">Clear history</button></div>
      <p class="hp-note">Answers come from LoanPilot's help guide. Figures come only from the pages, never from Help. Please don't type personal details.</p>`;
    document.body.append(fab, panel);
    fab.onclick = () => toggle(!open);
    $('helpClose').onclick = () => toggle(false);
    $('helpForm').onsubmit = (e) => { e.preventDefault(); ask(); };
    $('helpInput').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask(); } });
    $('helpClear').onclick = clear;
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && open) { toggle(false); fab.focus(); } });
  }

  function bubble(role, text) {
    return `<div class="hp-msg ${role === 'you' ? 'you' : 'help'}"><span>${F.esc(text)}</span></div>`;
  }

  function scroll() { const log = $('helpLog'); log.scrollTop = log.scrollHeight; }

  function left(n) { $('helpLeft').textContent = n == null ? '' : `${n} question${n === 1 ? '' : 's'} left today`; }

  async function load() {
    const log = $('helpLog');
    log.innerHTML = '<p class="muted small">Loading your chat…</p>';
    try {
      const d = await API.helpHistory();
      loaded = true;
      log.innerHTML = d.messages.length ? d.messages.map((m) => bubble(m.role, m.text)).join('')
        : bubble('help', 'Hello! Ask me how to use any page or button, what the agents do, why a case is paused or handed over, or what a loan word means.');
      left(d.left_today);
      scroll();
    } catch (e) {
      log.innerHTML = `<div class="notice bad">${F.esc(e.message)}</div>`;
    }
  }

  async function ask() {
    const box = $('helpInput'), q = box.value.trim();
    if (!q || sending) return;
    sending = true; $('helpSend').disabled = true;
    const log = $('helpLog');
    if (log.querySelector('.notice, .muted')) log.innerHTML = '';
    log.insertAdjacentHTML('beforeend', bubble('you', q) + '<div class="hp-msg help typing" id="helpTyping"><span>…</span></div>');
    box.value = ''; scroll();
    try {
      const r = await API.helpAsk(q);
      $('helpTyping').outerHTML = bubble('help', r.reply);
      left(r.left_today);
    } catch (e) {
      $('helpTyping').outerHTML = `<div class="hp-msg help err"><span>${F.esc(e.message)}</span></div>`;
    } finally {
      sending = false; $('helpSend').disabled = false; scroll(); box.focus();
    }
  }

  async function clear() {
    if (!confirm('Delete your whole LoanPilot Help chat now?')) return;
    try { await API.helpClear(); loaded = false; await load(); root.Shell.toast('Your chat history was deleted.'); } catch (e) { root.Shell.toast(e.message); }
  }

  function toggle(on) {
    open = on;
    panel.hidden = !on;
    fab.setAttribute('aria-expanded', String(on));
    document.body.classList.toggle('helping', on);
    if (on) { if (!loaded) load(); setTimeout(() => $('helpInput').focus(), 50); }
  }

  /* shown only with a real login (a token the backend can check): never on the login page or in the preview without login */
  async function refresh() {
    if (!fab) build();
    const token = root.Auth && root.Auth.user ? await root.Auth.accessToken() : null;
    const onLogin = (location.hash || '').startsWith('#/login');
    fab.hidden = !token || onLogin;
    if (fab.hidden) { if (open) toggle(false); loaded = false; }
  }

  addEventListener('hashchange', refresh);
  if (root.Auth && root.Auth.onChange) root.Auth.onChange(() => { loaded = false; refresh(); });
  root.Auth.init().then(refresh, refresh);
  root.Help = { refresh, toggle };
})(window);
