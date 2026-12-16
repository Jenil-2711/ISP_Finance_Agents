// Browser check that a lender name containing HTML is shown as plain text, never run (the web app must be running on port 8766).
// Last result 16 Dec 2026: alert fired: false, injected <img> elements: 0.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage();
  let fired = false; pg.on('dialog', async d => { fired = true; await d.dismiss(); });
  await pg.goto('http://localhost:8766/'); await pg.waitForTimeout(300);
  const letter = (await (await fetch('http://localhost:8766/api/read-sample/SL0001', {method:'POST'})).json()).letter.replace('Lender: Sparrow Small Finance Bank', 'Lender: <img src=x onerror=alert(1)>');
  const d = await (await fetch('http://localhost:8766/api/read-text', {method:'POST', body: letter})).json();
  await pg.evaluate(d2 => { S = d2; render(); }, d);
  await pg.waitForTimeout(500);
  const imgs = await pg.evaluate(() => document.querySelectorAll('.card img, .paper img').length);
  console.log('alert fired:', fired, '| injected <img> elements:', imgs, '| lender value shown as text:', await pg.evaluate(() => document.body.innerText.includes('<img src=x')));
  await b.close();
})();
