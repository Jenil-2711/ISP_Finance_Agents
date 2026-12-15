// Screenshots of every state of the Document Reader screen.
// Start the app first: uvicorn loanpilot.agents.document_reader.webapp:app --port 8765
// Then: node scripts/screenshots/document_reader.js (needs the `playwright` npm package)
const { chromium } = require('playwright');
(async () => {
  const dir = require('path').join(__dirname, '..', '..', 'agents/document-reader/screenshots');
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1360, height: 900 }, deviceScaleFactor: 2 });
  const errs = []; pg.on('pageerror', e => errs.push(String(e))); pg.on('console', m => m.type() === 'error' && errs.push(m.text()));
  const shot = async n => { await pg.waitForTimeout(250); await pg.screenshot({ path: `${dir}/${n}.png`, fullPage: true }); };
  await pg.goto('http://localhost:8765/'); await pg.waitForTimeout(400);
  await shot('01-start');
  await pg.selectOption('#sample', 'SL0001'); await pg.click('text=Read this sample letter'); await pg.waitForSelector('.split'); await shot('02-clean-letter-ready');
  await pg.selectOption('#demo', 'missing'); await pg.click('text=Go'); await pg.waitForSelector('.split'); await shot('03-missing-field-blocks-confirm');
  await pg.click('text=Continue anyway?'); await pg.waitForSelector('#push .banner'); await shot('04-continue-anyway-refused');
  await pg.fill('#in-part_prepayment_charge', '0'); await pg.click('button:has-text("Save")'); await pg.waitForSelector('.banner.ok'); await shot('05-settled');
  await pg.click('text=Confirm these details'); await pg.waitForSelector('.banner.done'); await shot('06-confirmed');
  await pg.selectOption('#demo', 'unclear'); await pg.click('text=Go'); await pg.waitForSelector('.split'); await shot('07-uncertain-fields');
  await pg.selectOption('#demo', 'hidden-instruction'); await pg.click('text=Go'); await pg.waitForSelector('.banner.bad'); await shot('08-hidden-instruction-stopped');
  await pg.selectOption('#demo', 'two-loans'); await pg.click('text=Go'); await pg.waitForSelector('.banner.bad'); await shot('09-two-loans-handover');
  console.log('errors', errs); await b.close();
})();
