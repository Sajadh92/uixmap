/* props: label, variant (here, out, late, repair, count), count, max (99), named (the whole sentence for a count, such as "3 unread"); uses: - */
UIX.component('badge', function (props, ctx) {
  var kinds = ['here', 'out', 'late', 'repair', 'count'], variant = kinds.indexOf(props.variant) === -1 ? 'here' : props.variant;
  if (variant === 'count') {
    var count = Number(props.count) || 0, max = Number(props.max) || 99;
    if (!count) return '';
    return '<span class="c-badge c-badge-count"><span aria-hidden="true">' + ctx.n(count > max ? max + '+' : count) + '</span>' +
      UIX.html`<span class="c-badge-named">${props.named || ctx.t('c.badge.count', { n: count })}</span></span>`;
  }
  /* The drawing is the tool on the wall: filled when it is here, an outline when its place is empty. The word says it too. */
  var mark = variant === 'here' ? ctx.icon('here') : variant === 'out' ? ctx.icon('out') : variant === 'late' ? ctx.icon('late') : ctx.icon('repair');
  var known = { here: ctx.t('c.badge.here'), out: ctx.t('c.badge.out'), late: ctx.t('c.badge.late'), repair: ctx.t('c.badge.repair') };
  return '<span class="c-badge c-badge-' + variant + '">' + mark + UIX.html`<span class="c-badge-text">${props.label || known[variant]}</span></span>`;
});
