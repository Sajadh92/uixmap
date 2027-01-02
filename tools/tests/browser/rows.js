/* What a press on a filter moves, and how near the words of a section are to its own title (SP3, LY28, BD53).
   node rows.js <dist>: every page, both languages, four widths, with a real scroll bar. */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const dist = path.resolve(process.argv[2]), files = fs.readdirSync(dist).filter(f => f.endsWith('.html')).sort();
let n = 0; const bad = [];
const is = (what, ok) => { n += 1; if (!ok) bad.push(what); };
(async () => {
  const b = await chromium.launch({ ignoreDefaultArgs: ['--hide-scrollbars'] }), jobs = [];
  for (const f of files) for (const w of [1900, 1728, 1180, 820, 390]) for (const l of ['en', 'ar']) jobs.push([f, w, l]);
  const lane = async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) {
      const [f, w, l] = job, at = f + ' ' + w + ' ' + l, page = await (await b.newContext({ viewport: { width: w, height: 900 } })).newPage(), url = 'file://' + path.join(dist, f);
      page.on('pageerror', e => bad.push(at + ' ' + e.message));
      await page.goto(url);
      await page.evaluate(l => { const id = JSON.parse(document.querySelector('#uix-data,#doc-data').textContent).project.id; localStorage.setItem('uixmap:' + id + ':boards', JSON.stringify({ v: 1, lang: l, order: [], models: {} })); }, l);
      await page.goto('about:blank'); await page.goto(url); await page.waitForTimeout(450);
      const read = () => page.evaluate(() => ({ wide: document.documentElement.clientWidth, rows: [...document.querySelectorAll('.uix-chips')].filter(r => !r.closest('header,.uix-menu,.uix-here') && r.getBoundingClientRect().width).map(r => {
        const a = r.getBoundingClientRect(), p = r.parentElement, s = getComputedStyle(p), q = p.getBoundingClientRect();
        return { left: Math.round(a.left), right: Math.round(a.right), full: r.hasAttribute('data-full'), more: Boolean(r.querySelector('[data-past="after"]:not([hidden])')), edge: s.display === 'block' ? [Math.round(q.left + parseFloat(s.paddingLeft)), Math.round(q.right - parseFloat(s.paddingRight))] : null };
      }) }));
      const was = await read();
      /* Framed rows of choices that stand side by side have one measure (LK8). */
      (await page.evaluate(() => {
        const all = [...document.querySelectorAll('.uix-chips,.grp')].filter(r => r.offsetParent && !r.closest('.uix-menu,.uix-set')).map(r => { const c = [...r.querySelectorAll('button')].find(x => x.offsetParent && /\S{2}/.test(x.textContent)); if (!c) return null;
          const a = r.getBoundingClientRect(), q = c.getBoundingClientRect(), s = getComputedStyle(c); return { mid: (a.top + a.bottom) / 2, name: r.className + ' ' + (r.dataset.grp || ''), says: [Math.round(a.height), Math.round(q.height), s.paddingLeft, s.fontSize, s.borderRadius, getComputedStyle(r).borderRadius, getComputedStyle(r).paddingLeft].join(' ') }; }).filter(Boolean), out = [];
        all.forEach((x, i) => all.slice(i + 1).forEach(y => { if (Math.abs(x.mid - y.mid) < 8) out.push([x.says === y.says, x.name + ' [' + x.says + '] beside ' + y.name + ' [' + y.says + ']']); }));
        return out;
      })).forEach(([ok, text]) => is(at + ' ' + text, ok));
      was.rows.forEach((r, i) => { if (r.more) is(at + ' row ' + i + ' hides choices and is as wide as the page', r.full && (!r.edge || Math.abs(r.left - r.edge[0]) < 2 && Math.abs(r.right - r.edge[1]) < 2)); });
      if (was.rows.length) {
        await page.evaluate(() => { const r = [...document.querySelectorAll('.uix-chips')].filter(r => !r.closest('header,.uix-menu,.uix-here') && r.getBoundingClientRect().width)[0]; r.querySelectorAll('.uix-run > button')[1].click(); });
        await page.waitForTimeout(250);
        const now = await read();
        is(at + ' the page keeps its width after a choice: ' + was.wide + ' ' + now.wide, was.wide === now.wide);
        if (was.rows[0].full) is(at + ' the frame keeps its edges: ' + JSON.stringify([was.rows[0], now.rows[0]]), was.rows[0].left === now.rows[0].left && was.rows[0].right === now.rows[0].right);
        if (now.rows[0].more) is(at + ' a frame that fits before a choice fits after it', was.rows[0].full);
        await page.goto('about:blank'); await page.goto(url); await page.waitForTimeout(350);
      }
      const gaps = await page.evaluate(async () => {
        const all = [...document.querySelectorAll('.uix-leaf')]; all.forEach(x => { if (!x.hasAttribute('data-open')) x.querySelector('h2 button').click(); });
        await new Promise(go => setTimeout(go, 400));
        return all.map(x => { const b = x.querySelector(':scope > .uix-leaf-b'), c = b && [...b.children].filter(o => o.getBoundingClientRect().height); if (!c || !c.length) return null;
          const q = b.getBoundingClientRect(), top = Math.min(...c.map(o => o.getBoundingClientRect().top)), end = Math.max(...c.map(o => o.getBoundingClientRect().bottom)); return [x.id, Math.round(top - q.top), Math.round(q.bottom - end)]; }).filter(Boolean);
      });
      gaps.forEach(g => is(at + ' ' + g[0] + ' has ' + g[1] + ' px above its words and ' + g[2] + ' below', g[1] <= 26 && g[2] <= 30 && g[1] <= g[2] + 2));
      if (w === 390) {      /* The same page under a finger: every choice is 44 high. */
        const hand = await (await b.newContext({ viewport: { width: w, height: 844 }, hasTouch: true, isMobile: true })).newPage(); await hand.goto(url); await hand.waitForTimeout(350);
        const low = await hand.evaluate(() => [...document.querySelectorAll('.uix-chips button,.grp button')].filter(x => x.offsetParent && !x.closest('.uix-menu,.uix-set') && !x.matches('.uix-past') && x.getBoundingClientRect().height < 43.5).map(x => x.textContent.trim().slice(0, 20) + ' ' + Math.round(x.getBoundingClientRect().height)));
        is(at + ' under a finger: ' + low.slice(0, 3).join(', '), !low.length); await hand.context().close();
      }
      await page.context().close();
    }
  };
  await Promise.all([1, 2, 3, 4, 5, 6].map(lane));
  bad.slice(0, 60).forEach(line => console.log(line));
  console.log(n + ' checks, ' + bad.length + ' failed');
  await b.close(); process.exit(bad.length ? 1 : 0);
})();
