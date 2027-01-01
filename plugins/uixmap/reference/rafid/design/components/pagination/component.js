/* props: page, pages, label, variant (pages, short), state (hover, focus, pressed, loading, disabled), go (a screen and state) ; sends the event "c-pagination" with the page number; uses: - */
(function () {
  function draw(props, ctx) {
    var pages = Math.max(1, Number(props.pages) || 1), page = Math.min(pages, Math.max(1, Number(props.page) || 1));
    var busy = props.state === 'loading', off = props.state === 'disabled', forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    var press = function (to, inner, name, now, stop) {
      return '<button type="button" class="c-pagination-page' + (now ? forced : '') + '" data-page="' + to + '" ' + (props.go ? UIX.html`data-go="${props.go}"` : 'data-act="c-pagination-go"') +
        ' aria-label="' + name + '"' + (now ? ' aria-current="page"' : '') + (off || stop ? ' disabled' : busy ? ' aria-disabled="true"' : '') + '>' + inner + '</button>';
    };
    var shown = [], at, near = [1, page - 1, page, page + 1, pages];
    for (at = 1; at <= pages; at += 1) if (near.indexOf(at) !== -1 || pages < 8) shown.push(at);
    var list = shown.map(function (one, place) {
      var gap = place && one - shown[place - 1] > 1 ? '<li class="c-pagination-item c-pagination-gap" aria-hidden="true">\u2026</li>' : '';
      return gap + '<li class="c-pagination-item">' + press(one, ctx.n(one), ctx.t('c.pagination.page', { n: one }), one === page) + '</li>';
    }).join('');
    return UIX.html`<nav class="c-pagination${props.variant === 'short' ? ' c-pagination-short' : ''}${busy ? ' is-loading' : ''}" data-now="${page}" data-pages="${pages}" data-variant="${props.variant}" aria-label="${props.label || ctx.t('c.pagination.label')}">` +
      press(page - 1, '<span class="c-pagination-before">' + ctx.icon('chevron-end') + '</span>', ctx.t('c.pagination.before'), false, page === 1) +
      '<ul class="c-pagination-list">' + list + '</ul><p class="c-pagination-now" role="status">' + (busy ? ctx.t('c.pagination.loading') : ctx.t('c.pagination.now', { n: page, total: pages })) + '</p>' +
      press(page + 1, '<span class="c-pagination-after">' + ctx.icon('chevron-end') + '</span>', ctx.t('c.pagination.after'), false, page === pages) + '</nav>';
  }
  UIX.component('pagination', draw);
  /* The pressed control may be gone or off after the drawing, so the focus goes to it or to the current page. */
  UIX.action('c-pagination-go', function (el, ctx) {
    var nav = el.closest('.c-pagination'), to = Number(el.dataset.page), name = el.getAttribute('aria-label'), box = document.createElement('div');
    box.innerHTML = draw({ page: to, pages: nav.dataset.pages, variant: nav.dataset.variant, label: nav.getAttribute('aria-label') }, ctx);
    var next = box.firstElementChild;
    nav.replaceWith(next);
    var buttons = Array.prototype.slice.call(next.querySelectorAll('button'));
    var same = buttons.filter(function (one) { return !one.disabled && one.getClientRects().length && one.getAttribute('aria-label') === name; })[0];
    (same || buttons.filter(function (one) { return !one.disabled && one.getClientRects().length; })[0] || next).focus();
    next.dispatchEvent(new CustomEvent('c-pagination', { bubbles: true, detail: { page: to } }));
  });
})();
