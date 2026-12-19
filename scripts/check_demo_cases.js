// Drives the eight demo cases (DC01 to DC08) through the website in a real browser (Chromium through Playwright), exactly as a person would:
// pick the borrower, open Events, fill the box the case needs, watch the trace, open every page of the case and the rules panel, and compare what
// the app saved with demo-cases/DCxx/record.json. It saves a screenshot of every page at a laptop and a phone size into demo-cases/DCxx/screens/.
//
//   LOANPILOT_DATA_DIR=<an empty folder> uvicorn loanpilot.backend.app:app --port 8801      (no ANTHROPIC_API_KEY: the demo model)
//   node scripts/check_demo_cases.js http://127.0.0.1:8801 [only DC03,DC05]
//
// It starts one case per demo borrower, so use an empty data folder. Needs Node and the `playwright` package.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const BASE = process.argv[2] || 'http://127.0.0.1:8801';
const ONLY = (process.argv[3] || '').split(',').filter(Boolean);
const ROOT = path.join(__dirname, '..', 'demo-cases');
const CASES = JSON.parse(fs.readFileSync(path.join(ROOT, 'cases.json'), 'utf8')).cases.filter((c) => !ONLY.length || ONLY.includes(c.id));

const SIZES = { laptop: [1366, 768], phone: [390, 844] };
const AUDIT = [['phone', 390, 844], ['tablet', 768, 1024], ['laptop', 1024, 768], ['wide', 1366, 768]];
let pass = 0, fail = 0, section = '';
const note = (ok, what, extra = '') => { if (ok) pass++; else { fail++; console.log(`FAIL ${section}: ${what}${extra ? '  → ' + String(extra).slice(0, 300) : ''}`); } };

// what each case must show on which page (the plan's section L7), as text the person reads; the pages are the case's own
const EXPECT = {
  DC01: { enabled: ['Trace', 'Refinance', 'Explanation', 'Approval'], refinance: ['Switch', '₹49,700.00', 'month 15 of 241', 'Teaser offer', 'Margin check: passed'], explanation: ['The answer is', 'Switch', '✓ ENGINE'] },
  DC02: { enabled: ['Trace', 'Refinance', 'Explanation', 'Approval'], refinance: ['Stay', 'No offer passes the break-even check', 'Only 11 months left'], explanation: ['The answer is', 'Stay'] },
  DC03: { enabled: ['Trace', 'Scenarios', 'Explanation', 'Approval'], scenarios: ['prepay, keep the EMI, finish sooner', '₹3,966.19', 'Prepay or invest: side by side', '7% a year, after tax', '₹1,48,621.71', '₹1,21,159.87'],
          explanation: ['₹3,966.19', 'The investment return of 7% (after tax)'], rules: ['3.50%', '4.50%', 'until 12 Sep 2026', 'Nothing in the contract goes against the rules'] },
  DC04: { enabled: ['Trace', 'Scenarios', 'Explanation', 'Approval'], scenarios: ['Prepay or invest: side by side', '7% a year, after tax', '₹10,43,086.32', '₹8,49,727.28', '₹6,65,941.86', 'you decide'], explanation: ['The investment return of 7% (after tax)'] },
  DC05: { enabled: ['Trace', 'Scenarios', 'Explanation', 'Approval'], scenarios: ['base case', '171 months', 'keep the end date, raise the EMI', '₹38,367.77', '119 months', 'benchmark +0.50 points'], explanation: ['My proposal is to', 'keep the end date, raise the EMI'] },
  DC06: { enabled: ['Trace', 'Refinance', 'Explanation', 'Approval'], refinance: ['Stay', 'About this offer', 'teaser offer', '₹15,000', "rests on the teaser's terms"], explanation: ['The answer is', 'Stay'] },
  DC07: { enabled: ['Trace', 'Explanation', 'Approval'], explanation: ['LN00009', '16.86%', '₹25,132.09', 'within 0.10 points', 'My proposal is to'], rules: [] },
  DC08: { enabled: ['Trace', 'Scenarios', 'Explanation', 'Approval'], scenarios: ['prepay, keep the EMI, finish sooner', 'Prepay or invest: side by side', '₹3,32,176.50', '₹2,67,504.57'], explanation: ['Rule flags for you', 'R5', 'flags, not legal findings'],
          rules: ['3 terms in the contract are not allowed', '3.50%', '6 months', 'R5', 'NBFC-ML, sanctioned up to Rs 50 lakh: no charges'] },
};

