/* props: label, variant (primary, quiet, danger), state (hover, focus, pressed, disabled, loading), type (button, submit), icon, named (must hold the label), disabled, loading, id, name, value, controls, popup, expanded, go, act; uses: - */
UIX.component('button', function (props, ctx) {
  var yes = function (value) { return value === true || value === 'true'; };
  var attr = function (name, value) { return value === undefined || value === null || value === '' ? '' : ' ' + name + '="' + UIX.html`${String(value)}` + '"'; };
  var variant = ['quiet', 'danger'].indexOf(props.variant) === -1 ? 'primary' : props.variant;
  var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
  var busy = props.state === 'loading' || yes(props.loading);
  /* While it waits the button keeps the focus, so it is not "disabled", it only refuses the press. */
  var extra = props.state === 'disabled' || yes(props.disabled) ? ' disabled' : busy ? ' aria-disabled="true"' : '';
  extra += attr('id', props.id) + attr('name', props.name) + attr('value', props.value) + attr('aria-label', props.named) +
    attr('aria-controls', props.controls) + attr('aria-haspopup', props.popup) + attr('aria-expanded', props.expanded) +
    attr('data-go', props.go) + attr('data-act', props.act);
  return '<button type="' + (props.type === 'submit' ? 'submit' : 'button') + '" class="c-button c-button-' + variant + forced + (busy ? ' is-loading' : '') + '"' + extra + '>' +
    (busy ? '<span class="c-button-ring" aria-hidden="true"></span>' : props.icon ? ctx.icon(props.icon) : '') +
    UIX.html`<span class="c-button-label">${props.label}</span>` +
    (busy ? '<span class="c-button-wait" role="status">' + ctx.t('c.button.loading') + '</span>' : '') + '</button>';
});
