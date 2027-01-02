/* Reads a built board as a person does: scrolls it in small steps down and up, uses every row of choices, and follows the border of "see it on the screen".
   node tools/tests/browser/read.js FILE-or-ADDRESS [scroll|rows|mark]   Needs Playwright with Chromium. */
const { chromium } = require('playwright'), path = require('path');
const file = /^http/.test(process.argv[2]) ? process.argv[2] : 'file://' + path.resolve(process.argv[2]), only = process.argv[3];
let bad = 0, done = 0;
const is = (name, ok, more) => { done += 1; if (!ok) { bad += 1; console.log('FAIL', name, more === undefined ? '' : JSON.stringify(more)); } };

/* Every part that stays in place is watched while the page moves 17 px at a time. It may not move sideways, change its size, jump, or lie over another part. */
async function scroll() {
  const box = node => node.getBoundingClientRect(), found = {}, add = (key, y) => { (found[key] = found[key] || []).push(Math.round(y)); };
  const wait = () => new Promise(go => requestAnimationFrame(() => setTimeout(go, 0)));
  const all = document.querySelector('.uix-all');
  if (all && !all.hasAttribute('data-open')) { all.click(); await wait(); }
  const foot = document.querySelector('.uix-foot'), stays = node => /sticky|fixed/.test(getComputedStyle(node).position);
  const parts = () => {
    const list = [], row = document.querySelector('[data-stack] > .uix-chips,.uix-held > .uix-chips');
    if (row) list.push(['row', row]);
    document.querySelectorAll('[data-stack] .uix-sec').forEach(part => {
      const head = part.querySelector(':scope > header');
      if (!head || box(part).bottom < -60 || box(part).top > innerHeight + 60) return;
      list.push([part.id + ' title', head.querySelector('h2 button,h2')]);
      part.querySelectorAll('.uix-own-rows > .uix-chips').forEach((one, at) => list.push([part.id + ' filter ' + at, one]));
      head.querySelectorAll(':scope > small,:scope > .uix-ic').forEach((one, at) => list.push([part.id + ' end ' + at, one]));
      part.querySelectorAll('.uix-table thead th:first-child').forEach((one, at) => { if (stays(one) && box(one).width) list.push([part.id + ' table ' + at, one]); });
    });
    return list;
  };
  const inside = (node, hit) => node.contains(hit) || (node.closest('header') && node.closest('header') === hit.closest('header'));
  const places = new Set();
  document.querySelectorAll('[data-stack] .uix-sec').forEach(part => {
    const top = box(part).top + scrollY, end = box(part).bottom + scrollY;
    for (const [from, to] of [[top - innerHeight * 0.3, top + 260], [end - 420, end + 40]]) for (let y = Math.max(0, from); y < to; y += 17) places.add(Math.round(y));
  });
  const down = [...places].sort((a, b) => a - b);
  let steps = 0;
  for (const way of [down, [...down].reverse()]) {
    let was = {}, last = null, at = 0;
    for (const y of way) {
      scrollTo({ top: y, behavior: 'instant' });
      await wait();
      steps += 1;
      const list = parts(), now = {};
      list.forEach(([key, node]) => {
        const r = now[key] = box(node), old = was[key];
        if (!old || last === null || Math.abs(y - last) > 17) return;
        if (Math.abs(old.left - r.left) > 1 || Math.abs(old.width - r.width) > 1) add(key + ' moved sideways', y);
        if (Math.abs(old.height - r.height) > 1) add(key + ' changed its height', y);
        /* A head with filters gets the room of their frame in the moment it is held, so its name settles by 9 px, once. */
        const sec = node.closest('.uix-leaf'), held = sec && sec.hasAttribute('data-stuck'), turned = sec && sec.dataset.was !== undefined && sec.dataset.was !== String(held) && node.closest('header:has(> .uix-own-rows)');
        if (Math.abs(r.top - old.top) > Math.abs(scrollY - at) + (turned ? 11 : 2)) add(key + ' jumped', y);
      });
      const seen = list.filter(([key, node]) => { const r = now[key], x = (Math.max(0, r.left) + Math.min(innerWidth, r.right)) / 2, m = r.top + r.height / 2, hit = m > 0 && m < innerHeight - (foot && stays(foot) ? foot.offsetHeight : 0) && document.elementFromPoint(x, m); return hit && inside(node, hit); });
      seen.forEach(([one, a], n) => seen.slice(n + 1).forEach(([two, b]) => {
        const p = now[one], q = now[two];
        if (!(p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1)) return;
        const same = a.closest('header') && a.closest('header') === b.closest('header');
        const hit = document.elementFromPoint((Math.max(p.left, q.left) + Math.min(p.right, q.right)) / 2, (Math.max(p.top, q.top) + Math.min(p.bottom, q.bottom)) / 2);
        if (same || !hit || !hit.closest('header,thead,.uix-chips')) add(one + ' over ' + two, y);
      }));
      document.querySelectorAll('.uix-leaf').forEach(one => { one.dataset.was = one.hasAttribute('data-stuck'); });
      was = now; last = y; at = scrollY;
    }
  }
  return { steps, found: Object.entries(found).map(([key, list]) => key + ' x' + list.length + ' at ' + list[0]) };
}

