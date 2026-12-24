/* A person's own page and the demo (D-085), in a real browser against the real backend with test accounts (devserver_accounts.py).
     bash 3d-website/tests/run_own_account.sh        */
const { chromium, devices } = require('playwright');
const fs = require('fs'), path = require('path');
const BASE = process.argv[2] || 'http://127.0.0.1:8915/';
const OUT = process.env.OUT || path.join(require('os').tmpdir(), 'loanpilot-own-account');
fs.mkdirSync(OUT, { recursive: true });
const LETTER = path.resolve(__dirname, '../site/files/sample-loan-letter.pdf');
const results = [], errs = [];
const note = (id, ok, what, extra = '') => { results.push(!!ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${id.padEnd(5)} ${what}${!ok && extra ? '  — ' + extra : ''}`); };
const text = (p, s) => p.locator(s).first().innerText().catch(() => '');
const vis = (p, s) => p.locator(s).first().isVisible();
const cards = (p) => p.locator('.card3 .tile').count(), mine = (p) => p.locator('.card3.mine').count();
const sphere = (p) => p.evaluate(() => document.body.dataset.sphere);
const allTiles = (p) => p.evaluate(() => [...document.querySelectorAll('.card3 .tile')].map((e) => e.textContent));
const hash = (p) => p.evaluate(() => location.hash);
const go = async (p, h, ms = 1100) => { await p.evaluate((x) => { location.hash = x; }, h); await p.waitForTimeout(ms); };

(async () => {
  const browser = await chromium.launch();
  const open = async (user, at = '#/', opts = { viewport: { width: 1440, height: 900 } }) => {
    const ctx = await browser.newContext(opts);
    await ctx.addInitScript((u) => { sessionStorage.setItem('lp.introSeen', '1'); if (u) { window.LP_DEV_USER = u; window.LP_DEV_TOKEN = `test-user-${u}`; } }, user);
    const p = await ctx.newPage();
    p.on('pageerror', (e) => errs.push(e.message));
    await p.goto(BASE + at);
    await p.waitForSelector('#splash', { state: 'detached', timeout: 20000 });
    await p.waitForTimeout(1200);
    return p;
  };

  // ---------------- a new account: nothing of the demo anywhere
  const p = await open('Asha');
  const before = await allTiles(p);
  note('N1', (await sphere(p)) === 'general' && before.length === 21 && (await mine(p)) === 0 && !before.some((x) => /B00\d\d|DC0\d|LN\d/.test(x)) && await vis(p, '#emptyhome'), 'a new account: the general sphere of 21 windows, nothing of the demo borrowers, and a button to upload a letter');
  await p.screenshot({ path: `${OUT}/empty-home.png` });
  for (const [h, name] of [['#/loan', 'Loan'], ['#/rules', 'Rules'], ['#/events', 'Events'], ['#/trace', 'Trace']]) {
    await go(p, h);
    const t = await text(p, 'main');
    note('N2', t.includes('You have not added a loan yet') && !/B00\d\d|DC0\d/.test(t), `${name}: says nothing is added yet, and shows no demo borrower`, t.slice(0, 200));
  }
  note('N3', !(await vis(p, '#picker')), 'the demo borrower box is not shown');
  for (const h of ['#/portfolio/B0005', '#/loan/LN00005', '#/rules/LN00005', '#/events/B0005', '#/try']) { await go(p, h); note('N4', (await text(p, 'main h1')).includes('part of the demo'), `${h} asks to be opened in the demo`, await text(p, 'main')); }
  await go(p, '#/upload');
  note('N5', !(await vis(p, '#sample')) && !(await vis(p, '#demo')) && await vis(p, '#file'), 'Upload shows only your own file, no sample letters');

  // ---------------- the menu: everything on one line
  for (const [w, h] of [[1440, 900], [390, 844]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.click('#menuBtn'); await p.waitForTimeout(1000);
    const mid = await p.evaluate(() => [...document.querySelectorAll('#menu > div > .small-links > *')].filter((e) => !e.hidden).map((e) => { const r = document.createRange(); r.selectNodeContents(e); const b = r.getBoundingClientRect(); return { t: e.textContent, y: Math.round((b.top + b.height / 2) * 2) / 2, top: Math.round(e.getBoundingClientRect().top), size: getComputedStyle(e).fontSize }; }));
    note('M1', mid.length === 3 && new Set(mid.map((m) => m.y)).size === 1 && new Set(mid.map((m) => m.size)).size === 1, `${w}px: Disclaimer, See the demo and Sign out are on one line in one size`, JSON.stringify(mid));
    await p.screenshot({ path: `${OUT}/menu-${w}.png` });
    await p.keyboard.press('Escape'); await p.waitForTimeout(700);
  }
  await p.setViewportSize({ width: 1440, height: 900 });

  // ---------------- upload, confirm, add: the loan is on every page
  await p.setInputFiles('#file', LETTER);
  await p.waitForSelector('#confirm', { timeout: 20000 });
  await p.click('#confirm');
  await p.waitForSelector('#addform', { timeout: 10000 });
  await p.click('#addgo'); await p.waitForTimeout(900);
  note('U1', /monthly income|credit score/i.test(await text(p, '#adderr')), 'an empty form says what is missing, and nothing is assumed', await text(p, '#adderr'));
  for (const [k, v] of [['monthly_income', '1,20,000'], ['monthly_expenses', '40000'], ['savings', '200000'], ['credit_score', '780']]) await p.fill(`#addform [name=${k}]`, v);
  await p.selectOption('#addform [name=employment_type]', 'salaried');
  await p.click('#addgo'); await p.waitForTimeout(900);
  note('U2', (await text(p, '#adderr')).includes('paid on time'), 'the balance needs your word that every EMI was paid on time', await text(p, '#adderr'));
  await p.check('#addform [name=paid_on_time]');
  await p.screenshot({ path: `${OUT}/add-loan.png`, fullPage: true });
  await p.click('#addonly');
  await p.waitForFunction(() => location.hash.startsWith('#/portfolio/B9'), null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(1500);
  const port = await text(p, 'main'), b = (await hash(p)).split('/')[2];
  note('U3', port.includes('Your portfolio') && port.includes('₹1,20,000.00') && port.includes('₹30,23,269.56') && port.includes('171'), 'the loan is in your portfolio, with the engine\'s balance and months left', port.slice(0, 300));
  await p.screenshot({ path: `${OUT}/own-portfolio.png`, fullPage: true });
  const loan = (await p.locator('main a[href^="#/loan/LN9"]').first().getAttribute('href')).split('/')[2];
  await go(p, `#/loan/${loan}`, 1600);
  note('U4', (await text(p, 'main')).includes('Peacock Bank') && (await p.locator('#chart-balance svg').count()) === 1, 'its page names your bank and draws the charts', (await text(p, 'main')).slice(0, 200));
  await go(p, `#/rules/${loan}`);
  note('U5', (await text(p, 'main h1')).includes(`Rules for ${loan}`), 'its rules');
  await go(p, '#/', 1500);
  const after = await allTiles(p), changed = after.filter((x, i) => x !== before[i]);
  note('U6', after.length === 21 && (await mine(p)) === 13 && changed.length === 13 && ['Peacock Bank', '₹35,00,000', '₹31,361.24', '₹30,23,269.56', '171 months', '180 months', '8.45%'].every((v) => after.some((x) => x.includes(v))),
    'home: the 13 windows your letter and loan fill now show yours, each in its own place; the other 8 stay as they were', `${changed.length} changed, ${await mine(p)} yours: ${after.join(' | ')}`);
  await p.screenshot({ path: `${OUT}/own-home.png` });

  // ---------------- a case on your own loan, live to the approval
  await go(p, `#/events/${b}`, 1400);
  note('C0', await vis(p, '#go-full'), 'Events offers to run every agent on your loan');
  await p.click('#go-offer');
  await p.waitForFunction(() => document.querySelector('main') && /Waiting for your approval/i.test(document.querySelector('main').innerText), null, { timeout: 20000 }).catch(() => {});
  const trace = await hash(p), cid = trace.split('/')[2];
  note('C1', trace.startsWith('#/trace/CASE') && (await text(p, 'main')).includes('Waiting for your approval') && (await p.locator('#trace-body > *').count()) > 0, 'a case on your loan runs live, to your approval', (await text(p, 'main')).slice(0, 300));
  for (const [page, says] of [['refinance', 'answer for'], ['explanation', 'plain words'], ['approval', 'your decision']]) { await go(p, `#/${page}/${cid}`, 1300); note('C2', (await text(p, 'main')).toLowerCase().includes(says), `${page} page`, (await text(p, 'main')).slice(0, 160)); }
  await p.click('[data-act=approve]'); await p.waitForTimeout(500); await p.locator('button', { hasText: 'Confirm approval' }).click(); await p.waitForTimeout(1500);
  note('C3', (await text(p, '.recorded h2')).includes('You approved'), 'you can approve it', (await text(p, 'main')).slice(0, 200));
  await go(p, '#/', 1500);
  note('C4', (await mine(p)) === 14 && (await allTiles(p)).some((x) => x.includes(cid)), 'home: the window "Should I switch lenders?" now shows your case');

  // ---------------- see the demo and come back; the two never mix
  await p.click('#menuBtn'); await p.waitForTimeout(900); await p.click('#mdemo'); await p.waitForTimeout(1800);
  note('D1', (await sphere(p)) === 'demo' && (await cards(p)) === 0 && await vis(p, '#demoExit'), 'See the demo: the demo screens, and an Exit demo button');
  await go(p, '#/portfolio/B0005');
  note('D2', (await text(p, 'main h1')).includes('B0005') && await vis(p, '#picker'), 'demo borrowers open in the demo');
  const over = await p.evaluate(() => { const r = [...document.querySelectorAll('#top > *')].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect()); return r.some((a, i) => i && a.left < r[i - 1].right - 1) || Math.max(...r.map((x) => x.right)) > innerWidth; });
  note('D3', !over, 'the top bar fits in the demo');
  await p.screenshot({ path: `${OUT}/demo-portfolio.png` });
  await p.click('#demoExit'); await p.waitForTimeout(1600);
  note('D4', (await mine(p)) === 14 && !(await vis(p, '#demoExit')), 'Exit demo: back to your own page');
  await p.reload(); await p.waitForSelector('#splash', { state: 'detached' }); await p.waitForTimeout(1500);
  note('D5', (await mine(p)) === 14, 'still there after a reload');
  await p.click('#tourBtn'); await p.waitForTimeout(1500);
  note('D6', await vis(p, '#tour') && (await sphere(p)) === 'demo', 'the tour runs in the demo');
  await p.click('#tour-exit'); await p.waitForTimeout(1500);
  note('D7', (await mine(p)) === 14, 'leaving the tour goes back to your own page');

  // ---------------- somebody else
  const q = await open('Ravi');
  note('P1', (await sphere(q)) === 'general' && (await mine(q)) === 0, 'another new account sees the general sphere and nothing of yours');
  for (const h of [`#/portfolio/${b}`, `#/loan/${loan}`, `#/trace/${cid}`]) { await go(q, h, 1200); const t = await text(q, 'main'); note('P2', t.includes('there is no') && !t.includes('30,23,269'), `${h} does not exist for them`, t.slice(0, 200)); }

  // ---------------- a letter on the bank's own rate, from a bank LoanPilot does not know (found on Expo day): it asks for today's rate, then works
  {
    const w = await open('Tara', '#/upload');
    const src = await browser.newContext().then((c) => c.newPage());
    await src.setContent(`<div style="font:14px serif;line-height:2">${['FICTIONAL SAMPLE FOR DEMONSTRATION NOT ISSUED BY A REAL LENDER', 'HOME LOAN SANCTION LETTER', 'Reference: MDB-DEMO', 'Date of sanction: 19 December 2026', 'Borrower: Arjun Mehta', 'Dear Arjun Mehta,',
      'Meridian Demo Bank sanctions you a Home Loan.', 'Purpose of loan: for your personal use, not for business.', 'Lender: Meridian Demo Bank', 'Loan amount sanctioned: Rs. 45,00,000', 'Tenure: 240 months', 'First EMI is due on 5 February 2027.', 'No moratorium applies to this loan.',
      "The rate of interest is floating, linked to the lender's reference rate: Reference Rate + 0.50% per annum.", 'The rate is reset every 3 months.', 'Processing fee: Rs. 10,000 (plus GST)', 'No part-prepayment charge applies.', 'No foreclosure charge applies.', 'There is no lock-in period.'].join('<br>')}</div>`);
    const pdf = path.join(OUT, 'meridian.pdf');
    fs.writeFileSync(pdf, await src.pdf({ format: 'A4' }));
    await w.setInputFiles('#file', pdf);
    await w.waitForSelector('#app .fcard', { timeout: 20000 });
    const set = async (key, value) => {  /* whatever the scripted reader could not read is typed in, as a person would */
      const form = `form[data-edit="${key}"]`;
      if (!(await w.locator(form).count())) { if ((await w.locator(`[data-open-edit="${key}"]`).count()) === 0) return; await w.click(`[data-open-edit="${key}"]`); }
      await w.fill(`${form} [name=value]`, value); await w.click(`${form} button[type=submit]`); await w.waitForTimeout(500);
    };
    for (const [k, v] of [['benchmark', 'lender_reference_rate'], ['rate', '0.50'], ['lender', 'Meridian Demo Bank'], ['reset', '3']]) await set(k, v);
    await w.click('#confirm'); await w.waitForSelector('#addform', { timeout: 10000 });
    for (const [k, v] of [['monthly_income', '1000000'], ['monthly_expenses', '40000'], ['savings', '200000'], ['credit_score', '450']]) await w.fill(`#addform [name=${k}]`, v);
    await w.selectOption('#addform [name=employment_type]', 'salaried'); await w.selectOption('#addform [name=lender_type]', 'public_bank'); await w.check('#addform [name=paid_on_time]');
    await w.click('#addgo'); await w.waitForTimeout(800);
    note('R1', (await text(w, '#adderr')).includes('interest rate you pay today') && await vis(w, '#addform [name=rate_today]'), "a bank's own rate: the form asks for the rate you pay today", await text(w, '#adderr'));
    await w.fill('#addform [name=rate_today]', '8.75');
    await w.locator('#addform').screenshot({ path: `${OUT}/own-rate-form.png` });
    note('R2', (await w.locator('#chain li').count()) === 7 && /Document Reader/.test(await text(w, '#chain li.done')), 'the chain of agents shows the Document Reader done and six steps to come', await text(w, '#chain'));
    await w.click('#addgo');
    /* one click, and every agent works in turn on the live trace, up to the approval */
    await w.waitForFunction(() => location.hash.startsWith('#/trace/CASE'), null, { timeout: 10000 }).catch(() => {});
    const order = await w.evaluate(async () => { const lit = []; const end = Date.now() + 25000;
      while (Date.now() < end) { document.querySelectorAll('#trace-chain li.done b, #trace-chain li.waiting b').forEach((b) => { if (!lit.includes(b.textContent)) lit.push(b.textContent); }); if (document.querySelector('#trace-chain li.waiting')) break; await new Promise((r) => setTimeout(r, 30)); }
      return lit; });
    note('R3', order.join(' > ') === 'Document Reader > Refinance Monitor > Scenario agent > Planner > Explainer > Number check > You approve', 'one click runs every agent in order: Document Reader, Monitor, Scenario, Planner, Explainer, number check, your approval', order.join(' > '));
    await w.waitForTimeout(900);
    const heads = await w.evaluate(() => [...document.querySelectorAll('.tracewrap .stephead')].map((e) => `${e.querySelector('.stepn').textContent} ${e.querySelector('strong').textContent}`));
    note('R3b', heads.join(', ') === '1 Document Reader, 2 Refinance Monitor, 3 Scenario agent, 4 Planner, 5 Explainer, 6 Number check' && (await text(w, '.readercard')).includes('Meridian Demo Bank'), 'the trace has a card for each, with what the Document Reader read', heads.join(', '));
    await w.screenshot({ path: `${OUT}/full-flow.png`, fullPage: true });
    await w.screenshot({ path: `${OUT}/full-flow-top.png` });
    await w.setViewportSize({ width: 390, height: 844 }); await w.waitForTimeout(500);
    note('R3c', await w.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'the chain fits a phone');
    await w.screenshot({ path: `${OUT}/full-flow-phone.png` });
    await w.setViewportSize({ width: 1440, height: 900 });
    await w.click('#trace-chain li.waiting a'); await w.waitForTimeout(1300);
    note('R5', (await hash(w)).startsWith('#/approval/') && await vis(w, '[data-act=approve]'), 'the last step opens the approval, with its Approve button');
    await w.screenshot({ path: `${OUT}/full-approval.png` });
    await go(w, '#/', 1800);
    await w.screenshot({ path: `${OUT}/meridian-home.png` });
    note('R4', (await allTiles(w)).some((x) => x.includes('Meridian Demo Bank')) && (await allTiles(w)).some((x) => x.includes('Waiting for you')), 'its details are in the windows of the sphere');
  }

  // ---------------- the login service does not answer: never the demo instead
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await ctx.addInitScript(() => { sessionStorage.setItem('lp.introSeen', '1'); window.LP_DEV_USER = 'Asha'; window.LP_DEV_TOKEN = 'bad'; });
    await ctx.route('**/js/config.js', (r) => r.fulfill({ contentType: 'text/javascript', body: `window.LP_CONFIG={SERVER:'${BASE.replace(/\/$/, '')}',SUPABASE_URL:'PASTE-HERE',SUPABASE_PUBLISHABLE_KEY:'PASTE-HERE'};` }));
    const x = await ctx.newPage();
    await x.goto(BASE); await x.waitForSelector('#splash', { state: 'detached', timeout: 20000 }); await x.waitForTimeout(1500);
    note('X1', (await text(x, 'main')).includes("Can't check your sign-in") && (await x.evaluate(() => document.body.dataset.mode)) === 'own', 'a sign-in that cannot be checked says so, and never opens the demo', (await text(x, 'main')).slice(0, 200));
  }

  // ---------------- a visitor with no login: the demo and the whole tour
  const g = await open(null);
  note('G1', (await hash(g)) === '#/login' && await vis(g, '#tourit') && await vis(g, '#tourBtn'), 'the login page offers the Demo tour');
  await g.screenshot({ path: `${OUT}/login.png` });
  await g.click('#tourit'); await g.waitForTimeout(1500);
  const seen = [];
  for (let i = 1; i <= 10; i++) {
    await g.waitForFunction((n) => { const c = document.getElementById('tour-count'), x = document.getElementById('tour-next'); return c && c.textContent === `Step ${n} of 10` && !x.disabled; }, i, { timeout: 12000 }).catch(() => {});
    seen.push(`${await text(g, '#tour-title')}${await text(g, '#tour-err')}`);
    if (i === 9) note('G3', !(await vis(g, '#tour-act')) && (await text(g, '#tour-text')).includes('Sign in to try it'), 'reading a letter is left for people who sign in');
    if (i < 10) await g.click('#tour-next');
  }
  note('G2', (await text(g, '#tour-count')).toLowerCase() === 'step 10 of 10' && seen.every((s) => !s.includes('stops here')), 'all ten steps run without a login', seen.join(' | '));
  await g.click('#tour-next'); await g.waitForTimeout(1200);
  note('G4', (await hash(g)) === '#/login' && !(await vis(g, '#tour')), 'Finish goes back to the login page');
  await g.click('#seedemo'); await g.waitForTimeout(1500);
  note('G5', (await sphere(g)) === 'demo' && (await cards(g)) === 0, 'a visitor can look around the demo');
  await go(g, '#/portfolio/B0001');
  note('G6', (await text(g, 'main h1')).includes('B0001'), 'and open its borrowers');
  await go(g, '#/events/B0002', 1300); await g.click('#go-offer'); await g.waitForTimeout(900);
  note('G7', (await text(g, 'main')).includes('Please sign in first'), 'starting a case asks them to sign in');
  await g.click('#demoExit'); await g.waitForTimeout(900);
  note('G8', (await hash(g)) === '#/login', 'Exit demo goes back to the login page');

  // ---------------- a phone
  const f = await open('Mira', '#/', devices['iPhone 13']);
  const fits = async (x) => x.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
  note('F1', await vis(f, '#emptyhome') && await fits(f), 'phone: the home page fits');
  await f.screenshot({ path: `${OUT}/phone-empty.png` });
  const fg = await open(null, '#/', devices['iPhone 13']);
  note('F2', await vis(fg, '#tourit') && await fits(fg), 'phone: the login page offers the tour');

  note('E1', errs.length === 0, 'no page errors', errs.slice(0, 5).join(' | '));
  await browser.close();
  console.log(`\n${results.filter(Boolean).length} of ${results.length} checks passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error('CHECK CRASHED:', e.message); process.exit(2); });
