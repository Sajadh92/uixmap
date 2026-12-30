/* UIX-Map index: the map of all boards, what each status means, and what the last build changed. */
(function () {
  'use strict';

  var STATUSES = ['todo', 'wip', 'proposed', 'approved', 'stale', 'retired'];
  var WORDS = {
    en: { title: 'Design boards', lead: 'This page is the map of the whole design. Every card opens one board. Start here, follow the numbers, and come back to see what still needs you.',
      demo: 'Demo', demoNote: 'This is a demo project. Nothing here can be approved.', now: 'Where the work stands', boards: 'Boards: {n}',
      how: 'How to review a board', step1: 'Open a board and use the dark bar to switch language, theme, device, screen and state.',
      step2: 'Press "Check all" in the bar, then "Copy result", and paste the text in the chat.',
      step3: 'Read the specification under the frames. It says why each thing looks the way it does.',
      step4: 'Write in the chat what should change, or one sentence that approves the board and names it.',
      legend: 'What each status means', shared: 'Shared by every interface', sharedLead: 'The base of the design. A change here reaches every other board, so approve these first.',
      own: 'Boards of this interface, in the order to read them.', step: 'Step', version: 'Version {n}', needs: 'Needs: {n}', needsNone: 'Needs no other board',
      dirty: 'Changed, not built yet', report: 'What the last build did', reportLead: 'Boards that were built again and why, and every token that has a new value.',
      noReport: 'There is no earlier build to compare with.', tokens: 'New token values', wait: 'Boards that need review after a change', none: 'No boards yet.',
      to: 'is now', fresh: 'New tokens: {n}', gone: 'Removed tokens: {n}', all: 'all frames', errors: 'Errors: {n}',
      todo: 'To do', wip: 'In work', proposed: 'Proposed', approved: 'Approved', stale: 'Needs review', retired: 'Retired',
      todoT: 'Planned. Nothing is drawn yet.', wipT: 'A draft. It can change at any time.', proposedT: 'Ready. It waits for your answer.',
      approvedT: 'You approved exactly this version.', staleT: 'Something changed after your approval. Look at it again.', retiredT: 'Not used any more. The number is never given to another board.',
      own_: 'it changed after approval', shared_: 'a shared part changed', tokens_: 'tokens changed', engine_: 'the engine changed', base_: 'a board it needs changed', rule_: 'a rule changed',
      'new': 'new', rebuilt: 'built again', unchanged: 'no change', removed: 'removed' },
    ar: { title: 'لوحات التصميم', lead: 'هذه الصفحة خريطة التصميم كله. كل بطاقة تفتح لوحة واحدة. ابدأ من هنا، واتبع الأرقام، وارجع لترى ما الذي ينتظرك.',
      demo: 'تجريبي', demoNote: 'هذا مشروع تجريبي، ولا يمكن اعتماد شيء فيه.', now: 'أين وصل العمل', boards: 'عدد اللوحات: {n}',
      how: 'كيف تراجع لوحة', step1: 'افتح اللوحة واستخدم الشريط الغامق لتبديل اللغة والمظهر والجهاز والشاشة والحالة.',
      step2: 'اضغط "افحص الكل" في الشريط، ثم "انسخ النتيجة"، والصق النص في المحادثة.',
      step3: 'اقرأ المواصفات تحت الإطارات. فيها سبب كل شيء تراه.',
      step4: 'اكتب في المحادثة ما الذي يتغير، أو جملة واحدة تعتمد اللوحة وتذكر اسمها.',
      legend: 'معنى كل حالة', shared: 'مشترك بين كل الواجهات', sharedLead: 'أساس التصميم. أي تغيير هنا يصل إلى كل اللوحات، لذلك اعتمد هذه أولا.',
      own: 'لوحات هذه الواجهة، بترتيب القراءة.', step: 'الخطوة', version: 'النسخة {n}', needs: 'تعتمد على: {n}', needsNone: 'لا تعتمد على لوحة أخرى',
      dirty: 'تغيرت ولم تُبن بعد', report: 'ماذا فعل آخر بناء', reportLead: 'اللوحات التي بُنيت من جديد والسبب، وكل رمز تصميم تغيرت قيمته.',
      noReport: 'لا يوجد بناء سابق للمقارنة.', tokens: 'قيم رموز التصميم الجديدة', wait: 'لوحات تحتاج مراجعة بعد تغيير', none: 'لا توجد لوحات بعد.',
      to: 'أصبح', fresh: 'رموز تصميم جديدة: {n}', gone: 'رموز تصميم محذوفة: {n}', all: 'كل الإطارات', errors: 'الأخطاء: {n}',
      todo: 'لم تبدأ', wip: 'قيد العمل', proposed: 'مقترحة', approved: 'معتمدة', stale: 'تحتاج مراجعة', retired: 'لم تعد مستخدمة',
      todoT: 'مخطط لها، ولم يُرسم شيء بعد.', wipT: 'مسودة، ويمكن أن تتغير في أي وقت.', proposedT: 'جاهزة وتنتظر جوابك.',
      approvedT: 'أنت اعتمدت هذه النسخة بالضبط.', staleT: 'تغير شيء بعد اعتمادك. انظر إليها مرة ثانية.', retiredT: 'رقمها لا يُعطى للوحة أخرى.',
      own_: 'تغيرت بعد الاعتماد', shared_: 'تغير جزء مشترك', tokens_: 'تغيرت رموز التصميم', engine_: 'تغير المحرك', base_: 'تغيرت لوحة تعتمد عليها', rule_: 'تغيرت قاعدة',
      'new': 'جديدة', rebuilt: 'بُنيت من جديد', unchanged: 'بلا تغيير', removed: 'محذوفة' }
  };

  UIX.template('index', function (page, ctx) {
    var data = UIX.data, host = UIX.host || {}, project = host.project || data.project || {};
    var words = WORDS[ctx.lang] || WORDS.en, html = UIX.html;
    var w = function (key, n) { return String(words[key] === undefined ? key : words[key]).replace('{n}', function () { return n; }); };
    /* A language without its own words reads in English, from left to right. */
    var lang = WORDS[ctx.lang] ? ctx.lang : 'en', dir = WORDS[ctx.lang] ? ctx.dir : 'ltr';
    var boards = (data.boards || (host.nav || {}).boards || []).slice();
    var groups = [], names = {};
    boards.forEach(function (board) { names[board.id] = ctx.name(board); });

    var status = function (board) { return board.effective || board.status || 'todo'; };
    var folder = function (board) { return board.interface || String(board.id).split('/')[0]; };
    var dot = function (name) { return html`<i class="t-index-dot" data-status="${name}" aria-hidden="true"></i>`; };
    var reasonOf = function (stale) { return stale && typeof stale === 'object' ? stale.reason : stale; };
    var staleText = function (stale) {
      var reason = reasonOf(stale), from = stale && typeof stale === 'object' && stale.from;
      return html`${w('stale')}${reason ? html`: ${w(reason + '_')}${from ? html` (${names[from] || from})` : ''}` : ''}`;
    };

    boards.sort(function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; });
    boards.forEach(function (board) {
      var id = folder(board), group = groups.filter(function (one) { return one.id === id; })[0];
      if (!group) {
        group = { id: id, title: id === 'shared' ? w('shared') : ctx.name({ id: id, name: board.interfaceName || board.interface_name, names: board.interfaceNames }), boards: [] };
        if (id === 'shared') groups.unshift(group); else groups.push(group);
      }
      group.boards.push(board);
    });

    var card = function (board) {
      var needs = board.needs || [], now = status(board);
      return html`<li><a class="t-index-card" target="_top" href="${board.file || '#'}">
        <h3><span>${board.step === undefined ? '' : board.step}</span> ${names[board.id]}</h3>
        <span class="t-index-line">${dot(now)} ${w(now)}${board.version === undefined || board.version === null ? '' : html` <span class="t-index-quiet">${w('version', board.version)}</span>`}</span>
        <span class="t-index-quiet">${needs.length ? html`${w('needs', '')}${needs.map(function (id, at) { return html`${at ? ', ' : ''}${names[id] || id}`; })}` : w('needsNone')}</span>
        ${now === 'stale' ? html`<span class="t-index-warn">${staleText(board.stale)}</span>` : ''}
        ${board.dirty ? html`<span class="t-index-warn">${w('dirty')}</span>` : ''}
        ${board.errors ? html`<span class="t-index-warn">${w('errors', Array.isArray(board.errors) ? board.errors.length : board.errors)}</span>` : ''}
      </a></li>`;
    };
    var counts = STATUSES.map(function (name) {
      var n = boards.filter(function (board) { return status(board) === name; }).length;
      return n ? html`<li>${dot(name)} <span>${w(name)}</span> <b>${n}</b></li>` : '';
    });

    var hex = function (value) {
      if (!Array.isArray(value)) return value;
      return '#' + value.slice(0, value[3] === 255 || value[3] === undefined ? 3 : 4).map(function (part) { return (part < 16 ? '0' : '') + Number(part).toString(16); }).join('');
    };
    var value = function (raw) {
      var text = String(hex(raw)), chip = /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(text) ? html`<i class="t-index-chip" style="background:${text}" aria-hidden="true"></i>` : '';
      return html`<span class="t-index-code" dir="ltr">${chip}${text}</span>`;
    };
    var report = data.report, lines = [];
    if (report) {
      var changed = (report.boards || []).filter(function (one) { return one.action !== 'unchanged'; });
      lines.push(changed.length ? html`<ul class="t-index-log">${changed.map(function (one) {
        var frames = Array.isArray(one.frames) ? one.frames.map(function (frame) { return frame.screen; }).join(', ') : one.frames === 'all' ? w('all') : '';
        return html`<li>${names[one.id] || one.id} <span class="t-index-quiet">${w(one.action)}</span>
          <span class="t-index-code" dir="ltr">${(one.why || []).join(', ')}</span> <span class="t-index-quiet">${frames}</span></li>`;
      })}</ul>` : html`<p>${w('unchanged')}</p>`);
      /* A token without an old or a new value was added or removed. It is counted, not compared. */
      var empty = function (one) { return one === null || one === undefined; };
      var tokens = report.tokens || [], both = tokens.filter(function (one) { return !empty(one.from) && !empty(one.to); });
      var fresh = tokens.filter(function (one) { return empty(one.from); }).length, gone = tokens.filter(function (one) { return empty(one.to); }).length;
      if (fresh) lines.push(html`<p>${w('fresh', fresh)}</p>`);
      if (gone) lines.push(html`<p>${w('gone', gone)}</p>`);
      if (both.length) {
        lines.push(html`<h3>${w('tokens')}</h3><ul class="t-index-log">${both.map(function (one) {
          return html`<li><span class="t-index-code" dir="ltr">${one.name}</span> <span class="t-index-quiet">${one.theme || ''}</span>
            ${value(one.from)} <span class="t-index-quiet">${w('to')}</span> ${value(one.to)}</li>`;
        })}</ul>`);
      }
      if ((report.stale || []).length) {
        lines.push(html`<h3>${w('wait')}</h3><ul class="t-index-log">${report.stale.map(function (one) {
          return html`<li>${names[one.id] || one.id} <span class="t-index-quiet">${staleText(one)}</span></li>`;
        })}</ul>`);
      }
    }

    return html`<main class="t-index-page" lang="${lang}" dir="${dir}">
      <header class="t-index-top">
        <h1><bdi>${project.name || w('title')}</bdi>${project.demo ? html` <span class="t-index-mark">${w('demo')}</span>` : ''}</h1>
        <p>${w('lead')}</p>
        ${project.demo ? html`<p>${w('demoNote')}</p>` : ''}
      </header>
      <section class="t-index-part"><h2>${w('now')}</h2><p>${w('boards', boards.length)}</p><ul class="t-index-counts">${counts}</ul></section>
      ${groups.length ? groups.map(function (group) {
        return html`<section class="t-index-part"><h2>${group.title}</h2><p>${w(group.id === 'shared' ? 'sharedLead' : 'own')}</p>
          <ul class="t-index-cards">${group.boards.map(card)}</ul></section>`;
      }) : html`<p>${w('none')}</p>`}
      <section class="t-index-part"><h2>${w('legend')}</h2><dl class="t-index-legend">${STATUSES.map(function (name) {
        return html`<div>${dot(name)}<dt>${w(name)}</dt><dd>${w(name + 'T')}</dd></div>`;
      })}</dl></section>
      <section class="t-index-part"><h2>${w('how')}</h2><ol class="t-index-steps">${[1, 2, 3, 4].map(function (n) { return html`<li><span>${w('step' + n)}</span></li>`; })}</ol></section>
      <section class="t-index-part"><h2>${w('report')}</h2><p>${w(report ? 'reportLead' : 'noReport')}</p>${lines}</section>
    </main>`;
  });
})();
