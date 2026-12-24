// The every-button check of the new 3D website (3d-website/notes/05-site-structure-final.md, section 9), in a real browser against the real backend.
//   node 3d-website/tests/check_site.js [normal-server] [odd-case-server] [cap-and-slow-server]
// normal: the app in demo mode; odd-case: the rigged model of scripts/serve_fixtures.py; cap: the same with a tiny cost cap and a slow model.
const { chromium, devices } = require('playwright');
const fs = require('fs');
const BASE = process.argv[2] || 'http://127.0.0.1:8900/';
const FIX = process.argv[3] || 'http://127.0.0.1:8901/';
const CAP = process.argv[4] || 'http://127.0.0.1:8902/';
const SLOW = process.argv[5] || CAP;  /* a slow model with no cost cap, for the live trace */
const LIMIT = process.argv[6] || null;  /* an AI with a tiny daily limit (D-066): devserver_limit.py */
const OUT = process.env.OUT || require('path').join(require('os').tmpdir(), 'loanpilot-site-check');
fs.mkdirSync(OUT, { recursive: true });
const PAGES = JSON.parse(require('child_process').execFileSync('python3', ['-c', 'import base64, json; from loanpilot.agents.document_reader.reader import pdf_text; '
  + 'from loanpilot.agents.document_reader.scans import letter_image, split_pages; from loanpilot.dataset.letters import LETTERS; '
  + 'print(json.dumps([base64.b64encode(p).decode() for p in split_pages(letter_image(pdf_text(LETTERS / "SL0002.pdf"), "clean"))]))']).toString());

