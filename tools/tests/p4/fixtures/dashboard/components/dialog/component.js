/* props: id, title, text, children (safe HTML), confirm, cancel, variant (question, danger), act, go (for the confirm button), back (screen and state for cancel), state (open, loading), inline (true shows it in place on a board); uses: button, icon-button */
(function () {
  var still = [], from = null;
  /* Everything outside the dialog stops to answer, so Tab, a press and a screen reader stay inside. */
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
  UIX.component('dialog', function (props, ctx) {
    var id = props.id || 'c-dialog', busy = props.state === 'loading', shown = busy || props.state === 'open', danger = props.variant === 'danger';
    var leave = props.back ? { go: props.back } : { act: 'c-dialog-close' };
    return UIX.html`<div class="c-dialog${props.inline ? ' is-inline' : ''}${shown ? ' is-open' : ''}" id="${id}"${UIX.raw(shown ? '' : ' hidden')}>` +
      '<div class="c-dialog-box' + (busy ? ' is-loading' : '') + '" role="' + (danger ? 'alertdialog' : 'dialog') + '" aria-modal="' + (props.inline ? 'false' : 'true') + '" tabindex="-1"' + UIX.html` aria-labelledby="${id}-title"` + (props.text ? UIX.html` aria-describedby="${id}-text"` : '') + '>' +
      UIX.html`<div class="c-dialog-top"><h2 class="c-dialog-title" id="${id}-title">${props.title}</h2>` + ctx.c('icon-button', Object.assign({ icon: 'close', label: ctx.t('c.dialog.close'), disabled: busy }, leave)) + '</div>' +
      '<div class="c-dialog-body">' + (props.text ? UIX.html`<p class="c-dialog-text" id="${id}-text">${props.text}</p>` : '') + (props.children || '') + '</div>' +
      '<div class="c-dialog-end">' + (props.confirm ? ctx.c('button', { label: props.confirm, variant: danger ? 'danger' : 'primary', loading: busy, act: props.act, go: props.go }) : '') +
      ctx.c('button', Object.assign({ label: props.cancel || ctx.t('c.dialog.cancel'), variant: 'quiet', disabled: busy }, leave)) + '</div></div></div>';
  });
  UIX.action('c-dialog-open', function (el) {
    var box = document.getElementById(el.getAttribute('aria-controls')), panel = box.querySelector('.c-dialog-box');
    from = el;
    box.hidden = false;
    hold(box);
    /* A field gets the focus first. A question gets it on its text, never on the button that deletes. */
    (panel.querySelector('.c-dialog-body :is(input,select,textarea):not([disabled],[type="hidden"])') || panel).focus();
  });
  UIX.action('c-dialog-close', function (el) { close(el.closest('.c-dialog')); });
  document.addEventListener('keydown', function (event) {
    var box = event.target.closest('.c-dialog'), leave = box && box.querySelector('.c-dialog-top button');
    if (event.key !== 'Escape' || !leave || leave.disabled) return;
    event.preventDefault();
    leave.click();
  });
})();
