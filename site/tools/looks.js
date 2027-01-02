/* Measures one finished screen in each style of the library and prints it as JSON: what each box looks like, where it stands, and its
   words. looks.py turns that into plugins/uixmap/data/styles. Needs Playwright with Chromium, and the network for the fonts.
     node site/tools/looks.js [clean,bold] */
'use strict';
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const SITE = path.resolve(__dirname, '..'), WIDE = 1200, HIGH = 750, PART = 'model-dashboard';

const measure = ([part, wide, high]) => {
  const main = document.querySelector('[data-item="' + part + '"]'), round = n => Math.round(n), boxes = [], words = [], heads = [], icons = [];
  const LOOK = ['background-color', 'background-image', 'background-size', 'background-position', 'background-repeat', 'background-origin', 'background-clip', 'border-top', 'border-right', 'border-bottom', 'border-left', 'border-radius', 'border-image-source', 'border-image-slice', 'border-image-width', 'border-image-outset', 'border-image-repeat', 'mask-image', 'mask-size', 'mask-position', 'mask-repeat', 'mask-composite', 'mask-clip', 'mask-origin', 'box-shadow', 'clip-path', 'transform', 'opacity'];
  const none = /^(none|normal|auto|0px|0px none .*|0px solid .*|rgba\(0, 0, 0, 0\)|repeat|0% 0%|1|100%|0|stretch|padding-box|border-box|add)$/;
  const look = s => LOOK.map(k => [k, s.getPropertyValue(k)]).filter(([, v]) => v && !none.test(v)).map(([k, v]) => k + ':' + v.replace(/\.(\d\d)\d+/g, '.$1')).join(';');
  const seen = css => /background-|border-(top|right|bottom|left)|box-shadow/.test(css);
  const size = (node, r) => node.offsetWidth ? [node.offsetWidth, node.offsetHeight] : [r.width, r.height];   // before it is turned
  const add = (node, pseudo, from) => {
    const s = getComputedStyle(node, pseudo), css = look(s);
    if (!seen(css) || s.visibility === 'hidden' || s.display === 'none') return;
    let r = from;
    if (pseudo) {
      if (s.content === 'none' || s.content === 'normal' || s.position !== 'absolute') return;
      const own = getComputedStyle(node), px = k => parseFloat(s[k]);
      r = { left: from.left + parseFloat(own.borderLeftWidth) + px('left'), top: from.top + parseFloat(own.borderTopWidth) + px('top') };
      r.width = px('width') + (s.boxSizing === 'border-box' ? 0 : px('paddingLeft') + px('paddingRight') + px('borderLeftWidth') + px('borderRightWidth'));
      r.height = px('height') + (s.boxSizing === 'border-box' ? 0 : px('paddingTop') + px('paddingBottom') + px('borderTopWidth') + px('borderBottomWidth'));
      if (![r.left, r.top, r.width, r.height].every(Number.isFinite)) return;
    } else { const [w, h] = size(node, r); r = { left: r.left + (r.width - w) / 2, top: r.top + (r.height - h) / 2, width: w, height: h }; }
    if (r.top > high || r.left > wide || r.width < 1 || r.height < 1) return;
    boxes.push([round(r.left), round(r.top), round(r.width), round(r.height), css]);
  };
  const walk = node => {
    const s = getComputedStyle(node), r = node.getBoundingClientRect();
    if (s.display === 'none' || s.visibility === 'hidden' || r.top > high || node.matches('.sr,option,script,style')) return;
    if (node.matches('svg')) {
      if (node.closest('.ico') || node.matches('.ico')) icons.push([round(r.left), round(r.top), round(r.width), s.color, parseFloat(s.strokeWidth) || 2, node.querySelector('use') ? node.querySelector('use').getAttribute('href') : node.innerHTML]);
      return;
    }
    if (node.matches('.ico')) { const svg = node.querySelector('svg'); if (!svg) icons.push([round(r.left), round(r.top), round(r.width), s.color, 2, node.dataset.i || '']); }
    if (node.matches('.art')) return;                                       // a drawn person becomes a plain sign
    add(node, null, r); add(node, '::before', r);
    if (node.matches('.avatar')) icons.push([round(r.left + 5), round(r.top + 5), round(r.width - 10), s.color, 2, '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>']);
    const put = (text, box, at) => { if (text.trim() && box.width > 3 && box.top < high) (node.closest('h1') ? heads : words).push([round(box.left), round(box.top), round(box.width), round(box.height), text.trim(), at.color, parseFloat(at.fontSize), +at.fontWeight, at.fontFamily, at.fontStyle, parseFloat(at.letterSpacing) || 0]); };
    if (node.matches('input')) { const at = getComputedStyle(node, '::placeholder'), pen = document.createElement('canvas').getContext('2d'); pen.font = s.font; put(node.placeholder, { left: r.left + parseFloat(s.paddingLeft), top: r.top + r.height / 2 - 12, width: pen.measureText(node.placeholder).width, height: 24 }, { color: at.color, fontSize: s.fontSize, fontWeight: s.fontWeight, fontFamily: s.fontFamily }); }
    else if (node.matches('select')) put(node.selectedOptions[0].text, (() => { const pen = document.createElement('canvas').getContext('2d'); pen.font = s.font; return { left: r.left + parseFloat(s.paddingLeft), top: r.top + r.height / 2 - 12, width: pen.measureText(node.selectedOptions[0].text).width, height: 24 }; })(), s);
    else for (const kid of node.childNodes) {
      if (kid.nodeType === 1) walk(kid);
      else if (kid.nodeType === 3 && kid.data.trim()) {                       // one entry for each line of a text
        const range = document.createRange(), lines = [];
        for (const word of kid.data.matchAll(/\S+/g)) {
          range.setStart(kid, word.index); range.setEnd(kid, word.index + word[0].length);
          const b = range.getBoundingClientRect(), last = lines[lines.length - 1];
          if (!node.closest('h1') && last && Math.abs(last.top - b.top) < 4) { last.text += ' ' + word[0]; last.width = b.right - last.left; } else lines.push({ left: b.left, top: b.top, width: b.width, height: b.height, text: word[0] });
        }
        lines.forEach(line => put(line.text, line, s));
      }
    }
    add(node, '::after', r);
  };
  const page = [];
  for (let n = main; n; n = n.parentElement) { const s = getComputedStyle(n), css = look(s); if (/background-/.test(css)) page.unshift(css.split(';').filter(x => x.startsWith('background-')).join(';')); }
  walk(main);
  return { page, boxes, words, heads, icons };
};

