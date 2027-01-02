/* Opens the list of pages and the settings of a built board from the top, the middle and the end of the page, as a file and inside a frame, and scrolls with them open.
   node tools/tests/browser/menu.js FILE...   Needs Playwright with Chromium. */
const { chromium } = require('playwright'), path = require('path'), fs = require('fs'), os = require('os');
let bad = 0, done = 0;
const is = (name, ok, more) => { done += 1; if (!ok) { bad += 1; console.log('FAIL', name, more === undefined ? '' : JSON.stringify(more)); } };

(async () => {
  const browser = await chromium.launch();
  for (const name of process.argv.slice(2)) for (const [width, height] of [[1728, 950], [1440, 900], [1280, 600], [1024, 768], [390, 844]]) for (const lang of ['ar', 'en']) for (const framed of [false, true]) {
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 700, isMobile: width < 700 && !framed, reducedMotion: 'reduce' });
    const page = await context.newPage(), at = [path.basename(name), width, lang, framed ? 'in a frame' : 'file'].join(' '), file = 'file://' + path.resolve(name);
    page.on('pageerror', error => is(at + ' no error', false, error.message));
    await page.goto(file);
    await page.evaluate(lang => { const id = JSON.parse(document.querySelector('#uix-data,#doc-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang, theme: 'dark', order: [], models: {} })); }, lang);
    if (framed) {                                            /* like the page of an artifact: a bar of its own above, the board in a frame */
      const outer = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'uixmap-')), 'outer.html');
      fs.writeFileSync(outer, '<!doctype html><meta name="viewport" content="width=device-width"><body style="margin:0"><div style="height:50px"></div><iframe style="display:block;border:0;width:100vw;height:calc(100vh - 50px)" src="' + file + '"></iframe>');
      await page.goto('file://' + outer);
    }
    else await page.reload();
    await page.waitForTimeout(900);
    const view = framed ? page.frames()[1] : page.mainFrame();
    if (!await view.locator('#uix-more').count()) { await context.close(); continue; }
    const look = id => view.evaluate(id => { const r = one => { const b = document.getElementById(one).getBoundingClientRect(); return [b.top, b.bottom].map(Math.round); }; const box = document.getElementById(id); return { box: r(id), more: r('uix-more'), wb: r('wb'), stick: document.getElementById('wb').hasAttribute('data-stick'), high: innerHeight, y: Math.round(scrollY), inner: [box.scrollHeight, box.clientHeight], front: (b => { const hit = document.elementFromPoint(b.left + b.width / 2, b.top + 20); return !!hit && box.contains(hit); })(box.getBoundingClientRect()) }; }, id);
    const whole = (where, now, menu) => { is(where + ' stands in the window', now.box[0] >= 0 && now.box[1] <= now.high + 1 && now.box[1] - now.box[0] > 150 && now.front, now); if (menu && now.stick) is(where + ' hangs under the header', now.box[0] - now.wb[1] >= 0 && now.box[0] - now.wb[1] < 12, now); };
    const end = await view.evaluate(() => document.documentElement.scrollHeight - innerHeight);
    for (const from of [0, 0.5, 1]) {
      await view.evaluate(y => scrollTo(0, y), end * from);
      await page.waitForTimeout(80);
      let now = await look('uix-more');
      if (now.more[1] <= 0) continue;                         /* the header went away with the page: nothing to press */
      await view.locator('#uix-more').click();
      whole(at + ' menu from ' + from, await look('uix-menu'), true);
      const was = (await look('uix-menu')).y;
      for (const way of [300, 900, -700, -99999]) {
        await view.evaluate(way => scrollBy(0, way), way);
        await page.waitForTimeout(60);
        whole(at + ' menu from ' + from + ' scrolled ' + way, await look('uix-menu'), true);
      }
      await view.evaluate(y => scrollTo(0, y), was);
      await view.evaluate(() => { const box = document.getElementById('uix-menu'); box.scrollTop = 99999; });
      is(at + ' the last line of the menu can be reached', await view.evaluate(() => { const box = document.getElementById('uix-menu'), last = Array.from(box.querySelectorAll('section')).pop().getBoundingClientRect(); return last.bottom <= box.getBoundingClientRect().bottom + 1; }));
      if (now.stick) { await view.locator('#uix-gear').click(); is(at + ' the settings can be pressed while the menu is open', await view.evaluate(() => document.getElementById('uix-menu').hidden && document.getElementById('uix-set').hasAttribute('data-on'))); }
      else { await page.keyboard.press('Escape'); await view.locator('#uix-gear').click(); }
      await page.waitForTimeout(60);
      whole(at + ' settings from ' + from, await look('uix-set'));
      await view.evaluate(() => scrollBy(0, 300)); await page.waitForTimeout(60);
      whole(at + ' settings scrolled', await look('uix-set'));
      await view.locator('#uix-set-x').click();
      await page.waitForTimeout(60);
    }
    await context.close();
  }
  await browser.close();
  console.log(done + ' checks, ' + bad + ' failed');
  process.exit(bad ? 1 : 0);
})();
