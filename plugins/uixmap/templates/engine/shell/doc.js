/* A page of the start of a project. Plain DOM only, so no text of the project can become markup. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); }, root = document.documentElement, look = window.UIXLOOK, el = look.el;
  var raw = $('doc-data').textContent, data = JSON.parse(raw), row, page, names, first = data.project.barLang;
  var WORDS = {
    en: { all: 'All', clear: 'Clear', show: 'Show only', sections: 'Sections', shown: '{n} of {m}', unknown: 'Not known yet', unsure: 'Not sure', open: 'Not answered', proposed: 'Waiting for your answer', chosen: 'You chose this one', empty: 'Nothing is written here.', said: 'Your words', source_one: '1 source', source_other: '{n} sources' },
    ar: { all: 'الكل', clear: 'مسح', show: 'عرض', sections: 'الأقسام', shown: '{n} من {m}', unknown: 'لا نعرفه بعد', unsure: 'غير متأكدين', open: 'بلا جواب', proposed: 'تنتظر جوابك', chosen: 'اخترت هذا', empty: 'لم يُكتب شيء هنا.', said: 'من كلامك', source_one: 'مصدر واحد', source_two: 'مصدران', source_few: '{n} مصادر', source_other: '{n} مصدرا' }
  }, w;

  function nice(text) { return look.nice(text, data.project.barLang); }
  /* A name between ` marks is a name of the code. */
  function words(text, tag) {
    return el(tag || 'span', { dir: 'auto' }, String(text).split(/`([^`]+)`/).map(function (part, i) { return i % 2 ? el('code', { class: 'uix-in', dir: 'ltr', text: part }) : part; }));
  }
  /* Where something comes from: a file, with its line. It is there for who checks, and never stands between the sentences. */
  function isSource(text) { return /[\w-]\/[\w.-]|\.[a-z]{1,5}(:\d+)?$/i.test(text) && !/\s/.test(text); }
  function codes(list) {
    var all = [].concat(list || []).filter(Boolean), from = all.filter(isSource), form = 'source_' + new Intl.PluralRules(data.project.barLang === 'ar' ? 'ar' : 'en').select(from.length);
    var out = marks(all.filter(function (one) { return !isSource(one); }));
    return from.length ? out.concat(el('details', { class: 'uix-from' }, [el('summary', { text: (w[form] || w.source_other).replace('{n}', from.length) })].concat(marks(from)))) : out;
  }
  /* What the owner said is a sentence, not a piece of code. */
  function marks(list) { return list.map(function (one) { var said = /^user:\s*(.+)$/.exec(one); return said ? el('span', { class: 'uix-quote' }, [el('small', { text: w.said }), ' ', el('q', { dir: 'auto', text: said[1] })]) : el('span', { class: 'uix-code', dir: 'ltr' }, [/^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(one) ? el('i', { class: 'uix-dot', 'aria-hidden': 'true', style: 'background:' + one }) : null, one]); }); }
  function tag(name) { return name ? el('span', { class: 'uix-st', 'data-st': name === 'chosen' ? 'approved' : 'proposed', text: w[name] || name }) : null; }
  function cell(one) {
    if (typeof one === 'string') return [look.nil(one) || words(one)];
    if (one.links) return [el('span', { class: 'uix-links' }, one.links.map(function (link) { return el('span', {}, cell(link)); }))];
    if (one.token) return marks([one.token]);   /* the name of a value, never a file */
    if (one.href) return [el('a', { href: one.href, dir: 'auto', text: one.text })];
    if (one.time !== undefined) return [el('time', { class: 'uix-num', datetime: one.time, text: nice(one.time) })];
    return [one.text ? words(one.text) : null, one.note ? el('small', { class: 'uix-quiet uix-line', text: one.note }) : null, tag(one.tag)].concat(codes(one.code));
  }
  function table(given) {
    return el('div', { class: 'uix-table' }, [el('table', {}, [el('thead', {}, [el('tr', {}, given.heads.map(function (text) { return el('th', { scope: 'col', text: text }); }))]),
      el('tbody', {}, given.rows.map(function (cells) { return el('tr', {}, cells.map(function (one, at) { return el(at ? 'td' : 'th', at ? { 'data-l': given.heads[at] } : { scope: 'row' }, cell(one)); })); }))])]);
  }
  function card(one) {
    return el('article', { class: 'uix-card', id: one.id }, [el('header', {}, [el('i', { text: one.code }), words(one.title, 'h3')]), el('div', { class: 'uix-body' }, [words(one.text, 'p'), one.tag ? el('p', {}, [tag(one.tag)]) : null]),
      el('dl', {}, one.facts.filter(function (fact) { return fact[1]; }).map(function (fact) { return el('div', {}, [el('dt', { text: fact[0] }), words(fact[1], 'dd')]); }))]);
  }
  /* A picture of the owner, with a number on each part that was read in it. */
  function picture(one) {
    var img = el('img', { alt: one.alt });
    img.src = data.media[one.uri];
    return el('figure', { class: 'uix-photo' }, [el('div', {}, [img].concat((one.marks || []).map(function (mark, at) {
      return el('b', { 'data-n': at + 1, 'data-sure': mark.sure, dir: 'ltr', text: at + 1, style: 'left:' + Number(mark.box[0]) + '%;top:' + Number(mark.box[1]) + '%;width:' + Number(mark.box[2]) + '%;height:' + Number(mark.box[3]) + '%' });
    })))]);
  }
  function point(event) {
    var item = event.target.closest('[data-part-n]'), box = event.currentTarget;
    Array.prototype.forEach.call(box.querySelectorAll('.uix-photo b'), function (mark) { mark.toggleAttribute('data-on', Boolean(item) && event.type !== 'pointerleave' && mark.dataset.n === item.dataset.partN); });
  }
  /* A drawn page is shown whole: it says how high it is. */
  function inside(one) {
    var tell = '<script>(function(){var was=0;function say(){var n=Math.ceil(document.body?document.body.getBoundingClientRect().bottom+scrollY:0);if(n&&Math.abs(n-was)>4){was=n;parent.postMessage({uixDoc:n},"*")}}addEventListener("load",say);if(window.ResizeObserver)new ResizeObserver(say).observe(document.documentElement);setTimeout(say,400)})()</' + 'script>';
    return el('iframe', { title: one.title, sandbox: 'allow-scripts', srcdoc: data.media[one.frame] + tell });
  }
  window.addEventListener('message', function (event) {
    var high = event.data && Number(event.data.uixDoc);
    if (!high) return;
    Array.prototype.forEach.call(document.querySelectorAll('.uix-sec > iframe'), function (one) { if (one.contentWindow === event.source) one.style.blockSize = Math.min(20000, Math.max(200, high)) + 'px'; });
  });
  function under(note) { var line = note ? words(note, 'p') : null; if (line) line.className = 'uix-under'; return line; }
  function section(one) {
    var wide = !one.items || one.items.length > 5 || Boolean(one.picture);
    var frame = one.frame === undefined ? null : inside(one);
    if (one.compare) {
      return el('section', { class: 'uix-sec', id: 's-' + one.id, 'data-wide': true }, [el('header', {}, [words(one.title, 'h2')]), under(one.note),
        el('div', { class: 'uix-compare', 'data-narrow': Boolean(one.narrow), 'data-pairs': Boolean(one.pairs) }, one.compare.map(function (each) {
          return el('article', { 'data-taken': Boolean(each.taken) }, [el('h3', {}, [each.title, each.taken ? el('em', { text: each.taken }) : null]), each.note ? words(each.note, 'p') : null, each.picture ? picture(each.picture) : inside(each)]);
        })), one.table ? table(one.table) : null]);
    }
    if (one.picture) {
      var list = one.items && one.items.length ? el('ol', { class: 'uix-lines uix-read' }, one.items.map(function (item, at) { return el('li', { 'data-part-n': at + 1, tabindex: 0 }, [el('i', { text: at + 1 }), el('div', {}, [words(item.text, 'b'), item.tag ? ' ' : null, tag(item.tag), item.note ? words(item.note, 'p') : null, item.ask ? el('p', { class: 'uix-ask', text: item.ask }) : null])]); })) : null;
      var both = el('div', { class: 'uix-beside', }, [picture(one.picture), list]);
      ['pointerover', 'pointerleave', 'focusin'].forEach(function (name) { if (list) both.addEventListener(name, point); });
      return el('section', { class: 'uix-sec', id: 's-' + one.id, 'data-wide': true }, [el('header', {}, [words(one.title, 'h2')]), under(one.note), both, one.table ? table(one.table) : null]);
    }
    return el('section', { class: 'uix-sec', id: 's-' + one.id, 'data-wide': wide }, [one.plain ? null : el('header', {}, [words(one.title, 'h2')]), one.plain ? null : under(one.note),
      one.text ? el('p', { class: 'uix-none', text: one.text }) : null,
      one.items && !one.items.length ? el('p', { class: 'uix-none', text: w.empty }) : null,
      one.items && one.items.length ? el('ul', { class: 'uix-lines' }, one.items.map(function (item) { var from = codes(item.code); return el('li', {}, [el('div', {}, [words(item.text), item.tag ? ' ' : null, tag(item.tag)]), from.length ? el('div', { class: 'uix-where' }, from) : null]); })) : null,
      one.cards ? el('div', { class: 'uix-cards' }, one.cards.map(card)) : null, one.table ? table(one.table) : null, frame]);
  }

  /* ---------------------------------------------------------------- the same header, list and settings as on every board */

  var KEY = 'uixmap:' + data.project.id + ':boards', dark = window.matchMedia('(prefers-color-scheme: dark)'), chosen = [];
  var tool = { lang: '', theme: '', order: [], models: {}, view: 'cards' };
  try { Object.assign(tool, JSON.parse(localStorage.getItem(KEY)) || {}); } catch (error) { /* nothing was kept */ }
  function toolTheme() { return tool.theme === 'dark' || tool.theme === 'light' ? tool.theme : dark.matches ? 'dark' : 'light'; }
  function bar(key) { return (data.bar || {})[key] || key; }
  function adopt() {
    data = JSON.parse(raw);
    data.first = first;
    names = [data.project.name].concat(Object.keys(data.project.names || {}).map(function (one) { return data.project.names[one]; })).filter(Boolean);
    var lang = data.bars[tool.lang] ? tool.lang : first;
    data.bar = data.bars[lang] || data.bar;
    data.project.barLang = lang;
    data.project.barDir = lang === first ? data.project.barDir : lang === 'ar' ? 'rtl' : 'ltr';
    look.rename(data.project, lang);
    look.rename(data.nav, lang);
    look.rename(data.devices, lang);
    row = look.gather(data.nav).filter(function (one) { return one.current; })[0] || data.own;      /* the page that offers the rules has no number */
    if (row === data.own) row.title = (row.titles || {})[lang] || row.title;
    row.line = (row.lines || {})[lang] || row.line;
    page = data.pages[lang] || data.pages.en;
    w = WORDS[lang] || WORDS.en;
    root.lang = lang;
    root.dir = data.project.barDir;
    root.setAttribute('data-ui', toolTheme());
    document.title = row.title + ' · ' + data.project.name;
  }
  function setTool(key, value) {
    tool[key] = value;
    try { localStorage.setItem(KEY, JSON.stringify(Object.assign({ v: 1 }, tool))); } catch (error) { /* only this visit */ }
    var now = document.activeElement, k = now && now.dataset.k, v = now && now.dataset.v;
    adopt();
    draw();
    var again = k && !now.isConnected && document.querySelector('[data-k="' + CSS.escape(k) + '"][data-v="' + CSS.escape(v || '') + '"]');
    if (again) again.focus({ preventScroll: true });
  }
  function header() {
    var lang = data.project.barLang, same = look.same(lang), said = row.step ? bar('status.' + row.effective) + (row.at ? ', ' + nice(row.at) : '') : '';
    $('top').replaceChildren(look.lead({ wide: look.longest(data.nav.boards.map(function (one) { return one.title; })), title: row.title, mark: row.step ? look.mark(row.effective, row.step) : null, back: data.nav.index ? [data.nav.index, same.nav] : null,
      more: { title: row.step ? row.step + ' ' + row.title + ' (' + said + '). ' + same.menu : same.menu, said: said ? said + '. ' + same.menu : same.menu }, gear: look.gear(lang) }));
  }
  function next() {
    if (!row.step) return null;
    var one = data.nav.boards.filter(function (one) { return one.step > row.step && one.effective !== 'todo' && one.effective !== 'retired'; })[0];
    return one ? { file: one.file, over: look.same(data.project.barLang).next, title: one.title, no: one.step, status: one.effective } : null;
  }

  function draw() {
    header();
    var boxes = page.sections.map(section);
    $('main').dataset.stack = '';
    $('main').replaceChildren(look.head({ part: 'start', no: row.step, title: row.title, line: row.line, link: next(), status: row.step ? [row.effective, bar('status.' + row.effective)] : null, facts: [row.at ? el('time', { class: 'uix-num', datetime: row.at, text: nice(row.at) }) : null], figures: page.figures }), el('div', { id: 'uix-pick', class: 'uix-held' }), el('div', { class: 'uix-doc-row' }, boxes));
    /* Two short lists beside each other. One that is left alone takes the whole line, so no side stays empty. */
    var pair = function (shown) {
      var side = 0;
      shown.forEach(function (box, i) {
        var one = page.sections[boxes.indexOf(box)], full = !one.items || one.items.length > 5 || Boolean(one.picture), after = shown[i + 1] && page.sections[boxes.indexOf(shown[i + 1])];
        side = full ? 0 : side + 1;
        var alone = side === 1 && (!after || !after.items || after.items.length > 5 || Boolean(after.picture));
        box.toggleAttribute('data-wide', full || alone);
        if (alone || side === 2) side = 0;
      });
    };
    /* The filters stand under the page head, as on every board. */
    if (boxes.length > 2) {
      $('uix-pick').replaceChildren(look.chips(page.sections.map(function (one) { return { id: one.id, label: one.title, n: (one.items || one.cards || (one.table || {}).rows || []).length || undefined }; }),
        { key: 'start', all: w.all, clear: w.clear, name: w.show, short: w.sections, count: function (n, m) { return w.shown.replace('{n}', n).replace('{m}', m); } }, chosen, function () {
          boxes.forEach(function (box, i) { box.hidden = chosen.length > 0 && chosen.indexOf(page.sections[i].id) === -1; });
          var shown = boxes.filter(function (box) { return !box.hidden; });
          pair(shown);
          look.layAll(document);
          return [shown.length, boxes.length];
        }));
    } else pair(boxes);
    if (page.rules) window.UIXOFFER.draw(page.rules, { lang: data.project.barLang, names: names, filters: $('uix-pick'), box: $('main').lastElementChild });
    look.foot($('foot'), data.project);
    window.UIXPANEL.draw();
    look.layAll(document);
    stick();
  }
  function stick() {
    var high = $('wb').getBoundingClientRect().height, on = window.innerWidth > 640 && high < window.innerHeight * 0.26;
    $('wb').toggleAttribute('data-stick', on);
    root.style.setProperty('--_bar', (on ? Math.round(high) : 0) + 'px');
  }
  window.UIXHOST = { get data() { return data; }, tool: tool, setTool: setTool, toolTheme: toolTheme, bar: bar, nice: nice, print: function () { window.print(); },
    statusOf: function (one) { return { effective: one.effective || 'todo', stale: one.stale }; },
    statusLabel: function (one) { return bar('status.' + one.effective); } };
  adopt();
  draw();
  /* With ?review=1 this page is measured like a board, and what was found stands at its end. */
  if (/[?&]review=1/.test(location.search)) setTimeout(function () {
    var hand = matchMedia('(pointer:coarse)').matches, found = UIXCHECK.measure({ device: { touch: hand, touchMin: hand ? 44 : 24 } }, true).issues;
    $('foot').before(el('details', { id: 'uix-found', open: found.length > 0, 'data-review': true }, [el('summary', { text: 'Self-check: ' + found.length })].concat(found.map(function (one) { return el('p', { dir: 'ltr', text: one.kind + ' | ' + one.sel + ' | ' + one.msg }); }))));
  }, 700);
  window.addEventListener('resize', stick);
  if (dark.addEventListener) dark.addEventListener('change', function () { if (!tool.theme) root.setAttribute('data-ui', toolTheme()); });
})();
