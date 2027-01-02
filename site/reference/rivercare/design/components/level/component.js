/* props: value (1 to 5), variant (small, large, wall); uses: - */
UIX.component('level', function (props, ctx) {
  var n = Math.min(5, Math.max(1, Number(props.value) || 5)), names = [ctx.t('level.1'), ctx.t('level.2'), ctx.t('level.3'), ctx.t('level.4'), ctx.t('level.5')];
  /* The number is the sign. The colour only repeats it. */
  return '<span class="c-level c-level-' + n + (props.variant === 'large' ? ' c-level-large' : props.variant === 'wall' ? ' c-level-wall' : props.variant === 'small' ? ' c-level-small' : '') + '">' +
    '<span aria-hidden="true">' + n + '</span>' + UIX.html`<span class="c-level-name">${names[n - 1]}</span></span>`;
});
