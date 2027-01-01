/* UIX-Map reading: what helps a person in a long page. A list of sections that open and close together with their row of choices, a stack of context that stays
   under the header while the page moves, the mark on the place a reader comes back to, and the way back to the top. Used by every board and every start page. */
(function () {
  'use strict';

  var WORDS = {
    en: { open: 'Open all', close: 'Close all', top: 'Back to the top' },
    ar: { open: 'افتح الكل', close: 'أغلق الكل', top: 'العودة إلى البداية' }
  };
  var look = window.UIXLOOK, el = look.el, root = document.documentElement;
  function w(key) { return (WORDS[root.lang] || WORDS.en)[key]; }
  function calm() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }
  function big() { return Boolean(window.UIXBIG && window.UIXBIG.on); }
  function px(node, name) { return parseFloat(node.style.getPropertyValue(name)) || 0; }

  /* ---------------------------------------------------------------- sections that open and close (BD57) */

  /* One section. The name is the button. What a closed section holds stays in the page: a search in the page opens it, a printer prints it, and a program reads it. */
  function leaf(given) {
    var id = given.node, name = id + '-h', body = el('div', { class: 'uix-leaf-b', id: id + '-b' }, given.body);
    var button = el('button', { type: 'button', 'aria-expanded': 'false', 'aria-controls': body.id, dir: 'auto', text: given.title });
    return el('section', { class: 'uix-sec uix-leaf', id: id, 'aria-labelledby': name }, [
      el('header', {}, [el('h2', { id: name }, [button]), given.small ? el('small', { text: given.small }) : null, look.icon('down')]), given.lead ? el('p', { class: 'uix-under', dir: 'auto', text: given.lead }) : null, body]);
  }
  /* What the reader pressed stays where it is on the screen while the rest of the page opens or closes. */
  function still(node, run) {
    var was = node.getBoundingClientRect().top;
    run();
    window.scrollBy({ top: node.getBoundingClientRect().top - was, behavior: 'instant' });
  }
  /* rows: [{id, label, n, node: a leaf}]. words: those of look.chips. state: {on: the sections singled out in the row, open: the open ones}, kept by the caller.
     Choosing opens a section and goes to it, and what is no longer chosen closes. Opening one by hand singles nothing out, so "All" stays lit.
     title: the line above the list. count(on) returns [shown, total]. Returns {bar, open(node)}. */
  function sections(rows, words, state, title, count) {
    var all = el('button', { type: 'button', class: 'uix-all' }, [look.icon('down'), el('span')]), was = state.on.slice(), ids = rows.map(function (row) { return row.id; });
    var one = function () { return rows.length <= 2 || look.alone(words.key); };
    var paint = function () {
      rows.forEach(function (row) {
        var open = state.open.indexOf(row.id) !== -1, body = row.node.querySelector('.uix-leaf-b');
        row.node.toggleAttribute('data-open', open);
        row.node.querySelector('h2 button').setAttribute('aria-expanded', String(open));
        if (open) body.removeAttribute('hidden'); else body.setAttribute('hidden', 'until-found');
      });
      var every = state.open.length >= rows.length;
      all.toggleAttribute('data-open', every);
      all.lastChild.textContent = w(every ? 'close' : 'open');
      look.layAll(document);
      stack();
    };
    var bar = look.chips(rows, Object.assign({ opened: function (id) { go(rows[ids.indexOf(id)].node); } }, words), state.on, function (on) {
      state.open = state.open.filter(function (id) { return was.indexOf(id) === -1 || on.indexOf(id) !== -1; });
      on.forEach(function (id) { if (was.indexOf(id) !== -1) return; if (one()) state.open = [id]; else if (state.open.indexOf(id) === -1) state.open.push(id); });
      was = on.slice();
      paint();
      return count(on);
    });
    /* A change that did not come from the row: the row only follows. */
    var set = function (open, on) { state.open = open; was = on.slice(); state.on.splice.apply(state.on, [0, state.on.length].concat(on)); bar.redraw(); };
    /* Where the row takes one choice, opening one closes the others and is that choice. */
    var open = function (node) {
      var row = node && rows.filter(function (each) { return each.node.contains(node); })[0];
      if (!row || state.open.indexOf(row.id) !== -1) return;
      if (rows.length > 1 && one()) set([row.id], [row.id]); else set(state.open.concat(row.id), state.on.slice());
    };
    var without = function (list, id) { return list.filter(function (each) { return each !== id; }); };
    rows.forEach(function (row) {
      row.node.addEventListener('click', function (event) {
        var head = event.target.closest('.uix-leaf > header,.uix-leaf:not([data-open]) > .uix-under');
        if (!head || event.target.closest('.uix-own-rows')) return;
        if (!event.target.closest('button') && String(window.getSelection())) return;      /* somebody marks the words of the head */
        still(row.node.hasAttribute('data-open') ? row.node : head, function () { if (state.open.indexOf(row.id) === -1) open(row.node); else set(without(state.open, row.id), without(state.on, row.id)); });
      });
      row.node.querySelector('.uix-leaf-b').addEventListener('beforematch', function () { open(row.node); });
    });
    all.addEventListener('click', function () { still(all, function () { if (state.open.length >= rows.length) set([], []); else set(ids.slice(), one() ? [] : state.on.slice()); }); });
    if (rows.length > 1) title.append(all);
    return { bar: bar, open: open };
  }
  function go(node) { stack(); node.scrollIntoView({ block: 'start', behavior: calm() ? 'instant' : 'smooth' }); }

  /* ---------------------------------------------------------------- what stays under the header (BD58) */

  /* In a box with data-stack, the row of choices stays under the header, then the head of the open section being read, then the head of its table.
     The head of a section is one line from the start, with the filters of that section in it, so nothing changes its place, its size or its shape while the page moves.
     Where the line has no room for the filters they stand below it and leave with the page.
     Everything is placed with position:sticky; this only says how high each part is and which section is being read. On a low window and on a phone only what fits stays. */
  function seat(part, head, wide) {
    var own = part.querySelector('.uix-own-rows');
    if (!own || own.parentElement === (wide ? head : part)) return;
    if (wide) head.querySelector('h2').after(own); else (part.querySelector(':scope > .uix-under') || head).after(own);
  }
  function stack() {
    if (big()) return;
    var wide = window.matchMedia('(min-width:1000px)').matches, bar = px(root, '--_bar');
    document.querySelectorAll('[data-stack]').forEach(function (box) {
      var row = box.querySelector(':scope > .uix-chips,:scope > .uix-held > .uix-chips'), high = row ? row.offsetHeight + 22 : 0, low = bar + high + 54 > window.innerHeight * 0.47, first = bar + (low ? 0 : high), now = '';
      box.toggleAttribute('data-low', low);
      box.style.setProperty('--_s1', first + 'px');
      var inside = box.querySelector('.uix-here');
      if (inside) now = here(inside, first);
      box.querySelectorAll('.uix-sec').forEach(function (part) {
        var head = part.querySelector(':scope > header'), at = part.getBoundingClientRect();
        if (!head || !at.height) return;
        seat(part, head, wide);
        part.style.setProperty('--_s2', first + (getComputedStyle(head).position === 'sticky' ? head.offsetHeight : 0) + 'px');
        part.toggleAttribute('data-stuck', getComputedStyle(head).position === 'sticky' && at.top < first - 1);
        part.toggleAttribute('data-gone', getComputedStyle(head).position === 'sticky' && at.top < first && at.bottom < first + head.offsetHeight);
        if (at.top <= first + 30 && at.bottom > first + 60) now = part.id;
      });
      if (row) mark(row, now);
    });
  }
  /* A page inside a frame cannot hold anything under this header, so the frame says where its sections are, and the board holds the row and the name for it.
     given: {name, all, clear, count(n, m), rows: [{id, label, n}], chosen, heads: [{id, title, top, end}]}. send(chosen) tells the frame. */
  var held = null;
  function parts(box, frame, given, send) {
    var key = JSON.stringify([given.rows, given.name, root.lang]);
    if (!given.rows || given.rows.length < 2) { box.replaceChildren(); held = null; return; }
    if (!held || held.key !== key || held.frame !== frame || !box.firstChild) {
      var chosen = given.chosen.slice(), first = true;
      var bar = look.chips(given.rows, { key: 'sections', all: given.all, clear: given.clear, name: given.name, count: function (n, m) { return given.count.replace('{n}', n).replace('{m}', m); } }, chosen, function (on) {
        if (!first) send(on.slice());
        first = false;
        return [on.length || given.rows.length, given.rows.length];
      });
      held = { key: key, frame: frame };
      box.replaceChildren(bar, el('div', { class: 'uix-here', hidden: true, 'aria-hidden': 'true' }, [el('p')]));
      bar.addEventListener('click', function (event) {
        if (!event.target.closest('[data-id],[data-clear]')) return;
        setTimeout(function () { var at = frame.getBoundingClientRect().top, start = px(box.parentElement, '--_s1'); if (at < start) window.scrollBy({ top: at - start - 8, behavior: calm() ? 'instant' : 'smooth' }); }, 60);
      });
    }
    held.heads = given.heads;
    later();
  }
  function here(node, first) {
    if (!held || !held.heads) return '';
    var top = held.frame.getBoundingClientRect().top, now = held.heads.filter(function (one) { return top + one.top <= first + 1 && top + one.end > first + 60; })[0];
    node.hidden = !now || top + now.top > first - 24;
    if (now && node.firstChild.textContent !== now.title) node.firstChild.textContent = now.title;
    return now ? now.id : '';
  }
  /* A filter that is used from under the header shows its answer from the start, not from where the page happened to be. */
  document.addEventListener('click', function (event) {
    var row = event.target.closest && event.target.closest('[data-stack] .uix-chips:not([data-opens])');
    if (!row || !event.target.closest('button') || row.closest('.uix-sec')) return;
    setTimeout(function () {
      var box = row.closest('[data-stack]'), first = Array.prototype.filter.call(box.querySelectorAll('.uix-sec'), function (one) { return one.getClientRects().length; })[0];
      if (first && first.getBoundingClientRect().top < px(box, '--_s1') - 1) go(first);
    }, 0);
  });
  /* The choice of the section being read gets one line under it and comes into view in its row. */
  function mark(row, now) {
    row.querySelectorAll('.uix-run > button').forEach(function (button) {
      var on = Boolean(now) && Boolean(button.dataset.id) && [button.dataset.id, 'uix-part-' + button.dataset.id, 's-' + button.dataset.id].indexOf(now) !== -1;
      if (on === button.hasAttribute('aria-current')) return;
      if (!on) { button.removeAttribute('aria-current'); return; }
      button.setAttribute('aria-current', 'location');
      var run = button.parentElement, a = button.getBoundingClientRect(), b = run.getBoundingClientRect();
      var ends = a.width > b.width - 110, rtl = getComputedStyle(run).direction === 'rtl';      /* one that is longer than the free run shows its start */
      if (a.left < b.left + 52 || a.right > b.right - 52) run.scrollBy({ left: !ends ? (a.left + a.right - b.left - b.right) / 2 : rtl ? a.right - b.right + 15 : a.left - b.left - 15, behavior: calm() ? 'instant' : 'smooth' });
    });
  }
  /* Where the free page starts for this element. */
  function top(node) {
    stack();
    var part = node.closest('.uix-sec'), head = node.matches('tr') && node.closest('table').tHead;
    if (!part || !part.closest('[data-stack]')) return px(root, '--_bar');
    return px(part, '--_s2') + (head && getComputedStyle(head.rows[0].cells[0]).position === 'sticky' ? head.offsetHeight : 0);
  }

  /* ---------------------------------------------------------------- back to a place (BD59) */

  /* The row or the card comes to the middle of the free page, and a red edge pulses on it for five seconds. With less motion the edge only stands there. */
  var coming = 0;
  function came(node, now) {
    if (!node) return;
    var free = Math.max(0, top(node)), foot = document.querySelector('.uix-foot'), low = foot && /sticky|fixed/.test(getComputedStyle(foot).position) ? foot.offsetHeight : 0, room = window.innerHeight - free - low;
    document.querySelectorAll('[data-came]').forEach(function (one) { one.removeAttribute('data-came'); });
    if (now !== 'stay') window.scrollTo({ top: node.getBoundingClientRect().top + window.scrollY - free - Math.max(14, (room - node.offsetHeight) / 2), behavior: now || calm() ? 'instant' : 'smooth' });
    node.setAttribute('data-came', '');
    clearTimeout(coming);
    coming = setTimeout(function () { node.removeAttribute('data-came'); }, 5600);
  }

  /* ---------------------------------------------------------------- back to the top (BD60) */

  var up = null;
  function rise() {
    if (!up) {
      up = el('button', { type: 'button', class: 'uix-up', id: 'uix-up', inert: true }, [look.icon('up')]);
      up.addEventListener('click', function () {
        window.scrollTo({ top: 0, behavior: calm() ? 'instant' : 'smooth' });
        var name = document.querySelector('main h1') || document.querySelector('main');
        if (!name) return;
        name.tabIndex = -1;
        name.focus({ preventScroll: true });
      });
      document.body.append(up);
    }
    var on = !big() && window.scrollY > window.innerHeight * 0.9, foot = document.querySelector('.uix-foot');
    if (up.title !== w('top')) { up.title = w('top'); up.setAttribute('aria-label', w('top')); }
    up.style.setProperty('--_foot', Math.max(0, foot ? window.innerHeight - foot.getBoundingClientRect().top : 0) + 'px');
    up.toggleAttribute('data-on', on);
    up.inert = !on;
  }

  var soon = 0;
  function later() { if (!soon) soon = requestAnimationFrame(function () { soon = 0; stack(); rise(); }); }
  window.addEventListener('scroll', later, { passive: true });
  window.addEventListener('resize', later);
  document.addEventListener('DOMContentLoaded', function () {
    new MutationObserver(later).observe(document.querySelector('main') || document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] });
    later();
  });

  window.UIXREAD = { leaf: leaf, sections: sections, still: still, go: go, stack: stack, top: top, came: came, parts: parts };
})();