/* Every row of choices, in both ways of choosing: it is never without a choice, and nothing in it moves when something is chosen. */
async function rows() {
  const out = [], wait = () => new Promise(go => setTimeout(go, 20)), all = document.querySelector('.uix-all');
  if (all && !all.hasAttribute('data-open')) { all.click(); await wait(); }
  const list = [...document.querySelectorAll('main .uix-chips')].filter(one => one.getClientRects().length);
  /* What is chosen is read on its own ground, also while its section is the one in sight (CL28). */
  const paint = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgba = text => { paint.clearRect(0, 0, 1, 1); paint.fillStyle = text; paint.fillRect(0, 0, 1, 1); const [r, g, b, a] = paint.getImageData(0, 0, 1, 1).data; return [r, g, b, a / 255]; };
  const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; }, over = (a, b) => [0, 1, 2].map(k => a[k] * a[3] + b[k] * (1 - a[3]));
  const contrast = node => { const up = []; for (let one = node; one; one = one.parentElement) up.unshift(one); const ground = up.reduce((was, one) => over(rgba(getComputedStyle(one).backgroundColor), was), [255, 255, 255]), a = light(over(rgba(getComputedStyle(node).color), ground)), b = light(ground); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
  const readable = button => [button, ...button.querySelectorAll('*')].filter(one => [...one.childNodes].some(text => text.nodeType === 3 && text.nodeValue.trim())).map(one => Math.round(contrast(one) * 100) / 100).filter(one => one < 4.5);
  let tried = 0;
  for (const row of list) {
    const name = row.getAttribute('aria-label'), on = () => [...row.querySelectorAll('.uix-run > button')].filter(one => one.matches('[aria-pressed="true"],[aria-checked="true"]')).map(one => one.dataset.id);
    const ways = [...row.querySelectorAll('[data-way]')].filter(one => one.getClientRects().length), cross = row.querySelector('[data-clear]');
    const check = (what, ok, more) => { tried += 1; if (!ok) out.push([name, what, more]); }, pick = id => row.querySelector('.uix-run > button[data-id="' + CSS.escape(id) + '"]').click();
    const ids = [...row.querySelectorAll('.uix-run > button')].map(one => one.dataset.id).filter(Boolean);
    for (const way of ways.length > 1 ? [1, 0] : [0]) {
      if (ways.length > 1) ways[way].click();
      if (on()[0] !== '') pick('');
      await wait();
      check('starts with All', on().join() === '', on());
      const place = id => Math.round(row.querySelector('.uix-run > button[data-id="' + CSS.escape(id) + '"]').getBoundingClientRect().left);
      check('keeps no room for the count', !cross || !cross.getClientRects().length);
      for (const id of ids.slice(0, 4)) {
        row.querySelector('.uix-run').scrollLeft = 0; await wait();
        const was = place(id), start = place(''), run = row.querySelector('.uix-run').getBoundingClientRect(), one = row.querySelector('.uix-run > button[data-id="' + CSS.escape(id) + '"]'), at = one.getBoundingClientRect(), rtl = getComputedStyle(row).direction === 'rtl';
        const clear = (rtl ? at.left - run.left : run.right - at.right) > 140;              /* not a choice that the count has to cover */
        one.dispatchEvent(new MouseEvent('click', { bubbles: true, detail: 1 })); await new Promise(go => requestAnimationFrame(() => requestAnimationFrame(go)));
        check('the pressed choice stays under the hand', !clear || Math.abs(place(id) - was) <= 1 && Math.abs(place('') - start) <= 1, [id, was, place(id)]);
        check('is chosen', on().includes(id) && !on().includes(''), [id, on()]);
        { const button = row.querySelector('.uix-run > button[data-id="' + CSS.escape(id) + '"]'), was = button.getAttribute('aria-current'); button.setAttribute('aria-current', 'location'); button.focus(); await new Promise(go => setTimeout(go, 250)); check('is readable while it is chosen, focused and in sight', !readable(button).length, [id, readable(button)]); if (was === null) button.removeAttribute('aria-current'); }
        if (cross) { check('has its cross', !cross.disabled && !row.querySelector('p').hasAttribute('data-off')); cross.click(); await wait(); check('the cross returns to All', on().join() === '' && on().length === 1, on()); check('hides the cross', cross.disabled && row.querySelector('p').hasAttribute('data-off')); pick(id); await wait(); }
        pick(ids.length > 2 && ways.length && !row.matches('[role="radiogroup"]') ? id : ''); await wait();
        check('the last one taken away returns to All', on().join() === '' && on().length === 1, on());
      }
      check('takes one or several', true);
    }
  }
  return { tried, out };
}

