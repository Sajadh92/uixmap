/* UIX-Map texts board: how each group of texts stands, the room for them, what is never translated, numbers and file forms.
   The texts themselves are in the table under the frame: shell/texts.js. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Texts', lead: 'Every text of the product in every language. A change here reaches every screen that uses the text.', parts: 'Groups', texts: 'Texts: {n}', languages: 'Languages: {n}',
      none: 'The project has no texts yet.', other: 'Other texts', empty: 'No text starts with this yet:', partsT: 'How far each group is. Every text with its code and its languages is in the table under this frame.', holes: 'Not written yet: {n}', long: 'Too long: {n}', fine: 'Every text is written and fits.',
      voice: 'How the texts speak', voiceT: 'One way of speaking for each language. Every text is written from this card and checked against it.', formality: 'Tone', address: 'The reader', laws: 'Law', use: 'We say', avoid: 'We do not say', examples: 'Examples',
      limits: 'Room for the texts', limitsT: 'Where the place is small, and why. A longer text is shown in red in the table.', why: 'Reason: {n}', room: 'Limit: {n} characters',
      never: 'Never translated', neverT: 'These stay the same in every language, on purpose.', noNever: 'Nobody has said yet what must never be translated.', differs: 'It is not the same in every language.',
      numbers: 'Numbers and dates', numbersT: 'A number, a price, a date and a phone number inside a sentence of each language. They must keep their own order, also from right to left.', sample: 'Order {a} from {b}: {c}. Call {d}.',
      files: 'Files for developers', filesT: 'The texts can be given in these forms. Ask in the chat for the one you need.', web: 'Web, one flat list', nested: 'Web, in groups', flutter: 'Flutter', android: 'Android', apple: 'iPhone and iPad' },
    ar: { title: 'النصوص', lead: 'كل نصوص المنتج بكل اللغات. أي تغيير هنا يصل إلى كل شاشة تستخدم النص.', parts: 'المجموعات', texts: 'عدد النصوص: {n}', languages: 'عدد اللغات: {n}',
      none: 'لا توجد نصوص في المشروع بعد.', other: 'نصوص أخرى', empty: 'لا يوجد نص يبدأ بهذا بعد:', partsT: 'أين وصلت كل مجموعة. كل نص برمزه ولغاته في الجدول تحت هذا الإطار.', holes: 'لم يُكتب بعد: {n}', long: 'أطول من مكانه: {n}', fine: 'كل النصوص مكتوبة ومناسبة لمكانها.',
      voice: 'كيف تتكلم النصوص', voiceT: 'طريقة كلام واحدة لكل لغة. كل نص يُكتب من هذه البطاقة ويُراجع عليها.', formality: 'النبرة', address: 'مخاطبة القارئ', laws: 'القانون', use: 'نقول', avoid: 'لا نقول', examples: 'أمثلة',
      limits: 'المكان المتاح للنصوص', limitsT: 'أين يكون المكان ضيقا ولماذا. النص الأطول يظهر بالأحمر في الجدول.', why: 'السبب: {n}', room: 'الحد: {n} حرفا',
      never: 'لا يُترجم أبدا', neverT: 'هذه تبقى كما هي في كل اللغات عن قصد.', noNever: 'لم يقل أحد بعد ما الذي لا يُترجم.', differs: 'ليس نفسه في كل اللغات.',
      numbers: 'الأرقام والتواريخ', numbersT: 'رقم وسعر وتاريخ ورقم هاتف داخل جملة بكل لغة. يجب أن يبقى ترتيبها كما هو، حتى من اليمين إلى اليسار.', sample: 'الطلب {a} بتاريخ {b}: {c}. اتصل على {d}.',
      files: 'ملفات للمطورين', filesT: 'يمكن إعطاء النصوص بهذه الأشكال. اطلب في المحادثة الشكل الذي تحتاجه.', web: 'ويب، قائمة واحدة', nested: 'ويب، بمجموعات', flutter: 'فلاتر', android: 'أندرويد', apple: 'آيفون وآيباد' }
  };
  /* One sentence per language that is known. The parts in braces are the same everywhere. */
  var SAMPLES = { en: WORDS.en.sample, ar: WORDS.ar.sample, ckb: 'داواکاری {a} لە {b}: {c}. پەیوەندی بکە بە {d}.' };
  var FORMATS = [['json-flat', 'web'], ['json-nested', 'nested'], ['arb', 'flutter'], ['android-xml', 'android'], ['ios-strings', 'apple']];

  UIX.template('texts', function (page, ctx) {
    var data = UIX.data, given = data.texts || {}, strings = data.strings || {}, langs = data.langs || [], html = UIX.html;
    var speak = window.UIXPAGE.speak(WORDS, ctx), w = speak.w;
    var boxed = function (body) { return html`<div class="uix-card">${body}</div>`; };
    var limits = given.limits || {}, never = given.never || [], groups = given.groups || [];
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

    /* The table under the frame holds every text with its code, its languages and its notes. A group says how it stands. */
    var count = function (keys, test) { return keys.reduce(function (all, key) { return all + langs.filter(function (one) { return test(key, valueOf(key, one.id)); }).length; }, 0); };
    var group = function (block) {
      var missing = count(block.keys, function (key, text) { return !text; }), over = count(block.keys, function (key, text) { var limit = limitOf(key); return limit && limit.chars && length(text) > limit.chars; });
      return html`<article class="uix-card t-texts-card"><h3>${block.title}</h3><p>${block.keys.length ? html`${block.start ? html`${code(block.start)} ` : ''}${w('texts', block.keys.length)}` : html`${w('empty')} ${code(block.start || '')}`}</p>
        ${missing ? html`<p class="t-texts-bad">${w('holes', missing)}</p>` : ''}${over ? html`<p class="t-texts-bad">${w('long', over)}</p>` : ''}
        ${block.keys.length && !missing && !over ? html`<p class="t-texts-quiet">${w('fine')}</p>` : ''}</article>`;
    };
    var room = function () {
      return html`<ul class="t-texts-never">${Object.keys(limits).sort().map(function (name) { return html`<li>${code(name)} ${limits[name].chars ? w('room', limits[name].chars) + '. ' : ''}${limits[name].why ? html`${w('why', '')}${say(limits[name].why)}` : ''}</li>`; })}</ul>`;
    };

    var taken = {}, parts = [], blocks = [];
    groups.forEach(function (group) {
      var keys = every.filter(function (key) { return !taken[key] && group.prefix && key.indexOf(group.prefix) === 0; });
      keys.forEach(function (key) { taken[key] = true; });
      parts.push({ title: say(group.title || group.prefix), keys: keys, start: group.prefix });
    });
    var rest = every.filter(function (key) { return !taken[key]; });
    if (rest.length) parts.push({ title: w(groups.length ? 'other' : 'title'), keys: rest });
    if (parts.length) blocks.push({ id: 'groups', title: w('parts'), note: w('partsT'), n: parts.length, body: html`<div class="uix-cards">${parts.map(group)}</div>` });
    if (Object.keys(limits).length) blocks.push({ id: 'limits', title: w('limits'), note: w('limitsT'), n: Object.keys(limits).length, body: boxed(room()) });

    /* How each language speaks: the card that the writer follows and the reviewer checks against. */
    var voice = given.voice || {}, list = function (rows, draw) { return (rows || []).length ? html`<ul class="t-texts-never">${rows.map(function (one) { return html`<li>${draw(one)}</li>`; })}</ul>` : ''; };
    var spoken = langs.filter(function (one) { return voice[one.id]; }).map(function (one) {
      var card = voice[one.id], own = function (text) { return html`<b lang="${one.id}" dir="${one.dir}">${text}</b>`; };
      var fact = function (name, body) { return body ? html`<div><dt>${w(name)}</dt><dd>${body}</dd></div>` : ''; };
      return html`<article class="uix-card t-texts-card"><h3><bdi>${one.label}</bdi></h3><p><b><bdi>${card.dialect}</bdi></b>${card.why ? html` <bdi>${card.why}</bdi>` : ''}</p>
        ${card.human ? html`<p class="t-texts-bad"><bdi>${card.human}</bdi></p>` : ''}
        <dl>${fact('formality', card.formality)}${fact('address', card.address)}
        ${fact('laws', list(card.laws, function (row) { return html`<bdi>${row.for}</bdi>: <bdi>${row.how}</bdi>`; }))}
        ${fact('use', list(card.use, function (row) { return html`${own(row.word)}${row.for ? html` <bdi>${row.for}</bdi>` : ''}`; }))}
        ${fact('avoid', list(card.avoid, function (row) { return html`<s lang="${one.id}" dir="${one.dir}">${row.word}</s>${row.use ? html` ${own(row.use)}` : ''}${row.why ? html` <bdi>${row.why}</bdi>` : ''}`; }))}
        ${fact('examples', list(card.examples, function (row) { return html`<s lang="${one.id}" dir="${one.dir}">${row.wrong}</s><br>${own(row.right)}${row.why ? html`<br><bdi>${row.why}</bdi>` : ''}`; }))}</dl></article>`;
    });
    if (spoken.length) blocks.unshift({ id: 'voice', title: w('voice'), note: w('voiceT'), n: spoken.length, body: html`<div class="uix-cards">${spoken}</div>` });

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
    blocks.push({ id: 'never', title: w('never'), note: never.length ? w('neverT') : '', body: boxed(neverList()) });
    blocks.push({ id: 'numbers', title: w('numbers'), note: w('numbersT'), short: true, body: boxed(numbers()) });
    blocks.push({ id: 'files', title: w('files'), note: w('filesT'), short: true, body: boxed(html`<ul class="t-texts-lines">${FORMATS.map(function (one) { return html`<li class="t-texts-line">${code(one[0])}<span>${w(one[1])}</span></li>`; })}</ul>`) });

    return window.UIXPAGE.page({ kind: 'texts', say: speak, lead: html`${w('lead')} <b>${every.length ? html`${w('texts', every.length)}, ${w('languages', langs.length)}` : w('none')}</b>`, blocks: blocks.map(function (one) {
      return { id: one.id, title: one.title, lead: one.note, n: one.n, short: one.short, body: one.body };
    }) });
  });
})();
