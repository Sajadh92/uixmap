/* props: title, heading (true when the title is the h1 of the page), start, middle, end (safe HTML), back (screen and state; shows the back button), main (id of the main part), variant (still, sticky), state (hover, focus, pressed, stuck, disabled); uses: - */
UIX.component('app-header', function (props, ctx) {
  var tag = props.heading === true || props.heading === 'true' ? 'h1' : 'p', forced = ['hover', 'focus', 'pressed'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
  return '<header class="c-app-header c-app-header-' + (props.variant === 'sticky' ? 'sticky' : 'still') + (props.state === 'stuck' ? ' is-stuck' : '') + '">' +
    UIX.html`<a class="c-app-header-skip" href="#${props.main || 'main'}" data-act="c-app-header-skip">${ctx.t('c.app-header.skip')}</a>` +
    '<div class="c-app-header-start">' + (props.back ? UIX.html`<button type="button" class="c-app-header-back${forced}" data-go="${props.back}" aria-label="${ctx.t('c.app-header.back')}"` + (props.state === 'disabled' ? ' disabled' : '') +
      '><span class="c-app-header-arrow">' + ctx.icon('arrow-back') + '</span></button>' : '') + (props.start || '') + '</div>' +
    '<' + tag + ' class="c-app-header-title">' + UIX.html`<bdi>${props.title}</bdi>` + '</' + tag + '>' +
    (props.middle ? '<div class="c-app-header-middle">' + props.middle + '</div>' : '') + (props.end ? '<div class="c-app-header-end">' + props.end + '</div>' : '') + '</header>';
});
UIX.action('c-app-header-skip', function (el) {
  var main = document.getElementById(el.getAttribute('href').slice(1)) || document.querySelector('main');
  if (!main) return;
  main.tabIndex = -1;
  main.focus();
});
document.addEventListener('scroll', function () {
  document.querySelectorAll('.c-app-header-sticky').forEach(function (one) { one.classList.toggle('is-stuck', document.scrollingElement.scrollTop > 0); });
}, { passive: true });
