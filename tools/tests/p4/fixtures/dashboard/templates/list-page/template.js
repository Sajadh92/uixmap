/* props: title, note, columns and rows (see table; a row holds state), card (the row keys: {title, over, text, value, state}), select, search (label), total, filters ([select props]), sort (select props, for the narrow form), create (label), createGo, editGo, editors (roles that may change things), page, pages, current, user, late, notices (see desk), words ({empty, none, error, denied: {title, text, action, icon}}); parts: bulk (actions for the picked rows; seen while a row is picked); states: default, loading, searching, empty, none, error, denied, offline; uses: button, card, desk, icon-button, pagination, search-field, select, state-box, table, toast */
UIX.template('list-page', function (page, ctx) {
  var props = page.props, rows = props.rows || [], columns = props.columns || [], words = props.words || {}, keys = props.card || {};
  var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? UIX.raw('{{t:' + value.slice(1) + '}}') : value; };
  var part = function (name) { return ctx.page && ctx.page.parts && name in ctx.page.parts ? ctx.part(name) : ''; };
  /* Without a connection the last list stays readable, and nothing on it can be changed. */
  var cut = ctx.is('offline'), may = !cut && (!props.editors || props.editors.indexOf(ctx.role) !== -1);
  var state = ctx.is('default', 'searching', 'offline') && !rows.length ? 'empty' : cut || ctx.is('searching') ? 'default' : ctx.state, ready = state === 'default';
  var create = props.create && may && !ctx.is('denied') ? { label: say(props.create), icon: 'plus', go: props.createGo } : null;
  var named = function (key) { return say((columns.filter(function (one) { return one.key === key; })[0] || {}).label); };
  var acts = function (row, near) {
    if (!may) return '';
    return (row.state === 'out' || row.state === 'late' ? ctx.c('button', { label: ctx.t('t.list-page.take'), named: ctx.t('t.list-page.take.named', { name: row.name }), variant: 'quiet', act: 'c-toast-show', controls: 't-list-page-done' }) : '') +
      (near ? '' : ctx.c('icon-button', { icon: 'edit', label: ctx.t('t.list-page.change', { name: row.name }), go: props.editGo }));
  };
  /* On a phone the whole card opens the tool, so it needs no second button for that. */
  var body;
  if (state === 'loading') {
    body = '<div class="t-list-page-wide">' + ctx.c('table', { caption: say(props.title), columns: columns, state: 'loading' }) + '</div><div class="t-list-page-cards">' + new Array(4).join(ctx.c('card', { state: 'loading' })) + '</div>';
  } else if (!ready) {
    var one = words[state] || {}, call = state === 'empty' && create ? { action: create.label, go: create.go } : state === 'error' ? { action: ctx.t('t.list-page.again'), go: ctx.screen + ':default' } :
      state === 'none' ? { action: ctx.t('t.list-page.clear'), go: ctx.screen + ':default' } : {};
    body = ctx.c('state-box', Object.assign({ variant: state === 'empty' ? 'first' : state, title: say(one.title), text: say(one.text), icon: one.icon }, call));
  } else {
    body = '<div class="t-list-page-wide">' + ctx.c('table', { caption: say(props.title), columns: columns, rows: rows.map(function (row) { return Object.assign({}, row, { actions: acts(row) }); }), select: props.select === true && may }) + '</div>' +
      '<ul class="t-list-page-cards">' + rows.map(function (row) {
      return '<li>' + ctx.c('card', { title: row[keys.title], over: row[keys.over], text: row[keys.text], textLabel: named(keys.text), value: row[keys.value], valueLabel: named(keys.value), away: row[keys.state] !== 'here', badge: ctx.c('badge', { variant: row[keys.state] }), actions: acts(row, true), variant: cut ? 'still' : 'link', go: cut ? '' : props.editGo, level: 2 }) + '</li>';
    }).join('') + '</ul>';
  }
  /* The search and the filter stay when nothing is found or the list fails, so a person can change them. */
  var tools = ctx.is('denied') || state === 'empty' ? '' : '<div class="t-list-page-tools"><div class="t-list-page-search">' + ctx.c('search-field', { id: 't-list-page-search', label: say(props.search), state: ctx.is('searching') ? 'loading' : '', result: ready ? ctx.t('t.list-page.found', { n: props.total }) : '' }) + '</div>' +
    (props.filters || []).map(function (one) { return '<div class="t-list-page-filter">' + ctx.c('select', one) + '</div>'; }).join('') +
    (props.sort ? '<div class="t-list-page-filter t-list-page-narrow">' + ctx.c('select', props.sort) + '</div>' : '') + '</div>';
  var main = UIX.html`<main class="t-list-page" id="main"><header class="t-list-page-top"><div class="t-list-page-name"><h1 class="t-list-page-title">${say(props.title)}</h1>` + (props.note ? UIX.html`<p class="t-list-page-note">${say(props.note)}</p>` : '') + '</div>' +
    (create && state !== 'empty' ? ctx.c('button', create) : '') + '</header>' + tools + '<div class="t-list-page-body">' + body + '</div>' +
    (ready && props.select === true && may && part('bulk') ? '<div class="t-list-page-bulk" role="group" aria-label="' + ctx.t('t.list-page.bulk') + '">' + part('bulk') + '</div>' : '') +
    (ready && Number(props.pages) > 1 ? ctx.c('pagination', { page: props.page || 1, pages: props.pages }) : '') + '</main>';
  return ctx.c('desk', { current: props.current, user: props.user, late: props.late, notices: props.notices, state: cut ? 'offline' : '', children: main }) +
    ctx.c('toast', { id: 't-list-page-done', variant: 'success', text: ctx.t('t.list-page.taken'), action: ctx.t('t.list-page.undo'), act: 'c-toast-close' });
});
