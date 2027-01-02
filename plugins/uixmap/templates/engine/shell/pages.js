/* The common body of the pages that UIX-Map draws inside a frame: logo, design system, texts, journeys and backend.
   Filter chips first, then one section after another. The board page above already shows the title and the figures.
   Words of UIX-Map follow the language of the board. Texts of the project stand in a box of their own (class "uix-paper"). */
(function () {
  'use strict';

  var WORDS = {
    en: { all: 'All', clear: 'Clear', name: 'Sections', count: 'Showing {n} of {m}' },
    ar: { all: 'الكل', clear: 'مسح', name: 'الأقسام', count: 'المعروض {n} من {m}' }
  };
  var chosen = [];                /* sections that the reader picked. It outlives a new drawing. */
  var CLOSE = '<svg class="uix-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';

  function fill(text, n, m) {
    return String(text).replace('{n}', function () { return n; }).replace('{m}', function () { return m; });
  }
  /* {lang, dir, w}: the words of a page in the language of the board, or in the language of the frame when nobody gave one. */
  var written = '';               /* the data of the page as the build wrote it, and nothing of it is changed for good */
  /* The same objects get the new words, so a template that already holds a part of the data shows them too. */
  function into(old, now) {
    Object.keys(now).forEach(function (key) {
      if (now[key] && old[key] && typeof now[key] === 'object' && typeof old[key] === 'object') into(old[key], now[key]);
      else old[key] = now[key];
    });
  }
  function speak(words, ctx) {
    var ui = (UIX.host || {}).ui || {}, wanted = ui.lang || ctx.lang, lang = words[wanted] ? wanted : 'en';
    written = written || JSON.stringify(UIX.data || {});
    var now = JSON.parse(written);
    window.UIXLOOK.spoken(now, (now.words || {})[lang]);
    into(UIX.data || {}, now);
    if (ui.theme) document.documentElement.setAttribute('data-ui', ui.theme);
    return { lang: lang, dir: lang === 'ar' ? 'rtl' : 'ltr', words: words[lang],
      /* "@key" is a text of the product. It is shown in the language of the board, so a line never holds two languages. Anything else is written as it is. */
      say: function (value) {
        var text = String(value === undefined || value === null ? '' : value), key = text.slice(1), own = (((UIX.data || {}).strings || {})[lang] || {})[key];
        if (text.charAt(0) !== '@') return UIX.html`<bdi>${text}</bdi>`;
        if (typeof own === 'string') return UIX.html`<bdi lang="${lang}">${own}</bdi>`;
        return UIX.html`<span lang="${ctx.lang}" dir="${ctx.dir}">${ctx.t(key)}</span>`;
      },
      w: function (key, n, m) { var text = words[lang][key]; return typeof text === 'string' ? fill(text, n, m) : text; } };
  }

  /* Two short sections that follow each other share one row, so neither leaves an empty side. */
  function pair(page) {
    var open = null;
    page.querySelectorAll('.uix-sec[data-part-id]').forEach(function (part) {
      part.removeAttribute('data-half');
      if (part.hidden) return;
      if (!part.hasAttribute('data-short')) { open = null; return; }
      if (!open) { open = part; return; }
      open.setAttribute('data-half', '');
      part.setAttribute('data-half', '');
      open = null;
    });
  }
  /* Shows the chosen sections. Nothing chosen means that all are shown. */
  function pick() {
    var page = document.querySelector('.uix-fluid'), shown = 0, all = 0;
    if (!page) return;
    var known = Array.prototype.map.call(page.querySelectorAll('.uix-sec[data-part-id]'), function (part) { return part.dataset.partId; });
    chosen = chosen.filter(function (id) { return known.indexOf(id) !== -1; });
    page.querySelectorAll('.uix-sec[data-part-id]').forEach(function (part) {
      part.hidden = chosen.length > 0 && chosen.indexOf(part.dataset.partId) === -1;
      all += 1;
      shown += part.hidden ? 0 : 1;
    });
    pair(page);
    tell();
    var box = page.querySelector('.uix-chips[data-key="sections"]');
    if (!box) return;
    light(box, chosen, shown, all);
  }
  /* On a board the row of the sections stands above the frame, where it can follow the reader, so the board hears what is here and where (BD58). */
  function outside() { return Boolean(UIX.host && UIX.host.holds); }
  function tell() {
    var page = document.querySelector('.uix-fluid');
    if (!page || !outside()) return;
    var own = WORDS[page.lang] || WORDS.en, all = page.querySelectorAll('.uix-sec[data-part-id]');
    window.parent.postMessage({ uix: 1, type: 'parts', name: own.name, all: own.all, clear: own.clear, count: own.count, chosen: chosen,
      rows: Array.prototype.map.call(all, function (part) { return { id: part.dataset.partId, label: part.dataset.chip, n: part.dataset.n || undefined }; }),
      heads: Array.prototype.filter.call(all, function (part) { return !part.hidden; }).map(headOf) }, '*');
  }
  function seen(node) { return node.getClientRects().length > 0; }
  function place(node) { var box = node.getBoundingClientRect(); return { top: box.top + window.scrollY, end: box.bottom + window.scrollY, x: box.left, w: box.width, high: box.height }; }
  /* One section for the board around this page: where it is, its own filter, its groups and the heads of its tables. The board draws from it what stays under its header (BD58).
     A group is a heading over the full width. Headings side by side are read together, so neither of them is the one being read. */
  function headOf(part) {
    var title = part.querySelector('h2'), code = (title.querySelector('.uix-no') || {}).textContent || '', own = part.querySelector(':scope > header .uix-own-rows > .uix-chips'), full = part.clientWidth;
    var over = Array.prototype.filter.call(part.querySelectorAll('h3,h4'), function (node) { return seen(node) && !node.closest('.uix-card,.uix-paper,article') && node.parentElement.getBoundingClientRect().width > full * 0.9; });
    var groups = over.map(function (node, at) {
      var next = over.slice(at + 1).filter(function (two) { return two.localName <= node.localName; })[0];
      return { title: node.textContent.trim(), level: Number(node.localName.slice(1)), top: place(node).top, end: next ? place(next).top : place(part).end };
    });
    var tables = Array.prototype.filter.call(part.querySelectorAll('table'), function (node) { return node.tHead && seen(node.tHead) && !node.closest('.uix-card,.uix-paper,article') && getComputedStyle(node.tHead).position !== 'absolute'; }).map(function (node) {
      var box = place(node), head = place(node.tHead), around = place(node.parentElement), first = Math.max(box.x, around.x);
      return { top: head.top, end: box.end, high: head.high, x: first, w: Math.min(box.x + box.w, around.x + around.w) - first,
        cells: Array.prototype.map.call(node.tHead.rows[node.tHead.rows.length - 1].cells, function (cell) { var at = place(cell), style = getComputedStyle(cell); return { text: cell.textContent.trim(), x: at.x - first, w: at.w, start: parseFloat(style.paddingInlineStart) || 0, mono: Boolean(cell.querySelector('[dir="ltr"]')), mid: style.textAlign === 'center' }; }) };
    });
    return Object.assign(place(part), { id: part.dataset.partId, code: code, title: title.textContent.slice(code.length).trim(), line: place(title).top, groups: groups, tables: tables, row: own && seen(own) ? rowOf(own) : null });
  }
  /* A row of choices in words, so that the board can show the same one. A press there comes back as a press here. */
  function rowOf(box) {
    var lit = function (button) { return button.getAttribute('aria-pressed') === 'true' || button.getAttribute('aria-checked') === 'true'; }, num = box.querySelector('p .uix-num'), clear = box.querySelector('[data-clear]');
    return { key: box.dataset.key, name: box.getAttribute('aria-label'), label: box.querySelector('em').textContent, role: box.getAttribute('role'), now: num ? num.textContent : '', said: num ? num.nextSibling.textContent : '', off: !clear || clear.disabled, clear: clear ? clear.title : '',
      rows: Array.prototype.map.call(box.querySelectorAll('.uix-run > [data-id]'), function (one) { var n = one.querySelector('small'); return { id: one.dataset.id, label: one.firstElementChild.textContent, n: n ? n.textContent : '', on: lit(one) }; }),
      ways: Array.prototype.map.call(box.querySelectorAll('[data-way]'), function (one) { return { id: one.dataset.way, title: one.title, on: lit(one) }; }) };
  }
  function pressed(given) {
    var box = document.querySelector('.uix-chips[data-key="' + CSS.escape(String(given.key)) + '"]'), name = { id: 'data-id', way: 'data-way', clear: 'data-clear' }[given.what];
    var button = box && name && Array.prototype.filter.call(box.querySelectorAll('[' + name + ']'), function (one) { return given.what === 'clear' || one.getAttribute(name) === String(given.id); })[0];
    if (button) button.click();
    tell();
  }
  /* A filter, a wider column or a table pulled sideways changes what the board has to draw. */
  ['click', 'scroll'].forEach(function (name) { document.addEventListener(name, function () { setTimeout(tell, 0); }, true); });
  window.addEventListener('message', function (event) {
    if (event.source === window.parent && event.data && event.data.uix === 1 && event.data.type === 'press') { pressed(event.data); return; }
    if (event.source !== window.parent || !event.data || event.data.uix !== 1 || event.data.type !== 'parts') return;
    chosen = (event.data.chosen || []).map(String);
    pick();
    window.UIXLOOK.layAll(document);
    tell();
  });
  /* The row of choices of a page, the same as on every board: {key, act, lang, name, rows: [{id, label, n}], all, total, chosen}. */
  function row(given) {
    var html = UIX.html, look = window.UIXLOOK, own = WORDS[given.lang], only = look.single(given.rows.length), one = only || look.alone(given.key);
    var button = function (id, label, n) {
      var on = id ? given.chosen.indexOf(id) !== -1 : !given.chosen.length;
      return html`<button type="button" data-act="${given.act}" data-id="${id}"${UIX.raw(one ? ' role="radio" aria-checked="' + on + '" tabindex="' + (on ? 0 : -1) + '"' : ' aria-pressed="' + on + '"')}><span>${label}</span>${n === undefined ? '' : html`<small>${n}</small>`}</button>`;
    }, way = look.way(given.key, given.lang);
    Array.prototype.forEach.call(way.children, function (two) { two.setAttribute('data-act', given.act); });
    return html`<div class="uix-chips" data-key="${given.key}" role="${one ? 'radiogroup' : 'group'}" aria-label="${given.name}" data-count="${own.count}">${UIX.raw(look.label(given.short || given.name).outerHTML)}<div class="uix-rail"><div class="uix-run" data-scroll-x="ok">${button('', given.all || own.all, given.total)}${given.rows.map(function (two) { return button(two.id, two.label, two.n); })}</div></div>${
      only ? '' : html`<p data-off><span role="status"></span><button type="button" data-act="${given.act}" data-clear disabled aria-label="${own.clear}" title="${own.clear}">${UIX.raw(CLOSE)}</button></p>${UIX.raw(way.outerHTML)}`}</div>`;
  }
  /* The row after a press: what is lit, how many are shown, and the X. */
  function light(box, chosen, shown, all) {
    var one = window.UIXLOOK.single(box.querySelectorAll('[data-id]').length - 1) || window.UIXLOOK.alone(box.dataset.key), end = box.querySelector('p');
    box.setAttribute('role', one ? 'radiogroup' : 'group');
    box.querySelectorAll('[data-id]').forEach(function (button) { window.UIXLOOK.press(button, button.dataset.id ? chosen.indexOf(button.dataset.id) !== -1 : !chosen.length, one); });
    if (!end) return;
    end.querySelector('[data-clear]').disabled = !chosen.length;
    end.toggleAttribute('data-off', !chosen.length);      /* nothing to count and nothing to clear: they are not there, and keep no room (BD53) */
    window.UIXLOOK.tally(end.querySelector('[role="status"]'), [shown, all], fill(box.dataset.count, shown, all));
  }
  /* What is chosen after a press on any button of the row. */
  function next(button, chosen) {
    var look = window.UIXLOOK, box = button.closest('.uix-chips'), most = box.querySelectorAll('[data-id]').length - 1;
    if (button.dataset.way) return look.turn(button, chosen);
    if (button.hasAttribute('data-clear')) box.querySelector('[data-id=""]').focus();
    return look.taken(button.dataset.id, chosen, look.single(most) || look.alone(box.dataset.key), most);
  }
  UIX.action('uix-pick', function (button) {
    chosen = next(button, chosen);
    pick();
    window.UIXLOOK.layAll(document);
  });

  /* A link to a place in a hidden section shows everything first. It runs before the frame follows the link. */
  document.addEventListener('click', function (event) {
    var link = event.target.closest('.uix-fluid a[href^="#"]'), to = link && document.getElementById(decodeURIComponent(link.getAttribute('href').slice(1)));
    if (to && to.closest('[hidden]')) { chosen = []; pick(); window.UIXLOOK.layAll(document); }
  }, true);

  /* The words of a title, without the marks of its language: a name for a chip of the board around this page. */
  function bare(title) {
    var marks = { lt: '<', gt: '>', quot: '"', '#39': "'", amp: '&' };
    if (!/^<(?:span|bdi)\b/.test(String(title))) return title;
    return String(title).replace(/<[^>]*>/g, '').replace(/&(lt|gt|quot|#39|amp);/g, function (all, name) { return marks[name]; });
  }
  /* given: {kind, say: speak(), lead, tools, blocks: [{id, code, title, lead, n, body, short, row}], none}. "short" is a section with little in it. "row" is the filter of the section: it stands in the line of its title. */
  function page(given) {
    var html = UIX.html, say = given.say, own = WORDS[say.lang], blocks = given.blocks;
    return html`<main class="uix-ui uix-fluid t-${given.kind}-page" lang="${say.lang}" dir="${say.dir}">
      ${given.lead ? html`<p class="uix-page-lead">${given.lead}</p>` : ''}${given.tools || ''}
      ${blocks.length > 1 && !outside() ? row({ key: 'sections', act: 'uix-pick', lang: say.lang, name: own.name, chosen: [], rows: blocks.map(function (one) { return { id: one.id, label: one.chip || one.title, n: one.n }; }) }) : ''}
      ${blocks.length ? '' : html`<p class="uix-none">${given.none || ''}</p>`}
      ${blocks.map(function (one) {
        var id = 't-' + given.kind + '-' + one.id;
        return html`<section class="uix-sec" id="${id}" data-part-id="${one.id}" data-chip="${bare(one.chip || one.title)}"${one.n === undefined ? '' : html` data-n="${one.n}"`}${one.short ? UIX.raw(' data-short') : ''} aria-labelledby="${id}-h"><header><div><div class="uix-named"${one.row ? UIX.raw(' data-row') : ''}><h2 id="${id}-h">${one.code ? html`<span class="uix-no">${one.code}</span> ` : ''}${one.title}</h2>${one.row ? html`<div class="uix-own-rows">${one.row}</div>` : ''}</div>${one.lead ? html`<p>${one.lead}</p>` : ''}</div></header>${one.body}</section>`;
      })}</main>`;
  }
  /* A box that holds things of the project in its own font and colours. "ctx" gives the language and the theme. */
  function paper(ctx, name) {
    var theme = ((UIX.data || {}).themes || []).filter(function (one) { return one.id === ctx.theme; })[0] || {};
    return UIX.html`class="uix-paper ${name || ''}" lang="${ctx.lang}" dir="${ctx.dir}" style="color-scheme:${theme.kind === 'dark' || theme.kind === 'dim' ? 'dark' : 'light'}"`;
  }

  window.UIXPAGE = { speak: speak, page: page, paper: paper, row: row, light: light, next: next };
  if (window.MutationObserver && document.documentElement) {
    var ready = function () {
      new MutationObserver(function () { pick(); window.UIXLOOK.layAll(document); }).observe(document.body, { childList: true });
      if (window.ResizeObserver) new ResizeObserver(tell).observe(document.body);
    };
    if (document.body) ready(); else document.addEventListener('DOMContentLoaded', ready);
  }
})();
