/* props: title, note, columns and rows (see table), card (the row keys: {title, over, text, value}), view (table, cards; without it a phone shows the cards and a wide page the table, when card is given), select (rows are picked in the table), search (label), result, filters ([select props]), sort (select props; seen with the cards when the columns sort), create (label), createAct, createGo, editors (roles that may change things), page, pages, words ({first, none, error, denied: {title, text, action}}); parts: tools (more buttons), bulk (actions for the picked rows; seen while a row is picked); states: default, loading, empty, first, none, error, denied, offline; uses: button, card, pagination, search-field, select, state-box, table */
UIX.template('list-page', function (page, ctx) {
  var props = page.props, rows = props.rows || [], columns = props.columns || [], words = props.words || {};
  var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? UIX.raw('{{t:' + value.slice(1) + '}}') : value; };
  var part = function (name) { return ctx.page && ctx.page.parts && name in ctx.page.parts ? ctx.part(name) : ''; };
  var may = !props.editors || props.editors.indexOf(ctx.role) !== -1;
  /* No rows at all is another message than no rows for this filter. */
  var state = ctx.is('default') && !rows.length ? 'empty' : ctx.state, ready = state === 'default', shut = ctx.is('denied');
  var create = props.create && may && !shut ? { label: say(props.create), act: props.createAct, go: props.createGo } : null;
  var keys = props.card || {}, wide = props.view !== 'cards', narrow = !wide || (props.view !== 'table' && Boolean(props.card)), both = wide && narrow;
  var named = function (key) { return say((columns.filter(function (one) { return one.key === key; })[0] || {}).label); };
  var show = function (table, cards) { return both ? '<div class="t-list-page-wide">' + table + '</div><div class="t-list-page-narrow">' + cards + '</div>' : wide ? table : cards; };
  var body;
  if (state === 'loading') body = show(ctx.c('table', { caption: say(props.title), columns: columns, state: 'loading' }), '<div class="t-list-page-cards">' + new Array(4).join(ctx.c('card', { state: 'loading' })) + '</div>');
  else if (!ready) {
    var one = words[state] || {}, again = state === 'error' || state === 'offline';
    var call = (state === 'first' || state === 'empty') && create ? { action: create.label, act: create.act, go: create.go } : again ? { action: say(one.action) || ctx.t('t.list-page.again'), go: ctx.screen + ':default' } :
      state === 'none' ? { action: say(one.action) || ctx.t('t.list-page.clear'), go: ctx.screen + ':default' } : {};
    body = ctx.c('state-box', Object.assign({ variant: state, title: say(one.title), text: say(one.text), icon: one.icon }, call));
  } else {
    body = show(ctx.c('table', { caption: say(props.title), columns: columns, rows: rows, select: props.select === true && may }), '<ul class="t-list-page-cards">' + rows.map(function (row) {
      return '<li>' + ctx.c('card', { title: row[keys.title], over: row[keys.over], text: row[keys.text], value: row[keys.value],
        overLabel: named(keys.over), textLabel: named(keys.text), valueLabel: named(keys.value), actions: may ? row.actions : '', level: 2 }) + '</li>';
    }).join('') + '</ul>');
  }
  /* The search and the filters stay when a filter finds nothing or the list fails, so a person can change them. */
  var tools = shut || state === 'first' || state === 'empty' ? '' : (props.search ? '<div class="t-list-page-search">' + ctx.c('search-field', { id: 't-list-page-search', label: say(props.search), result: ready ? say(props.result) : '' }) + '</div>' : '') +
    (props.filters || []).concat(props.sort || []).map(function (one) { return '<div class="t-list-page-filter' + (both && [].concat(props.sort || []).indexOf(one) !== -1 && columns.some(function (column) { return column.sort; }) ? ' t-list-page-narrow' : '') + '">' + ctx.c('select', one) + '</div>'; }).join('');
  /* The actions for picked rows show only while a row is picked, below the list, so no row moves under the finger. */
  return UIX.html`<main class="t-list-page" id="main"><header class="t-list-page-top"><div class="t-list-page-name"><h1 class="t-list-page-title">${say(props.title)}</h1>` + (props.note ? UIX.html`<p class="t-list-page-note">${say(props.note)}</p>` : '') + '</div>' +
    (create && state !== 'first' && state !== 'empty' ? ctx.c('button', create) : '') + (shut ? '' : part('tools')) + '</header>' + (tools ? '<div class="t-list-page-tools">' + tools + '</div>' : '') +
    '<section class="t-list-page-body" aria-label="' + UIX.html`${say(props.title)}` + '">' + body + '</section>' + (ready && props.select === true && may && part('bulk') ? '<div class="t-list-page-bulk" role="group" aria-label="' + ctx.t('t.list-page.bulk') + '">' + part('bulk') + '</div>' : '') +
    (ready && Number(props.pages) > 1 ? ctx.c('pagination', { page: props.page || 1, pages: props.pages }) : '') + '</main>';
});
