/* UIX-Map backend: what the design needs from the server, element by element, and what is missing there.
   Everything comes from the files that backend.py compiles. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Backend', lead: 'What each part of the design needs from the backend, and whether the backend gives it today.', parts: 'Sections',
      empty: 'Nothing is compared with the backend yet. The list appears here after that work.', sum: '{n} of {m} are ready.', status: 'Status', filter: 'Show only', all: 'all',
      yes: 'ready', partial: 'partly there', missing: 'missing', later: 'later', changed: 'design changed', done: 'done now',
      m_yes: 'the backend gives it today', m_partial: 'the backend gives a part of it', m_missing: 'the backend does not give it', m_later: 'the owner put it off',
      m_changed: 'the backend gives the old design', m_done: 'it was missing and is there now',
      matrix: 'Element by element', matrixT: 'Grouped by board. Press a status above to see only those rows.', early: 'Screens without a board yet', nothing: 'No row has this status.',
      screen: 'Screen', endpoint: 'Endpoint', field: 'Field', gap: 'Gap', note: 'Note',
      gaps: 'What is missing', gapsT: 'Each gap has a number that never changes. The developers use the same number.', noGaps: 'Nothing is missing.', why: 'Why', needs: 'Endpoint', fields: 'Fields',
      priority: 'Priority', high: 'high', medium: 'medium', low: 'low', where: 'Needed on', issue: 'Issue', noIssue: 'not opened', closed: 'closed',
      contract: 'Contract for the backend', contractT: 'Proposed, not built. Every endpoint and field here is a proposal.', other: 'Without a screen',
      facts: 'Where this comes from', source: 'Backend', s_code: 'read from its code', s_openapi: 'read from its API description', s_none: 'does not exist yet',
      mode: 'How gaps are handled', d_existing: 'the design uses only what exists', d_gaps: 'the design is ideal, and the gaps are handed over', d_issues: 'the design is ideal, and issues are opened after a yes',
      endpoints: 'Endpoints found', lists: 'With search, sort or pages', drafts: 'Issues not opened yet', opened: 'Issues opened' },
    ar: { title: 'الخادم', lead: 'ما الذي يحتاجه كل جزء من التصميم من الخادم، وهل يعطيه الخادم اليوم.', parts: 'الأقسام',
      empty: 'لم تتم المقارنة مع الخادم بعد. تظهر القائمة هنا بعد ذلك العمل.', sum: 'الجاهز: {n} من {m}.', status: 'الحالة', filter: 'اعرض فقط', all: 'الكل',
      yes: 'موجود', partial: 'موجود جزئيا', missing: 'ناقص', later: 'لاحقا', changed: 'تغير التصميم', done: 'اكتمل',
      m_yes: 'يعطيه الخادم اليوم', m_partial: 'يعطي الخادم جزءا منه', m_missing: 'لا يعطيه الخادم', m_later: 'أجّله صاحب المشروع',
      m_changed: 'يعطي الخادم التصميم القديم', m_done: 'كان ناقصا وصار موجودا',
      matrix: 'عنصرا بعد عنصر', matrixT: 'مرتبة حسب اللوحة. اضغط على حالة في الأعلى لترى صفوفها فقط.', early: 'شاشات بلا لوحة بعد', nothing: 'لا يوجد صف بهذه الحالة.',
      screen: 'الشاشة', endpoint: 'نقطة الاتصال', field: 'الحقل', gap: 'النقص', note: 'ملاحظة',
      gaps: 'ما الناقص', gapsT: 'لكل نقص رقم لا يتغير أبدا، والمطورون يستخدمون الرقم نفسه.', noGaps: 'لا شيء ناقص.', why: 'السبب', needs: 'نقطة الاتصال', fields: 'الحقول',
      priority: 'الأولوية', high: 'عالية', medium: 'متوسطة', low: 'منخفضة', where: 'مطلوب في', issue: 'رابط المتابعة', noIssue: 'لم يُفتح', closed: 'مغلق',
      contract: 'عقد الخادم', contractT: 'مقترح ولم يُبنَ بعد. كل نقطة اتصال وكل حقل هنا مجرد اقتراح.', other: 'بلا شاشة',
      facts: 'من أين جاءت المعلومات', source: 'الخادم', s_code: 'قُرئ من شفرة البرنامج', s_openapi: 'قُرئ من وصف الواجهة البرمجية', s_none: 'غير موجود بعد',
      mode: 'التعامل مع النواقص', d_existing: 'التصميم يستخدم الموجود فقط', d_gaps: 'التصميم مثالي، وتُسلّم قائمة النواقص', d_issues: 'التصميم مثالي، وتُفتح طلبات المتابعة بعد الموافقة',
      endpoints: 'نقاط الاتصال الموجودة', lists: 'فيها بحث أو ترتيب أو صفحات', drafts: 'طلبات لم تُفتح بعد', opened: 'طلبات مفتوحة' }
  };
  var ORDER = ['missing', 'partial', 'changed', 'later', 'done', 'yes'], chosen = 'all';

  /* Hides the rows of the other statuses, and a board where no row is left. */
  function filter() {
    var page = document.querySelector('.t-backend-page'), left = 0;
    if (!page) return;
    page.querySelectorAll('.t-backend-pick').forEach(function (button) { button.setAttribute('aria-pressed', String(button.dataset.word === chosen)); });
    page.querySelectorAll('.t-backend-group').forEach(function (group) {
      var shown = 0;
      group.querySelectorAll('.t-backend-row').forEach(function (row) {
        row.hidden = chosen !== 'all' && row.dataset.word !== chosen;
        shown += row.hidden ? 0 : 1;
      });
      group.hidden = !shown;
      left += shown;
    });
    var none = page.querySelector('.t-backend-none');
    if (none) none.hidden = left > 0;
  }

  UIX.action('t-backend-pick', function (button) {
    chosen = button.dataset.word;
    filter();
  });

  UIX.template('backend', function (page, ctx) {
    var data = UIX.data, given = data.backend || {}, html = UIX.html, host = UIX.host || {}, boards = given.boards || {}, api = given.api || {}, issues = given.issues || {};
    var board = Object.assign({}, data.board, host.board), words = WORDS[ctx.lang] || WORDS.en;
    var lang = WORDS[ctx.lang] ? ctx.lang : 'en', dir = WORDS[ctx.lang] ? ctx.dir : 'ltr';
    var w = function (key, n, m) { return String(words[key]).replace('{n}', function () { return n; }).replace('{m}', function () { return m; }); };
    var code = function (text) { return html`<span class="t-backend-code" dir="ltr">${text}</span>`; };
    var filled = function (text) { return text !== undefined && text !== null && text !== '' && text !== '-'; };
    var known = function (word) { return ORDER.indexOf(word) !== -1; };
    var state = function (word) { return html`<span class="t-backend-state" data-state="${word}">${known(word) ? w(word) : word}</span>`; };
    var fact = function (key, value) { return filled(value) ? html`<span class="t-backend-fact"><span class="t-backend-quiet">${w(key)}:</span> ${value}</span>` : ''; };
    var place = function (id) {
      var row = boards[id];
      return row ? html`<a href="${row.file}" target="_top">${ctx.name(row)}</a>` : code(id);
    };

    var rows = given.rows || [], early = given.screens || [], every = rows.concat(early), gaps = given.gaps || [], none = given.source === 'none';
    var count = function (word) { return every.filter(function (row) { return row.status === word; }).length; };
    var open = gaps.filter(function (gap) { return gap.status !== 'closed'; }), closed = gaps.filter(function (gap) { return gap.status === 'closed'; });

    var picks = function () {
      var one = function (word, label, n) {
        return html`<li><button type="button" class="t-backend-pick" data-act="t-backend-pick" data-word="${word}" aria-pressed="${String(word === chosen)}">${label} <b>${n}</b></button>
          ${word === 'all' ? '' : html`<span class="t-backend-quiet">${w('m_' + word)}</span>`}</li>`;
      };
      return html`<ul class="t-backend-picks" aria-label="${w('filter')}">${one('all', w('all'), every.length)}${ORDER.filter(count).map(function (word) { return one(word, state(word), count(word)); })}</ul>`;
    };
    var line = function (row) {
      var field = String(row.field || '').replace(/\bgap:\s*[a-z0-9-]+/, '').trim();
      return html`<li class="t-backend-row" data-word="${row.status}"><p class="t-backend-what"><bdi>${row.element}</bdi></p><p>${state(row.status)}</p>
        <p class="t-backend-facts">${fact('screen', filled(row.screen) ? code(row.screen) : '')}${fact('endpoint', filled(row.endpoint) ? code(row.endpoint) : '')}${fact('field', filled(field) ? code(field) : '')}${
          fact('gap', row.gap ? html`<a href="#t-backend-gap-${row.gap}" dir="ltr">#${row.gap}</a>` : '')}${fact('note', filled(row.note) && !/^gap:/.test(row.note) ? html`<bdi>${row.note}</bdi>` : '')}</p></li>`;
    };
    var group = function (title, list) {
      return html`<section class="t-backend-group"><h3>${title}</h3><ul class="t-backend-rows">${list.map(line)}</ul></section>`;
    };
    var matrix = function () {
      var names = [], sides = [];
      rows.forEach(function (row) { if (names.indexOf(row.board) === -1) names.push(row.board); });
      early.forEach(function (row) { if (sides.indexOf(row.interface) === -1) sides.push(row.interface); });
      return html`${names.map(function (name) { return group(place(name), rows.filter(function (row) { return row.board === name; })); })}${
        sides.map(function (side) { return group(html`${w('early')}: ${code(side)}`, early.filter(function (row) { return row.interface === side; })); })}<p class="t-backend-none" hidden>${w('nothing')}</p>`;
    };
    var fields = function (gap) {
      return (gap.fields || []).length ? html`<ul class="t-backend-list">${gap.fields.map(function (one) { return html`<li>${code(one.name + ': ' + one.type)}</li>`; })}</ul>` : '';
    };
    /* A gap can stand under several screens of the contract, but its address belongs to one place. */
    var card = function (gap, short) {
      var where = (gap.boards || []).length ? gap.boards.map(place) : (gap.where || []).map(function (one) { return code(one.interface + '/' + one.screen); });
      return html`<article class="t-backend-card"${short ? '' : html` id="t-backend-gap-${gap.n}"`}><h3><span class="t-backend-code" dir="ltr">#${gap.n}</span> <bdi>${gap.what}</bdi></h3>
        ${gap.status === 'closed' ? html`<p>${w('closed')}</p>` : ''}<p>${fact('needs', filled(gap.endpoint) ? code(gap.endpoint) : '')}</p>
        ${(gap.fields || []).length ? html`<div><p class="t-backend-quiet">${w('fields')}:</p>${fields(gap)}</div>` : ''}<p>${fact('why', filled(gap.why) ? html`<bdi>${gap.why}</bdi>` : '')}</p>
        ${short ? '' : html`<p>${fact('priority', words[gap.priority] || gap.priority)}</p>${where.length ? html`<p>${fact('where', where.map(function (one, at) { return html`${at ? ', ' : ''}${one}`; }))}</p>` : ''}
        <p>${fact('issue', /^https:\/\//.test(gap.issue || '') ? html`<a href="${gap.issue}" target="_blank" rel="noopener noreferrer">${code(gap.issue)}</a>` : w('noIssue'))}</p>`}</article>`;
    };
    var cards = function (list, short) { return html`<div class="t-backend-grid">${list.map(function (gap) { return card(gap, short); })}</div>`; };
    var contract = function () {
      var places = [];
      open.forEach(function (gap) {
        ((gap.where || []).length ? gap.where : [null]).forEach(function (one) {
          var name = one ? one.interface + '/' + one.screen : '', known = places.filter(function (row) { return row.name === name; })[0];
          if (!known) places.push(known = { name: name, gaps: [] });
          if (known.gaps.indexOf(gap) === -1) known.gaps.push(gap);
        });
      });
      return html`${places.map(function (row) { return html`<h3>${row.name ? code(row.name) : w('other')}</h3>${cards(row.gaps, true)}`; })}`;
    };
    var facts = function () {
      var modes = { 'existing-only': 'd_existing', 'ideal-gaps': 'd_gaps', 'ideal-issues': 'd_issues' }, lists = Math.max(api.search || 0, api.sort || 0, api.page || 0);
      var list = [['source', words['s_' + given.source]], ['mode', modes[given.mode] ? w(modes[given.mode]) : ''], ['endpoints', none ? '' : String(api.endpoints || 0)], ['lists', none || !lists ? '' : String(lists)],
        ['drafts', issues.drafts ? String(issues.drafts) : ''], ['opened', (issues.opened || []).length ? String(issues.opened.length) : '']];
      return html`<ul class="t-backend-list">${list.filter(function (row) { return row[1]; }).map(function (row) { return html`<li>${fact(row[0], row[1])}</li>`; })}</ul>`;
    };

    var blocks = [];
    if (every.length) blocks.push({ id: 'matrix', title: w('matrix'), note: w('matrixT'), body: matrix() });
    if (every.length || gaps.length) blocks.push({ id: 'gaps', title: w('gaps'), note: gaps.length ? w('gapsT') : '', body: gaps.length ? cards(open.concat(closed)) : html`<p>${w('noGaps')}</p>` });
    if (none && open.length) blocks.push({ id: 'contract', title: w('contract'), note: w('contractT'), body: contract() });
    if (given.source) blocks.push({ id: 'facts', title: w('facts'), note: '', body: facts() });
    setTimeout(filter, 0);
    return html`<main class="t-backend-page" lang="${lang}" dir="${dir}">
      <header class="t-backend-top"><h1>${board.title ? ctx.name(board) : w('title')}</h1><p>${w('lead')}</p>
        ${every.length ? html`<p class="t-backend-sum">${w('sum', count('yes') + count('done'), every.length)}</p>${picks()}` : html`<p>${w('empty')}</p>`}
        ${blocks.length > 1 ? html`<nav aria-label="${w('parts')}"><ul class="t-backend-toc">${blocks.map(function (one) { return html`<li><a href="#t-backend-${one.id}">${one.title}</a></li>`; })}</ul></nav>` : ''}</header>
      ${blocks.map(function (one) {
        return html`<section class="t-backend-part" id="t-backend-${one.id}" aria-labelledby="t-backend-${one.id}-h"><h2 id="t-backend-${one.id}-h">${one.title}</h2>${one.note ? html`<p class="t-backend-quiet">${one.note}</p>` : ''}${one.body}</section>`;
      })}</main>`;
  });
})();
