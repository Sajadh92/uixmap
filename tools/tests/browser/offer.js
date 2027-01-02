/* The page that offers the rules of a project, used the way the owner uses it: one scroll only (LY36), all groups chosen with one press
   (SR3), the filter respected, the bar whole at the top, half-way and at the end, and a link that carries the text of the page.
   Nothing is sent.  node offer.js <dist> */
const { chromium } = require('playwright'), path = require('path');
let n = 0; const bad = [], dist = 'file://' + path.resolve(process.argv[2]) + '/';
(async () => {
  const b = await chromium.launch(), jobs = [];
  [1728, 1300, 1024, 860, 700, 390, 340].forEach(w => ['en', 'ar'].forEach(l => jobs.push([w, l])));
  const lane = async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) {
      const [w, l] = job, page = await (await b.newContext({ viewport: { width: w, height: 800 }, reducedMotion: 'reduce' })).newPage();
      const check = (ok, text) => { n += 1; if (!ok) bad.push(w + ' ' + l + ': ' + text); };
      page.on('pageerror', e => bad.push(w + ' ' + l + ': ' + e.message));
      await page.goto(dist + 'index.html');
      await page.evaluate(l => { const id = JSON.parse(document.querySelector('#uix-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang: l, order: [], models: {} })); }, l);
      await page.reload(); await page.waitForTimeout(400);
      check(await page.locator('.uix-sums a[href="start--offer.html"]').count() === 1, 'the number of the index does not lead to the page');
      await page.locator('.uix-sums a[href="start--offer.html"]').click(); await page.waitForTimeout(400);
      const state = () => page.evaluate(() => {
        const foot = document.querySelector('.uix-offer-foot').getBoundingClientRect(), go = document.querySelector('.uix-main-go'), cards = [...document.querySelectorAll('.uix-offer li')];
        return { href: go.getAttribute('href'), off: document.querySelector('.uix-offer-foot button').disabled, all: cards.length, shown: cards.filter(x => x.offsetParent).length, on: cards.filter(x => x.querySelector(':checked')).length,
          foot: foot.top > 0 && foot.bottom <= innerHeight + 1, mixed: document.querySelector('.uix-offer-foot input').indeterminate,
          inner: [...document.querySelectorAll('#main *')].filter(x => /auto|scroll/.test(getComputedStyle(x).overflowY) && x.scrollHeight > x.clientHeight + 1).length, cut: [...document.querySelectorAll('textarea')].filter(x => x.offsetParent && x.scrollHeight > x.clientHeight + 1).length };
      });
      const faults = async where => (await page.evaluate(() => window.UIXCHECK.measure({ device: { touch: false, touchMin: 24 } }, true).issues)).forEach(one => bad.push(w + ' ' + l + ' ' + where + ': ' + one.kind + ' ' + one.sel + ' ' + one.msg));
      let now = await state(); check(!now.href && now.off && !now.on, 'something is chosen before the owner chose');
      await page.locator('.uix-offer li button').first().click(); await page.locator('textarea').first().press('End'); await page.keyboard.type('\n- Fits: lists & "wards" #1 + 50%\nA second line.');
      now = await state(); check(now.on === 1 && now.mixed && !now.cut, 'one rule with a changed text');
      const body = () => page.evaluate(() => new URL(document.querySelector('.uix-main-go').href).searchParams.get('body'));
      check(await body() === await page.locator('textarea').first().inputValue(), 'the link does not carry the text of the field');
      /* What a filter hides is not chosen by "choose all", and what was chosen before is told. */
      const chips = page.locator('#uix-pick .uix-chips button[data-v]'), many = await chips.count();
      if (many > 2) {
        await chips.nth(many > 3 ? 2 : 1).click(); await page.waitForTimeout(150); now = await state();
        const before = now.on; await page.locator('.uix-offer-foot input').click(); const then = await state();
        check(now.shown < now.all && then.on === before + now.shown, 'a filter and choose all: ' + [now.shown, now.all, before, then.on]);
        await chips.first().click(); await page.waitForTimeout(150);
      }
      if ((await state()).on < (await state()).all) await page.locator('.uix-offer-foot input').click();
      now = await state(); check(now.on === now.all && !now.mixed, 'choose all: ' + now.on + ' of ' + now.all);
      const text = await body(); check(now.href.length <= 7500 && (await page.locator('.uix-offer li b').allTextContents()).every(name => text.includes(name)) || /^[^#]/.test(text), 'the link of all rules');
      for (const part of [0, 0.3, 0.6, 1]) {
        await page.evaluate(part => scrollTo(0, part * (document.documentElement.scrollHeight - innerHeight)), part); await page.waitForTimeout(200);
        now = await state(); check(now.foot, 'the bar is not whole at ' + part); check(!now.inner, 'an area scrolls inside the page at ' + part); await faults('at ' + part);
      }
      await page.locator('.uix-offer-foot input').click(); now = await state(); check(!now.on && !now.href, 'choose none');
      await page.context().close();
    }
  };
  await Promise.all([1, 2, 3, 4].map(lane));
  bad.slice(0, 40).forEach(x => console.log(x)); console.log(n + ' checks, ' + bad.length + ' failed');
  await b.close(); process.exit(bad.length ? 1 : 0);
})();
