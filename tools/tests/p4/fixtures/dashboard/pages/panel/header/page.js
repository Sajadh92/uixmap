/* The header with a short page under it. The state decides what the desk shows. */
UIX.page('panel/header', function (ctx) {
  var rows = (ctx.data.rows || []).map(function (row) {
    return '<li>' + ctx.c('card', { title: row.name, over: row.code, text: row.back, textLabel: ctx.t('tools.back'), away: row.state !== 'here', badge: ctx.c('badge', { variant: row.state }), level: 2 }) + '</li>';
  }).join('');
  var main = '<main class="p-header" id="main"><h1 class="p-header-title">' + ctx.t('head.title') + '</h1><p class="p-header-note">' + ctx.t('head.note') + '</p><ul class="p-header-list">' + rows + '</ul></main>';
  return ctx.c('desk', { current: 'tools', user: ctx.d('user.name'), late: ctx.data.late, notices: ctx.is('empty') ? {} : ctx.data.notices,
    fresh: ctx.is('many', 'many-open') ? 128 : undefined, state: ctx.is('open', 'many-open', 'empty') ? 'notices' : ctx.is('error', 'loading', 'offline') ? ctx.state : '', children: main });
});
