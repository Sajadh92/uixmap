(function () {
  var NAMES = ['medicine', 'dose', 'check', 'sign'];
  function aside(ctx) {
    var bad = ctx.is('high') ? 6 : 2;
    return '<aside class="p-order-side" data-el="patient">' + ctx.c('patient-head', { level: 1, name: ctx.d('items.0.name', ''), line: ctx.t('rx.line'), alert: ctx.d('items.0.allergy', '') }) +
      '<div class="p-order-more">' + ctx.c('dose-range', { value: bad, low: 1, high: 4, top: 6, label: ctx.t('rx.f.dose') }) + UIX.html`<h3 class="p-order-small">${ctx.t('rx.takes')}</h3><ul class="p-order-pairs">` + ctx.d('takes', []).map(function (one) {
        return UIX.html`<li class="p-order-pair"><bdi dir="ltr">${one.name}</bdi><span>${one.when}</span></li>`; }).join('') + UIX.html`</ul><h3 class="p-order-small">${ctx.t('rx.lab')}</h3><ul class="p-order-pairs">` +
      [[ctx.t('rx.lab.kidney'), 74], [ctx.t('rx.lab.liver'), 31], [ctx.t('rx.lab.white'), '14.2']].map(function (one) { return UIX.html`<li class="p-order-pair"><span>${one[0]}</span><b>` + ctx.n(one[1]) + '</b></li>'; }).join('') + '</ul></div></aside>';
  }
  function medicine(ctx) {
    return ctx.c('search-field', { label: ctx.t('rx.find'), value: 'ceft', result: ctx.t('rx.found') }) + UIX.html`<ul class="p-order-list" data-el="medicines">` + ctx.d('medicines', []).map(function (one, at) {
      return '<li class="p-order-item' + (at ? '' : ' is-chosen') + UIX.html`"><button type="button" class="p-order-choose" data-go="dose:default" aria-label="${ctx.t('rx.choose', { name: one.name })}"><bdi dir="ltr">${one.name}</bdi></button><span class="p-order-form">${one.form}</span>` +
        (one.stock ? ctx.c('badge', { label: ctx.t('rx.col.stock') + ': ' + one.stock, variant: 'success' }) : ctx.c('badge', { label: ctx.t('rx.out'), variant: 'danger' })) + UIX.html`<span class="p-order-price"><span class="p-order-hidden">${ctx.t('rx.col.price')}</span>` + ctx.n(one.price) + '</span></li>';
    }).join('') + '</ul>';
  }
  function dose(ctx) {
    var high = ctx.is('high');
    return '<div class="p-order-fields" data-el="dose">' + ctx.c('field', { name: 'dose', label: ctx.t('rx.f.dose'), hint: ctx.t('rx.f.dose.hint'), value: high ? 6 : 2, inputmode: 'decimal', required: true, error: high ? ctx.t('rx.f.dose.high') : '' }) +
      ctx.c('field', { name: 'every', label: ctx.t('rx.f.every'), value: 24, inputmode: 'numeric', required: true }) + ctx.c('field', { name: 'days', label: ctx.t('rx.f.days'), value: 7, inputmode: 'numeric', required: true }) +
      ctx.c('select', { name: 'way', label: ctx.t('rx.f.way'), value: 'vein', options: [{ value: 'vein', label: ctx.t('rx.f.way.vein') }, { value: 'muscle', label: ctx.t('rx.f.way.muscle') }] }) +
      ctx.c('select', { name: 'mix', label: ctx.t('rx.f.mix'), value: 'saline', options: [{ value: 'saline', label: ctx.t('rx.f.mix.saline') }, { value: 'glucose', label: ctx.t('rx.f.mix.glucose') }] }) +
      ctx.c('field', { name: 'speed', label: ctx.t('rx.f.speed'), value: 200, inputmode: 'numeric' }) + '<div class="p-order-wide">' + ctx.c('field', { name: 'note', label: ctx.t('rx.f.note'), value: ctx.t('rx.f.note.value'), optional: true }) + '</div></div>';
  }
  function check(ctx) {
    var bad = ctx.is('allergy');
    return (bad ? ctx.c('alert', { variant: 'danger', text: ctx.t('rx.stop.text'), actions: ctx.c('button', { label: ctx.t('rx.stop.do'), variant: 'danger', go: 'medicine:default' }) }) : '') + '<ul class="p-order-checks" data-el="checks">' +
      [[ctx.t('rx.c.allergy'), bad ? ctx.t('rx.c.allergy.bad') : ctx.t('rx.c.allergy.ok'), bad], [ctx.t('rx.c.now'), ctx.t('rx.c.now.ok')], [ctx.t('rx.c.limit'), ctx.t('rx.c.limit.ok')], [ctx.t('rx.c.kidney'), ctx.t('rx.c.kidney.ok')], [ctx.t('rx.c.weight'), ctx.t('rx.c.weight.ok')], [ctx.t('rx.c.twice'), ctx.t('rx.c.twice.ok')]].map(function (one) {
        return '<li class="p-order-check' + (one[2] ? ' is-bad' : '') + '"><span class="p-order-sign" aria-hidden="true">' + (one[2] ? ctx.icon('close') : ctx.icon('check')) + UIX.html`</span><span class="p-order-words"><b>${one[0]}</b><span>${one[1]}</span></span>` + (one[2] ? ctx.c('badge', { label: ctx.t('rx.stops'), variant: 'danger' }) : '') + '</li>';
      }).join('') + '</ul>';
  }
  function sign(ctx) {
    var sent = ctx.is('sent');
    return (sent ? ctx.c('alert', { variant: 'success', text: ctx.t('rx.sent') }) : '') + UIX.html`<p class="p-order-sum"><b><bdi dir="ltr" data-fixed>Ceftriaxone 2 g</bdi></b> ${ctx.t('rx.step.dose.done')}</p><div class="p-order-signs" data-el="signatures">` +
      UIX.html`<section class="p-order-box"><h3 class="p-order-small">${ctx.t('rx.sig.doctor')}</h3><svg class="p-order-hand" viewBox="0 0 180 60" aria-hidden="true"><path d="M10 42c18-34 26-34 24-6s14 10 24-12 10 22 22 14 14-26 24-18-6 24 12 16 20-20 54-14"/></svg>` + ctx.c('badge', { label: ctx.t('rx.sig.signed'), icon: 'check', variant: 'success' }) +
      UIX.html`</section><section class="p-order-box"><h3 class="p-order-small">${ctx.t('rx.sig.pharmacist')}</h3><p class="p-order-wait">${ctx.t('rx.sig.waits')}</p>` + ctx.c('badge', { label: ctx.t('rx.sig.waits'), icon: 'clock', variant: 'warning' }) + '</section></div>';
  }
  UIX.page('staff/order', function (ctx) {
    var at = NAMES.indexOf(ctx.screen), stop = ctx.is('allergy', 'high'), body;
    var titles = [[ctx.t('rx.h.medicine'), ctx.t('rx.h.medicine.text')], [ctx.t('rx.h.dose'), ctx.t('rx.h.dose.text')], [ctx.t('rx.h.check'), ctx.t('rx.h.check.text')], [ctx.t('rx.h.sign'), ctx.t('rx.h.sign.text')]][at];
    var next = [[ctx.t('rx.to.dose'), 'dose:default'], [ctx.t('rx.to.check'), 'check:default'], [ctx.t('rx.to.sign'), 'sign:default'], [ctx.t('rx.to.send'), 'sign:sent']][at], before = ['', 'medicine:default', 'dose:default', 'check:default'][at];
    if (ctx.is('error')) body = ctx.c('state-box', { variant: 'error', icon: 'error', title: ctx.t('rx.error'), text: ctx.t('rx.error.text'), action: ctx.t('er.again'), go: ctx.screen + ':default' });
    else if (ctx.is('loading')) body = ctx.c('state-box', { variant: 'loading', rows: 6 });
    else body = [medicine, dose, check, sign][at](ctx);
    var steps = [[ctx.t('rx.step.medicine'), 'Ceftriaxone'], [ctx.t('rx.step.dose'), ctx.t('rx.step.dose.done')], [ctx.t('rx.step.check'), ctx.t('rx.step.check.done')], [ctx.t('rx.step.sign'), '']].map(function (one, n) { return { label: one[0], note: n < at ? one[1] : '', state: n === at && stop ? 'stop' : '' }; });
    return ctx.c('app-shell', { title: ctx.t('rx.title'), sub: ctx.t('rx.sub'), current: 'orders', name: ctx.d('users.doctor.name', ''), role: ctx.t('role.doctor'), count: 1, children: '<div class="p-order"><div class="p-order-steps" data-el="steps">' +
      ctx.c('steps', { now: at + 1, items: steps, variant: ctx.device.w < 1024 ? 'line' : 'side' }) + UIX.html`</div><section class="p-order-card"><h2 class="p-order-title">${titles[0]}</h2><p class="p-order-text">${titles[1]}</p>` + body +
      (ctx.is('error', 'sent') ? '' : UIX.html`<div class="p-order-foot"><p class="p-order-saved">${ctx.t('rx.saved')}</p>` + (before ? ctx.c('button', { label: ctx.t('rx.back'), variant: 'quiet', go: before }) : '') + ctx.c('button', { label: next[0], go: next[1], disabled: stop, loading: ctx.is('loading') }) + '</div>') + '</section>' + aside(ctx) + '</div>' });
  });
  UIX.rule('stop-before-sign', function (root) { var one = root.querySelector('.p-order-check.is-bad,.p-order-check'); if (one) one.classList.add('p-order-show'); return function () { if (one) one.classList.remove('p-order-show'); }; });
})();
