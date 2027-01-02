/* UIX-Map texts of a board: a table with the code of each text and all the languages, and the same table as a CSV file for
   another person or another model. scripts/texts.py makes the same file with the same bytes and reads it back. Host page. */
(function () {
  'use strict';

  var WORDS = {
    en: { languages: 'Languages in the table', boards: 'Boards in the table', languagesShort: 'Languages', boardsShort: 'Boards', all: 'All', clear: 'Clear choice', some: '{n} of {m} chosen', copy: 'Copy as CSV', file: 'Download the file', copied: 'The table is copied: {n} lines, {l}. Paste it to the person or the model that will look at the texts.',
      blocked: 'The browser did not allow the copy. Download the file instead.', how: 'Send the table to anyone you trust with the words, then paste it back in the chat or attach the file. You see what changed before anything is written.',
      and: ', ', code: 'Code', where: 'Where it is', notes: 'Notes', texts: 'Texts', see: 'See it on the screen', later: 'It comes up while the product is used, so no still picture shows it.', wait: 'The screen is still being drawn. Try again in a moment.',
      missing: 'Nothing is written in this language yet', vars: 'Filled in while the product runs:', limit: 'Room for {n} characters', over: '{l}: {n} characters, and there is room for {m}', ratio: 'The longest is {n} times the shortest', unused: 'No board uses it yet', users: 'Boards: {n}',
      sum: 'Texts: {n}. Languages: {l}.', holes: 'Not written yet: {n}.', long: 'Too long: {n}.', left: 'Used by no board, so not in the file: {n}.', once: 'A text on two boards counts once in "All".', close: 'Close' },
    ar: { languages: 'اللغات في الجدول', boards: 'اللوحات في الجدول', languagesShort: 'اللغات', boardsShort: 'اللوحات', all: 'الكل', clear: 'امسح الاختيار', some: 'المختار {n} من {m}', copy: 'انسخ بصيغة CSV', file: 'نزّل الملف', copied: 'نُسخ الجدول: عدد السطور {n}، {l}. الصقه لمن سيراجع النصوص، شخصا كان أو نموذجا.',
      blocked: 'المتصفح لم يسمح بالنسخ. نزّل الملف بدلا منه.', how: 'أرسل الجدول لمن تثق به في الكلام، ثم الصقه في المحادثة أو أرفق الملف. سترى ما تغير قبل أن يُكتب أي شيء.',
      and: '، ', code: 'الرمز', where: 'مكانه', notes: 'ملاحظات', texts: 'النصوص', see: 'شاهده على الشاشة', later: 'يظهر أثناء استخدام المنتج، فلا تعرضه صورة ثابتة.', wait: 'الشاشة ما زالت تُرسم. حاول بعد لحظة.',
      missing: 'لم يُكتب شيء بهذه اللغة بعد', vars: 'يُملأ أثناء عمل المنتج:', limit: 'المكان يتسع لـ {n} حرفا', over: '{l}: عدد الحروف {n}، والمكان يتسع لـ {m}', ratio: 'الأطول يساوي {n} مرة من الأقصر', unused: 'لا تستخدمه أي لوحة بعد', users: 'عدد اللوحات: {n}',
      sum: 'عدد النصوص: {n}. عدد اللغات: {l}.', holes: 'لم يُكتب بعد: {n}.', long: 'أطول من مكانه: {n}.', left: 'لا تستخدمه أي لوحة، فليس في الملف: {n}.', once: 'النص الموجود في لوحتين يُعدّ مرة واحدة في "الكل".', close: 'إغلاق' }
  };
  var look = window.UIXLOOK, el = look.el, FORMULA = /^[=+\-@\t\r]/;
  var langsOn = [], boardsOn = [];       /* what the reader chose. Empty means all. */

  /* ---------------------------------------------------------------- the file, as texts.py writes it */

  function guard(text) { return FORMULA.test(text) ? "'" + text : text; }
  function line(cells) {
    return cells.map(function (cell) { cell = String(cell); return /[",\r\n]/.test(cell) ? '"' + cell.replace(/"/g, '""') + '"' : cell; }).join(',') + '\r\n';
  }
  /* boards: [{id, version, rows}] */
  function csv(name, boards, langs, when) {
    var out = line(['UIX-Map texts 1', guard(name), 'boards: ' + boards.map(function (one) { return one.id + ' v' + one.version; }).join('; '), 'languages: ' + langs.join(' '), when]);
    out += line(['code', 'board', 'version', 'name', 'where', 'limit', 'variables'].concat(langs, ['check']));
    boards.forEach(function (board) {
      board.rows.forEach(function (row) {
        var marks = {};
        row.marks.split(' ').forEach(function (one) { var at = one.indexOf(':'); if (at > 0) marks[one.slice(0, at)] = one.slice(at + 1); });
        out += line([row.code, board.id, board.version, row.key, guard((row.where || []).join(', ')), row.limit || '', row.vars.map(function (one) { return '{' + one + '}'; }).join(' ')]
          .concat(langs.map(function (lang) { return guard(row.values[lang] || ''); }), [langs.map(function (lang) { return lang + ':' + (marks[lang] || '-'); }).join(' ')]));
      });
    });
    return out;
  }

  /* The boards whose texts can go in the file. A texts board knows them all, every other board knows itself. */
  function boardsOf(data) {
    var spec = data.spec || {}, rows = spec.texts || [];
    if (data.board.kind !== 'texts') return [{ id: data.board.id, title: data.board.title, version: data.board.version, rows: rows }];
    var byKey = {}, nav = {};
    rows.forEach(function (row) { byKey[row.key] = row; });
    ((data.nav || {}).boards || []).forEach(function (one) { nav[one.id] = one; });
    var sides = (spec.boards || []).map(function (one) { return one.id.split('/')[0]; }).filter(function (one, at, all) { return one !== 'shared' && all.indexOf(one) === at; });
    return (spec.boards || []).map(function (one) {
      var known = nav[one.id] || {}, side = sides.length > 1 && one.id.split('/')[0] !== 'shared' ? known.interfaceName : '';
      return { id: one.id, title: (known.title || one.id) + (side ? ' · ' + side : ''), step: known.step, version: known.version || 1, rows: one.texts.filter(function (row) { return byKey[row.key]; }).map(function (row) {
        return Object.assign({}, byKey[row.key], { where: row.where });
      }) };
    });
  }
  function pick(all, on) { return on.length ? all.filter(function (one) { return on.indexOf(one.id) !== -1; }) : all; }

  /* ---------------------------------------------------------------- the table */

  /* tools: {table, code, see} of spec.js */
  function body(data, tools) {
    var words = WORDS[data.project.barLang] || WORDS.en, host = window.UIXHOST;
    var w = function (key, vars) { return words[key].replace(/\{(\w)\}/g, function (all, name) { return vars && name in vars ? vars[name] : all; }); };
    var langs = data.langs || [], every = boardsOf(data), whole = data.board.kind === 'texts', rows = (data.spec || {}).texts || [];
    if (!rows.length) return [];
    langsOn = langsOn.filter(function (id) { return langs.some(function (one) { return one.id === id; }); });
    boardsOn = boardsOn.filter(function (id) { return every.some(function (one) { return one.id === id; }); });

    var place = el('div'), sum = el('p', { role: 'status' });
    var chosen = function () { return { langs: pick(langs, langsOn), boards: pick(every, boardsOn) }; };

    var line = function (text, bad) { return el('span', { class: 'uix-line', 'data-bad': bad || null }, [].concat(text)); };
    var value = function (row, lang) {
      var text = row.values[lang.id];
      return text ? el('span', { class: 'uix-said', lang: lang.id, dir: lang.dir, text: text }) : line(w('missing'), true);
    };
    var where = function (row) {
      var box = el('div', { class: 'uix-stack' }), users = whole ? every.filter(function (one) { return one.rows.some(function (r) { return r.key === row.key; }); }) : [];
      if (whole) {
        var names = users.map(function (one) { return line(el('span', { dir: 'auto', text: one.title })); });
        if (!names.length) names = [line(w('unused'))];
        return names.length > 4 ? el('details', { class: 'uix-users' }, [el('summary', { text: w('users', { n: names.length }) }), el('div', { class: 'uix-stack' }, names)]) : el('div', { class: 'uix-stack' }, names);
      }
      /* The places stand in one sentence: a line for each makes every row six times as high as its text. */
      var names = (row.where || []).filter(function (one, at, all) { return all.indexOf(one) === at; });
      if (names.length) box.append(line([].concat.apply([], names.map(function (one, at) { return [at ? w('and') : null, el('bdi', { text: (((data.spec || {}).partNames || {})[one] || {})[data.project.barLang] || one })]; }))));
      if ((data.screens || []).length) box.append(finder(row));
      return box;
    };
    var finder = function (row) {
      var button = el('button', { type: 'button', class: 'uix-go' }, [look.icon('eye'), w('see')]);
      button.addEventListener('click', function () {
        host.whereTexts(function (found) {
          if (!found) { look.notice(w('wait'), w('close'), 'texts'); return; }
          var at = found[row.key];
          if (!at) { var says = el('span', { class: 'uix-line', role: 'status', tabindex: '-1', text: w('later') }); button.replaceWith(says); says.focus({ preventScroll: true }); return; }
          tools.see({ screen: at.screen, state: at.state, ax: at.axes, part: '@' + row.key }, { code: row.code, title: row.key })(button.closest('tr'), button);
        });
      });
      return button;
    };
    var size = function (text) { return Array.from(text || '').length; };
    var tooLong = function (row, some) { return row.limit ? some.filter(function (lang) { return size(row.values[lang.id]) > row.limit; }) : []; };
    var notes = function (row, some) {
      var out = [], sizes = some.map(function (lang) { return size(row.values[lang.id]); }).filter(Boolean), ratio = sizes.length > 1 ? Math.max.apply(null, sizes) / Math.min.apply(null, sizes) : 1;
      tooLong(row, some).forEach(function (lang) { out.push(line(w('over', { l: lang.label, n: size(row.values[lang.id]), m: row.limit }), true)); });
      if (row.vars.length) out.push(line([w('vars') + ' ', tools.code(row.vars.map(function (one) { return '{' + one + '}'; }).join(' '))]));
      if (row.limit) out.push(line(w('limit', { n: row.limit })));
      if (ratio >= 2 && Math.max.apply(null, sizes) > 12) out.push(line(w('ratio', { n: ratio.toFixed(1) })));
      return out.length ? el('div', { class: 'uix-stack' }, out) : '';
    };
    /* A column of notes is worth its room when a third of the rows have one. Else a note stands under the place of its text. */
    var draw = function () {
      var now = chosen(), keys = {}, some = now.langs, stack = some.length > 3;
      now.boards.forEach(function (one) { one.rows.forEach(function (row) { keys[row.key] = true; }); });
      var list = rows.filter(function (row) { return keys[row.key] || whole && !boardsOn.length; }), told = list.filter(function (row) { return notes(row, some); }).length, noted = told * 3 >= list.length && told > 0;
      var heads = [w('code')].concat(stack ? [w('texts')] : some.map(function (lang) { return lang.label; }), [w('where')], noted ? [w('notes')] : []);
      var holes = 0, long = 0, left = list.filter(function (row) { return !keys[row.key]; }).length;
      list.forEach(function (row) { some.forEach(function (lang) { if (!row.values[lang.id]) holes += 1; }); long += tooLong(row, some).length; });
      var box = tools.table(w('texts'), heads, list.map(function (row) {
        var first = el('div', { class: 'uix-stack' }, [el('b', { class: 'uix-num', dir: 'ltr', text: row.code }), tools.code(row.key)]);
        var said = stack ? [el('dl', { class: 'uix-tongues' }, some.map(function (lang) { return el('div', {}, [el('dt', { text: lang.label }), el('dd', {}, [value(row, lang)])]); }))] : some.map(function (lang) { return value(row, lang); });
        return [first].concat(said, [noted || !notes(row, some) ? where(row) : el('div', { class: 'uix-stack' }, [where(row), notes(row, some)])], noted ? [notes(row, some)] : []);
      }));
      box.classList.add('uix-texts');
      if (!stack) some.forEach(function (lang, at) { box.querySelectorAll('thead th')[at + 1].dir = lang.dir; });      /* the name of a language stands over its words */
      place.replaceChildren(box);
      sum.textContent = [w('sum', { n: list.length, l: some.length }), holes ? w('holes', { n: holes }) : '', long ? w('long', { n: long }) : '', left ? w('left', { n: left }) : ''].filter(Boolean).join(' ');
    };

    /* One text can stand on several boards, so "All" counts the texts and not the places. */
    var used = {}, places = 0;
    every.forEach(function (one) { one.rows.forEach(function (row) { used[row.key] = true; places += 1; }); });
    var total = Object.keys(used).length;
    /* The look of a filter row is the one of every board: its name stands in its border. They stay in the line of the section head while the table moves (BD58). */
    var group = function (name, list, on, total) {
      return look.chips(list, { key: 'texts-' + name, all: w('all'), total: total, clear: w('clear'), name: w(name), short: w(name + 'Short'), count: function (n, m) { return w('some', { n: n, m: m }); } }, on, function (now) {
        if (place.childElementCount) draw();
        if (total === undefined) return [now.length || list.length, list.length];
        var held = {};
        every.forEach(function (one) { if (!now.length || now.indexOf(one.id) !== -1) one.rows.forEach(function (row) { held[row.key] = true; }); });
        return [Object.keys(held).length, total];
      });
    };
    var make = function () {
      var now = chosen();
      return { langs: now.langs, n: now.boards.reduce(function (all, one) { return all + one.rows.length; }, 0),
        text: csv(data.project.name || '', now.boards, now.langs.map(function (one) { return one.id; }), new Date().toISOString().replace(/\.\d+Z$/, 'Z')) };
    };
    var button = function (icon, name, does) {
      var one = el('button', { type: 'button', class: 'uix-go' }, [look.icon(icon), w(name)]);
      one.addEventListener('click', does);
      return one;
    };
    var tellCopy = function (made) { return function (ok) { look.notice(ok ? w('copied', { n: made.n, l: made.langs.map(function (one) { return one.label; }).join(' + ') }) : w('blocked'), w('close'), 'texts'); }; };
    var bar = el('div', { class: 'uix-out' }, [el('div', {}, [sum, el('p', { class: 'uix-quiet', text: (whole && places > total ? w('once') + ' ' : '') + w('how') })]), el('div', { class: 'uix-gos' }, [
      button('copy', 'copy', function () { var made = make(); host.copyText(made.text, tellCopy(made)); }),
      button('get', 'file', function () {
        /* The mark at the start tells a table program that this is UTF-8. */
        var to = URL.createObjectURL(new Blob(['\ufeff' + make().text], { type: 'text/csv;charset=utf-8' })), link = el('a', { href: to, download: 'texts-' + (whole ? 'all' : data.board.id.replace(/\W+/g, '-')) + '.csv' });
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(function () { URL.revokeObjectURL(to); }, 10000);
      })])]);
    var rowsOf = [];
    if (langs.length > 1) rowsOf.push(group('languages', langs.map(function (one) { return { id: one.id, label: one.label }; }), langsOn));
    if (whole && every.length > 1) rowsOf.push(group('boards', every.map(function (one) { return { id: one.id, label: (one.step === undefined ? '' : one.step + ' ') + one.title, n: one.rows.length }; }), boardsOn, total));
    draw();
    return [rowsOf.length ? el('div', { class: 'uix-own-rows' }, rowsOf) : null, el('div', { class: 'uix-export' }, [bar]), place].filter(Boolean);
  }

  window.UIXTEXTS = { body: body, csv: csv, boardsOf: boardsOf };
})();
