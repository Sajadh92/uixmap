/* UIX-Map index: the folded map, the search with the statuses, every board as a card, and what the last build did. */
(function () {
  'use strict';

  var look = window.UIXLOOK, el = look.el, icon = look.icon, panel = window.UIXPANEL;
  var STATUSES = ['proposed', 'stale', 'wip', 'approved', 'info', 'todo', 'retired'], PARTS = ['start', 'identity', 'shared', 'pages'];
  var WORDS = {
    en: { lead: 'The map of the whole design. Every card opens one board.', demoNote: 'This is a demo project. Nothing here can be approved.', of: '{n} of {m}', approvedBoards: 'boards approved', applied: 'UIX-Map rules applied', own: 'project rules',
      offer: 'Offer your rules to the library',
      view: 'Show as', cards: 'Cards', compact: 'Compact', table: 'Table', number: 'Number', holds: 'What it holds', status: 'Status', date: 'Date and time',
      startT: 'What we understood and what you decided', identityT: 'Logo, colours and font', sharedT: 'Parts that repeat on every page', pagesT: 'Each page on its own board, by interface', approved: '{n} of {m} approved', see: 'See boards',
      count_one: '1 board', count_other: '{n} boards', none: 'No boards yet.', filled: 'approved', open: 'not approved yet', legend: 'What each status means',
      todo: 'Planned. Nothing is drawn yet.', wip: 'A draft. It can change at any time.', proposed: 'Ready, and waiting for your answer.', approvedL: 'You approved exactly this version.',
      stale: 'Something changed after your approval. Look at it again.', retired: 'No longer in use.', info: 'A page to read. Nothing in it waits for a yes.',
      how: 'How to review a board', steps: ['Open a board. The header changes the screen, the state and the device.', 'Read the text under the design. It says why each thing looks and works the way it does, and shows it on the screen.',
        'Write in the chat what should change, or say that you approve.'],
      report: 'What the last build did', noReport: 'There is no earlier build to compare with.', nothing: 'No board changed.', board: 'Board', did: 'What happened', why: 'Why', screens: 'Screens', all: 'all',
      tokens: 'New values of the design', name: 'Name', theme: 'Theme', from: 'Before', to: 'Now', fresh: 'New names: {n}', gone: 'Removed names: {n}', dirty: 'Changed, not built yet', errors: 'Errors: {n}',
      'new': 'new', rebuilt: 'built again', unchanged: 'no change', removed: 'removed', w_own: 'the board itself', w_shared: 'a shared part', w_tokens: 'colours, fonts or sizes', w_engine: 'a new version of UIX-Map' },
    ar: { lead: 'خريطة التصميم كله. كل بطاقة تفتح لوحة واحدة.', demoNote: 'هذا مشروع تجريبي، ولا يمكن اعتماد شيء فيه.', of: '{n} من {m}', approvedBoards: 'لوحات معتمدة', applied: 'قواعد UIX-Map المطبقة', own: 'قواعد خاصة بالمشروع',
      offer: 'اقترح قواعدك على المكتبة',
      view: 'طريقة العرض', cards: 'بطاقات', compact: 'مختصرة', table: 'جدول', number: 'الرقم', holds: 'ماذا فيها', status: 'الحالة', date: 'التاريخ والوقت',
      startT: 'ما فهمناه وما قررته أنت', identityT: 'الشعار والألوان والخط', sharedT: 'أجزاء تتكرر في كل صفحة', pagesT: 'لكل صفحة لوحة، مرتبة حسب الواجهة', approved: 'اعتُمد {n} من {m}', see: 'شاهد اللوحات',
      count_one: 'لوحة واحدة', count_two: 'لوحتان', count_few: '{n} لوحات', count_other: '{n} لوحة', none: 'لا توجد لوحات بعد.', filled: 'معتمدة', open: 'لم تُعتمد بعد', legend: 'معنى كل حالة',
      todo: 'مخطط لها، ولم يُرسم شيء بعد.', wip: 'مسودة، ويمكن أن تتغير في أي وقت.', proposed: 'جاهزة وتنتظر جوابك.', approvedL: 'أنت اعتمدت هذه النسخة بالضبط.',
      stale: 'تغير شيء بعد اعتمادك. انظر إليها مرة ثانية.', retired: 'لم تعد مستخدمة.', info: 'صفحة للقراءة، ولا شيء فيها ينتظر موافقة.',
      how: 'كيف تراجع لوحة', steps: ['افتح اللوحة. من رأس الصفحة تغير الشاشة والحالة والجهاز.', 'اقرأ الشرح تحت التصميم. يقول لماذا كل شيء بهذا الشكل وكيف يعمل، ويدلك على مكانه في الشاشة.', 'اكتب في المحادثة ما الذي يتغير، أو قل إنك موافق.'],
      report: 'ماذا فعل آخر بناء', noReport: 'لا يوجد بناء سابق للمقارنة.', nothing: 'لم تتغير أي لوحة.', board: 'اللوحة', did: 'ماذا حدث', why: 'السبب', screens: 'الشاشات', all: 'كلها',
      tokens: 'القيم الجديدة في التصميم', name: 'الاسم', theme: 'المظهر', from: 'قبل', to: 'الآن', fresh: 'أسماء جديدة: {n}', gone: 'أسماء محذوفة: {n}', dirty: 'تغيرت ولم تُبن بعد', errors: 'الأخطاء: {n}',
      'new': 'جديدة', rebuilt: 'بُنيت من جديد', unchanged: 'بلا تغيير', removed: 'محذوفة', w_own: 'اللوحة نفسها', w_shared: 'جزء مشترك', w_tokens: 'الألوان أو الخطوط أو القياسات', w_engine: 'نسخة جديدة من UIX-Map' }
  };
  var state = { text: '', on: [] }, host = null;
  function w(key, vars) {
    var words = WORDS[host.data.project.barLang] || WORDS.en, text = words[key] === undefined ? key : words[key];
    return String(text).replace(/\{(\w)\}/g, function (all, name) { return vars[name]; });
  }
  function count(n, what) {
    var lang = host.data.project.barLang, words = WORDS[lang] || WORDS.en, form = new Intl.PluralRules(WORDS[lang] ? lang : 'en').select(n);
    what = (what || 'count') + '_';
    return w(words[what + form] ? what + form : what + 'other', { n: n });
  }
  function done(list) { return list.filter(function (one) { return panel.status(one) === 'approved'; }).length; }
  /* One pill is one board: full when it is approved, empty when it is not. Never half. The full ones come first, so the bar fills from the start and has no holes (DT60). */
  function pills(list) {
    var ok = function (one) { return panel.status(one) === 'approved'; };
    list = list.filter(ok).concat(list.filter(function (one) { return !ok(one); }));
    return el('span', { class: 'uix-pills', 'aria-hidden': 'true', 'data-many': list.length > 24 }, list.map(function (one) { return el('i', { 'data-on': ok(one), title: one.title + ': ' + host.bar('status.' + panel.status(one)) }); }));
  }

  function figures(boards) {
    var totals = (host.data.nav || {}).totals || {}, need = panel.asked(boards), rows = [[w('of', { n: done(need), m: need.length }), w('approvedBoards')]];
    if (totals.library) rows.push([w('of', { n: totals.applied, m: totals.library }), w('applied'), 'start--rules.html']);
    if (totals.project) rows.push([totals.project, w('own'), 'start--rules.html']);
    return el('ul', { class: 'uix-sums' }, rows.map(function (row) { var both = [el('b', { text: row[0] }), el('span', { text: String(row[1]).replace('UIX-Map', 'UIX-\u2060Map') })]; return el('li', {}, row[2] ? [el('a', { href: row[2] }, both)] : both); }));
  }
  /* A part has two sides only when each side has something on it: the pages of several interfaces. */
  function fold(part, groups) {
    var mine = groups.filter(function (one) { return one.part === part; }), all = [].concat.apply([], mine.map(function (one) { return one.boards; }));
    if (!all.length) return null;
    var many = part === 'pages' && mine.length > 1, seen = panel.asked(all);
    return el('section', { class: 'uix-part', 'data-part': part, 'data-wide': many ? mine.length : null }, [look.wave(), el('h2', { text: panel.word(part) }), el('p', { text: w(part + 'T') }), many || !seen.length ? null : pills(seen),
      seen.length ? el('p', { class: 'uix-num', text: w('approved', { n: done(seen), m: seen.length }) }) : null,
      many ? el('div', { class: 'uix-sides' }, mine.map(function (one) {
        return el('a', { href: '#at-' + one.id }, [el('b', { dir: 'auto', text: one.title }), pills(one.boards), el('small', { class: 'uix-num', text: w('approved', { n: done(one.boards), m: one.boards.length }) })]);
      })) : el('a', { class: 'uix-jump', href: '#at-' + mine[0].id }, [w('see'), icon('down')])]);
  }
  /* what is drawn speaks for itself with its summary, but a line in the reader's language comes before one in another */
  function lineOf(board, todo) {
    var own = (board.purposes || {})[host.data.project.barLang];
    return todo || own ? own || board.purpose || board.line : board.line || board.purpose;
  }
  function card(board) {
    var now = panel.status(board), todo = now === 'todo', line = lineOf(board, todo), notes = [board.dirty && !todo ? w('dirty') : '', board.errors ? w('errors', { n: board.errors }) : ''].filter(Boolean);
    if (shape !== 'cards') return short(board, now, todo);
    /* Both sides carry something: what the board is at the start, how it stands and since when at the end. */
    return el(todo ? 'div' : 'a', { class: 'uix-board', href: todo ? null : board.file }, [el('span', {}, [number(board, now, 'pin'),
      el('span', {}, [el('b', { dir: 'auto', text: board.title }), line ? el('small', { dir: 'auto', text: line }) : null, notes.length ? el('small', { class: 'uix-bad', text: notes.join(' · ') }) : null]),
      el('span', { class: 'uix-state' }, [panel.statusChip(board), since(board, todo)]),
      todo ? null : el('span', { class: 'uix-arrow' }, [icon('next')])])]);
  }
  function number(board, now, kind) { return look.mark(now, board.step, kind); }
  function when(board, todo) { return !todo && board.at ? el('time', { class: 'uix-num', datetime: board.at, text: host.nice(board.at) }) : null; }
  /* The version beside the time: both say which drawing this is. */
  function since(board, todo) { return todo || !(board.version || board.at) ? null : el('span', { class: 'uix-num uix-since' }, [board.version ? el('span', { dir: 'ltr', text: 'v' + board.version }) : null, when(board, todo)]); }
  function short(board, now, todo) {
    var word = host.bar('status.' + now);
    return el(todo ? 'div' : 'a', { class: 'uix-short', title: word, href: todo ? null : board.file }, [number(board, now), el('b', { dir: 'auto', text: board.title }), el('span', { class: 'uix-vh', text: word }), when(board, todo)]);
  }

  /* ---------------------------------------------------------------- the three ways to show the boards */

  var shape = 'cards', sort = { by: 'step', down: false };
  function shapes() {
    var box = el('div', { class: 'seg' }, ['cards', 'compact', 'table'].map(function (id) {
      return el('button', { type: 'button', id: 'uix-view-' + id, 'data-v': id, 'aria-pressed': String(id === shape) }, [icon(id), w(id)]);
    }));
    box.addEventListener('click', function (event) { var one = event.target.closest('button'); if (one && one.dataset.v !== shape) host.setTool('view', one.dataset.v); });
    return el('div', { class: 'grp uix-shape', role: 'group', 'aria-label': w('view') }, [el('span', { 'aria-hidden': 'true', text: w('view') }), box]);
  }
  /* One order for the whole table, applied inside each group. What has no date stays at the end. */
  function sorted(boards) {
    var by = sort.by, turn = sort.down ? -1 : 1, value = function (one) { return by === 'step' ? one.step || 0 : by === 'status' ? STATUSES.indexOf(panel.status(one)) : by === 'date' ? one.at || '' : one.title; };
    return boards.slice().sort(function (a, b) {
      var x = value(a), y = value(b);
      if (by === 'date' && (!x || !y)) return !x - !y || a.step - b.step;
      return (by === 'title' ? x.localeCompare(y, host.data.project.barLang) : x < y ? -1 : x > y ? 1 : 0) * turn || a.step - b.step;
    });
  }
  function listing(box, groups, again) {
    var heads = [['step', w('number')], ['title', w('board')], [null, w('holds')], ['status', w('status')], ['date', w('date')]].map(function (one) {
      return el('th', { scope: 'col', 'aria-sort': one[0] && sort.by === one[0] ? (sort.down ? 'descending' : 'ascending') : null }, [one[0] ? el('button', { type: 'button', id: 'uix-by-' + one[0], 'data-by': one[0] }, one[0] === 'step' ? [el('span', { 'aria-hidden': 'true', text: '#' }), el('span', { class: 'uix-vh', text: one[1] }), icon('down')] : [one[1], icon('down')]) : one[1]]);
    });
    var table = el('table', { class: 'uix-list' }, [el('thead', {}, [el('tr', {}, heads)])].concat(groups.map(function (group) {
      return el('tbody', { 'data-part': group.part }, [el('tr', { class: 'uix-band' }, [el('th', { scope: 'colgroup', colspan: 5, id: 'at-' + group.id }, [el('span', { dir: 'auto', text: group.title }), el('small', { text: count(group.boards.length) })])])].concat(sorted(group.boards).map(function (board) {
        var now = panel.status(board), todo = now === 'todo', line = lineOf(board, todo), date = since(board, todo);
        var notes = [board.dirty && !todo ? w('dirty') : '', board.errors ? w('errors', { n: board.errors }) : ''].filter(Boolean).join(' · ');
        return el('tr', {}, [el('td', {}, [number(board, now)]), el('th', { scope: 'row' }, [el(todo ? 'span' : 'a', { dir: 'auto', href: todo ? null : board.file, text: board.title }), line ? el('small', { class: 'uix-tight', dir: 'auto', text: line }) : null, notes ? el('small', { class: 'uix-bad', text: notes }) : null]),
          el('td', {}, [el('span', { dir: 'auto', text: line || '' })]), el('td', {}, [panel.statusChip(board), date ? el('small', { class: 'uix-tight' }, [date.cloneNode(true)]) : null]), el('td', {}, [date])]);
      })));
    })));
    table.tHead.addEventListener('click', function (event) {
      var one = event.target.closest('button');
      if (!one) return;
      sort = { by: one.dataset.by, down: sort.by === one.dataset.by ? !sort.down : one.dataset.by === 'date' };
      again();
      document.getElementById(one.id).focus({ preventScroll: true });
    });
    box.replaceChildren(el('div', { class: 'uix-slate' }, [table]));
    look.sides(box);
  }
  function block(group, level, wide) {
    return el('section', { class: 'uix-group', id: 'at-' + group.id, 'data-part': group.part }, [el('header', {}, [el(level, { dir: 'auto', text: group.title }), level === 'h2' ? el('p', { text: w(group.part + 'T') }) : el('small', { text: count(group.boards.length) })]),
      el('div', { class: shape === 'cards' ? 'uix-boards' : 'uix-boards uix-shorts', 'data-even': shape === 'cards' ? (wide ? 345 : null) : 236 }, group.boards.map(card))]);
  }
  /* The start has a line of its own once it holds pages to read. The next parts stand side by side; the pages follow, by interface. */
  function drawGroups(box, groups) {
    if (!groups.length) { box.replaceChildren(el('p', { class: 'uix-none', text: panel.word('none') })); return; }
    if (shape === 'table') { listing(box, groups, function () { drawGroups(box, groups); }); return; }
    var first = groups.filter(function (one) { return one.part === 'start' && one.boards.some(function (board) { return board.page; }); }), base = groups.filter(function (one) { return one.part !== 'pages' && first.indexOf(one) === -1; }), pages = groups.filter(function (one) { return one.part === 'pages'; });
    box.replaceChildren.apply(box, first.map(function (one) { return block(one, 'h2', true); }));
    /* Side by side only when they are as long as each other. Else each has the whole line, so no side stays empty. */
    var sizes = base.map(function (one) { return one.boards.length; }), level = Math.max.apply(null, sizes) - Math.min.apply(null, sizes) < 2;
    if (base.length > 1 && level) box.append(el('div', { class: 'uix-base-row' }, base.map(function (one) { return block(one, 'h2', false); })));
    else base.forEach(function (one) { box.append(block(one, 'h2', true)); });
    if (pages.length) {
      box.append(el('section', { class: 'uix-pages', 'data-part': 'pages', id: 'at-pages' }, [el('header', {}, [el('h2', { text: panel.word('pages') }), el('p', { text: w('pagesT') })])].concat(pages.map(function (one) { return block(one, 'h3', true); }))));
    }
    look.layAll(box);
  }

  function hex(raw) {
    if (!Array.isArray(raw)) return String(raw);
    return '#' + raw.slice(0, raw[3] === 255 || raw[3] === undefined ? 3 : 4).map(function (part) { return ('0' + Number(part).toString(16)).slice(-2); }).join('');
  }
  function value(raw) {
    var text = hex(raw), dot = /^#[0-9a-f]{6}([0-9a-f]{2})?$/i.test(text) ? el('i', { class: 'uix-dab', style: 'background:' + text, 'aria-hidden': 'true' }) : null;
    return el('span', { class: 'uix-code', dir: 'ltr' }, [dot, text]);
  }
  function table(heads, rows) {
    return el('div', { class: 'uix-table' }, [el('table', {}, [el('thead', {}, [el('tr', {}, heads.map(function (text) { return el('th', { scope: 'col', text: text }); }))]),
      el('tbody', {}, rows.map(function (cells) { return el('tr', {}, cells.map(function (cell, at) { return el(at ? 'td' : 'th', at ? { 'data-l': heads[at] } : { scope: 'row' }, [cell && cell.nodeType ? cell : look.nil(cell) || el('span', { dir: 'auto', text: cell })]); })); }))])]);
  }
  function report(boards) {
    var given = (host.data.spec || {}).report, names = function (ids) {
      return panel.groups(boards.filter(function (one) { return ids.indexOf(one.id) !== -1; })).map(function (group) {
        return group.title + ': ' + group.boards.map(function (one) { return one.step + ' ' + one.title; }).join(', ');
      }).join('. ') || panel.word('menu');
    };
    var out = [el('header', {}, [el('div', {}, [el('h2', { text: w('report') }), given ? null : el('p', { text: w('noReport') })])])];
    if (!given) return out;
    /* Boards with the same story share one row. */
    var rows = {}, order = [];
    (given.boards || []).filter(function (one) { return one.action !== 'unchanged'; }).forEach(function (one) {
      var frames = Array.isArray(one.frames) ? one.frames.map(function (frame) { return frame.screen; }).join(', ') : one.frames === 'all' ? w('all') : '', key = [one.action, one.why, frames].join('|');
      if (!rows[key]) { rows[key] = { did: w(one.action), why: (one.why || []).map(function (why) { return w('w_' + why); }).join(', '), frames: frames, boards: [] }; order.push(key); }
      rows[key].boards.push(one.id);
    });
    out.push(order.length ? table([w('did'), w('why'), w('screens'), w('board')], order.map(function (key) { var one = rows[key]; return [one.did, one.why, one.frames, names(one.boards)]; })) : el('p', { class: 'uix-none', text: w('nothing') }));
    var empty = function (one) { return one === null || one === undefined; }, tokens = given.tokens || [];
    var both = tokens.filter(function (one) { return !empty(one.from) && !empty(one.to); }), fresh = tokens.filter(function (one) { return empty(one.from); }).length, gone = tokens.filter(function (one) { return empty(one.to); }).length;
    if (tokens.length) out.push(el('h3', { text: w('tokens') }));
    if (both.length) out.push(table([w('name'), w('theme'), w('from'), w('to')], both.map(function (one) { return [el('span', { class: 'uix-code', dir: 'ltr', text: one.name }), one.theme || '', value(one.from), value(one.to)]; })));
    if (fresh || gone) out.push(el('p', { class: 'uix-quiet', text: [fresh ? w('fresh', { n: fresh }) : '', gone ? w('gone', { n: gone }) : ''].filter(Boolean).join(' · ') }));
    return out;
  }

  /* The rules that the owner made for this project can help every project: a page of its own offers them. */
  function offer() {
    var n = ((host.data.nav || {}).totals || {}).offer;
    return n ? el('a', { class: 'uix-go uix-give', href: 'start--offer.html' }, [icon('rule'), el('span', { text: w('offer') }), el('b', { class: 'uix-num', text: n })]) : null;
  }

  function show(given) {
    host = given;
    shape = host.tool.view;
    var data = host.data, boards = (data.nav || {}).boards || [], groups = panel.groups(boards), list = el('div', { id: 'uix-groups' });
    document.getElementById('stage').hidden = true;
    document.getElementById('uix-skip').setAttribute('href', '#spec');
    /* The name of the project is in the first box, so it is not said again: what it is and how far it is stand beside it. */
    document.getElementById('uix-about').replaceChildren(el('div', {}, [el('p', { dir: 'auto', text: (data.board.purposes || {})[data.project.barLang] || (data.summary || [])[0] || w('lead') }), data.project.demo ? el('p', { class: 'uix-quiet', text: w('demoNote') }) : offer()]), figures(boards));
    var sides = PARTS.map(function (part) { return fold(part, groups); }).filter(Boolean);
    var map = el('div', { class: 'uix-map' }), lay = look.sheet(map, sides);
    document.getElementById('uix-head').replaceChildren(map);
    lay();
    var spec = document.getElementById('spec'), find = panel.finder(state, function (left) { drawGroups(list, left); }, boards);
    find.append(shapes());
    if (window.ResizeObserver) new ResizeObserver(function () { var row = find.clientHeight ? find : find.querySelector('.uix-chips'); document.documentElement.style.setProperty('--_find', row.offsetHeight + 'px'); }).observe(find.querySelector('.uix-chips'));
    spec.replaceChildren(find, list,
      el('section', { class: 'uix-sec uix-help' }, [el('div', {}, [el('h2', { text: w('legend') }), el('dl', {}, STATUSES.map(function (id) {
        return el('div', {}, [el('dt', {}, [el('span', { class: 'uix-st', 'data-st': id, text: host.bar('status.' + id) })]), el('dd', { text: w(id === 'approved' ? 'approvedL' : id) })]);
      }))]), el('div', {}, [el('h2', { text: w('how') }), el('ol', {}, (WORDS[data.project.barLang] || WORDS.en).steps.map(function (text) { return el('li', { text: text }); }))])]),
      host.review ? el('section', { class: 'uix-sec' }, report(boards)) : '');
  }

  window.UIXMAP = { show: show };
})();
