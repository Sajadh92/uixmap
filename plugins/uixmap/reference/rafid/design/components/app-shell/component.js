/* props: title, sub, current (emergency, wards, orders, claims, reports), name, role, count, children (safe HTML); uses: icon-button */
UIX.component('app-shell', function (props, ctx) {
  var places = [['emergency', 'pulse', ctx.t('nav.emergency')], ['wards', 'bed', ctx.t('nav.wards')], ['orders', 'pill', ctx.t('nav.orders')], ['claims', 'card', ctx.t('nav.claims')], ['reports', 'chart', ctx.t('nav.reports')]];
  return '<div class="c-app-shell">' + UIX.html`<a class="c-app-shell-skip" href="#main" data-act="c-app-shell-skip">${ctx.t('nav.skip')}</a>` +
    UIX.html`<nav class="c-app-shell-nav" aria-label="${ctx.t('nav.label')}"><span class="c-app-shell-mark" aria-hidden="true">${UIX.raw(MARK)}</span><ul class="c-app-shell-places">` + places.map(function (one) {
      return '<li class="c-app-shell-place"><a class="c-app-shell-link" href="#" data-act="c-app-shell-go"' + (one[0] === props.current ? ' aria-current="page"' : '') + '>' + ctx.icon(one[1]) + UIX.html`<span>${one[2]}</span></a></li>`;
    }).join('') + '</ul></nav><div class="c-app-shell-main"><header class="c-app-shell-top">' + UIX.html`<div class="c-app-shell-title"><h1 class="c-app-shell-h">${props.title}</h1><p class="c-app-shell-sub">${props.sub}</p></div>` +
    '<div class="c-app-shell-tools">' + ctx.c('icon-button', { icon: 'search', label: ctx.t('nav.search'), act: 'c-app-shell-go' }) + '<span class="c-app-shell-bell">' +
    ctx.c('icon-button', { icon: 'bell', label: ctx.t('nav.alerts', { n: props.count || 0 }), act: 'c-app-shell-go' }) + (props.count ? '<span class="c-app-shell-count" aria-hidden="true">' + ctx.n(props.count) + '</span>' : '') + '</span>' +
    UIX.html`<p class="c-app-shell-me"><span class="c-app-shell-face" aria-hidden="true">${String(props.name || '').slice(0, 1)}</span><span class="c-app-shell-who"><b>${props.name}</b><span>${props.role}</span></span></p></div></header>` +
    UIX.html`<p class="c-app-shell-note" role="status" data-review="note" hidden>${ctx.t('nav.elsewhere')}</p>` + '<main class="c-app-shell-page" id="main">' + (props.children || '') + '</main></div></div>';
});
var MARK = '<svg viewBox="0 0 80 80"><path class="c-app-shell-water" d="M68 19C68 41 55 48 40 54"/><path d="M12 19C12 42 40 40 40 70"/><circle cx="40" cy="19" r="5"/></svg>';
UIX.action('c-app-shell-go', function (el) { var note = el.ownerDocument.querySelector('.c-app-shell-note'); note.hidden = false; });
UIX.action('c-app-shell-skip', function (el) { var main = el.ownerDocument.getElementById('main'); main.tabIndex = -1; main.focus(); });
