/* UIX-Map brand board: the story of the logo, its versions, and the places that are ready for it. Drawn from brand.json. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Logo', parts: 'Sections', written: 'The logo in detail', writtenT: 'Read by whoever builds with the logo, and by anyone who wants the details.', meaning: 'What it means', use: 'Used for', on: 'Stands', shows: 'Picture', together: 'Space and size', about: 'About the logo',
      nothing: 'Nothing is written about the logo yet.', readyOf: '{n} of {m} places ready', noPlaces: 'No place is listed yet.',
      story: 'The story', file: 'Read in the project: {n}', user: 'In the words of the owner: {n}', userOnly: 'In the words of the owner.', reading: 'Our reading of the shape. Not confirmed.',
      source: 'Where the logo comes from', existing: 'It existed before this design and is not changed here.', 'new': 'It is new and was drawn for this design.', wordmark: 'There is no picture yet. The name itself is the logo.',
      files: 'Versions', filesT: 'Every version is a file of its own. Pick the one made for the surface under it.', light: 'on light', dark: 'on dark', brand: 'on the brand colour', proposed: 'proposed, not decided',
      sizes: 'Small sizes', sizesT: 'Drawn at the real size. Where the full version is no longer clear, a simpler one takes its place.',
      clear: 'Free space', clearT: 'Nothing else comes closer than the dashed line.', unit: 'Measured with: {n}',
      wrong: 'Wrong use', wrongT: 'Each picture shows a mistake.', no: 'Wrong',
      ready: 'Places', readyT: 'Where the product shows the logo, and what each place still needs.', reason: 'Reason', fix: 'What to do', 
      s_ready: 'ready', 's_needs-version': 'needs a version', s_unfit: 'does not fit',
      missing: 'Files to make', missingT: 'Give this list to the person who draws the logo.', size: 'Size', why: 'Why', none: 'No file is missing.', gone: 'This version has no file.' },
    ar: { title: 'الشعار', parts: 'الأقسام', written: 'الشعار بالتفصيل', writtenT: 'يقرؤه من يبني بالشعار، ومن يريد التفاصيل.', meaning: 'المعنى', use: 'يُستخدم في', on: 'مكانه', shows: 'الصورة', together: 'المساحة والحجم', about: 'عن الشعار',
      nothing: 'لم يُكتب شيء عن الشعار بعد.', readyOf: 'الأماكن الجاهزة: {n} من {m}', noPlaces: 'لم يُذكر أي مكان بعد.',
      story: 'القصة', file: 'مقروء من المشروع: {n}', user: 'بكلام صاحب المشروع: {n}', userOnly: 'بكلام صاحب المشروع.', reading: 'هذه قراءتنا نحن للشكل، ولم يؤكدها أحد.',
      source: 'من أين جاء الشعار', existing: 'كان موجودا قبل هذا التصميم، ولا نغيره هنا.', 'new': 'شعار جديد رُسم لهذا التصميم.', wordmark: 'لا توجد صورة بعد. الاسم نفسه هو الشعار.',
      files: 'النسخ', filesT: 'كل نسخة ملف مستقل. اختر النسخة المصنوعة للسطح الذي تحتها.', light: 'فوق سطح فاتح', dark: 'فوق سطح غامق', brand: 'فوق لون الهوية', proposed: 'مقترحة ولم تُحسم',
      sizes: 'الأحجام الصغيرة', sizesT: 'مرسومة بالحجم الحقيقي. عندما لا تعود النسخة الكاملة واضحة تأخذ مكانها نسخة أبسط.',
      clear: 'المساحة الفارغة', clearT: 'لا شيء يقترب أكثر من الخط المتقطع.', unit: 'وحدة القياس: {n}',
      wrong: 'استخدام خاطئ', wrongT: 'كل صورة تبين خطأ واحدا.', no: 'خطأ',
      ready: 'الأماكن', readyT: 'أين يظهر الشعار في المنتج، وما الذي ينقص كل مكان.', reason: 'السبب', fix: 'ما المطلوب', 
      s_ready: 'جاهز', 's_needs-version': 'يحتاج نسخة', s_unfit: 'غير مناسب',
      missing: 'ملفات مطلوبة', missingT: 'أعط هذه القائمة لمن يرسم الشعار.', size: 'القياس', why: 'السبب', none: 'لا ينقص أي ملف.', gone: 'لا يوجد ملف لهذه النسخة.' }
  };

  UIX.template('brand', function (page, ctx) {
    var brand = UIX.data.brand || {}, logos = brand.logos || {}, surfaces = brand.surfaces || {}, html = UIX.html, drawn = 0;
    var speak = window.UIXPAGE.speak(WORDS, ctx), w = speak.w, words = speak.words;
    var rows = function (key) { return Array.isArray(brand[key]) ? brand[key] : []; };
    var story = brand.story || {}, clear = brand.clear || {}, files = rows('files');

    /* "@key" is a text of the project in the language of the frame. Anything else is written as it is. */
    var say = function (value) {
      var text = String(value === undefined || value === null ? '' : value);
      return text.charAt(0) === '@' ? html`<span lang="${ctx.lang}" dir="${ctx.dir}">${ctx.t(text.slice(1))}</span>` : html`<bdi>${text}</bdi>`;
    };
    var code = function (text) { return html`<span class="t-brand-code" dir="ltr">${text}</span>`; };
    var quiet = function (text) { return html`<span class="t-brand-quiet">${text}</span>`; };
    var fileOf = function (id) { return files.filter(function (one) { return one.id === id; })[0]; };
    /* One drawing can stand on the page many times, so every copy gets ids of its own. */
    var logo = function (id, name) {
      var one = logos[id];
      if (!one) return quiet(w('gone'));
      drawn += 1;
      if (one.uri) return html`<span class="t-brand-logo" role="img" aria-label="${name}"><img class="t-brand-img" alt="" srcset="${one.uri} 1x"></span>`;
      return html`<span class="t-brand-logo" role="img" aria-label="${name}">${UIX.raw(one.svg.replace(/uixlogo(\d+)-/g, 'uixlogo$1-' + drawn + '-'))}</span>`;
    };
    var nameOf = function (id) { var one = fileOf(id); return one ? id + ', ' + String(one.file).split('/').pop() : id; };
    var surface = function (id, on, inside) {
      var name = on || (fileOf(id) || {}).on || 'light';
      return html`<div class="t-brand-surface" data-picture data-on="${name}" style="${surfaces[name] ? 'background:' + surfaces[name] : ''}${name === 'brand' && brand.ink ? ';color:' + brand.ink : ''}">${inside || logo(id, nameOf(id))}</div>`;
    };
    var basis = function () {
      if (story.basis === 'file') return w('file', story.ref || '');
      if (story.basis === 'user') return story.ref ? w('user', story.ref) : w('userOnly');
      return w('reading');
    };
    var base = function (file) { return String(file).split('/').pop(); };

    /* The logo comes first, in pictures only. Each picture has a short label, and every word about it stands in the cards below. */
    var tile = function (size, label, picture, mark) {
      return { size: size, draw: function (span) { return html`<figure class="t-brand-tile" data-size="${size}"${span ? html` style="--_span:${span}"` : ''}>${picture}<figcaption><span>${label}</span>${mark || ''}</figcaption></figure>`; } };
    };
    /* The first three have their own places. The others fill whole rows of three or two, so no row ends in a hole. */
    var laid = function (tiles) {
      var rest = tiles.filter(function (one) { return one.size === 'one' || one.size === 'row'; }).length, spans = [];
      while (rest > 0) { var row = rest === 4 || rest < 3 ? Math.min(2, rest) : 3; for (var at = 0; at < row; at += 1) spans.push(12 / row); rest -= row; }
      return tiles.map(function (one) { return one.draw(one.size === 'one' || one.size === 'row' ? spans.shift() : 0); });
    };
    var proposed = function (one) { return one.proposed ? html`<b class="t-brand-tag">${w('proposed')}</b>` : ''; };
    var state = function (one) { return html`<span class="t-brand-state" data-state="${one.status}">${words['s_' + one.status] || one.status}</span>`; };
    var places = rows('ready'), drawnPlaces = places.filter(function (one) { return one.file && logos['ready:' + one.file]; });
    /* Many places can use one file. It is drawn once, with every place that shows it. */
    var seen = {}, placeFiles = drawnPlaces.filter(function (one) { var again = seen[one.file]; seen[one.file] = true; return !again && !files.some(function (row) { return row.file === one.file; }); });
    var pictures = [];
    files.forEach(function (one, at) { pictures.push(tile(files.length === 1 ? 'alone' : at === 0 ? 'big' : at < 3 ? (files.length === 2 ? 'side' : 'wide') : 'one', html`<span dir="ltr">${one.id}</span>`, surface(one.id, one.on), proposed(one))); });
    if (rows('sizes').length) {
      pictures.push(tile('row', w('sizes'), html`<div class="t-brand-surface t-brand-sizes" data-on="light" style="${surfaces.light ? 'background:' + surfaces.light : ''}">${rows('sizes').map(function (one) {
        return html`<div class="t-brand-size"><div class="t-brand-real" style="block-size:${Number(one.px) || 0}px">${logo(one.file, nameOf(one.file))}</div><span>${one.px}</span></div>`;
      })}</div>`));
    }
    if ((clear.text || clear.unit) && files.length) pictures.push(tile('row', w('clear'), surface(files[0].id, files[0].on, html`<div class="t-brand-space">${logo(files[0].id, nameOf(files[0].id))}</div>`)));
    placeFiles.forEach(function (one) {
      pictures.push(tile('one', say(one.place), html`<div class="t-brand-place">${surface(one.file, '', logo('ready:' + one.file, base(one.file)))}</div>`, state(one)));
    });
    var wrong = rows('wrong').map(function (one, at) {
      return tile('one', html`<bdi dir="ltr">W${at + 1}</bdi>`, surface(one.shows, '', html`<div class="t-brand-wrong" data-how="${one.how || ''}">${logo(one.shows, w('no') + ': ' + one.shows)}</div>`), html`<b class="t-brand-no">${w('no')}</b>`);
    });
    var gallery = pictures.length ? html`<div class="t-brand-gallery" aria-label="${w('title')}" role="group">${laid(pictures)}</div>${wrong.length ? html`<div class="t-brand-gallery">${laid(wrong)}</div>` : ''}` : '';

    /* The words: one card for each thing to know, with a short code that a comment can name. */
    var blocks = [];
    var card = function (code, title, body, facts, foot) {
      var known = (facts || []).filter(function (row) { return row[1]; });
      return html`<article class="uix-card"><header><i>${code}</i><h3 dir="auto">${title}</h3></header>${body ? html`<div class="uix-body"><p dir="auto">${body}</p></div>` : ''}${known.length ? html`<dl>${known.map(function (row) {
        return html`<div><dt>${w(row[0])}</dt><dd dir="auto">${row[1]}</dd></div>`;
      })}</dl>` : ''}${foot ? html`<footer>${foot}</footer>` : ''}</article>`;
    };
    var add = function (id, title, lead, cards, n, free) { blocks.push({ id: id, title: title, lead: lead, n: n === undefined ? cards.length : n, body: free ? html`<div class="uix-cards">${cards}</div>` : html`<div data-even="340">${cards}</div>` }); };
    var named = function (ids) { return ids.length ? html`${ids.map(function (id, at) { return html`${at ? ', ' : ''}${code(id)}`; })}` : ''; };

    var tale = [];
    if (story.text) tale.push(card('A1', w('meaning'), say(story.text), [], html`<small data-basis="${story.basis || 'reading'}">${basis()}</small>`));
    if (words[brand.source]) tale.push(card('A' + (tale.length + 1), w('source'), w(brand.source)));
    rows('sections').forEach(function (one) { tale.push(card('A' + (tale.length + 1), say(one.title), one.text ? say(one.text) : '', [['shows', named([].concat(one.shows || []))]])); });
    if (tale.length) add('story', w('about'), '', tale, undefined, true);
    if (files.length) {
      add('files', w('files'), w('filesT'), files.map(function (one, at) {
        return card('V' + (at + 1), html`<bdi dir="ltr">${one.id}</bdi>`, '', [['use', one.use ? say(one.use) : ''], ['on', words[one.on] ? w(one.on) : one.on || '']], html`<small>${code(base(one.file))}</small>${proposed(one)}`);
      }));
    }
    var room = [];
    if (clear.text || clear.unit) room.push(card('S1', w('clear'), clear.text ? say(clear.text) : w('clearT'), [['size', clear.unit ? say(clear.unit) : '']]));
    if (rows('sizes').length) room.push(card('S' + (room.length + 1), w('sizes'), w('sizesT'), [['size', html`${rows('sizes').map(function (one, at) { return html`${at ? ', ' : ''}<bdi>${one.px} px (${one.file})</bdi>`; })}`]]));
    if (room.length) add('sizes', w('together'), '', room, undefined, true);
    if (wrong.length) add('wrong', w('wrong'), w('wrongT'), rows('wrong').map(function (one, at) { return card('W' + (at + 1), say(one.text), '', [['shows', code(one.shows)]]); }));
    var good = places.filter(function (one) { return one.status === 'ready'; }).length;
    if (places.length) {
      add('ready', w('ready'), html`${w('readyT')} <b>${w('readyOf', good, places.length)}</b>`, places.map(function (one, at) {
        return card('P' + (at + 1), say(one.place), '', [['reason', one.reason ? say(one.reason) : ''], ['fix', one.fix ? say(one.fix) : '']], html`${state(one)}${one.file ? html`<small>${code(base(one.file))}</small>` : ''}`);
      }), good + '/' + places.length);
    }
    if (rows('missing').length) add('missing', w('missing'), w('missingT'), rows('missing').map(function (one, at) { return card('M' + (at + 1), code(one.name), '', [['size', one.size ? say(one.size) : ''], ['why', one.why ? say(one.why) : '']]); }));
    else if (files.length || places.length) blocks.push({ id: 'missing', title: w('missing'), n: 0, body: html`<p class="uix-none">${w('none')}</p>` });

    return window.UIXPAGE.page({ kind: 'brand', say: speak, blocks: blocks, none: w('nothing'),
      tools: html`${gallery}${gallery && blocks.length ? html`<header class="t-brand-written"><h2>${w('written')}</h2><p>${w('writtenT')}</p></header>` : ''}` });
  });
})();
