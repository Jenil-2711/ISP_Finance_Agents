// Screenshots of a finished Roast Room session (the room app: github.com/nateherkai/roast-room, `npm start`, port 4730).
// Copy agents/document-reader/roast-room/ into the room's sessions/ folder first. Then: node scripts/screenshots/roast_room.js
const { chromium } = require('playwright');
(async () => {
  const dir = require('path').join(__dirname, '..', '..', 'agents/document-reader/roast-room/screenshots');
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1360, height: 860 }, deviceScaleFactor: 2 });
  const errs = []; pg.on('pageerror', e => errs.push(String(e)));
  await pg.goto('http://localhost:4730/'); await pg.waitForTimeout(1500);
  await pg.screenshot({ path: `${dir}/01-room-open.png` });
  await pg.click('text=Past sessions'); await pg.waitForTimeout(600);
  await pg.screenshot({ path: `${dir}/02-past-sessions.png` });
  await pg.click('text=LoanPilot first agent, built to sell'); await pg.waitForTimeout(2500);
  await pg.screenshot({ path: `${dir}/03-council-starting.png` });
  for (let i = 0; i < 40; i++) {
    const skip = pg.locator('text=Skip ahead').first();
    if (await skip.count() === 0 || !(await skip.isVisible())) break;
    await skip.click(); await pg.waitForTimeout(700);
    if (i === 3) await pg.screenshot({ path: `${dir}/04-debate.png` });
  }
  await pg.waitForTimeout(1500);
  await pg.screenshot({ path: `${dir}/05-verdict.png`, fullPage: true });
  console.log('errors', errs, await pg.evaluate(() => document.body.innerText.slice(0, 300)));
  await b.close();
})();
