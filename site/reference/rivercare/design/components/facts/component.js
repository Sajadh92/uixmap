/* props: label, items ([{value, label, note, hot}]), state (loading); uses: - */
UIX.component('facts', function (props, ctx) {
  var busy = props.state === 'loading';
  return UIX.html`<dl class="c-facts" aria-label="${props.label || ctx.t('facts.label')}">` + (props.items || []).map(function (one) {
    return '<div class="c-facts-one' + (one.hot ? ' is-hot' : '') + UIX.html`"><dt class="c-facts-label">${one.label}</dt><dd class="c-facts-value">` +
      (busy ? '<span class="c-facts-bar"></span>' : ctx.n(one.value) + (one.note ? UIX.html` <span class="c-facts-note">${one.note}</span>` : '')) + '</dd></div>';
  }).join('') + '</dl>';
});
