/* A page with a title, a toolbar part, two facts and one list. props: title, rows, empty */
UIX.template('list-page', function (page, ctx) {
  var props = page.props;
  var rows = props.rows || [];
  var ready = ctx.is('default');
  var admin = ctx.can('admin');
  var total = rows.reduce(function (sum, row) { return sum + Number(row.price || 0); }, 0);
  var body = '';
  if (ctx.is('loading')) body = ctx.c('state-box', {variant: 'loading'});
  else if (ctx.is('error')) body = ctx.c('state-box', {variant: 'error'});
  else if (ctx.is('empty') || !rows.length) body = ctx.c('state-box', {variant: 'empty'});
  else {
    body = ctx.c('list-row', {variant: 'head', action: admin}) + '<div role="list">' + rows.map(function (row) {
      return ctx.c('list-row', {name: row.name, note: row.note, price: row.price, action: admin});
    }).join('') + '</div>';
  }
  var facts = ready && rows.length ? '<dl class="t-list-page-facts">' +
    '<div class="t-list-page-fact"><dt>' + ctx.t('list.count') + '</dt><dd>' + ctx.n(rows.length) + '</dd></div>' +
    '<div class="t-list-page-fact"><dt>' + ctx.t('list.total') + '</dt><dd>' + ctx.n(total) + '</dd></div></dl>' :
    '<div class="t-list-page-facts"></div>';
  return UIX.html`<main class="t-list-page"><header class="t-list-page-top"><h1 class="t-list-page-title">${props.title}</h1><div class="t-list-page-tools">${UIX.raw(ctx.part('toolbar'))}</div></header>${UIX.raw(facts)}<p class="t-list-page-hint" data-review="note" role="status" hidden>${UIX.raw(ctx.t('list.sample'))}</p><section class="t-list-page-panel">${UIX.raw(body)}</section></main>`;
});

/* This sample has one screen, so Add and Edit say so in a review note. */
UIX.action('next-step', function (el) {
  var hint = el.ownerDocument.querySelector('.t-list-page-hint');
  if (hint) hint.hidden = false;
});

function markAll(root, selector) {
  var found = Array.prototype.slice.call(root.querySelectorAll(selector));
  found.forEach(function (el) { el.classList.add('is-marked'); });
  return function () { found.forEach(function (el) { el.classList.remove('is-marked'); }); };
}
UIX.rule('row-actions', function (root) { return markAll(root, '.c-list-row-action'); });
UIX.rule('price-column', function (root) { return markAll(root, '[role="listitem"] .c-list-row-price'); });
