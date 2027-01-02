/* UIX-Map panel: the settings of the reader, the list of all boards, and what the list and the map share. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var look = window.UIXLOOK, el = look.el, icon = look.icon;
  var STATUSES = ['proposed', 'stale', 'wip', 'approved', 'info', 'todo', 'retired'], PARTS = ['start', 'identity', 'shared', 'pages'];
  var WORDS = {
    en: { title: 'Board settings', close: 'Close', lead: 'They apply to every board and are kept. They never change your design.', boards: 'The boards', lang: 'Language', theme: 'Theme',
      light: 'Light', dark: 'Dark', devices: 'Devices', devicesLead: 'Their order, and the model every board starts with. Drag by the dots or anywhere on the row, or use the arrows.',
      lands: 'Lands here', drag: 'Drag to its place', up: 'Move up', down: 'Move down', model: 'Default model', restore: 'Restore the order and models', moved: '{a} is now number {n}',
      start: 'Start', identity: 'Identity', shared: 'Shared parts', pages: 'Pages', all: 'All', clear: 'Clear choice', shown: '{n} of {m}', every: 'All boards are showing',
      statuses: 'Choose the statuses to show', state: 'Status', find: 'Find a board by name or number', none: 'No board has this name or status.', of: '{n} of {m}', approved: '{n} of {m} approved', menu: 'All boards', notStarted: 'Nothing is drawn yet' },
    ar: { title: 'إعدادات اللوحات', close: 'أغلق', lead: 'تنطبق على كل اللوحات وتبقى محفوظة، ولا تغير تصميمك أبدا.', boards: 'اللوحات', lang: 'اللغة', theme: 'المظهر',
      light: 'فاتح', dark: 'داكن', devices: 'الأجهزة', devicesLead: 'ترتيبها، والجهاز الذي تبدأ به كل لوحة. اسحب من النقاط أو من أي مكان في السطر، أو استعمل الأسهم.',
      lands: 'ينزل هنا', drag: 'اسحبه إلى مكانه', up: 'قدّم', down: 'أخّر', model: 'الجهاز الافتراضي', restore: 'أعد الترتيب والأجهزة الأصلية', moved: 'الترتيب الجديد: {a} رقم {n}',
      start: 'البداية', identity: 'الهوية', shared: 'الأجزاء المشتركة', pages: 'الصفحات', all: 'الكل', clear: 'امسح الاختيار', shown: 'المعروض {n} من {m}', every: 'كل اللوحات معروضة',
      statuses: 'اختر الحالات التي تظهر', state: 'الحالة', find: 'ابحث عن لوحة بالاسم أو الرقم', none: 'لا توجد لوحة بهذا الاسم أو بهذه الحالة.', of: '{n} من {m}', approved: 'اعتُمد {n} من {m}', menu: 'كل اللوحات', notStarted: 'لم يُرسم شيء بعد' }
  };
  function host() { return window.UIXHOST; }
  function data() { return host().data; }
  function w(key, vars) {
    var words = WORDS[data().project.barLang] || WORDS.en;
    return String(words[key]).replace(/\{(\w)\}/g, function (all, name) { return vars[name]; });
  }

  /* ---------------------------------------------------------------- the boards, for the list and for the map */

  function status(board) { return host().statusOf(board).effective; }
  function statusChip(board) { return el('span', { class: 'uix-st', 'data-st': status(board), text: host().statusLabel(host().statusOf(board)) }); }
  /* What waits for a yes, or has one. A page that is only read is on every list, and is counted nowhere as open. */
  function asked(list) { return list.filter(function (one) { return status(one) !== 'info'; }); }
  /* [{part, id, title, boards}]: the four parts of the map, the pages by interface, every board by its number, which the build gave in this order. */
  function groups(list) {
    var found = {}, order = [];
    list.slice().sort(function (a, b) { return a.step - b.step; }).forEach(function (board) {
      var part = look.partOf(board), id = part === 'pages' ? 'pages-' + board.interface : part;
      if (!found[id]) {
        found[id] = { part: part, id: id, title: part === 'pages' ? board.interfaceName || board.interface : w(part), boards: [] };
        order.push(found[id]);
      }
      found[id].boards.push(board);
    });
    return order.sort(function (a, b) { return PARTS.indexOf(a.part) - PARTS.indexOf(b.part); });
  }
  /* The same letter in its different forms is one letter for the search. */
  function flat(text) {
    return String(text).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f\u064b-\u0655\u0640]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ة/g, 'ه').replace(/[ىی]/g, 'ي').replace(/ک/g, 'ك');
  }
  function hit(board, text) {
    var names = [board.step, board.title, board.id, board.interfaceName, board.line, board.purpose].concat(Object.keys(board.titles || {}).map(function (lang) { return board.titles[lang]; }));
    var hay = flat(names.filter(Boolean).join(' '));
    return flat(text).split(/\s+/).every(function (one) { return hay.indexOf(one) !== -1 || /^0\d+$/.test(one) && String(Number(one)) === String(board.step); });
  }
  /* Search and statuses in one row, over the given boards or all of them. draw(groups) gets what is left; it is called again on every change. */
  function finder(state, draw, given) {
    var boards = given || (data().nav || {}).boards || [], input = el('input', { type: 'search', placeholder: w('find'), 'aria-label': w('find'), autocomplete: 'off', spellcheck: 'false' });
    input.value = state.text;
    var rows = STATUSES.map(function (id) { return { id: id, st: id, label: host().bar('status.' + id), n: boards.filter(function (one) { return status(one) === id; }).length }; });
    rows = rows.filter(function (row) { return row.n; });
    var run = function () {
      var left = boards.filter(function (one) { return (!state.on.length || state.on.indexOf(status(one)) !== -1) && (!state.text.trim() || hit(one, state.text.trim())); });
      draw(groups(left));
      return [left.length, boards.length];
    };
    var bar = look.chips(rows, { key: state === list ? 'menu' : 'index', pin: state === list ? null : 'pin', all: w('all'), clear: w('clear'), name: w('statuses'), short: w('state'), count: function (n, m) { return n === m ? w('every') : w('shown', { n: n, m: m }); } }, state.on, run);
    input.addEventListener('input', function () { state.text = input.value; bar.redraw(); });
    return el('div', { class: 'uix-find' }, [el('label', { class: 'uix-q' }, [icon('search'), input]), bar]);
  }

  /* ---------------------------------------------------------------- the list under the arrow */

  var list = { open: false, text: '', on: [] };
  /* The number stands in a circle, and the circle is the status: a colour and a form of its own, so it can be told without the colour.
     The word is there for a screen reader and on hover, and once for all in the key under the list. */
  /* The arrow never stands alone on a line: it stays with the last word. */
  function tail(title) {
    var at = title.lastIndexOf(' ') + 1;
    return [title.slice(0, at), el('span', { class: 'uix-tail' }, [title.slice(at), icon('next')])];
  }
  function row(board) {
    var now = status(board), word = host().bar('status.' + now), parts = [look.mark(now, board.step),
      el('b', { dir: 'auto' }, now === 'todo' ? [board.title] : tail(board.title)), el('span', { class: 'uix-vh', text: word }), board.at && now !== 'todo' ? el('time', { datetime: board.at, text: host().nice(board.at) }) : ''];
    if (now === 'todo') return el('div', { class: 'uix-row', title: word }, parts);
    return el('a', { class: 'uix-row', title: word, href: board.file, 'aria-current': board.current ? 'page' : null }, parts);
  }
  /* A group is one box and never splits. Its name and what is approved in it stand in the border, as in the groups of the header. */
  function section(group, all) {
    var whole = all.filter(function (one) { return one.id === group.id; })[0].boards, need = asked(whole), done = need.filter(function (one) { return status(one) === 'approved'; }).length;
    return el('section', { 'data-part': group.part }, [el('h3', {}, [el('span', { dir: 'auto', title: group.title, text: group.title }), !need.length ? null : el('small', { title: w('approved', { n: done, m: need.length }) }, [icon('check'), el('bdi', { dir: 'ltr', 'aria-hidden': 'true', text: done + '/' + need.length }), el('span', { class: 'uix-vh', text: w('approved', { n: done, m: need.length }) })])]),
      el('div', {}, group.boards.map(row))]);
  }
  /* The boxes fill the columns in their order, and the columns are as short as they can be. */
  function columns(box, shown) {
    if (!shown.length) { box.replaceChildren(el('p', { class: 'uix-none', text: w('none') })); return; }
    var all = groups((data().nav || {}).boards || []), wide = box.clientWidth, n = Math.min(shown.length, Math.max(1, Math.floor((wide + 12) / ((window.innerWidth <= 760 ? 155 : 168) + 12)))), space = 20;
    var boxes = shown.map(function (group) { return section(group, all); }), grid = el('div', { class: 'uix-cols', style: '--_n:' + n }, [el('div', {}, boxes)]);
    box.replaceChildren(grid, el('ul', { class: 'uix-key' }, STATUSES.filter(function (id) { return all.some(function (group) { return group.boards.some(function (one) { return status(one) === id; }); }); }).map(function (id) {
      return el('li', {}, [look.mark(id), host().bar('status.' + id)]);
    })));
    var high = boxes.map(function (one) { return one.getBoundingClientRect().height; }), limit = Math.max.apply(null, high);
    var fit = function () {
      var out = [[]], y = 0;
      boxes.forEach(function (one, i) {
        if (y && y + space + high[i] > limit) { out.push([]); y = 0; }
        y += (y ? space : 0) + high[i];
        out[out.length - 1].push(one);
      });
      return out;
    };
    while (fit().length > n) limit += 8;
    var ready = fit();
    grid.style.setProperty('--_n', ready.length);
    grid.replaceChildren.apply(grid, ready.map(function (column) { return el('div', {}, column); }));
  }
  /* Under the whole header where the header stays in sight. Where it does not, or takes half the window, under the button, and at the top of the window once the button has left it. */
  function place() {
    var menu = $('uix-menu'), wrap = $('wb'), low = wrap.getBoundingClientRect().bottom, fits = wrap.hasAttribute('data-stick') && low < window.innerHeight / 2;
    var top = Math.max(8, Math.round((fits ? low : $('uix-more').getBoundingClientRect().bottom) + 6));
    menu.style.insetBlockStart = top + 'px';
    menu.style.maxBlockSize = 'calc(100dvh - ' + (top + 12) + 'px)';
  }
  function drawList() {
    var menu = $('uix-menu'), button = $('uix-more');
    menu.hidden = !list.open;
    menu.setAttribute('aria-label', w('menu'));
    if (button) button.setAttribute('aria-expanded', String(list.open));
    if (!list.open) { menu.replaceChildren(); return; }
    var body = el('div'), last = [];
    place();
    menu.replaceChildren(finder(list, function (shown) { last = shown; if (body.isConnected) columns(body, shown); }), body);
    columns(body, last);
  }
  function openList(on) {
    if (list.open === on) return;
    list.open = on;
    list.text = '';
    list.on.length = 0;
    if (on) openPanel(false);
    drawList();
    var to = on ? $('uix-menu').querySelector('input') : $('uix-more');
    if (to) to.focus({ preventScroll: true });
  }

  /* ---------------------------------------------------------------- settings */

  var opened = false;
  function choice(key, label, items, current) {
    return el('div', { class: 'uix-pair', role: 'group', 'aria-label': label }, [el('b', { 'aria-hidden': 'true', text: label }), el('div', {}, items.map(function (one) {
      return el('button', { type: 'button', 'data-set': key, 'data-k': 'set-' + key, 'data-v': one[0], lang: key === 'lang' ? one[0] : null, 'aria-pressed': String(one[0] === current) }, [one[2] ? icon(one[2]) : null, one[1]]);
    }))]);
  }
  function devices() {
    var order = host().tool.order, all = data().devices || [], place = function (one) { var at = order.indexOf(one.id); return at === -1 ? 1000 + all.indexOf(one) : at; };
    return all.slice().sort(function (a, b) { return place(a) - place(b); });
  }
  function deviceRow(device, at, all) {
    var models = window.UIXDEVICES.modelsOf(device), chosen = host().tool.models[device.id] || models[0].name;
    var step = function (way, name, off) {
      return el('button', { type: 'button', 'data-move': way, 'data-k': 'move' + way, 'data-v': device.id, disabled: off, 'aria-label': name + ' ' + device.label, title: name }, [icon(way < 0 ? 'up' : 'down')]);
    };
    return el('li', { 'data-dv': device.id }, [el('span', { class: 'uix-grip', title: w('drag'), 'aria-hidden': 'true' }), el('i', { text: at + 1 }), el('b', { dir: 'auto', text: device.label }),
      el('span', { class: 'uix-move' }, [step(-1, w('up'), !at), step(1, w('down'), at === all.length - 1)]),
      el('span', { class: 'uix-pick' }, [el('select', { 'data-default': device.id, 'data-k': 'default', 'data-v': device.id, 'aria-label': w('model') + ': ' + device.label }, models.map(function (one) {
        return el('option', { value: one.name, selected: one.name === chosen, text: one.name + ' (' + one.w + ' × ' + one.h + ')' });
      })), icon('down')])]);
  }
  function drawPanel() {
    var box = $('uix-set'), tool = host().tool, project = data().project, first = data().first || project.barLang, list = devices(), scroll = box.scrollTop;
    var bars = data().bars || {}, langs = Object.keys(bars).concat(bars[first] ? [] : [first]).map(function (id) {
      var name = id;
      try { name = new Intl.DisplayNames([id], { type: 'language' }).of(id); } catch (error) { /* The code is its name. */ }
      return [id, name.charAt(0).toUpperCase() + name.slice(1)];
    });
    box.setAttribute('aria-label', w('title'));
    box.replaceChildren(
      el('header', {}, [el('h2', { text: w('title') }), el('button', { type: 'button', id: 'uix-set-x', 'aria-label': w('close'), title: w('close') }, [icon('close')]), el('p', { text: w('lead') })]),
      el('section', {}, [el('h3', { text: w('boards') }), langs.length > 1 ? choice('lang', w('lang'), langs, project.barLang) : null,
        choice('theme', w('theme'), [['light', w('light'), 'sun'], ['dark', w('dark'), 'moon']], host().toolTheme())]),
      list.length ? el('section', {}, [el('h3', { text: w('devices') }), el('p', { text: w('devicesLead') }), el('ol', { class: 'uix-order', 'data-land': w('lands') }, list.map(deviceRow))]) : '',
      el('footer', {}, [list.length ? el('button', { type: 'button', 'data-restore': true, id: 'uix-restore', text: w('restore') }) : null, el('button', { type: 'button', 'data-print': true, id: 'uix-print', text: host().bar('print') })]));
    box.scrollTop = scroll;
    look.from(box, $('uix-gear'));
    box.inert = !opened;
    box.toggleAttribute('data-on', opened);
    if ($('uix-gear')) $('uix-gear').setAttribute('aria-expanded', String(opened));
  }
  function openPanel(on) {
    if (opened === on) return;
    opened = on;
    if (on) openList(false);
    drawPanel();
    $(on ? 'uix-set-x' : 'uix-gear').focus({ preventScroll: true });
  }
  /* Boards of another interface may have other devices. They keep their places in the saved order. */
  function move(id, to) {
    var mine = devices().map(function (one) { return one.id; }).filter(function (one) { return one !== id; });
    mine.splice(to, 0, id);
    var saved = host().tool.order.slice(), at = 0;
    mine.forEach(function (one) { if (saved.indexOf(one) === -1) saved.push(one); });
    host().setTool('order', saved.map(function (one) { return mine.indexOf(one) === -1 ? one : mine[at++]; }));
    var name = devices().filter(function (one) { return one.id === id; })[0].label;
    look.notice(w('moved', { a: name, n: to + 1 }), w('close'), 'order-' + id);
  }

  /* Drag a row to its place. The row follows the pointer, the others make room, and a dashed place shows where it lands.
     It works by pointer and not by the drag of the browser, so a finger can do it too. */
  var held = null;
  function release(keep) {
    if (!held) return;
    var now = held;
    held = null;
    if (!now.on) return;
    now.box.removeAttribute('data-drag');
    now.rows.forEach(function (one) { one.style.transform = ''; one.removeAttribute('data-held'); });
    if (!keep || now.to === now.from) return;
    move(now.id, now.to);
    var landed = $('uix-set').querySelector('[data-dv="' + CSS.escape(now.id) + '"]');
    landed.setAttribute('data-landed', '');
    setTimeout(function () { landed.removeAttribute('data-landed'); }, 900);
  }
  function dragStart(event) {
    var item = event.target.closest && event.target.closest('.uix-order li');
    if (!item || event.button || event.target.closest('button,select') || (event.pointerType !== 'mouse' && !event.target.closest('.uix-grip'))) return;
    event.preventDefault();
    var rows = Array.prototype.slice.call(item.parentElement.children), at = rows.indexOf(item);
    held = { box: item.parentElement, item: item, rows: rows, id: item.dataset.dv, y: event.clientY, scroll: $('uix-set').scrollTop, from: at, to: at, pointer: event.pointerId,
      size: rows.map(function (one) { return { top: one.offsetTop, high: one.offsetHeight }; }) };
    try { item.setPointerCapture(event.pointerId); } catch (error) { /* The document hears the moves as well. */ }
  }
  function dragMove(event) {
    if (!held || event.pointerId !== held.pointer) return;
    var panel = $('uix-set'), edge = panel.getBoundingClientRect(), d = held;
    if (d.on && event.clientY < edge.top + 60) panel.scrollTop -= 10;
    if (d.on && event.clientY > edge.bottom - 60) panel.scrollTop += 10;
    var y = event.clientY - d.y + panel.scrollTop - d.scroll;
    if (!d.on) {
      if (Math.abs(y) < 5 || d.rows.length < 2) return;
      d.on = true;
      d.item.setAttribute('data-held', '');
      d.box.setAttribute('data-drag', '');
    }
    var gap = d.size[1].top - d.size[0].top - d.size[0].high, step = d.size[d.from].high + gap, middle = d.size[d.from].top + y + d.size[d.from].high / 2;
    d.to = d.size.reduce(function (n, one, i) { return i === d.from ? n : n + (middle > one.top + one.high / 2 + (i > d.from ? -step / 2 : step / 2) ? 1 : 0); }, 0);
    d.rows.forEach(function (one, i) {
      var by = i === d.from ? y : i > d.from && i <= d.to ? -step : i < d.from && i >= d.to ? step : 0;
      one.style.transform = by ? 'translateY(' + by + 'px)' : '';
    });
    var land = d.to <= d.from ? d.size[d.to].top : d.size[d.to].top + d.size[d.to].high - d.size[d.from].high;
    d.box.style.setProperty('--_y', land + 'px');
    d.box.style.setProperty('--_h', d.size[d.from].high + 'px');
  }
  ['scroll', 'resize'].forEach(function (name) { window.addEventListener(name, function () { if (list.open) place(); }, { passive: true }); });
  document.addEventListener('pointerdown', dragStart);
  document.addEventListener('pointermove', dragMove);
  document.addEventListener('pointerup', function (event) { if (held && event.pointerId === held.pointer) release(true); });
  document.addEventListener('pointercancel', function () { release(false); });

  document.addEventListener('click', function (event) {
    var button = event.target.closest('button');
    if (list.open && !event.target.closest('#uix-menu,#uix-more') && event.target.isConnected) openList(false);
    if (!button) return;
    if (button.id === 'uix-gear') openPanel(!opened);
    else if (button.id === 'uix-more') openList(!list.open);
    else if (button.id === 'uix-set-x') openPanel(false);
    else if (button.dataset.set) host().setTool(button.dataset.set, button.dataset.v);
    else if (button.dataset.move) move(button.dataset.v, devices().map(function (one) { return one.id; }).indexOf(button.dataset.v) + Number(button.dataset.move));
    else if (button.hasAttribute('data-restore')) { host().setTool('order', []); host().setTool('models', {}); }
    else if (button.hasAttribute('data-print')) { openPanel(false); host().print(); }
  });
  document.addEventListener('change', function (event) {
    var id = event.target.dataset && event.target.dataset.default;
    if (!id) return;
    var models = Object.assign({}, host().tool.models);
    models[id] = event.target.value;
    host().setTool('models', models);
  });
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape' || !(held && held.on || list.open || opened)) return;
    event.stopImmediatePropagation();
    if (held && held.on) release(false); else if (list.open) openList(false); else openPanel(false);
  }, true);
  window.addEventListener('resize', function () { if (list.open) drawList(); });

  window.UIXPANEL = { draw: function () { drawPanel(); if (list.open) drawList(); }, open: function () { return opened || list.open; }, finder: finder, groups: groups, asked: asked, status: status, statusChip: statusChip, word: w };
})();
