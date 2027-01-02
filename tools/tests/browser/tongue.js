/* Opens every built board in English and in Arabic and looks for words in the other language: on the page, in the list of pages, in the settings, in the names for a screen reader.
   Beside the product itself only a few things may keep their own language: the tables of its texts, samples of its type, quoted words, the name of a language, code.
   node tools/tests/browser/tongue.js FOLDER...   Needs Playwright with Chromium. */
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
let bad = 0, done = 0;

/* Runs in the page. Gives back [where, text] for every text in the other language. */
const look = ([lang, main]) => {
  const out = [], arabic = /[\u0621-\u064a]{2}/, own = '.uix-paper,.uix-texts,script,style,.uix-said,.t-texts-text,.t-system-top,[data-quote]';
  if (!main && !document.querySelector('.uix-fluid')) return out;
  const names = new Set(Array.from(document.querySelectorAll('.uix-pair button,button.uix-pair,.uix-texts th')).map(one => one.textContent.trim()).concat(['العربية', 'English']));
  const wrong = text => {
    if (lang === 'en') return arabic.test(text);
    if (/^(?:Tablet|Laptop|TV|Light|Dark|All|None|Yes|No)$/.test(text)) return true;      /* one word is enough when it is ours */
    if (arabic.test(text)) return false;
    return (text.replace(/\bpx\b/g, ' ').replace(/\S*[\d/_.:{}<>@#\\\-]\S*/g, ' ').match(/(?<![\w-])[a-z]{2,}(?![\w-])/g) || []).length >= 2;
  };
  const where = node => { let at = node; while (at && !at.className) at = at.parentElement; const part = node.closest('.uix-sec,header,nav,aside'); return ((part && (part.id || part.className)) || '') + ' ' + node.localName + '.' + (at && typeof at.className === 'string' ? at.className : ''); };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const text = walk.currentNode.nodeValue.trim(), node = walk.currentNode.parentElement;
    if (!text || node.closest(own) || node.closest('code,a[href^="http"],[class*="-code"]') || text.split(/, |، /).every(one => names.has(one))) continue;
    if (lang === 'en' && /[a-z]{3}.*[a-z]{3}/i.test(text) && (text.match(/[\u0600-\u06ff]{2,}/g) || []).length < 2) continue;      /* an English sentence that names a letter form or a word */
    if (node.closest('.t-texts-never') && node.matches('b,s')) continue;                        /* the words to use and to avoid, in their own language */
    if (wrong(text)) out.push([where(node), text.slice(0, 80)]);
  }
  document.querySelectorAll('[aria-label],[title],[placeholder]').forEach(node => ['aria-label', 'title', 'placeholder'].forEach(key => {
    const text = node.getAttribute(key);
    if (text && !node.closest(own) && !names.has(text) && lang === 'en' && arabic.test(text)) out.push(['@' + key + ' ' + where(node), text.slice(0, 80)]);
  }));
  return out;
};

(async () => {
  const browser = await chromium.launch(), jobs = [];
  for (const folder of process.argv.slice(2)) for (const name of fs.readdirSync(folder).filter(one => one.endsWith('.html'))) for (const lang of ['en', 'ar']) jobs.push([path.resolve(folder, name), lang]);
  const work = async () => {
    while (jobs.length) {
      const [file, lang] = jobs.shift(), context = await browser.newContext({ viewport: { width: 1440, height: 900 } }), page = await context.newPage();
      await page.goto('file://' + file);
      const offered = await page.evaluate(lang => {
        const data = JSON.parse(document.querySelector('#uix-data,#doc-data,#map-data').textContent);
        localStorage.setItem('uixmap:' + data.project.id + ':boards', JSON.stringify({ v: 1, lang, theme: 'dark', order: [], models: {} }));
        return !data.bars || Boolean(data.bars[lang]);
      }, lang);
      if (offered) {
        await page.reload();
        await page.waitForTimeout(900);
        done += 1;
        for (const view of page.frames()) {
          let rows = [];
          try { rows = await view.evaluate(look, [lang, view === page.mainFrame()]); } catch (error) { rows = [['could not be read', String(error.message).slice(0, 120)]]; }
          const told = new Set();
          for (const row of rows) { bad += 1; const line = row.join(' | '); if (!told.has(line) && told.size < 12) { told.add(line); console.log('FAIL', path.basename(file), lang, line); } }
        }
      }
      await context.close();
    }
  };
  await Promise.all([1, 2, 3, 4].map(work));
  await browser.close();
  console.log(done + ' pages, ' + bad + ' texts in the other language');
  process.exit(bad || !done ? 1 : 0);
})();
