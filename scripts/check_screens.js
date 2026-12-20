// Drives screens 1 to 3 of a RUNNING backend in a real browser (Chromium through Playwright), at a laptop size and a phone size.
// It checks what the pages show (Indian digit grouping, 171 months left, the rate story, the real 4 Dec change, a case reaching approval),
// that nothing sideways scrolls, that nothing is loaded from the internet, and that there are no console errors. It saves screenshots.
//
//   uvicorn loanpilot.backend.app:app --port 8766      (in one terminal; with no AI key it runs on the demo model)
//   node scripts/check_screens.js [http://127.0.0.1:8766] [screenshot folder] [http://127.0.0.1:8768]
//
// It also checks screen 9 (the Document Reader's page, at /upload) and the bar and footer every screen shares: the links between pages, the borrower picker,
// and that the page still works. The optional third address is the Document Reader running on its own
// (uvicorn loanpilot.agents.document_reader.webapp:app --port 8768): it must look as it always did and ask for nothing else.
//
// Needs Node and the `playwright` package. It starts three cases on the server it is pointed at, so use a throwaway data folder (LOANPILOT_DATA_DIR).
const { chromium } = require('playwright');
const BASE = process.argv[2] || 'http://127.0.0.1:8766';
const OUT = process.argv[3] || 'screenshots-check';
const STANDALONE = process.argv[4] || null;
const fs = require('fs'); fs.mkdirSync(OUT, { recursive: true });
// two photos of sample letter SL0002's pages, made by the project's own scan generator (ticket 08), for the upload check on screen 9
const PAGES = JSON.parse(require('child_process').execFileSync('python3', ['-c', 'import base64, json; from loanpilot.agents.document_reader.reader import pdf_text; '
  + 'from loanpilot.agents.document_reader.scans import letter_image, split_pages; from loanpilot.dataset.letters import LETTERS; '
  + 'print(json.dumps([base64.b64encode(p).decode() for p in split_pages(letter_image(pdf_text(LETTERS / "SL0002.pdf"), "clean"))]))']).toString());
const results = []; const note = (ok, what, extra = '') => { results.push([ok, what]); console.log((ok ? 'PASS ' : 'FAIL ') + what + (extra ? '  → ' + extra : '')); };

