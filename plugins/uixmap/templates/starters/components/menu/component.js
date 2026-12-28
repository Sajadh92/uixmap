/* props: id, label, icon (then the button shows only the icon), items ([{label, icon, go, act, apart (a line above), disabled, why}]), align (start, end), state (hover, focus, pressed, open, disabled); uses: button, icon-button */
(function () {
  var made = 0, typed = '', since = 0;
  function items(list) { return Array.prototype.slice.call(list.querySelectorAll('[role="menuitem"]')); }
  function opener(list) { return document.querySelector('[aria-controls="' + CSS.escape(list.id) + '"]'); }
  function close(list, back) {
    var button = opener(list);
    list.hidden = true;
    /* A project's own button may not carry "controls", so the opener can be missing. */
    if (!button) return;
    button.setAttribute('aria-expanded', 'false');
    if (back) button.focus();
  }
  function open(button, last) {
    var list = document.getElementById(button.getAttribute('aria-controls')), all = items(list);
    document.querySelectorAll('.c-menu-list:not([hidden])').forEach(function (one) { close(one); });
    list.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    if (all.length) all[last ? all.length - 1 : 0].focus();
  }
  UIX.component('menu', function (props, ctx) {
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var id = props.id || 'c-menu-' + (made += 1), shown = props.state === 'open', label = say(props.label) || ctx.t('c.menu.label');
    var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    var trigger = { id: id + '-button', label: label, icon: props.icon, variant: props.icon ? 'plain' : 'quiet', controls: id, popup: 'menu', expanded: String(shown), act: 'c-menu-toggle', disabled: props.state === 'disabled' };
    return '<div class="c-menu">' + (props.icon ? ctx.c('icon-button', trigger) : ctx.c('button', trigger)) +
      UIX.html`<div class="c-menu-list c-menu-${props.align === 'start' ? 'start' : 'end'}" id="${id}" role="menu" aria-labelledby="${id}-button"${UIX.raw(shown || forced ? '' : ' hidden')}>` + (props.items || []).map(function (one, at) {
      return (one.apart ? '<div class="c-menu-line" role="separator"></div>' : '') + '<button type="button" role="menuitem" tabindex="-1" class="c-menu-item' + (at ? '' : forced) + '"' +
        (one.go ? UIX.html` data-go="${one.go}"` : one.act ? UIX.html` data-act="${one.act}"` : '') + (one.disabled ? ' aria-disabled="true"' : '') + '>' +
        (one.icon ? ctx.icon(one.icon) : '') + UIX.html`<span class="c-menu-text">${say(one.label)}` + (one.why ? UIX.html`<span class="c-menu-why">${say(one.why)}</span>` : '') + '</span></button>';
    }).join('') + '</div></div>';
  });
  UIX.action('c-menu-toggle', function (el) {
    if (el.getAttribute('aria-expanded') === 'true') close(document.getElementById(el.getAttribute('aria-controls')), true); else open(el);
  });
  document.addEventListener('click', function (event) {
    var item = event.target.closest('.c-menu-item'), inside = event.target.closest('.c-menu');
    if (item && item.getAttribute('aria-disabled') !== 'true') close(item.closest('.c-menu-list'), true);
    document.querySelectorAll('.c-menu-list:not([hidden])').forEach(function (list) { if (!inside || !inside.contains(list)) close(list); });
  });
  document.addEventListener('keydown', function (event) {
    var list = event.target.closest('.c-menu-list'), key = event.key;
    if (!list) {
      if (event.target.matches('.c-menu [aria-haspopup="menu"]') && (key === 'ArrowDown' || key === 'ArrowUp')) { event.preventDefault(); open(event.target, key === 'ArrowUp'); }
      return;
    }
    var all = items(list), at = all.indexOf(event.target), to = null;
    if (key === 'Escape') { event.preventDefault(); event.stopPropagation(); close(list, true); return; }
    if (key === 'Tab') { close(list, true); return; }
    if (key === 'ArrowDown') to = all[(at + 1) % all.length];
    else if (key === 'ArrowUp') to = all[(at - 1 + all.length) % all.length];
    else if (key === 'Home') to = all[0];
    else if (key === 'End') to = all[all.length - 1];
    else if (key.length === 1 && key !== ' ') {
      typed = event.timeStamp - since < 600 ? typed + key.toLowerCase() : key.toLowerCase();
      since = event.timeStamp;
      to = all.slice(at + (typed.length > 1 ? 0 : 1)).concat(all).filter(function (one) { return one.textContent.trim().toLowerCase().indexOf(typed) === 0; })[0];
    }
    if (to) { event.preventDefault(); to.focus(); }
  });
})();
