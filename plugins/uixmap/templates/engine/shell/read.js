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
      el('header', {}, [el('div', {}, [el('h2', { id: name }, [button]), given.lead ? el('p', { dir: 'auto', text: given.lead }) : null]), given.small ? el('small', { text: given.small }) : null, look.icon('down')]), body]);
  }
  /* What the reader pressed stays where it is on the screen while the rest of the page opens or closes. */
  function still(node, run) {
    var was = node.getBoundingClientRect().top;
    run();
    window.scrollBy({ top: node.getBoundingClientRect().top - was, behavior: 'instant' });
  }
  /* rows: [{id, label, n, node: a leaf}]. words: those of look.chips. chosen: the ids of the open sections, kept by the caller. title: the head above the list.
     count(open ids) returns [shown, total]. The row of choices and the heads say the same thing at all times. Returns {bar, open(node), set(ids)}. */
  function sections(rows, words, chosen, title, count) {
    var all = el('button', { type: 'button', class: 'uix-all' }, [look.icon('down'), el('span')]);
    var draw = function (on) {
      rows.forEach(function (row) {
        var open = on.indexOf(row.id) !== -1, body = row.node.querySelector('.uix-leaf-b');
        row.node.toggleAttribute('data-open', open);
        row.node.querySelector('h2 button').setAttribute('aria-expanded', String(open));
        if (open) body.removeAttribute('hidden'); else body.setAttribute('hidden', 'until-found');
      });
      var every = on.length >= rows.length;
      all.toggleAttribute('data-open', every);
      all.lastChild.textContent = w(every ? 'close' : 'open');
      look.layAll(document);
      stack();
      return count(on);
    };
    var bar = look.chips(rows, Object.assign({ opens: true, opened: function (id) { go(rows.filter(function (row) { return row.id === id; })[0].node); } }, words), chosen, draw);
    var set = function (ids) { chosen.splice.apply(chosen, [0, chosen.length].concat(ids)); bar.redraw(); };
    /* Where the row takes one choice, opening one closes the others. */
    var open = function (node) {
      var row = node && rows.filter(function (one) { return one.node.contains(node); })[0];
      if (!row || chosen.indexOf(row.id) !== -1) return;
      set(rows.length <= 2 || look.alone(words.key) ? [row.id] : chosen.concat(row.id));
    };
    rows.forEach(function (row) {
      row.node.querySelector('header').addEventListener('click', function (event) {
        if (!event.target.closest('button') && String(window.getSelection())) return;      /* somebody marks the words of the head */
        still(row.node.hasAttribute('data-open') ? row.node : row.node.querySelector('header'), function () { if (chosen.indexOf(row.id) === -1) open(row.node); else set(chosen.filter(function (id) { return id !== row.id; })); });
      });
      row.node.querySelector('.uix-leaf-b').addEventListener('beforematch', function () { open(row.node); });
    });
    all.addEventListener('click', function () { still(all, function () { set(chosen.length >= rows.length ? [] : rows.map(function (row) { return row.id; })); }); });
    if (rows.length > 1) title.append(all);
    return { bar: bar, open: open, set: set };
  }
  function go(node) { stack(); node.scrollIntoView({ block: 'start', behavior: calm() ? 'instant' : 'smooth' }); }

  /* ---------------------------------------------------------------- what stays under the header (BD58) */

  /* In a box with data-stack, the row of choices stays under the header, then the head of the section being read, in the same line the filters of that section, then the head of its table.
     Everything is placed with position:sticky; this only says how high each part is and which section is being read. On a low window and on a phone only what fits stays. */
  function stack() {
    if (big()) return;
    var wide = window.matchMedia('(min-width:1000px) and (min-height:700px)').matches, bar = px(root, '--_bar');
    document.querySelectorAll('[data-stack]').forEach(function (box) {
      var row = box.querySelector(':scope > .uix-chips,:scope > .uix-held > .uix-chips'), high = row ? row.offsetHeight + 22 : 0, low = bar + high + 54 > window.innerHeight * 0.47, first = bar + (low ? 0 : high), now = '';
      box.toggleAttribute('data-low', low);
      box.style.setProperty('--_s1', first + 'px');
      var inside = box.querySelector('.uix-here');
      if (inside) now = here(inside, first);
      box.querySelectorAll('.uix-sec').forEach(function (part) {
        var head = part.querySelector(':scope > header'), at = part.getBoundingClientRect();
        if (!head || !at.height) return;
        var own = wide && part.querySelector('.uix-own-rows'), name = head.querySelector('h2'), line = Math.max(own ? 66 : 0, name.offsetTop + name.offsetHeight + 9), open = !part.classList.contains('uix-leaf') || part.hasAttribute('data-open');
        var stuck = open && head.getBoundingClientRect().top <= first + 1 && at.top < first - 1 && at.bottom > first + line;
        head.toggleAttribute('data-stuck', stuck);
        head.style.setProperty('--_line', line + 'px');
        part.style.setProperty('--_s2', first + (open ? line : 0) + 'px');
        if (at.top <= first + 30 && at.bottom > first + 10) now = part.id;
        if (!own) return;
        var end = 36;
        head.querySelectorAll(':scope > small,:scope > .uix-ic').forEach(function (one) { end += one.offsetWidth + 20; });
        own.toggleAttribute('data-stuck', stuck && own.getBoundingClientRect().top <= first + 12);
        part.style.setProperty('--_name', (name.firstElementChild || name).offsetWidth + 44 + 'px');
        part.style.setProperty('--_end', end + 'px');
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
      box.replaceChildren(bar, el('div', { class: 'uix-here', hidden: true, 'aria-hidden': 'true' }, [el('p', { dir: 'auto' })]));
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
  /* The choice of the section being read is underlined and comes into view in its row. */
  function mark(row, now) {
    row.querySelectorAll('.uix-run > button').forEach(function (button) {
      var on = Boolean(now) && Boolean(button.dataset.id) && [button.dataset.id, 'uix-part-' + button.dataset.id, 's-' + button.dataset.id].indexOf(now) !== -1;
      if (on === button.hasAttribute('aria-current')) return;
      if (!on) { button.removeAttribute('aria-current'); return; }
      button.setAttribute('aria-current', 'location');
      var run = button.parentElement, a = button.getBoundingClientRect(), b = run.getBoundingClientRect();
      if (a.left < b.left + 30 || a.right > b.right - 30) run.scrollBy({ left: (a.left + a.right - b.left - b.right) / 2, behavior: calm() ? 'instant' : 'smooth' });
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
