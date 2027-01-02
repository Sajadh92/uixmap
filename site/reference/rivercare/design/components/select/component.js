/* props: id, name, label, hint, error, value, options ([{value, label, disabled}] or words), placeholder, state (hover, focus, pressed, filled, error, readonly, disabled), required, optional, readonly, disabled, labelHidden; uses: - */
(function () {
  var made = 0;
  UIX.component('select', function (props, ctx) {
    var yes = function (value) { return value === true || value === 'true'; };
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var id = props.id || 'c-select-' + (props.name || (made += 1)), error = say(props.error), wrong = Boolean(error) || props.state === 'error';
    var value = props.value === undefined || props.value === null ? '' : String(props.value);
    var options = (Array.isArray(props.options) ? props.options : []).map(function (one) { return typeof one === 'object' ? one : { value: one, label: one }; });
    var picked = options.filter(function (one) { return String(one.value) === value; })[0];
    var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    var about = [props.hint && id + '-hint', wrong && id + '-error'].filter(Boolean).join(' '), box;
    /* The browser has no read-only list, so the chosen answer is shown as text and still sent with the form. */
    if (props.state === 'readonly' || yes(props.readonly)) {
      box = UIX.html`<output class="c-select-box is-readonly" id="${id}"><bdi>${picked ? say(picked.label) : ctx.t('c.select.none')}</bdi></output><input type="hidden" name="${props.name}" value="${value}">`;
    } else {
      box = '<span class="c-select-row"><select class="c-select-box' + forced + (picked || props.state === 'filled' ? ' is-filled' : '') + (wrong ? ' is-error' : '') + '"' +
        UIX.html` id="${id}" name="${props.name}"` + (about ? UIX.html` aria-describedby="${about}"` : '') + (wrong ? ' aria-invalid="true"' : '') +
        (yes(props.required) ? ' required' : '') + (props.state === 'disabled' || yes(props.disabled) ? ' disabled' : '') + '>' +
        (picked ? '' : UIX.html`<option value="" selected${UIX.raw(yes(props.required) ? ' disabled' : '')}>${say(props.placeholder) || ctx.t('c.select.choose')}</option>`) +
        options.map(function (one) {
          return UIX.html`<option value="${String(one.value)}"${UIX.raw((one === picked ? ' selected' : '') + (yes(one.disabled) ? ' disabled' : ''))}>${say(one.label)}</option>`;
        }).join('') + '</select><span class="c-select-arrow">' + ctx.icon('chevron-down') + '</span></span>';
    }
    return '<div class="c-select">' + UIX.html`<label class="c-select-label${yes(props.labelHidden) ? ' is-hidden' : ''}" for="${id}">${say(props.label)}` +
      (yes(props.optional) ? ' <span class="c-select-mark">' + ctx.t('c.select.optional') + '</span>' : '') + '</label>' +
      (props.hint ? UIX.html`<p class="c-select-hint" id="${id}-hint">${say(props.hint)}</p>` : '') + box +
      (wrong ? UIX.html`<p class="c-select-error" id="${id}-error">` + ctx.icon('error') + UIX.html`<span>${error || ctx.t('c.select.wrong')}</span></p>` : '') + '</div>';
  });
})();
