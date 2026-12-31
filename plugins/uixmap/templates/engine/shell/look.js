/* UIX-Map look: icons, page head, filter chips and the card layout. Used by the board page, and by the pages that UIX-Map
   draws inside a frame. Everything here is plain DOM, so no text can become markup. */
(function () {
  'use strict';

  var ICONS = {
    cards: 'M5 4h14a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM5 14h14a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2z', compact: 'M3 5h7M14 5h7M3 12h7M14 12h7M3 19h7M14 19h7', table: 'M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM3 10h18M3 15h18M9 4v16',
    back: 'M19 12H5M11 6l-6 6 6 6', next: 'M9 6l6 6-6 6', down: 'M6 9l6 6 6-6', up: 'M6 15l6-6 6 6', close: 'M6 6l12 12M18 6L6 18',
    set: 'M4 7h9M17 7h3M4 17h3M11 17h9M13 5v4M7 15v4', sun: 'M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
    moon: 'M20 14A8 8 0 1110 4a6.5 6.5 0 0010 10z', turn: 'M4 4h9v7M4 4v9h5M11 13h9v7H11zM17 5a4 4 0 013 4', eye: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6z',
    search: 'M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l5 5', auto: 'M3 5h18v11H3zM9 20h6M12 16v4', check: 'M4 12.5l5 5L20 6.5', pen: 'M4 20l1-5L16 4l4 4L9 19zM13.5 6.5l4 4',
    grow: 'M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7', less: 'M5 12h14', more: 'M5 12h14M12 5v14',
    hand: 'M8 12.500V6a1.500 1.500 0 0 1 3 0v5V4.500a1.500 1.500 0 0 1 3 0V11V6a1.500 1.500 0 0 1 3 0v8.500a6.500 6.500 0 0 1-6.500 6.500c-3 0-4.500-1.500-6-4L4 13.500a1.500 1.500 0 0 1 2.500-1.500L8 14',
    keys: 'M3 6h18v12H3zM7 10h.01M12 10h.01M17 10h.01M8 14h8',
    copy: 'M9 8h9a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2zM4 16V5a2 2 0 0 1 2-2h9', get: 'M12 4v11M7 11l5 5 5-5M4 20h16',
    rule: 'M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01'
  };

  function el(tag, props, children) {
    var node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (name) {
      if (props[name] === null || props[name] === undefined || props[name] === false) return;
      if (name === 'text') node.textContent = props[name];
      else node.setAttribute(name, props[name] === true ? '' : props[name]);
    });
    (children || []).forEach(function (child) { if (child !== null && child !== undefined && child !== '' && child !== false) node.append(child); });
    return node;
  }
  /* Only fixed drawings go through here, never a text of a project. */
  function drawing(name, box, path) {
    var holder = document.createElement('template');
    holder.innerHTML = '<svg class="' + name + '" viewBox="' + box + '" aria-hidden="true"><path d="' + path + '"/></svg>';
    return holder.content.firstChild;
  }
  /* The mark of a status: a circle, or a pin on the map. The forms are in look.css. what: a number, an icon or nothing. */
  function mark(st, what, kind) {
    if (!kind) return el('i', { class: 'uix-ring', 'data-st': st, 'aria-hidden': what === undefined ? 'true' : null }, [what === undefined ? null : what.nodeType ? what : String(what)]);
    var pin = drawing('', '0 0 38 46', 'M19 1a17 17 0 0 0-17 17c0 12 17 27 17 27s17-15 17-27A17 17 0 0 0 19 1z'), inner = pin.firstChild.cloneNode();
    inner.setAttribute('transform', 'translate(19 19) scale(.77) translate(-19 -19)');
    pin.append(inner);
    return el('span', { class: 'uix-pin', 'data-st': st, 'data-small': what === undefined, 'aria-hidden': what === undefined ? 'true' : null }, [pin, what === undefined ? null : what.nodeType ? what : el('span', { text: what })]);
  }
  function icon(name) { var svg = drawing('uix-ic', '0 0 24 24', ICONS[name]); svg.setAttribute('data-ic', name); return svg; }
  /* One long wave on one sheet that folds with the map. There is a fold every 300: the sheet is near the reader at 0, 600 and 1200, and far at 300, 900 and 1500.
     A line slants with its side of the fold and shrinks with distance, so it runs on through every fold and bends there. With no start the sheet lies flat. */
  function wave(from, wide) {
    var start = from || 0, width = wide || 900, path = '';
    [[27, 13], [66, 12], [105, 13]].forEach(function (line) {
      for (var x = start - 20; x <= start + width + 20; x += 10) {
        var y = line[0] + line[1] * Math.cos((x - 95) * Math.PI / 187), far = 1 - Math.abs(((x / 300) % 2 + 2) % 2 - 1);
        if (from !== undefined) y = 65 + (y - 65) * (1 - 0.15 * far) + 42 * (far - 0.5);
        path += (x === start - 20 ? 'M' : 'L') + x + ' ' + y.toFixed(1);
      }
    });
    var svg = drawing('uix-wave', start + ' 0 ' + width + ' 130', path);
    svg.setAttribute('preserveAspectRatio', 'none');
    return svg;
  }

  /* The part of the map that a board belongs to. It gives the board its colour. The build says it for every board of the list. */
  function partOf(board) {
    if (board.part) return board.part;
    if (['start', 'questions', 'understanding', 'backend', 'flows'].indexOf(board.kind) !== -1) return 'start';
    if (board.kind === 'system' && /-components$/.test(board.id)) return 'shared';
    if (board.kind === 'brand' || board.kind === 'system') return 'identity';
    return String(board.id).split('/')[0] === 'shared' ? 'shared' : 'pages';
  }

  /* The first two boxes of every header, the same on every page: where the reader is, and the settings below it.
     {wide: names that set the width, title, mark, project: the page is the index, back: [address, word], more: {title, said}, gear} */
  function lead(given) {
    var words = el('span', { class: 'uix-name-w', 'data-wide': given.wide || null }, [el('span', {}, [given.mark, el(given.project ? 'b' : 'strong', { dir: 'auto', text: given.title })])]);
    var back = given.back ? el('a', { class: 'uix-home', href: given.back[0], 'aria-label': given.back[1], title: given.back[1] }, [icon('back')]) : null;
    var name = given.project ? el('h1', { class: 'uix-name', title: given.title }, [words]) : given.more ? el('button', { type: 'button', class: 'uix-more', id: 'uix-more', 'aria-expanded': 'false', 'aria-controls': 'uix-menu', title: given.more.title }, [words, el('span', { class: 'uix-vh', text: given.more.said }), icon('down')])
      : el('span', { class: 'uix-name', title: given.title }, [words]);
    return el('div', { class: 'uix-lead' }, [el('div', { class: 'uix-nav' }, [back, name]), given.gear]);
  }
  /* What stands at the same place on every page of UIX-Map, with its words. */
  var SAME = {
    en: { settings: 'Board settings', menu: 'Open the list of boards', nav: 'All boards', powered: 'Powered by', site: 'Website', library: 'Component library', style: 'Style of this project: {n}', foot: 'About UIX-Map', version: 'Version', next: 'Next board' },
    ar: { settings: 'إعدادات اللوحات', menu: 'افتح قائمة اللوحات', nav: 'كل اللوحات', powered: 'صُنع بواسطة', site: 'الموقع', library: 'مكتبة المكونات', style: 'ستايل هذا المشروع: {n}', foot: 'عن UIX-Map', version: 'النسخة', next: 'اللوحة التالية' }
  };
  function same(lang) { return SAME[lang] || SAME.en; }
  function gear(lang) { return el('button', { type: 'button', class: 'uix-gear', id: 'uix-gear', 'aria-expanded': 'false', 'aria-controls': 'uix-set' }, [icon('set'), el('span', { text: same(lang).settings })]); }
  function foot(box, lang, style) {
    var w = same(lang), out = function (text, to) { return el('a', { href: 'https://uixmap.com/' + to, target: '_blank', rel: 'noopener', text: text }); };
    box.setAttribute('aria-label', w.foot);
    box.replaceChildren(el('p', {}, [el('i', { class: 'uix-mapmark', 'aria-hidden': 'true' }), w.powered + ' ', el('a', { href: 'https://uixmap.com/', target: '_blank', rel: 'noopener', dir: 'ltr', text: 'UIX-Map' })]),
      el('nav', {}, [out(w.site, ''), out(w.library, 'components/'), style ? el('span', { class: 'uix-quiet' }, [w.style.replace('{n}', function () { return style; })]) : null]));
  }
  /* The time as people write it: day and month, then the hour. The year only when it is another one. */
  function nice(text, lang) {
    var at = text && new Date(String(text).length === 10 ? text + 'T00:00' : text);
    if (!at || isNaN(at)) return text || '';
    var given = { day: 'numeric', month: 'numeric' };
    if (at.getFullYear() !== new Date().getFullYear()) given.year = 'numeric';
    var day = new Intl.DateTimeFormat('en-GB', given).format(at);
    if (String(text).length === 10) return day;
    return day + ' ' + new Intl.DateTimeFormat(lang === 'ar' ? 'ar-u-nu-latn' : 'en-US', { hour: 'numeric', minute: '2-digit' }).format(at);
  }
  /* A name that is written in two languages at once ("متجر | Store"): the part in this language. Any other name as it is. */
  function only(name, lang) {
    var parts = String(name).split(/\s*[|·]\s*|\s+\/\s+/).filter(Boolean), right = /^(ar|ckb|fa|ur)/.test(lang), mine = parts.filter(function (one) { return /[\u0600-\u06ff]/.test(one) === right; });
    return parts.length === 2 && mine.length === 1 ? mine[0] : name;
  }
  /* Every name in the language of the reader: the one written for it, else the part of the name that is in it. */
  function rename(value, lang) {
    if (!value || typeof value !== 'object') return;
    ['title', 'label', 'name', 'interfaceName', 'line', 'purpose'].forEach(function (key) {
      var own = value[key + 's'] && value[key + 's'][lang];
      if (typeof own === 'string' && own.trim()) value[key] = own;
      else if (typeof value[key] === 'string' && key !== 'line' && key !== 'purpose') value[key] = only(value[key], lang);
    });
    Object.keys(value).forEach(function (key) { rename(value[key], lang); });
  }
  /* The list of all boards: the pages of the start first. Two shared parts with one name say whose they are. */
  function gather(nav) {
    var all = (nav.first || []).concat(nav.boards || []);
    all.forEach(function (one) {
      if (one.part === 'shared' && all.some(function (two) { return two !== one && two.part === 'shared' && two.title === one.title; })) one.name = one.title + ' · ' + one.interfaceName;
    });
    all.forEach(function (one) { if (one.name) one.title = one.name; });
    nav.boards = all;
    return all;
  }
  /* The eight longest names, one below the other: the widest of them gives the box its width on every page. */
  function longest(names) { return names.map(String).sort(function (a, b) { return b.length - a.length; }).slice(0, 8).join('\n'); }

  /* head: {part, title, line, figures: [[number, word]], link: {file, over, title}} */
  function head(given) {
    return el('header', { class: 'uix-head', 'data-part': given.part }, [
      el('div', { class: 'uix-head-t' }, [wave(), el('h1', { dir: 'auto', text: given.title }), given.line ? el('p', { dir: 'auto', text: given.line }) : null, given.facts ? el('div', { class: 'uix-facts' }, given.facts) : null]),
      given.figures.length ? el('ul', { class: 'uix-head-n' }, given.figures.map(function (one) {
        var both = [el('b', { text: one[0] }), el('span', { text: one[1] })];
        return el('li', { class: 'uix-fold' }, one[2] ? [el('a', { href: one[2] }, both)] : both);
      })) : null,
      given.link ? el('a', { class: 'uix-head-l', href: given.link.file }, [el('span', {}, [el('small', { text: given.link.over }), el('b', { dir: 'auto', text: given.link.title })]), icon('next')]) : null
    ]);
  }

  /* A row of filters. rows: [{id, label, n, st}]. Nothing chosen means that everything is shown.
     words: {all, clear, name, count(shown, total)}. changed(chosen) returns [shown, total]. */
  function chips(rows, words, chosen, changed) {
    var said = el('span', { role: 'status' }), clear = el('button', { type: 'button', 'data-clear': true }, [icon('close'), words.clear]);
    var sum = rows.reduce(function (all, row) { return all === null || row.n === undefined ? null : all + Number(row.n); }, 0);
    var buttons = [el('button', { type: 'button', 'data-id': '' }, [words.all, sum === null ? null : el('small', { text: sum })])].concat(rows.map(function (row) {
      return el('button', { type: 'button', 'data-id': row.id, 'data-st': row.st }, [row.st ? mark(row.st, undefined, words.pin) : null, el('span', { dir: 'auto', text: row.label }), row.n === undefined ? null : el('small', { text: row.n })]);
    }));
    var box = el('div', { class: 'uix-chips', role: 'group', 'aria-label': words.name }, buttons.concat(el('p', {}, [said, clear])));
    var draw = function () {
      var now = changed(chosen);
      buttons.forEach(function (one) { one.setAttribute('aria-pressed', String(one.dataset.id ? chosen.indexOf(one.dataset.id) !== -1 : !chosen.length)); });
      clear.hidden = !chosen.length;
      said.textContent = chosen.length ? words.count(now[0], now[1]) : '';
    };
    box.addEventListener('click', function (event) {
      var one = event.target.closest('button');
      if (!one) return;
      var id = one.dataset.id, at = chosen.indexOf(id);
      if (!id) chosen.length = 0;
      else if (at === -1) chosen.push(id);
      else chosen.splice(at, 1);
      /* All of them one by one is the same as "All". */
      if (chosen.length === rows.length) chosen.length = 0;
      draw();
      if (!chosen.length && one === clear) buttons[0].focus();
    });
    box.redraw = draw;
    draw();
    return box;
  }

  /* Each card goes to the shortest column, and the last one of every column reaches the common end. The order in the page,
     for the keyboard and a screen reader, stays the written one. */
  var LEAST = 420, GAP = 16;
  function lay(box) {
    var wide = box.clientWidth, cards = Array.prototype.filter.call(box.children, function (one) { return !one.hidden; });
    if (!wide || !cards.length) return;
    var n = Math.max(1, Math.min(cards.length, Math.floor((wide + GAP) / (LEAST + GAP))));
    box.dataset.w = wide;
    box.toggleAttribute('data-one', cards.length === 1);
    box.style.gridTemplateColumns = 'repeat(' + n + ',minmax(0,1fr))';
    cards.forEach(function (one) { one.style.gridColumn = '1'; one.style.gridRow = 'auto / span 1'; one.style.alignSelf = 'start'; });
    var high = cards.map(function (one) { return Math.ceil(one.getBoundingClientRect().height); });
    var ends = [], last = [], at;
    for (at = 0; at < n; at += 1) ends.push(0);
    cards.forEach(function (one, i) {
      var column = ends.indexOf(Math.min.apply(null, ends));
      one.style.gridColumn = String(column + 1);
      one.style.gridRow = (ends[column] + 1) + ' / span ' + high[i];
      last[column] = [one, ends[column]];
      ends[column] += high[i] + GAP;
    });
    var end = Math.max.apply(null, ends) - GAP;
    last.forEach(function (one) { one[0].style.gridRow = (one[1] + 1) + ' / span ' + (end - one[1]); });
    cards.forEach(function (one) { one.style.alignSelf = 'stretch'; });
  }
  var watch = window.ResizeObserver && new ResizeObserver(function (list) {
    list.forEach(function (one) { if (one.target.clientWidth && Number(one.target.dataset.w) !== one.target.clientWidth) place(one.target); });
  });
  /* Rows of equal cards: as many columns as fit, or a few less when that leaves a smaller hole in the last row. */
  function even(box) {
    var n = box.children.length, wide = box.clientWidth, least = Number(box.dataset.even), gap = 12;
    if (!wide || !n) return;
    var most = Math.max(1, Math.floor((wide + gap) / (Math.min(least, wide) + gap))), best = Math.min(most, n), hole = 1e9, at;
    if (n > most) for (at = most; at >= Math.max(1, Math.ceil(most * 0.6)); at -= 1) { var left = (at - n % at) % at / at; if (left < hole) { hole = left; best = at; } }
    box.dataset.w = wide;
    box.style.gridTemplateColumns = 'repeat(' + best + ',minmax(0,1fr))';
  }
  function place(box) { if (box.dataset.even) even(box); else lay(box); }
  function layAll(root) {
    Array.prototype.forEach.call(root.querySelectorAll('.uix-cards,[data-even]'), function (box) { place(box); if (watch) watch.observe(box); });
  }

  /* Passing news of the board. One place for all of it: top centre, under the header. The new one stands first, three at most, and the oldest leaves.
     Each has a close button and leaves after 5 seconds. Its line shows the time left, and the time waits while someone points at the news, has the focus in it, or is in another tab.
     News with a key that is still there is told again in the same box, so moving one device five times is one message. */
  var news = null;
  function hold() {
    var wait = document.hidden || (window.matchMedia('(hover: hover)').matches && news.matches(':hover')) || news.matches(':focus-within');
    Array.prototype.forEach.call(news.children, function (one) { if (wait) one.life.pause(); else one.life.play(); });
  }
  function later() { setTimeout(hold, 0); }
  function drop(row) { row.life.onfinish = null; row.life.cancel(); row.remove(); }
  function shut(event) {
    var row = event.currentTarget.parentElement, next = row.nextElementSibling || row.previousElementSibling, back = row.back;
    event.stopPropagation();
    drop(row);
    if (next && !next.back) next.back = back;
    var goal = next ? next.querySelector('button') : back;
    if (goal && goal.isConnected) goal.focus({ preventScroll: true });
    later();
  }
  function notice(text, close, key) {
    if (!news) {
      news = document.getElementById('uix-say');
      ['pointerover', 'pointerout', 'focusin', 'focusout'].forEach(function (name) { news.addEventListener(name, later); });
      document.addEventListener('visibilitychange', hold);
    }
    var rows = Array.prototype.slice.call(news.children), old = key && rows.filter(function (one) { return one.dataset.key === key; })[0];
    if (old) { old.firstChild.textContent = text; old.life.currentTime = 0; return; }
    rows.slice(2).forEach(drop);
    var line = el('i', { 'aria-hidden': 'true' }), button = el('button', { type: 'button', 'aria-label': close, title: close }, [icon('close')]);
    var row = el('div', { 'data-key': key }, [el('p', { dir: 'auto', text: text }), button, line]);
    button.addEventListener('click', shut);
    row.addEventListener('focusin', function (event) { if (event.relatedTarget && !news.contains(event.relatedTarget)) row.back = event.relatedTarget; });
    row.life = line.animate([{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], { duration: 5000, fill: 'forwards' });
    row.life.onfinish = function () { drop(row); };
    news.prepend(row);
    hold();
  }

  /* A panel opens from the side where its button stands, in both directions of writing. The side changes at once, only the opening moves. */
  function from(panel, button) {
    if (!button) return;
    var box = button.getBoundingClientRect(), side = box.left + box.width / 2 < document.documentElement.clientWidth / 2 ? 'left' : 'right';
    if (panel.dataset.from === side) return;
    panel.dataset.from = side;
    panel.style.transition = 'none';
    panel.getBoundingClientRect();
    panel.style.transition = '';
  }

  window.UIXLOOK = { el: el, from: from, lead: lead, longest: longest, same: same, gear: gear, foot: foot, nice: nice, rename: rename, gather: gather, notice: notice, mark: mark, icon: icon, wave: wave, head: head, chips: chips, partOf: partOf, lay: lay, layAll: layAll };
})();
