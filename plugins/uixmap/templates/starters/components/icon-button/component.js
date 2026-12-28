/* props: icon, label (the name, always needed), variant (plain, framed), state (hover, focus, pressed, disabled, loading), on (true or false makes it a toggle), mirror (true when the icon points), disabled, id, controls, popup, expanded, go, act; uses: - */
UIX.component('icon-button', function (props, ctx) {
  var yes = function (value) { return value === true || value === 'true'; };
  var attr = function (name, value) { return value === undefined || value === null || value === '' ? '' : ' ' + name + '="' + UIX.html`${String(value)}` + '"'; };
  var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
  var busy = props.state === 'loading';
  var extra = props.state === 'disabled' || yes(props.disabled) ? ' disabled' : busy ? ' aria-disabled="true"' : '';
  extra += attr('id', props.id) + attr('aria-pressed', props.on) + attr('aria-controls', props.controls) + attr('aria-haspopup', props.popup) +
    attr('aria-expanded', props.expanded) + attr('data-go', props.go) + attr('data-act', props.act);
  return '<button type="button" class="c-icon-button c-icon-button-' + (props.variant === 'framed' ? 'framed' : 'plain') + forced + (busy ? ' is-loading' : '') + '"' +
    extra + UIX.html` aria-label="${props.label}" title="${props.label}">` +
    (busy ? '<span class="c-icon-button-ring" aria-hidden="true"></span><span class="c-icon-button-wait" role="status">' + ctx.t('c.icon-button.loading') + '</span>' :
      '<span class="' + (yes(props.mirror) ? 'c-icon-button-arrow' : 'c-icon-button-icon') + '">' + ctx.icon(props.icon) + '</span>') + '</button>';
});
