/* The chosen patient, the chosen level and the done tasks live longer than a redraw. */
(function () {
  var chosen = 'p0', level = 0, open = false, done = { iv: true, blood: true, id: true, band: true };
  function since(ctx, minutes) {
    return minutes < 60 ? ctx.t('time.min', { n: minutes }) : ctx.t('time.hour', { h: Math.floor(minutes / 60), m: String(minutes % 60).padStart(2, '0') });
  }
  /* How long each level may wait before a bed: nobody, 10 minutes, one hour, two hours. */
  function late(one) { return !one.bed && one.wait > [0, 10, 60, 120, 240][one.level - 1]; }
  function file(one, ctx) {
    return one.missing ? ctx.c('badge', { label: ctx.t('er.file.miss', { n: one.missing }), variant: one.missing > 1 ? 'danger' : 'warning' }) : ctx.c('badge', { label: ctx.t('er.file.ok'), variant: 'success' });
  }
  function row(one, ctx) {
    var desk = ctx.can('desk'), cell = function (name, inner) { return '<td role="cell" class="p-emergency-cell p-emergency-' + name + '">' + inner + '</td>'; };
    return '<tr role="row" class="p-emergency-row' + (one.id === chosen ? ' is-chosen' : '') + '">' + cell('level', ctx.c('level', { value: one.level })) +
      '<th role="rowheader" scope="row" class="p-emergency-cell p-emergency-who">' + UIX.html`<button type="button" class="p-emergency-open" data-act="p-emergency-open" data-id="${one.id}" aria-label="${ctx.t('er.open', { name: one.name })}">${one.name}</button> <span class="p-emergency-age">` + ctx.n(one.age) + UIX.html`</span><span class="p-emergency-why">${one.why}</span></th>` +
      cell('bed', one.bed ? '<b>' + ctx.n(one.bed) + '</b>' : UIX.html`<span class="p-emergency-soft">${ctx.t('er.nobed')}</span>`) +
      cell('wait' + (late(one) ? ' is-late' : ''), UIX.html`${since(ctx, one.wait)}`) +
      (desk ? cell('file', file(one, ctx)) + cell('cover', UIX.html`${one.cover}`) :
        cell('vitals', ctx.c('vitals', { pulse: one.pulse, pressure: one.pressure, oxygen: one.oxygen, temp: one.temp, old: ctx.is('offline') })) +
        cell('doctor', one.doctor ? UIX.html`${one.doctor}` : UIX.html`<span class="p-emergency-soft">${ctx.t('er.nodoctor')}</span>`) + cell('next', ctx.c('badge', { label: one.next, variant: one.tone }))) + '</tr>';
  }
  function table(list, ctx) {
    var desk = ctx.can('desk'), head = [['level', ctx.t('er.col.level')], ['who', ctx.t('er.col.patient')], ['bed', ctx.t('er.col.bed')], ['wait', ctx.t('er.col.wait')]]
      .concat(desk ? [['file', ctx.t('er.col.file')], ['cover', ctx.t('er.col.cover')]] : [['vitals', ctx.t('er.col.vitals')], ['doctor', ctx.t('er.col.doctor')], ['next', ctx.can('nurse') ? ctx.t('er.col.due') : ctx.t('er.col.next')]]);
    return '<div class="p-emergency-box" data-el="patients"><table role="table" class="p-emergency-table' + (desk ? ' p-emergency-desk' : '') + UIX.html`"><caption class="p-emergency-hidden">${ctx.t('er.table')}</caption><thead role="rowgroup" class="p-emergency-head"><tr role="row">` + head.map(function (one) {
      return '<th role="columnheader" scope="col" class="p-emergency-col p-emergency-' + one[0] + UIX.html`">${one[1]}</th>`; }).join('') + '</tr></thead><tbody role="rowgroup">' + list.map(function (one) { return row(one, ctx); }).join('') + '</tbody></table></div>';
  }
  function beds(all, ctx) {
    var zones = [[ctx.t('er.zone.r'), 'R', 4], [ctx.t('er.zone.a'), 'A', 8], [ctx.t('er.zone.o'), 'O', 8]];
    return '<div class="p-emergency-zones" data-el="patients">' + zones.map(function (zone) {
      var places = [], free = 0;
      for (var n = 1; n <= zone[2]; n += 1) places.push(zone[1] + n);
      var cells = places.map(function (bed) {
        var one = all.filter(function (each) { return each.bed === bed; })[0];
        if (!one) { free += 1; return '<li class="p-emergency-bed p-emergency-empty"><b>' + ctx.n(bed) + UIX.html`</b><span>${ctx.t('er.bed.free')}</span></li>`; }
        return '<li class="p-emergency-bed' + (one.id === chosen ? ' is-chosen' : '') + '"><span class="p-emergency-bed-top"><b>' + ctx.n(bed) + '</b>' + ctx.c('level', { value: one.level, variant: 'small' }) + UIX.html`</span><button type="button" class="p-emergency-open" data-act="p-emergency-open" data-id="${one.id}">${one.name}</button><span class="p-emergency-soft">${since(ctx, one.wait)}</span></li>`;
      }).join('');
      return UIX.html`<section class="p-emergency-zone"><h2 class="p-emergency-zone-name">${zone[0]} <span class="p-emergency-soft">${ctx.t('er.zone.free', { n: free, total: zone[2] })}</span></h2><ul class="p-emergency-beds">` + cells + '</ul></section>';
    }).join('') + '</div>';
  }
  function tasks(one, ctx) {
    var list = ctx.can('desk') ? [['id', ctx.t('er.task.id'), '9:12'], ['band', ctx.t('er.task.band'), '9:12'], ['cover', ctx.t('er.task.cover'), ctx.t('er.task.now')], ['phone', ctx.t('er.task.phone'), ctx.t('er.task.now')]] :
      [['iv', ctx.t('er.task.iv'), '9:14'], ['blood', ctx.t('er.task.blood'), '9:18'], ['next', one.next, ctx.t('er.task.now')], ['aspirin', ctx.t('er.task.aspirin'), '9:40']];
    return list.map(function (each) { return { id: each[0], label: each[1], note: each[2], done: done[each[0]] }; });
  }
  function panel(one, ctx) {
    var desk = ctx.can('desk'), act = function (label, icon, variant) { return ctx.c('button', { label: label, icon: icon, variant: variant, act: 'p-emergency-do' }); };
    var ramp = function (to, way) { return [6, 5, 4, 3, 2, 1, 0].map(function (n) { return Math.round((to - way * (n + [0, 0.9, -0.7, 0.6, -0.9, 0.4, 0][n])) * 10) / 10; }); };
    return UIX.html`<aside class="p-emergency-panel" aria-label="${ctx.t('er.panel', { name: one.name })}" data-el="panel"><div class="p-emergency-back">` + ctx.c('button', { label: ctx.t('er.back'), variant: 'quiet', icon: 'close', act: 'p-emergency-back' }) + '</div>' +
      ctx.c('patient-head', { level: one.level, name: one.name, line: ctx.t('er.line', { age: one.age, why: one.why, bed: one.bed || ctx.t('er.nobed') }), alert: one.allergy }) +
      (desk ? '' : ctx.c('vitals', { variant: 'cards', pulse: one.pulse, pressure: one.pressure, oxygen: one.oxygen, temp: one.temp, old: ctx.is('offline'),
        trends: { pulse: ramp(one.pulse, one.pulse > 100 ? 5 : 1), oxygen: ramp(one.oxygen, one.oxygen < 94 ? -1 : 0.3), pressure: ramp(parseInt(one.pressure, 10), -3), temp: ramp(one.temp, 0.2) } })) +
      UIX.html`<div><h3 class="p-emergency-tasks">${ctx.t('er.tasks')}</h3>` + (ctx.axes.api === 'today' ? UIX.html`<p class="p-emergency-soft">${ctx.t('er.tasks.paper')}</p></div><div class="p-emergency-acts">` : (desk ? '' : UIX.html`<p class="p-emergency-soft">${ctx.t('er.tasks.read')}</p>`) + ctx.c('task-list', { label: ctx.t('er.tasks'), items: tasks(one, ctx), act: 'p-emergency-tick' }) + '</div><div class="p-emergency-acts">') +
      (desk ? act(ctx.t('er.do.file'), 'file') + act(ctx.t('er.do.bill'), 'card', 'quiet') : ctx.can('nurse') ? act(ctx.t('er.do.vitals'), 'pulse') + act(ctx.t('er.do.call'), 'phone', 'quiet') : act(ctx.t('er.do.order'), 'pill') + act(ctx.t('er.do.test'), 'flask', 'quiet')) + '</div></aside>';
  }
  UIX.page('staff/emergency', function (ctx) {
    var all = ctx.is('empty') ? [] : ctx.d('items', []), busy = ctx.is('loading'), count = function (n) { return all.filter(function (one) { return one.level === n; }).length; };
    var list = level ? all.filter(function (one) { return one.level === level; }) : all, one = all.filter(function (each) { return each.id === chosen; })[0] || all[0];
    var longest = all.reduce(function (most, each) { return Math.max(most, each.wait); }, 0), used = all.filter(function (each) { return each.bed; }).length, body;
    var facts = ctx.c('facts', { state: busy ? 'loading' : '', items: [{ value: all.length, label: ctx.t('er.in') }, { value: Math.max(0, 20 - used), label: ctx.t('er.free'), note: ctx.t('er.free.of') },
      { value: count(1), label: ctx.t('er.critical'), hot: count(1) > 0 }, { value: since(ctx, longest), label: ctx.t('er.longest') }] });
    if (ctx.is('error')) body = ctx.c('state-box', { variant: 'error', icon: 'error', title: ctx.t('er.error'), text: ctx.t('er.error.text'), action: ctx.t('er.again'), go: 'board:default' });
    else if (!busy && !all.length) body = ctx.c('state-box', { variant: 'first', icon: 'bed', title: ctx.t('er.empty'), text: ctx.t('er.empty.text'), action: ctx.t('er.empty.do'), act: 'p-emergency-do' });
    else if (busy) body = facts + ctx.c('state-box', { variant: 'loading', rows: 9 });
    else {
      var map = ctx.axes.view === 'beds';
      body = (ctx.is('critical') ? ctx.c('alert', { variant: 'danger', text: ctx.t('er.crit'), actions: ctx.c('button', { label: ctx.t('er.crit.do'), variant: 'danger', go: 'board:default' }) }) : ctx.is('offline') ? ctx.c('alert', { variant: 'warning', text: ctx.t('er.off') }) : '') + facts +
        (map ? '' : '<div data-el="levels">' + ctx.c('choice-chips', { label: ctx.t('er.filter'), act: 'p-emergency-level', items: [{ id: 0, label: ctx.t('er.all'), count: all.length, on: !level }].concat([1, 2, 3, 4, 5].map(function (n) { return { id: n, level: n, count: count(n), on: level === n }; })) }) + '</div>') +
        '<div class="p-emergency-two' + (open ? ' is-open' : '') + '"><div class="p-emergency-list">' + (map ? beds(all, ctx) : table(list, ctx)) + '</div>' + panel(one, ctx) + '</div>';
    }
    return ctx.c('app-shell', { title: ctx.t('er.title'), sub: ctx.t('er.sub'), current: 'emergency', name: ctx.d('users.' + ctx.role + '.name', ''), role: ctx.can('desk') ? ctx.t('role.desk') : ctx.can('nurse') ? ctx.t('role.nurse') : ctx.t('role.doctor'), count: 3, children: '<div class="p-emergency">' + body + '</div>' });
  });
  UIX.action('p-emergency-open', function (el, ctx, api) { chosen = el.dataset.id; open = true; api.rerender(); });
  UIX.action('p-emergency-back', function (el, ctx, api) { open = false; api.rerender(); });
  UIX.action('p-emergency-level', function (el, ctx, api) { level = Number(el.dataset.id); api.rerender(); });
  UIX.action('p-emergency-tick', function (el) { done[el.dataset.id] = !done[el.dataset.id]; el.setAttribute('aria-checked', String(done[el.dataset.id])); });
  UIX.action('p-emergency-do', function (el) { el.ownerDocument.querySelector('.c-app-shell-note').hidden = false; });
  function mark(name) { return function (root) { var all = Array.prototype.slice.call(root.querySelectorAll(name)); all.forEach(function (one) { one.classList.add('p-emergency-show'); }); return function () { all.forEach(function (one) { one.classList.remove('p-emergency-show'); }); }; }; }
  UIX.rule('only-danger-red', mark('.c-vitals-one.is-hot,.p-emergency-wait.is-late'));
  UIX.rule('level-number', mark('.c-level'));
})();