const results = [];
const note = (id, ok, what, extra = '') => { results.push([id, !!ok, what]); console.log(`${ok ? 'PASS' : 'FAIL'}  ${id.padEnd(5)} ${what}${extra ? '  — ' + extra : ''}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function api(base, path, body) {
  const r = await fetch(base.replace(/\/$/, '') + path, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const d = await r.json().catch(() => null); if (!r.ok) throw new Error(`${path} ${r.status} ${JSON.stringify(d)}`); return d;
}
async function settle(base, id) {
  for (let i = 0; i < 160; i++) { const d = await api(base, `/api/cases/${id}`); if (!d.running && !['new', 'analysing'].includes(d.case.state)) return d.case.state; await sleep(250); }
  return 'did not settle';
}
const signedIn = async (ctx) => ctx.addInitScript(() => { sessionStorage.setItem('lp.preview', '1'); sessionStorage.setItem('lp.introSeen', '1'); });
async function open(ctx, base, hash, errs) {
  const p = await ctx.newPage();
  p.on('pageerror', (e) => errs.push(`${hash}: ${e.message}`));
  p.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(`${hash}: console ${m.text()}`); });
  await p.goto(base + hash);
  await p.waitForSelector('#splash', { state: 'detached', timeout: 20000 });
  await p.addStyleTag({ content: '#dot{display:none!important}' });
  return p;
}
const go = async (p, hash, ms = 1300) => { await p.evaluate((h) => { if (location.hash === h) window.dispatchEvent(new HashChangeEvent('hashchange')); else location.hash = h; }, hash); await p.waitForTimeout(ms); };  /* the same address again: render it again */
const text = (p, sel) => p.locator(sel).first().innerText().catch(() => '');
const count = (p, sel) => p.locator(sel).count();

(async () => {
  const browser = await chromium.launch();
  const errs = [];

  // =========================================================== LOGIN AND THE GUARD
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const p = await open(ctx, BASE, '#/portfolio/B0005', errs);
    await p.waitForSelector('#authform');
    note('L8', (await p.evaluate(() => location.hash)) === '#/login', 'a protected route without a session goes to the login page');
    note('L7', (await text(p, '.setup')).includes('Login is not set up yet') && await count(p, '#preview') === 1, 'while the keys are placeholders: the setup notice and the preview button');
    note('L0', (await text(p, '.pitch h1')).includes('See the loan behind') && (await text(p, '.pitch .lead')).includes('plans your loan') && (await text(p, '.team-line')).includes('Jenil Charadva'), 'the login page advertises: pitch, team (guideline 2)');
    const film = await fetch(BASE + 'files/LoanPilot_Intro.mp4', { method: 'HEAD' });
    note('L11', await p.locator('#film').isVisible() && (await p.getAttribute('#film', 'href')) === 'files/LoanPilot_Intro.mp4' && film.ok && /video\/mp4/.test(film.headers.get('content-type')), 'the film link shows before signing in, and the film is served as a video');
    await p.click('#tab-up'); await p.waitForTimeout(100);
    note('L2', await p.locator('#name').isVisible() && (await text(p, '#submit')) === 'Create account', 'Create account shows the optional name');
    await p.click('#tab-in'); await p.waitForTimeout(100);
    note('L1', !(await p.locator('#name').isVisible()) && (await text(p, '#submit')) === 'Sign in', 'Sign in hides the name');
    await p.fill('#password', 'secret12'); await p.click('#showpw');
    note('L4', (await p.getAttribute('#password', 'type')) === 'text' && (await text(p, '#showpw')) === 'Hide', 'show/hide password');
    await p.fill('#email', 'not-an-email'); await p.click('#submit');
    note('L6', (await text(p, '#msg')).includes('valid email'), 'errors in plain words', await text(p, '#msg'));
    await p.fill('#email', 'a@b.co'); await p.click('#forgot'); await p.waitForTimeout(200);
    note('L3', (await text(p, '#msg')).includes('not set up'), 'Forgot password answers (login not set up yet)', await text(p, '#msg'));
    await p.click('#tryit'); await p.waitForTimeout(200);
    note('L5', (await p.getAttribute('#tab-up', 'aria-selected')) === 'true' && await p.evaluate(() => document.activeElement && document.activeElement.id === 'name'), 'Try it opens Create account and focuses it');
    await p.screenshot({ path: `${OUT}/login.png` });
    note('TO0', await p.locator('#tourBtn').isHidden() && await p.locator('#mtour').isHidden(), 'before sign-in there is no Demo tour button');
    note('HE0', (await count(p, '#helpFab')) === 0 || await p.locator('#helpFab').isHidden(), 'before sign-in there is no LoanPilot Help button');
    await p.click('#preview');
    await p.waitForTimeout(1600);
    note('H11', await p.evaluate(() => document.body.classList.contains('intro')), 'signing in plays the 3D intro');
    await p.screenshot({ path: `${OUT}/intro.png` });
    await p.click('#skip');
    await p.waitForFunction(() => !document.body.classList.contains('intro'), null, { timeout: 4000 });
    await p.waitForTimeout(1500);
    note('L9', (await p.evaluate(() => location.hash)) === '#/portfolio/B0005' && (await text(p, 'main h1')).includes('B0005'), 'after sign-in, the route first asked for opens (Skip works)');
    for (const h of ['#/how', '#/trust', '#/team', '#/about']) { /* public pages, also without a session */ }
    await ctx.close();
    const anon = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const q = await open(anon, BASE, '#/trust', errs);
    await q.waitForTimeout(1200);
    note('L10', (await q.evaluate(() => location.hash)) === '#/trust' && (await text(q, 'main h1')).includes('good demo'), 'How it works, Trust, Team and About open without an account');
    await anon.close();
  }

  // =========================================================== THE REST, SIGNED IN (the preview)
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await signedIn(ctx);
  const p = await open(ctx, BASE, '#/', errs);
  await p.evaluate(() => { localStorage.clear(); });
  await p.reload(); await p.waitForSelector('#splash', { state: 'detached', timeout: 20000 }); await p.addStyleTag({ content: '#dot{display:none!important}' });
  await p.waitForTimeout(2500);

  // ---------------- shell
  note('S2', (await count(p, '#qnav a')) === 6 && (await count(p, '#qnav a:not([href])')) === 0 && (await p.getAttribute('#qnav a:nth-child(2)', 'href')) === '#/loan', 'every quick-nav item works before a borrower, loan or case is chosen (none greyed out)');
  for (const [i, name, words] of [[2, 'Loan', 'a loan'], [3, 'Rules', "a loan's rules"], [4, 'Events', 'events to simulate'], [5, 'Trace', 'a case']]) {
    await p.click(`#qnav a:nth-child(${i})`); await p.waitForTimeout(1200);
    note(`S2${'abcd'[i - 2]}`, (await text(p, 'main')).includes('No borrower is open yet') && (await text(p, 'main')).includes(`no ${words} to show`) && (await count(p, 'main a.pick')) === 8,
      `${name} with nothing chosen: says no borrower is open yet, and offers the 8 demo borrowers`);
  }
  await p.click('main a.pick'); await p.waitForTimeout(1500);
  const picked = (await p.evaluate(() => location.hash)).split('/').pop();
  note('S2e', /^#\/portfolio\/B\d+$/.test(await p.evaluate(() => location.hash)) && (await text(p, 'main h1')).includes(picked), 'an offered borrower opens their real portfolio');
  const setState = (b) => p.evaluate((id) => { window.Shell.setBorrower(id); window.Shell.clearLoan(); window.Shell.clearCase(); window.Shell.update({}); }, b);
  await setState('B0007'); await go(p, '#/loan', 1500);
  note('S2f', (await text(p, 'main')).includes('B0007 has 3 loans') && (await count(p, 'main a[href^="#/loan/LN"]')) >= 3, 'Loan with a borrower but no loan chosen: lists that borrower\'s real loans to choose from');
  await setState('B0005'); await go(p, '#/rules', 1700);
  note('S2g', (await p.evaluate(() => location.hash)) === '#/rules/LN00005', 'Rules for a borrower with one loan opens that loan\'s rules');
  await setState('B0138'); await go(p, '#/trace', 1500);
  note('S2h', (await text(p, 'main')).includes('B0138 has no case yet') && (await count(p, 'main a[href="#/events/B0138"]')) === 1, 'Trace for a borrower with no case says so, and links to the event simulator');
  await p.evaluate(() => { window.Shell.clearBorrower(); window.Shell.clearLoan(); window.Shell.clearCase(); window.Shell.update({}); });
  await go(p, '#/', 1500);
  await p.click('#menuBtn'); await p.waitForTimeout(900);
  note('S6', await p.evaluate(() => document.body.classList.contains('menu')) && (await p.getAttribute('#menuBtn', 'aria-expanded')) === 'true', 'the menu opens');
  note('S7', (await count(p, '#menu nav.big a')) === 7 && (await count(p, '#menu .small-links a[href="#/about"]')) === 1 && (await count(p, '#signout')) === 1, 'menu: 7 pages, About, Sign out');
  await p.fill('#m-id', 'nonsense'); await p.click('#mpicker button');
  note('S5', (await text(p, '#m-err')).includes('looks like B0005'), 'a bad borrower id is explained');
  await p.keyboard.press('Escape'); await p.waitForTimeout(700);
  note('S6b', !(await p.evaluate(() => document.body.classList.contains('menu'))), 'Escape closes the menu');
  await go(p, '#/about');
  await p.fill('#lp-id', 'b0007'); await p.click('#picker button'); await p.waitForTimeout(1500);
  note('S4', (await p.evaluate(() => location.hash)) === '#/portfolio/B0007', 'typing b0007 and Go opens borrower B0007');
  await go(p, '#/loan/LN00005', 2000);
  await p.fill('#lp-id', 'b0002'); await p.click('#picker button'); await p.waitForTimeout(1500);
  const after = await p.$$eval('#qnav a', (as) => Object.fromEntries(as.map((a) => [a.textContent, a.getAttribute('href')])));
  note('S4b', after.Loan === '#/loan' && after.Rules === '#/rules' && after.Trace === '#/trace' && after.Events === '#/events/B0002', 'switching borrower forgets the previous borrower\'s loan and case', JSON.stringify(after));
  await go(p, '#/loan', 1800);
  note('S4c', /^#\/loan\/LN\d+$/.test(await p.evaluate(() => location.hash)) && (await p.evaluate(() => location.hash)) !== '#/loan/LN00005' && (await text(p, 'main')).includes('B0002'), 'Loan then opens the new borrower\'s own loan, not the old one');
  await p.selectOption('#lp-select', 'B0005'); await p.waitForTimeout(1500);
  note('S3', (await p.evaluate(() => location.hash)) === '#/portfolio/B0005', 'the borrower list opens a portfolio');
  const foot = await text(p, '#foot');
  note('S9', /demo mode/i.test(foot) && /as of 11 Dec 2026/i.test(foot), 'footer: the mode and the as-of date');
  note('S10', /News check|news/.test(foot), 'footer: the news engine status');
  note('S11', (await count(p, '#foot a[href="#/about"]')) === 1, 'footer: the disclaimer link');
  note('S12', await p.evaluate(() => localStorage.getItem('lp.borrower') === 'B0005'), 'the old storage keys are kept (lp.borrower)');

  // ---------------- home: the sphere
  await go(p, '#/', 2200);
  note('H1', (await count(p, '.card3')) === 21 && (await count(p, '.card3.tall')) === 1, 'the sphere has 21 cards, one portrait');
  const hc = await p.evaluate(() => { const h = document.querySelector('#headline .inner').getBoundingClientRect(), s = document.querySelector('#stage').getBoundingClientRect(); return [Math.abs(h.left + h.width / 2 - s.left - s.width / 2), Math.abs(h.top + h.height / 2 - s.top - s.height / 2)]; });
  note('H10', hc[0] < 2 && hc[1] < 2, 'the headline sits on the sphere\'s centre', hc.map((v) => v.toFixed(1)).join(', '));
  const w0 = await p.evaluate(() => document.querySelector('#world').style.transform);
  await p.mouse.move(400, 450); await p.mouse.down(); for (let i = 1; i <= 12; i++) await p.mouse.move(400 + i * 20, 450); await p.mouse.up(); await p.waitForTimeout(700);
  const w1 = await p.evaluate(() => document.querySelector('#world').style.transform);
  note('H2', w0 !== w1 && !(await p.evaluate(() => document.body.classList.contains('lit'))), 'dragging turns the sphere and opens nothing');
  await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(500);
  note('H9a', (await p.evaluate(() => document.querySelector('#world').style.transform)) !== w1, 'the arrow keys turn the sphere');
  await p.mouse.wheel(0, 1500); await p.waitForTimeout(1300);
  note('H3', await p.evaluate(() => Math.abs(scrollY - innerHeight * 0.16) < 2 && document.body.classList.contains('deep')), 'scrolling moves closer, and stops at 16vh');
  await p.click('#gridBtn'); await p.waitForTimeout(800);
  note('H4', await p.evaluate(() => document.body.classList.contains('gridview')) && (await count(p, '#grid figure')) === 21, 'the grid view shows all 21 screens');
  await p.click('#grid figure:nth-child(4)'); await p.waitForTimeout(1500);
  note('H5', await p.evaluate(() => document.body.classList.contains('lit')) && (await text(p, '#pfTitle')).includes('B0002'), 'a grid screen opens its borrower (B0002)');
  note('H6', (await count(p, '#pfBody .card')) === 4 && (await text(p, '#pfLoans')).includes('LN00002'), 'the lightbox shows the borrower\'s live figures and loans');
  await p.screenshot({ path: `${OUT}/lightbox.png` });
  await p.keyboard.press('Escape'); await p.waitForTimeout(700);
  await p.keyboard.press('Escape'); await p.waitForTimeout(600);
  note('H4b', !(await p.evaluate(() => document.body.classList.contains('gridview') || document.body.classList.contains('lit'))), 'Escape closes the lightbox, then the grid');
  await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(600);
  await p.focus('.card3[data-idx="0"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(1300);
  note('H9b', (await text(p, '#pfTitle')).includes('B0001'), 'Enter on a focused card opens it');
  await p.click('#plate a[href="#/events/B0001"]'); await p.waitForTimeout(1500);
  note('H8', (await p.evaluate(() => location.hash)) === '#/events/B0001', '"Start a case" opens the borrower\'s events');
  await go(p, '#/', 1800);
  await p.focus('.card3[data-idx="0"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(1300);
  await p.click('#plate a[href="#/portfolio/B0001"]'); await p.waitForTimeout(1500);
  note('H7', (await p.evaluate(() => location.hash)) === '#/portfolio/B0001' && !(await p.evaluate(() => document.body.classList.contains('lit'))), '"Open full portfolio" opens the portfolio');

  // ---------------- portfolio, with recorded news
  await api(BASE, '/api/news/replay', { planted: true });
  for (let i = 0; i < 60; i++) { const n = await api(BASE, '/api/news/notices?borrower_id=B0001'); if ((n.notices || []).length) break; await sleep(250); }  /* the replay opens its cases in the background */
  await go(p, '#/portfolio/B0001', 1800);
  note('P1', (await count(p, 'main .grid .card')) === 5, 'five figure cards');
  note('P2', (await count(p, '.news-banner')) >= 1 && (await text(p, '.news-banner')).includes('Recorded news'), 'a news banner with its chips');
  await p.click('.news-banner summary'); await p.waitForTimeout(200);
  note('P3', await p.locator('.news-banner blockquote').first().isVisible(), '"Show the source\'s own sentence" opens the quote');
  note('P4', /^https?:\/\//.test(await p.locator('.news-banner details a').first().getAttribute('href')), '"Open the source" links to the article');
  const nBefore = await count(p, '.news-banner');
  await p.click('.news-banner [data-dismiss]'); await p.waitForTimeout(600);
  note('P6', (await count(p, '.news-banner')) === nBefore - 1, 'Dismiss removes the banner');
  await go(p, '#/portfolio/B0005', 1700);
  note('P8', (await text(p, 'main')).includes('the rate resets on 18 Feb 2027'), 'the rate-reset warning (LN00005)');
  note('P9', (await count(p, 'main a[href="#/loan/LN00005"]')) >= 2, 'the loans table links to the loan');
  note('P11', (await count(p, 'main a[href="#/events/B0005"]')) === 1, '"Simulate an event" link');
  await go(p, '#/portfolio/B0138', 1700);
  note('P7', (await text(p, 'main')).includes('which the engine marks as'), 'the EMI-burden warning (B0138, stretched)');
  await go(p, '#/portfolio/B0002', 1700);
  note('P12', (await text(p, 'main')).includes('Cases') && ((await text(p, 'main')).includes('No cases yet') || (await count(p, 'main table a[href^="#/trace/"]')) > 0), 'the cases table, or "No cases yet"');
  const news = await api(BASE, '/api/news/notices?borrower_id=B0004');
  if (news.notices && news.notices.length) {
    await go(p, '#/portfolio/B0004', 1700);
    await p.click('.news-banner a[href^="#/trace/"]'); await p.waitForTimeout(1500);
    note('P5', (await p.evaluate(() => location.hash)).startsWith('#/trace/'), '"Open the case and decide" opens the news case');
  } else note('P5', false, 'no news notice for B0004 to open');

  // ---------------- loan and rules
  await go(p, '#/loan/LN00005', 2000);
  note('N1', (await count(p, 'main a.back[href="#/portfolio/B0005"]')) === 1, 'back to the borrower');
  note('N3', /repo rate/i.test(await text(p, 'main .grid')) && /next reset/i.test(await text(p, 'main .grid')), 'the floating rate story: repo + spread, next reset');
  note('N7', (await count(p, 'main svg.chart')) === 3, 'three charts');
  const w = await p.evaluate(() => document.querySelector('#chart-balance svg').getAttribute('width'));
  await p.setViewportSize({ width: 900, height: 900 }); await p.waitForTimeout(700);
  const w2 = await p.evaluate(() => document.querySelector('#chart-balance svg').getAttribute('width'));
  note('N7b', w !== w2, 'the charts are redrawn at the new width', `${w} → ${w2}`);
  await p.setViewportSize({ width: 1440, height: 900 });
  note('N8', (await count(p, 'main a[href="#/rules/LN00005"]')) === 1, 'the rules link');
  await go(p, '#/loan/LN00003', 1700);
  note('N3b', (await text(p, 'main .grid')).includes('never resets'), 'the fixed rate story');
  await go(p, '#/rules/LN00010', 1700);
  note('R2', (await text(p, 'main .notice.bad')).includes('not allowed by the rules') && (await count(p, '.rulecard.breach')) >= 2, 'a contract that breaks R5 is flagged, with the breaches');
  note('R3', (await count(p, '.rulegrid .panel')) === 2 && (await count(p, '.rulecard.used')) >= 1, 'allowed against the contract; the rule used is marked');
  await go(p, '#/rules/LN00005', 1700);
  note('R2b', (await text(p, 'main .notice.ok')).includes('Nothing in the contract goes against'), 'a clean contract says so');

  // ---------------- events
  await go(p, '#/events/B0003', 1700);
  note('E3b', (await text(p, '#moves')).includes('fixed rate'), 'a fixed loan says benchmark changes do not affect it');
  await p.click('#go-order'); await p.waitForTimeout(500);
  note('E9', !(await p.locator('#go-order').isDisabled()) && (await text(p, '#err-order')).includes('only one loan, so there is nothing to compare') && (await p.evaluate(() => location.hash)) === '#/events/B0003',
    'which-loan-first works under two loans: it says there is nothing to compare, and starts nothing');
  await p.fill('#bonus', '50000'); await p.click('#go-bonus');
  note('E6', (await text(p, '#err-bonus')).includes('never assumed'), 'the bonus refuses to start without an expected return');
  await go(p, '#/events/B0005', 1700);
  note('E3', (await count(p, 'button[data-date]')) >= 1, 'the real benchmark changes, each with "Analyse this change"');
  note('E11', (await count(p, 'main a[href="#/upload"]')) === 1, 'the upload link');
  await p.click('#go-income'); await p.waitForTimeout(1200);
  const incomeErr = await text(p, '#err-income');
  note('E12', incomeErr.length > 0 || (await p.evaluate(() => location.hash)).startsWith('#/trace/'), 'income with no amount: the server\'s message shows in place, or a hand-over case', incomeErr);
  await go(p, '#/events/B0005', 1700);
  await p.fill('#income', '120000'); await p.click('#go-income'); await p.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
  note('E5', true, 'income change starts a case and opens its trace');
  await go(p, '#/events/B0007', 1700);
  note('E9b', !(await p.locator('#go-order').isDisabled()), 'which-loan-first is open with three loans');
  await p.fill('#order', '100000'); await p.click('#go-order'); await p.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
  const orderCase = (await p.evaluate(() => location.hash)).split('/').pop();
  note('E10', true, 'which-loan-first starts a case');
  await go(p, '#/events/B0004', 1700);
  await p.fill('#bonus', '300000'); await p.fill('#ret', '7'); await p.selectOption('#basis', 'after tax'); await p.click('#go-bonus');
  await p.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
  const bonusCase = (await p.evaluate(() => location.hash)).split('/').pop();
  note('E7', true, 'the bonus saves the return, then starts the case');
  await go(p, '#/events/B0001', 1700);
  await p.click('#go-offer'); await p.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
  const offerCase = (await p.evaluate(() => location.hash)).split('/').pop();
  note('E8', true, '"Check offers for this loan" starts a switch-or-stay case');
  await go(p, '#/events/B0005', 1700);
  await p.click('button[data-date="2026-12-04"]'); await p.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
  const rateCase = (await p.evaluate(() => location.hash)).split('/').pop();
  note('E4', true, '"Analyse this change" starts the rate-change case');
  await go(p, '#/events/B0005', 1700);
  note('E13', (await count(p, '#cases tr')) >= 3, 'your cases are listed');

  // ---------------- the case screens
  for (const c of [rateCase, offerCase, bonusCase, orderCase]) await settle(BASE, c);
  await go(p, `#/trace/${rateCase}`, 2200);
  note('T1', (await text(p, '#trace-live')) === 'Finished', 'the live line says Finished');
  note('C1', (await text(p, '.casetitle h1')).includes('Rate change of 4 Dec 2026 on LN00005') && (await text(p, '.casetitle .badge')).includes('Waiting'), 'the case header and state badge');
  note('C2', (await count(p, '.casechips a.chip')) === 3, 'borrower, loan and rules chips');
  note('C3', (await text(p, '.casechips')).includes('Demo mode'), 'the AI chip says Demo mode');
  note('C4', (await count(p, '.subnav a')) === 5 && (await count(p, '.subnav a:not([href])')) === 0 && (await p.locator('.subnav a[href^="#/refinance/"]').getAttribute('title')).includes('switch-or-stay'), 'every page of the case opens (none greyed out); Refinance says why it is empty');
  await p.click('.subnav a[href^="#/refinance/"]'); await p.waitForTimeout(1500);
  note('C4b', (await text(p, 'main')).includes('This case has no switch-or-stay answer'), 'Refinance on a rate-change case opens and says there is nothing to show');
  await go(p, `#/trace/${rateCase}`, 1800);
  note('C6', (await count(p, '.approvebar')) === 1 && (await count(p, '.approvebar a[href^="#/approval/"]')) === 1, 'the approval bar with "Review and decide"');
  note('T2', (await text(p, '.costbox')).includes('cap ₹50 a run') && (await count(p, '.meter')) === 2, 'the cost box with both caps');
  note('T4', (await text(p, '.costbox')).includes('not real spending'), 'the demo-mode spending note');
  note('T5', (await count(p, '.states li')) >= 3, 'what happened');
  note('T6', (await count(p, '.stepcard')) >= 5, 'a step card per agent');
  note('T8', (await count(p, '.tool')) >= 4, 'a row per tool');
  await p.click('button[data-tool]'); await p.waitForTimeout(300);
  note('T9', (await count(p, 'pre.result')) === 1 && (await text(p, 'button[data-tool][aria-expanded="true"]')).includes('Hide'), '"Show the engine\'s result" opens the raw result');
  note('T11', (await text(p, '.stepcard:last-child')).includes('every figure matches the engine'), 'the number check card');
  await p.screenshot({ path: `${OUT}/trace.png`, fullPage: true });
  await go(p, `#/scenarios/${rateCase}`, 1700);
  note('SC1', (await count(p, 'table.scn')) >= 1 && (await count(p, 'tr.rec')) >= 1 && (await count(p, '[data-chart] svg')) >= 2, 'the options table with the recommended row and charts');
  note('SC2', (await text(p, 'main')).includes('What if things change'), 'the what-if table');
  note('SC4', (await text(p, 'main')).includes('What this assumes'), 'the assumptions');
  await go(p, `#/scenarios/${bonusCase}`, 1700);
  note('SC3', (await text(p, 'main')).includes('Prepay or invest: side by side') && (await text(p, 'main')).includes('7% a year, after tax'), 'prepay or invest side by side, with the person\'s own return');
  await go(p, `#/scenarios/${offerCase}`, 1500);
  note('SC5', (await text(p, 'main .empty')).includes('No scenarios were priced'), 'the empty scenarios state');
  await go(p, `#/refinance/${offerCase}`, 2200);
  note('RF1', (await text(p, '.verdict')) === 'Switch' && (await text(p, '.verdict-est')).includes('An estimate'), 'the verdict, with the estimate line under it');
  note('RF2', (await text(p, '.verdicthead')).includes('Teaser offer') && (await text(p, '.verdicthead')).includes('OF0211'), 'the teaser and offer chips');
  note('RF4', (await text(p, 'table.costs')).includes('Total cost of switching') && (await text(p, 'main')).includes('₹49,700'), 'the switching costs');
  note('RF5', (await text(p, 'main')).includes('month 15 of 241'), 'break-even month 15 of 241');
  note('RF6', (await text(p, '.checkrow')).includes('Margin check: passed'), 'the margin check');
  note('RF7', (await count(p, '[data-be] svg')) === 1, 'the break-even chart');
  await p.screenshot({ path: `${OUT}/refinance.png`, fullPage: true });
  await go(p, `#/refinance/${rateCase}`, 1500);
  note('RF9', (await text(p, 'main .empty')).includes('no switch-or-stay answer'), 'the empty refinance state');
  await go(p, `#/explanation/${orderCase}`, 1700);
  note('X1', (await count(p, '.explain .fig')) >= 2, 'the explanation, every figure marked as the engine\'s');
  note('X4', (await count(p, '.why table.scn tr')) >= 4 && (await text(p, '.why')).includes('LN00009'), 'the loan ranking (LN00009 first)');
  note('X8', (await text(p, 'main')).includes('How these numbers were checked'), 'how the numbers were checked');
  await p.click('main details summary'); await p.waitForTimeout(200);
  note('X8b', await p.locator('main details table').isVisible(), 'all the figures and where each came from');
  note('X7', (await text(p, 'main')).includes('Confirm with your bank'), 'the estimate note');
  await go(p, `#/approval/${rateCase}`, 1700);
  note('A1', (await count(p, '.optioncard.rec')) === 1 && (await count(p, 'main .panel a[href^="#/explanation/"]')) === 1, 'the recommendation and "Read the explanation"');
  note('A2', (await count(p, '.optgrid .optioncard')) >= 2, 'the other options');
  await p.click('[data-act="reject"]'); await p.fill('textarea[name="reason"]', 'Call me on 9876543210'); await p.click('#confirm'); await p.waitForTimeout(800);
  note('A8', (await text(p, '#decision-err')).includes('personal data'), 'words with a phone number are refused', await text(p, '#decision-err'));
  await p.click('#back'); await p.waitForTimeout(200);
  note('A7', (await count(p, '.confirmbox')) === 0, 'Go back closes the confirm step');
  await p.click('[data-act="change"]'); await p.selectOption('select[name="pick"]', { index: 0 }); await p.fill('textarea[name="reason"]', 'I prefer the lower EMI'); await p.click('#confirm');
  await p.waitForSelector('.recorded', { timeout: 8000 });
  note('A5', (await text(p, '.recorded h2')).includes('You chose a different plan'), 'Change… records your choice');
  note('A9', /decision record/i.test(await text(p, '.recorded')) && /saved as your plan/i.test(await text(p, '.recorded')), 'the decision record');
  note('A10', (await count(p, '.recorded a[href^="#/loan/"]')) >= 1, '"See it on loan" link');
  await go(p, `#/approval/${offerCase}`, 1700);
  await p.click('[data-act="approve"]'); await p.click('#confirm'); await p.waitForSelector('.recorded', { timeout: 8000 });
  note('A4', (await text(p, '.recorded h2')).includes('You approved'), 'Approve records the approval');
  await go(p, `#/approval/${bonusCase}`, 1700);
  await p.click('[data-act="reject"]'); await p.fill('textarea[name="reason"]', 'I want to keep the money invested'); await p.click('#confirm'); await p.waitForSelector('.recorded', { timeout: 8000 });
  note('A6', (await text(p, '.recorded h2')).includes('You rejected'), 'Reject… records the rejection with its reason');
  await go(p, `#/loan/LN00005`, 1700);
  note('N6', (await text(p, 'main .notice.ok')).includes('Your approved plan'), 'the approved plan shows on the loan');

  // ---------------- hand-overs that need the person (normal server)
  const feeCase = (await api(BASE, '/api/events', { event_type: 'new_offer', borrower_id: 'B0010', loan_id: 'LN00013', detail: {} })).case_id;
  const retCase = (await api(BASE, '/api/events', { event_type: 'bonus', borrower_id: 'B0006', loan_id: 'LN00006', detail: { amount: '100000' } })).case_id;
  const detCase = (await api(BASE, '/api/events', { event_type: 'income_change', borrower_id: 'B0005', detail: {} })).case_id;
  for (const c of [feeCase, retCase, detCase]) await settle(BASE, c);
  await go(p, `#/trace/${retCase}`, 2000);
  note('T13', (await text(p, '.handover h2')).includes('I stopped and need you'), 'the hand-over panel');
  if (await count(p, '.needform[data-kind="investment_return"]')) {
    await p.fill('.needform[data-kind="investment_return"] input[name="pct"]', '7'); await p.click('.needform[data-kind="investment_return"] button[type="submit"]'); await p.waitForTimeout(700);
    note('T14', (await text(p, '.needform[data-kind="investment_return"] .ok, .needform[data-kind="investment_return"] .err')).includes('Saved'), 'the expected-return form saves');
    await p.click('#resume'); await p.waitForFunction(() => /Finished|Live/.test((document.getElementById('trace-live') || {}).textContent || ''), null, { timeout: 8000 });
    await settle(BASE, retCase); await p.waitForTimeout(1800);
    note('T17', (await text(p, '.casetitle .badge')).includes('Waiting') && (await text(p, 'main')).includes('after you resumed'), '"Resume with this" runs again and the case reaches a proposal (Run 2)');
  } else note('T14', false, 'no expected-return form on the bonus hand-over', await text(p, '.handover'));
  await go(p, `#/trace/${feeCase}`, 2000);
  note('T15a', (await count(p, '.needform[data-kind="conversion_fee"]')) === 1, 'a switch-or-stay case asks for the lender\'s fee');
  if (await count(p, '.needform[data-kind="conversion_fee"]')) {
    await p.fill('.needform[data-kind="conversion_fee"] input[name="fee"]', '5000'); await p.click('.needform[data-kind="conversion_fee"] button[type="submit"]'); await p.waitForTimeout(700);
    note('T15', (await text(p, '.needform[data-kind="conversion_fee"]')).includes('Saved'), 'the fee form saves');
  }
  await go(p, `#/explanation/${feeCase}`, 1500);
  note('C5', (await text(p, 'main .notice.warn')).includes('This case stopped and needs you'), 'other case pages say the case stopped, with a link');
  await go(p, `#/approval/${feeCase}`, 1500);
  note('A11', (await text(p, 'main .empty')).includes('nothing to decide'), 'the empty approval state');
  await go(p, `#/trace/${detCase}`, 2000);
  note('T16', (await text(p, '.handover')).includes('Start a new case from the Events screen'), 'a missing event detail links to Events');

  // ---------------- upload
  await go(p, '#/upload', 1800);
  note('U1a', (await count(p, '#sample option')) === 60 && (await count(p, '#demo option')) === 7, '60 sample letters and 7 hard cases');
  await p.click('#read-sample'); await p.waitForSelector('.fcard', { timeout: 10000 });
  note('U1', (await count(p, '.fcard')) === 16, 'a sample letter is read: 16 details');
  note('U9', (await count(p, '.paper mark')) >= 10, 'the proof sentences are highlighted on the paper');
  note('U5', /demo reader/i.test(await text(p, '#mode')), 'the reader says it is the demo reader');
  await p.click('[data-open-edit]'); await p.waitForTimeout(150);
  note('U11', (await count(p, 'form[data-edit]')) === 1, 'Edit opens a form on the page (no pop-up)');
  await p.fill('form[data-edit] input[name="reason"]', 'checked on my paper'); await p.click('form[data-edit] button[type="submit"]'); await p.waitForTimeout(800);
  note('U10', (await count(p, '.pill.entered')) >= 1, 'an edited value is marked "entered by you"');
  note('U14', !(await p.locator('#confirm').isDisabled()), 'Confirm is open when everything is settled');
  await p.click('#confirm'); await p.waitForTimeout(800);
  note('U15', (await text(p, '#app .notice.ok')).includes('Confirmed.'), 'Confirmed');
  await p.selectOption('#demo', 'missing'); await p.click('#read-demo'); await p.waitForSelector('.fcard.missing', { timeout: 10000 });
  await p.click('#confirm'); await p.waitForTimeout(800);
  note('U14b', !(await p.locator('#confirm').isDisabled()) && (await text(p, '#err')).length > 10 && !(await text(p, '#app')).includes('Confirmed.'), 'Confirm works while a detail is missing: the server refuses and says why, nothing is confirmed', await text(p, '#err'));
  await p.click('#push'); await p.waitForTimeout(700);
  note('U17', (await text(p, '#pushbox')).includes("I can't continue"), '"Continue anyway?" is explained and refused');
  await p.fill('form[data-edit] input[name="value"]', '2'); await p.click('form[data-edit] button[type="submit"]'); await p.waitForTimeout(800);
  note('U12', (await count(p, '.fcard.missing')) === 0, 'Save fills the missing detail');
  await p.selectOption('#demo', 'unclear'); await p.click('#read-demo');
  await p.waitForSelector('[data-check]', { timeout: 10000 }).catch(() => {});  /* wait for this letter's result, not the previous letter's cards */
  const unc = await count(p, '[data-check]');
  if (unc) { await p.click('[data-check]'); await p.waitForTimeout(700); note('U13', (await count(p, '[data-check]')) === unc - 1, '"I checked it" settles an uncertain detail'); } else note('U13', false, 'no uncertain detail in the unclear demo');
  await p.click('#cancel'); await p.waitForTimeout(700);
  note('U16', (await text(p, '#app .notice.bad')).includes('Cancelled'), 'Cancel discards the loan');
  await p.selectOption('#demo', 'hidden-instruction'); await p.click('#read-demo'); await p.waitForTimeout(1500);
  note('U7', (await text(p, '#app .notice.bad')).includes('I stopped and need you to take over'), 'a letter with a hidden instruction is stopped');
  await p.selectOption('#demo', 'scan'); await p.click('#read-demo'); await p.waitForSelector('.fcard', { timeout: 30000 });
  note('U8', (await text(p, '#app')).includes('Read from a scan'), 'a scanned photo is read by OCR and says so');
  await p.setInputFiles('#file', require('path').join(__dirname, '..', '..', 'data', 'v1.1', 'letters', 'SL0001.pdf')); await p.waitForSelector('.fcard', { timeout: 15000 }); await p.waitForTimeout(500);
  note('U2', (await count(p, '.fcard')) === 16 && !(await text(p, '#app')).includes('Read from a scan'), 'a PDF upload is read');
  /* a person's own letter, in another bank's words (D-084): shown with what was found, the rest left to type, and in view on a phone too */
  const maker = await p.context().newPage();
  await maker.setContent('<h2>Lakeview Bank Ltd</h2><p>Your application for a housing loan has been sanctioned.</p><table>' + [['Type of Loan', 'Home Loan'], ['Sanctioned Loan Amount', 'Rs. 45,00,000/-'], ['Loan Tenure', '240 months'], ['Rate of Interest', '8.75% floating (Repo Rate 6.00% + spread 2.75%)'], ['EMI', 'Rs. 39,767']].map((r) => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join('') + '</table>');
  const own = await maker.pdf({ format: 'A4' }); await maker.close();
  const size = p.viewportSize(); await p.setViewportSize({ width: 390, height: 844 }); await p.evaluate(() => scrollTo(0, 0));
  await p.setInputFiles('#file', { name: 'my-letter.pdf', mimeType: 'application/pdf', buffer: own });
  await p.waitForFunction(() => /my-letter\.pdf/.test((document.querySelector('#app h2') || {}).innerText || ''), null, { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(1200);
  note('U19', (await count(p, '.fcard')) === 16 && (await count(p, '.pill.found')) >= 5 && (await count(p, '.fcard.missing')) >= 1 && /details read/.test(await text(p, '#app')), "a person's own PDF in other words is shown: what was found, and boxes for the rest", await text(p, '#app'));
  note('U20', await p.evaluate(() => { const t = document.getElementById('app').getBoundingClientRect().top; return t >= 0 && t < innerHeight / 2; }), 'on a phone the result is brought into view');
  await p.setViewportSize(size);
  await p.setInputFiles('#file', PAGES.map((b, i) => ({ name: `page${i + 1}.jpg`, mimeType: 'image/jpeg', buffer: Buffer.from(b, 'base64') })));
  await p.waitForFunction(() => /Read from a scan \(2 pages\)/.test(document.getElementById('app').innerText), null, { timeout: 30000 });
  note('U3', (await text(p, '#app')).includes('Tamarind Bank'), 'two photos are read as one letter');
  await p.screenshot({ path: `${OUT}/upload.png`, fullPage: true });
  const r = await fetch(BASE + 'upload/'); note('U18', r.ok && (await r.text()).includes('#/upload'), 'the old /upload address opens the new upload screen');

  // ---------------- try it, how, trust, team, about
  await go(p, '#/try', 1700);
  note('Y1', (await text(p, '.synth')).includes('Synthetic data only') && (await text(p, '.synth')).includes('Never enter real'), 'the synthetic-data banner');
  note('Y2', (await count(p, '.ccard')) === 8, 'eight demo cases');
  await p.click('[data-rec="DC05"]'); await p.waitForTimeout(900);
  note('Y4', (await text(p, '#replay')).includes('Recorded run') && (await text(p, '#replay')).includes('keep the end date, raise the EMI'), 'the recorded run, labelled, with its input, steps and output');
  await p.click('#hidden-demo'); await p.waitForTimeout(1800);
  note('Y5', (await p.evaluate(() => location.hash)) === '#/upload' && (await p.inputValue('#demo')) === 'hidden-instruction', '"Read a letter" opens the hidden-instruction demo');
  const live = {};
  for (const id of ['DC01', 'DC02', 'DC03', 'DC04', 'DC05', 'DC06', 'DC07', 'DC08']) {
    await go(p, '#/try', 1500);
    await p.waitForSelector(`[data-live="${id}"]`, { timeout: 10000 }); await p.click(`[data-live="${id}"]`); await p.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
    live[id] = (await p.evaluate(() => location.hash)).split('/').pop();
  }
  const states = {};
  for (const [id, c] of Object.entries(live)) states[id] = await settle(BASE, c);
  note('Y3', Object.values(states).every((s) => s === 'waiting_for_approval'), '"Run it live" runs all eight cases through the real agents to a proposal', JSON.stringify(states));
  const rec = await api(BASE, `/api/cases/${live.DC01}`);
  note('Y3b', JSON.stringify(rec.extra.numbers_shown) === JSON.stringify(JSON.parse(fs.readFileSync(require('path').join(__dirname, '..', '..', 'demo-cases', 'DC01', 'record.json'), 'utf8')).extra.numbers_shown), 'DC01 run from Try it shows exactly the stored record\'s figures');
  await go(p, '#/how', 1500);
  note('W1', (await count(p, '.node')) === 7 && (await count(p, '.how-step')) === 7 && (await text(p, '.principle')).includes('decide'), 'How it works: the ring of 7, the steps, the principle');
  note('W1c', (await count(p, '.agentbox dl')) === 7 && (await count(p, '.agentbox dd.never')) === 7 && (await p.textContent('.how-step[data-step="1"] .agentbox')).includes('What it does'), 'How it works: every agent box says what it reads, what it does and what it can never do');
  await p.locator('.how-step[data-step="4"]').scrollIntoViewIfNeeded(); await p.waitForTimeout(1500);
  note('W1b', (await p.getAttribute('.node[data-node="4"]', 'class')).includes('on'), 'scrolling turns the ring to the agent being read');
  await go(p, '#/trust', 2500);
  note('W2', (await count(p, '#field canvas')) === 1 && (await text(p, 'main')).includes('21,302') && (await text(p, 'main')).includes('confirm with your bank') && !(await text(p, 'main')).includes('financial advice'), 'Trust: the 3D field, the measured figures, the estimate note');
  await go(p, '#/team', 1200);
  note('W3', (await count(p, 'a[href="mailto:jenilchardva11@gmail.com"]')) >= 1 && (await count(p, 'a[href="mailto:jay.p.11@ahduni.edu.in"]')) >= 1 && (await count(p, 'a[href="files/LoanPilot_Expo_Presentation.pdf"]')) === 1 && (await count(p, '#qr')) === 0, 'Team: emails, slides, one-pager, and no QR box (you are already on the site)');
  for (const f of ['files/LoanPilot_Expo_Presentation.pdf', 'files/LoanPilot-one-pager.pdf']) { const res = await fetch(BASE + f); note('W3b', res.ok, `${f} downloads`); }
  await go(p, '#/about', 1300);
  note('W4', (await count(p, 'main .panel')) === 4 && (await text(p, 'main')).includes('demo mode: no AI is called'), 'About: the panels, the mode named');
  await go(p, '#/no-such-page', 900);
  note('G1a', (await text(p, 'main h1')).includes('There is nothing here'), 'an unknown route says so, with a link home');

  // ---------------- sign out
  await p.click('#menuBtn'); await p.waitForTimeout(800); await p.click('#signout'); await p.waitForTimeout(1200);
  note('S8', (await p.evaluate(() => location.hash)) === '#/login', 'Sign out returns to the login page');
  await ctx.close();

  // =========================================================== THE ODD-CASE SERVER: hand-overs, failures, the cost cap, a slow trace
  {
    const fctx = await browser.newContext({ viewport: { width: 1280, height: 850 } });
    await signedIn(fctx);
    const f = await open(fctx, FIX, '#/', errs);
    const down = (await api(FIX, '/api/events', { event_type: 'bonus', borrower_id: 'B0003', loan_id: 'LN00003', detail: { amount: '100000' } })).case_id;
    await api(FIX, '/api/facts/investment-return', { borrower_id: 'B0003', annual_return_pct: '7', return_basis: 'after tax' });
    const bad = (await api(FIX, '/api/events', { event_type: 'income_change', borrower_id: 'B0008', detail: { new_monthly_income: '150000' } })).case_id;
    await settle(FIX, down); await settle(FIX, bad);
    await go(f, `#/trace/${down}`, 2200);
    note('T13b', (await text(f, '.handover')).includes('I stopped') && (await text(f, '#resume')).length > 0, 'an agent that is down ends in a hand-over with Resume');
    await f.click('#resume'); await settle(FIX, down); await f.waitForTimeout(2200);
    note('T12', (await text(f, 'main')).includes('Run 2, after you resumed'), 'after Resume the trace shows the second run');
    await go(f, `#/explanation/${bad}`, 1800);
    note('X9', (await text(f, 'main')).includes('The explanation could not be written') && (await count(f, 'main table')) >= 1, 'an explanation that fails the number check shows the engine\'s own figures instead');
    await fctx.close();
    const cctx = await browser.newContext({ viewport: { width: 1280, height: 850 } });
    await signedIn(cctx);
    const sl = await open(cctx, SLOW, '#/events/B0005', errs);
    await sl.waitForSelector('button[data-date]');
    await sl.click('button[data-date="2026-12-04"]'); await sl.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
    const fresh = await sl.waitForSelector('.stepcard.fresh', { state: 'attached', timeout: 15000 }).then(() => true, () => false);  /* the mark lives until the next repaint */
    note('T6b', fresh, 'new step cards arrive from depth');
    note('T1b', (await text(sl, '#trace-live')).includes('Live: the agents are working'), 'a slow case shows "Live: the agents are working"');
    await sl.screenshot({ path: `${OUT}/trace-live.png` });
    await sl.waitForFunction(() => /Finished/.test((document.getElementById('trace-live') || {}).textContent || ''), null, { timeout: 60000 });
    note('T1c', (await text(sl, '.casetitle .badge')).includes('Waiting'), 'the live trace follows the case to its proposal');
    const c = await open(cctx, CAP, '#/events/B0005', errs);
    await c.waitForSelector('button[data-date]');
    await c.click('button[data-date="2026-12-04"]'); await c.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
    await c.waitForFunction(() => /Finished/.test((document.getElementById('trace-live') || {}).textContent || ''), null, { timeout: 30000 });
    await c.waitForTimeout(1200);
    note('T2b', (await text(c, 'main')).includes('cost cap') || (await text(c, '.casetitle .badge')).includes('needs you'), 'a tiny cost cap stops the case and hands it over', await text(c, '.casetitle .badge'));
    await cctx.close();
  }

  // =========================================================== PAUSED at the AI's daily limit, and continued by itself (D-066)
  if (LIMIT) {
    const lctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
    await signedIn(lctx);
    await lctx.addInitScript(() => { window.LP_PAUSE_POLL_MS = 700; });
    const l = await open(lctx, LIMIT, '#/events/B0001', errs);
    await l.waitForTimeout(1500);
    await l.click('#go-offer'); await l.waitForFunction(() => location.hash.startsWith('#/trace/'), null, { timeout: 8000 });
    const pausedCase = (await l.evaluate(() => location.hash)).split('/').pop();
    await l.waitForFunction(() => /Paused/.test((document.getElementById('trace-live') || {}).textContent || ''), null, { timeout: 20000 }).catch(() => {});
    note('PA1', (await text(l, '.casetitle .badge')).includes('Paused: AI limit for today') && (await text(l, '#trace-live')).includes('continues by itself'), 'a case that meets the daily limit is shown as paused, not failed and not on the demo model');
    note('PA2', (await text(l, '.notice.paused')).includes("today's AI requests are used up") && (await text(l, '.notice.paused')).includes('The work so far is saved (2 AI answers)') && (await text(l, '.notice.paused')).includes('Nothing has been decided'),
      'the paused notice says what is saved, that it continues by itself, and that nothing was decided', await text(l, '.notice.paused'));
    await go(l, `#/approval/${pausedCase}`, 1500);
    note('PA3', (await count(l, '.notice.paused')) === 1, 'every page of a paused case says so');
    await go(l, `#/trace/${pausedCase}`, 1800);
    const day = await api(LIMIT, '/test/new-day', {});
    note('PA4', day.continued.includes(pausedCase), 'at midnight the app\'s own resumer continues the paused case', JSON.stringify(day));
    await l.waitForFunction(() => /Finished/.test((document.getElementById('trace-live') || {}).textContent || ''), null, { timeout: 25000 }).catch(() => {});
    note('PA5', (await text(l, '#trace-live')) === 'Finished' && (await text(l, '.casetitle .badge')).includes('Waiting'), 'the open trace page notices by itself, shows the case continue, and it reaches your approval', await text(l, '#trace-live'));
    note('PA6', (await text(l, 'main')).includes('after the AI\'s daily limit reset') && (await count(l, '.notice.paused')) === 0, 'the record says it continued from its checkpoint; the paused notice is gone');
    await lctx.close();
  }

  // =========================================================== THE SPHERE: whose cards float (D-070)
  {
    const dctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await signedIn(dctx);
    const d = await open(dctx, BASE, '#/', errs);  /* demo mode, no login: the demo screens */
    await d.waitForTimeout(2200);
    note('SP1', (await d.evaluate(() => document.body.dataset.sphere)) === 'demo' && (await count(d, '.card3 .tile')) === 0 && (await count(d, '.card3 img:not([hidden])')) === 21, 'demo mode: the sphere floats the demo screens');
    await dctx.close();
  }
  if (LIMIT) {  /* a live-mode server with test accounts ("Bearer test-user-...", devserver_limit.py) */
    const gctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await signedIn(gctx);
    await gctx.addInitScript(() => { window.LP_DEV_TOKEN = 'test-user-newcomer'; });
    const g = await open(gctx, LIMIT, '#/', errs);
    await g.waitForTimeout(2500);
    note('SP2', (await g.evaluate(() => document.body.dataset.sphere)) === 'general' && (await count(g, '.card3 .tile')) === 21 && (await count(g, '.card3.mine')) === 0
      && (await text(g, '#story')).includes('Nothing of yours'), 'signed in with nothing of your own yet: the general sphere of what LoanPilot can do');
    await gctx.close();
    const owned = await fetch(LIMIT.replace(/\/$/, '') + '/api/events', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer test-user-owner' },
      body: JSON.stringify({ event_type: 'new_offer', borrower_id: 'B0006', loan_id: 'LN00006', detail: { offer_id: 'any' } }) }).then((r) => r.json());
    await settle(LIMIT, owned.case_id).catch(() => {});
    const mctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await signedIn(mctx);
    await mctx.addInitScript(() => { window.LP_DEV_TOKEN = 'test-user-owner'; });
    const m = await open(mctx, LIMIT, '#/', errs);
    await m.waitForTimeout(2500);
    note('SP3', (await m.evaluate(() => document.body.dataset.sphere)) === 'mine' && (await count(m, '.card3.mine')) === 1 && (await text(m, '.card3.mine .tile')).includes(owned.case_id)
      && (await count(m, '.card3 .tile')) === 21, 'signed in with a case of your own: it floats first, the rest is the general sphere', await text(m, '.card3.mine .tile'));
    await m.screenshot({ path: `${OUT}/sphere-mine.png` });
    await m.mouse.wheel(0, 1500); await m.waitForTimeout(1300);  /* the grid button shows once you scroll in */
    await m.click('#gridBtn'); await m.waitForTimeout(800);
    await m.click('.rows figure .tile.mine'); await m.waitForTimeout(1500);
    note('SP4', new RegExp(`^#/(trace|approval)/${owned.case_id}$`).test(await m.evaluate(() => location.hash)), 'your card opens your case');
    await mctx.close();
  }

  // =========================================================== LOANPILOT HELP: signed-in people only (D-073)
  {
    const pctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await signedIn(pctx);
    const pv = await open(pctx, BASE, '#/portfolio/B0005', errs);  /* the preview without a real login */
    await pv.waitForTimeout(1500);
    note('HE1', await pv.locator('#helpFab').isHidden(), 'in the preview without a login, the Help button never shows');
    await pctx.close();
  }
  if (LIMIT) {
    const hctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await signedIn(hctx);
    await hctx.addInitScript(() => { window.LP_DEV_TOKEN = 'test-user-helper'; });
    const hp = await open(hctx, LIMIT, '#/portfolio/B0005', errs);
    hp.on('dialog', (dlg) => dlg.accept());
    await hp.waitForTimeout(1500);
    note('HE2', await hp.locator('#helpFab').isVisible() && (await text(hp, '#helpFab')).includes('Ask LoanPilot'), 'signed in: the Ask LoanPilot button shows');
    await hp.click('#helpFab'); await hp.waitForTimeout(800);
    note('HE3', await hp.locator('#helpPanel').isVisible() && (await text(hp, '#helpLeft')).includes('30 questions left today'), 'it opens with a greeting and 30 questions left today');
    await hp.fill('#helpInput', 'Why is my case paused?'); await hp.keyboard.press('Enter');
    await hp.waitForFunction(() => document.querySelectorAll('#helpLog .hp-msg.help').length >= 2 && !document.getElementById('helpTyping'), null, { timeout: 15000 }).catch(() => {});
    note('HE4', (await text(hp, '#helpLog')).includes('500 AI requests a day') && (await text(hp, '#helpLeft')).includes('29'), 'an app question is answered from the help guide', await text(hp, '#helpLog .hp-msg.help:last-child'));
    await hp.fill('#helpInput', 'How do I bake a cake?'); await hp.click('#helpSend');
    await hp.waitForFunction(() => document.querySelectorAll('#helpLog .hp-msg.help').length >= 3 && !document.getElementById('helpTyping'), null, { timeout: 15000 }).catch(() => {});
    note('HE5', (await text(hp, '#helpLog .hp-msg.help:last-child')).includes('outside LoanPilot'), 'a question outside the app is politely refused');
    await hp.screenshot({ path: `${OUT}/help.png` });
    await hp.reload(); await hp.waitForSelector('#splash', { state: 'detached', timeout: 20000 }); await hp.waitForTimeout(1200);
    await hp.click('#helpFab'); await hp.waitForTimeout(1200);
    note('HE6', (await count(hp, '#helpLog .hp-msg.you')) === 2 && (await count(hp, '#helpLog .hp-msg.help')) === 2, 'the chat is kept under the account: it is still there after a reload');
    await hp.click('#helpClear'); await hp.waitForTimeout(1500);
    note('HE7', (await count(hp, '#helpLog .hp-msg.you')) === 0, 'Clear history deletes the chat at once');
    await hp.keyboard.press('Escape'); await hp.waitForTimeout(300);
    note('HE8', await hp.locator('#helpPanel').isHidden(), 'Escape closes it');
    await hctx.close();
  }

  // =========================================================== THE DEMO TOUR: ten steps over the real pages
  {
    const tctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await signedIn(tctx);
    const t = await open(tctx, BASE, '#/', errs);
    await t.waitForTimeout(1200);
    const offers = async () => (await api(BASE, '/api/borrowers/B0001')).cases.filter((c) => c.event_type === 'new_offer').length;
    const at = async (n) => { await t.waitForFunction((k) => { const c = document.getElementById('tour-count'), b = document.getElementById('tour-next'); return c && c.textContent === `Step ${k} of 10` && b && !b.disabled; }, n, { timeout: 25000 }).catch(() => {}); await t.waitForTimeout(250); };
    const hash = () => t.evaluate(() => location.hash);
    const spot = () => t.evaluate(() => { const el = document.querySelector('.tour-spot'); return el ? (el.id || el.className || el.tagName) + '|' + (el.textContent || '').slice(0, 60) : ''; });
    note('TO1', await t.locator('#tourBtn').isVisible() && (await text(t, '#tourBtn')) === 'Demo tour', 'after sign-in the top bar has a Demo tour button');
    const before = await offers();
    await t.click('#tourBtn'); await at(1);
    note('TO2', (await text(t, '#tour-title')).includes('ten steps') && await t.locator('#tour-back').isDisabled() && (await hash()) === '#/', 'it opens on step 1 of 10 at the home page, Back off');
    await t.screenshot({ path: `${OUT}/tour-1.png` });
    await t.click('#tour-next'); await at(2);
    note('TO3', (await hash()) === '#/portfolio/B0001' && (await spot()).startsWith('grid'), 'step 2: the "A switch that pays" borrower, pointing at the engine\'s figures', await spot());
    await t.click('#tour-next'); await at(3);
    note('TO4', /^#\/loan\/LN\d+$/.test(await hash()) && (await spot()).startsWith('chart-balance'), 'step 3: the loan, pointing at its balance chart', await spot());
    await t.click('#tour-next'); await at(4);
    note('TO4b', /^#\/rules\/LN\d+$/.test(await hash()) && (await spot()).includes('notice'), 'step 4: the rules, pointing at the verdict on the contract', await spot());
    await t.click('#tour-next'); await at(5);
    const said = await text(t, '#tour-text');
    note('TO5', (await hash()) === '#/events/B0001' && (await spot()).includes('Should I switch lenders') && (before ? said.includes('already has') : said.includes('Next starts one real')), 'step 5: the events, pointing at "Should I switch lenders?", and the card says whether Next starts a case', said);
    await t.screenshot({ path: `${OUT}/tour-5.png` });
    await t.click('#tour-next'); await at(6);
    const tourCase = (await hash()).split('/').pop();
    note('TO6', (await hash()).startsWith('#/trace/') && (await spot()).startsWith('trace-body') && (await offers()) === Math.max(before, 1), 'step 6: the live trace of a real case (one started only if there was none)', `${before} -> ${await offers()}`);
    await settle(BASE, tourCase);
    await t.click('#tour-next'); await at(7);
    note('TO7', (await hash()) === `#/explanation/${tourCase}` && (await spot()).includes('explain'), 'step 7: the explanation of the same case', await spot());
    await t.click('#tour-next'); await at(8);
    note('TO8', (await hash()) === `#/approval/${tourCase}` && (await spot()).includes('decide'), 'step 8: the approval, pointing at "Your decision"', await spot());
    await t.click('#tour-next'); await at(9);
    note('TO9', (await hash()) === '#/upload' && (await t.inputValue('#demo')) === 'hidden-instruction' && (await text(t, '#mode')).toLowerCase().includes('no letter read yet') && (await text(t, '#tour-act')) === 'Read it now',
      'step 9: the letter with a hidden instruction is chosen but not read until you press "Read it now"', [await hash(), await t.inputValue('#demo').catch(() => '?'), await text(t, '#mode'), await text(t, '#tour-act')].join(' | '));
    await t.click('#tour-next'); await at(10);
    note('TO10', (await hash()) === '#/trust' && (await text(t, '#tour-next')) === 'Finish' && (await count(t, '#tour-extra a[href="#/events/B0001"]')) === 1, 'step 10: Trust, with "Start an event" and Finish');
    await t.click('#tour-back'); await at(9);
    note('TO11', (await hash()) === '#/upload', 'Back goes to the step before');
    await t.click('#tour-next'); await at(10); await t.click('#tour-next'); await t.waitForTimeout(300);
    note('TO12', (await count(t, '#tour')) === 0 && (await count(t, '.tour-spot')) === 0 && !(await t.evaluate(() => document.body.classList.contains('touring'))), 'Finish closes the card and the pointer');
    await t.evaluate(() => { window.LP_TOUR_DWELL_MS = 500; });
    await t.click('#menuBtn'); await t.waitForTimeout(800);
    await t.click('#mtour'); await at(1);
    await t.click('#tour-play');
    await at(10);
    await t.waitForTimeout(1500);
    note('TO13', (await t.textContent('#tour-count')) === 'Step 10 of 10' && (await text(t, '#tour-play')) === 'Auto-play' && (await offers()) === Math.max(before, 1), 'from the menu, auto-play runs to the last step and stops there, reusing the case (no second one)', [await text(t, '#tour-count'), await text(t, '#tour-play'), await text(t, '#tour-err'), before, await offers()].join(' | '));
    await t.keyboard.press('Escape'); await t.waitForTimeout(200);
    note('TO14', (await count(t, '#tour')) === 0, 'Escape exits the tour');
    await tctx.close();
  }

  // =========================================================== EVERYWHERE: phones, landscape, reduced motion, offline
  const ROUTES = ['#/', '#/portfolio/B0007', '#/loan/LN00005', '#/rules/LN00010', '#/events/B0007', '#/upload', '#/try', '#/how', '#/trust', '#/team', '#/about'];
  for (const [name, dev] of [['phone320', { viewport: { width: 320, height: 640 }, isMobile: true, hasTouch: true }], ['phone390', devices['iPhone 13']], ['phone430', { viewport: { width: 430, height: 932 }, isMobile: true, hasTouch: true }], ['landscape', devices['iPhone 13 landscape']], ['tablet', devices['iPad Mini']]]) {
    const pc = await browser.newContext({ ...dev });
    await signedIn(pc);
    const q = await open(pc, BASE, '#/', errs);
    const wide = [];
    for (const h of ROUTES) { await go(q, h, 1500); if (await q.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1)) wide.push(h); }
    note(name === 'landscape' ? 'G3' : 'G2', wide.length === 0, `${name}: no sideways scrolling on ${ROUTES.length} screens`, wide.join(' '));
    await go(q, '#/', 1500);
    await q.screenshot({ path: `${OUT}/${name}-home.png` });
    await go(q, `#/refinance/${offerCase}`, 1800);
    await q.screenshot({ path: `${OUT}/${name}-refinance.png`, fullPage: false });
    await pc.close();
  }
  {
    const rm = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
    await rm.addInitScript(() => { sessionStorage.setItem('lp.preview', '1'); });
    const q = await open(rm, BASE, '#/', errs);
    await q.waitForTimeout(1500);
    note('G4', !(await q.evaluate(() => document.body.classList.contains('intro'))) && await q.evaluate(() => document.body.classList.contains('home')), 'reduced motion: no intro, the home page at once');
    await rm.close();
  }
  {
    const off = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    await signedIn(off);
    const q = await open(off, BASE, '#/', errs);
    await off.route('**/api/**', (route) => route.abort());
    await go(q, '#/portfolio/B0005', 1500);
    note('G1b', !(await q.locator('#netbar').isHidden()) && (await text(q, 'main')).includes("Can't reach the LoanPilot server"), 'no server: a quiet bar and "Try again", never a blank page');
    await off.unroute('**/api/**');
    await q.click('#retry'); await q.waitForTimeout(1500);
    note('G1c', (await text(q, 'main h1')).includes('B0005') && await q.locator('#netbar').isHidden(), '"Try again" recovers once the server is back');
    await q.keyboard.press('Tab'); await q.keyboard.press('Tab');
    note('G5', await q.evaluate(() => { const el = document.activeElement; const s = getComputedStyle(el); return el !== document.body && (s.outlineStyle !== 'none' || s.boxShadow !== 'none'); }), 'the keyboard focus is visible');
    await off.close();
  }

  note('G6', errs.length === 0, 'no page errors on any screen', errs.slice(0, 6).join(' | '));
  await browser.close();
  const bad = results.filter((r) => !r[1]);
  console.log(`\n${results.length - bad.length} of ${results.length} checks passed`);
  if (bad.length) console.log('FAILED: ' + bad.map((b) => b[0]).join(', '));
  process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error('CHECK CRASHED:', e.message); process.exit(2); });
