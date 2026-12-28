/* The menu around a page, and around a page one level deeper. */
UIX.page('panel/menu', function (ctx) {
  var deep = ctx.is('deeper'), main = '<main class="p-menu" id="main"><h1 class="p-menu-title">' + (deep ? ctx.t('tool.edit') : ctx.t('tools.title')) + '</h1><p class="p-menu-note">' + (deep ? ctx.d('tool.name') : ctx.t('tools.note')) + '</p></main>';
  return ctx.c('desk', { current: 'tools', user: ctx.d('user.name'), late: ctx.data.late, notices: ctx.data.notices, back: deep ? 'menu:default' : '', state: ctx.is('drawer') ? 'drawer' : '', children: main });
});
