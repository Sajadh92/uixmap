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
    one: 'M12 3.500a8.500 8.500 0 1 0 0 17a8.500 8.500 0 0 0 0-17zM12 10a2 2 0 1 0 0 4a2 2 0 0 0 0-4zM12 11.500a.5.5 0 1 0 0 1a.5.5 0 0 0 0-1z', many: 'M8 3.500h8a4.500 4.500 0 0 1 4.500 4.500v8a4.500 4.500 0 0 1-4.500 4.500H8a4.500 4.500 0 0 1-4.500-4.500V8A4.500 4.500 0 0 1 8 3.500zM8 12.300l2.800 2.800L16.200 9.400',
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
  /* The window of one side of the map on the roads. */
  function wave() {
    var svg = drawing('uix-wave', '0 0 900 130', 'M0 0');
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
    en: { settings: 'Board settings', menu: 'Open the list of boards', nav: 'All boards', powered: 'Powered by', site: 'Website', library: 'Component library', style: 'Design of {p}: “{n}”', styleFrom: 'Design of {p}: “{n}”, closest style: “{from}”', styleNear: 'Design of {p}, closest style: “{from}”', foot: 'About UIX-Map', version: 'Version', next: 'Next board', way: 'How this row chooses', one: 'One choice', many: 'Several choices' },
    ar: { settings: 'إعدادات اللوحات', menu: 'افتح قائمة اللوحات', nav: 'كل اللوحات', powered: 'صُنع بواسطة', site: 'الموقع', library: 'مكتبة المكونات', style: 'تصميم {p}: «{n}»', styleFrom: 'تصميم {p}: «{n}»، وأقرب ستايل له «{from}»', styleNear: 'تصميم {p}، وأقرب ستايل له «{from}»', foot: 'عن UIX-Map', version: 'النسخة', next: 'اللوحة التالية', way: 'طريقة الاختيار في هذا السطر', one: 'اختيار واحد', many: 'أكثر من اختيار' }
  };
  function same(lang) { return SAME[lang] || SAME.en; }
  function gear(lang) { return el('button', { type: 'button', class: 'uix-gear', id: 'uix-gear', 'aria-expanded': 'false', 'aria-controls': 'uix-set' }, [icon('set'), el('span', { text: same(lang).settings })]); }
  function foot(box, project) {
    var lang = project.barLang, style = project.style, w = same(lang), one = typeof style === 'string' ? { name: style } : style, out = function (text, to) { return el('a', { href: 'https://uixmap.com/' + to, target: '_blank', rel: 'noopener', text: text }); };
    box.setAttribute('aria-label', w.foot);
    box.toggleAttribute('data-framed', window.top !== window.self);      // a private page in Claude lays a round button over the corner at the right
    /* Three links, three places: the site, the library, and the style that is closest to the design of the product, which is named: the boards have a look of their own. A design with no library style behind it opens the board that shows it. */
    var named = one && one.name && (typeof one.name === 'string' ? one.name : one.name[lang] || one.name.en || one.name.ar), from = one && one.near && (one.from[lang] || one.from.en);
    var said = !named && !from ? '' : (!named ? w.styleNear : from ? w.styleFrom : w.style).replace(/\{(p|n|from)\}/g, function (all, key) { return key === 'p' ? project.name : key === 'n' ? named : from; });
    var mine = !said ? null : from ? out(said, '#/style/' + one.near) : one.page ? el('a', { href: one.page, text: said }) : el('span', { class: 'uix-quiet', text: said });
    box.replaceChildren(el('p', {}, [el('i', { class: 'uix-mapmark', 'aria-hidden': 'true' }), w.powered + ' ', el('a', { href: 'https://uixmap.com/', target: '_blank', rel: 'noopener', dir: 'ltr', text: 'UIX-Map' })]),
      el('nav', {}, [out(w.site, ''), out(w.library, '#/library'), mine]));
  }
  /* The time as people write it: day and month, then the hour. The year only when it is another one. */
  function nice(text, lang) {
    var at = text && new Date(String(text).length === 10 ? text + 'T00:00' : text);
    if (!at || isNaN(at)) return text || '';
    /* The month is a word: 02/01 is two different days to two readers. */
    var given = { day: 'numeric', month: 'short' };
    if (at.getFullYear() !== new Date().getFullYear()) given.year = 'numeric';
    var day = new Intl.DateTimeFormat(lang === 'ar' ? 'ar-IQ-u-nu-latn' : 'en-GB', given).format(at);
    if (String(text).length === 10) return day;
    return day + ' ' + new Intl.DateTimeFormat(lang === 'ar' ? 'ar-u-nu-latn' : 'en-US', { hour: 'numeric', minute: '2-digit' }).format(at);
  }
  /* A name that is written in two languages at once ("متجر | Store"): the part in this language. Any other name as it is. */
  function only(name, lang) {
    var parts = String(name).split(/\s*[|·]\s*|\s+\/\s+/).filter(Boolean), right = /^(ar|ckb|fa|ur)/.test(lang), mine = parts.filter(function (one) { return /[\u0600-\u06ff]/.test(one) === right; });
    return parts.length === 2 && mine.length === 1 ? mine[0] : name;
  }
  /* The words of the project in the language of the reader: data.words[language][text], written by the build (spoken.py has the same list). */
  var SILENT = /^(?:langs|values|strings|data|pages|bar|bars|frameDoc|uri|svg|logos?|fonts|report|warnings|native|wrong|right|word|file|path|url|id|key|endpoint|token|props|html|media|frame|en|ar)$/;
  function spoken(value, words) {
    if (!words || !value || typeof value !== 'object') return;
    Object.keys(value).forEach(function (key) {
      var one = value[key];
      if (SILENT.test(key) && !(/^(?:en|ar)$/.test(key) && one && typeof one === 'object' && !Array.isArray(one)) || (key === 'use' && 'word' in value)) return;
      if (typeof one === 'string') { if (Object.prototype.hasOwnProperty.call(words, one)) value[key] = words[one]; } else if ((key !== 'text' && key !== 'words') || Array.isArray(one)) spoken(one, words);
    });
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

  /* The four outer corners of every folded sheet, the map and the heads, are round, as in the logo and on uixmap.com (BD51). This is the only place of the numbers: a wide sheet, and one of 700 px or less. */
  function round(wide) { return wide > 700 ? 22 : 16; }
  /* The points of one corner, from the end side of it to the other. put gets how far in from the side and how far from the top or bottom, in px. */
  function corner(wide, put, back) { var much = round(wide); for (var n = 0; n <= 5; n += 1) { var t = (back ? 5 - n : n) / 5; put(+(much * t * t).toFixed(2), +(much * (1 - t) * (1 - t)).toFixed(2)); } }

  var creased = 0, SPACE = drawing('uix-ic', '0 0 1 1', 'M0 0').namespaceURI;
  function make(name, given, to) { var node = document.createElementNS(SPACE, name); Object.keys(given).forEach(function (one) { node.setAttribute(one, given[one]); }); if (to) to.append(node); return node; }
  /* A road stops before a word and goes on behind it, as on a printed map. words: what is read; at: the corner of the sheet. Gives back the mask for the roads. */
  function quiet(defs, id, words, at) {
    var blur = make('filter', { id: id + '-b', x: '-20%', y: '-20%', width: '140%', height: '140%' }, defs), mask = make('mask', { id: id + '-q', maskUnits: 'userSpaceOnUse', x: -40, y: -40, width: 9999, height: 9999 }, defs);
    make('feGaussianBlur', { stdDeviation: 5 }, blur);
    make('rect', { x: -40, y: -40, width: 9999, height: 9999, fill: '#fff' }, mask);
    var holes = make('g', { filter: 'url(#' + id + '-b)' }, mask);
    words.forEach(function (node) {
      var range = document.createRange();
      range.selectNodeContents(node);
      (node.matches('.uix-pills') ? [node.getBoundingClientRect()] : Array.prototype.slice.call(range.getClientRects())).forEach(function (one) {
        if (one.width > 1) make('rect', { x: (one.left - at.left - 11).toFixed(1), y: (one.top - at.top - 6).toFixed(1), width: (one.width + 22).toFixed(1), height: (one.height + 12).toFixed(1), rx: 8 }, holes);
      });
    });
    return 'url(#' + id + '-q)';
  }
  /* Where two rows of a sheet meet, the paper bends as well: the upper row goes into the shade and the lower one comes into the light. line: the points of the fold. */
  function bend(svg, defs, id, line) {
    for (var n = 1; n < line.length; n += 1) {
      var a = line[n - 1], b = line[n], wide = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, turn = b[0] < a[0] ? -1 : 1, x = (b[1] - a[1]) / wide * 14 * turn, y = -(b[0] - a[0]) / wide * 14 * turn;
      [['uix-b1', 'uix-b0', 1], ['uix-b2', 'uix-b3', -1]].forEach(function (side, low) {
        var name = id + '-f' + n + low, one = make('linearGradient', { id: name, gradientUnits: 'userSpaceOnUse', x1: a[0], y1: a[1], x2: a[0] + x * side[2], y2: a[1] + y * side[2] }, defs);
        make('stop', { offset: 0, class: side[0] }, one);
        make('stop', { offset: 1, class: side[1] }, one);
        make('polygon', { class: 'uix-bend', fill: 'url(#' + name + ')', points: [a, b, [b[0], b[1] - 16 * side[2]], [a[0], a[1] - 16 * side[2]]].map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') }, svg);
      });
    }
  }

  /* The head of a page is one sheet of the same map (BD51, LY52). Where two panels meet there is a fold, and it runs through every row, the title too. A row without panels is folded
     every STEP px. Paper, light and roads are one drawing behind the words, in the pixels of the sheet, so nothing can break between two panels. cells: the panels, the title first. */
  var STEP = 230, EDGE = 8;
  function crease(box, cells) {
    var was = '';
    function lay() {
      var all = box.getBoundingClientRect(), W = all.width, H = all.height, rtl = getComputedStyle(box).direction === 'rtl', rows = [], folds = [0];
      if (!W) return;
      cells.forEach(function (cell) {
        var at = cell.getBoundingClientRect(), one = { node: cell, from: rtl ? all.right - at.right : at.left - all.left, to: rtl ? all.right - at.left : at.right - all.left, top: at.top - all.top, low: at.bottom - all.top };
        var row = rows[rows.length - 1];
        if (row && Math.abs(row.top - one.top) < 12) { row.cells.push(one); row.low = Math.max(row.low, one.low); } else rows.push({ top: one.top, low: one.low, cells: [one] });
      });
      var panels = rows.reduce(function (most, row) { return row.cells.length > most.cells.length ? row : most; }, rows[0]);
      panels.cells.forEach(function (one) {
        var title = one.node === cells[0], many = title || panels.cells.length === 1 ? Math.max(title && panels.cells.length > 1 ? 1 : 2, Math.round((one.to - one.from) / STEP)) : 1;
        for (var n = 1; n <= many; n += 1) folds.push(one.from + (one.to - one.from) * n / many);
      });
      /* A panel of another row that ends between two folds brings the nearest fold to its edge. */
      rows.forEach(function (row) { if (row !== panels) row.cells.forEach(function (one) { [one.from, one.to].forEach(function (x) {
        if (x < 3 || x > W - 3) return;
        var near = 1;
        for (var n = 1; n < folds.length - 1; n += 1) if (Math.abs(folds[n] - x) < Math.abs(folds[near] - x)) near = n;
        if (folds.length > 2) folds[near] = x;
      }); }); });
      var key = [W, H, rtl, document.documentElement.dataset.ui, folds.join(), rows.map(function (row) { return row.top; }).join()].join();
      if (was === key) return;
      was = key;
      var side = function (x) { return (rtl ? W - x : x).toFixed(1); }, far = function (n) { return n % 2; };
      /* how far back the sheet is at x: 0 in front, 1 behind */
      var deep = function (x) { for (var n = 1; n < folds.length - 1 && x > folds[n]; n += 1); var part = Math.max(0, Math.min(1, (x - folds[n - 1]) / (folds[n] - folds[n - 1]))); return far(n - 1) ? 1 - part : part; };
      var line = function (row, n) { return row === 0 ? far(n) * EDGE : row === rows.length ? H - far(n) * EDGE : rows[row].top + (far(n) ? -EDGE : EDGE) * 0.6; };
      var old = box.querySelector(':scope > .uix-creased'), id = old ? old.dataset.id : 'uix-creased-' + (creased += 1);
      var svg = make('svg', { class: 'uix-creased', 'aria-hidden': 'true', viewBox: '0 0 ' + W.toFixed(1) + ' ' + H.toFixed(1), 'data-id': id, 'data-folds': folds.slice(1, -1).map(side).join(' ') }), defs = make('defs', {}, svg);
      var blend = function (name, from, to, stops) { var one = make('linearGradient', { id: id + name, gradientUnits: 'userSpaceOnUse', x1: side(from), x2: side(to) }, defs); stops.forEach(function (stop) { make('stop', { offset: stop[0], class: stop[1] }, one); }); return 'url(#' + id + name + ')'; };
      var paint = blend('-c', 0, W, [[0, 'uix-pa'], [1, 'uix-pb']]), shade = [], sides = [];
      for (var n = 1; n < folds.length; n += 1) shade.push(['', 'e', 'k'].map(function (soft) { return blend('-' + n + soft, folds[n - 1], folds[n], n % 2 ? [[0, 'uix-d1' + soft], [1, 'uix-d2' + soft]] : [[0, 'uix-l1' + soft], [0.1, 'uix-l2'], [1, 'uix-d0' + soft]]); }));
      rows.forEach(function (row, r) {
        for (var n = 1; n < folds.length; n += 1) {
          var mid = (folds[n - 1] + folds[n]) / 2, cell = row.cells.filter(function (one) { return mid > one.from && mid < one.to; })[0] || row.cells[0];
          sides.push({ card: cell.node.matches('.uix-head-l'), shade: shade[n - 1][cell.node.matches('.uix-head-l') ? 2 : cell.node === cells[0] ? 1 : 0], points: [[n - 1, r], [n, r], [n, r + 1], [n - 1, r + 1]].map(function (p) { return side(folds[p[0]]) + ',' + line(p[1], p[0]).toFixed(1); }).join(' ') });
        }
      });
      var put = function (one, given) { given.points = one.points; make('polygon', given, svg); };
      sides.forEach(function (one) { if (!one.card) put(one, { fill: paint, stroke: paint }); });
      var path = '', step, x;
      for (var y = 26; y < H + 30; y += 76) for (x = -8, step = 0; x <= W + 8; x += 8, step += 1) path += (step ? 'L' : 'M') + side(x) + ' ' + (y + 9 * Math.cos(x * Math.PI / 210 + y / 60) + 26 * (deep(x) - 0.5)).toFixed(1);
      var clip = make('clipPath', { id: id + '-k' }, defs), other = make('clipPath', { id: id + '-o' }, defs);
      sides.forEach(function (one) { if (!one.card) make('polygon', { points: one.points }, clip); });
      var mask = quiet(defs, id, Array.prototype.slice.call(box.querySelectorAll('h1,p,.uix-facts li,.uix-head-n :is(b,span),.uix-head-l > span')), all);
      make('path', { class: 'uix-road', d: path, 'clip-path': 'url(#' + id + '-k)' }, make('g', { mask: mask }, svg));
      /* The side of the related board has another ground, and it is the same paper: the roads go on over it. */
      sides.forEach(function (one) { if (one.card) { put(one, { class: 'uix-pc' }); make('polygon', { points: one.points }, other); } });
      make('path', { class: 'uix-road', 'data-on': 'card', d: path, 'clip-path': 'url(#' + id + '-o)' }, make('g', { mask: mask }, svg));
      sides.forEach(function (one) { put(one, { fill: one.shade }); });
      rows.slice(1).forEach(function (row, r) { bend(svg, defs, id + '-' + r, folds.map(function (x, n) { return [+side(x), line(r + 1, n)]; })); });
      var edge = function (r) {
        var out = [], end = folds.length - 1, low = r ? -1 : 1, at = function (x, y) { out.push(side(x) + 'px ' + y.toFixed(1) + 'px'); };
        folds.forEach(function (x, n) {
          if (n && n < end) at(x, line(r, n)); else corner(W, function (inn, down) { at(n ? x - inn : inn, line(r, n) + low * down); }, n);
        });
        return out;
      };
      box.style.clipPath = 'polygon(' + edge(0).concat(edge(rows.length).reverse()).join(',') + ')';
      if (old) old.replaceWith(svg); else box.append(svg);
    }
    if (window.ResizeObserver) { var eye = new ResizeObserver(lay); [box].concat(cells).forEach(function (one) { eye.observe(one); }); }
  }

  /* The map is one sheet of paper, and it is folded anew for the room it has (BD51, LY48). parts: the sides in reading order. One of them may be
     wide (data-wide: how many places it holds). Four drawings: one row; the small sides in a row and the wide one below; two and two; and a strip that
     folds downwards on a phone. A fold from top to bottom goes through every row, two rows meet in one line, and nothing that is read stands on a fold. */
  var SIDE = 188, PAIR = 350;
  function plan(parts, room) {
    var wide = parts.filter(function (one) { return one.hasAttribute('data-wide'); })[0], small = parts.filter(function (one) { return one !== wide; }), all = small.length + (wide ? 2 : 0);
    var row = function (list) { return list.map(function (one) { return [one, one === wide && list.length > 1 ? 2 : 1]; }); };
    if (room >= all * SIDE) return { cols: all, rows: [row(parts)] };
    if (wide && small.length > 2 && room >= small.length * SIDE) return { cols: small.length, rows: [row(small), [[wide, small.length]]] };
    if (room < PAIR) return { cols: 1, rows: parts.map(function (one) { return [[one, 1]]; }) };
    var rows = [], left = small.slice(), few = wide && +wide.dataset.wide < 3;
    while (left.length > 1) rows.push([[left.shift(), 1], [left.shift(), 1]]);
    if (left.length && few) rows.push([[left[0], 1], [wide, 1]]);
    else { if (left.length) rows.push([[left[0], 2]]); if (wide) rows.push([[wide, 2]]); }
    return { cols: 2, rows: rows };
  }
  function sheet(box, parts) {
    var was = '', size = '';
    function fold() {
      var given = plan(parts, box.clientWidth), cols = given.cols, last = given.rows.length - 1, strip = cols === 1 && last > 0, rtl = getComputedStyle(box).direction === 'rtl';
      box.dataset.cols = cols;
      box.dataset.rows = last + 1;
      box.style.setProperty('--_c', cols);
      given.rows.forEach(function (row, at) {
        var from = 0;
        row.forEach(function (pair, place) {
          var part = pair[0], many = pair[1], points = [], under = [], light = [], put = function (list, x, y) { list.push((rtl ? 'calc(100% - ' + x + ')' : x) + ' ' + y); };
          /* A point of the outline. At an outer corner of the sheet it is a round corner: end, the end side; low, the bottom. */
          var point = function (list, x, y, end, low, outer, back) {
            if (!outer) return put(list, 'calc(' + x + ')', 'calc(' + y + ')');
            corner(box.clientWidth, function (inn, down) { put(list, 'calc(' + x + (end ? ' - ' : ' + ') + inn + 'px)', 'calc(' + y + (low ? ' - ' : ' + ') + down + 'px)'); }, back);
          };
          if (strip) {
            [[at % 2, '0%'], [(at + 1) % 2, '100%']].forEach(function (edge, low) {
              var outer = at === (low ? last : 0);
              [low, 1 - low].forEach(function (end) { point(points, end ? edge[0] ? '100% - var(--_z)' : '100%' : edge[0] ? '0% + var(--_z)' : '0%', edge[1], end, low, outer, end !== low); });
            });
          } else for (var n = 0; n <= many; n += 1) {
            var far = (from + n) % 2, x = n * 100 / many + '%';
            var end = n === many, side = n ? end && place === row.length - 1 : place === 0;
            point(points, x, far ? 'var(--_z)' : '0px', end, 0, side && !at, end);
            /* The last row comes back to the reader. Between two rows the line goes up and down with the folds, and both rows have it. */
            point(under, x, (at === last ? far : !far) ? '100% - var(--_z)' : '100%', end, 1, side && at === last, end);
            if (n < many) light.push((far ? 'var(--_lit) ' : 'var(--_near) ') + x + ',' + (far ? 'transparent ' + (n + 0.08) * 100 / many + '%,transparent ' : 'var(--_dim) ') + (n + 1) * 100 / many + '%');
          }
          part.style.clipPath = 'polygon(' + points.concat(under.reverse()).join(',') + ')';
          part.style.setProperty('--_light', strip ? 'linear-gradient(' + (at % 2 ? 'var(--_lit),transparent 12%' : 'var(--_near),var(--_dim)') + ')' : 'linear-gradient(' + (rtl ? 270 : 90) + 'deg,' + light.join(',') + ')');
          part.style.gridColumn = 'span ' + many;
          part.style.setProperty('--_k', many);
          part.dataset.places = many;
          part.dataset.last = at === last;
          part.toggleAttribute('data-on', place < row.length - 1);
          from += many;
        });
      });
      box.replaceChildren.apply(box, [].concat.apply([], given.rows.map(function (row) { return row.map(function (pair) { return pair[0]; }); })));
    }
    /* The roads are drawn once over the whole sheet, in its own pixels, and every side is a window on them. So they go on over every fold and from row to row, and bend there. */
    function roads() {
      var all = box.getBoundingClientRect(), cols = +box.dataset.cols, count = +box.dataset.rows, strip = cols === 1 && count > 1, rtl = getComputedStyle(box).direction === 'rtl';
      var line = function (at) { var far = Math.abs(at % 2 - (at % 2 > 1 ? 2 : 0)); return far; }, W = all.width, H = all.height, path = '', step, t, x, y;
      var tops = [].concat(Array.prototype.map.call(box.children, function (one) { return one.getBoundingClientRect().top - all.top; }).filter(function (top, at, list) { return list.indexOf(top) === at; }), [H]);
      if (strip) [0.2, 0.55, 0.9].forEach(function (start, n) {
        for (step = -10; step <= H + 10; step += 8) {
          for (t = 0; t < count - 1 && step > tops[t + 1]; t += 1);
          var far = line(t + Math.max(0, Math.min(1, (step - tops[t]) / (tops[t + 1] - tops[t]))));
          x = W * (start + 0.16 * Math.sin(step / 118 + n * 0.5)) + 34 * (far - 0.5);
          path += (step === -10 ? 'M' : 'L') + x.toFixed(1) + ' ' + step;
        }
      });
      else (count === 1 ? [0.2, 0.5, 0.8] : [-0.02, 0.2, 0.42, 0.64, 0.86, 1.08]).forEach(function (start) {
        for (step = -20; step <= W + 20; step += 8) {
          t = step / W;
          y = count === 1 ? H * (start + 0.095 * Math.cos((t * cols * 300 - 95) * Math.PI / 187)) : H * (start + 0.15 * Math.sin(t * Math.PI * (cols === 2 ? 1.5 : 2.1) + 0.6));
          y += (count === 1 ? H * 0.26 : 46) * (line(Math.max(0, t * cols)) - 0.5);
          path += (step === -20 ? 'M' : 'L') + (rtl ? W - step : step).toFixed(1) + ' ' + y.toFixed(1);
        }
      });
      parts.forEach(function (part) {
        var mine = part.getBoundingClientRect(), svg = part.querySelector('.uix-wave');
        svg.setAttribute('viewBox', [mine.left - all.left, mine.top - all.top, mine.width, mine.height].map(function (n) { return n.toFixed(1); }).join(' '));
        var id = box.dataset.id || (box.dataset.id = 'uix-map-' + (creased += 1)), mark = id + '-' + part.dataset.part;
        svg.replaceChildren(svg.firstChild);
        svg.firstChild.setAttribute('d', path);
        var defs = make('defs', {}, svg);
        svg.firstChild.setAttribute('mask', quiet(defs, mark, Array.prototype.slice.call(part.querySelectorAll(':scope > :is(h2,p,.uix-pills)')), all));
        if (!strip) tops.slice(1, -1).forEach(function (top, r) { var bends = []; for (var n = 0; n <= cols; n += 1) bends.push([rtl ? W - W * n / cols : W * n / cols, top + (n % 2 ? 20 : 0)]); bend(svg, defs, mark + r, bends); });
      });
    }
    function lay() {
      if (!box.clientWidth) return;
      if (was !== box.clientWidth + document.documentElement.dir) { was = box.clientWidth + document.documentElement.dir; fold(); }
      var now = was + box.clientHeight;
      if (now !== size) { size = now; roads(); }
    }
    box.replaceChildren.apply(box, parts);
    if (window.ResizeObserver) new ResizeObserver(lay).observe(box);
    return lay;
  }

  /* head: {part, no, title, line, status: [id, words], times: [[word, time]], facts, figures: [[number, word, address of its list]], link: {file, over, title}}
     A time that is not known is left out, never guessed (BD52). */
  function told(given) {
    var rows = [given.status ? el('span', { class: 'uix-said' }, [mark(given.status[0]), given.status[1]]) : null].concat((given.times || []).filter(function (row) { return row[1]; }).map(function (row) {
      return el('span', {}, [el('small', { text: row[0] }), ' ', el('time', { class: 'uix-num', datetime: row[1], text: row[2] })]);
    }), given.facts || []).filter(Boolean);
    return rows.length ? el('div', { class: 'uix-facts' }, rows) : null;
  }
  function head(given) {
    var box = el('div', { class: 'uix-head-s' }, [
      el('div', { class: 'uix-head-t' }, [el('h1', {}, [given.no ? el('i', { text: given.no }) : null, el('span', { dir: 'auto', text: given.title })]), given.line ? el('p', { dir: 'auto', text: given.line }) : null, told(given)]),
      given.figures.length ? el('ul', { class: 'uix-head-n' }, given.figures.map(function (one) {
        var both = [el('b', { text: one[0] }), el('span', { text: String(one[1]).replace('UIX-Map', 'UIX-\u2060Map') })];   /* the name never breaks at its hyphen */
        return el('li', {}, one[2] ? [el('a', { href: one[2] }, both)] : both);
      })) : null,
      given.link ? el('a', { class: 'uix-head-l', href: given.link.file }, [given.link.no ? mark(given.link.status, given.link.no) : null, el('span', {}, [el('small', { text: given.link.over }), el('b', { dir: 'auto', text: given.link.title })]), icon('next')]) : null
    ]);
    crease(box, Array.prototype.slice.call(box.querySelectorAll('.uix-head-t,.uix-head-n li,.uix-head-l')));
    return el('header', { class: 'uix-head', 'data-part': given.part }, [box]);
  }

  /* A row with "All" and two others is a choice of one (BD40): a press moves the choice, as a radio does, and there is nothing to clear. */
  function single(others) { return others <= 2; }
  /* In a longer row the reader says how it chooses: one or several (BD54). Each row keeps its own answer, by its key. */
  var WAYS = 'uixmap-ways', ways = {};
  try { ways = JSON.parse(localStorage.getItem(WAYS)) || {}; } catch (error) { /* nothing was kept, or a frame without storage */ }
  function alone(key) { return ways[key] === 'one'; }
  function way(key, lang) {
    var w = same(lang);
    return el('span', { class: 'uix-way', role: 'group', 'data-key': key, 'aria-label': w.way }, [['one', 'one'], ['many', 'many']].map(function (one) {
      return el('button', { type: 'button', 'data-way': one[0], title: w[one[0]], 'aria-label': w[one[0]], 'aria-pressed': String(alone(key) === (one[0] === 'one')) }, [icon(one[1])]);
    }));
  }
  /* A press on the switch. On a phone only the chosen sign is shown, and a press on it turns to the other one.
     From several to one the last choice stays; the way back keeps it. Returns what is chosen now. */
  function turn(button, chosen) {
    var box = button.parentElement, both = Array.prototype.filter.call(box.children, function (one) { return one.getBoundingClientRect().width; }).length > 1, next = both ? button.dataset.way : alone(box.dataset.key) ? 'many' : 'one';
    ways[box.dataset.key] = next;
    try { localStorage.setItem(WAYS, JSON.stringify(ways)); } catch (error) { /* only this visit */ }
    Array.prototype.forEach.call(box.children, function (one) { one.setAttribute('aria-pressed', String(one.dataset.way === next)); });
    if (!both) box.querySelector('[data-way="' + next + '"]').focus({ preventScroll: true });
    return next === 'one' ? chosen.slice(-1) : chosen;
  }
  /* A count of nothing in a table: a dash for the eye, a 0 for everything else. */
  function nil(text) { return String(text) === '0' ? el('span', { class: 'uix-nil' }, [el('span', { class: 'uix-vh', text: '0' })]) : null; }
  /* What is chosen after a press on one choice. */
  function taken(id, chosen, one, most) {
    if (!id) return [];
    if (one) return [id];
    var next = chosen.indexOf(id) === -1 ? chosen.concat(id) : chosen.filter(function (two) { return two !== id; });
    return next.length === most ? [] : next;                  /* all of them one by one is the same as "All" */
  }
  /* A row of one choice is a radio for the keyboard and the ear; the eye sees the light move, with no circle beside the words. */
  function press(button, on, one) {
    if (one === undefined) one = button.getAttribute('role') === 'radio';
    if (one) button.setAttribute('role', 'radio'); else button.removeAttribute('role');
    button.removeAttribute(one ? 'aria-pressed' : 'aria-checked');
    button.setAttribute(one ? 'aria-checked' : 'aria-pressed', String(on));
    if (one) button.tabIndex = on ? 0 : -1; else button.removeAttribute('tabindex');
  }
  /* After a press with a pointer the ring of the keyboard stays away, also when a key is pressed later for something else: beside a chosen one it reads as a second choice (BD53).
     The first key that moves or presses brings it back. */
  document.addEventListener('click', function (event) {
    var choice = '.uix-chips button,.seg button,.uix-pair button,.uix-turn', one = event.detail && event.target.closest && event.target.closest(choice);
    if (!one) return;
    one.setAttribute('data-hand', '');
    setTimeout(function () { var now = document.activeElement; if (now && now.matches(choice)) now.setAttribute('data-hand', ''); }, 60);   /* the row may be drawn again */
  }, true);
  ['keydown', 'focusout'].forEach(function (name) {
    document.addEventListener(name, function (event) {
      if (name === 'keydown' && !/^(Tab|Enter| |Arrow.*)$/.test(event.key)) return;
      if (event.target.removeAttribute) event.target.removeAttribute('data-hand');
    }, true);
  });
  document.addEventListener('keydown', function (event) {
    var one = event.target.closest && event.target.closest('.uix-chips [role="radio"]'), step = { ArrowDown: 1, ArrowUp: -1, ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!one || !step) return;
    if (/Left|Right/.test(event.key) && getComputedStyle(one).direction === 'rtl') step = -step;
    var all = Array.prototype.slice.call(one.closest('.uix-chips').querySelectorAll('[role="radio"]')), next = (all.indexOf(one) + step + all.length) % all.length, row = one.closest('.uix-chips');
    event.preventDefault();
    all[next].click();
    /* The press can draw the row again, so the button is looked up after it. */
    var now = (row.isConnected ? row : document).querySelectorAll('.uix-chips [role="radio"][aria-checked="true"]');
    (row.isConnected ? row.querySelector('[role="radio"][aria-checked="true"]') : now[0] || one).focus();
  });

  /* A row of choices is always one line (BD53). What does not fit goes behind a fading edge, where a circle counts it: "+3", and "+9" is the most.
     The circle, a finger, a wheel that moves sideways or a pull with the mouse brings the rest. The count and the clear button stand outside it, and only while something is chosen.
     COUNT: what the count and its X will need. ROOM: what an edge with a circle covers. CIRCLE: from the last whole choice to the end of the circle. */
  var ROOM = 40, CIRCLE = 48, COUNT = 100, pull = null;
  function fit(run) {
    var rail = run.parentElement, row = rail.parentElement, most = run.scrollWidth - run.clientWidth, at = Math.abs(run.scrollLeft), view = run.getBoundingClientRect(), rtl = getComputedStyle(run).direction === 'rtl';
    var all = Array.prototype.filter.call(run.children, function (one) { return one.getBoundingClientRect().width; }), end = row.querySelector(':scope > p:not([data-off])'), inside = Boolean(row.closest('header > .uix-own-rows,.uix-here')), base = Number(row.dataset.base) || 0, given = (Number(row.dataset.give) || 0) - (inside && end ? base : 0);
    if (!all.length || !view.width) return { before: [], after: [] };
    /* What has nothing to say takes no room. At the end of a title's line the row grows from its fixed end, so there the count takes its room from the choices,
       and the ones that were there stay under the hand: the row keeps its start (base), and what is left over goes behind its end. */
    var wide = view.width + (at < 2 ? given : 0);
    if (at < 2 && most <= given + 2) { most = 0; }
    var hidden = { before: [], after: [] }, more = { before: most > 2 && at > 1, after: most > 2 && at < most - 1 };
    all.forEach(function (one) {
      var box = one.getBoundingClientRect(), start = rtl ? view.right - box.right : box.left - view.left;
      if (more.before && start < ROOM - 2) hidden.before.push(start);
      else if (more.after && wide - start - box.width < ROOM - 2) hidden.after.push(start);
    });
    ['before', 'after'].forEach(function (side) {
      var circle = rail.querySelector('[data-past="' + side + '"]'), n = hidden[side].length, text = '\u200e+' + Math.min(n, 9);
      if (!circle) {
        if (!n) return;
        circle = document.createElement('button');
        circle.type = 'button';
        circle.className = 'uix-past';
        circle.dataset.past = side;
        circle.tabIndex = -1;                                 /* the keyboard walks through the choices themselves, and each comes into view */
        circle.setAttribute('aria-hidden', 'true');
        rail.append(circle);
      }
      if (circle.hidden !== !n) circle.hidden = !n;
      if (circle.textContent !== text) circle.textContent = text;
      run.toggleAttribute('data-' + side, more[side]);
    });
    /* While the row rests at its start, it ends after a whole choice: a half word or half a mark looks broken. In movement the edge fades. */
    var whole = at < 2 && hidden.after.length ? Math.round(wide - hidden.after[0]) : 0, give = at >= 2 ? given : Math.max(0, whole - CIRCLE), cut = whole ? whole - give + 'px' : '';
    if (rail.style.getPropertyValue('--_cut') !== cut) { if (cut) rail.style.setProperty('--_cut', cut); else rail.style.removeProperty('--_cut'); }
    var first = all[0].getBoundingClientRect(), last = all[all.length - 1].getBoundingClientRect(), way = row.querySelector(':scope > .uix-way'), look = getComputedStyle(row);
    var rest = inside && end && way ? Math.ceil(Math.max(first.right, last.right) - Math.min(first.left, last.left) + way.getBoundingClientRect().width + parseFloat(getComputedStyle(way).marginInlineStart) +
      parseFloat(look.paddingInlineStart) + parseFloat(look.paddingInlineEnd) + parseFloat(look.borderInlineStartWidth) * 2) : 0;
    if (!inside || !end) base = inside ? give : 0;
    /* In a title's line the room is given back with margins, before all rows of that line and behind this one: the others may not grow into it. */
    var gift = inside && end ? base + give : give, before = inside && base ? base + 'px' : '', behind = inside && end && give ? give + 'px' : '', lead = inside ? row.parentElement.firstElementChild : row;
    var size = rest ? 'min(100%, ' + (rest - give) + 'px)' : '', spare = give && !inside ? give + 'px' : '';
    /* A row that cannot show all its choices is as wide as the page, chosen or not (BD53): its frame has the two edges of everything below it. What is left
       over stands between its choices and the controls at its end. A row that shows them all, with the count beside them, keeps the width of its words. */
    if (!inside && at < 2) {
      var full = row.hasAttribute('data-full'), need = all.reduce(function (sum, one) { return sum + one.getBoundingClientRect().width + 3; }, 0) + (way ? way.getBoundingClientRect().width + 20 : 0) + (end ? end.getBoundingClientRect().width : way ? COUNT : 0);
      /* Beside a search field on one line the row keeps the room of its count from the start, so that a choice moves nothing beside it. */
      var line = row.getBoundingClientRect(), others = Array.prototype.filter.call(row.parentElement.children, function (one) { var box = one.getBoundingClientRect(); return one !== row && box.width && box.top < line.bottom && box.bottom > line.top; });
      var free = others.length > 1 ? row.parentElement.clientWidth - 240 - others.length * 14 - Math.min.apply(null, others.map(function (one) { return one.getBoundingClientRect().width; })) : 0;
      var least = free ? Math.round(Math.min(free, need + parseFloat(look.paddingInlineStart) + parseFloat(look.paddingInlineEnd) + 2)) + 'px' : '';
      if (row.style.minInlineSize !== least) row.style.minInlineSize = least;
      row.setAttribute('data-full', '');
      if (need <= row.clientWidth && !free) row.removeAttribute('data-full');
      if (full !== row.hasAttribute('data-full')) requestAnimationFrame(function () { if (run.isConnected) fit(run); });
    }
    if (rail.style.marginInlineEnd !== spare) rail.style.marginInlineEnd = spare;
    if (String(gift || '') !== (row.dataset.give || '')) { if (gift) row.dataset.give = gift; else delete row.dataset.give; }
    if (String(base || '') !== (row.dataset.base || '')) { if (base) row.dataset.base = base; else delete row.dataset.base; }
    if (row.style.marginInlineEnd !== behind) row.style.marginInlineEnd = behind;
    if (inside && row === row.parentElement.lastElementChild && lead.style.marginInlineStart !== before) lead.style.marginInlineStart = before;
    if (row.dataset.size !== size) { row.dataset.size = size; row.style.maxInlineSize = size; }
    /* The count came and covers the very choice that was pressed: it comes into view. */
    if (rail.dataset.end !== String(Boolean(end))) {
      rail.dataset.end = Boolean(end);
      var hand = run.contains(document.activeElement) ? document.activeElement.getBoundingClientRect() : null, past = hand ? (rtl ? run.getBoundingClientRect().left + ROOM - hand.left : hand.right - run.getBoundingClientRect().right + ROOM) : 0;
      if (end && most > 2 && past > 2) run.scrollBy({ left: rtl ? -past : past, behavior: 'instant' });
    }
    return hidden;
  }
  function calm() { return matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'; }
  function rails() { document.querySelectorAll('.uix-run').forEach(fit); }
  /* The first hidden choice moves to the start; on the way back a page of them. */
  function onward(circle) {
    var run = circle.parentElement.querySelector('.uix-run'), page = run.clientWidth - 2 * ROOM, after = circle.dataset.past === 'after', next = fit(run).after[0];
    var by = after ? Math.max(next === undefined ? page : next - ROOM, 60) : -page;
    run.scrollBy({ left: getComputedStyle(run).direction === 'rtl' ? -by : by, behavior: calm() });
  }
  if (window.ResizeObserver && window.MutationObserver) {
    var sizes = new ResizeObserver(function (all) { new Set(all.map(function (one) { return one.target.closest('.uix-run'); })).forEach(function (run) { if (run && run.isConnected) fit(run); }); }), known = new WeakSet(), soon = 0;
    var find = function () {
      soon = 0;
      document.querySelectorAll('.uix-run').forEach(function (run) { if (!known.has(run)) { known.add(run); sizes.observe(run); Array.prototype.forEach.call(run.children, function (one) { sizes.observe(one); }); } });
    };
    new MutationObserver(function () { if (!soon) soon = requestAnimationFrame(find); }).observe(document.documentElement, { childList: true, subtree: true });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(rails);
    document.addEventListener('scroll', function (event) { if (event.target.classList && event.target.classList.contains('uix-run')) fit(event.target); }, true);
    document.addEventListener('click', function (event) {
      var circle = event.target.closest && event.target.closest('.uix-past');
      if (!circle) return;
      event.stopPropagation();
      onward(circle);
    }, true);
    document.addEventListener('pointerdown', function (event) {
      var run = event.pointerType === 'mouse' && !event.button && event.target.closest && event.target.closest('.uix-run');
      pull = run && run.scrollWidth > run.clientWidth + 2 ? { run: run, x: event.clientX, from: run.scrollLeft, moved: false } : null;
    }, true);
    document.addEventListener('pointermove', function (event) {
      if (!pull || !pull.moved && Math.abs(event.clientX - pull.x) < 6) return;
      if (!event.buttons) { pull = null; return; }
      pull.moved = true;
      pull.run.scrollLeft = pull.from - (event.clientX - pull.x);
    });
    document.addEventListener('pointerup', function () {
      var was = pull;
      pull = null;
      if (!was || !was.moved) return;
      /* The end of a pull is not a press. */
      var stop = function (event) { event.stopPropagation(); event.preventDefault(); };
      document.addEventListener('click', stop, { capture: true, once: true });
      setTimeout(function () { document.removeEventListener('click', stop, true); }, 0);
    }, true);
  }

  /* A row of filters. rows: [{id, label, n, st}]. Nothing chosen means that everything is shown.
     words: {key: the name under which the way of choosing is kept, all, clear, name: what a screen reader hears, short: the name on the edge, count(shown, total),
     total: how many there are when one thing stands under several filters, opens: a choice opens its section, so nothing chosen means that all of them are closed (BD57)}.
     changed(chosen) returns [shown, total]. The eye reads "12/40", and a screen reader hears the sentence of count().
     The count and the X come with the first choice and take only the room they need, from the far end, so no choice before them moves (BD53). */
  function tally(said, now, words) {
    said.replaceChildren(el('span', { 'aria-hidden': 'true', class: 'uix-num', dir: 'ltr', text: now[0] + '/' + now[1] }), el('span', { class: 'uix-vh', text: words }));
  }
  function label(text) { return el('em', { 'aria-hidden': 'true', text: text }); }
  function chips(rows, words, chosen, changed) {
    var only = single(rows.length), key = words.key || words.name, one = function () { return only || alone(key); };
    /* "All" means that nothing is singled out. The row is never without a choice: taking the last one away, or the cross, returns to "All" (BD53). */
    if (only && chosen.length > 1) chosen.length = 0;
    var said = el('span', { role: 'status' }), clear = el('button', { type: 'button', 'data-clear': true, 'aria-label': words.clear, title: words.clear }, [icon('close')]), end = el('p', {}, [said, clear]);
    var sum = rows.reduce(function (all, row) { return all === null || !/^\d+$/.test(String(row.n)) ? null : all + Number(row.n); }, 0);      /* "2/3" has no sum */
    var buttons = [el('button', { type: 'button', 'data-id': '' }, [words.all, sum === null ? null : el('small', { text: words.total === undefined ? sum : words.total })])].concat(rows.map(function (row) {
      return el('button', { type: 'button', 'data-id': row.id, 'data-st': row.st }, [row.st ? mark(row.st, undefined, words.pin) : null, el('span', { dir: 'auto', text: row.label }), row.n === undefined ? null : el('small', { text: row.n })]);
    }));
    var box = el('div', { class: 'uix-chips', 'aria-label': words.name, 'data-opens': words.opened && true }, [label(words.short || words.name), el('div', { class: 'uix-rail' }, [el('div', { class: 'uix-run', 'data-scroll-x': 'ok' }, buttons)]), only ? null : end, only ? null : way(key, document.documentElement.lang)]);
    var draw = function () {
      if (one() && chosen.length > 1) chosen.splice(0, chosen.length - 1);
      var now = changed(chosen);
      box.setAttribute('role', one() ? 'radiogroup' : 'group');
      buttons.forEach(function (button) { press(button, button.dataset.id ? chosen.indexOf(button.dataset.id) !== -1 : !chosen.length, one()); });
      clear.disabled = !chosen.length;
      end.toggleAttribute('data-off', !chosen.length);      /* nothing to count and nothing to clear: they are not there, and keep no room */
      tally(said, now, words.count(now[0], now[1]));
    };
    box.addEventListener('click', function (event) {
      var button = event.target.closest('button');
      if (!button) return;
      var id = button.dataset.id, next = button.dataset.way ? turn(button, chosen) : taken(id, chosen, one(), words.opened ? 0 : rows.length);
      chosen.splice.apply(chosen, [0, chosen.length].concat(next));
      draw();
      if (button === clear) buttons[0].focus({ preventScroll: true });
      if (words.opened && id && chosen.indexOf(id) !== -1) words.opened(id);
    });
    box.redraw = draw;
    draw();
    return box;
  }

  /* Each card goes to the shortest column, and the last one of every column reaches the common end where little is missing. The order in the page,
     for the keyboard and a screen reader, stays the written one. */
  var LEAST = 396, GAP = 16;
  function lay(box) {
    var wide = box.clientWidth, cards = Array.prototype.filter.call(box.children, function (one) { return !one.hidden; });
    if (!wide || !cards.length) return;
    var n = Math.max(1, Math.min(cards.length, Math.floor((wide + GAP) / (LEAST + GAP))));
    box.dataset.w = wide;
    box.toggleAttribute('data-one', cards.length === 1);
    /* One column less, when that leaves a much smaller hole; and a card is never drawn far past what it holds. */
    var best = pour(box, cards, n);
    if (n > 2 && n < cards.length && best.hole > 90) { var less = pour(box, cards, n - 1); if (less.hole > best.hole * 0.6) best = pour(box, cards, n); else best = less; }
    best.last.forEach(function (one) { var free = best.end - one.end; one.card.style.alignSelf = free > one.high * 0.35 ? 'start' : 'stretch'; if (free <= one.high * 0.35) one.card.style.gridRow = (one.from + 1) + ' / span ' + (best.end - one.from); });
  }
  function pour(box, cards, n) {
    box.style.gridTemplateColumns = 'repeat(' + n + ',minmax(0,1fr))';
    cards.forEach(function (one) { one.style.gridColumn = '1'; one.style.gridRow = 'auto / span 1'; one.style.alignSelf = 'start'; });
    var high = cards.map(function (one) { return Math.ceil(one.getBoundingClientRect().height); }), ends = [], last = [], at;
    for (at = 0; at < n; at += 1) ends.push(0);
    cards.forEach(function (one, i) {
      var column = ends.indexOf(Math.min.apply(null, ends)), from = ends[column];
      one.style.gridColumn = String(column + 1);
      one.style.gridRow = (from + 1) + ' / span ' + high[i];
      one.style.alignSelf = 'stretch';
      ends[column] += high[i] + GAP;
      last[column] = { card: one, from: from, high: high[i], end: ends[column] - GAP };
    });
    var end = Math.max.apply(null, ends) - GAP;
    return { last: last, end: end, hole: last.reduce(function (most, one) { return Math.max(most, end - one.end); }, 0) };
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
  /* Every column of a table takes its side from what it holds (DT63): numbers, sizes, dates, times, short codes, marks of a status and the dash stand in the middle,
     and words to be read begin at the start. One cell with a sentence makes it a column of words. The name of the column stands like its cells. */
  var MARKS = '.uix-tag,.uix-st,.uix-num,.uix-ring,.uix-status,[data-mark]', UNIT = '(?:px|pt|dp|sp|rem|em|ms|s|%|x|K|KB|MB|AM|PM|\u0635|\u0645)?', FIGURE = '[#v~<>+\u2212-]?\\d[\\d\\s.,:/\u00d7+\u2212\u2013-]*' + UNIT;
  var FIGURES = new RegExp('^' + FIGURE + '(?:\\s*(?:\u0648|\u0625\u0644\u0649|and|to|\u00b7)\\s*' + FIGURE + ')*$'), CODE = /^(?:[A-Z]{1,4}(?:-[A-Z]{1,4})?-?\d{1,4}|#[0-9a-f]{3,8})$/i;
  function holds(cell) {
    var copy = cell.cloneNode(true), marks;
    copy.querySelectorAll('.uix-tight,[aria-hidden="true"]').forEach(function (one) { one.remove(); });
    marks = copy.querySelectorAll(MARKS);
    marks.forEach(function (one) { one.remove(); });
    var text = copy.textContent.replace(/[\u0660-\u0669]/g, function (digit) { return String(digit.charCodeAt(0) & 15); }).replace(/[\u200e\u200f\u2066-\u2069]/g, '').trim();
    if (!text) return marks.length ? 'figure' : '';
    return /^[-\u2013\u2014]$/.test(text) || FIGURES.test(text) || CODE.test(text) ? 'figure' : 'words';
  }
  function sides(root) {
    var kinds = {};
    root.querySelectorAll('.uix-table table,table.uix-list,table[data-sides]').forEach(function (table) {
      var head = table.tHead && table.tHead.rows[table.tHead.rows.length - 1];
      if (!head) return;
      var key = Array.prototype.map.call(head.cells, function (name) { return name.textContent; }).join('|'), kind = kinds[key] = kinds[key] || [];
      /* Tables with the same columns are one table in groups, so they decide together (DT62). */
      kind.push.apply(kind, [head].concat(Array.prototype.filter.call(table.rows, function (row) { return row.parentElement !== table.tHead && row.cells.length === head.cells.length; })));
      if (kind.heads) kind.heads.push(head); else kind.heads = [head];
    });
    Object.keys(kinds).forEach(function (key) {
      var rows = kinds[key];
      Array.prototype.forEach.call(rows[0].cells, function (name, at) {
        var all = rows.filter(function (row) { return rows.heads.indexOf(row) === -1; }).map(function (row) { return holds(row.cells[at]); }), mid = all.indexOf('figure') !== -1 && all.indexOf('words') === -1;
        rows.forEach(function (row) { row.cells[at].classList.toggle('uix-mid', mid); });
        /* Nothing in any row of any of them: the column is left out, and its room goes to the others (DT62). */
        var none = at > 0 && all.length > 0 && all.every(function (one) { return !one; });
        rows.forEach(function (row) { row.cells[at].classList.toggle('uix-void', none); });
        rows.heads.forEach(function (head) { var col = head.closest('table').querySelectorAll('col')[at]; if (col) col.classList.toggle('uix-void', none); });
      });
    });
  }
  function layAll(root) {
    sides(root);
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

  window.UIXLOOK = { el: el, from: from, lead: lead, longest: longest, same: same, gear: gear, foot: foot, nice: nice, rename: rename, spoken: spoken, gather: gather, notice: notice, mark: mark, nil: nil, sides: sides, icon: icon, wave: wave, sheet: sheet, head: head, chips: chips, label: label, tally: tally, single: single, alone: alone, way: way, turn: turn, taken: taken, press: press, partOf: partOf, lay: lay, layAll: layAll };
})();
