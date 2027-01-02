/* props: level, name, line, alert; uses: level */
UIX.component('patient-head', function (props, ctx) {
  return '<div class="c-patient-head">' + ctx.c('level', { value: props.level, variant: 'large' }) + UIX.html`<div class="c-patient-head-words"><h2 class="c-patient-head-name">${props.name}</h2><p class="c-patient-head-line">${props.line}</p></div>` +
    (props.alert ? '<p class="c-patient-head-alert">' + ctx.icon('warning') + UIX.html`<span>${props.alert}</span></p>` : '') + '</div>';
});
