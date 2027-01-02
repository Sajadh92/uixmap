/* props: id, text, variant (info, success, danger, loading), action, act, go, time (milliseconds; 0 stays), state (open), inline (true shows it in place on a board); uses: button, icon-button */
(function () {
  var clocks = new WeakMap(), open = [], MOST = 3;
  /* All messages stand in one place: top centre, under the header. The new one is first, and the others stand after it. */
  function lay() {
    var head = document.querySelector('.c-app-header-sticky'), at = head ? Math.max(0, head.getBoundingClientRect().bottom) : 0;
    open.forEach(function (toast) {
      toast.style.setProperty('--c-toast-y', at + 'px');
      at = toast.querySelector('.c-toast-box').getBoundingClientRect().bottom;
    });
  }
  function show(toast) {
    toast.querySelector('.c-toast-box').hidden = false;
    if (toast.classList.contains('is-inline')) return;
    open = [toast].concat(open.filter(function (one) { return one !== toast && one.isConnected; }));
    /* Too many: the oldest that may leave goes. One that waits for an answer stays. */
    while (open.length > MOST) {
      var old = open.filter(function (one, i) { return i && Number(one.dataset.time) > 0; }).pop();
      if (!old) break;
      hide(old);
    }
    lay();
  }
  function hide(toast) {
    clearTimeout(clocks.get(toast));
    var button = document.querySelector('[aria-controls="' + CSS.escape(toast.id) + '"]'), held = toast.contains(document.activeElement);
    toast.querySelector('.c-toast-box').hidden = true;
    open = open.filter(function (one) { return one !== toast && one.isConnected; });
    lay();
    if (held && button) button.focus();
  }
  /* The time stops while a person reads it, points at it, or has the focus in it. A finger leaves no pointer behind. */
  function wait(toast) {
    var time = Number(toast.dataset.time), held = toast.matches(':focus-within') || (matchMedia('(hover: hover)').matches && toast.matches(':hover'));
    clearTimeout(clocks.get(toast));
    if (time > 0 && !held) clocks.set(toast, setTimeout(function () { if (document.hidden) wait(toast); else hide(toast); }, time));
  }
  UIX.component('toast', function (props, ctx) {
    var variant = ['success', 'danger', 'loading'].indexOf(props.variant) === -1 ? 'info' : props.variant, shown = props.state === 'open';
    /* A message with an action, an error and a wait never leave alone. */
    var stays = props.action || variant === 'danger' || variant === 'loading', time = stays ? 0 : props.time === undefined ? (variant === 'success' ? 4000 : 5000) : Number(props.time);
    var icon = variant === 'success' ? ctx.icon('success') : variant === 'danger' ? ctx.icon('error') : variant === 'loading' ? '<span class="c-toast-ring"></span>' : ctx.icon('info');
    return UIX.html`<div class="c-toast c-toast-${variant}${props.inline ? ' is-inline' : ''}" id="${props.id || 'c-toast'}" data-time="${String(time)}" role="${variant === 'danger' ? 'alert' : 'status'}">` +
      '<div class="c-toast-box' + (shown ? ' is-open' : '') + '"' + (shown ? '' : ' hidden') + '><span class="c-toast-icon" aria-hidden="true">' + icon + '</span>' + UIX.html`<p class="c-toast-text">${props.text}</p>` +
      (props.action ? '<div class="c-toast-action">' + ctx.c('button', { label: props.action, variant: 'quiet', act: props.act, go: props.go }) + '</div>' : '') +
      (variant === 'loading' ? '' : ctx.c('icon-button', { icon: 'close', label: ctx.t('c.toast.close'), act: 'c-toast-close' })) + '</div></div>';
  });
  UIX.action('c-toast-show', function (el) {
    var toast = document.getElementById(el.getAttribute('aria-controls'));
    show(toast);
    wait(toast);
  });
  UIX.action('c-toast-close', function (el) { hide(el.closest('.c-toast')); });
  ['pointerover', 'pointerout', 'focusin', 'focusout'].forEach(function (name) {
    document.addEventListener(name, function (event) {
      var toast = event.target.closest && event.target.closest('.c-toast');
      if (toast) setTimeout(wait, 0, toast);
    });
  });
})();