(async () => {
  const only = (process.argv[2] || '').split(',').filter(Boolean), proxy = process.env.HTTPS_PROXY, out = {};
  const all = fs.readdirSync(path.join(SITE, 'library/styles')).map(name => name.replace(/\.css$/, '')).sort();
  const browser = await chromium.launch(proxy ? { proxy: { server: proxy } } : {});
  const context = await browser.newContext({ viewport: { width: WIDE, height: HIGH }, reducedMotion: 'reduce', ignoreHTTPSErrors: !!proxy });
  for (const id of all.filter(one => !only.length || only.includes(one))) {
    const page = await context.newPage();
    await page.goto('file://' + path.join(SITE, 'dist/index.html') + '#bare=1&style=' + id + '&mode=light&lang=en&group=models');
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(1500);
    if (!await page.evaluate(() => [...document.fonts].filter(one => one.status === 'loaded').length)) throw new Error(id + ': its fonts did not load');
    await page.locator('[data-item="' + PART + '"]').first().evaluate(node => scrollTo(0, node.getBoundingClientRect().top + scrollY - 2));
    await page.waitForTimeout(300);
    out[id] = await page.evaluate(measure, [PART, WIDE, HIGH]);
    await page.close();
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(error => { console.error(error.message); process.exit(1); });
