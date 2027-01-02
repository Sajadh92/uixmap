/* What a board must not do by itself: a head whose parts stand on different lines (BD51), a section whose name or line moves when it opens (BD57),
   a wall of zeros in a table of counts (DT61), and a border under the header with no name on it.
   node tools/tests/browser/steady.js FILE... [--pictures FOLDER]   Needs Playwright with Chromium. */
const { chromium } = require('playwright'), path = require('path');
const args = process.argv.slice(2), at_ = args.indexOf('--pictures'), pictures = at_ < 0 ? null : args.splice(at_, 2)[1];
let bad = 0, done = 0;
const is = (name, ok, more) => { done += 1; if (!ok) { bad += 1; console.log('FAIL', name, more === undefined ? '' : JSON.stringify(more)); } };
const long = () => { const line = document.querySelector('.uix-head-t p'), word = document.querySelector('.uix-head-n li:last-child span'), name = document.querySelector('.uix-head-l b'); if (line) line.textContent = (line.textContent + ' ').repeat(5); if (word) word.textContent += ' ' + word.textContent; if (name) name.textContent = (name.textContent + ' ').repeat(3); };
const head = () => {
  const box = document.querySelector('.uix-head'), out = [];
  for (const [side, inner] of [['.uix-head-t', 'h1,p,.uix-facts'], ['.uix-head-n', 'b,span'], ['.uix-head-l', '.uix-ring,span']]) {
    const node = box.querySelector(side);
    if (!node) continue;
    const all = [...node.querySelectorAll(inner)].map(one => one.getBoundingClientRect()), whole = node.getBoundingClientRect(), above = Math.min(...all.map(one => one.top)) - whole.top, below = whole.bottom - Math.max(...all.map(one => one.bottom));
    if (Math.abs(above - below) > 3 || above < 8) out.push(side + ' has ' + above + ' px above and ' + below + ' below');
  }
  for (const one of ['b', 'span']) if (new Set([...box.querySelectorAll('.uix-head-n ' + one)].map(node => Math.round(node.getBoundingClientRect().top))).size > 1) out.push('the figures or their words stand on several lines');
  box.querySelectorAll('.uix-head-n li,.uix-head-l').forEach(one => { if (one.scrollWidth > one.clientWidth + 1) out.push('cut: ' + one.textContent); });
  return out;
};
const places = () => [...document.querySelectorAll('.uix-leaf')].map(one => { const top = one.getBoundingClientRect().top, of = part => { const node = one.querySelector(part); if (!node) return null; const box = node.getBoundingClientRect(); return Math.round(box.top - top); }; return [one.id, of('h2'), of(':scope > .uix-under'), of('.uix-under .uix-ic')].join(' '); });

(async () => {
  const browser = await chromium.launch();
  for (const name of args) for (const width of [1728, 1440, 1180, 1000, 700, 390]) for (const lang of ['ar', 'en']) {
    const page = await (await browser.newContext({ viewport: { width, height: 950 }, colorScheme: 'dark', reducedMotion: 'reduce' })).newPage(), at = [path.basename(name), width, lang].join(' ');
    page.on('pageerror', error => is(at + ' no error', false, error.message));
    await page.goto('file://' + path.resolve(name));
    await page.evaluate(lang => { const id = JSON.parse(document.querySelector('#uix-data,#doc-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang, theme: 'dark', order: [], models: {} })); }, lang);
    await page.reload();
    await page.waitForTimeout(500);
    is(at + ' every 0 in a table is a dash', !await page.evaluate(() => [...document.querySelectorAll('.uix-table td')].some(one => one.textContent.trim() === '0' && !one.querySelector('.uix-nil'))));
    const end = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
    for (let y = 0; y <= end && y < 9000; y += 137) {
      await page.evaluate(y => scrollTo(0, y), y);
      await page.evaluate(() => new Promise(go => requestAnimationFrame(() => requestAnimationFrame(go))));
      const lost = await page.evaluate(() => [...document.querySelectorAll('[data-stack] .uix-sec > header')].filter(one => { const a = one.getBoundingClientRect(), name = one.querySelector('h2').getBoundingClientRect(), row = one.closest('[data-stack]').querySelector(':scope > .uix-chips,:scope > .uix-held > .uix-chips'), low = row && getComputedStyle(row).position === 'sticky' ? row.getBoundingClientRect().bottom : 0; return getComputedStyle(one).position === 'sticky' && getComputedStyle(one).opacity !== '0' && a.height && low && a.bottom > low + 12 && name.top + name.height / 2 < low; }).map(one => one.textContent));
      if (lost.length) { is(at + ' at ' + y + ' a border without its name', false, lost); break; }
    }
    await page.evaluate(() => scrollTo(0, 0));
    if (await page.locator('.uix-head').count()) {
      is(at + ' the head stands on one middle line', !(await page.evaluate(head)).length, await page.evaluate(head));
      if (pictures) await page.locator('.uix-head').screenshot({ path: path.join(pictures, at.replace(/\W+/g, '-') + '.png') });
      await page.evaluate(long);
      is(at + ' and with long words', !(await page.evaluate(head)).length, await page.evaluate(head));
      if (pictures) await page.locator('.uix-head').screenshot({ path: path.join(pictures, at.replace(/\W+/g, '-') + '-long.png') });
    }
    if (await page.locator('.uix-leaf').count() > 1) {
      const same = await page.evaluate(() => [...new Set([...document.querySelectorAll('.uix-leaf:has(> .uix-under)')].map(one => Math.round(one.querySelector('h2').getBoundingClientRect().top - one.getBoundingClientRect().top)))]);
      is(at + ' every section has the same room above its name', same.length === 1, same);
      /* LY47: a press on the line, on the arrow and in the empty middle each open and close. */
      const last = page.locator('.uix-leaf:has(> .uix-under)').last(), opened = () => last.evaluate(one => one.hasAttribute('data-open'));
      for (const part of ['.uix-under > [dir]', '.uix-under .uix-ic', '.uix-under', 'h2']) for (const turn of [1, 2]) {
        const was = await opened();
        await last.locator(part).first().scrollIntoViewIfNeeded();
        await last.locator(part).first().click();
        await page.waitForTimeout(60);
        is(at + ' a press on ' + part + ' turns the section, press ' + turn, was !== await opened());
      }
      await page.evaluate(() => scrollTo(0, 0));
      await page.waitForTimeout(120);                       /* the head that was held lets go with the next frame */
      const shut = await page.evaluate(places);
      await page.locator('.uix-all').first().click();
      await page.waitForTimeout(300);
      const open = await page.evaluate(places);
      is(at + ' no name and no line moves when a section opens', shut.join() === open.join(), shut.filter((one, n) => one !== open[n]).concat(open.filter((one, n) => one !== shut[n])));
      is(at + ' every section has a line', !shut.some(one => / {2}/.test(one)), shut);
    }
    is(at + ' nothing reaches outside', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.context().close();
  }
  await browser.close();
  console.log(done + ' checks, ' + bad + ' failed');
  process.exit(bad ? 1 : 0);
})();
