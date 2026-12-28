/* props: variant (empty, error, loading), title */
UIX.component('state-box', function (props, ctx) {
  var kind = props.variant === 'error' || props.variant === 'loading' ? props.variant : 'empty';
  if (kind === 'loading') {
    var bars = '<div class="c-state-box-row" aria-hidden="true"><div class="c-state-box-bar"></div><div class="c-state-box-bar"></div></div>';
    return '<div class="c-state-box c-state-box-loading" role="status" aria-label="' + ctx.t('list.loading') + '">' +
      new Array(7).join(bars) + '</div>';
  }
  var failed = kind === 'error';
  var admin = ctx.can('admin');
  var text = failed ? ctx.t('list.error.help') : admin ? ctx.t('list.empty.admin') : ctx.t('list.empty.viewer');
  var title = failed ? ctx.t('list.error') : ctx.t('list.empty');
  var shape = failed ?
    '<circle cx="24" cy="24" r="18"></circle><path d="M24 14v12M24 33v.5"></path>' :
    '<path d="M7 16 24 7l17 9v17l-17 9-17-9zM7 16l17 9 17-9M24 25v17"></path>';
  var action = failed ? ctx.c('button', {label: ctx.t('list.retry'), variant: 'primary', go: ctx.screen + ':default'}) :
    admin ? ctx.c('button', {label: ctx.t('list.add'), variant: 'primary', act: 'next-step'}) : '';
  return '<div class="c-state-box c-state-box-' + kind + '" role="' + (failed ? 'alert' : 'status') + '">' +
    '<svg class="c-state-box-icon" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + shape + '</svg>' +
    '<h2 class="c-state-box-title">' + title + '</h2><p class="c-state-box-text">' + text + '</p>' +
    (action ? '<div class="c-state-box-action">' + action + '</div>' : '') + '</div>';
});
