/* UIX-Map texts board: every text in every language, with its variables, its length and the parts that use it. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Texts', lead: 'Every text of the product in every language. A change here reaches every screen that uses the text.', parts: 'Groups', texts: 'Texts: {n}', languages: 'Languages: {n}',
      none: 'The project has no texts yet.', other: 'Other texts', empty: 'No text starts with {n}.', variables: 'Filled in while the product runs: {n}', users: 'Used by: {n}', unused: 'Nothing uses this text yet.',
      ratio: 'The longest is {n} times the shortest.', chars: '{n} characters', limit: 'Longer than the limit of {n} characters', why: 'Reason: {n}', room: 'Limit: {n} characters', missing: 'No text in this language yet.',
      never: 'Never translated', neverT: 'These stay the same in every language, on purpose.', noNever: 'Nobody has said yet what must never be translated.', differs: 'It is not the same in every language.',
      numbers: 'Numbers and dates', numbersT: 'A number, a price, a date and a phone number inside a sentence of each language. They must keep their own order, also from right to left.', sample: 'Order {a} from {b}: {c}. Call {d}.',
      files: 'Files for developers', filesT: 'The texts can be given in these forms. Ask in the chat for the one you need.', web: 'Web, one flat list', nested: 'Web, in groups', flutter: 'Flutter', android: 'Android', apple: 'iPhone and iPad' },
    ar: { title: 'النصوص', lead: 'كل نصوص المنتج بكل اللغات. أي تغيير هنا يصل إلى كل شاشة تستخدم النص.', parts: 'المجموعات', texts: 'عدد النصوص: {n}', languages: 'عدد اللغات: {n}',
      none: 'لا توجد نصوص في المشروع بعد.', other: 'نصوص أخرى', empty: 'لا يوجد نص يبدأ بـ {n}.', variables: 'يُملأ أثناء عمل المنتج: {n}', users: 'يستخدمه: {n}', unused: 'لا شيء يستخدم هذا النص بعد.',
      ratio: 'الأطول يساوي {n} مرة من الأقصر.', chars: 'عدد الحروف: {n}', limit: 'أطول من الحد، والحد {n} حرفا', why: 'السبب: {n}', room: 'الحد: {n} حرفا', missing: 'لا يوجد نص بهذه اللغة بعد.',
      never: 'لا يُترجم أبدا', neverT: 'هذه تبقى كما هي في كل اللغات عن قصد.', noNever: 'لم يقل أحد بعد ما الذي لا يُترجم.', differs: 'ليس نفسه في كل اللغات.',
      numbers: 'الأرقام والتواريخ', numbersT: 'رقم وسعر وتاريخ ورقم هاتف داخل جملة بكل لغة. يجب أن يبقى ترتيبها كما هو، حتى من اليمين إلى اليسار.', sample: 'الطلب {a} بتاريخ {b}: {c}. اتصل على {d}.',
      files: 'ملفات للمطورين', filesT: 'يمكن إعطاء النصوص بهذه الأشكال. اطلب في المحادثة الشكل الذي تحتاجه.', web: 'ويب، قائمة واحدة', nested: 'ويب، بمجموعات', flutter: 'فلاتر', android: 'أندرويد', apple: 'آيفون وآيباد' }
  };
  /* One sentence per language that is known. The parts in braces are the same everywhere. */
  var SAMPLES = { en: WORDS.en.sample, ar: WORDS.ar.sample, ckb: 'داواکاری {a} لە {b}: {c}. پەیوەندی بکە بە {d}.' };
  var FORMATS = [['json-flat', 'web'], ['json-nested', 'nested'], ['arb', 'flutter'], ['android-xml', 'android'], ['ios-strings', 'apple']];

  UIX.template('texts', function (page, ctx) {
    var data = UIX.data, given = data.texts || {}, strings = data.strings || {}, langs = data.langs || [], html = UIX.html, host = UIX.host || {};
    var board = Object.assign({}, data.board, host.board), words = WORDS[ctx.lang] || WORDS.en;
    var lang = WORDS[ctx.lang] ? ctx.lang : 'en', dir = WORDS[ctx.lang] ? ctx.dir : 'ltr';
    var w = function (key, n) { return String(words[key]).replace('{n}', function () { return n; }); };
    var users = given.users || {}, limits = given.limits || {}, never = given.never || [], groups = given.groups || [];
    var length = function (text) { return Array.from(text).length; };
    var code = function (text) { return html`<span class="t-texts-code" dir="ltr">${text}</span>`; };
    var say = function (value) {
      var text = String(value === undefined || value === null ? '' : value);
      return text.charAt(0) === '@' ? html`<span lang="${ctx.lang}" dir="${ctx.dir}">${ctx.t(text.slice(1))}</span>` : html`<bdi>${text}</bdi>`;
    };

    var every = [];
    langs.forEach(function (one) { Object.keys(strings[one.id] || {}).forEach(function (key) { if (every.indexOf(key) === -1) every.push(key); }); });
    every.sort();
    var valueOf = function (key, id) { var text = (strings[id] || {})[key]; return typeof text === 'string' && text.trim() ? text : ''; };
    /* A limit is for a key or for all keys below it: whole parts between dots. The closest one counts. */
    var limitOf = function (key) {
      var name = Object.keys(limits).filter(function (start) { return (key + '.').indexOf(start.replace(/\.$/, '') + '.') === 0; }).sort(function (a, b) { return b.length - a.length; })[0];
      return name === undefined ? null : limits[name];
    };

    var card = function (key) {
      var limit = limitOf(key), sizes = [], variables = [];
      var lines = langs.map(function (one) {
        var text = valueOf(key, one.id), size = length(text), over = Boolean(limit && limit.chars && size > limit.chars);
        if (text) sizes.push(size);
        (text.match(/\{\w+\}/g) || []).forEach(function (name) { if (variables.indexOf(name) === -1) variables.push(name); });
        return html`<li class="t-texts-line"><span class="t-texts-lang"><bdi>${one.label}</bdi></span>
          ${text ? html`<span class="t-texts-text" lang="${one.id}" dir="${one.dir}">${text}</span>` : html`<span class="t-texts-bad">${w('missing')}</span>`}
          ${over ? html`<span class="t-texts-bad">${w('chars', size)}. ${w('limit', limit.chars)}.</span>` : ''}</li>`;
      });
      var ratio = sizes.length > 1 ? Math.max.apply(null, sizes) / Math.min.apply(null, sizes) : 1;
      return html`<article class="t-texts-card"><h3 dir="ltr">${key}</h3><ul class="t-texts-lines">${lines}</ul>
        <p class="t-texts-quiet">${(users[key] || []).length ? w('users', '') : w('unused')}${(users[key] || []).map(function (name, at) { return html`${at ? ', ' : ''}${code(name)}`; })}</p>
        ${variables.length ? html`<p class="t-texts-quiet">${w('variables', '')}${variables.map(function (name, at) { return html`${at ? ', ' : ''}${code(name)}`; })}</p>` : ''}
        ${ratio >= 1.05 ? html`<p class="t-texts-quiet">${w('ratio', ratio.toFixed(1))}</p>` : ''}
        ${limit ? html`<p class="t-texts-quiet">${limit.chars ? w('room', limit.chars) + '. ' : ''}${limit.why ? html`${w('why', '')}${say(limit.why)}` : ''}</p>` : ''}</article>`;
    };

    var taken = {}, blocks = [];
    groups.forEach(function (group, at) {
      var keys = every.filter(function (key) { return !taken[key] && group.prefix && key.indexOf(group.prefix) === 0; });
      keys.forEach(function (key) { taken[key] = true; });
      blocks.push({ id: 'group-' + (group.id || at), title: say(group.title || group.prefix), note: '', keys: keys, start: group.prefix });
    });
    var rest = every.filter(function (key) { return !taken[key]; });
    if (rest.length) blocks.push({ id: 'other', title: w(groups.length ? 'other' : 'title'), keys: rest });

    var neverList = function () {
      if (!never.length) return html`<p>${w('noNever')}</p>`;
      return html`<ul class="t-texts-never">${never.map(function (key) {
        var values = langs.map(function (one) { return valueOf(key, one.id); }).filter(function (text, at, all) { return text && all.indexOf(text) === at; });
        return html`<li>${every.indexOf(key) === -1 ? html`<bdi>${key}</bdi>` : html`${code(key)} <b><bdi>${values.join(' / ')}</bdi></b>${values.length > 1 ? html` <span class="t-texts-bad">${w('differs')}</span>` : ''}`}</li>`;
      })}</ul>`;
    };
    var numbers = function () {
      var parts = { a: '1,024', b: '2026-01-31', c: '1,250,000', d: '+000 000 0000' };
      return html`<ul class="t-texts-lines">${langs.map(function (one) {
        var pieces = String(SAMPLES[one.id] || SAMPLES.en).split(/(\{\w\})/);
        return html`<li class="t-texts-line"><span class="t-texts-lang"><bdi>${one.label}</bdi></span><span class="t-texts-text" lang="${SAMPLES[one.id] ? one.id : 'en'}" dir="${one.dir}">${pieces.map(function (piece) {
          return piece.charAt(0) === '{' ? ctx.n(parts[piece.charAt(1)]) : piece;
        })}</span></li>`;
      })}</ul>`;
    };
    blocks.push({ id: 'never', title: w('never'), note: never.length ? w('neverT') : '', body: neverList() });
    blocks.push({ id: 'numbers', title: w('numbers'), note: w('numbersT'), body: numbers() });
    blocks.push({ id: 'files', title: w('files'), note: w('filesT'), body: html`<ul class="t-texts-never">${FORMATS.map(function (one) { return html`<li>${code(one[0])} ${w(one[1])}</li>`; })}</ul>` });

    return html`<main class="t-texts-page" lang="${lang}" dir="${dir}">
      <header class="t-texts-top"><h1>${board.title ? ctx.name(board) : w('title')}</h1><p>${w('lead')}</p>
        <p class="t-texts-sum">${every.length ? html`${w('texts', every.length)} · ${w('languages', langs.length)}` : w('none')}</p>
        <nav aria-label="${w('parts')}"><ul class="t-texts-toc">${blocks.map(function (one) { return html`<li><a href="#t-texts-${one.id}">${one.title}${one.keys ? html` <span class="t-texts-quiet">${one.keys.length}</span>` : ''}</a></li>`; })}</ul></nav></header>
      ${blocks.map(function (one) {
        return html`<section class="t-texts-part" id="t-texts-${one.id}" aria-labelledby="t-texts-${one.id}-h"><h2 id="t-texts-${one.id}-h">${one.title}</h2>${one.note ? html`<p class="t-texts-quiet">${one.note}</p>` : ''}
          ${one.body || (one.keys.length ? html`<div class="t-texts-grid">${one.keys.map(card)}</div>` : html`<p>${w('empty', '')}${code(one.start || '')}</p>`)}</section>`;
      })}</main>`;
  });
})();
