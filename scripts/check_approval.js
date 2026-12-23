// The approval page in a real browser, on both websites: with an approval PIN, and for a case that is someone else's.
//
//   LOANPILOT_APPROVAL_PIN=2468 LOANPILOT_DATA_DIR=<empty> uvicorn loanpilot.backend.app:app --port 8830
//   LOANPILOT_APPROVAL_PIN=2468 LOANPILOT_DATA_DIR=<empty> uvicorn devserver:app --app-dir 3d-website/tests --port 8831
//   node scripts/check_approval.js http://127.0.0.1:8830 http://127.0.0.1:8831 [screenshot folder]
const { chromium } = require('playwright');
const [OLD, SITE, OUT] = [process.argv[2] || 'http://127.0.0.1:8830', process.argv[3] || 'http://127.0.0.1:8831', process.argv[4]];
const PIN = '2468';
let pass = 0, fail = 0;
const note = (ok, what, extra) => { if (ok) pass++; else { fail++; console.log(`FAIL ${what} -> ${extra === undefined ? '' : String(extra).slice(0, 200)}`); } };
async function api(base, path, body) {
  const r = await fetch(base + path, body ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) } : undefined);
  return r.json();
}
async function aCase(base) {
  const id = (await api(base, '/api/events', { event_type: 'new_offer', borrower_id: 'B0001', loan_id: 'LN00001', detail: {} })).case_id;
  while ((await api(base, `/api/cases/${id}`)).running) await new Promise((r) => setTimeout(r, 100));
  return id;
}
const state = async (base, id) => (await api(base, `/api/cases/${id}`)).case.state;

(async () => {
  const browser = await chromium.launch();
  for (const [site, base] of [['website', OLD], ['3D site', SITE]]) {
    for (const [size, width, height] of [['laptop', 1366, 768], ['phone', 390, 844]]) {
      const where = `${site}, ${size}`;
      const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2 });
      await ctx.addInitScript(() => { sessionStorage.setItem('lp.preview', '1'); sessionStorage.setItem('lp.introSeen', '1'); });
      const page = await ctx.newPage(), errors = [];
      page.on('pageerror', (e) => errors.push(e.message));
      const id = await aCase(base);
      await page.goto(`${base}/#/approval/${id}`);
      await page.waitForSelector('[data-act="approve"]');
      await page.click('[data-act="approve"]');
      note(await page.locator('#decision-form [name=pin]').getAttribute('type') === 'password', `${where}: the PIN is asked for and hidden as it is typed`);
      await page.click('#confirm');
      await page.waitForFunction(() => document.getElementById('decision-err').textContent);
      note(/type the approval PIN/.test(await page.innerText('#decision-err')), `${where}: without the PIN nothing is decided, and it says why`, await page.innerText('#decision-err'));
      await page.fill('[name=pin]', '1111'); await page.click('#confirm');
      await page.waitForFunction(() => /not right/.test(document.getElementById('decision-err').textContent));
      note(await state(base, id) === 'waiting_for_approval', `${where}: a wrong PIN decides nothing`);
      if (OUT) await page.screenshot({ path: `${OUT}/${site.split(' ')[0]}-${size}-pin.png` });
      await page.fill('[name=pin]', PIN); await page.click('#confirm');
      await page.waitForSelector('.recorded');
      note(await state(base, id) === 'approved' && /with the approval PIN/.test(await page.innerText('.recorded')), `${where}: the right PIN approves, and the record says who decided`, await page.innerText('.recorded'));
      const wide = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      note(wide <= 1, `${where}: nothing is wider than the screen`, wide);

      const other = await aCase(base);  // the same page when the server says the case is someone else's (the hosted site's answer)
      await page.route(`**/api/cases/${other}`, async (route) => {
        const res = await route.fetch(), body = await res.json();
        body.approval = { can_decide: false, why: 'Only the person who started this case can decide it.', pin_needed: false };
        await route.fulfill({ response: res, json: body });
      });
      await page.goto(`${base}/#/approval/${other}`); await page.reload();
      await page.waitForSelector('#not-yours');
      note(await page.locator('[data-act]').count() === 0 && /Only the person who started/.test(await page.innerText('#not-yours')), `${where}: someone else's case shows no decision buttons and says why`);
      if (OUT) await page.screenshot({ path: `${OUT}/${site.split(' ')[0]}-${size}-not-yours.png` });
      note(errors.length === 0, `${where}: no script error`, errors.join('; '));
      await ctx.close();
    }
  }
  await browser.close();
  console.log(`\n${pass}/${pass + fail} checks passed`);
  process.exit(fail ? 1 : 0);
})();
