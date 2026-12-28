/* props: title, text, promise (one sentence beside the mark), fields ([{as (field, checkbox), error, ...props of that component}]), submit, submitAct, submitGo, other ({text, label, go}: the way to another auth page), back ({label, go}), words ({error, locked, expired, sent: {title, text, action, go}}); parts: more (other ways to sign in); states: default, loading, error, locked, expired, sent; uses: alert, button, checkbox, field, select */
UIX.template('auth-page', function (page, ctx) {
  var props = page.props, words = props.words || {}, busy = ctx.is('loading'), stop = ctx.is('locked', 'expired', 'sent');
  var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? UIX.raw('{{t:' + value.slice(1) + '}}') : value; };
  var part = function (name) { return ctx.page && ctx.page.parts && name in ctx.page.parts ? ctx.part(name) : ''; };
  var known = {
    error: ['danger', ctx.t('t.auth-page.error')], locked: ['warning', ctx.t('t.auth-page.locked')],
    expired: ['warning', ctx.t('t.auth-page.expired')], sent: ['success', ctx.t('t.auth-page.sent')]
  }[ctx.state];
  var one = words[ctx.state] || {}, said = known ? ctx.c('alert', {
    variant: known[0], title: say(one.title) || known[1], text: say(one.text), focusable: true,
    actions: one.action ? ctx.c('button', { label: say(one.action), variant: 'quiet', go: one.go }) : ''
  }) : '';
  /* What was typed stays after an error. A locked or used page has no form, only the next step. */
  var form = stop ? '' : '<form class="t-auth-page-form" novalidate' + (busy ? ' aria-busy="true"' : '') + '>' + (props.fields || []).map(function (field, at) {
    var given = Object.assign({}, field, { id: field.id || 't-auth-page-' + (field.name || at), error: ctx.is('error') ? field.error : '', readonly: busy });
    return field.as === 'checkbox' ? ctx.c('checkbox', given) : ctx.c('field', given);
  }).join('') + ctx.c('button', { label: say(props.submit), type: 'submit', act: props.submitAct, go: props.submitGo, loading: busy }) + '</form>';
  var tongues = [{ value: 'en', label: ctx.t('t.auth-page.lang.en') }, { value: 'ar', label: ctx.t('t.auth-page.lang.ar') }, { value: 'ckb', label: ctx.t('t.auth-page.lang.ckb') }];
  var tools = ctx.c('select', { id: 't-auth-page-lang', name: 'lang', label: ctx.t('t.auth-page.lang'), labelHidden: true, value: ctx.lang, options: tongues });
  return '<div class="t-auth-page"><header class="t-auth-page-wall"><span class="t-auth-page-mark">' + ctx.icon('mark') + '</span><p class="t-auth-page-name">' + ctx.t('c.desk.name') + '</p>' + (props.promise ? UIX.html`<p class="t-auth-page-promise">${say(props.promise)}</p>` : '') + '</header><section class="t-auth-page-tools" aria-label="' + ctx.t('t.auth-page.lang') + '">' + tools + '</section>' + '<main class="t-auth-page-box" id="main">' + UIX.html`<h1 class="t-auth-page-title">${say(props.title)}</h1>` + (props.text ? UIX.html`<p class="t-auth-page-text">${say(props.text)}</p>` : '') + said + form + (stop ? '' : part('more')) +
    (props.other ? UIX.html`<p class="t-auth-page-text">${say(props.other.text)} <a href="#" class="t-auth-page-link" data-go="${props.other.go}">${say(props.other.label)}</a></p>` : '') +
    (props.back ? UIX.html`<p class="t-auth-page-text"><a href="#" class="t-auth-page-link" data-go="${props.back.go}">${say(props.back.label)}</a></p>` : '') + '</main></div>';
});
