/* Read from three to six metres, no names, nothing to press. */
UIX.page('hall/queue', function (ctx) {
  var calls = ctx.is('empty') ? [] : ctx.d('calls', []), busy = ctx.is('loading'), names = [ctx.t('level.1'), ctx.t('level.2'), ctx.t('level.3'), ctx.t('level.4'), ctx.t('level.5')], body;
  if (ctx.is('error')) body = '<div class="p-queue-broken">' + ctx.c('alert', { variant: 'warning', text: ctx.t('q.error') }) + '</div>';
  else body = UIX.html`<section class="p-queue-now" data-el="called now"><h2 class="p-queue-h">${ctx.t('q.now')}</h2>` + (busy ? UIX.html`<p class="p-queue-none">${ctx.t('q.loading')}</p>` : !calls.length ? UIX.html`<p class="p-queue-none">${ctx.t('q.none')}</p>` : '<ol class="p-queue-calls">' + calls.map(function (one, at) {
    return '<li class="p-queue-call' + (at ? '' : ' is-first') + '"><b>' + ctx.n(one.no) + UIX.html`</b><span>${ctx.t('q.room', { room: one.room })}</span></li>`; }).join('') + '</ol>') + '</section>' +
    UIX.html`<section class="p-queue-waits" data-el="waiting"><h2 class="p-queue-h">${ctx.t('q.waits')}</h2><ul class="p-queue-list">` + ctx.d('waits', []).map(function (one) {
      return '<li class="p-queue-wait">' + ctx.c('level', { value: one.level, variant: 'wall' }) + UIX.html`<b>${names[one.level - 1]}</b><span>${ctx.t('q.people', { n: busy || !calls.length ? 0 : one.n })}</span>` + (ctx.axes.api === 'today' ? '' : UIX.html`<span class="p-queue-time">${one.wait ? ctx.t('q.min', { n: one.wait }) : ctx.t('q.once')}</span>`) + '</li>'; }).join('') + '</ul></section>';
  return UIX.html`<main class="p-queue"><header class="p-queue-top"><div><h1 class="p-queue-title">${ctx.t('q.title')}</h1><p class="p-queue-sub">${ctx.t('q.sub')}</p></div><time class="p-queue-clock">` + ctx.n('9:41') + '</time></header><div class="p-queue-two">' + body + UIX.html`</div><p class="p-queue-foot">${ctx.t('q.foot')}</p></main>`;
});
