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
      matrix: 'Element by element', matrixT: 'Grouped by board. Press a status to see only its rows.', early: 'Screens without a board yet', nothing: 'No row has this status.',
      element: 'Element', screen: 'Screen', endpoint: 'Endpoint', field: 'Field', gap: 'Gap', note: 'Note',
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
      matrix: 'عنصرا بعد عنصر', matrixT: 'مرتبة حسب اللوحة. اضغط على حالة لترى صفوفها فقط.', early: 'شاشات بلا لوحة بعد', nothing: 'لا يوجد صف بهذه الحالة.',
      element: 'العنصر', screen: 'الشاشة', endpoint: 'نقطة الاتصال', field: 'الحقل', gap: 'النقص', note: 'ملاحظة',
      gaps: 'ما الناقص', gapsT: 'لكل نقص رقم لا يتغير أبدا، والمطورون يستخدمون الرقم نفسه.', noGaps: 'لا شيء ناقص.', why: 'السبب', needs: 'نقطة الاتصال', fields: 'الحقول',
      priority: 'الأولوية', high: 'عالية', medium: 'متوسطة', low: 'منخفضة', where: 'مطلوب في', issue: 'رابط المتابعة', noIssue: 'لم يُفتح', closed: 'مغلق',
      contract: 'عقد الخادم', contractT: 'مقترح ولم يُبنَ بعد. كل نقطة اتصال وكل حقل هنا مجرد اقتراح.', other: 'بلا شاشة',
      facts: 'من أين جاءت المعلومات', source: 'الخادم', s_code: 'قُرئ من شفرة البرنامج', s_openapi: 'قُرئ من وصف الواجهة البرمجية', s_none: 'غير موجود بعد',
      mode: 'التعامل مع النواقص', d_existing: 'التصميم يستخدم الموجود فقط', d_gaps: 'التصميم مثالي، وتُسلّم قائمة النواقص', d_issues: 'التصميم مثالي، وتُفتح طلبات المتابعة بعد الموافقة',
      endpoints: 'نقاط الاتصال الموجودة', lists: 'فيها بحث أو ترتيب أو صفحات', drafts: 'طلبات لم تُفتح بعد', opened: 'طلبات مفتوحة' }
  };
  var ORDER = ['missing', 'partial', 'changed', 'later', 'done', 'yes'], chosen = [];

  /* Hides the rows of the other statuses, and a board where no row is left. */
  function filter() {
    var page = document.querySelector('.t-backend-page'), left = 0, all = 0, box = page && page.querySelector('.uix-chips[data-key="backend"]');
    if (!page) return;
    page.querySelectorAll('.t-backend-group').forEach(function (group) {
      var shown = 0;
      group.querySelectorAll('.t-backend-row').forEach(function (row) {
        row.hidden = chosen.length > 0 && chosen.indexOf(row.dataset.word) === -1;
        all += 1;
        shown += row.hidden ? 0 : 1;
      });
      group.hidden = !shown;
      left += shown;
    });
    if (box) window.UIXPAGE.light(box, chosen, left, all);
    var none = page.querySelector('.t-backend-none');
    if (none) none.hidden = left > 0;
  }

  UIX.action('t-backend-pick', function (button) {
    chosen = window.UIXPAGE.next(button, chosen);
    filter();
  });

  UIX.template('backend', function (page, ctx) {
    var data = UIX.data, given = data.backend || {}, html = UIX.html, host = UIX.host || {}, boards = given.boards || {}, api = given.api || {}, issues = given.issues || {};
    var speak = window.UIXPAGE.speak(WORDS, ctx), w = speak.w, words = speak.words;
    var code = function (text) { return html`<span class="t-backend-code" dir="ltr">${text}</span>`; };
    var filled = function (text) { return text !== undefined && text !== null && text !== '' && text !== '-'; };
    var known = function (word) { return ORDER.indexOf(word) !== -1; };
    var state = function (word) { return html`<span class="t-backend-state" data-mark data-state="${word}">${known(word) ? w(word) : word}</span>`; };
    var fact = function (key, value) { return filled(value) ? html`<span class="t-backend-fact"><span class="t-backend-quiet">${w(key)}:</span> ${value}</span>` : ''; };
    var place = function (id) {
      var row = boards[id];
      return row ? html`<a href="${row.file}" target="_top">${ctx.name(row, speak.lang)}</a>` : code(id);
    };

    /* A screen has its name here too; a code only where nobody gave it one. A page that waits for its board is found by its name. */
    var screenOf = function (id, screen) { var one = ((boards[id] || {}).screens || {})[screen]; return one ? html`<bdi>${ctx.name(one, speak.lang)}</bdi>` : filled(screen) ? code(screen) : ''; };
    var near = function (side, screen) { return Object.keys(boards).filter(function (id) { return id.replace(/\/\d+-/, '/') === side + '/' + screen; })[0] || side + '/' + screen; };

    var rows = given.rows || [], early = given.screens || [], every = rows.concat(early), gaps = given.gaps || [], none = given.source === 'none';
    var count = function (word) { return every.filter(function (row) { return row.status === word; }).length; };
    var open = gaps.filter(function (gap) { return gap.status !== 'closed'; }), closed = gaps.filter(function (gap) { return gap.status === 'closed'; });

    var held = ORDER.filter(count), picks = function () {
      return window.UIXPAGE.row({ key: 'backend', act: 't-backend-pick', lang: speak.lang, name: w('filter'), total: every.length, chosen: chosen, rows: held.map(function (word) { return { id: word, label: w(word), n: count(word) }; }) });
    };
    var legend = function () {
      return html`<p class="t-backend-legend">${held.map(function (word) { return html`<span>${state(word)} ${w('m_' + word)}</span>`; })}</p>`;
    };
    /* Every group has the same columns at the same places, and a column with nothing in it on the whole board is left out (DT62). */
    var fieldOf = function (row) { return String(row.field || '').replace(/\bgap:\s*[a-z0-9-]+/, '').trim(); }, noteOf = function (row) { return filled(row.note) && !/^gap:/.test(row.note) ? row.note : ''; };
    var ROOM = { element: 15, status: 12, screen: 12, endpoint: 29, field: 20, gap: 7, note: 18 };
    var columns = Object.keys(ROOM).filter(function (key) { return key === 'element' || key === 'status' || every.some(function (row) { return filled(key === 'field' ? fieldOf(row) : key === 'note' ? noteOf(row) : row[key]); }); });
    var room = columns.reduce(function (sum, key) { return sum + ROOM[key]; }, 0);
    var line = function (row) {
      var field = fieldOf(row), cell = function (key, value) { return columns.indexOf(key) === -1 ? '' : html`<td data-l="${w(key)}">${value}</td>`; };
      var or = function (value) { return filled(value) ? code(value) : ''; };
      return html`<tr class="t-backend-row" data-word="${row.status}"><th scope="row"><bdi>${row.element}</bdi></th>${cell('status', state(row.status))}${cell('screen', screenOf(row.board, row.screen))}${cell('endpoint', or(row.endpoint))}${cell('field', or(field))}${
        cell('gap', row.gap ? html`<a href="#t-backend-gap-${row.gap}" dir="ltr">#${row.gap}</a>` : '')}${cell('note', noteOf(row) ? html`<bdi>${noteOf(row)}</bdi>` : '')}</tr>`;
    };
    var group = function (title, list) {
      return html`<div class="t-backend-group"><h3>${title}</h3><div class="uix-table"><table><colgroup>${columns.map(function (key) { return html`<col style="inline-size:${(ROOM[key] * 100 / room).toFixed(2)}%">`; })}</colgroup><thead><tr>${columns.map(function (key) { return html`<th scope="col">${w(key)}</th>`; })}</tr></thead><tbody>${list.map(line)}</tbody></table></div></div>`;
    };
    var matrix = function () {
      var names = [], sides = [];
      rows.forEach(function (row) { if (names.indexOf(row.board) === -1) names.push(row.board); });
      early.forEach(function (row) { if (sides.indexOf(row.interface) === -1) sides.push(row.interface); });
      return html`${legend()}${names.map(function (name) { return group(place(name), rows.filter(function (row) { return row.board === name; })); })}${
        sides.map(function (side) { return group(html`${w('early')}: ${code(side)}`, early.filter(function (row) { return row.interface === side; })); })}<p class="t-backend-none" hidden>${w('nothing')}</p>`;
    };
    var fields = function (gap) {
      return (gap.fields || []).length ? html`<ul class="t-backend-list">${gap.fields.map(function (one) { return html`<li>${code(one.name + ': ' + one.type)}</li>`; })}</ul>` : '';
    };
    /* A gap can stand under several screens of the contract, but its address belongs to one place. */
    var card = function (gap, short) {
      var where = (gap.boards || []).length ? gap.boards.map(place) : (gap.where || []).map(function (one) { return place(near(one.interface, one.screen)); });
      return html`<article class="uix-card t-backend-card"${short ? '' : html` id="t-backend-gap-${gap.n}"`}><h3><span class="t-backend-code" dir="ltr">#${gap.n}</span> <bdi>${gap.what}</bdi></h3>
        ${gap.status === 'closed' ? html`<p>${w('closed')}</p>` : ''}<p>${fact('needs', filled(gap.endpoint) ? code(gap.endpoint) : '')}</p>
        ${(gap.fields || []).length ? html`<div><p class="t-backend-quiet">${w('fields')}:</p>${fields(gap)}</div>` : ''}<p>${fact('why', filled(gap.why) ? html`<bdi>${gap.why}</bdi>` : '')}</p>
        ${short ? '' : html`<p>${fact('priority', words[gap.priority] || gap.priority)}</p>${where.length ? html`<p>${fact('where', where.map(function (one, at) { return html`${at ? ', ' : ''}${one}`; }))}</p>` : ''}
        <p>${fact('issue', /^https:\/\//.test(gap.issue || '') ? html`<a href="${gap.issue}" target="_blank" rel="noopener noreferrer">${code(gap.issue)}</a>` : w('noIssue'))}</p>`}</article>`;
    };
    var cards = function (list, short) { return html`<div class="uix-cards">${list.map(function (gap) { return card(gap, short); })}</div>`; };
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
      return html`<ul class="uix-box t-backend-list">${list.filter(function (row) { return row[1]; }).map(function (row) { return html`<li>${fact(row[0], row[1])}</li>`; })}</ul>`;
    };

    var blocks = [];
    if (every.length) blocks.push({ id: 'matrix', title: w('matrix'), note: w('matrixT'), row: picks(), body: matrix() });
    if (every.length || gaps.length) blocks.push({ id: 'gaps', title: w('gaps'), note: gaps.length ? w('gapsT') : '', body: gaps.length ? cards(open.concat(closed)) : html`<p>${w('noGaps')}</p>` });
    if (none && open.length) blocks.push({ id: 'contract', title: w('contract'), note: w('contractT'), body: contract() });
    if (given.source) blocks.push({ id: 'facts', title: w('facts'), note: '', body: facts() });
    setTimeout(filter, 0);
    return window.UIXPAGE.page({ kind: 'backend', say: speak, lead: every.length ? html`${w('lead')} <b>${w('sum', count('yes') + count('done'), every.length)}</b>` : w('lead'), none: w('empty'),
      blocks: blocks.map(function (one) { return { id: one.id, title: one.title, lead: one.note, n: { matrix: every.length, gaps: open.length }[one.id], row: one.row, body: one.body }; }) });
  });
})();
