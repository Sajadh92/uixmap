/* Every message of the panel, in the place where it appears. One screen for each kind of moment. */
UIX.page('panel/say', function (ctx) {
  /* The tool under the message always agrees with it: back on the shelf after the return, still out when saving failed. */
  var here = ctx.screen === 'after' ? ctx.is('default', 'several') : ctx.screen === 'ask' && !ctx.is('error');
  var tool = ctx.c('card', { title: ctx.t('say.card'), over: 'T-014', text: ctx.t('say.charger.text'), away: !here, badge: ctx.c('badge', { variant: here ? 'here' : 'out' }), level: 2, actions: here ? '' : ctx.c('button', { label: ctx.t('say.take'), variant: 'quiet', go: 'after:default' }) });
  var head = function (text) { return '<h1 class="p-say-title">' + text + '</h1>'; };
  var out = '', over = '';
  if (ctx.screen === 'after') {
    out = head(ctx.t('say.undo.title')) + (ctx.is('several') ? ctx.c('alert', { variant: 'warning', title: ctx.t('say.charger'), text: ctx.t('say.charger.text'), close: true }) + ctx.c('alert', { variant: 'info', text: ctx.t('say.tomorrow'), close: true }) : '') + tool;
    over = ctx.is('loading') ? ctx.c('toast', { id: 'say-toast', state: 'open', variant: 'loading', text: ctx.t('say.saving') }) :
      ctx.is('error') ? ctx.c('toast', { id: 'say-toast', state: 'open', variant: 'danger', text: ctx.t('say.failed'), action: ctx.t('say.again'), go: 'after:loading' }) :
        ctx.c('toast', { id: 'say-toast', state: 'open', variant: 'success', text: ctx.t('say.returned'), action: ctx.t('say.undo'), act: 'c-toast-close' });
  } else if (ctx.screen === 'ask') {
    out = head(ctx.t('say.ask.title')) + tool;
    over = ctx.is('default') ? ctx.c('dialog', { id: 'say-ask', state: 'open', title: ctx.t('say.lend'), text: ctx.t('say.lend.text'), confirm: ctx.t('say.lend.yes'), go: 'after:default' }) :
      ctx.c('dialog', { id: 'say-ask', state: ctx.is('loading') ? 'loading' : 'open', variant: 'danger', title: ctx.t('say.delete'), text: ctx.t('say.delete.text'), confirm: ctx.t('say.delete.yes'), go: 'ask:loading',
        children: ctx.is('error') ? ctx.c('alert', { variant: 'danger', title: ctx.t('say.delete.failed'), text: ctx.t('say.delete.failed.text') }) : '' });
  } else if (ctx.screen === 'page') {
    out = head(ctx.t('say.page.title')) + (ctx.is('loading', 'slow') ? (ctx.is('slow') ? ctx.c('alert', { variant: 'info', title: ctx.t('say.slow'), text: ctx.t('say.slow.text') }) : '') + ctx.c('state-box', { variant: 'loading', rows: 6 }) :
      ctx.is('empty') ? ctx.c('state-box', { variant: 'first', title: ctx.t('say.first'), text: ctx.t('say.first.text'), action: ctx.t('tools.add') }) :
        ctx.is('none') ? ctx.c('state-box', { variant: 'none', text: ctx.t('say.none.text') }) :
          ctx.is('error') ? ctx.c('state-box', { variant: 'error', action: ctx.t('say.again'), go: 'page:loading' }) : ctx.c('state-box', { variant: ctx.state }));
  } else if (ctx.screen === 'beside') {
    out = head(ctx.t('say.beside.title')) + ctx.c('alert', { variant: 'warning', title: ctx.t('say.late'), text: ctx.t('say.late.text') }) +
      ctx.c('field', { id: 'say-code', label: ctx.t('say.code'), hint: ctx.t('say.code.hint'), value: 'T-014', error: ctx.is('error') ? ctx.t('say.code.bad') : '' });
  } else out = head(ctx.t('say.sheet.title')) + tool;
  var state = ctx.screen === 'sheet' ? (ctx.is('default', 'empty') ? 'notices' : ctx.state) : ctx.screen === 'page' && ctx.is('offline') ? 'offline' : '';
  return ctx.c('desk', { current: 'tools', user: ctx.d('user.name'), late: ctx.data.late, notices: ctx.screen === 'sheet' && ctx.is('empty') ? {} : ctx.data.notices, state: state, children: '<main class="p-say" id="main">' + out + '</main>' }) + over;
});
