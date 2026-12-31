/* A page of the start of a project. Plain DOM only, so no text of the project can become markup. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); }, root = document.documentElement, look = window.UIXLOOK, el = look.el;
  var data = JSON.parse($('doc-data').textContent), row = data.row;
  var WORDS = {
    en: { home: 'All boards', theme: 'Theme', light: 'Light', dark: 'Dark', all: 'All', clear: 'Clear', show: 'Show only', shown: '{n} of {m}', powered: 'Powered by', unknown: 'Not known yet', unsure: 'Not sure', open: 'Not answered', proposed: 'Waiting for your answer',
      st: { todo: 'Not started', wip: 'Draft', proposed: 'Waiting for your answer', approved: 'Approved', stale: 'Needs review' } },
    ar: { home: 'كل اللوحات', theme: 'المظهر', light: 'فاتح', dark: 'داكن', all: 'الكل', clear: 'مسح', show: 'عرض', shown: '{n} من {m}', powered: 'صُنع بواسطة', unknown: 'لا نعرفه بعد', unsure: 'غير متأكدين', open: 'بلا جواب', proposed: 'تنتظر جوابك',
      st: { todo: 'لم تبدأ', wip: 'مسودة', proposed: 'تنتظر جوابك', approved: 'معتمدة', stale: 'تحتاج مراجعة' } }
  }, w = WORDS[data.lang];

  function nice(text) {
    var at = new Date(String(text).length === 10 ? text + 'T00:00:00' : text);
    if (!text || isNaN(at)) return String(text || '');
    var day = new Intl.DateTimeFormat('en-GB').format(at);
    return String(text).length === 10 ? day : day + ' ' + new Intl.DateTimeFormat(data.lang === 'ar' ? 'ar-u-nu-latn' : 'en-US', { hour: 'numeric', minute: '2-digit' }).format(at);
  }
  /* A name between ` marks is a name of the code. */
  function words(text, tag) {
    return el(tag || 'span', { dir: 'auto' }, String(text).split(/`([^`]+)`/).map(function (part, i) { return i % 2 ? el('code', { class: 'uix-in', dir: 'ltr', text: part }) : part; }));
  }
  function codes(list) { return [].concat(list || []).filter(Boolean).map(function (one) { return el('span', { class: 'uix-code', dir: 'ltr' }, [/^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(one) ? el('i', { class: 'uix-dot', 'aria-hidden': 'true', style: 'background:' + one }) : null, one]); }); }
  function tag(name) { return name ? el('span', { class: 'uix-st', 'data-st': 'proposed', text: w[name] || name }) : null; }
  function cell(one) {
    if (typeof one === 'string') return [words(one)];
    if (one.links) return one.links.map(function (link) { return el('span', { class: 'uix-line' }, cell(link)); });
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
    img.src = one.uri;
    return el('figure', { class: 'uix-photo' }, [el('div', {}, [img].concat((one.marks || []).map(function (mark, at) {
      return el('b', { 'data-n': at + 1, 'data-sure': mark.sure, dir: 'ltr', text: at + 1, style: 'left:' + Number(mark.box[0]) + '%;top:' + Number(mark.box[1]) + '%;width:' + Number(mark.box[2]) + '%;height:' + Number(mark.box[3]) + '%' });
    })))]);
  }
  function point(event) {
    var item = event.target.closest('[data-part-n]'), box = event.currentTarget;
    Array.prototype.forEach.call(box.querySelectorAll('.uix-photo b'), function (mark) { mark.toggleAttribute('data-on', Boolean(item) && event.type !== 'pointerleave' && mark.dataset.n === item.dataset.partN); });
  }
  function inside(one) { return el('iframe', { title: one.title, sandbox: 'allow-scripts', srcdoc: one.frame }); }
  function section(one) {
    var wide = !one.items || one.items.length > 5 || Boolean(one.picture);
    var frame = one.frame ? inside(one) : null;
    if (one.compare) {
      return el('section', { class: 'uix-sec', id: 's-' + one.id, 'data-wide': true }, [el('header', {}, [el('div', {}, [words(one.title, 'h2'), one.note ? words(one.note, 'p') : null])]),
        el('div', { class: 'uix-compare', 'data-narrow': Boolean(one.narrow), 'data-pairs': Boolean(one.pairs) }, one.compare.map(function (each) {
          return el('article', { 'data-taken': Boolean(each.taken) }, [el('h3', {}, [each.title, each.taken ? el('em', { text: each.taken }) : null]), each.note ? words(each.note, 'p') : null, each.picture ? picture(each.picture) : inside(each)]);
        })), one.table ? table(one.table) : null]);
    }
    if (one.picture) {
      var list = one.items && one.items.length ? el('ol', { class: 'uix-lines uix-read' }, one.items.map(function (item, at) { return el('li', { 'data-part-n': at + 1, tabindex: 0 }, [el('i', { text: at + 1 }), el('div', {}, [words(item.text, 'b'), item.tag ? ' ' : null, tag(item.tag), item.note ? words(item.note, 'p') : null, item.ask ? el('p', { class: 'uix-ask', text: item.ask }) : null])]); })) : null;
      var both = el('div', { class: 'uix-beside', }, [picture(one.picture), list]);
      ['pointerover', 'pointerleave', 'focusin'].forEach(function (name) { if (list) both.addEventListener(name, point); });
      return el('section', { class: 'uix-sec', id: 's-' + one.id, 'data-wide': true }, [el('header', {}, [el('div', {}, [words(one.title, 'h2'), one.note ? words(one.note, 'p') : null])]), both, one.table ? table(one.table) : null]);
    }
    return el('section', { class: 'uix-sec', id: 's-' + one.id, 'data-wide': wide }, [one.plain ? null : el('header', {}, [el('div', {}, [words(one.title, 'h2'), one.note ? words(one.note, 'p') : null])]),
      one.text ? el('p', { class: 'uix-none', text: one.text }) : null,
      one.items ? el('ul', { class: 'uix-lines' }, one.items.map(function (item) { return el('li', {}, [words(item.text), item.tag ? ' ' : null, tag(item.tag)].concat(codes(item.code))); })) : null,
      one.cards ? el('div', { class: 'uix-cards' }, one.cards.map(card)) : null, one.table ? table(one.table) : null, frame]);
  }

  /* The language of the page is fixed, its look is the one chosen in the settings of the boards. */
  var KEY = 'uixmap:' + data.id + ':boards', saved = {}, theme = null;
  try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; theme = saved.theme; } catch (error) { /* the system decides */ }
  if (theme !== 'light' && theme !== 'dark') theme = window.matchMedia && matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light';
  function themes() {
    var seg = el('div', { class: 'seg' }, ['light', 'dark'].map(function (name) {
      var one = el('button', { type: 'button', 'data-name': name, text: w[name] });
      one.addEventListener('click', function () { theme = name; try { saved.theme = name; localStorage.setItem(KEY, JSON.stringify(saved)); } catch (error) { /* only this visit */ } paint(); });
      return one;
    }));
    function paint() {
      root.setAttribute('data-ui', theme);
      Array.prototype.forEach.call(seg.children, function (one) { one.setAttribute('aria-pressed', String(one.dataset.name === theme)); });
    }
    paint();
    return el('div', { class: 'grp uix-look', role: 'group', 'aria-label': w.theme }, [el('span', { text: w.theme }), seg]);
  }

  root.lang = data.lang; root.dir = data.dir;
  document.title = row.title + ' · ' + data.name;
  $('top').replaceChildren(look.lead({ wide: data.wide[saved.lang] || data.wide[data.lang], title: row.title, mark: w.st[row.effective] ? look.mark(row.effective) : null, back: ['index.html', w.home], gear: themes() }));
  var boxes = data.sections.map(section), chosen = [];
  $('main').replaceChildren(look.head({ part: 'start', title: row.title, line: row.line, facts: w.st[row.effective] ? [el('b', { text: w.st[row.effective] }), row.at ? el('time', { datetime: row.at, text: nice(row.at) }) : null] : null, figures: data.figures }), el('div', { class: 'uix-doc-row' }, boxes));
  /* Two short lists beside each other. One that is left alone takes the whole line, so no side stays empty. */
  function pair(shown) {
    var side = 0;
    shown.forEach(function (box, i) {
      var one = data.sections[boxes.indexOf(box)], full = !one.items || one.items.length > 5 || Boolean(one.picture), next = shown[i + 1], after = next && data.sections[boxes.indexOf(next)];
      side = full ? 0 : side + 1;
      var alone = side === 1 && (!next || !after.items || after.items.length > 5 || Boolean(after.picture));
      box.toggleAttribute('data-wide', full || alone);
      if (alone || side === 2) side = 0;
    });
  }
  if (boxes.length > 2) {
    $('ctl').replaceChildren(look.chips(data.sections.map(function (one) { return { id: one.id, label: one.title, n: (one.items || one.cards || (one.table || {}).rows || []).length || undefined }; }),
      { all: w.all, clear: w.clear, name: w.show, count: function (n, m) { return w.shown.replace('{n}', n).replace('{m}', m); } }, chosen, function () {
        boxes.forEach(function (box, i) { box.hidden = chosen.length > 0 && chosen.indexOf(data.sections[i].id) === -1; });
        var shown = boxes.filter(function (box) { return !box.hidden; });
        pair(shown);
        look.layAll(document);
        return [shown.length, boxes.length];
      }));
  } else { $('ctl').hidden = true; pair(boxes); }
  $('foot').replaceChildren(el('p', {}, [el('i', { class: 'uix-mapmark', 'aria-hidden': 'true' }), w.powered + ' ', el('a', { href: 'https://uixmap.com/', target: '_blank', rel: 'noopener', dir: 'ltr', text: 'UIX-Map' })]));
  function stick() {
    var high = $('wb').getBoundingClientRect().height, on = window.innerWidth > 1000 && high < window.innerHeight * 0.26;
    $('wb').toggleAttribute('data-stick', on);
    root.style.setProperty('--_bar', (on ? Math.round(high) : 0) + 'px');
  }
  look.layAll(document);
  stick();
  window.addEventListener('resize', stick);
})();
