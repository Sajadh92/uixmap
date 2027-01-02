(function () {
  var picked = { 'C-88412': true, 'C-88409': true, 'C-88390': true }, filter = {};
  var TONE = { ready: 'info', paper: 'warning', sent: 'neutral', paid: 'success', rejected: 'danger' };
  function sum(list, key) { return list.reduce(function (all, one) { return all + one[key]; }, 0); }
  function word(status, ctx) { return { ready: ctx.t('cl.s.ready'), paper: ctx.t('cl.s.paper'), sent: ctx.t('cl.s.sent'), paid: ctx.t('cl.s.paid'), rejected: ctx.t('cl.s.rejected') }[status]; }
  UIX.page('staff/claims', function (ctx) {
    var all = ctx.is('empty') ? [] : ctx.d('claims', []), busy = ctx.is('loading'), choose = ctx.is('picked'), wide = ctx.device.w >= 1024, tight = ctx.axes.density === 'tight';
    var on = Object.keys(filter).filter(function (one) { return filter[one]; }), list = on.length ? all.filter(function (one) { return filter[one.status]; }) : all, body;
    var number = function (value) { return '<td role="cell" class="p-claims-cell p-claims-number">' + ctx.n(value) + '</td>'; };
    var facts = ctx.c('facts', { state: busy ? 'loading' : '', items: [{ value: 1284, label: ctx.t('cl.all') }, { value: 220, label: ctx.t('cl.ready') }, { value: 37, label: ctx.t('cl.rejected'), hot: true }].concat(ctx.device.w < 640 ? [] : [{ value: 64, label: ctx.t('cl.old') }]).concat(wide ? [{ value: '412.9', label: ctx.t('cl.paid'), note: ctx.t('cl.million') }] : []) });
    var chips = '<div data-el="status filter">' + ctx.c('choice-chips', { label: ctx.t('cl.filter'), act: 'p-claims-filter', items: [{ id: '', label: ctx.t('er.all'), on: !ctx.is('none') && !Object.keys(filter).some(function (one) { return filter[one]; }) }].concat(['ready', 'paper', 'sent', 'paid', 'rejected'].map(function (one) { return { id: one, label: word(one, ctx), on: Boolean(filter[one]) || (ctx.is('none') && one === 'sent') }; })) }) + '</div>';
    function row(one) {
      var old = one.age > 30;
      return '<tr role="row" class="p-claims-row' + (choose && picked[one.id] ? ' is-chosen' : '') + '">' + (choose ? '<td role="cell" class="p-claims-cell p-claims-pick" data-id="' + UIX.html`${one.id}` + '">' + ctx.c('checkbox', { label: ctx.t('cl.pick', { name: one.id }), labelHidden: true, checked: Boolean(picked[one.id]) }) + '</td>' : '') +
        '<th role="rowheader" scope="row" class="p-claims-cell p-claims-code">' + ctx.n(one.id) + UIX.html`</th><td role="cell" class="p-claims-cell p-claims-who"><b>${one.name}</b><span class="p-claims-service">${one.service}</span></td>` +
        number(one.amount) + '<td role="cell" class="p-claims-cell p-claims-number p-claims-main">' + ctx.n(one.insurer) + '</td><td role="cell" class="p-claims-cell p-claims-number p-claims-own">' + ctx.n(one.amount - one.insurer) + '</td>' +
        '<td role="cell" class="p-claims-cell p-claims-age' + (old ? ' is-late' : '') + UIX.html`"><span class="p-claims-word">${ctx.t('cl.col.age')}: </span>` + ctx.n(one.age) + UIX.html`</td><td role="cell" class="p-claims-cell p-claims-status">` + ctx.c('badge', { label: word(one.status, ctx), variant: TONE[one.status] }) + '</td></tr>';
    }
    function group(name) {
      var some = list.filter(function (one) { return one.company === name; }), lead = choose ? 3 : 2;
      return '<tbody role="rowgroup" class="p-claims-group"><tr role="row" class="p-claims-sum"><th role="rowheader" scope="rowgroup" class="p-claims-cell" colspan="' + lead + UIX.html`">${ctx.t('cl.group', { name: name, n: some.length })}</th>` + number(sum(some, 'amount')) + number(sum(some, 'insurer')) + '<td role="cell" class="p-claims-cell p-claims-number p-claims-own">' + ctx.n(sum(some, 'amount') - sum(some, 'insurer')) + '</td><td role="cell" class="p-claims-cell" colspan="2"></td></tr>' + some.map(row).join('') + '</tbody>';
    }
    if (ctx.is('error')) body = ctx.c('state-box', { variant: 'error', icon: 'error', title: ctx.t('cl.error'), text: ctx.t('cl.error.text'), action: ctx.t('er.again'), go: 'list:default' });
    else if (busy) body = facts + ctx.c('state-box', { variant: 'loading', rows: 9 });
    else if (ctx.is('none')) body = facts + chips + ctx.c('state-box', { variant: 'none', icon: 'search', title: ctx.t('cl.none'), text: ctx.t('cl.none.text'), action: ctx.t('cl.none.do'), go: 'list:default' });
    else if (!all.length) body = ctx.c('state-box', { variant: 'empty', icon: 'card', title: ctx.t('cl.empty'), text: ctx.t('cl.empty.text') });
    else {
      var names = list.reduce(function (some, one) { if (some.indexOf(one.company) === -1) some.push(one.company); return some; }, []), mine = all.filter(function (one) { return picked[one.id]; });
      var heads = [['code', ctx.t('cl.col.claim')], ['who', ctx.t('cl.col.patient')], ['number', ctx.t('cl.col.amount')], ['number p-claims-main', ctx.t('cl.col.insurer')], ['number p-claims-own', ctx.t('cl.col.own')], ['age', ctx.t('cl.col.age')], ['status', ctx.t('cl.col.status')]];
      body = (ctx.is('partial') ? ctx.c('alert', { variant: 'danger', text: ctx.t('cl.partial'), actions: ctx.c('button', { label: ctx.t('cl.partial.do'), variant: 'quiet', act: 'p-claims-six' }) }) : '') + facts + chips +
        '<div class="p-claims-box" data-el="claims"><table role="table" class="p-claims-table' + (tight ? ' is-tight' : '') + UIX.html`"><caption class="p-claims-hidden">${ctx.t('cl.title')}</caption><thead role="rowgroup" class="p-claims-head"><tr role="row">` + (choose ? UIX.html`<td role="cell" class="p-claims-col"><span class="p-claims-hidden">${ctx.t('cl.pick', { name: '' })}</span></td>` : '') +
        heads.map(function (one) { return '<th role="columnheader" scope="col" class="p-claims-col p-claims-' + one[0] + UIX.html`">${one[1]}</th>`; }).join('') + '</tr></thead>' + names.map(group).join('') + '</table></div>' +
        (choose ? '<div class="p-claims-bulk" data-el="bulk bar" role="status">' + (ctx.axes.api === 'today' ? UIX.html`<p class="p-claims-chosen">${ctx.t('cl.today')}</p></div>` : UIX.html`<p class="p-claims-chosen" data-words="${ctx.t('cl.picked', { n: '#', total: '@' })}">` + UIX.html`${ctx.t('cl.picked', { n: mine.length, total: sum(mine, 'insurer').toLocaleString('en-US') })}</p>` + ctx.c('button', { label: ctx.t('cl.leave'), variant: 'quiet', go: 'list:default' }) + ctx.c('button', { label: ctx.t('cl.send'), icon: 'check', go: 'list:partial' }) + '</div>') : ctx.c('pagination', { page: 1, pages: 105, variant: wide ? 'pages' : 'short' }));
    }
    return ctx.c('app-shell', { title: ctx.t('cl.title'), sub: ctx.t('cl.sub'), current: 'claims', name: ctx.d('users.desk.name', ''), role: ctx.t('role.billing'), count: 2, children: '<div class="p-claims">' + body + '</div>' });
  });
  UIX.action('p-claims-filter', function (el, ctx, api) { if (el.dataset.id) filter[el.dataset.id] = !filter[el.dataset.id]; else filter = {}; api.rerender(); });
  UIX.action('p-claims-six', function (el, ctx, api) { filter = { rejected: true }; api.go('list', 'default'); });
  /* Only the marks and the sum change, so the focus stays where it was. */
  document.addEventListener('change', function (event) {
    var cell = event.target.closest('.p-claims-pick'), line = document.querySelector('.p-claims-chosen');
    if (!cell || !line) return;
    picked[cell.dataset.id] = event.target.checked;
    cell.parentElement.classList.toggle('is-chosen', event.target.checked);
    var on = document.querySelectorAll('.p-claims-row.is-chosen'), total = 0;
    on.forEach(function (one) { total += Number(one.querySelector('.p-claims-main').textContent.replace(/[^0-9]/g, '')); });
    line.textContent = line.dataset.words.replace('#', on.length).replace('@', total.toLocaleString('en-US'));
  });
  UIX.rule('sum-before-send', function (root) { var one = root.querySelector('.p-claims-bulk'); if (one) one.classList.add('p-claims-show'); return function () { if (one) one.classList.remove('p-claims-show'); }; });
})();
