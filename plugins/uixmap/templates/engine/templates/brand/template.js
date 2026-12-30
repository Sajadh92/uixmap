/* UIX-Map brand board: the story of the logo, its versions, and the places that are ready for it. Drawn from brand.json. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Logo', lead: 'What the logo means, which versions exist, how to use them, and where they are ready to be used.', parts: 'Sections',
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
    ar: { title: 'الشعار', lead: 'ما معنى الشعار، وما النسخ الموجودة، وكيف تُستخدم، وأين هي جاهزة للاستخدام.', parts: 'الأقسام',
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
    var brand = UIX.data.brand || {}, logos = brand.logos || {}, surfaces = brand.surfaces || {}, host = UIX.host || {};
    var board = Object.assign({}, UIX.data.board, host.board), html = UIX.html, words = WORDS[ctx.lang] || WORDS.en, drawn = 0;
    var lang = WORDS[ctx.lang] ? ctx.lang : 'en', dir = WORDS[ctx.lang] ? ctx.dir : 'ltr';
    var w = function (key, n, m) {
      return String(words[key]).replace('{n}', function () { return n; }).replace('{m}', function () { return m; });
    };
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
      return html`<div class="t-brand-surface" data-on="${name}" style="${surfaces[name] ? 'background:' + surfaces[name] : ''}">${inside || logo(id, nameOf(id))}</div>`;
    };
    /* Cards and not a table: five columns do not fit on a phone. */
    var cards = function (list) {
      return html`<ul class="t-brand-grid">${list.map(function (one) {
        return html`<li class="t-brand-card t-brand-box"><h3>${one.name}</h3>${one.mark || ''}${one.rows.filter(function (row) { return row[1]; }).map(function (row) {
          return html`<p><span class="t-brand-quiet">${w(row[0])}:</span> ${say(row[1])}</p>`;
        })}</li>`;
      })}</ul>`;
    };

    var basis = function () {
      if (story.basis === 'file') return w('file', story.ref || '');
      if (story.basis === 'user') return story.ref ? w('user', story.ref) : w('userOnly');
      return w('reading');
    };
    var blocks = [];
    var add = function (id, title, lead, body) { blocks.push({ id: id, title: title, lead: lead, body: body }); };

    if (story.text || brand.source) {
      add('story', w('story'), '', html`${story.text ? html`<p class="t-brand-story">${say(story.text)}</p><p class="t-brand-note" data-basis="${story.basis || 'reading'}">${basis()}</p>` : ''}
        ${words[brand.source] ? html`<p>${quiet(w('source') + ': ')}${w(brand.source)}</p>` : ''}`);
    }
    rows('sections').forEach(function (one) {
      var shows = [].concat(one.shows || []);
      add(one.id, say(one.title), '', html`${one.text ? html`<p>${say(one.text)}</p>` : ''}${shows.length ? html`<div class="t-brand-grid">${shows.map(function (id) { return surface(id); })}</div>` : ''}`);
    });
    if (files.length) {
      add('files', w('files'), w('filesT'), html`<div class="t-brand-grid">${files.map(function (one) {
        return html`<figure class="t-brand-card">${surface(one.id, one.on)}<figcaption>${code(String(one.file).split('/').pop())}
          <span>${say(one.use)}</span>${quiet(words[one.on] ? w(one.on) : one.on || '')}${one.proposed ? html`<b class="t-brand-tag">${w('proposed')}</b>` : ''}</figcaption></figure>`;
      })}</div>`);
    }
    if (rows('sizes').length) {
      add('sizes', w('sizes'), w('sizesT'), html`<div class="t-brand-sizes">${rows('sizes').map(function (one) {
        return html`<figure class="t-brand-size">${surface(one.file, '', html`<div class="t-brand-real" style="block-size:${Number(one.px) || 0}px">${logo(one.file, nameOf(one.file))}</div>`)}
          <figcaption>${code(one.px + ' px')} ${quiet(one.file)}</figcaption></figure>`;
      })}</div>`);
    }
    if (clear.text || clear.unit) {
      add('clear', w('clear'), w('clearT'), html`${files.length ? surface(files[0].id, files[0].on, html`<div class="t-brand-space">${logo(files[0].id, nameOf(files[0].id))}</div>`) : ''}
        ${clear.text ? html`<p>${say(clear.text)}</p>` : ''}${clear.unit ? html`<p>${quiet(w('unit', ''))}${say(clear.unit)}</p>` : ''}`);
    }
    if (rows('wrong').length) {
      add('wrong', w('wrong'), w('wrongT'), html`<div class="t-brand-grid">${rows('wrong').map(function (one) {
        return html`<figure class="t-brand-card">${surface(one.shows, '', html`<div class="t-brand-wrong" data-how="${one.how || ''}">${logo(one.shows, w('no') + ': ' + one.shows)}</div>`)}
          <figcaption><b class="t-brand-no">${w('no')}</b> <span>${say(one.text)}</span></figcaption></figure>`;
      })}</div>`);
    }
    var places = rows('ready'), good = places.filter(function (one) { return one.status === 'ready'; }).length;
    if (places.length) {
      add('ready', w('ready'), w('readyT'), html`<p><b>${w('readyOf', good, places.length)}</b></p>${cards(places.map(function (one) {
        var id = 'ready:' + one.file, known = words['s_' + one.status];
        return { name: say(one.place), rows: [['reason', one.reason], ['fix', one.fix]],
          mark: html`<p><span class="t-brand-state" data-state="${one.status}">${known || one.status}</span></p>${one.file && logos[id] ? html`<div class="t-brand-thumb">${logo(id, String(one.file).split('/').pop())}</div>` : ''}` };
      }))}`);
    }
    if (files.length || places.length || rows('missing').length) {
      add('missing', w('missing'), rows('missing').length ? w('missingT') : '', rows('missing').length
        ? cards(rows('missing').map(function (one) { return { name: code(one.name), rows: [['size', one.size], ['why', one.why]] }; }))
        : html`<p>${w('none')}</p>`);
    }

    return html`<main class="t-brand-page" lang="${lang}" dir="${dir}">
      <header class="t-brand-top"><h1>${board.title ? ctx.name(board) : w('title')}</h1><p>${w('lead')}</p>
        ${blocks.length ? html`<p class="t-brand-sum">${places.length ? w('readyOf', good, places.length) : w('noPlaces')}</p>
        <nav aria-label="${w('parts')}"><ul class="t-brand-toc">${blocks.map(function (one) { return html`<li><a href="#t-brand-${one.id}">${one.title}</a></li>`; })}</ul></nav>` : html`<p class="t-brand-sum">${w('nothing')}</p>`}</header>
      ${blocks.map(function (one) {
        return html`<section class="t-brand-part" id="t-brand-${one.id}" aria-labelledby="t-brand-${one.id}-h"><h2 id="t-brand-${one.id}-h">${one.title}</h2>${one.lead ? html`<p class="t-brand-quiet">${one.lead}</p>` : ''}${one.body}</section>`;
      })}</main>`;
  });
})();
