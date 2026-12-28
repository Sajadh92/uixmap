/* props: id, label, items ([{id, label, icon, count, named (the sentence for the count), go, disabled, items}]), current (an id), variant (side, bar, narrow), state (hover, focus, pressed, disabled); narrow needs an icon for every item; uses: - */
(function () {
  var made = 0;
  UIX.component('nav-menu', function (props, ctx) {
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var id = props.id || 'c-nav-menu-' + (made += 1), variant = ['bar', 'narrow'].indexOf(props.variant) === -1 ? 'side' : props.variant;
    var forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
    function holds(one) { return one.id === props.current || (one.items || []).some(holds); }
    function inner(one) {
      var label = say(one.label);
      return (one.icon ? ctx.icon(one.icon) : '') + UIX.html`<span class="c-nav-menu-label">${label}</span>` +
        (one.count ? '<span class="c-nav-menu-count"><span aria-hidden="true">' + ctx.n(one.count > 99 ? '99+' : one.count) + '</span>' + UIX.html`<span class="c-nav-menu-hidden">${say(one.named) || ctx.t('c.nav-menu.count', { n: one.count })}</span></span>` : '');
    }
    function list(items, level) {
      return items.map(function (one, at) {
        var off = one.disabled || (props.state === 'disabled' && !at && level === 1), look = 'c-nav-menu-item' + (!at && level === 1 ? forced : '');
        var tip = variant === 'narrow' ? UIX.html` title="${say(one.label)}"` : '';
        if (one.items && one.items.length && variant !== 'bar') {
          var key = id + '-' + one.id, shown = holds(one);
          return UIX.html`<li><button type="button" class="${look}" aria-expanded="${String(shown)}" aria-controls="${key}" data-act="c-nav-menu-toggle"${UIX.raw(tip)}>` + inner(one) + '<span class="c-nav-menu-arrow">' + ctx.icon('chevron-end') + '</span></button>' +
            UIX.html`<ul class="c-nav-menu-list c-nav-menu-inner" id="${key}"${UIX.raw(shown ? '' : ' hidden')}>` + list(one.items, level + 1) + '</ul></li>';
        }
        /* A link that is off has no address, so it says why it does not answer. */
        return '<li><a class="' + look + '"' + (off ? ' role="link" aria-disabled="true"' : ' href="#"' + (one.go ? UIX.html` data-go="${one.go}"` : '')) + (one.id === props.current ? ' aria-current="page"' : '') + tip + '>' + inner(one) + '</a></li>';
      }).join('');
    }
    return UIX.html`<nav class="c-nav-menu c-nav-menu-${variant}" aria-label="${say(props.label) || ctx.t('c.nav-menu.label')}"><ul class="c-nav-menu-list">` + list(props.items || [], 1) + '</ul></nav>';
  });
  UIX.action('c-nav-menu-toggle', function (el) {
    var open = el.getAttribute('aria-expanded') !== 'true';
    el.setAttribute('aria-expanded', String(open));
    document.getElementById(el.getAttribute('aria-controls')).hidden = !open;
  });
})();
