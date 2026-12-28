/* props: variant (loading, empty, first, none, error, denied, offline), title, text, icon, level (2 to 6), action, act, go, rows (grey rows while loading), children (safe HTML); uses: button */
UIX.component('state-box', function (props, ctx) {
  var kinds = {
    loading: [ctx.t('c.state-box.loading'), ''],
    empty: [ctx.t('c.state-box.empty'), ctx.t('c.state-box.empty.text')],
    first: [ctx.t('c.state-box.first'), ctx.t('c.state-box.first.text')],
    none: [ctx.t('c.state-box.none'), ctx.t('c.state-box.none.text')],
    error: [ctx.t('c.state-box.error'), ctx.t('c.state-box.error.text')],
    denied: [ctx.t('c.state-box.denied'), ctx.t('c.state-box.denied.text')],
    offline: [ctx.t('c.state-box.offline'), ctx.t('c.state-box.offline.text')]
  };
  var kind = kinds[props.variant] ? props.variant : 'empty', words = kinds[kind], level = Math.min(6, Math.max(2, Number(props.level) || 2));
  if (kind === 'loading') {
    return UIX.html`<div class="c-state-box c-state-box-loading" role="status"><span class="c-state-box-hidden">${props.title || words[0]}</span>` +
      new Array((Number(props.rows) || 4) + 1).join('<span class="c-state-box-bar"></span>') + '</div>';
  }
  return '<div class="c-state-box c-state-box-' + kind + '" role="' + (kind === 'error' ? 'alert' : 'status') + '">' + '<span class="c-state-box-icon">' + (props.icon ? ctx.icon(props.icon) : kind === 'error' ? ctx.icon('error') : kind === 'offline' ? ctx.icon('offline') : kind === 'none' ? ctx.icon('search') : ctx.icon('out')) + '</span>' +
    '<h' + level + UIX.html` class="c-state-box-title">${props.title || words[0]}` + '</h' + level + '>' + UIX.html`<p class="c-state-box-text">${props.text || words[1]}</p>` + (props.children || '') +
    (props.action ? '<div class="c-state-box-action">' + ctx.c('button', { label: props.action, variant: kind === 'first' || kind === 'error' ? 'primary' : 'quiet', act: props.act, go: props.go }) + '</div>' : '') + '</div>';
});
