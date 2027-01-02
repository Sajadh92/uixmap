/* Chosen has one look on every page, and the ring of the keyboard does not stay on it after a press with the mouse (LK8).
   node chosen.js <dist> */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const dist = path.resolve(process.argv[2]);
let n = 0; const bad = [];
const is = (what, ok) => { n += 1; if (!ok) bad.push(what); };
(async () => {
  const b = await chromium.launch(), jobs = [];
  fs.readdirSync(dist).filter(f => f.endsWith('.html')).forEach(f => ['light', 'dark'].forEach(t => jobs.push([f, t])));
  const lane = async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) {
      const [f, t] = job, at = f + ' ' + t, page = await (await b.newContext({ viewport: { width: 1500, height: 950 }, colorScheme: t })).newPage();
      page.on('pageerror', e => bad.push(at + ' ' + e.message));
      await page.goto('file://' + path.join(dist, f)); await page.waitForTimeout(500);
      await page.evaluate(() => { const g = document.querySelector('.uix-gear'), m = document.querySelector('.uix-more'); if (m) m.click(); if (g) g.click(); });
      await page.waitForTimeout(350);
      const looks = await page.evaluate(() => [...document.querySelectorAll(':is(.uix-chips,.seg,.uix-pair) button:is([aria-pressed="true"],[aria-checked="true"]),.uix-turn[aria-pressed="true"]')].filter(x => !x.dataset.st && !x.closest('.frame')).map(x => {
        const s = getComputedStyle(x), c = document.createElement('canvas').getContext('2d'); c.canvas.width = c.canvas.height = 1; c.fillStyle = s.backgroundColor; c.fillRect(0, 0, 1, 1);
        return [x.textContent.trim().slice(0, 20), [...c.getImageData(0, 0, 1, 1).data].slice(0, 3), /inset/.test(s.boxShadow)]; }));
      looks.forEach(l => { is(at + ' "' + l[0] + '" has another ground: ' + l[1] + ', not ' + looks[0][1], l[1].every((v, i) => Math.abs(v - looks[0][1][i]) < 14)); is(at + ' "' + l[0] + '" has no edge', l[2]); });
      await page.keyboard.press('Escape'); await page.keyboard.press('Escape'); await page.waitForTimeout(350);
      for (const row of ['.seg', '.uix-chips']) {
        const one = page.locator(row + ' button:visible').nth(1);
        if (!await one.count()) continue;
        const ring = () => page.evaluate(() => { const a = document.activeElement, s = getComputedStyle(a); return a.localName === 'button' && s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0 && !/, 0\)$|transparent/.test(s.outlineColor); });
        await page.keyboard.press('Tab'); await one.click({ timeout: 3000 }).catch(() => {}); await page.waitForTimeout(150); await page.keyboard.press('Shift'); await page.waitForTimeout(60);
        is(at + ' the ring stays on ' + row + ' after the mouse', !await ring());
        await page.keyboard.press('Tab'); await page.waitForTimeout(60);
        is(at + ' the ring comes back with Tab after ' + row, await page.evaluate(() => { const a = document.activeElement; return a === document.body || a.localName === 'iframe' || a.matches(':focus-visible'); }));
      }
      await page.context().close();
    }
  };
  await Promise.all([1, 2, 3, 4, 5, 6].map(lane));
  bad.slice(0, 40).forEach(x => console.log(x)); console.log(n + ' checks, ' + bad.length + ' failed');
  await b.close(); process.exit(bad.length ? 1 : 0);
})();
