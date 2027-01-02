/* props: label, items ([{id, label, note, done}]), act; uses: - */
UIX.component('task-list', function (props, ctx) {
  return UIX.html`<ul class="c-task-list" aria-label="${props.label || ctx.t('tasks.label')}">` + (props.items || []).map(function (one) {
    return '<li class="c-task-list-item"><button type="button" class="c-task-list-press" role="checkbox" aria-checked="' + Boolean(one.done) + '" data-act="' + (props.act || 'c-task-list-tick') + UIX.html`" data-id="${one.id}">` +
      '<span class="c-task-list-box">' + ctx.icon('check') + '</span>' + UIX.html`<span class="c-task-list-label">${one.label}</span><span class="c-task-list-note">${one.note}</span></button></li>`;
  }).join('') + '</ul>';
});
UIX.action('c-task-list-tick', function (el) { el.setAttribute('aria-checked', String(el.getAttribute('aria-checked') !== 'true')); });