async function api(p, body) {
  const res = await fetch(BASE + p, body === undefined ? undefined : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(`${p}: ${res.status} ${JSON.stringify(data)}`);
  return data;
}

// the box on the Events screen each case uses (the same fields a person fills)
async function startThroughTheScreens(page, c) {
  const u = c.ui;
  await page.goto(BASE + '/#/');
  await page.waitForFunction(() => document.querySelectorAll('#lp-select option').length > 1);
  await page.selectOption('#lp-select', c.borrower_id);  // the top bar's picker opens the borrower's portfolio
  await page.waitForURL(new RegExp(`#/portfolio/${c.borrower_id}`));
  await page.locator('.lp-top nav a', { hasText: 'Events' }).click();
  await page.waitForSelector('#go-offer');
  if (u.box === 'offer') { await page.selectOption('#offer-loan', u.loan); await page.click('#go-offer'); }
  else if (u.box === 'rate') { await page.selectOption('#rate-loan', u.loan); await page.waitForSelector(`button[data-date="${u.date}"]`); await page.click(`button[data-date="${u.date}"]`); }
  else if (u.box === 'bonus') { await page.selectOption('#bonus-loan', u.loan); await page.fill('#bonus', u.amount); await page.fill('#ret', u.return_pct); await page.selectOption('#basis', u.basis); await page.click('#go-bonus'); }
  else if (u.box === 'order') { await page.fill('#order', u.amount); await page.click('#go-order'); }
  await page.waitForURL(/#\/trace\/CASE-/);
  return page.url().split('/trace/')[1];
}

const text = (page) => page.locator('main').innerText();
async function overflow(page) { return page.evaluate(() => ({ page: document.documentElement.scrollWidth - document.documentElement.clientWidth, wide: [...document.querySelectorAll('main *')].filter((e) => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1 && !e.closest('.table-wrap') && getComputedStyle(e).position !== 'fixed').length })); }

(async () => {
  const browser = await chromium.launch();
  for (const c of CASES) {
    section = c.id;
    console.log(`\n=== ${c.id}: ${c.title}`);
    const record = JSON.parse(fs.readFileSync(path.join(ROOT, c.id, 'record.json'), 'utf8'));
    const shots = path.join(ROOT, c.id, 'screens'); fs.mkdirSync(shots, { recursive: true });
    const errors = [];
    const ctx = await browser.newContext({ viewport: { width: SIZES.laptop[0], height: SIZES.laptop[1] }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push(String(e)));

    // 1. start it through the screens, like a person
    const caseId = await startThroughTheScreens(page, c);
    note(/^CASE-\d{4}$/.test(caseId), 'starting the case opens its live trace');
    await page.waitForFunction(() => /Waiting for your approval/.test(document.body.innerText), null, { timeout: 90000 });
    note(true, 'the case runs to "Waiting for your approval" with no hand-over');
    const trace = await text(page);
    note(/Number check|number check/.test(trace) && !/I stopped and need you/.test(trace), 'the trace shows the number check and no hand-over', trace.slice(0, 200));
    note((await page.locator('.lp-top nav a.on').innerText()) === 'Trace', 'the top bar marks Trace');

    // 2. what the app saved is what the stored record says
    const saved = await api(`/api/cases/${caseId}`);
    note(saved.case.state === record.state && saved.case.proposal.recommended === record.proposal.recommended, 'the app saved the same recommendation as the stored record', `${saved.case.proposal.recommended} vs ${record.proposal.recommended}`);
    note(JSON.stringify(saved.case.proposal.options) === JSON.stringify(record.proposal.options), 'and the same options');
    note(saved.case.decision == null && saved.case.state === 'waiting_for_approval', 'nothing is decided for the person');
    for (const k of ['scenarios', 'monitor', 'planner']) note(JSON.stringify(saved.extra[k] || null) === JSON.stringify(record.extra[k] || null), `the saved ${k} data equals the stored record`);

    // 3. the sub-menu: only the pages the case has data for are open
    const enabled = await page.locator('.subnav a:not(.off)').allInnerTexts();
    note(enabled.join('|') === EXPECT[c.id].enabled.join('|'), 'the sub-menu opens exactly the pages this case has', enabled.join('|'));

    // 4. every page, every size: what it must show, no sideways scroll, no console errors, a screenshot
    const pages = [...EXPECT[c.id].enabled.map((n) => n.toLowerCase())];
    const rulesLoan = c.loan_id || 'LN00009';
    for (const [sizeName, [w, h]] of Object.entries(SIZES)) {
      await page.setViewportSize({ width: w, height: h });
      for (const name of pages.concat(['rules'])) {
        const url = name === 'rules' ? `/#/rules/${rulesLoan}` : `/#/${name}/${caseId}`;
        await page.goto(BASE + url);
        await page.waitForSelector(name === 'rules' ? '.rulecard' : '.casehead', { timeout: 20000 });
        await page.waitForTimeout(250);  // charts draw after layout
        const t = await text(page);
        if (sizeName === 'laptop') {
          for (const s of (EXPECT[c.id][name] || [])) note(t.includes(s), `${name} page shows "${s}"`, t.slice(0, 300));
          if (name !== 'trace' && name !== 'rules') note(await page.locator('.subnav a.on').innerText() === name[0].toUpperCase() + name.slice(1), `${name} page marks itself in the sub-menu`);
          if (name === 'approval') {
            for (const b of ['Approve', 'Change', 'Reject']) note(await page.locator('button', { hasText: b }).first().isVisible(), `the approval page offers ${b}`);
            note(t.includes(record.proposal.recommended), 'the approval page names the recommended option', t.slice(0, 200));
          }
          if (name !== 'approval' && name !== 'rules') note(await page.locator('.approvebar').count() === 1, `${name} page keeps the approval bar at the bottom`);
        }
        const o = await overflow(page);
        note(o.page <= 0 && o.wide === 0, `${name} page at ${w}x${h} does not scroll sideways`, JSON.stringify(o));
        // every chart is drawn at the real width of its own box (a chart drawn at another width shows tiny, unreadable text)
        const charts = await page.evaluate(() => [...document.querySelectorAll('.slot')].map((e) => { const s = e.querySelector('svg.chart'); return s ? [e.dataset.chart || e.dataset.be || 'chart', e.clientWidth, Number(s.getAttribute('width'))] : null; }).filter(Boolean));
        note(charts.every(([, box, drawn]) => Math.abs(Math.max(300, box) - drawn) <= 1  /* the charts are never drawn narrower than 300 px */), `${name} page at ${w}x${h}: every chart is drawn at its box's width`, JSON.stringify(charts));
        // the whole page in one picture, with the approval bar at the bottom where a person sees it (a fixed bar would float mid-page in a full-page capture)
        const full = await page.evaluate(() => Math.max(document.documentElement.scrollHeight, window.innerHeight));
        await page.setViewportSize({ width: w, height: full }); await page.waitForTimeout(200);
        await page.screenshot({ path: path.join(shots, `${sizeName}-${name === 'rules' ? 'rules-' + rulesLoan : name}.jpg`), type: 'jpeg', quality: 62 });
        await page.setViewportSize({ width: w, height: h });
      }
    }
    // 5. the rules panel for this case's loan (DC07: the personal loan it recommends)
    await page.setViewportSize({ width: 1366, height: 768 });
    await page.goto(BASE + `/#/rules/${rulesLoan}`); await page.waitForSelector('.rulecard');
    const rt = await text(page);
    for (const s of (EXPECT[c.id].rules || [])) note(rt.includes(s), `the rules page shows "${s}"`, rt.slice(0, 300));
    note((await page.locator('.lp-top nav a.on').innerText()) === 'Rules', 'the rules page marks Rules in the top bar');

    // 6. more sizes for the case's own pages: nothing sideways, nothing cut off
    for (const [n, w, h] of AUDIT) {
      await page.setViewportSize({ width: w, height: h });
      for (const name of pages) {
        await page.goto(BASE + `/#/${name}/${caseId}`); await page.waitForSelector('.casehead'); await page.waitForTimeout(150);
        const o = await overflow(page);
        note(o.page <= 0 && o.wide === 0, `${name} page at ${n} (${w}x${h}) does not scroll sideways`, JSON.stringify(o));
      }
    }
    note(errors.length === 0, 'no console errors on any page', errors.join(' | '));
    await ctx.close();
  }
  await browser.close();
  console.log(`\n${pass}/${pass + fail} checks passed`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.log('SCRIPT ERROR', e); process.exit(2); });
