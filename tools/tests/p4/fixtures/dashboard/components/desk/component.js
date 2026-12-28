/* props: current (tools, out, late, repair), late (a count), user, notices ({fresh, earlier}: lists of {text, when}), back (screen and state; a page one level deeper has it), fresh (a count that stands in for the list), children (the page, with its own main), state (drawer, notices, loading, error, offline); uses: alert, app-header, icon-button, badge, menu, nav-menu, sheet, state-box, tabs */
UIX.component('desk', function (props, ctx) {
  var notices = props.notices || {}, fresh = notices.fresh || [], count = props.fresh === undefined ? fresh.length : Number(props.fresh);
  /* Four views of one list. The order follows the day: what is here, what is out, what needs a call, what cannot be lent. */
  var places = [
    { id: 'tools', label: ctx.t('c.desk.tools'), icon: 'here', go: 'tools:default' }, { id: 'out', label: ctx.t('c.desk.out'), icon: 'out', go: 'tools:default' },
    { id: 'late', label: ctx.t('c.desk.late'), icon: 'late', count: props.late, named: ctx.t('c.desk.count-late', { n: props.late || 0 }), go: 'tools:default' },
    { id: 'repair', label: ctx.t('c.desk.repair'), icon: 'repair', go: 'tools:default' }];
  var menu = function (variant, id, label) { return ctx.c('nav-menu', { id: id, label: label, variant: variant, current: props.current || 'tools', items: places }); };
  var list = function (rows) {
    return rows.length ? '<ul class="c-desk-notices">' + rows.map(function (one) {
      return UIX.html`<li class="c-desk-notice"><p><bdi>${one.text}</bdi></p><p class="c-desk-when"><bdi>${one.when}</bdi></p></li>`;
    }).join('') + '</ul>' : ctx.c('state-box', { variant: 'empty', level: 3, icon: 'bell', title: ctx.t('c.desk.quiet'), text: ctx.t('c.desk.quiet.text') });
  };
  var opened = props.state === 'loading' || props.state === 'error', inside = props.state === 'loading' ? ctx.c('state-box', { variant: 'loading', rows: 5 }) :
    props.state === 'error' ? ctx.c('state-box', { variant: 'error', level: 3, title: ctx.t('c.desk.unread'), action: ctx.t('c.desk.again') }) :
      ctx.c('tabs', { id: 'c-desk-tabs', label: ctx.t('c.desk.notices'), tabs: [{ id: 'new', label: ctx.t('c.desk.new'), count: count, panel: list(fresh) }, { id: 'old', label: ctx.t('c.desk.earlier'), panel: list(notices.earlier || []) }] });
  var role = ctx.role === 'admin' ? ctx.t('c.desk.keeper') : ctx.t('c.desk.helper');
  /* One level deeper the phone shows the way back in the place of the menu. */
  var start = (props.back ? '' : '<span class="c-desk-burger">' + ctx.c('icon-button', { icon: 'menu', label: ctx.t('c.desk.menu'), act: 'c-sheet-open', controls: 'c-desk-drawer', popup: 'dialog' }) + '</span>') + '<span class="c-desk-mark">' + ctx.icon('mark') + '</span>';
  var end = '<div class="c-desk-bell">' + ctx.c('icon-button', { icon: 'bell', label: count ? ctx.t('c.desk.notices.count', { n: count }) : ctx.t('c.desk.notices'), act: 'c-sheet-open', controls: 'c-desk-notices', popup: 'dialog' }) +
    (count ? '<span aria-hidden="true">' + ctx.c('badge', { variant: 'count', count: count }) + '</span>' : '') + '</div>' + ctx.c('menu', { id: 'c-desk-account', icon: 'user', label: ctx.t('c.desk.account', { name: props.user || role }), items: [
    { label: ctx.t('c.desk.language'), icon: 'language' }, { label: ctx.t('c.desk.theme'), icon: 'theme' }, { label: ctx.t('c.desk.leave'), icon: 'leave', apart: true, go: 'sign-in:default' }] });
  return '<div class="c-desk"><div class="c-desk-top">' + ctx.c('app-header', { back: props.back, title: ctx.t('c.desk.name'), start: start, end: end }) + '</div>' +
    '<div class="c-desk-rail">' + menu('narrow', 'c-desk-rail') + '</div><div class="c-desk-side">' + menu('side', 'c-desk-side') + '</div>' +
    '<div class="c-desk-main">' + (props.state === 'offline' ? '<div class="c-desk-offline">' + ctx.c('alert', { variant: 'warning', title: ctx.t('c.desk.offline'), text: ctx.t('c.desk.offline.text') }) + '</div>' : '') + (props.children || '') + '</div>' +
    ctx.c('sheet', { id: 'c-desk-drawer', variant: 'start', title: ctx.t('c.desk.menu'), state: props.state === 'drawer' ? 'open' : '', children: menu('side', 'c-desk-drawer-menu', ctx.t('c.desk.menu')) }) +
    ctx.c('sheet', { id: 'c-desk-notices', title: ctx.t('c.desk.notices'), state: opened || props.state === 'notices' ? 'open' : '', children: inside }) + '</div>';
});
