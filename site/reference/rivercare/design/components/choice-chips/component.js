/* props: label, items ([{id, label, level, count, on}]), act, state (hover, focus, pressed, disabled), multiple (false makes one choice); uses: level */
UIX.component('choice-chips', function (props, ctx) {
  var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
  return UIX.html`<div class="c-choice-chips" data-scroll-x="ok" role="group" aria-label="${props.label || ctx.t('chips.label')}">` + (props.items || []).map(function (one, at) {
    return '<button type="button" class="c-choice-chips-one' + (at ? '' : forced) + '" aria-pressed="' + Boolean(one.on) + '"' + UIX.html` data-id="${one.id}" data-act="${props.act || 'c-choice-chips-press'}"` +
      (props.state === 'disabled' ? ' disabled' : '') + '>' + (one.level ? ctx.c('level', { value: one.level, variant: 'small' }) : '') + (one.label ? UIX.html`<span class="c-choice-chips-label">${one.label}</span>` : '') +
      (one.count === undefined ? '' : '<span class="c-choice-chips-count">' + ctx.n(one.count) + '</span>') + '</button>';
  }).join('') + '</div>';
});
UIX.action('c-choice-chips-press', function (el) {
  Array.prototype.forEach.call(el.parentElement.children, function (one) { one.setAttribute('aria-pressed', String(one === el)); });
});
