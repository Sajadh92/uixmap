/* Stands at many places of every board and asks what a reader asks there: which section, which group, which column is this, and where is the filter (BD58, DT62).
   The answers must be seen under the header, in the page itself and in a page inside a frame, and a filter pressed there must work.
   node tools/tests/browser/stick.js FILE-or-FOLDER... [--only WIDTH]   Needs Playwright with Chromium. */
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const given = process.argv.slice(2), only = given.includes('--only') ? Number(given[given.indexOf('--only') + 1]) : 0;
const files = given.filter((one, at) => one !== '--only' && given[at - 1] !== '--only').flatMap(one => fs.statSync(one).isDirectory() ? fs.readdirSync(one).filter(f => /\.html$/.test(f) && f !== 'index.html').map(f => path.resolve(one, f)) : [path.resolve(one)]);
const SIZES = [[1728, 1050], [1440, 900], [1180, 820], [390, 844]].filter(one => !only || one[0] === only);

/* What stands in the page: sections, full width headings and tables, measured from the real elements. Runs in the board and in the frame. */
const MAP = framed => {
  const at = node => { const r = node.getBoundingClientRect(); return { top: r.top + scrollY, end: r.bottom + scrollY, x: r.left, w: r.width }; }, seen = node => node.getClientRects().length > 0;
  return [...document.querySelectorAll(framed ? '.uix-sec' : '[data-stack] .uix-sec')].filter(part => seen(part) && (framed || part.querySelector(':scope > header'))).map(part => {
    const free = node => !node.closest('.uix-card,.uix-paper,article');
    const heads = [...part.querySelectorAll('h3,h4')].filter(one => seen(one) && free(one) && one.parentElement.getBoundingClientRect().width > part.clientWidth * 0.9);
    return Object.assign(at(part), { id: part.id, title: part.querySelector('h2').textContent.trim(), filter: Boolean(part.querySelector('.uix-own-rows .uix-chips')),
      heads: heads.map((one, n) => Object.assign(at(one), { text: one.textContent.trim(), stop: heads.slice(n + 1).filter(two => two.localName <= one.localName).map(two => at(two).top)[0] || at(part).end })),
      tables: [...part.querySelectorAll('table')].filter(one => one.tHead && seen(one.tHead) && free(one) && getComputedStyle(one.tHead).position !== 'absolute').map(one => Object.assign(at(one), { high: at(one.tHead).end - at(one.tHead).top, cells: [...one.tHead.rows[one.tHead.rows.length - 1].cells].filter(seen).map(cell => ({ text: cell.textContent.trim(), x: at(cell).x })) })) });
  });
};
/* What a reader sees under the header now. */
const SEE = id => {
  const here = document.querySelector('.uix-here'), part = id && document.getElementById(id), line = part ? part.querySelector(':scope > header') : here && !here.hidden && here.querySelector('.uix-named');
  if (!line) return null;
  const top = node => { const r = node.getBoundingClientRect(), x = Math.min(innerWidth - 2, Math.max(1, r.left + Math.min(8, r.width / 2))), hit = r.width && document.elementFromPoint(x, r.top + r.height / 2); return hit && (node.contains(hit) || hit.contains(node) && hit.closest('header,.uix-here,thead,.uix-run')); };
  const r = line.getBoundingClientRect(), words = [...line.querySelectorAll('h2,.uix-of,.uix-at')].filter(one => one.textContent && one.getClientRects().length);
  const cells = [...(part ? part.querySelectorAll('thead th,thead td') : here.querySelectorAll('.uix-heads span'))].filter(one => { const b = one.getBoundingClientRect(); return b.width && b.top > r.bottom - 4 && b.top < r.bottom + 4 && (!one.textContent.trim() || top(one)); });
  return { top: r.top, end: r.bottom, said: words.filter(top).map(one => one.textContent.trim()).join(' | '), cut: words.filter(one => one.scrollWidth > one.clientWidth + 1 && getComputedStyle(one).overflow === 'hidden').map(one => one.textContent),
    filter: Boolean([...line.querySelectorAll('.uix-chips')].filter(one => top(one.querySelector('.uix-run > button')))[0]), cells: cells.map(one => ({ text: one.textContent.trim(), x: one.getBoundingClientRect().left })), stuck: Math.abs(r.top - parseFloat((part || here).closest('[data-stack]').style.getPropertyValue('--_s1'))) < 2 };
};

