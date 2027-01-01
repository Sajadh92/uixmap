/* props: id, title, text, children (safe HTML), variant (info, success, warning, danger), actions (safe HTML), close (true shows the close button), focusable (true lets a form move the focus here); uses: icon-button */
UIX.component('alert', function (props, ctx) {
  var variant = ['success', 'warning', 'danger'].indexOf(props.variant) === -1 ? 'info' : props.variant, urgent = variant === 'danger' || variant === 'warning';
  var icon = variant === 'success' ? ctx.icon('success') : variant === 'warning' ? ctx.icon('warning') : variant === 'danger' ? ctx.icon('error') : ctx.icon('info');
  var kind = variant === 'success' ? ctx.t('c.alert.success') : variant === 'warning' ? ctx.t('c.alert.warning') : variant === 'danger' ? ctx.t('c.alert.danger') : ctx.t('c.alert.info');
  return '<div class="c-alert c-alert-' + variant + '" role="' + (urgent ? 'alert' : 'status') + '"' + (props.id ? UIX.html` id="${props.id}"` : '') +
    (props.focusable === true || props.focusable === 'true' ? ' tabindex="-1"' : '') + '><span class="c-alert-icon">' + icon + '<span class="c-alert-kind">' + kind + '</span></span>' +
    '<div class="c-alert-body">' + (props.title ? UIX.html`<p class="c-alert-title">${props.title}</p>` : '') + (props.text ? UIX.html`<p class="c-alert-text">${props.text}</p>` : '') +
    (props.children || '') + (props.actions ? '<div class="c-alert-actions">' + props.actions + '</div>' : '') + '</div>' +
    (props.close === true || props.close === 'true' ? ctx.c('icon-button', { icon: 'close', label: ctx.t('c.alert.close'), act: 'c-alert-close' }) : '') + '</div>';
});
/* The close button goes away with the message, so the focus moves to the main part of the page. */
UIX.action('c-alert-close', function (el) {
  var home = document.querySelector('main') || document.body;
  el.closest('.c-alert').remove();
  if (!home.hasAttribute('tabindex')) home.tabIndex = -1;
  home.focus({ preventScroll: true });
});
