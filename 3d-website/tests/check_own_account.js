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
const cards = (p) => p.locator('.card3:visible').count();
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
  note('N1', (await p.evaluate(() => document.body.dataset.sphere)) === 'empty' && (await cards(p)) === 0 && await vis(p, '#emptyhome'), 'a new account: the home page is empty and offers to upload a letter');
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
  await p.click('#addgo');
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
  note('U6', (await cards(p)) === 1 && (await text(p, '.card3.mine')).toUpperCase().includes(loan), 'home shows your one loan and nothing else');
  await p.screenshot({ path: `${OUT}/own-home.png` });

  // ---------------- a case on your own loan, live to the approval
  await go(p, `#/events/${b}`, 1400);
  await p.click('#go-offer');
  await p.waitForFunction(() => document.querySelector('main') && /Waiting for your approval/i.test(document.querySelector('main').innerText), null, { timeout: 20000 }).catch(() => {});
  const trace = await hash(p), cid = trace.split('/')[2];
  note('C1', trace.startsWith('#/trace/CASE') && (await text(p, 'main')).includes('Waiting for your approval') && (await p.locator('#trace-body > *').count()) > 0, 'a case on your loan runs live, to your approval', (await text(p, 'main')).slice(0, 300));
  for (const [page, says] of [['refinance', 'answer for'], ['explanation', 'plain words'], ['approval', 'your decision']]) { await go(p, `#/${page}/${cid}`, 1300); note('C2', (await text(p, 'main')).toLowerCase().includes(says), `${page} page`, (await text(p, 'main')).slice(0, 160)); }
  await p.locator('main button', { hasText: 'Approve' }).first().click(); await p.waitForTimeout(1500);
  note('C3', /approved/i.test(await text(p, 'main')), 'you can approve it', (await text(p, 'main')).slice(0, 200));
  await go(p, '#/', 1500);
  note('C4', (await cards(p)) === 2, 'home shows your loan and your case');

  // ---------------- see the demo and come back; the two never mix
  await p.click('#menuBtn'); await p.waitForTimeout(900); await p.click('#mdemo'); await p.waitForTimeout(1800);
  note('D1', (await cards(p)) === 21 && await vis(p, '#demoExit'), 'See the demo: the demo screens, and an Exit demo button');
  await go(p, '#/portfolio/B0005');
  note('D2', (await text(p, 'main h1')).includes('B0005') && await vis(p, '#picker'), 'demo borrowers open in the demo');
  const over = await p.evaluate(() => { const r = [...document.querySelectorAll('#top > *')].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect()); return r.some((a, i) => i && a.left < r[i - 1].right - 1) || Math.max(...r.map((x) => x.right)) > innerWidth; });
  note('D3', !over, 'the top bar fits in the demo');
  await p.screenshot({ path: `${OUT}/demo-portfolio.png` });
  await p.click('#demoExit'); await p.waitForTimeout(1600);
  note('D4', (await cards(p)) === 2 && !(await vis(p, '#demoExit')), 'Exit demo: back to your own page');
  await p.reload(); await p.waitForSelector('#splash', { state: 'detached' }); await p.waitForTimeout(1500);
  note('D5', (await cards(p)) === 2, 'still there after a reload');
  await p.click('#tourBtn'); await p.waitForTimeout(1500);
  note('D6', await vis(p, '#tour') && (await cards(p)) === 21, 'the tour runs in the demo');
  await p.click('#tour-exit'); await p.waitForTimeout(1500);
  note('D7', (await cards(p)) === 2, 'leaving the tour goes back to your own page');

  // ---------------- somebody else
  const q = await open('Ravi');
  note('P1', (await cards(q)) === 0 && await vis(q, '#emptyhome'), 'another new account is empty: it sees nothing of yours');
  for (const h of [`#/portfolio/${b}`, `#/loan/${loan}`, `#/trace/${cid}`]) { await go(q, h, 1200); const t = await text(q, 'main'); note('P2', t.includes('there is no') && !t.includes('30,23,269'), `${h} does not exist for them`, t.slice(0, 200)); }

  // ---------------- the login service does not answer: never the demo instead
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await ctx.addInitScript(() => { sessionStorage.setItem('lp.introSeen', '1'); window.LP_DEV_USER = 'Asha'; window.LP_DEV_TOKEN = 'not-checked'; });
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
  note('G5', (await cards(g)) === 21, 'a visitor can look around the demo');
  await go(g, '#/portfolio/B0001');
  note('G6', (await text(g, 'main h1')).includes('B0001'), 'and open its borrowers');
  await go(g, '#/events/B0002', 1300); await g.click('#go-offer'); await g.waitForTimeout(900);
  note('G7', (await text(g, 'main')).includes('Please sign in first'), 'starting a case asks them to sign in');
  await g.click('#demoExit'); await g.waitForTimeout(900);
  note('G8', (await hash(g)) === '#/login', 'Exit demo goes back to the login page');

  // ---------------- a phone
  const f = await open('Mira', '#/', devices['iPhone 13']);
  const fits = async (x) => x.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
  note('F1', await vis(f, '#emptyhome') && await fits(f), 'phone: the empty home page fits');
  await f.screenshot({ path: `${OUT}/phone-empty.png` });
  const fg = await open(null, '#/', devices['iPhone 13']);
  note('F2', await vis(fg, '#tourit') && await fits(fg), 'phone: the login page offers the tour');

  note('E1', errs.length === 0, 'no page errors', errs.slice(0, 5).join(' | '));
  await browser.close();
  console.log(`\n${results.filter(Boolean).length} of ${results.length} checks passed`);
  process.exit(results.every(Boolean) ? 0 : 1);
})().catch((e) => { console.error('CHECK CRASHED:', e.message); process.exit(2); });
