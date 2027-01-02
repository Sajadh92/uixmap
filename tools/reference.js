/* Takes one picture of every kind of board of the reference project, or compares them with the kept ones.
     node tools/reference.js <dist folder> <pictures folder> keep|compare <folder for the differences> [name,name]
     node tools/reference.js - <pictures folder> small <folder of the smaller copies> [name,name]
   tools/reference.py builds the project and calls this. Needs Playwright with Chromium. */
'use strict';
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const [dist, kept, mode, out, some] = process.argv.slice(2);
const list = JSON.parse(fs.readFileSync(path.join(__dirname, 'reference.json'), 'utf8')), only = (some || '').split(',').filter(Boolean);
const WIDTH = 1200, NEAR = 32, SHARE = 0.002;            // a pixel differs past 32 of 255 in one colour; a picture differs past 2 in 1000 pixels

(async () => {
  const browser = await chromium.launch(), bad = [];
  fs.mkdirSync(kept, { recursive: true });
  const bench = await (await browser.newContext()).newPage();
  if (mode === 'small') {
    fs.mkdirSync(out, { recursive: true });
    for (const one of list.pictures.filter(each => !only.length || only.includes(each.name))) {
      const data = fs.readFileSync(path.join(kept, one.name + '.webp')).toString('base64');
      const less = await bench.evaluate(async ([old, width]) => {
        const image = new Image(); image.src = 'data:image/webp;base64,' + old; await image.decode();
        const w = Math.min(width, image.width), h = Math.round(image.height * w / image.width), canvas = new OffscreenCanvas(w, h), pen = canvas.getContext('2d'); pen.imageSmoothingQuality = 'high'; pen.drawImage(image, 0, 0, w, h);
        const bytes = new Uint8Array(await (await canvas.convertToBlob({ type: 'image/webp', quality: 0.55 })).arrayBuffer()); let text = ''; for (const one of bytes) text += String.fromCharCode(one); return btoa(text);
      }, [data, 1000]);
      fs.writeFileSync(path.join(out, one.name + '.webp'), Buffer.from(less, 'base64'));
    }
    await browser.close(); return;
  }
  for (const one of list.pictures.filter(each => !only.length || only.includes(each.name))) {
    const context = await browser.newContext({ viewport: { width: one.width || 1440, height: one.height || 1000 }, reducedMotion: 'reduce', colorScheme: 'light', timezoneId: 'Asia/Baghdad', locale: 'en' });
    const page = await context.newPage(), wrong = [];
    page.on('pageerror', error => wrong.push(error.message));
    await page.goto('file://' + path.join(path.resolve(dist), one.file));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(900);
    for (const press of one.press || []) {
      const button = page.locator(press).first();
      if (!await button.count()) { wrong.push('nothing to press at ' + press); continue; }
      await button.evaluate(node => node.click());
      await page.waitForTimeout(350);
    }
    if (one.to) await page.evaluate(([to, lift]) => { const node = document.querySelector(to); scrollTo(0, node.getBoundingClientRect().top + scrollY - lift); }, [one.to, one.lift || 110]);
    await page.waitForTimeout(1300);
    const shot = (await page.screenshot({ fullPage: Boolean(one.full) })).toString('base64'), file = path.join(kept, one.name + '.webp');
    await context.close();
    const before = mode === 'compare' && fs.existsSync(file) ? fs.readFileSync(file).toString('base64') : null;
    const result = await bench.evaluate(async ([now, old, width, near]) => {
      const open = async (data, kind) => { const image = new Image(); image.src = 'data:image/' + kind + ';base64,' + data; await image.decode(); return image; };
      const paint = (image, w, h) => { const canvas = new OffscreenCanvas(w, h), pen = canvas.getContext('2d', { willReadFrequently: true }); pen.imageSmoothingQuality = 'high'; pen.drawImage(image, 0, 0, w, h); return { canvas, pen }; };
      const text = async canvas => { const blob = await canvas.convertToBlob({ type: 'image/webp', quality: 0.8 }); return new Promise(done => { const reader = new FileReader(); reader.onload = () => done(reader.result.split(',')[1]); reader.readAsDataURL(blob); }); };
      const image = await open(now, 'png'), w = Math.min(width, image.width), h = Math.round(image.height * w / image.width), fresh = await text(paint(image, w, h).canvas);
      if (!old) return { fresh };
      const a = await open(fresh, 'webp'), b = await open(old, 'webp');
      if (a.width !== b.width || a.height !== b.height) return { fresh, share: 1, why: 'it was ' + b.width + ' x ' + b.height + ' and is ' + a.width + ' x ' + a.height };
      const one = paint(a, w, h), two = paint(b, w, h), x = one.pen.getImageData(0, 0, w, h), y = two.pen.getImageData(0, 0, w, h).data;
      let count = 0;
      for (let at = 0; at < y.length; at += 4) {
        if (Math.max(Math.abs(x.data[at] - y[at]), Math.abs(x.data[at + 1] - y[at + 1]), Math.abs(x.data[at + 2] - y[at + 2])) > near) { count += 1; x.data[at] = 255; x.data[at + 1] = 0; x.data[at + 2] = 200; } else x.data[at + 3] = 90;
      }
      one.pen.putImageData(x, 0, 0);
      return { fresh, share: count / (w * h), marked: count ? await text(one.canvas) : null };
    }, [shot, before, WIDTH, NEAR]);
    if (mode === 'keep') { fs.writeFileSync(file, Buffer.from(result.fresh, 'base64')); console.log('kept', one.name, Math.round(result.fresh.length * 0.75 / 1024) + ' KB'); }
    else if (!before) wrong.push('there is no kept picture');
    else if (result.share > SHARE) {
      fs.mkdirSync(out, { recursive: true });
      fs.writeFileSync(path.join(out, one.name + '.now.webp'), Buffer.from(result.fresh, 'base64'));
      if (result.marked) fs.writeFileSync(path.join(out, one.name + '.marked.webp'), Buffer.from(result.marked, 'base64'));
      wrong.push('looks different: ' + (result.why || (result.share * 100).toFixed(2) + ' percent of the picture'));
    } else console.log('same', one.name);
    wrong.forEach(text => { bad.push(one.name); console.log('DIFFERENT', one.name + ':', text); });
  }
  await browser.close();
  process.exit(bad.length ? 1 : 0);
})();
