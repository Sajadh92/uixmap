/* props: label, variant (neutral, info, success, warning, danger, count), icon, count, max (99), named (the whole sentence for a count, such as "3 unread"); uses: - */
UIX.component('badge', function (props, ctx) {
  var kinds = ['info', 'success', 'warning', 'danger', 'count'], variant = kinds.indexOf(props.variant) === -1 ? 'neutral' : props.variant;
  if (variant === 'count') {
    var count = Number(props.count) || 0, max = Number(props.max) || 99;
    if (!count) return '';
    return '<span class="c-badge c-badge-count"><span aria-hidden="true">' + ctx.n(count > max ? max.toLocaleString('en-US') + '+' : count) + '</span>' +
      UIX.html`<span class="c-badge-named">${props.named || ctx.t('c.badge.count', { n: count })}</span></span>`;
  }
  /* The word carries the meaning. The colour and the icon only repeat it. */
  return '<span class="c-badge c-badge-' + variant + '">' + (props.icon ? ctx.icon(props.icon) : '') + UIX.html`<span class="c-badge-text">${props.label}</span></span>`;
});
