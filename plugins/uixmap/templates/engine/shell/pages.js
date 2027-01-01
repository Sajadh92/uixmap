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
  function speak(words, ctx) {
    var ui = (UIX.host || {}).ui || {}, wanted = ui.lang || ctx.lang, lang = words[wanted] ? wanted : 'en';
    if (ui.theme) document.documentElement.setAttribute('data-ui', ui.theme);
    return { lang: lang, dir: lang === 'ar' ? 'rtl' : 'ltr', words: words[lang],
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
      heads: Array.prototype.filter.call(all, function (part) { return !part.hidden; }).map(function (part) { var box = part.getBoundingClientRect(); return { id: part.dataset.partId, title: part.querySelector('h2').textContent, top: box.top + window.scrollY, end: box.bottom + window.scrollY }; }) }, '*');
  }
  window.addEventListener('message', function (event) {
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
      only ? '' : html`<p><span role="status"></span><button type="button" data-act="${given.act}" data-clear disabled aria-label="${own.clear}" title="${own.clear}">${UIX.raw(CLOSE)}</button></p>${UIX.raw(way.outerHTML)}`}</div>`;
  }
  /* The row after a press: what is lit, how many are shown, and the X. */
  function light(box, chosen, shown, all) {
    var one = window.UIXLOOK.single(box.querySelectorAll('[data-id]').length - 1) || window.UIXLOOK.alone(box.dataset.key), end = box.querySelector('p');
    box.setAttribute('role', one ? 'radiogroup' : 'group');
    box.querySelectorAll('[data-id]').forEach(function (button) { window.UIXLOOK.press(button, button.dataset.id ? chosen.indexOf(button.dataset.id) !== -1 : !chosen.length, one); });
    if (!end) return;
    end.querySelector('[data-clear]').disabled = !chosen.length;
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
  /* given: {kind, say: speak(), lead, tools, blocks: [{id, code, title, lead, n, body, short}], none}. "short" is a section with little in it. */
  function page(given) {
    var html = UIX.html, say = given.say, own = WORDS[say.lang], blocks = given.blocks;
    return html`<main class="uix-ui uix-fluid t-${given.kind}-page" lang="${say.lang}" dir="${say.dir}">
      ${given.lead ? html`<p class="uix-page-lead">${given.lead}</p>` : ''}${given.tools || ''}
      ${blocks.length > 1 && !outside() ? row({ key: 'sections', act: 'uix-pick', lang: say.lang, name: own.name, chosen: [], rows: blocks.map(function (one) { return { id: one.id, label: one.chip || one.title, n: one.n }; }) }) : ''}
      ${blocks.length ? '' : html`<p class="uix-none">${given.none || ''}</p>`}
      ${blocks.map(function (one) {
        var id = 't-' + given.kind + '-' + one.id;
        return html`<section class="uix-sec" id="${id}" data-part-id="${one.id}" data-chip="${bare(one.chip || one.title)}"${one.n === undefined ? '' : html` data-n="${one.n}"`}${one.short ? UIX.raw(' data-short') : ''} aria-labelledby="${id}-h"><header><div><h2 id="${id}-h">${one.code ? html`<span class="uix-no">${one.code}</span> ` : ''}${one.title}</h2>${one.lead ? html`<p>${one.lead}</p>` : ''}</div></header>${one.body}</section>`;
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
