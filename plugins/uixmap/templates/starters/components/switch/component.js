/* props: id, name, label, hint, on, state (hover, focus, pressed, on, loading, disabled), disabled, loading, act; uses: - */
(function () {
  var made = 0;
  UIX.component('switch', function (props, ctx) {
    var yes = function (value) { return value === true || value === 'true'; };
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var id = props.id || 'c-switch-' + (props.name || (made += 1)), busy = props.state === 'loading' || yes(props.loading);
    var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    var extra = (props.name ? UIX.html` name="${props.name}"` : '') + (props.hint ? UIX.html` aria-describedby="${id}-hint"` : '') +
      (props.act ? UIX.html` data-act="${props.act}"` : '') + (yes(props.on) || props.state === 'on' ? ' checked' : '') +
      (props.state === 'disabled' || yes(props.disabled) ? ' disabled' : busy ? ' aria-disabled="true"' : '');
    /* The words say the state too, so the place of the knob and the colour are never the only sign. */
    return '<div class="c-switch">' + UIX.html`<label class="c-switch-row${forced}${busy ? ' is-loading' : ''}" for="${id}"><input type="checkbox" role="switch" class="c-switch-box" id="${id}"${UIX.raw(extra)}>` +
      '<span class="c-switch-off" aria-hidden="true">' + ctx.t('c.switch.off') + '</span><span class="c-switch-on" aria-hidden="true">' + ctx.t('c.switch.on') + '</span>' +
      UIX.html`<span class="c-switch-label">${say(props.label)}</span></label>` +
      (busy ? '<p class="c-switch-hint" role="status">' + ctx.t('c.switch.loading') + '</p>' : '') +
      (props.hint ? UIX.html`<p class="c-switch-hint" id="${id}-hint">${say(props.hint)}</p>` : '') + '</div>';
  });
  document.addEventListener('click', function (event) {
    if (event.target.matches('.c-switch-box[aria-disabled="true"]')) event.preventDefault();
  });
})();
