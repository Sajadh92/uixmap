/* node walk.js <style|all> [dist] : opens every page of the library in a style, in Arabic and English, light and dark,
   at 1400 and 375 px, and prints what is wrong. It ends with 0 only when nothing is. */
const path = require('path'), fs = require('fs');
// Playwright: installed here, or named in PLAYWRIGHT, or left by npx on this computer.
const { chromium } = (() => { const npx = path.join(require('os').homedir(), '.npm/_npx');
  for (const at of [process.env.PLAYWRIGHT, 'playwright', ...(fs.existsSync(npx) ? fs.readdirSync(npx).map(d => path.join(npx, d, 'node_modules/playwright')) : [])]) try { if (at) return require(at); } catch {}
  throw Error('Install playwright, or name its folder in PLAYWRIGHT'); })();

const look = () => {
  const found = new Set(), wide = document.documentElement.scrollWidth - innerWidth, ids = {};
  if (wide > 1) found.add(`the page is ${wide} px too wide`);
  if (!document.querySelector('h1')) found.add('the page has no h1');
  for (const e of document.querySelectorAll('main button, main a'))
    if (!e.closest('[inert]') && e.offsetWidth && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.textContent.trim() && !e.querySelector('[aria-label]')) found.add(`a control without a name: .${e.className}`);
  document.querySelectorAll('[id]').forEach(e => { ids[e.id] = (ids[e.id] || 0) + 1; });
  for (const id in ids) if (ids[id] > 1) found.add(`the id ${id} stands twice`);
  return [...found];
};

(async () => {
  const [, , which, dist = path.join(__dirname, '../dist')] = process.argv;
  if (!which) { console.log('node walk.js <style|all> [dist]'); process.exit(2); }
  const page = 'file://' + path.resolve(dist) + '/index.html', browser = await chromium.launch({ channel: 'chrome' }), seen = {};
  let pages = 0;
  const first = await browser.newPage(); await first.goto(page);
  const [styles, routes] = await first.evaluate(() => [UIXMAP.styles.map(s => s.id), ['#/', '#/library', '#/models', '#/plugin', ...UIXMAP.groups.flatMap(g => g.kind === 'model' ? g.items.map(i => '#/model/' + i.id) : ['#/group/' + g.id, '#/part/' + g.items[0].id])]]);
  if (which !== 'all' && !styles.includes(which)) { console.log(`There is no style ${which}. Build the site first.`); process.exit(2); }
  const walk = async (style, lang, mode, width) => {
    const context = await browser.newContext({ viewport: { width, height: 900 } }), p = await context.newPage();
    let at = '';
    const say = m => (seen[`${m} | ${at}`] ??= []).push(`${style} ${lang} ${mode} ${width}`);
    p.on('pageerror', e => say('error: ' + e.message));
    await p.addInitScript(s => { for (const k in s) localStorage.setItem('UIX-Map.' + k, JSON.stringify(s[k])); }, { lang, mode, style });
    await p.goto(page);
    for (at of ['#/style/' + style, ...routes]) { pages++; await p.evaluate(h => { location.hash = h; }, at); await p.waitForTimeout(120); (await p.evaluate(look)).forEach(say); }
    await context.close();
  };
  const jobs = (which === 'all' ? styles : [which]).flatMap((s, i) => which === 'all'
    ? [[s, i % 2 ? 'en' : 'ar', i % 3 ? 'light' : 'dark', 1400], [s, i % 2 ? 'ar' : 'en', i % 3 ? 'dark' : 'light', 375]]
    : ['ar', 'en'].flatMap(l => ['light', 'dark'].flatMap(m => [[s, l, m, 1400], [s, l, m, 375]])));
  while (jobs.length) await Promise.all(jobs.splice(0, 12).map(j => walk(...j)));
  for (const k in seen) console.log(k, '<-', seen[k].slice(0, 4).join(', '), seen[k].length > 4 ? `and ${seen[k].length - 4} more` : '');
  console.log(`${pages} pages, ${Object.keys(seen).length} faults`);
  await browser.close(); process.exit(Object.keys(seen).length ? 1 : 0);
})();
