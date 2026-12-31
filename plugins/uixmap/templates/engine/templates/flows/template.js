/* UIX-Map flows board: the journeys through the screens. Each step opens the built board at its screen and state. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Journeys', lead: 'How a person gets a job done, step by step. Press a step to open its screen in the state that it needs.', parts: 'Journeys',
      none: 'No journey is written yet.', goal: 'Goal: {n}', role: 'Done by: {n}', steps: 'Steps: {n}', start: 'Start', end: 'The job is done', stops: 'Leads nowhere yet', next: 'Next', back: 'back to step {n}', step: 'step {n}',
      open: 'Open the screen', state: 'State: {n}', beyond: 'Outside the product', gone: 'This screen does not exist.',
      outside: 'Screens in no journey', outsideT: 'They are left out on purpose. Each one has its reason.', open_: 'Screens that nobody placed yet', openT: 'They are in no journey and no reason is written.' },
    ar: { title: 'الرحلات', lead: 'كيف ينجز الشخص عمله خطوة بعد خطوة. اضغط أي خطوة لتفتح شاشتها بالحالة المطلوبة.', parts: 'الرحلات',
      none: 'لم تُكتب أي رحلة بعد.', goal: 'الهدف: {n}', role: 'يقوم بها: {n}', steps: 'عدد الخطوات: {n}', start: 'البداية', end: 'اكتمل العمل', stops: 'لا تقود إلى مكان بعد', next: 'التالي', back: 'رجوع إلى الخطوة {n}', step: 'الخطوة {n}',
      open: 'افتح الشاشة', state: 'الحالة: {n}', beyond: 'خارج المنتج', gone: 'هذه الشاشة غير موجودة.',
      outside: 'شاشات ليست في أي رحلة', outsideT: 'تُركت عن قصد، ولكل واحدة سببها.', open_: 'شاشات لم يضعها أحد بعد', openT: 'ليست في أي رحلة ولا يوجد سبب مكتوب.' }
  };

  UIX.template('flows', function (page, ctx) {
    var data = UIX.data, given = data.flows || {}, flows = given.flows || [], outside = given.outside || [], targets = given.targets || {};
    var html = UIX.html, speak = window.UIXPAGE.speak(WORDS, ctx), w = speak.w;
    var say = function (value) {
      var text = String(value === undefined || value === null ? '' : value);
      return text.charAt(0) === '@' ? html`<span lang="${ctx.lang}" dir="${ctx.dir}">${ctx.t(text.slice(1))}</span>` : html`<bdi>${text}</bdi>`;
    };
    var find = function (list, id) { return (list || []).filter(function (one) { return one.id === id; })[0]; };
    /* {file, board, screen, state, wrong} of a place in the product */
    var target = function (place) {
      var to = targets[place.board], screen = to && find(to.screens, place.screen), state = screen && find(screen.states, place.state);
      var hash = screen ? '#s=' + encodeURIComponent(screen.id) + (state ? '&st=' + encodeURIComponent(state.id) : '') : '';
      return { file: to ? to.file + hash : '', board: ctx.name(to || { id: place.board }, speak.lang), screen: screen ? ctx.name(screen, speak.lang) : place.screen || '',
        state: state ? ctx.name(state, speak.lang) : place.state || '', wrong: !to || Boolean(place.screen && !screen) || Boolean(place.state && !state) };
    };
    var link = function (file, inside) { return html`<a class="uix-go t-flows-open" href="${file}" target="_top">${inside}</a>`; };

    var step = function (flow, one, at) {
      var steps = flow.steps || [], beyond = !one.board, to = beyond ? null : target(one), next = one.next || [];
      var place = beyond ? html`<span class="t-flows-tag">${w('beyond')}</span>`
        : html`<span class="t-flows-quiet">${to.board}${to.screen ? html` · ${to.screen}` : ''}${to.state ? html` · ${w('state', '')}${to.state}` : ''}</span>`;
      return html`<li class="uix-box t-flows-step" id="t-flows-${flow.id}-${one.id}" data-beyond="${beyond ? 'yes' : 'no'}">
        <span class="t-flows-row"><b class="t-flows-n">${at + 1}</b>${at ? '' : html`<span class="t-flows-tag">${w('start')}</span>`}</span>
        <h3>${say(one.label || one.id)}</h3>${place}
        ${one.note ? html`<p>${say(one.note)}</p>` : ''}
        ${beyond ? '' : to.wrong ? html`<p class="t-flows-bad">${w('gone')}</p>` : link(to.file, html`${w('open')}<span class="t-flows-hide">: ${say(one.label || one.id)}</span>`)}
        ${next.length ? html`<ul class="t-flows-next" aria-label="${w('next')}">${next.map(function (way) {
          var there = steps.map(function (s) { return s.id; }).indexOf(way.to), goal = steps[there];
          return html`<li><i class="t-flows-arrow" aria-hidden="true"></i><span>${way.on ? html`${say(way.on)}: ` : ''}<a href="#t-flows-${flow.id}-${way.to}">${w(there >= 0 && there <= at ? 'back' : 'step', there + 1 || way.to)}</a>${goal ? html` <span class="t-flows-quiet">${say(goal.label || goal.id)}</span>` : ''}</span></li>`;
        })}</ul>` : ''}
        ${one.end ? html`<p class="t-flows-end">${w('end')}</p>` : next.length ? '' : html`<p class="t-flows-bad">${w('stops')}</p>`}</li>`;
    };
    var journey = function (flow) {
      var steps = flow.steps || [];
      return html`        <p class="t-flows-facts">${flow.goal ? html`<span>${w('goal', '')}${say(flow.goal)}</span>` : ''}${flow.role ? html`<span>${w('role', '')}${ctx.name(find(given.roles, flow.role) || { id: flow.role }, speak.lang)}</span>` : ''}<span>${w('steps', steps.length)}</span></p>
        <ol data-even="250">${steps.map(function (one, at) { return step(flow, one, at); })}</ol>`;
    };

    var placed = {};
    flows.forEach(function (flow) { (flow.steps || []).forEach(function (one) { placed[one.board + ' ' + one.screen] = true; }); });
    outside.forEach(function (one) { placed[one.board + ' ' + one.screen] = true; });
    var loose = [];
    Object.keys(targets).forEach(function (id) {
      targets[id].screens.forEach(function (screen) { if (!placed[id + ' ' + screen.id]) loose.push({ board: id, screen: screen.id }); });
    });
    var places = function (list) {
      return html`<ul class="t-flows-list" data-even="300">${list.map(function (one) {
        var to = target(one), name = html`${to.board}${to.screen ? html` · ${to.screen}` : ''}`;
        return html`<li>${to.wrong ? html`${name} <span class="t-flows-bad">${w('gone')}</span>` : link(to.file, name)}${one.reason ? html`<span>${say(one.reason)}</span>` : ''}</li>`;
      })}</ul>`;
    };
    var extra = [];
    if (outside.length) extra.push({ id: 'outside', title: w('outside'), note: w('outsideT'), list: outside });
    if (loose.length) extra.push({ id: 'loose', title: w('open_'), note: w('openT'), list: loose });

    return window.UIXPAGE.page({ kind: 'flows', say: speak, lead: w('lead'), none: w('none'), blocks: flows.map(function (flow) {
      return { id: flow.id, title: say(flow.title || flow.id), n: (flow.steps || []).length, short: (flow.steps || []).length < 3, body: journey(flow) };
    }).concat(extra.map(function (one) { return { id: '-' + one.id, title: one.title, lead: one.note, n: one.list.length, short: one.list.length < 3, body: places(one.list) }; })) });
  });
})();
