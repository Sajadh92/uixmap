/* Opens the big view of a built board and uses it as a person does: enter, zoom, drag, other devices, leave by button, Esc and the back button.
   node tools/tests/browser/big.js FILE [FOLDER for pictures]   Needs Playwright with Chromium. */
const { chromium } = require('playwright'), path = require('path');
const file = 'file://' + path.resolve(process.argv[2]), pictures = process.argv[3];
let bad = 0;
const is = (name, ok, more) => { if (!ok) { bad += 1; console.log('FAIL', name, more === undefined ? '' : JSON.stringify(more)); } };

(async () => {
  const browser = await chromium.launch();
  for (const [width, height] of [[1920, 1000], [1440, 900], [1024, 768], [390, 844]]) for (const lang of ['en', 'ar']) for (const theme of ['light', 'dark']) {
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 700, isMobile: width < 700, reducedMotion: 'reduce' });
    const page = await context.newPage(), at = width + ' ' + lang + ' ' + theme, errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', one => { if (one.type() === 'error') errors.push(one.text()); });
    await page.goto(file);
    await page.evaluate(({ lang, theme }) => { const id = JSON.parse(document.getElementById('uix-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang, theme, order: [], models: {} })); }, { lang, theme });
    await page.reload();
    await page.waitForTimeout(700);
    const state = () => page.evaluate(() => { const box = document.querySelector('.dev[data-big]'); if (!box) return null; const f = box.querySelector('iframe').getBoundingClientRect(), b = box.getBoundingClientRect(), t = document.getElementById('uix-big').getBoundingClientRect(), w = document.getElementById('wb').getBoundingClientRect();
      return { id: box.dataset.dev, z: UIXHOST.frames()[box.dataset.dev].scale, f: [f.left, f.top, f.right, f.bottom].map(Math.round), b: [b.left, b.top, b.right, b.bottom].map(Math.round), t: [t.top, t.bottom].map(Math.round), wb: Math.round(w.bottom), over: document.documentElement.scrollWidth - innerWidth, tool: document.getElementById('uix-big').scrollWidth - document.getElementById('uix-big').clientWidth, now: document.querySelector('.uix-now').value }; });
    const ids = await page.evaluate(() => UIXHOST.devices().map(one => one.id));
    for (const id of ids) {
      if (!await page.locator('[data-grow="' + id + '"]').count()) continue;
      const grow = page.locator('[data-grow="' + id + '"]');
      await grow.scrollIntoViewIfNeeded();
      const before = await page.evaluate(id => { const frame = document.querySelector('iframe[data-f="' + id + '"]'); frame.mine = 'the same'; return scrollY; }, id);
      await grow.click();
      await page.waitForTimeout(250);
      let now = await state();
      is(at + ' ' + id + ' opens', now && now.id === id, now);
      if (!now) continue;
      is(at + ' ' + id + ' is the same frame', await page.evaluate(id => document.querySelector('iframe[data-f="' + id + '"]').mine === 'the same', id));
      is(at + ' ' + id + ' stands whole under the tools', now.f[0] >= now.b[0] - 1 && now.f[2] <= now.b[2] + 1 && now.f[1] >= now.t[1] - 1 && now.f[3] <= height + 1, now);
      is(at + ' nothing reaches outside', now.over <= 0 && now.tool <= 0, now);
      if (pictures) await page.screenshot({ path: path.join(pictures, 'big-' + [width, lang, theme, id].join('-') + '.png') });
      if (width > 700) {
        await page.locator('[data-zoom="200"]').click();
        now = await state();
        is(at + ' ' + id + ' 200%', now.z === 2 && now.now === '200%', now);
        const from = now.f.slice(0, 2);
        await page.locator('[data-big="hand"]').click();
        await page.mouse.move(now.b[0] + 300, now.b[1] + 200); await page.mouse.down(); await page.mouse.move(now.b[0] + 240, now.b[1] + 120, { steps: 4 }); await page.mouse.up();
        now = await state();
        is(at + ' ' + id + ' the hand moves it', from[1] - now.f[1] > 60, [from, now.f]);
        await page.locator('[data-big="hand"]').click();
        await page.locator('[data-big="out"]').click();
        is(at + ' one step out is 25', (await state()).z === 1.75);
        for (const [text, wanted] of [['73', 0.73], ['٩٠', 0.9], ['900', 4], ['2', 0.1], ['x', 0.1]]) { await page.locator('.uix-now').fill(text); await page.keyboard.press('Enter'); is(at + ' typed ' + text, Math.abs((await state()).z - wanted) < 0.001, await state()); }
        await page.locator('.uix-now').fill('73'); await page.keyboard.press('Enter'); await page.locator('[data-big="in"]').click(); is(at + ' the next step lands on a multiple of 25', (await state()).z === 0.75);
        await page.locator('[data-zoom="100"]').click();
        is(at + ' 100% is the real size', (await state()).z === 1);
        await page.locator('[data-zoom="fit"]').click();
        const rest = await state();
        await page.locator('[data-big="hand"]').click();
        is(at + ' the hand does not move it by itself', Math.abs((await state()).f[0] - rest.f[0]) < 3 && Math.abs((await state()).f[1] - rest.f[1]) < 3, [rest.f, (await state()).f]);
        for (const [x, y] of [[90, 60], [-170, -110], [80, 50]]) { const was = await state(), mid = [(was.b[0] + was.b[2]) / 2, (was.b[1] + was.b[3]) / 2]; await page.mouse.move(...mid); await page.mouse.down(); await page.mouse.move(mid[0] + x, mid[1] + y, { steps: 4 }); await page.mouse.up(); const is_ = await state(); is(at + ' ' + id + ' the hand moves it both ways at once, at any size', Math.abs(is_.f[0] - was.f[0] - x) < 3 && Math.abs(is_.f[1] - was.f[1] - y) < 3, [was.f, is_.f, x, y]); }
        await page.locator('[data-big="hand"]').click();
      }
      await page.locator('[data-big="bare"]').click();
      await page.waitForTimeout(150);
      now = await state();
      if (width > 700) is(at + ' the choices are hidden', now.t[0] === 0, now); else is(at + ' the choices show', now.t[0] > 40 && now.t[1] < height * 0.85 && now.over <= 0, now);
      if (pictures && id === ids[0]) await page.screenshot({ path: path.join(pictures, 'bare-' + [width, lang, theme, id].join('-') + '.png') });
      await page.locator('[data-big="bare"]').click();
      await page.waitForTimeout(100);
      if (id === ids[0]) {
        if (width > 700) {
          for (const other of ids.slice(1, 3)) {
            await page.locator('#wb [data-grp="dev"] button[data-v="' + other + '"]').click();
            await page.waitForTimeout(150);
            is(at + ' changes to ' + other, (await state() || {}).id === other);
          }
          const turn = page.locator('#uix-big [data-turn]');
          if (await turn.count()) { const was = await state(); await turn.click(); await page.waitForTimeout(150); const is_ = await state(); is(at + ' turns', (was.f[2] - was.f[0] > was.f[3] - was.f[1]) !== (is_.f[2] - is_.f[0] > is_.f[3] - is_.f[1]), [was, is_]); await turn.click(); }
          const points = page.locator('#uix-points');
          if (await points.count()) {
            await points.click();
            if (pictures && width === 1440) await page.screenshot({ path: path.join(pictures, 'points-' + lang + '-' + theme + '.png') });
            await page.locator('#uix-ways [data-point="0"]').click();
            await page.waitForTimeout(1200);
            const spot = await page.evaluate(() => { const one = document.getElementById('uix-spot'), a = one.getBoundingClientRect(), b = document.querySelector('.dev[data-big]').getBoundingClientRect(); return one.hidden ? null : [a.left >= b.left - 6 && a.right <= b.right + 6 && a.bottom > b.top && a.top < b.bottom, document.elementFromPoint(a.left + 1, Math.max(b.top + 3, a.top + 1)) !== null]; });
            is(at + ' a point is marked on the screen', spot && spot[0], spot);
            is(at + ' its text is read beside the design', await page.evaluate(() => { const text = document.querySelector('.uix-way-t'), box = document.querySelector('.dev[data-big]').getBoundingClientRect(), side = document.getElementById('uix-ways').getBoundingClientRect(); return text && text.textContent.length > 20 && Math.min(box.right, side.right) - Math.max(box.left, side.left) < 2; }));
            if (pictures && width === 1440) await page.screenshot({ path: path.join(pictures, 'spot-' + lang + '-' + theme + '.png') });
            await page.keyboard.press('Escape');
            is(at + ' the first Esc only takes the mark away', await state());
          }
        }
        await page.evaluate(() => document.activeElement.blur());
        await page.keyboard.press('Escape');
        if (await state()) await page.keyboard.press('Escape');      /* the first one closed the list of points */
      } else if (id === ids[1]) await page.goBack(); else await page.locator('#uix-big-x').click();
      await page.waitForTimeout(250);
      const after = await page.evaluate(() => [scrollY, document.querySelectorAll('[data-big]:not(button)').length, document.querySelectorAll('[inert]:not(#uix-set,#uix-up)').length, document.getElementById('uix-big').hidden, document.activeElement.dataset.grow || '']);
      is(at + ' ' + id + ' leaves everything as it was', Math.abs(after[0] - before) < 3 && !after[1] && !after[2] && after[3] && after[4], [before, after]);
    }
    const next = page.locator('#uix-big a[href*="big="]').last();
    if (width === 1440 && await page.locator('[data-grow]').count()) {
      await page.locator('[data-grow]').first().click();
      if (await next.count()) { await next.click(); await page.waitForTimeout(900); is(at + ' the next board opens in the same view', await state()); await page.goBack(); await page.waitForTimeout(900); is(at + ' and the way back too', await state()); }
    }
    is(at + ' errors', !errors.length, errors.slice(0, 3));
    await context.close();
  }
  await browser.close();
  console.log(bad ? bad + ' faults' : 'clean');
  process.exitCode = bad ? 1 : 0;
})();
