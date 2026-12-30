/* Writes plugins/uixmap/data/styles/<id>.webp: one small picture of every style, for the questions board of the plugin.
   The same finished screen in each style, so that only the style differs.
     python3 site/build.py && node site/tools/pictures.js          all styles
     node site/tools/pictures.js clean,bold                        only these
   Needs Playwright with Chromium, and the network for the fonts. */
'use strict';
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const SITE = path.resolve(__dirname, '..'), OUT = path.resolve(SITE, '../plugins/uixmap/data/styles');
const WIDE = 1200, HIGH = 750, SMALL = 440, PART = 'model-dashboard';

(async () => {
  const only = (process.argv[2] || '').split(',').filter(Boolean), proxy = process.env.HTTPS_PROXY;
  const all = fs.readdirSync(path.join(SITE, 'library/styles')).map(name => name.replace(/\.css$/, '')).sort();
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch(proxy ? { proxy: { server: proxy } } : {});
  const context = await browser.newContext({ viewport: { width: WIDE, height: HIGH }, reducedMotion: 'reduce', ignoreHTTPSErrors: !!proxy });
  for (const id of all.filter(one => !only.length || only.includes(one))) {
    const page = await context.newPage();
    await page.goto('file://' + path.join(SITE, 'dist/index.html') + '#bare=1&style=' + id + '&mode=light&lang=en&group=models');
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(1500);
    const fonts = await page.evaluate(() => [...document.fonts].filter(one => one.status === 'loaded').length);
    if (!fonts) throw new Error(id + ': its fonts did not load');
    await page.locator('[data-item="' + PART + '"]').first().evaluate(node => scrollTo(0, node.getBoundingClientRect().top + scrollY - 2));
    await page.waitForTimeout(300);
    const shot = (await page.screenshot()).toString('base64');
    const small = await page.evaluate(async ([data, width]) => {
      const image = new Image(); image.src = 'data:image/png;base64,' + data; await image.decode();
      let from = image, w = image.width, h = image.height;
      while (w > width) {                                  // half by half keeps the small text clear
        const box = document.createElement('canvas'); box.height = Math.round(h * Math.max(width, w / 2) / w); box.width = Math.max(width, Math.round(w / 2));
        const pen = box.getContext('2d'); pen.imageSmoothingQuality = 'high'; pen.drawImage(from, 0, 0, box.width, box.height);
        from = box; w = box.width; h = box.height;
      }
      return from.toDataURL('image/webp', 0.72).split(',')[1];
    }, [shot, SMALL]);
    fs.writeFileSync(path.join(OUT, id + '.webp'), Buffer.from(small, 'base64'));
    console.log(id + ': ' + Math.round(small.length * 0.75 / 1024) + ' KB');
    await page.close();
  }
  await browser.close();
})().catch(error => { console.error(error.message); process.exit(1); });