(async () => {
  const browser = await chromium.launch(), bad = [];
  let done = 0;
  const work = files.flatMap(file => SIZES.flatMap(size => ['ar', 'en'].map(lang => [file, size, lang])));
  const run = async ([file, [width, height], lang]) => {
    const context = await browser.newContext({ viewport: { width, height }, reducedMotion: 'reduce' }), page = await context.newPage(), name = path.basename(file, '.html') + ' ' + width + ' ' + lang;
    const is = (what, ok, more) => { done += 1; if (!ok) bad.push('FAIL ' + name + ' ' + what + (more === undefined ? '' : ' ' + JSON.stringify(more))); };
    page.on('pageerror', error => is('script', false, error.message));
    await page.goto('file://' + file);
    await page.evaluate(l => { const id = JSON.parse(document.querySelector('#uix-data,#doc-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang: l, theme: 'light', order: [], models: {} })); }, lang);
    await page.reload();
    await page.waitForTimeout(600);
    await page.evaluate(() => { const all = document.querySelector('.uix-all'); if (all && !all.hasAttribute('data-open')) all.click(); });
    await page.waitForTimeout(250);
    const inner = page.frames().filter(one => one !== page.mainFrame()), fluid = [];
    for (const one of inner) if (await one.evaluate(() => Boolean(document.querySelector('.uix-fluid .uix-sec'))).catch(() => false)) fluid.push(one);
    const list = (await page.evaluate(MAP, false)).map(part => Object.assign(part, { own: part.id }));
    if (fluid[0]) {
      const off = await page.evaluate(() => { const r = document.querySelector('.stage iframe').getBoundingClientRect(); return { x: r.left, y: r.top + scrollY }; });
      const move = one => Object.assign(one, { top: one.top + off.y, end: one.end + off.y, x: one.x + off.x }, one.stop === undefined ? {} : { stop: one.stop + off.y });
      for (const part of await fluid[0].evaluate(MAP, true)) { move(part); part.heads.forEach(move); part.tables.forEach(one => { move(one); one.cells.forEach(cell => { cell.x += off.x; }); }); list.push(part); }
      if (list.length < 2) return context.close();
    }
    /* DT62: the groups of one section have the same columns at the same places. */
    for (const part of list) for (const one of part.tables) { const like = part.tables.filter(two => two.w === one.w && two.cells.map(c => c.text).join() === one.cells.map(c => c.text).join())[0]; is('columns of ' + part.title, one.cells.every((cell, n) => Math.abs(cell.x - one.x - like.cells[n].x + like.x) < 1.5), one.cells.map(c => c.text)); }
    for (const part of list) {
      const places = new Set([part.top + 90]);
      part.heads.forEach(one => places.add(one.end + 30));
      part.tables.forEach(one => { places.add(one.top + one.high + 20); places.add((one.top + one.end) / 2); });
      for (const y of places) {
        /* The place stands right under the lines that stay. */
        const all = await page.evaluate(y => { const box = document.querySelector('[data-stack]'); scrollTo({ top: y - (parseFloat(box.style.getPropertyValue('--_s1')) || 0) - 66, behavior: 'instant' }); return new Promise(go => requestAnimationFrame(() => requestAnimationFrame(() => go(scrollY)))); }, y);
        const now = await page.evaluate(SEE, part.own), here = 'at ' + Math.round(y) + ' "' + part.title + '" ';
        if (!now) { if (part.end - all > 420 && part.top < all + 60) is(here + 'no line', false); continue; }
        const line = all + now.end;
        if (line > part.end - 70 || part.top > all + now.top - 2) continue;
        is(here + 'the line is not under the header', now.stuck, now);
        const head = part.heads.filter(one => one.end < line - 6 && one.stop > line + 12).pop(), close = part.heads.some(one => one.top < line + 6 && one.end > line - 30 || Math.abs(one.stop - line) < 30);
        if (!close) { is(here + 'the group is not said', head ? now.said.includes(head.text) || now.cut.some(text => text.includes(head.text)) : true, [head && head.text, now.said]); if (width > 1000 || !head) is(here + 'the section is not said', now.said.includes(part.title), now.said); }
        if (part.filter && width >= 1000) is(here + 'its filter is gone', now.filter);
        if (width < 1000) continue;
        for (const table of part.tables.filter(one => one.top + one.high < line - 2 && one.end > line + one.high * 2)) {
          const miss = table.cells.filter(cell => cell.text && !now.cells.some(two => two.text === cell.text && Math.abs(two.x - cell.x) < 2.5));
          is(here + 'heads of columns are gone', !miss.length, [miss, now.cells.slice(0, 3)]);
        }
      }
      /* The filter under the header works there, and the answer is read from its start. */
      if (part.own || !part.filter || width < 1000) continue;
      const where = part.tables.length ? part.tables[part.tables.length - 1].top : part.end - 300;
      await page.evaluate(y => scrollTo({ top: y - 250, behavior: 'instant' }), where);
      await page.waitForTimeout(80);
      const rows = () => fluid[0].evaluate(id => [...document.getElementById(id).querySelectorAll('tbody tr')].filter(one => one.getClientRects().length).length, part.id), every = await rows(), bar = page.locator('.uix-here .uix-run > button');
      const pick = await bar.nth(1).locator('small').textContent();
      await bar.nth(1).click();
      await page.waitForTimeout(250);
      const lit = await page.evaluate(() => { const box = document.querySelector('.uix-here .uix-chips'), on = [...box.querySelectorAll('.uix-run > button')].map(one => one.matches('[aria-pressed="true"],[aria-checked="true"]')); return { on, off: box.querySelector('p').hasAttribute('data-off'), hidden: document.querySelector('.uix-here').hidden, ring: getComputedStyle(document.activeElement).outlineColor }; });
      is('filter pressed under the header', await rows() === Number(pick) && lit.on[1] && !lit.on[0] && !lit.off, [every, pick, await rows(), lit]);
      /* The answer can be so short that the page ends before the line: then the real row stands there, in sight. */
      const real = fluid[0].locator('#' + part.id + ' .uix-own-rows [data-clear]'), box = lit.hidden ? await real.boundingBox() : { y: 1 };
      is('the row is in sight after the press', box && box.y > 0 && box.y < height, box);
      if (lit.hidden) await real.click(); else await page.locator('.uix-here [data-clear]').click();
      await page.waitForTimeout(250);
      is('filter cleared under the header', await rows() === every && await page.evaluate(() => document.querySelector('.uix-here .uix-chips p').hasAttribute('data-off') && document.querySelector('.uix-here .uix-run > button').matches('[aria-pressed="true"],[aria-checked="true"]')));
    }
    await context.close();
  };
  const lanes = Array.from({ length: 6 }, async () => { for (let one = work.shift(); one; one = work.shift()) await run(one).catch(error => bad.push('FAIL ' + one.join(' ') + ' ' + error.message.slice(0, 300))); });
  await Promise.all(lanes);
  bad.slice(0, 60).forEach(one => console.log(one));
  console.log(done + ' checks, ' + bad.length + ' failed');
  await browser.close();
  process.exit(bad.length ? 1 : 0);
})();
