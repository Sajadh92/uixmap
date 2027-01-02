/* props: id, name, label, hint, error, value, variant (text, area), type (text, email, tel, url, password), state (hover, focus, filled, error, readonly, disabled), required, optional, readonly, disabled, autocomplete, inputmode (numeric or decimal for a number), rows; uses: - */
(function () {
  var made = 0;
  UIX.component('field', function (props, ctx) {
    var yes = function (value) { return value === true || value === 'true'; };
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var attr = function (name, value) { return value === undefined || value === null || value === '' ? '' : ' ' + name + '="' + UIX.html`${String(value)}` + '"'; };
    var id = props.id || 'c-field-' + (props.name || (made += 1)), type = props.type || 'text';
    var locked = props.state === 'readonly' || yes(props.readonly), off = props.state === 'disabled' || yes(props.disabled);
    var error = say(props.error), wrong = Boolean(error) || props.state === 'error', value = props.value === undefined || props.value === null ? '' : props.value;
    var forced = ['hover', 'focus'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    /* An address or a number is read left to right in every language. A free text follows its own letters. */
    var ltr = type !== 'text' || props.inputmode === 'numeric' || props.inputmode === 'decimal';
    var about = [props.hint && id + '-hint', wrong && id + '-error'].filter(Boolean).join(' ');
    var extra = attr('id', id) + attr('name', props.name) + attr('autocomplete', props.autocomplete) + attr('inputmode', props.inputmode) + attr('aria-describedby', about) +
      ' dir="' + (ltr ? 'ltr' : value === '' ? ctx.dir : 'auto') + '"' + (wrong ? ' aria-invalid="true"' : '') +
      (yes(props.required) ? ' required' : '') + (locked ? ' readonly' : '') + (off ? ' disabled' : '');
    var classes = ' class="c-field-box' + forced + (value !== '' || props.state === 'filled' ? ' is-filled' : '') + (locked ? ' is-readonly' : '') + (wrong ? ' is-error' : '') + '"';
    var box = props.variant === 'area' ? '<textarea' + classes + extra + ' rows="' + (Number(props.rows) || 4) + '">' + UIX.html`${value}` + '</textarea>' :
      '<input type="' + UIX.html`${type}` + '"' + classes + extra + attr('value', value) + '>';
    var reveal = type === 'password' && !off ? '<button type="button" class="c-field-reveal" data-act="c-field-reveal" aria-controls="' + UIX.html`${id}` + '">' +
      '<span>' + ctx.t('c.field.show') + '</span><span hidden>' + ctx.t('c.field.hide') + '</span></button>' : '';
    return '<div class="c-field">' + UIX.html`<label class="c-field-label" for="${id}">${say(props.label)}` +
      (yes(props.optional) ? ' <span class="c-field-mark">' + ctx.t('c.field.optional') + '</span>' : '') + '</label>' +
      (props.hint ? UIX.html`<p class="c-field-hint" id="${id}-hint">${say(props.hint)}</p>` : '') +
      '<div class="c-field-row">' + box + reveal + '</div>' +
      (wrong ? UIX.html`<p class="c-field-error" id="${id}-error">` + ctx.icon('error') + '<span>' + UIX.html`${error || ctx.t('c.field.wrong')}` + '</span></p>' : '') + '</div>';
  });
  UIX.action('c-field-reveal', function (el) {
    var box = document.getElementById(el.getAttribute('aria-controls')), show = box.type === 'password';
    box.type = show ? 'text' : 'password';
    el.children[0].hidden = show;
    el.children[1].hidden = !show;
  });
})();
