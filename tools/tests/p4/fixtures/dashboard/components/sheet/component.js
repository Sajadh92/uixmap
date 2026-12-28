/* props: id, title, children (safe HTML), end (safe HTML for the foot), variant (side, start), back (screen and state for close), state (open), inline (true shows it in place on a board); uses: icon-button */
(function () {
  var still = [], from = null;
  function hold(node) {
    for (; node && node !== document.body; node = node.parentElement) {
      Array.prototype.forEach.call(node.parentElement.children, function (one) { if (one !== node && !one.inert) { one.inert = true; still.push(one); } });
    }
  }
  function close(box) {
    still.splice(0).forEach(function (one) { one.inert = false; });
    box.hidden = true;
    var back = from || document.querySelector('[aria-controls="' + CSS.escape(box.id) + '"]');
    from = null;
    if (back) back.focus();
  }
  UIX.component('sheet', function (props, ctx) {
    var id = props.id || 'c-sheet', shown = props.state === 'open', leave = props.back ? { go: props.back } : { act: 'c-sheet-close' };
    return UIX.html`<div class="c-sheet c-sheet-${props.variant === 'start' ? 'start' : 'side'}${props.inline ? ' is-inline' : ''}${shown ? ' is-open' : ''}" id="${id}"${UIX.raw(shown ? '' : ' hidden')}>` +
      '<div class="c-sheet-box" role="dialog" aria-modal="' + (props.inline ? 'false' : 'true') + '" tabindex="-1"' + UIX.html` aria-labelledby="${id}-title">` +
      UIX.html`<div class="c-sheet-top"><h2 class="c-sheet-title" id="${id}-title">${props.title}</h2>` + ctx.c('icon-button', Object.assign({ icon: 'close', label: ctx.t('c.sheet.close') }, leave)) + '</div>' +
      '<div class="c-sheet-body">' + (props.children || '') + '</div>' + (props.end ? '<div class="c-sheet-end">' + props.end + '</div>' : '') + '</div></div>';
  });
  UIX.action('c-sheet-open', function (el) {
    var box = document.getElementById(el.getAttribute('aria-controls'));
    from = el;
    box.hidden = false;
    hold(box);
    box.querySelector('.c-sheet-box').focus();
  });
  UIX.action('c-sheet-close', function (el) { close(el.closest('.c-sheet')); });
  function leave(sheet) { sheet.querySelector('.c-sheet-top button').click(); }
  document.addEventListener('click', function (event) { if (event.target.matches('.c-sheet:not(.is-inline)')) leave(event.target); });
  document.addEventListener('keydown', function (event) {
    var sheet = event.target.closest('.c-sheet');
    if (event.key !== 'Escape' || !sheet) return;
    event.preventDefault();
    leave(sheet);
  });
})();
