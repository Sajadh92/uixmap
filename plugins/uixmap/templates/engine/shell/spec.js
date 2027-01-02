/* UIX-Map text of a board: the summary, the written points, then what the build knows. Every part is a filter, and all of them
   are open. Runs in the host page. */
(function () {
  'use strict';

  var WORDS = {
    en: { waits: 'Waits for you', waitsLead: 'Each of these needs a word from you, or somebody has to fix it.', waitRule: 'A new rule, approved with this board.', waitAsk: 'A question about a rule.', waitException: 'An exception that is not approved.', waitGap: 'Missing in the backend.',
      spec: 'The full text', lead: 'Everything the AI reads to build this board.', parts: 'Choose the sections to open', sections: 'Sections', all: 'All', clear: 'Clear choice', count: '{n} of {m} shown', every: 'Everything is showing',
      points_one: '1 point', points_other: '{n} points', see: 'See it on the screen', figures: 'Figures', never: 'Never', everyone: 'For everyone', server: 'Server', empty: 'Sections with nothing in them on this board: {n}.',
      s_owner: 'Your words', s_project: 'From the project', s_rule: 'UIX-Map rule {n}', s_proposed: 'Proposed, waiting for you', s_agreed: 'Proposed, you approved', s_missing: 'Missing in the backend',
      contents: 'What is on this board', owner: 'Rules of the owner', ownerLead: 'This list wins over every other rule.', method: 'Design rules used',
      methodLead: 'Rules from the library that were applied to this board, and the ones left out with the reason.', components: 'Components used',
      componentsLead: 'Shared parts. A change in a component reaches every board that uses it.', sizes: 'Frame sizes',
      sizesLead: 'Each frame has the real size of its device and is scaled to fit your window.', motion: 'Motion',
      motionLead: 'Every movement, what starts it, and what a person sees who asked for less motion.', texts: 'Texts in every language',
      textsLead: 'The exact words, with a code for each text. The code never changes, so anyone can name a text by it.', exceptions: 'Exceptions', exceptionsLead: 'Where the design leaves a rule on purpose, and who decided it.',
      log: 'Change log', logLead: 'What changed in each version, and what the last build did.', summary: 'Summary for the owner', summaryLead: 'What this board is for, in a few lines.',
      contentsLead: 'Its screens, states, roles and languages, and the boards it builds on.',
      noExceptions: 'No exceptions.',
     
      behaviour: 'Behaviour', behaviourLead: 'What happens when a person does something, and what a still picture cannot show.', does: 'What happens', act: 'When',
      access: 'Accessibility', accessLead: 'How people use this board with a keyboard, a screen reader, large text or less motion.', how: 'How', subject: 'What',
      a11yParts: 'What each component promises', role: 'Role and name', keys: 'Keyboard', focus: 'Focus', announces: 'What is read out', native: 'Native name', noNative: 'no name yet',
      id: 'Id', rule: 'Rule', why: 'Why', source: 'Source', status: 'Status', tryIt: 'Try', reason: 'Reason', name: 'Name', states: 'States',
      variants: 'Variants', what: 'What moves', trigger: 'Starts when', duration: 'Time', easing: 'Curve', reduced: 'With less motion', key: 'Key',
      version: 'Version', date: 'Date', change: 'Change', device: 'Device', size: 'Size', touch: 'Smallest control', advice: 'Advised instead', words: 'Words of the user', onRecord: 'Approved by the owner',
      applied: 'applied', skipped: 'left out', na: 'does not apply here', ask: 'open question', approved: 'approved', proposed: 'waits for approval', inherited: 'comes from a base board', kept: 'kept by UIX-Map',
      design: 'design decision', screens: 'Screens', what_: 'Values', langs: 'Languages', themes: 'Themes', devices: 'Devices', roles: 'Roles', data: 'Data sets',
      covered: 'Rules that match this board: {m}. Applied: {t}, of them decided on this board: {n}, from a base board: {b}, kept by UIX-Map itself: {e}. Left out with a reason: {s}. Do not apply here: {a}. Not decided yet: {k}.', report: 'Last build', api: 'Backend check', apiLead: 'What the server must give each element, and whether it does today.',
      screen: 'Screen', element: 'Element', endpoint: 'Endpoint', field: 'Field', needsBoards: 'Boards this one builds on', notApplicable: 'States that do not apply', file: 'Source folder', rulesOf: 'Rules',
      be_yes: 'ready', be_partial: 'partly there', be_missing: 'missing', be_later: 'later', be_changed: 'design changed', be_done: 'done now',
      gaps: 'What the backend lacks', gapsLead: 'Each gap has a number that never changes. The developers use the same number.', noGaps: 'Nothing is missing for this board.',
      gap: 'Gap', asks: 'What it needs', priority: 'Priority', issue: 'Issue', noIssue: 'none', closed: 'closed',
      high: 'high', medium: 'medium', low: 'low' },
    ar: { waits: 'ينتظرك', waitsLead: 'كل نقطة هنا تحتاج كلمة منك، أو يجب أن يصلحها أحد.', waitRule: 'قاعدة جديدة، تُعتمد مع هذه اللوحة.', waitAsk: 'سؤال عن قاعدة.', waitException: 'استثناء لم يُعتمد.', waitGap: 'ناقص في الخادم.',
      spec: 'الشرح الكامل', lead: 'كل ما يقرؤه الذكاء الاصطناعي ليبني هذه اللوحة.', parts: 'اختر الأقسام التي تُفتح', sections: 'الأقسام', all: 'الكل', clear: 'امسح الاختيار', count: 'المعروض {n} من {m}', every: 'كل الأقسام معروضة',
      points_one: 'نقطة واحدة', points_two: 'نقطتان', points_few: '{n} نقاط', points_other: '{n} نقطة', see: 'شاهدها على الشاشة', figures: 'الأرقام', never: 'لا يحدث', everyone: 'للجميع', server: 'الخادم', empty: 'أقسام ليس فيها شيء في هذه اللوحة: {n}.',
      s_owner: 'كلامك', s_project: 'من المشروع', s_rule: 'قاعدة UIX-Map رقم {n}', s_proposed: 'اقتراح ينتظر موافقتك', s_agreed: 'اقتراح وافقت عليه', s_missing: 'ناقص في الخادم',
      contents: 'ما الموجود في هذه اللوحة', owner: 'قواعد صاحب المشروع', ownerLead: 'هذه القائمة تغلب كل قاعدة أخرى.', method: 'قواعد التصميم المستخدمة',
      methodLead: 'قواعد المكتبة التي طُبقت على هذه اللوحة، والقواعد المتروكة مع السبب.', components: 'المكونات المستخدمة',
      componentsLead: 'أجزاء مشتركة. أي تغيير في مكون يصل إلى كل لوحة تستخدمه.', sizes: 'قياسات الإطارات',
      sizesLead: 'كل إطار بالحجم الحقيقي لجهازه، ومصغر حسب عرض نافذتك.', motion: 'الحركة',
      motionLead: 'كل حركة، وما الذي يبدأها، وماذا يرى من طلب تقليل الحركة.', texts: 'النصوص بكل اللغات',
      textsLead: 'الكلام كما هو، ولكل نص رمز لا يتغير، فيمكن لأي شخص أن يشير إلى النص برمزه.', exceptions: 'الاستثناءات', exceptionsLead: 'أين يترك التصميم قاعدة عن قصد، ومن قرر ذلك.',
      log: 'سجل التغيير', logLead: 'ما الذي تغير في كل نسخة، وماذا فعل آخر بناء.', summary: 'ملخص لصاحب المشروع', summaryLead: 'غاية هذه اللوحة في بضعة أسطر.',
      contentsLead: 'الشاشات والحالات والأدوار واللغات، واللوحات التي تعتمد عليها.',
      noExceptions: 'لا توجد استثناءات.',
     
      behaviour: 'السلوك', behaviourLead: 'ماذا يحدث عندما يفعل الشخص شيئا، وما لا تظهره الصورة الثابتة.', does: 'ماذا يحدث', act: 'عندما',
      access: 'إمكانية الوصول', accessLead: 'كيف يُستخدم هذا التصميم بلوحة المفاتيح أو قارئ الشاشة أو النص الكبير أو الحركة المخففة.', how: 'كيف', subject: 'الموضوع',
      a11yParts: 'ما الذي يضمنه كل مكون', role: 'الدور والاسم', keys: 'لوحة المفاتيح', focus: 'التركيز', announces: 'ما يُقرأ بصوت', native: 'الاسم في المنصة', noNative: 'لا يوجد اسم بعد',
      id: 'الرقم', rule: 'القاعدة', why: 'السبب', source: 'المصدر', status: 'الحالة', tryIt: 'جرّب', reason: 'السبب', name: 'الاسم', states: 'الحالات',
      variants: 'الأشكال', what: 'ما الذي يتحرك', trigger: 'متى يبدأ', duration: 'المدة', easing: 'المنحنى', reduced: 'مع تقليل الحركة', key: 'المفتاح',
      version: 'النسخة', date: 'التاريخ', change: 'التغيير', device: 'الجهاز', size: 'القياس', touch: 'أصغر عنصر تحكم', advice: 'النصيحة البديلة', words: 'كلام المستخدم', onRecord: 'وافق عليها المالك',
      applied: 'مطبقة', skipped: 'متروكة', na: 'لا تنطبق هنا', ask: 'سؤال مفتوح', approved: 'معتمدة', proposed: 'تنتظر الاعتماد', inherited: 'من لوحة أساسية', kept: 'تلتزم بها UIX-Map',
      design: 'قرار تصميم', screens: 'الشاشات', what_: 'القيم', langs: 'اللغات', themes: 'المظاهر', devices: 'الأجهزة', roles: 'الأدوار', data: 'مجموعات البيانات',
      covered: 'القواعد المطابقة لهذه اللوحة: {m}. المطبقة: {t}، منها بقرار هذه اللوحة: {n}، ومن لوحة أساسية: {b}، وتلتزم بها UIX-Map نفسها: {e}. المتروكة بسبب: {s}. لا تنطبق هنا: {a}. لم تُحسم بعد: {k}.', report: 'آخر بناء', api: 'فحص الخادم', apiLead: 'ما الذي يجب أن يعطيه الخادم لكل عنصر، وهل يعطيه اليوم.',
      screen: 'الشاشة', element: 'العنصر', endpoint: 'نقطة الاتصال', field: 'الحقل', needsBoards: 'اللوحات التي تعتمد عليها', notApplicable: 'حالات لا تنطبق', file: 'مجلد المصدر', rulesOf: 'القواعد',
      be_yes: 'موجود', be_partial: 'موجود جزئيا', be_missing: 'ناقص', be_later: 'لاحقا', be_changed: 'تغير التصميم', be_done: 'اكتمل',
      gaps: 'ما ينقص الخادم', gapsLead: 'لكل نقص رقم لا يتغير أبدا، والمطورون يستخدمون الرقم نفسه.', noGaps: 'لا شيء ناقص لهذه اللوحة.',
      gap: 'النقص', asks: 'ما المطلوب', priority: 'الأولوية', issue: 'رابط المتابعة', noIssue: 'لا يوجد', closed: 'مغلق',
      high: 'عالية', medium: 'متوسطة', low: 'منخفضة' }
  };
  var data = null, words = WORDS.en, say = function (key) { return key; };     /* say: the words of the bar file, given by the host */
  function w(key) { return words[key] || WORDS.en[key] || key; }

  /* the time of a yes: kept in UTC, read in the time of this device */
  function when(said) {
    var at = said.at && new Date(said.at);
    if (!at || isNaN(at)) return said.date;
    var two = function (n) { return ('0' + n).slice(-2); };
    return at.getFullYear() + '-' + two(at.getMonth() + 1) + '-' + two(at.getDate()) + ' ' + two(at.getHours()) + ':' + two(at.getMinutes());
  }

  var look = window.UIXLOOK, el = look.el, read = window.UIXREAD;
  function plain(value) {
    if (value === null || value === undefined) return '';
    if (Array.isArray(value)) return value.map(plain).filter(Boolean).join(words === WORDS.ar ? '، ' : ', ');
    if (typeof value === 'object') return plain(value.label || value.title || value.name || value.text || value.id || '');
    return String(value);
  }
  /* A name or a promise of a component: one text, or one for each language. */
  function mine(value, lang) { return value && typeof value === 'object' ? value[lang] || value.en || value[Object.keys(value)[0]] || '' : value || ''; }
  function partName(one, lang) { var name = mine(one.titles, lang); return name ? [name, ' ', code(one.name)] : [code(one.name)]; }
  function partWords(one, ids, lang) { return (ids || []).map(function (id) { return mine((one.words || {})[id], lang) || id; }); }
  function auto(text) { return el('span', { dir: 'auto', text: plain(text) }); }
  function code(text) { text = plain(text); return text ? el('span', { class: 'uix-code', dir: 'ltr', text: text }) : ''; }
  function tag(text, kind) { return el('span', { class: 'uix-tag', 'data-t': kind, text: text }); }
  /* `code` and **strong** inside a written line; every other sign stays as it is. */
  function inline(text) {
    return String(text).split(/(`[^`]+`|\*\*[^*]+\*\*)/).filter(Boolean).map(function (one) {
      return /^`.+`$/.test(one) ? el('code', { dir: 'ltr', text: one.slice(1, -1) }) : /^\*\*.+\*\*$/.test(one) ? el('strong', { text: one.slice(2, -2) }) : one;
    });
  }
  function bullets(items) { return el('ul', {}, items.map(function (item) { return el('li', {}, [auto(item)]); })); }
  /* On a phone every row becomes a block, and each cell says the name of its column. */
  function table(label, heads, rows) {
    var head = el('tr', {}, heads.map(function (text) { return el('th', { scope: 'col', text: text }); }));
    var body = el('tbody', {}, rows.map(function (cells) {
      return el('tr', {}, cells.map(function (cell, at) {
        return el(at ? 'td' : 'th', at ? { 'data-l': heads[at] } : { scope: 'row' }, cell && cell.nodeType ? [cell] : look.nil(cell) ? [look.nil(cell)] : plain(cell) ? [auto(cell)] : []);
      }));
    }));
    return el('div', { class: 'uix-table' }, [el('table', { 'aria-label': label }, [el('thead', {}, [head]), body])]);
  }
  /* One point: its code, its name, the text, then the short facts, and the way to see it on the screen.
     facts: [[kind, label, text or node]]. go: what the button does, with the card as its argument. */
  function card(one) {
    var facts = (one.facts || []).filter(function (row) { return row[2] && (row[2].nodeType || plain(row[2])); }), button = null, box;
    if (one.go) {
      button = el('button', { type: 'button', class: 'uix-go' }, [look.icon('eye'), w('see')]);
      button.addEventListener('click', function () { one.go(box, button); });
    }
    box = el('article', { class: 'uix-card' }, [el('header', {}, [one.code ? el('i', { text: one.code }) : null, el('h3', { dir: 'auto', text: plain(one.title) })]),
      (one.body || []).length ? el('div', { class: 'uix-body' }, one.body.map(function (part) { return part.nodeType ? part : el('p', { dir: 'auto' }, inline(part)); })) : null,
      facts.length ? el('dl', {}, facts.map(function (row) { return el('div', { 'data-k': row[0] }, [el('dt', { text: row[1] }), el('dd', { dir: 'auto' }, row[2].nodeType ? [row[2]] : inline(plain(row[2])))]); })) : null,
      one.foot || button ? el('footer', {}, [el('small', {}, one.foot ? [one.foot] : []), button]) : null]);
    if (one.go && one.go.point) one.go.point.box = box;
    return box;
  }
  function cards(list) { return el('div', { class: 'uix-cards' }, list); }
  var points = [];       /* every point that names a place on the screen, for the big view */
  function see(show, name, part) {
    if (!show || !(data.screens || []).length) return null;
    var point = { part: part || '', code: name.code, title: name.title, show: show, box: null, back: null, go: function (n, lost) { window.UIXHOST.see({ code: n, title: name.title, show: show, lost: lost }); } };
    if (String(show.part).charAt(0) !== '@') points.push(point);      /* a text of the table is marked too, and it is not a point */
    var go = function (box, button) {
      point.box = box;
      point.button = button;
      window.UIXHOST.see({ code: name.code, title: name.title, show: show, back: point.back });
    };
    point.back = function (missing, home) {
        /* The board may be drawn again since, in another language. A row of the table is found by its code. */
        if (point.box && !point.box.isConnected) point.box = Array.prototype.filter.call(document.querySelectorAll('#spec tbody tr'), function (row) { var code = row.querySelector('.uix-stack > .uix-num'); return code && code.textContent === name.code; })[0] || null;
        var box = point.box, button = point.button && point.button.isConnected ? point.button : box && box.querySelector('footer button,.uix-go');
        if (!box) return;
        if (home) { reach(box); read.came(box, home === 'now'); } else if (missing) read.came(box, 'stay');
        if (!button) return;
        button.focus({ preventScroll: true });
        if (missing) { button.after(el('small', { class: 'uix-gone', role: 'alert', text: missing })); setTimeout(function () { var old = box.querySelector('.uix-gone'); if (old) old.remove(); }, 4000); }
    };
    go.point = point;
    return go;
  }
  function sourceOf(text) {
    var rule = /^rule\s+(.+)$/i.exec(text || ''), key = String(text || '').toLowerCase();
    if (rule) return w('s_rule').replace('{n}', rule[1]);
    if (key === 'proposed') return w((data.board || {}).effective === 'approved' ? 's_agreed' : 's_proposed');
    return key ? words['s_' + key] || WORDS.en['s_' + key] || text : '';
  }
  /* The sections somebody wrote for this board, in the language of the reader when there is one. */
  function written() {
    var all = data.text || {}, lang = data.project.barLang;
    return all[lang] || all.en || all[Object.keys(all)[0]] || null;
  }
  function pointsOf(part) {
    var out = [], run = [];
    var flush = function () { if (run.length) out.push(cards(run)); run = []; };
    part.items.forEach(function (one) {
      if (one.table) { flush(); out.push(table(part.title, one.table[0], one.table.slice(1).map(function (row) { return row.map(function (cell) { return el('span', { dir: 'auto' }, inline(cell)); }); }))); return; }
      run.push(card({ code: one.code, title: one.title, body: one.text, foot: sourceOf(one.source), go: see(one.show, one, part.title),
        facts: (one.facts || []).map(function (row) { return [row[0], row[0] === 'try' ? w('tryIt') : w(row[0]), row[1]]; }) }));
    });
    flush();
    return out;
  }
  /* Only a real web address becomes a link. */
  function link(text, url) {
    if (!/^https:\/\//.test(url || '')) return auto(text);
    return el('a', { href: url, target: '_blank', rel: 'noopener noreferrer', dir: 'auto', text: text });
  }
  function source(value) {
    if (!value) return '';
    return typeof value === 'object' ? code([value.type, value.ref].filter(Boolean).join(': ')) : code(value);
  }

  function contents(data) {
    var given = (data.spec || {}).contents || {}, screens = given.screens || data.screens || [], out = [], rows = [], extra = [];
    var line = function (key, list) { if (list && list.length) rows.push([key, list.map(plain).join(words === WORDS.ar ? '، ' : ', ')]); };
    line(w('langs'), data.langs);
    line(w('themes'), data.themes);
    if (screens.length) line(w('devices'), data.devices);
    (data.axes || []).forEach(function (axis) { line(axis.id === 'role' ? w('roles') : axis.id === 'data' ? w('data') : axis.label, axis.values); });
    var held = ((data.spec || {}).fonts || []).filter(function (font) { return !font.embedded; }).map(function (font) { return font.family; });
    if (screens.length) out.push(table(w('screens'), [w('screen'), w('states')], screens.map(function (screen) { return [plain(screen), plain(screen.states || [])]; })));
    if (rows.length) out.push(table(w('contents'), [w('subject'), w('what_')], rows));
    screens.forEach(function (screen) {
      Object.keys(screen.notApplicable || {}).forEach(function (state) { extra.push([plain(screen), code(state), screen.notApplicable[state]]); });
    });
    if (extra.length) out.push(el('h3', { text: w('notApplicable') }), table(w('notApplicable'), [w('screen'), w('status'), w('reason')], extra));
    if (held.length) out.push(el('p', { class: 'uix-quiet', text: say('font.withheld', { n: held.filter(function (name, at) { return held.indexOf(name) === at; }).join(', ') }) }));
    if ((given.needs || []).length) {
      out.push(el('p', {}, [w('needsBoards') + ': '].concat(given.needs.map(function (one, at) { return el('span', {}, [at ? ', ' : '', el('a', { href: one.file, dir: 'auto', text: one.title || one.id })]); }))));
    }
    return out;
  }
  /* The gap an element means: named in its row as gap:<key or number>, or the only one with the same endpoint. */
  function gapOf(one, gaps) {
    var named = /\bgap:\s*([a-z0-9-]+)/.exec([one.field, one.endpoint].join(' '));
    var found = gaps.filter(function (gap) { return named ? gap.key === named[1] || String(gap.n) === named[1] : one.backend !== 'yes' && gap.endpoint !== '-' && gap.endpoint === one.endpoint; });
    return found.length === 1 ? found[0] : null;
  }
  function api(data) {
    var rows = ((data.spec || {}).contents || {}).elements || [], known = (data.spec || {}).gaps || [];
    if (!rows.length) return [];
    return [table(w('api'), [w('element'), w('screen'), w('endpoint'), w('field'), w('status'), w('gap')], rows.map(function (one) {
      var gap = gapOf(one, known), field = plain(one.field).replace(/\bgap:\s*[a-z0-9-]+/, '').trim();
      return [one.element, code(one.screen), code(one.endpoint), code(field), tag(WORDS.en['be_' + one.backend] ? w('be_' + one.backend) : plain(one.backend), { yes: 'yes', done: 'yes', missing: 'no', partial: 'part' }[one.backend]),
        gap ? el('a', { href: '#uix-gap-' + gap.n, dir: 'ltr', text: '#' + gap.n }) : ''];
    }))];
  }
  function gaps(data) {
    var rows = (data.spec || {}).gaps;
    if (!rows) return [];
    if (!rows.length) return [el('p', { class: 'uix-none', text: w('noGaps') })];
    return [table(w('gaps'), ['#', w('gap'), w('asks'), w('priority'), w('issue')], rows.map(function (one) {
      var asks = [one.endpoint].concat((one.fields || []).map(function (field) { return field.name + ': ' + field.type; })).filter(function (text) { return text && text !== '-'; });
      return [el('span', { id: 'uix-gap-' + one.n, class: 'uix-code', dir: 'ltr', text: '#' + one.n }),
        el('span', {}, [el('span', { class: 'uix-line' }, [auto(one.what), one.status === 'closed' ? ' ' : null, one.status === 'closed' ? tag(w('closed')) : null]), el('span', { class: 'uix-line' }, [auto(one.why)])]),
        el('span', {}, asks.map(function (text) { return el('span', { class: 'uix-line' }, [code(text)]); })),
        w(one.priority), one.issue ? link(one.issue, one.issue) : w('noIssue')];
    }))];
  }
  function ownerRules(data, rules) {
    var rows = (rules && rules.owner_rules || []).slice(), known = rows.map(function (rule) { return rule.id; });
    (data.rules || []).forEach(function (rule) { if (known.indexOf(rule.id) === -1) rows.push(rule); });
    if (!rows.length) return [];
    return [cards(rows.map(function (rule) {
      var name = { code: rule.id, title: rule.name || rule.text }, demo = (data.rules || []).some(function (one) { return one.id === rule.id && one.demo; });
      return card({ code: rule.id, title: name.title, body: rule.name ? [plain(rule.text)] : [], facts: [['why', w('why'), rule.why], ['try', w('tryIt'), rule.try]],
        foot: el('span', {}, [origin(rule.source), rule.status ? ' · ' + w(rule.status) : '']), go: see(rule.show, name, w('method')) || (demo ? function () { window.UIXHOST.set('rule', rule.id); document.getElementById('stage').scrollIntoView({ block: 'start' }); } : null) });
    }))];
  }
  /* The rules that came up on this board first. */
  function fresh(given) {
    var inline = given.rules || [], known = inline.map(function (rule) { return rule.id; });
    return inline.concat((((given.spec || {}).rules || {}).owner_rules || []).filter(function (rule) { return rule.new && known.indexOf(rule.id) === -1; }));
  }
  /* What nobody has answered yet. Every row names the thing, says why it waits, and leads to it: [code, title, kind, reason, part]. */
  function waits(given) {
    var spec = given.spec || {}, rules = spec.rules || {}, rows = [], asked = {};
    fresh(given).filter(function (rule) { return rule.status === 'proposed'; }).forEach(function (rule) { asked[rule.id] = 1; rows.push([rule.id, rule.name || rule.text, 'waitRule', rule.why, 'owner']); });
    (rules.owner_rules || []).forEach(function (rule) { if (!asked[rule.id] && (rule.decision || {}).status === 'ask') rows.push([rule.id, rule.name || rule.text, 'waitAsk', rule.decision.reason, 'owner']); });
    (rules.method_rules || []).forEach(function (rule) { if (rule.status === 'ask') rows.push([rule.id, inBarLang(given, rule), 'waitAsk', rule.reason, 'method']); });
    (rules.exceptions || []).forEach(function (one) { if (one.id && one.kind !== 'pull-in' && !one.approved) rows.push([one.id, one.reason, 'waitException', one.advice, 'exceptions']); });
    (spec.gaps || []).forEach(function (gap) { if (gap.status !== 'closed') rows.push(['#' + gap.n, gap.what, 'waitGap', gap.why, 'gaps']); });
    return rows;
  }
  function waiting(given) {
    var rows = waits(given);
    if (!rows.length) return [];
    return [cards(rows.map(function (row) {
      var to = el('a', { href: '#uix-part-' + row[4], text: w(row[4]) });
      to.addEventListener('click', function (event) { event.preventDefault(); reach(to.hash.slice(1), true); });
      return card({ code: row[0], title: row[1], body: row[3] ? [plain(row[3])] : [], foot: el('span', {}, [w(row[2]) + ' ', to]) });
    }))];
  }
  function origin(value) {
    if (!value) return '';
    var type = String(typeof value === 'object' ? value.type || '' : value).toLowerCase(), known = { user: 's_owner', owner: 's_owner', project: 's_project', code: 's_project', library: 's_rule' }[type];
    if (!known) return source(value);
    return w(known).replace('{n}', plain(value.ref)).trim();
  }
  /* The library has every rule in English and Arabic: Arabic only for a bar in Arabic. */
  function inBarLang(data, rule) {
    return (data.project.barLang === 'ar' ? rule.ar || rule.en : rule.en || rule.ar) || rule.text || '';
  }
  function methodRules(data, rules) {
    if (!rules) return [];
    var out = [], sum = rules.coverage, rows = rules.method_rules || [];
    if (sum) {
      out.push(el('p', { class: 'uix-quiet', text: w('covered').replace('{t}', (sum.applied || 0) + (sum.inherited || 0) + (sum.kept || 0)).replace('{n}', sum.applied || 0).replace('{m}', sum.matched).replace('{k}', sum.undecided)
        .replace('{b}', sum.inherited || 0).replace('{e}', sum.kept || 0).replace('{s}', sum.skipped || 0).replace('{a}', sum.na || 0) }));
    }
    if (!rows.length) return sum && sum.matched ? out : [];
    out.push(table(w('method'), [w('id'), w('rule'), w('status'), w('reason'), w('source')], rows.map(function (rule) {
      var from = el('span');
      (rule.official || []).forEach(function (one, at) { from.append(at ? (words === WORDS.ar ? '\u060c ' : ', ') : '', link(plain(one.name) + (one.title ? ': ' + one.title : ''), one.url)); });
      if (!(rule.official || []).length && !rule.inherited) from.append(w('design'));
      return [code(rule.id), el('span', { text: inBarLang(data, rule) }), tag(rule.as === 'kept' ? w('kept') : rule.inherited ? w('inherited') : w(rule.status), rule.inherited || rule.status === 'applied' ? 'yes' : rule.status === 'ask' ? 'part' : undefined), rule.reason, from];
    })));
    return out;
  }
  function components(data) {
    var rows = (data.spec || {}).components || [], lang = data.project.barLang;
    if (!rows.length) return [];
    return [table(w('components'), [w('name'), w('variants'), w('states'), w('native'), w('rulesOf'), w('file')], rows.map(function (one) {
      var fresh = one.starter && one.starter.unchanged;
      return [el('span', {}, partName(one, lang).concat([fresh ? ' ' : null, fresh ? tag(say('starter.unchanged')) : null])), partWords(one, one.variants, lang), partWords(one, one.states, lang),
        natives(one.native || []), code(one.rules), code(one.path)];
    }))];
  }
  /* A name is only a proposal until somebody opened the official page. The table says so. */
  function natives(rows) {
    return el('span', {}, rows.map(function (one) {
      var checked = one.checked && one.checked.date;
      return el('span', { class: 'uix-line' }, one.name ? [code(one.platform + ': ' + one.name), ' ', checked ? link(one.checked.date, one.checked.url) : tag(say('native.unchecked'))]
        : [code(one.platform + ':'), ' ' + w('noNative')]);
    }));
  }
  function behaviour(data) {
    var rows = (data.spec || {}).behaviour || [];
    if (!rows.length) return [];
    return [cards(rows.map(function (one, at) {
      return card({ code: 'B' + (at + 1), title: one.what, body: [plain(one.does)] });
    }))];
  }
  function access(data) {
    var rows = (data.spec || {}).access || [], out = [], lang = data.project.barLang;
    var parts = ((data.spec || {}).components || []).filter(function (one) { return one.a11y; });
    if (rows.length) out.push(cards(rows.map(function (one, at) { return card({ code: 'A' + (at + 1), title: one.what, body: [plain(one.how)] }); })));
    if (parts.length) {
      out.push(el('h3', { text: w('a11yParts') }), cards(parts.map(function (one) {
        var a = one.a11y, keys = (a.keys || []).length ? el('span', {}, a.keys.map(function (row) { return el('span', { class: 'uix-line' }, [code(row.key), ' ', auto(mine(row.does, lang))]); })) : '';
        return card({ title: mine(one.titles, lang) || one.name, facts: [['role', w('role'), [mine(a.role, lang), mine(a.name, lang)]], ['keys', w('keys'), keys], ['focus', w('focus'), mine(a.focus, lang)], ['announces', w('announces'), mine(a.announces, lang)], ['touch', w('touch'), mine(a.touch, lang)], ['reduced', w('reduced'), mine(a.reduced, lang)]], foot: a.source ? code(a.source) : '' });
      })));
    }
    return out;
  }
  function sizes(data) {
    return [table(w('sizes'), [w('device'), w('size'), w('touch')], data.devices.map(function (device) {
      return [device.label, code(device.w + ' × ' + device.h), code(device.touchMin + ' px')];
    }))];
  }
  function motion(data) {
    var rows = (data.spec || {}).motion || [];
    if (!rows.length) return [];
    return [table(w('motion'), [w('what'), w('trigger'), w('duration'), w('easing'), w('reduced')], rows.map(function (one) {
      return [one.what, one.trigger, code(one.duration), code(one.easing), one.reduced];
    }))];
  }
  function texts(data) {
    return window.UIXTEXTS.body(data, { table: table, code: code, see: see });
  }
  function exceptions(data, rules) {
    var rows = rules && rules.exceptions || [];
    if (!rows.length) return rules ? [el('p', { class: 'uix-none', text: w('noExceptions') })] : [];
    return [table(w('exceptions'), [w('id'), w('rule'), w('reason'), w('advice'), w('words'), w('date')], rows.map(function (one) {
      var said = one.approved || {};
      return [code(one.id || one.kind), code(plain(one.rules) || [one.check, one.target].filter(Boolean).join(' ')), one.reason, one.advice, said.words || w('onRecord'), code(when(said))];
    }))];
  }
  function log(data) {
    var spec = data.spec || {}, rows = spec.log || [], out = [], built = (spec.report || {}).boards || [];
    out.push(rows.length ? table(w('log'), [w('version'), w('date'), w('change')], rows.map(function (one) {
      return [code('v' + one.version), code(one.date), one.text];
    })) : '');
    if (built.length) {
      out.push(el('h3', { text: w('report') }), el('ul', {}, built.map(function (one) {
        return el('li', {}, [code(one.id + ': ' + one.action + ((one.why || []).length ? ' (' + one.why.join(', ') + ')' : ''))]);
      })));
    }
    return out.filter(Boolean);
  }

  function count(n) {
    var lang = data.project.barLang, form = new Intl.PluralRules(WORDS[lang] ? lang : 'en').select(n);
    return (words['points_' + form] || words.points_other || WORDS.en.points_other).replace('{n}', n);
  }
  /* First what people need most: the summary and the written points. What the build adds by itself comes after them. */
  var PARTS = [['waits', 'waitsLead', waiting], ['owner', 'ownerLead', ownerRules], ['behaviour', 'behaviourLead', behaviour], ['contents', 'contentsLead', contents], ['motion', 'motionLead', motion], ['access', 'accessLead', access],
    ['texts', 'textsLead', texts], ['sizes', 'sizesLead', sizes], ['components', 'componentsLead', components], ['api', 'apiLead', api], ['gaps', 'gapsLead', gaps],
    ['method', 'methodLead', methodRules], ['exceptions', 'exceptionsLead', exceptions], ['log', 'logLead', log]];

  /* A board without screens leaves out the parts that speak about screens, unless something is written there. */
  function fits(key) {
    if ((data.screens || []).length || ['sizes', 'behaviour', 'motion', 'access', 'api', 'gaps'].indexOf(key) === -1) return true;
    return ['behaviour', 'motion', 'access'].indexOf(key) !== -1 && ((data.spec || {})[key] || []).length > 0;
  }
  function section(id, title, lead, body, n) { return read.leaf({ node: 'uix-part-' + id, title: title, lead: lead, small: n ? count(n) : '', body: body }); }
  var chosen = null, list = null;
  function show(given, bar) {
    points = [];
    data = given;
    if (bar) say = bar;
    words = WORDS[data.project.barLang] || WORDS.en;
    var rules = (data.spec || {}).rules || null, box = document.getElementById('spec'), own = written(), rows = [], empty = [];
    var add = function (id, title, lead, body, n) { rows.push({ id: id, label: title, n: n || undefined, node: section(id, title, lead, body, n) }); };
    if ((data.summary || []).length) add('summary', w('summary'), w('summaryLead'), [cards([el('article', { class: 'uix-card' }, [el('div', { class: 'uix-body' }, [bullets(data.summary)])])])]);
    if (own) own.sections.forEach(function (part) { add('text-' + part.id, part.title, part.line, pointsOf(part), part.items.filter(function (one) { return !one.table; }).length); });
    PARTS.filter(function (part) { return fits(part[0]); }).forEach(function (part) {
      var body = part[2](data, rules);
      if (body.length) add(part[0], w(part[0]), w(part[1]), body); else if (part[0] !== 'waits') empty.push(w(part[0]));      /* that nothing waits is said at the head */
    });
    /* Every section starts closed, so the whole text is first a list of its names. What is the point of the board itself, or stands alone, is open. */
    if (!chosen) chosen = { on: [], open: rows.length === 1 || data.board.kind === 'texts' ? [(rows.filter(function (row) { return row.id === 'texts'; })[0] || rows[0] || {}).id] : [] };
    ['on', 'open'].forEach(function (key) { chosen[key] = chosen[key].filter(function (id) { return rows.some(function (row) { return row.id === id; }); }); });
    var title = el('div', { class: 'uix-title' }, [el('h2', { id: 'uix-spec-h', text: w('spec') })]);
    list = read.sections(rows, { key: 'text', short: w('sections'), all: w('all'), clear: w('clear'), name: w('parts'), count: function (n, m) { return n === m ? w('every') : w('count').replace('{n}', n).replace('{m}', m); } }, chosen, title, function (on) {
      /* Points are counted as on the buttons. A part without a number turns the count into one of parts. */
      var left = 0, every = 0, points = rows.every(function (row) { return row.n !== undefined; }), worth = function (row) { return points ? Number(row.n) : 1; };
      rows.forEach(function (row) { every += worth(row); if (!on.length || on.indexOf(row.id) !== -1) left += worth(row); });
      return [left, every];
    });
    box.setAttribute('aria-labelledby', 'uix-spec-h');
    box.dataset.stack = '';
    box.replaceChildren(title, el('p', { class: 'uix-title-p', text: w('lead') }), rows.length > 1 ? list.bar : '');
    rows.forEach(function (row) { box.append(row.node); });
    if (empty.length) box.append(el('p', { class: 'uix-quiet', id: 'uix-empty', text: w('empty').replace('{n}', new Intl.ListFormat(WORDS[data.project.barLang] ? data.project.barLang : 'en').format(empty)) }));
  }
  function intro(given) { data = given; var own = written(); return own ? own.intro : ''; }

  /* Opens the section that holds this place, and goes there when asked. to: an element or its id. */
  function reach(to, move) {
    var node = typeof to === 'string' ? document.getElementById(to) : to;
    if (!node || !list) return null;
    list.open(node);
    if (move) { if (node.matches('.uix-sec')) read.go(node); else read.came(node.closest('tr,.uix-card') || node); }
    return node;
  }
  /* A link to a place inside the text opens its section first. */
  document.addEventListener('click', function (event) {
    var link = event.target.closest && event.target.closest('a[href^="#"]'), to = link && document.getElementById(decodeURIComponent(link.hash.slice(1)));
    if (!to || !to.closest('.uix-leaf') || event.defaultPrevented) return;
    event.preventDefault();
    reach(to, true);
  });

  window.UIXSPEC = { show: show, intro: intro, reach: reach, fresh: fresh, waits: waits, points: function () { return points; } };
})();
