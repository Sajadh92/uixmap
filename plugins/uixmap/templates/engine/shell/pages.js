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
    var box = page.querySelector('[data-sections]');
    if (!box) return;
    box.querySelectorAll('[data-id]').forEach(function (button) {
      window.UIXLOOK.press(button, button.dataset.id ? chosen.indexOf(button.dataset.id) !== -1 : !chosen.length);
    });
    if (box.getAttribute('role') === 'radiogroup') return;
    box.querySelector('[data-clear]').hidden = !chosen.length;
    box.querySelector('[role="status"]').parentNode.hidden = !chosen.length;
    window.UIXLOOK.tally(box.querySelector('[role="status"]'), [shown, all], fill(box.dataset.count, shown, all));
  }
  UIX.action('uix-pick', function (button) {
    var id = button.dataset.id, at = chosen.indexOf(id), box = button.closest('.uix-chips');
    if (!id) chosen = [];
    else if (box.getAttribute('role') === 'radiogroup') chosen = [id];
    else if (at === -1) chosen.push(id);
    else chosen.splice(at, 1);
    pick();
    window.UIXLOOK.layAll(document);
    if (button.hidden) box.querySelector('[data-id=""]').focus();
  });

  /* A link to a place in a hidden section shows everything first. It runs before the frame follows the link. */
  document.addEventListener('click', function (event) {
    var link = event.target.closest('.uix-fluid a[href^="#"]'), to = link && document.getElementById(decodeURIComponent(link.getAttribute('href').slice(1)));
    if (to && to.closest('[hidden]')) { chosen = []; pick(); window.UIXLOOK.layAll(document); }
  }, true);

  /* given: {kind, say: speak(), lead, tools, blocks: [{id, code, title, lead, n, body, short}], none}. "short" is a section with little in it. */
  function page(given) {
    var html = UIX.html, say = given.say, own = WORDS[say.lang], blocks = given.blocks, only = window.UIXLOOK.single(blocks.length);
    var state = function (on) { return UIX.raw(only ? ' role="radio" aria-checked="' + on + '" tabindex="' + (on ? 0 : -1) + '"' : ' aria-pressed="' + on + '"'); };
    return html`<main class="uix-ui uix-fluid t-${given.kind}-page" lang="${say.lang}" dir="${say.dir}">
      ${given.lead ? html`<p class="uix-page-lead">${given.lead}</p>` : ''}${given.tools || ''}
      ${blocks.length > 1 ? html`<div class="uix-chips" data-sections role="${only ? 'radiogroup' : 'group'}" aria-label="${own.name}" data-count="${own.count}"><div class="uix-rail"><div class="uix-run">
        <button type="button" data-act="uix-pick" data-id=""${state(true)}>${own.all}</button>${blocks.map(function (one) {
          return html`<button type="button" data-act="uix-pick" data-id="${one.id}"${state(false)}><span>${one.chip || one.title}</span>${one.n === undefined ? '' : html`<small>${one.n}</small>`}</button>`;
        })}</div></div>${only ? '' : html`<p hidden><span role="status"></span><button type="button" data-act="uix-pick" data-clear hidden aria-label="${own.clear}" title="${own.clear}">${UIX.raw(CLOSE)}</button></p>`}</div>` : ''}
      ${blocks.length ? '' : html`<p class="uix-none">${given.none || ''}</p>`}
      ${blocks.map(function (one) {
        var id = 't-' + given.kind + '-' + one.id;
        return html`<section class="uix-sec" id="${id}" data-part-id="${one.id}"${one.short ? UIX.raw(' data-short') : ''} aria-labelledby="${id}-h"><header><div><h2 id="${id}-h">${one.code ? html`<span class="uix-no">${one.code}</span> ` : ''}${one.title}</h2>${one.lead ? html`<p>${one.lead}</p>` : ''}</div></header>${one.body}</section>`;
      })}</main>`;
  }
  /* A box that holds things of the project in its own font and colours. "ctx" gives the language and the theme. */
  function paper(ctx, name) {
    var theme = ((UIX.data || {}).themes || []).filter(function (one) { return one.id === ctx.theme; })[0] || {};
    return UIX.html`class="uix-paper ${name || ''}" lang="${ctx.lang}" dir="${ctx.dir}" style="color-scheme:${theme.kind === 'dark' || theme.kind === 'dim' ? 'dark' : 'light'}"`;
  }

  window.UIXPAGE = { speak: speak, page: page, paper: paper };
  if (window.MutationObserver && document.documentElement) {
    var ready = function () {
      new MutationObserver(function () { pick(); window.UIXLOOK.layAll(document); }).observe(document.body, { childList: true });
    };
    if (document.body) ready(); else document.addEventListener('DOMContentLoaded', ready);
  }
})();
