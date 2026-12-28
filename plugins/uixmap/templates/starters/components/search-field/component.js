/* props: id, name, label, value, result (a sentence such as "12 found"), state (hover, focus, filled, loading, disabled), disabled; uses: icon-button */
(function () {
  var made = 0;
  function sync(box) { box.closest('.c-search-field').querySelector('.c-search-field-clear').hidden = !box.value || box.disabled; }
  UIX.component('search-field', function (props, ctx) {
    var id = props.id || 'c-search-field-' + (made += 1), off = props.state === 'disabled' || props.disabled === true;
    var value = props.value || '', label = props.label || ctx.t('c.search-field.label'), busy = props.state === 'loading';
    var forced = ['hover', 'focus'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    /* The status line is always there, so a screen reader hears the new number when it changes. */
    return UIX.html`<form class="c-search-field" role="search"><label class="c-search-field-label" for="${id}">${label}</label>` +
      '<div class="c-search-field-row' + forced + (value || props.state === 'filled' ? ' is-filled' : '') + (off ? ' is-disabled' : '') + '"><span class="c-search-field-icon">' + ctx.icon('search') + '</span>' +
      UIX.html`<input type="search" class="c-search-field-box" id="${id}" name="${props.name || 'q'}" value="${value}" placeholder="${label}" dir="${value ? 'auto' : ctx.dir}" enterkeyhint="search" autocomplete="off"${UIX.raw(off ? ' disabled' : '')}>` +
      '<span class="c-search-field-clear"' + (value && !off ? '' : ' hidden') + '>' + ctx.c('icon-button', { icon: 'close', label: ctx.t('c.search-field.clear'), act: 'c-search-field-clear' }) + '</span></div>' +
      '<p class="c-search-field-result' + (busy ? ' is-loading' : '') + '" role="status">' + UIX.html`${busy ? ctx.t('c.search-field.loading') : props.result}` + '</p></form>';
  });
  UIX.action('c-search-field-clear', function (el) {
    var box = el.closest('.c-search-field').querySelector('.c-search-field-box');
    box.value = '';
    box.dispatchEvent(new Event('input', { bubbles: true }));
    box.focus();
  });
  document.addEventListener('input', function (event) { if (event.target.matches('.c-search-field-box')) sync(event.target); });
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape' || !event.target.matches('.c-search-field-box') || !event.target.value) return;
    event.preventDefault();
    event.stopPropagation();
    event.target.value = '';
    event.target.dispatchEvent(new Event('input', { bubbles: true }));
  });
})();
