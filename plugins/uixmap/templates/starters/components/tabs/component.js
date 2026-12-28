/* props: id, label, tabs ([{id, label, count, disabled, panel as safe HTML}]), selected (an id), state (hover, focus, pressed, selected, disabled); uses: - */
(function () {
  var made = 0;
  function show(tab) {
    tab.closest('[role="tablist"]').querySelectorAll('[role="tab"]').forEach(function (one) {
      var on = one === tab, panel = document.getElementById(one.getAttribute('aria-controls'));
      one.setAttribute('aria-selected', String(on));
      one.tabIndex = on ? 0 : -1;
      if (panel) panel.hidden = !on;
    });
    tab.focus();
    tab.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }
  UIX.component('tabs', function (props, ctx) {
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var id = props.id || 'c-tabs-' + (made += 1), tabs = props.tabs || [], free = tabs.filter(function (one) { return !one.disabled; });
    var now = (free.filter(function (one) { return one.id === props.selected; })[0] || free[0] || {}).id;
    var forced = ['hover', 'focus', 'pressed', 'selected'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    return UIX.html`<div class="c-tabs"><div class="c-tabs-list" role="tablist" data-scroll-x="ok" aria-label="${say(props.label) || ctx.t('c.tabs.label')}">` + tabs.map(function (one) {
      var on = one.id === now, off = one.disabled || props.state === 'disabled';
      return UIX.html`<button type="button" role="tab" class="c-tabs-tab${on ? forced : ''}" id="${id}-${one.id}" aria-controls="${id}-${one.id}-panel" aria-selected="${String(on)}" tabindex="${on ? '0' : '-1'}" data-act="c-tabs-show"${UIX.raw(off ? ' aria-disabled="true"' : '')}>` +
        UIX.html`<span>${say(one.label)}</span>` + (one.count === undefined ? '' : ' <span class="c-tabs-count">' + ctx.n(one.count) + '</span>') + '</button>';
    }).join('') + '</div>' + tabs.map(function (one) {
      return UIX.html`<div class="c-tabs-panel" role="tabpanel" tabindex="0" id="${id}-${one.id}-panel" aria-labelledby="${id}-${one.id}"${UIX.raw(one.id === now ? '' : ' hidden')}>` + (one.panel || '') + '</div>';
    }).join('') + '</div>';
  });
  UIX.action('c-tabs-show', show);
  document.addEventListener('keydown', function (event) {
    if (!event.target.matches('.c-tabs-tab')) return;
    var all = Array.prototype.slice.call(event.target.parentElement.querySelectorAll('[role="tab"]:not([aria-disabled="true"])')), at = all.indexOf(event.target);
    var ahead = document.documentElement.dir === 'rtl' ? 'ArrowLeft' : 'ArrowRight', back = ahead === 'ArrowLeft' ? 'ArrowRight' : 'ArrowLeft';
    var to = event.key === ahead ? all[(at + 1) % all.length] : event.key === back ? all[(at - 1 + all.length) % all.length] : event.key === 'Home' ? all[0] : event.key === 'End' ? all[all.length - 1] : null;
    if (!to) return;
    event.preventDefault();
    show(to);
  });
})();
