/* Screen 9: upload a letter and confirm its details (the old src/loanpilot/screens/confirm.html, in the new look). The same Document Reader calls with the
   same bodies: a sample (POST /api/read-sample/<name>), one file as its own bytes (POST /api/read), 2 to 5 photos as base64 (POST /api/read-pages
   {pages}), a hard case (POST /api/demo/<kind>), then edit {key, value, reason}, check {key}, carry-on, confirm, cancel. The old browser pop-ups (alert,
   prompt) are replaced by messages and an edit form on the page; nothing else changes. The reader never calculates and never decides. */
(function (root) {
  'use strict';
  root.UploadScreen = function create(env) {
    const F = root.Fmt, API = root.API, Shell = root.Shell, esc = F.esc;
    const $ = (id) => document.getElementById(id);
    let S = null, editing = null, samples = [], demos = {}, scans = true, name = '';

    const intro = () => `<div class="notice">${Shell.inDemo() ? 'Choose a sample letter, or upload a sanction letter.' : 'Upload your loan letter.'} ${scans ? 'It can be a PDF, or photos of its pages (JPG or PNG, up to 5, in order). Photos and scanned PDFs are read on this computer; the picture never leaves it.' : 'It must be a PDF whose words you can select with the mouse, such as one a bank emailed. This website cannot read photos or scanned pages.'} The Document Reader reads out the details; you check them, and type in any it could not find. Nothing is calculated until you confirm.</div>`;

    async function show(letterId) {
      env.loading('the upload screen');
      const t0 = env.token();
      let health;
      [samples, demos, health] = await Promise.all([API.samples(), API.demos(), API.health().catch(() => ({}))]);
      if (env.token() !== t0) return;
      scans = health.reads_scans !== false;  /* the hosted backend has no OCR engine: say so before a photo is chosen, and leave out the scan examples */
      if (!scans) demos = Object.fromEntries(Object.entries(demos).filter(([k]) => !k.includes('scan')));
      env.show(`<h1>Upload a letter</h1>
        <p class="lead">The Document Reader reads a sanction letter, shows where each detail came from, and stops to ask when anything is missing or unclear. You check and confirm. <span class="reader-mode" id="mode">no letter read yet</span></p>
        <div class="startbar${Shell.inDemo() ? '' : ' one'}">
          <div class="panel"${Shell.inDemo() ? '' : ' hidden'}><h2>A sample letter</h2><label>Letter<select id="sample">${samples.map((x) => `<option>${esc(x)}</option>`).join('')}</select></label>
            <div class="row"><button class="go" id="read-sample">Read this sample letter</button></div></div>
          <div class="panel"><h2>Your own file</h2><p class="muted small">${scans ? "A PDF, or up to 5 photos of the letter's pages, in order (JPG or PNG)." : 'Any loan letter as a PDF with selectable text.'} Never upload a real customer's letter to this demo.</p>
            <label>${scans ? 'PDF or photos' : 'PDF'}<input type="file" id="file" accept="application/pdf${scans ? ',image/png,image/jpeg' : ''}" ${scans ? `multiple title="A PDF, or up to 5 photos of the letter's pages, in order"` : 'title="A PDF with selectable text"'}></label>
            ${Shell.inDemo() ? '' : '<p class="small">No letter at hand? <a href="files/sample-loan-letter.pdf" download>Download a made-up one</a> and upload it.</p>'}</div>
          <div class="panel"${Shell.inDemo() ? '' : ' hidden'}><h2>A hard case</h2><label>Try<select id="demo">${Object.entries(demos).map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join('')}</select></label>
            <div class="row"><button class="go sec" id="read-demo">Go</button></div></div>
        </div>
        <div id="err" class="err" role="alert"></div>
        <div id="chain">${Shell.inDemo() ? '' : root.Chain.reading('todo')}</div>
        <div id="app" aria-live="polite">${intro()}</div>`);
      if (root.__uploadPreset && demos[root.__uploadPreset]) { $('demo').value = root.__uploadPreset; root.__uploadPreset = null; }
      $('read-sample').onclick = () => run(() => API.readSample($('sample').value));
      $('read-demo').onclick = () => { if ($('demo').value.includes('scan')) reading(1); run(() => API.readDemo($('demo').value)); };
      $('file').onchange = readFile;
      if (letterId && !Shell.inDemo()) finish(letterId);
    }

    async function run(call) {
      $('err').textContent = '';
      name = '';
      env.busy(true);
      try { take(await call()); } catch (e) { $('err').textContent = e.message; } finally { env.busy(false); }
    }

    /* the result opens under the three boxes, below the edge of a phone's screen: bring it into view, or it looks as if nothing happened */
    function bring() { (Shell.inDemo() ? $('app') : $('chain')).scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); }

    const chain = (state) => { if (!Shell.inDemo() && $('chain')) $('chain').innerHTML = root.Chain.reading(state); };
    function reading(n) { chain('running'); $('app').innerHTML = `<div class="notice">Reading ${name ? esc(name) : 'your letter'}${n > 1 ? ` (${n} pages)` : ''}… ${scans ? 'A photo or a scanned PDF takes a few seconds: it is read on this computer.' : 'This can take a few seconds.'}</div>`; bring(); }
    const b64 = (buf) => { let s = ''; const a = new Uint8Array(buf); for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode.apply(null, a.subarray(i, i + 32768)); return btoa(s); };

    async function readFile() {
      const fs = [...$('file').files];
      if (!fs.length) return;
      name = fs.length === 1 ? fs[0].name : `${fs.length} photos`;
      reading(fs.length);
      $('err').textContent = '';
      env.busy(true);
      try {
        const d = fs.length === 1 ? await API.readFile(await fs[0].arrayBuffer()) : await API.readPages(await Promise.all(fs.map(async (f) => b64(await f.arrayBuffer()))));
        take(d);
      } catch (e) {
        S = null;
        handover({ handover: { reason: e.status && e.status !== 0 ? e.message : 'the file could not be read', needed: 'upload the letter as a PDF, or as JPG or PNG photos of its pages' } });
      } finally { env.busy(false); $('file').value = ''; }
    }

    function take(d) { if (!d) return; if (d.handover) { S = null; handover(d); } else { S = d; editing = null; render(); } bring(); }

    function handover(d) {
      chain('stopped');
      const h = d.handover;
      $('app').innerHTML = `<div class="notice bad"><strong>I stopped and need you to take over.</strong><br>${name ? `<b>${esc(name)}</b>: ` : ''}${esc(h.reason)}.<br>What I need: ${esc(h.needed || 'please check and decide')}.<br>Nothing was calculated and nothing was saved.</div>${d.letter ? `<div class="paper">${esc(d.letter)}</div>` : ''}`;
    }

    function paper() {
      const raw = S.letter, spans = [];
      for (const f of S.fields) { if (!f.citation) continue; const i = raw.indexOf(f.citation); if (i < 0) continue; spans.push({ a: i, b: i + f.citation.length, u: f.status === 'uncertain' }); }
      spans.sort((x, y) => x.a - y.a || y.b - x.b);
      const keep = []; let end = -1;
      for (const sp of spans) { if (sp.a >= end) { keep.push(sp); end = sp.b; } }
      let out = '', pos = 0;
      for (const sp of keep) { out += esc(raw.slice(pos, sp.a)) + `<mark class="${sp.u ? 'u' : ''}">${esc(raw.slice(sp.a, sp.b))}</mark>`; pos = sp.b; }
      return out + esc(raw.slice(pos));
    }

    const cls = (st) => ({ 'entered by you': 'entered', 'checked by you': 'checked' }[st] || st);

    function card(f) {
      const c = cls(f.status);
      let body = '';
      const done = S.state === 'confirmed' || S.state === 'cancelled';
      if (done) body = `<div class="val">${esc(String(f.value ?? '—'))}</div>`;
      else if (editing === f.key) body = `<form class="editrow" data-edit="${esc(f.key)}"><input name="value" value="${esc(String(f.value ?? ''))}" aria-label="New value for ${esc(f.label)}" required>
          <input name="reason" placeholder="Why are you changing it? (optional)" aria-label="Why you are changing it"><button class="go" type="submit">Save</button><button class="go sec" type="button" data-cancel-edit>Go back</button></form>`;
      else if (f.status === 'missing') body = `<form class="editrow" data-edit="${esc(f.key)}"><input name="value" id="in-${esc(f.key)}" placeholder="${esc(f.hint || 'type it from your paper')}" aria-label="${esc(f.label)}" required><button class="go" type="submit">Save</button></form>`;
      else if (f.status === 'uncertain') body = `<div class="val">${esc(String(f.value))}</div><div class="editrow"><button class="go sec" data-check="${esc(f.key)}">I checked it</button><button class="linkish" data-open-edit="${esc(f.key)}">Edit</button></div>`;
      else body = `<div class="val">${esc(String(f.value))}</div><div class="editrow"><button class="linkish" data-open-edit="${esc(f.key)}">Edit</button></div>`;
      return `<div class="fcard ${c}"><div class="frow"><b>${esc(f.label)}</b><span class="pill ${c}">${esc(f.status)}</span></div>${body}${f.reason && f.status !== 'found' ? `<small>${esc(f.reason)}</small>` : ''}${f.problem ? `<div class="prob">Check failed: ${esc(f.problem)}</div>` : ''}</div>`;
    }

    function render() {
      chain(S.state === 'confirmed' ? 'done' : S.state === 'cancelled' ? 'stopped' : 'running');
      const m = $('mode');
      m.textContent = S.mode; m.className = 'reader-mode' + (String(S.mode).startsWith('live AI') ? ' live' : '');
      let b;
      if (S.state === 'confirmed') b = `<div class="notice ok"><strong>Confirmed.</strong> Your loan details were confirmed at ${esc(S.confirmed.at)} with ${esc(S.confirmed.changes)} change(s) recorded. ${Shell.inDemo() ? 'In the demo it is not added to anyone\'s loans: sign in, or leave the demo, to add your own.' : 'One step is left before your loan appears.'}</div><div id="addloan"></div>`;
      else if (S.state === 'cancelled') b = '<div class="notice bad"><strong>Cancelled.</strong> This loan was discarded. Nothing was saved.</div>';
      else if (!S.can_confirm) b = `<div class="notice warn"><strong>Not calculated yet.</strong><br>${S.open.length > 5 ? `I still need these from you: ${esc(S.open.join(', '))}.` : esc(S.ask).replace(/\n/g, '<br>')}<br>Nothing is assumed, not even zero.</div>`;
      else b = '<div class="notice ok"><strong>All details settled.</strong> Press Confirm these details, below. Nothing was assumed.</div>';
      const live = S.state === 'needs_you' || S.state === 'settled';
      const scan = S.scanned ? `<div class="notice"><strong>Read from a scan${S.pages > 1 ? ` (${esc(S.pages)} pages)` : ''}.</strong> The text on the left was read from your picture by OCR on this computer, so a digit or a word can be misread. Check every value against your paper before you confirm.</div>` : '';
      const read = S.fields.filter((f) => f.status !== 'missing').length;
      const part = live && read < S.fields.length && S.fields.some((f) => f.status === 'missing') ? `<div class="notice"><strong>${read} of ${S.fields.length} details read.</strong> Letters differ from bank to bank. Type the others from your paper into the red boxes.</div>` : '';
      $('app').innerHTML = `<h2>Check what was read${name ? `: ${esc(name)}` : ''}</h2><p class="muted">Your letter is on the left${S.scanned ? ', as read from the picture' : ''}. The highlighted sentences are the proof for each value on the right.</p>${scan}${part}${b}
        <div class="split"><div class="paper">${paper()}</div><div>${S.fields.map(card).join('')}</div></div>
        ${live ? `<div class="uact"><button class="go accent" id="confirm">Confirm these details</button><button class="go sec" id="cancel">Cancel: don't use this loan</button>${S.can_confirm ? '' : '<button class="linkish" id="push">Continue anyway?</button>'}<span class="muted small">The Document Reader never calculates and never decides. You do.</span></div><div id="pushbox"></div>` : ''}`;
      wire();
    }

    function wire() {
      const app = $('app');
      app.querySelectorAll('form[data-edit]').forEach((f) => {
        f.onsubmit = (e) => { e.preventDefault(); const key = f.dataset.edit; run2(() => API.edit(S.session, key, f.value.value, f.reason ? f.reason.value : '')); };
      });
      app.querySelectorAll('[data-open-edit]').forEach((b) => { b.onclick = () => { editing = b.dataset.openEdit; render(); const i = app.querySelector('form[data-edit] input'); if (i) i.focus(); }; });
      app.querySelectorAll('[data-cancel-edit]').forEach((b) => { b.onclick = () => { editing = null; render(); }; });
      app.querySelectorAll('[data-check]').forEach((b) => { b.onclick = () => run2(() => API.check(S.session, b.dataset.check)); });
      if ($('confirm')) $('confirm').onclick = async () => {
        await run2(() => API.confirm(S.session));
        if (S && S.state === 'confirmed') { bring(); if (!Shell.inDemo()) finish(S.session, $('addloan')); }
      };
      if ($('cancel')) $('cancel').onclick = () => run2(() => API.cancel(S.session));
      if ($('push')) $('push').onclick = async () => {
        try { const r = await API.carryOn(S.session); $('pushbox').innerHTML = `<div class="notice bad"><strong>I can't continue.</strong><br>${esc(r.explanation)}</div>`; }
        catch (e) { $('err').textContent = e.message; }
      };
    }

    async function run2(call) {
      $('err').textContent = '';
      env.busy(true);
      try { const d = await call(); if (d) { S = d; editing = null; render(); } } catch (e) { $('err').textContent = e.message; } finally { env.busy(false); }
    }

    // ---------------------------------------------------------------- the last step: what a letter cannot say, then the loan is in the person's portfolio (D-085)
    const EMPLOYMENT = { salaried: 'Salaried', self_employed_professional: 'Self-employed professional', self_employed_business: 'Own business' };
    const LENDERS = { public_bank: 'Public bank (such as SBI)', private_bank: 'Private bank', small_finance_bank: 'Small finance bank', housing_finance_company: 'Housing finance company', nbfc: 'NBFC', fintech: 'Fintech lender' };
    const pick = (map, chosen) => `<option value="">Choose…</option>${Object.entries(map).map(([k, v]) => `<option value="${k}"${k === chosen ? ' selected' : ''}>${esc(v)}</option>`).join('')}`;

    async function finish(letterId, slot) {
      const t0 = env.token();
      let me;
      try { me = await Shell.loadMe(true); } catch (e) { $('err').textContent = e.message; return; }
      if (env.token() !== t0) return;
      const box = slot || $('app'), letter = me.letters.find((l) => l.letter_id === letterId), a = me.about || {};
      if (!letter) { box.innerHTML = '<div class="notice bad">This confirmed letter was not found in your account. Please upload it again.</div>'; return; }
      if (letter.loan_id) { location.hash = `#/loan/${letter.loan_id}`; return; }
      const t = letter.terms || {}, n = (v) => esc(v ? String(v).replace(/\.00$/, '') : '');
      box.innerHTML = `<form class="panel addloan" id="addform"><h2>Add this loan to your portfolio</h2>
        <p class="muted">${esc([t.lender, t.loan_type ? `${F.words(t.loan_type)} loan` : '', t.amount ? F.inr(t.amount) : ''].filter(Boolean).join(' · '))}. A letter does not say these things, and LoanPilot never assumes them. Only you will see them. Please use made-up figures.</p>
        <div class="fields">
          <label>Monthly income after tax (₹)<input name="monthly_income" inputmode="decimal" required placeholder="e.g. 120000" value="${n(a.monthly_net_income_inr)}"></label>
          <label>Monthly expenses, without EMIs (₹)<input name="monthly_expenses" inputmode="decimal" required placeholder="e.g. 40000" value="${n(a.monthly_expenses_inr)}"></label>
          <label>Savings you could use (₹)<input name="savings" inputmode="decimal" required placeholder="e.g. 200000" value="${n(a.liquid_savings_inr)}"></label>
          <label>Credit score<input name="credit_score" inputmode="numeric" required placeholder="300 to 900" value="${n(a.credit_score)}"></label>
          <label>Your work<select name="employment_type" required>${pick(EMPLOYMENT, a.employment_type)}</select></label>
          ${letter.lender_known ? '' : `<label>What kind of lender is ${esc(t.lender || 'it')}?<select name="lender_type" required>${pick(LENDERS)}</select></label>`}
          ${letter.asks_rate && letter.asks_rate.rate ? `<label>Interest rate you pay today (% a year)<input name="rate_today" inputmode="decimal" required placeholder="e.g. 8.75"></label>` : ''}
        </div>
        ${letter.asks_rate && letter.asks_rate.rate ? `<p class="muted small">This loan follows ${esc(t.lender || 'the lender')}'s own rate, which LoanPilot does not know. The rate you pay is in your letter or your latest statement${t.rate ? `; it already includes the ${esc(t.rate)}% spread` : ''}.</p>` : ''}
        ${letter.asks_rate && letter.asks_rate.unchanged ? '<label class="tick"><input type="checkbox" name="rate_unchanged"> <span>My rate has been the same since the loan started.</span></label>' : ''}
        <label class="tick"><input type="checkbox" name="paid_on_time"> <span>Every EMI so far was paid on time, and nothing extra was paid. The balance is worked out from the letter, so it is right only if this is true.</span></label>
        <div class="row"><button class="go accent" type="submit" id="addgo">Add this loan and run the agents</button><button class="go sec" type="submit" id="addonly" value="only">Only add the loan</button></div>
        <p class="muted small">The agents check what changed, price your options, pick the best one and explain it. They stop at your approval.</p><div class="err" id="adderr" role="alert"></div></form>`;
      chain('done');
      $('addform').noValidate = true;
      $('addform').onsubmit = async (e) => {
        e.preventDefault();
        const f = e.currentTarget, only = e.submitter && e.submitter.id === 'addonly', v = (k) => (f.elements[k] ? f.elements[k].value.trim() : null);
        $('adderr').textContent = '';
        $('addgo').disabled = $('addonly').disabled = true;
        env.busy(true);
        try {
          const r = await API.addLoan({ letter_id: letterId, monthly_income: v('monthly_income'), monthly_expenses: v('monthly_expenses'), savings: v('savings'), credit_score: v('credit_score'),
            employment_type: v('employment_type'), lender_type: v('lender_type') || null, rate_today: v('rate_today') || null,
            rate_unchanged: !!(f.elements.rate_unchanged && f.elements.rate_unchanged.checked), paid_on_time: f.elements.paid_on_time.checked });
          await Shell.loadMe(true);
          if (!only) {
            try {
              const c = await API.fullCheck(r.borrower_id, r.loan_id);
              Shell.setBorrower(r.borrower_id); Shell.setLoan(r.loan_id); Shell.setCase(c.case_id);
              location.hash = `#/trace/${c.case_id}`;
              return;
            } catch (x) { Shell.toast(`Your loan is added. The agents could not start: ${x.message}`, 7000); }
          }
          if (only) Shell.toast('Your loan is in your portfolio.');
          location.hash = `#/portfolio/${r.borrower_id}`;
        } catch (x) { if ($('adderr')) { $('adderr').textContent = x.message; $('addgo').disabled = $('addonly').disabled = false; } } finally { env.busy(false); }
      };
    }

    return { show };
  };
})(window);
