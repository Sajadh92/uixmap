/* Opens the projects of shapes.py and measures the layout of their boards, with the self-check of the board and with real presses.
   node tools/tests/browser/layout.js FOLDER [name] [width,width]   Needs Playwright with Chromium. Prints one line for each kind of fault, and "clean" when there is none. */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const root = path.resolve(process.argv[2]), only = process.argv[3], widths = (process.argv[4] || '1920,1440,1200,1024,750,560,390').split(',').map(Number);
/* A board of an interface, whatever the project calls it. */
const isPage = one => !/^(?:shared--|start--|index\b)/.test(one);
const faults = new Map();
const tell = (text, where) => { const key = text.replace(/\d+(\.\d+)?/g, '#'); if (!faults.has(key)) faults.set(key, { text, places: [] }); faults.get(key).places.push(where); };

/* Runs in the page. */
const places = () => [...document.querySelectorAll('.uix-nav,.uix-gear,#uix-own > .grp:not([hidden]),#uix-ctl > .grp:not([hidden])')].map(node => {
  const box = node.getBoundingClientRect(), bar = document.getElementById('wb').getBoundingClientRect();
  const rtl = document.documentElement.dir === 'rtl';
  return [node.dataset.grp || node.className, Math.round(rtl ? bar.right - box.right : box.left), Math.round(box.top - bar.top)].join(' ');
});

