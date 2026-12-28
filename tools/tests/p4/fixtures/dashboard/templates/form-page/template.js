/* props: title, note, mode (create, update), sections ([{title, note, fields: [{as (field, select, checkbox, switch), error, ...props of that component}]}]), save, cancel, saveAct, cancelGo, editors (roles that may change it), draft (a sentence), words ({error, saved, failed, denied: {title, text}}); remove ({label, title, text}: the way to delete a record), current, user, late, notices (see desk); states: default, loading, error (fields are wrong), saving, saved, failed, conflict (someone else saved first), leave (asks before typed answers are lost), readonly, denied; uses: alert, button, checkbox, desk, dialog, field, select, state-box, switch */
UIX.template('form-page', function (page, ctx) {
  var props = page.props, words = props.words || {}, sections = props.sections || [], wrong = [];
  var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? UIX.raw('{{t:' + value.slice(1) + '}}') : value; };
  /* A value or the options of a field may point at the sample data ("$path") or at a text ("@key"). */
  var read = function (value) { return typeof value === 'string' && value.charAt(0) === '$' ? ctx.d(value.slice(1)) : say(value); };
  var locked = ctx.is('readonly') || (props.editors && props.editors.indexOf(ctx.role) === -1), busy = ctx.is('saving');
  var word = function (name, title, text) { var one = words[name] || {}; return { title: say(one.title) || title, text: say(one.text) || text }; };
  var top = UIX.html`<header class="t-form-page-top"><h1 class="t-form-page-title">${say(props.title)}</h1>` + (props.note && !locked ? UIX.html`<p class="t-form-page-note">${say(props.note)}</p>` : '') + '</header>';
  if (ctx.is('denied') || ctx.is('loading')) {
    return ctx.c('desk', { current: props.current, user: props.user, late: props.late, notices: props.notices, back: props.cancelGo, children: '<main class="t-form-page" id="main">' + top + ctx.c('state-box', ctx.is('denied') ? Object.assign({ variant: 'denied' }, word('denied')) : { variant: 'loading', rows: 6 }) + '</main>' });
  }
  var body = sections.map(function (section, at) {
    var fields = (section.fields || []).map(function (one, place) {
      var id = one.id || 't-form-page-' + (one.name || at + '-' + place), bad = ctx.is('error') && one.error;
      if (bad) wrong.push({ id: id, text: say(one.error) });
      /* A person who may only read sees the answers as text. A switch and a box have no read-only form, so they are off. */
      var as = ['select', 'checkbox', 'switch'].indexOf(one.as) === -1 ? 'field' : one.as, given = Object.assign({}, one, { id: id, error: bad ? one.error : '', value: read(one.value), options: read(one.options) });
      if (locked) { given.readonly = true; given.hint = ''; if (as === 'checkbox' || as === 'switch') given.disabled = true; }
      return '<div class="t-form-page-field">' + (as === 'select' ? ctx.c('select', given) : as === 'checkbox' ? ctx.c('checkbox', given) : as === 'switch' ? ctx.c('switch', given) : ctx.c('field', given)) + '</div>';
    }).join('');
    return '<section class="t-form-page-part"' + (section.title ? ' aria-labelledby="t-form-page-part-' + at + '"' : '') + '>' + '<div class="t-form-page-about">' + (section.title ? UIX.html`<h2 class="t-form-page-head" id="t-form-page-part-${String(at)}">${say(section.title)}</h2>` : '') +
      (section.note ? UIX.html`<p class="t-form-page-note">${say(section.note)}</p>` : '') + '</div><div class="t-form-page-fields">' + fields + '</div></section>';
  }).join('');
  var said = '';
  if (wrong.length) {
    said = ctx.c('alert', Object.assign({ id: 't-form-page-wrong', variant: 'danger', focusable: true }, word('error', ctx.t('t.form-page.error')), { children: '<ul class="t-form-page-wrong">' + wrong.map(function (one) {
      return UIX.html`<li><a href="#${one.id}" data-act="t-form-page-find">${one.text}</a></li>`;
    }).join('') + '</ul>' }));
  } else if (ctx.is('saved')) said = ctx.c('alert', Object.assign({ variant: 'success' }, word('saved', ctx.t('t.form-page.saved'))));
  else if (ctx.is('failed')) said = ctx.c('alert', Object.assign({ variant: 'danger' }, word('failed', ctx.t('t.form-page.failed'), ctx.t('t.form-page.failed.text'))));
  else if (ctx.is('conflict')) {
    said = ctx.c('alert', { variant: 'warning', title: ctx.t('t.form-page.conflict'), text: ctx.t('t.form-page.conflict.text'), actions:
      ctx.c('button', { label: ctx.t('t.form-page.theirs'), go: ctx.screen + ':default' }) + ctx.c('button', { label: ctx.t('t.form-page.mine'), variant: 'quiet', go: ctx.screen + ':saved' }) });
  } else if (locked) said = ctx.c('alert', { variant: 'info', text: ctx.t('t.form-page.readonly') });
  var end = locked ? '' : '<footer class="t-form-page-end">' + (props.draft ? UIX.html`<p class="t-form-page-note">${say(props.draft)}</p>` : '') +
    ctx.c('button', { label: say(props.save) || (props.mode === 'update' ? ctx.t('t.form-page.save') : ctx.t('t.form-page.create')), type: 'submit', act: props.saveAct, loading: busy }) +
    ctx.c('button', { label: say(props.cancel) || ctx.t('t.form-page.cancel'), variant: 'quiet', go: props.cancelGo, disabled: busy }) +
    (props.remove ? '<span class="t-form-page-apart">' + ctx.c('button', { label: say(props.remove.label), variant: 'danger', act: 'c-dialog-open', controls: 't-form-page-remove', popup: 'dialog', disabled: busy }) + '</span>' : '') + '</footer>';
  var over = (ctx.is('leave') ? ctx.c('dialog', { id: 't-form-page-leave', state: 'open', title: ctx.t('t.form-page.leave'), text: ctx.t('t.form-page.leave.text'), confirm: ctx.t('t.form-page.leave.stay'), go: ctx.screen + ':default', cancel: ctx.t('t.form-page.leave.go'), back: props.cancelGo }) : '') +
    (props.remove && !locked ? ctx.c('dialog', { id: 't-form-page-remove', variant: 'danger', title: say(props.remove.title), text: say(props.remove.text), confirm: say(props.remove.label), go: props.cancelGo }) : '');
  return ctx.c('desk', { current: props.current, user: props.user, late: props.late, notices: props.notices, back: props.cancelGo, children: '<main class="t-form-page" id="main">' + top + said + '<form class="t-form-page-form" novalidate' + (busy ? ' aria-busy="true"' : '') + '>' + body + end + '</form></main>' + over });
});
/* A line of the error list moves the focus into the field it names. */
UIX.action('t-form-page-find', function (el) {
  var field = document.getElementById(el.getAttribute('href').slice(1));
  if (field) { field.scrollIntoView({ block: 'center' }); field.focus({ preventScroll: true }); }
});
