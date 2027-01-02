/* A soft shadow fades out and is not ended at a line (SP5). The pixels below and above the map are read on every page:
   from one row to the next the shadow may change a little only.  node shade.js <dist or address> ... */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
let n = 0; const bad = [];
(async () => {
  const b = await chromium.launch(), jobs = [];
  process.argv.slice(2).forEach(at => (/^http/.test(at) ? [at] : fs.readdirSync(at).filter(f => f.endsWith('.html')).sort().map(f => 'file://' + path.resolve(at, f)))
    .forEach(url => [1728, 1000, 390].forEach(w => ['light', 'dark'].forEach(t => jobs.push([url, w, t])))));
  const eye = await (await b.newContext()).newPage();
  const lane = async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) {
      const [url, w, t] = job, page = await (await b.newContext({ viewport: { width: w, height: 1000 }, colorScheme: t, reducedMotion: 'reduce' })).newPage();
      await page.goto(url); await page.waitForTimeout(500);
      const maps = await page.evaluate(() => [...document.querySelectorAll('.uix-head,.uix-map,.paper')].filter(x => x.getBoundingClientRect().height > 30).slice(0, 3).map(x => { const r = x.getBoundingClientRect(); return [r.left, r.top + scrollY, r.width, r.height]; }));
      for (const [left, top, wide, high] of maps) for (const side of ['above', 'below']) {
        const y = side === 'above' ? Math.max(0, top - 46) : top + high + 1, tall = side === 'above' ? top - 2 - y : 46;
        if (tall < 4) continue;
        /* The shadow alone: the picture with it, less the picture without it. A line is a step in seven of ten columns. */
        const clip = { x: Math.max(0, left + wide * 0.02), y, width: Math.min(wide * 0.96, w - left), height: tall }, both = [];
        for (const off of [false, true]) {
          await page.evaluate(off => { let s = document.getElementById('shade-off'); if (!s) { s = document.createElement('style'); s.id = 'shade-off'; document.head.append(s); } s.textContent = off ? '.uix-head,.uix-map,.paper{filter:opacity(1)!important}' : ''; }, off);
          both.push('data:image/png;base64,' + (await page.screenshot({ fullPage: true, clip })).toString('base64'));
        }
        const step = await eye.evaluate(async both => {
          const read = async src => { const i = new Image(); i.src = src; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height); };
          const p = await read(both[0]), q = await read(both[1]), dark = (x, y) => { const k = (y * p.width + x) * 4; return (q.data[k] + q.data[k + 1] + q.data[k + 2] - p.data[k] - p.data[k + 1] - p.data[k + 2]) / 3; };
          let most = [0, 0];
          for (let y = 1; y < p.height; y += 1) { const all = []; for (let x = 2; x < p.width - 2; x += 3) all.push(Math.abs(dark(x, y) - dark(x, y - 1))); all.sort((a, b) => a - b); const v = all[Math.floor(all.length * 0.3)]; if (v > most[0]) most = [v, y]; }
          return most;
        }, both);
        n += 1; if (step[0] > 3) bad.push(url.split('/').pop() + ' ' + w + ' ' + t + ': the shadow ' + side + ' the map ends at a line, ' + step[1] + ' px, step ' + step[0].toFixed(1));
      }
      await page.context().close();
    }
  };
  await Promise.all([1, 2, 3, 4, 5, 6].map(lane));
  bad.slice(0, 40).forEach(x => console.log(x)); console.log(n + ' checks, ' + bad.length + ' failed');
  await b.close(); process.exit(bad.length ? 1 : 0);
})();
