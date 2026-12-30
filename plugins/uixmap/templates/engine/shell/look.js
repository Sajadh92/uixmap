/* UIX-Map look: icons, page head, filter chips and the card layout. Used by the board page, and by the pages that UIX-Map
   draws inside a frame. Everything here is plain DOM, so no text can become markup. */
(function () {
  'use strict';

  var ICONS = {
    back: 'M19 12H5M11 6l-6 6 6 6', next: 'M9 6l6 6-6 6', down: 'M6 9l6 6 6-6', up: 'M6 15l6-6 6 6', close: 'M6 6l12 12M18 6L6 18',
    set: 'M4 7h9M17 7h3M4 17h3M11 17h9M13 5v4M7 15v4', sun: 'M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
    moon: 'M20 14A8 8 0 1110 4a6.5 6.5 0 0010 10z', turn: 'M4 4h9v7M4 4v9h5M11 13h9v7H11zM17 5a4 4 0 013 4', eye: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6z',
    search: 'M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l5 5', auto: 'M3 5h18v11H3zM9 20h6M12 16v4', check: 'M4 12.5l5 5L20 6.5', pen: 'M4 20l1-5L16 4l4 4L9 19zM13.5 6.5l4 4',
    keys: 'M3 6h18v12H3zM7 10h.01M12 10h.01M17 10h.01M8 14h8',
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

  /* The part of the map that a board belongs to. It gives the board its colour. */
  function partOf(board) {
    if (['start', 'questions', 'understanding', 'backend', 'flows'].indexOf(board.kind) !== -1) return 'start';
    if (board.kind === 'system' && /-components$/.test(board.id)) return 'shared';
    if (board.kind === 'brand' || board.kind === 'system') return 'identity';
    return String(board.id).split('/')[0] === 'shared' ? 'shared' : 'pages';
  }

  /* head: {part, title, line, figures: [[number, word]], link: {file, over, title}} */
  function head(given) {
    return el('header', { class: 'uix-head', 'data-part': given.part }, [
      el('div', { class: 'uix-head-t' }, [wave(), el('h1', { dir: 'auto', text: given.title }), given.line ? el('p', { dir: 'auto', text: given.line }) : null]),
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
    var buttons = [el('button', { type: 'button', 'data-id': '', text: words.all })].concat(rows.map(function (row) {
      return el('button', { type: 'button', 'data-id': row.id, 'data-st': row.st }, [el('span', { dir: 'auto', text: row.label }), row.n === undefined ? null : el('small', { text: row.n })]);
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

  window.UIXLOOK = { el: el, icon: icon, wave: wave, head: head, chips: chips, partOf: partOf, lay: lay, layAll: layAll };
})();