(async () => {
  const browser = await chromium.launch();
  let pages = 0, presses = 0;
  for (const name of fs.readdirSync(root).filter(one => !only || only === 'all' || one === only)) {
    const dist = path.join(root, name, 'design/dist'), all = fs.readdirSync(dist).filter(one => one.endsWith('.html'));
    const boards = all.filter(one => isPage(one)), some = [...boards.slice(0, 4), ...boards.slice(-1), ...all.filter(one => !isPage(one))].filter((one, at, list) => list.indexOf(one) === at);
    for (const width of widths) for (const lang of ['en', 'ar']) {
      const context = await browser.newContext({ viewport: { width, height: 900 }, hasTouch: width < 700, isMobile: width < 700 });
      const page = await context.newPage(), boxes = new Set();
      let file = '';
      const where = () => `${name}/${file} ${width} ${lang}`;
      page.on('pageerror', error => tell('error: ' + error.message, where()));
      for (file of some) {
        await page.goto('file://' + path.join(dist, file));
        await page.evaluate(({ lang, name }) => { localStorage.setItem('uixmap:' + name + ':boards', JSON.stringify({ v: 1, lang, theme: 'light', order: [], models: {} })); }, { lang, name });
        await page.reload();
        await page.waitForTimeout(500);
        pages += 1;
        const found = await page.evaluate(() => {
          const hand = innerWidth < 700;
          return { side: document.documentElement.scrollWidth - document.documentElement.clientWidth, box: Math.round((document.querySelector('.uix-nav') || { getBoundingClientRect: () => ({ width: 0 }) }).getBoundingClientRect().width),
            issues: typeof UIXCHECK === 'undefined' ? [] : UIXCHECK.measure({ device: { touch: hand, touchMin: hand ? 44 : 24 } }, true).issues.map(one => one.kind + ' | ' + one.sel + ' | ' + one.msg) };
        });
        if (found.side > 1) tell('the page scrolls sideways', where());
        found.issues.forEach(text => tell(text, where()));
        if (found.box) boxes.add(found.box);
        /* The folded head of a page with any number of figures, and the map with any parts in any order (BD51). */
        if (file === some[0] || file === 'index.html') (await page.evaluate(async () => {
          const look = window.UIXLOOK, out = [], seams = name => UIXCHECK.measure({ device: { touch: false, touchMin: 24 } }, true).issues.filter(one => one.kind === 'seam').forEach(one => out.push(name + ': ' + one.msg));
          const stage = document.getElementById('uix-head') || document.body, kept = Array.from(stage.childNodes), map = stage.querySelector('.uix-map');
          for (let n = 0; n < 7; n += 1) for (const next of [null, { file: '#', title: 'Next', over: 'Next' }]) {
            stage.replaceChildren(look.head({ part: 'pages', title: 'T', line: 'L', figures: Array.from({ length: n }, (_, at) => [at, 'n']), link: next }));
            await new Promise(go => requestAnimationFrame(() => requestAnimationFrame(go)));   /* the sheet is folded when its size is known */
            if (stage.querySelectorAll('.uix-head-n li').length !== n) out.push('the test did not draw ' + n + ' figures');
            seams('a head of ' + n + ' figures' + (next ? ' and a link' : ''));
          }
          if (map) {
            const parts = Array.from(map.children);
            stage.replaceChildren(map);
            for (let bits = 1; bits < 1 << parts.length; bits += 1) for (let wide = -1; wide < parts.length; wide += 1) {
              const some = parts.filter((one, at) => bits >> at & 1);
              const sheet = document.createElement('div');
              sheet.className = 'uix-map';
              some.forEach(one => { one.removeAttribute('data-wide'); if (one === parts[wide]) one.dataset.wide = 2 + bits % 3; });
              stage.replaceChildren(sheet);
              look.sheet(sheet, some)();
              seams('a map of ' + some.length + ' parts in ' + sheet.dataset.cols + ' columns');
            }
          }
          stage.replaceChildren(...kept);
          return out;
        })).forEach(text => tell(text, where()));
        /* A choice of one moves with one press, and the other way round (BD40). */
        (await page.evaluate(() => {
          const out = [];
          document.querySelectorAll('.uix-chips[role="radiogroup"]').forEach(row => {
            if (!row.offsetParent) return;
            const all = row.querySelectorAll('[role="radio"]'), on = () => Array.from(all).map(one => one.getAttribute('aria-checked') === 'true' ? 1 : 0).join('');
            [1, all.length - 1, 1, 0].forEach(at => { all[at].click(); const want = Array.from(all).map((_, n) => n === at ? 1 : 0).join(''); if (on() !== want) out.push('a press on choice ' + at + ' of ' + all.length + ' leaves ' + on()); });
            if (row.querySelector('[data-clear]')) out.push('a choice of one has a clear button');
          });
          return out;
        })).forEach(text => tell(text, where()));
        /* Pressing any choice moves no group before it, and no group at all on a wide window. */
        if (isPage(file) && file === some[Math.min(1, some.length - 1)] || name === 'steps-differ') {
          const before = await page.evaluate(places), count = await page.locator('#wb .seg button:visible').count();
          for (let at = 0; at < Math.min(count, 40); at += 1) {
            const button = page.locator('#wb .seg button:visible').nth(at);
            if (!await button.count()) break;
            const group = await button.evaluate(node => { node.click(); return node.closest('.grp').dataset.grp; });
            presses += 1;
            const after = await page.evaluate(places), near = (one, two) => { const a = one.split(' '), b = (two || '').split(' '); return a.length === b.length && a.every((part, n) => part === b[n] || Math.abs(part - b[n]) <= 1); }, moved = before.filter((one, n) => !near(one, after[n]));
            if (moved.length) { tell('pressing ' + group + ' moves ' + moved[0].split(' ')[0] + ' from ' + moved[0] + ' to ' + after[before.indexOf(moved[0])], where()); break; }
          }
        }
        const gear = page.locator('#uix-gear');
        if (await gear.count()) {
          await gear.click();
          await page.waitForTimeout(350);
          const side = await page.evaluate(() => { const a = document.getElementById('uix-gear').getBoundingClientRect(), b = document.getElementById('uix-set').getBoundingClientRect(); return [a.left + a.width / 2 < innerWidth / 2, b.left < 1 && b.right > 100, b.right > innerWidth - 1 && b.left < innerWidth - 100]; });
          if (side[0] ? !side[1] : !side[2]) tell('the settings do not open from the side of their button', where());
          await page.keyboard.press('Escape');
          await page.waitForTimeout(260);
        }
        const more = page.locator('#uix-more');
        if (file === some[0] && await more.count()) {
          await more.click();
          await page.waitForTimeout(150);
          const menu = await page.evaluate(() => {
            const box = document.getElementById('uix-menu').getBoundingClientRect(), out = [];
            if (box.left < -1 || box.right > innerWidth + 1) out.push('the menu reaches outside the window');
            document.querySelectorAll('#uix-menu section[data-part]').forEach(part => { if (part.getClientRects().length > 1) out.push('a group of the menu is split over two columns'); });
            document.querySelectorAll('#uix-menu *').forEach(node => { if (node.children.length === 0 && node.scrollWidth > node.clientWidth + 1 && getComputedStyle(node).overflowX === 'hidden' && !node.title && !node.closest('[title]') && !node.closest('.uix-vh') && node.clientWidth > 2) out.push('a cut word in the menu with no full text: ' + node.className); });
            return out;
          });
          menu.forEach(text => tell(text, where()));
          await page.keyboard.press('Escape');
        }
      }
      if (width > 700 && boxes.size > 1) tell('the first box has more than one width in one project: ' + [...boxes].join(', '), where());
      await context.close();
    }
  }
  await browser.close();
  for (const one of [...faults.values()].sort((a, b) => b.places.length - a.places.length)) console.log(one.places.length, one.text, '::', one.places.slice(0, 2).join(' ; '));
  console.log(faults.size ? faults.size + ' kinds of fault' : 'clean', 'on', pages, 'pages,', presses, 'presses');
  process.exitCode = faults.size ? 1 : 0;
})();
