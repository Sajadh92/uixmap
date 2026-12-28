/* props: id, name, value, label, hint, error, checked, mixed, state (hover, focus, pressed, checked, mixed, error, disabled), required, disabled, labelHidden, act; uses: - */
(function () {
  var made = 0;
  UIX.component('checkbox', function (props, ctx) {
    var yes = function (value) { return value === true || value === 'true'; };
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var id = props.id || 'c-checkbox-' + (made += 1), error = say(props.error), wrong = Boolean(error) || props.state === 'error';
    var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    var about = [props.hint && id + '-hint', wrong && id + '-error'].filter(Boolean).join(' ');
    var extra = (props.name ? UIX.html` name="${props.name}"` : '') + (props.value === undefined ? '' : UIX.html` value="${String(props.value)}"`) +
      (about ? UIX.html` aria-describedby="${about}"` : '') + (props.act ? UIX.html` data-act="${props.act}"` : '') +
      (yes(props.checked) || props.state === 'checked' ? ' checked' : '') + (yes(props.mixed) || props.state === 'mixed' ? ' data-mixed' : '') +
      (wrong ? ' aria-invalid="true"' : '') + (yes(props.required) ? ' required' : '') + (props.state === 'disabled' || yes(props.disabled) ? ' disabled' : '');
    return '<div class="c-checkbox">' + UIX.html`<label class="c-checkbox-row${forced}" for="${id}"><span class="c-checkbox-cell"><input type="checkbox" class="c-checkbox-box" id="${id}"${UIX.raw(extra)}>` +
      '<span class="c-checkbox-on">' + ctx.icon('check') + '</span><span class="c-checkbox-some">' + ctx.icon('minus') + '</span></span>' +
      UIX.html`<span class="c-checkbox-label${yes(props.labelHidden) ? ' is-hidden' : ''}">${say(props.label)}</span></label>` +
      (props.hint ? UIX.html`<p class="c-checkbox-hint" id="${id}-hint">${say(props.hint)}</p>` : '') +
      (wrong ? UIX.html`<p class="c-checkbox-error" id="${id}-error">` + ctx.icon('error') + UIX.html`<span>${error || ctx.t('c.checkbox.wrong')}</span></p>` : '') + '</div>';
  });
  /* "Some of them" exists only as a property of the element, so it is set after each drawing. */
  new MutationObserver(function () {
    document.querySelectorAll('.c-checkbox-box[data-mixed]').forEach(function (box) { box.removeAttribute('data-mixed'); box.indeterminate = true; });
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