(async () => {
  const browser = await chromium.launch();
  for (const [name, size] of [['laptop', { width: 1366, height: 768 }], ['phone', { width: 390, height: 844 }]]) {
    const ctx = await browser.newContext({ viewport: size, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    const errors = [], external = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
    page.on('request', (r) => { if (!r.url().startsWith(BASE)) external.push(r.url()); });
    console.log(`\n=== ${name} ${size.width}x${size.height}`);

    const t0 = Date.now();
    await page.goto(BASE + '/');
    await page.waitForSelector('.pick');
    note(Date.now() - t0 < 3000, `${name}: home loads in under 3 s`, `${Date.now() - t0} ms`);
    note((await page.locator('.pick').count()) === 8, `${name}: eight demo cards`);
    await page.screenshot({ path: `${OUT}/${name}-1-home.png` });

    // screen 1
    await page.locator('.pick', { hasText: 'DC05' }).click();
    await page.waitForSelector('table');
    const p = await page.locator('main').innerText();
    note(p.includes('₹30,23,269.56'), `${name}: balance in Indian grouping`, (p.match(/₹[\d,]+\.\d\d/g) || []).slice(0, 4).join(' '));
    note(/\b171\b/.test(p), `${name}: months left shows 171 (not 162)`);
    note(!/\b162\b/.test(p), `${name}: 162 is not shown`);
    note(p.includes('18 Feb 2027') && p.includes('8.45%') && p.includes('8.95%'), `${name}: reset warning (18 Feb 2027, 8.45% to 8.95%)`);
    note(p.includes('20.91%'), `${name}: EMI burden 20.91%`);
    await page.screenshot({ path: `${OUT}/${name}-2-portfolio.png`, fullPage: true });

    // screen 2
    await page.locator('a', { hasText: 'LN00005' }).first().click();
    await page.waitForSelector('svg.chart');
    const l = await page.locator('main').innerText();
    note((await page.locator('svg.chart').count()) === 3, `${name}: three charts drawn`);
    note(/repo rate 5\.50% \+ spread 2\.95%/.test(l), `${name}: rate story "repo rate 5.50% + spread 2.95%"`);
    note(l.includes('6.00%') && l.includes('8.95%'), `${name}: benchmark now 6.00% and next rate 8.95%`);
    note(l.includes('61 EMIs paid') && /\b171\b/.test(l), `${name}: 61 EMIs paid, 171 months left`);
    const labels = await page.locator('svg.chart text').allTextContents();
    note(labels.some((t) => t.includes('₹35,00,000')), `${name}: balance chart top label is the engine's opening balance`, labels.filter((t) => t.startsWith('₹')).slice(0, 3).join(' '));
    note((await page.locator('svg.chart .ln.dashed').count()) === 1 && (await page.locator('svg.chart .ln.solid').count()) === 1, `${name}: past solid, future dashed`);
    await page.screenshot({ path: `${OUT}/${name}-3-loan.png`, fullPage: true });

    // screen 3
    await page.locator('nav a', { hasText: 'Events' }).click();
    await page.waitForSelector('#moves table');
    const e = await page.locator('main').innerText();
    note(e.includes('4 Dec 2026') && e.includes('5.50% → 6.00%'), `${name}: the real 4 Dec repo change is listed`);
    note(e.includes('7 Oct 2026'), `${name}: the 7 Oct change is listed`);
    await page.screenshot({ path: `${OUT}/${name}-4-events.png`, fullPage: true });
    await page.locator('button[data-date="2026-12-04"]').click();
    // starting a case now opens its live trace (screen 4); the approval is on its own page
    await page.waitForURL(/#\/trace\/CASE-/);
    note(true, `${name}: starting a case opens its live trace`);
    await page.waitForFunction(() => /Waiting for your approval/.test(document.body.innerText), null, { timeout: 60000 });
    await page.locator('.subnav a', { hasText: 'Approval' }).click();
    await page.waitForURL(/#\/approval\/CASE-/);
    await page.waitForSelector('main button:has-text("Approve")', { timeout: 20000 });  // the approval page itself has drawn (the bar at the bottom of other pages has no such button)
    const c = await page.locator('main').innerText();
    note(c.includes('Waiting for your approval') && c.includes('keep the end date, raise the EMI'), `${name}: a case ran to the approval and recommends "keep the end date, raise the EMI"`);
    await page.screenshot({ path: `${OUT}/${name}-5-case.png`, fullPage: true });

    const beforeDeliberate = errors.slice(); // everything so far is a real error if it shows up
    // the bonus must ask for the return, never assume it
    await page.locator('.lp-top nav a', { hasText: 'Events' }).click();
    await page.waitForSelector('#bonus');
    await page.fill('#bonus', '200000');
    await page.locator('#go-bonus').click();
    note((await page.locator('#err-bonus').innerText()).includes('never assumed'), `${name}: a bonus without a return is refused on the page`);
    await page.fill('#ret', '999');
    await page.locator('#go-bonus').click();
    await page.waitForFunction(() => document.querySelector('#err-bonus').innerText.length > 0, null, { timeout: 10000 });
    note((await page.locator('#err-bonus').innerText()).toLowerCase().includes('return'), `${name}: an impossible return is refused by the engine`, await page.locator('#err-bonus').innerText());

    // an unknown borrower is not a blank screen and not a loop
    await page.goto(BASE + '/#/portfolio/B9999');
    await page.waitForSelector('.notice.bad');
    note((await page.locator('main').innerText()).includes('there is no borrower'), `${name}: unknown borrower shows a clear message`);
    await page.locator('a', { hasText: 'Back to the start' }).click();
    await page.waitForSelector('.pick');
    note(true, `${name}: "back to the start" returns to the cards, no loop`);

    // a second visit, with the borrower remembered, goes straight to the portfolio; the bar lets a typed id work
    await page.fill('#lp-id', 'b0007');
    await page.locator('.lp-picker button').click();
    await page.waitForSelector('table');
    note((await page.locator('main').innerText()).includes('Borrower B0007'), `${name}: typing an id in the bar opens it`);

    // the bar and footer every screen shares
    await page.goto(BASE + '/#/loan/LN00005'); await page.waitForSelector('svg.chart');
    const navItems = await page.locator('.lp-top nav a').allInnerTexts();
    note(navItems.join('|') === 'Portfolio|Loan|Rules|Events|Trace|Upload a letter', `${name}: the bar has Portfolio, Loan, Rules, Events, Trace and Upload a letter`, navItems.join('|'));
    note((await page.locator('.lp-top nav a.on').innerText()) === 'Loan', `${name}: the active page is marked (Loan)`);
    note((await page.locator('#lp-foot').innerText()).includes('Demo mode') && (await page.locator('#lp-foot').innerText()).includes('not financial advice'), `${name}: the footer shows the disclaimer and the mode`);

    // screen 12: the full disclaimer and privacy note, linked from every footer
    await page.locator('#lp-foot a', { hasText: 'Disclaimer and privacy' }).click();
    await page.waitForFunction(() => { const h = document.querySelector('main h1'); return h && h.textContent === 'Disclaimer and privacy'; });
    const about = await page.locator('main').innerText();
    note(page.url().endsWith('/#/about') && (await page.locator('main h1').innerText()) === 'Disclaimer and privacy', `${name}: the footer link opens screen 12`);
    note(/not financial advice/i.test(about) && /confirm every number with your bank/i.test(about) && /cannot move money, apply for a loan or switch a loan/.test(about), `${name}: screen 12 says not advice, an estimate to confirm with the bank, and nothing can move money`);
    note(/PAN, Aadhaar/.test(about) && /\[PAN-1\]/.test(about) && /demo mode: no AI is called/.test(about) && /RBI rules R1 to R7/.test(about) && /made up/.test(about), `${name}: screen 12 lists what is hidden, says the mode, the rules' status and that the data is made up`);
    note((await page.locator('.lp-top nav a.on').count()) === 0, `${name}: no bar item is marked on screen 12`);
    await page.screenshot({ path: `${OUT}/${name}-12-about.png`, fullPage: true });
    await page.goto(BASE + '/#/loan/LN00005'); await page.waitForSelector('svg.chart');
    await page.locator('.lp-top nav a', { hasText: 'Upload a letter' }).click();
    await page.waitForFunction(() => document.querySelectorAll('#sample option').length > 0);
    note(page.url().endsWith('/upload'), `${name}: Upload a letter opens screen 9`);
    note((await page.locator('.lp-top nav a.on').innerText()) === 'Upload a letter', `${name}: screen 9 shows the same bar, with Upload a letter marked`);
    note((await page.locator('.lp-top nav a', { hasText: 'Loan' }).getAttribute('href')) === '/#/loan/LN00005', `${name}: the bar on screen 9 remembers the loan you were looking at`);
    await page.locator('.lp-top nav a', { hasText: 'Portfolio' }).click();
    await page.waitForSelector('table');
    note((await page.locator('main').innerText()).includes('Borrower B0005'), `${name}: from screen 9, Portfolio goes back to the borrower you were on`);
    // overflow: the page must not scroll sideways
    const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
    note(!wide, `${name}: no sideways scrolling on the page`);
    note(beforeDeliberate.length === 0, `${name}: no console errors in normal use`, beforeDeliberate.join(' | '));
    const later = errors.slice(beforeDeliberate.length);
    note(later.length === 2 && later.every((t) => /status of (422|404)/.test(t)), `${name}: the only console lines after that are the two failures caused on purpose (422, 404)`, later.join(' | '));
    note(external.length === 0, `${name}: nothing loaded from the internet`, external.join(' '));
    await ctx.close();
  }
  // ------------------------------------------------------------------ screen 9, in the website (/upload) and, if given, running on its own
  for (const [name, size] of [['laptop', { width: 1366, height: 800 }], ['phone', { width: 390, height: 844 }]]) {
    const ctx = await browser.newContext({ viewport: size }); const page = await ctx.newPage();
    const errors = [], external = [], dialogs = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
    page.on('dialog', async (d) => { dialogs.push(d.message()); await d.dismiss(); });
    page.on('request', (r) => { if (!r.url().startsWith(BASE)) external.push(r.url()); });
    console.log(`\n=== screen 9 in the website, ${name}`);
    await page.goto(BASE + '/upload');
    await page.waitForFunction(() => document.querySelectorAll('#sample option').length > 0 && document.querySelector('.lp-top nav a'));
    note((await page.locator('#sample option').count()) === 60, `screen 9 ${name}: the page loads and lists the 60 sample letters`);
    note((await page.locator('.lp-top').count()) === 1 && (await page.locator('#lp-foot').count()) === 1, `screen 9 ${name}: it has the shared bar and footer`);
    await page.locator('button', { hasText: 'Read this sample letter' }).click();
    await page.waitForSelector('button:has-text("Confirm these details")');
    note((await page.locator('#mode').innerText()).toLowerCase().includes('demo reader'), `screen 9 ${name}: it says plainly that this is the demo reader`);
    note(await page.locator('button:has-text("Confirm these details")').isEnabled(), `screen 9 ${name}: a clean letter can be confirmed`);
    await page.screenshot({ path: `${OUT}/${name}-screen9-ready.png`, fullPage: true });
    await page.locator('button:has-text("Confirm these details")').click();
    await page.waitForFunction(() => /confirmed/i.test(document.querySelector('#app').innerText), null, { timeout: 15000 });
    note(true, `screen 9 ${name}: Confirm works`);
    // ticket 08: a scanned photo (the demo) and two photos of a letter's pages (a real upload), both read by OCR on this computer
    note((await page.locator('#file').getAttribute('accept')).includes('image/jpeg') && (await page.locator('#file').getAttribute('multiple')) !== null, `screen 9 ${name}: the upload takes a PDF or several photos`);
    await page.selectOption('#demo', 'scan'); await page.locator('.bar0 button', { hasText: 'Go' }).click();
    await page.waitForSelector('.banner.scan', { timeout: 30000 });
    note(/Read from a scan\./.test(await page.locator('.banner.scan').innerText()) && await page.locator('button:has-text("Confirm these details")').isEnabled(), `screen 9 ${name}: the scan demo is read, says it was a scan, and can be confirmed`);
    await page.setInputFiles('#file', PAGES.map((b, i) => ({ name: `page${i + 1}.jpg`, mimeType: 'image/jpeg', buffer: Buffer.from(b, 'base64') })));
    await page.waitForFunction(() => /Read from a scan \(2 pages\)/.test((document.querySelector('.banner.scan') || {}).innerText || ''), null, { timeout: 30000 });
    const two = await page.locator('#app').innerText();
    note(/Tamarind Bank/.test(two) && await page.locator('button:has-text("Confirm these details")').isEnabled(), `screen 9 ${name}: two photos of SL0002 are read as one letter (Tamarind Bank) and can be confirmed`);
    await page.screenshot({ path: `${OUT}/${name}-screen9-scan.png`, fullPage: true });
    // the borrower picker on the bar opens a portfolio from screen 9
    await page.fill('#lp-id', 'nonsense'); await page.locator('.lp-picker button').click();
    note((await page.locator('#lp-err').innerText()).includes('looks like B0005'), `screen 9 ${name}: a bad borrower id is explained on the bar`);
    await page.fill('#lp-id', 'b0005'); await page.locator('.lp-picker button').click();
    await page.waitForSelector('table');
    note(page.url().endsWith('/#/portfolio/B0005') && (await page.locator('main').innerText()).includes('Borrower B0005'), `screen 9 ${name}: the picker on screen 9 opens that borrower's portfolio`);
    await page.goBack(); await page.waitForFunction(() => document.querySelectorAll('#sample option').length > 0);
    const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
    note(!wide, `screen 9 ${name}: no sideways scrolling`);
    note(dialogs.length === 0, `screen 9 ${name}: no error pop-ups`, dialogs.join(' | '));
    note(errors.length === 0, `screen 9 ${name}: no console errors`, errors.join(' | '));
    note(external.length === 0, `screen 9 ${name}: nothing loaded from the internet`, external.join(' '));
    await ctx.close();
  }
  if (STANDALONE) {
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 800 } }); const page = await ctx.newPage();
    const errors = [], requests = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
    page.on('request', (r) => requests.push(r.url()));
    console.log('\n=== the Document Reader running on its own');
    await page.goto(STANDALONE + '/');
    await page.waitForFunction(() => document.querySelectorAll('#sample option').length > 0);
    note((await page.locator('.lp-top').count()) === 0, 'standalone reader: no shared bar (it is the page it always was)');
    note(!requests.some((u) => u.includes('/static/')), 'standalone reader: it asks for no website files', requests.filter((u) => u.includes('/static/')).join(' '));
    await page.locator('button', { hasText: 'Read this sample letter' }).click();
    await page.waitForSelector('button:has-text("Confirm these details")');
    await page.locator('button:has-text("Confirm these details")').click();
    await page.waitForFunction(() => /confirmed/i.test(document.querySelector('#app').innerText), null, { timeout: 15000 });
    note(true, 'standalone reader: it reads a letter and Confirm works');
    note(errors.length === 0, 'standalone reader: no console errors', errors.join(' | '));
    await ctx.close();
  }
  await browser.close();
  const failed = results.filter((r) => !r[0]);
  console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error('SCRIPT ERROR', e); process.exit(2); });
