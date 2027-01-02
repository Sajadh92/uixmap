/* props: label, items ([{label, note, state (done, now, next, stop)}]), now (1 and up), variant (side, line); uses: - */
UIX.component('steps', function (props, ctx) {
  var items = props.items || [], now = Number(props.now) || 1, words = { done: ctx.t('steps.done'), stop: ctx.t('steps.stop') };
  return UIX.html`<nav class="c-steps c-steps-${props.variant === 'line' ? 'line' : 'side'}" aria-label="${props.label || ctx.t('steps.label')}">` +
    UIX.html`<p class="c-steps-now">${ctx.t('steps.now', { n: now, total: items.length })} <b>${(items[now - 1] || {}).label}</b></p><ol class="c-steps-list">` + items.map(function (one, at) {
      var state = one.state || (at + 1 < now ? 'done' : at + 1 === now ? 'now' : 'next');
      return '<li class="c-steps-item is-' + state + '"' + (at + 1 === now ? ' aria-current="step"' : '') + '><span class="c-steps-dot" aria-hidden="true">' + (state === 'done' ? ctx.icon('check') : state === 'stop' ? ctx.icon('warning') : at + 1) + '</span>' +
        UIX.html`<span class="c-steps-words">${one.label}<span class="c-steps-hidden">${words[state] || ''}</span>` + (one.note ? UIX.html`<span class="c-steps-note">${one.note}</span>` : '') + '</span></li>';
    }).join('') + '</ol></nav>';
});
