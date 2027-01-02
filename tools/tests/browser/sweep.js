/* Walks every page of a project through the widths, 20 px at a time, and measures each with the self-check: a fault between two usual sizes is found too (LY53).
   node tools/tests/browser/sweep.js DIST [names|all] [en,ar] [from] [to] [step]   Needs Playwright with Chromium. One line for each kind of fault, with the widths it holds for. */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [, , dist, names = 'all', langs = 'en,ar', from = '340', to = '1540', step = '20'] = process.argv;
(async () => {
  const files = names === 'all' ? fs.readdirSync(dist).filter(one => one.endsWith('.html')) : names.split(',').map(one => one + '.html');
  const jobs = files.flatMap(file => langs.split(',').map(lang => [file, lang])), faults = {}, browser = await chromium.launch();
  let tried = 0;
  const lane = async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) {
      const [file, lang] = job, context = await browser.newContext({ viewport: { width: Number(to), height: 900 } }), page = await context.newPage();
      await page.goto('file://' + path.resolve(dist, file));
      await page.evaluate(lang => { const id = JSON.parse(document.querySelector('#uix-data,#doc-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang, theme: 'light', order: [], models: {} })); }, lang);
      await page.reload();
      await page.waitForTimeout(700);
      for (let width = Number(to); width >= Number(from); width -= Number(step)) {
        await page.setViewportSize({ width, height: 900 });
        await page.waitForTimeout(120);
        tried += 1;
        /* Once at the top, and once in the middle of each section that has filters, where its head is held under the header. */
        const held = await page.evaluate(() => [...document.querySelectorAll('.uix-leaf:has(> header > .uix-own-rows,> .uix-own-rows)')].map(one => one.id));
        const all = new Set();
        for (const id of [''].concat(held)) {
          await page.evaluate(id => { const one = id && document.getElementById(id); if (one && !one.hasAttribute('data-open')) one.querySelector('h2 button').click(); scrollTo(0, one ? one.getBoundingClientRect().top + scrollY + 60 : 0); }, id);
          if (id) await page.waitForTimeout(80);
          const found = await page.evaluate(() => UIXCHECK.measure({ device: { touch: false, touchMin: 24 } }, true).issues.map(one => one.kind + ' | ' + one.sel + ' | ' + one.msg).concat(document.documentElement.scrollWidth - document.documentElement.clientWidth > 1 ? ['the page scrolls sideways'] : []));
          found.forEach(text => all.add(text));
        }
        for (const text of all) { const key = text.replace(/\d+(\.\d+)?/g, '#'), one = faults[key] = faults[key] || { text, at: {} }; (one.at[file + ' ' + lang] = one.at[file + ' ' + lang] || []).push(width); }
      }
      await context.close();
    }
  };
  await Promise.all([1, 2, 3, 4].map(lane));
  await browser.close();
  Object.values(faults).forEach(one => { const at = Object.entries(one.at); console.log(one.text + ' :: ' + at.length + ' pages; ' + at.slice(0, 4).map(([name, all]) => name + ' ' + Math.min(...all) + '-' + Math.max(...all) + ' (' + all.length + ')').join(' ; ')); });
  console.log(tried + ' widths, ' + Object.keys(faults).length + ' kinds of fault');
  process.exitCode = Object.keys(faults).length ? 1 : 0;
})().catch(error => { console.error(error.message); process.exit(2); });
