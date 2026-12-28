/* props: label, variant (primary, quiet), state (hover, focus, disabled), disabled, named (label for screen readers), go, act */
UIX.component('button', function (props, ctx) {
  var variant = props.variant === 'quiet' ? 'quiet' : 'primary';
  var state = props.state === 'hover' || props.state === 'focus' ? ' is-' + props.state : '';
  var off = props.state === 'disabled' || props.disabled === true || props.disabled === 'true';
  var extra = '';
  if (off) extra += ' disabled';
  if (props.named) extra += UIX.html` aria-label="${props.named}"`;
  if (props.go) extra += UIX.html` data-go="${props.go}"`;
  if (props.act) extra += UIX.html` data-act="${props.act}"`;
  return UIX.html`<button type="button" class="c-button c-button-${variant}${state}"${UIX.raw(extra)}>${props.label || 'Button'}</button>`;
});