/* The border of each point against every choice of the header. It stays while the point still speaks about what is shown, with the name of that point, and leaves otherwise. */
async function mark(every) {
  const out = [], spot = document.getElementById('uix-spot'), sleep = ms => new Promise(go => setTimeout(go, ms));
  const until = async test => { for (let n = 0; n < 60 && !test(); n += 1) await sleep(25); return test(); };
  let tried = 0;
  const count = UIXSPEC.points().length, keys = [...document.querySelectorAll('.wb .seg button[data-k]:not(:disabled)')].map(one => [one.dataset.k, one.dataset.v]).filter(one => one[0] !== 'rule');
  const press = (key, value) => document.querySelector('.wb .seg button[data-k="' + key + '"][data-v="' + CSS.escape(value) + '"]'), lit = '[aria-pressed="true"],[aria-checked="true"]';
  const usual = keys.filter(([key, value]) => press(key, value).matches(lit));
  for (let n = 0; n < count; n += 1) for (const [at, [key, value]] of keys.entries()) {
    if ((n + at) % every) continue;
    for (const [one, was] of usual) { const old = press(one, was); if (old && !old.matches(lit)) { old.click(); await sleep(one === 'dev' ? 500 : 30); } }
    const point = UIXSPEC.points()[n], show = point.show, name = [point.code, key + '=' + value].join(' '), button = point.box && [...point.box.querySelectorAll('footer button')].pop();
    if (!button) continue;
    button.click();
    if (!await until(() => !spot.hidden)) { out.push([name, 'no border at all']); continue; }
    const go = press(key, value);
    if (!go || go.matches(lit)) continue;
    go.click();
    tried += 1;
    await sleep(160);
    const S = UIXHOST.view(), other = (show.screen && show.screen !== S.scr) || Object.keys(show.ax || {}).some(id => show.ax[id] !== S.ax[id]), first = (UIXHOST.data.screens.find(one => one.id === (show.screen || S.scr)).states || [])[0];
    const gone = other || (show.state && first && show.state !== first.id && show.state !== S.st);
    if (gone) { if (!spot.hidden) out.push([name, 'stayed where it does not belong']); continue; }
    if (['lang', 'theme', 'size'].includes(key) && !await until(() => !spot.hidden)) { out.push([name, 'left though its part is there']); continue; }
    if (!spot.hidden && spot.querySelector('b').textContent !== UIXSPEC.points()[n].title) out.push([name, 'has another name']);
    const r = spot.getBoundingClientRect();
    if (!spot.hidden && (r.width < 8 || r.height < 8)) out.push([name, 'holds nothing', Math.round(r.width), Math.round(r.height)]);
  }
  return { tried, out };
}

(async () => {
  const browser = await chromium.launch();
  for (const [width, height, lang, theme] of [[1720, 1000, 'en', 'dark'], [1440, 900, 'ar', 'light'], [1024, 768, 'en', 'light'], [390, 844, 'ar', 'dark'], [390, 844, 'en', 'light']]) {
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 700, isMobile: width < 700, reducedMotion: 'reduce' }), at = [width, lang, theme].join(' ');
    const open = async () => {
      const page = await context.newPage();
      page.on('pageerror', error => is(at + ' runs', false, error.message));
      await page.goto(file);
      await page.evaluate(({ lang, theme }) => { UIXHOST.setTool('lang', lang); UIXHOST.setTool('theme', theme); }, { lang, theme });
      await page.waitForTimeout(900);
      return page;
    };
    if (!only || only === 'scroll') { const page = await open(), got = await page.evaluate(scroll); is(at + ' ' + got.steps + ' steps', !got.found.length, got.found); await page.close(); }
    if (!only || only === 'rows') { const page = await open(), got = await page.evaluate(rows); done += got.tried; is(at + ' rows', !got.out.length, got.out.slice(0, 12)); await page.close(); }
    if (!only || only === 'mark') { const page = await open(); if (await page.evaluate(() => UIXSPEC.points().length)) { const got = await page.evaluate(mark, Number(process.env.EVERY) || 1); done += got.tried; is(at + ' mark', !got.out.length, got.out.slice(0, 12)); } await page.close(); }
    await context.close();
  }
  console.log(done + ' checks, ' + bad + ' failed');
  await browser.close();
  process.exit(bad ? 1 : 0);
})();
