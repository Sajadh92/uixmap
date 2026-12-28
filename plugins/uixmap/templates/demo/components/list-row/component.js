/* props: name, note, price, action (true shows Edit), variant (row, head), state (hover) */
UIX.component('list-row', function (props, ctx) {
  var action = props.action === true || props.action === 'true';
  var classes = 'c-list-row' + (action ? '' : ' is-read') + (props.state === 'hover' ? ' is-hover' : '');
  if (props.variant === 'head') {
    return '<div class="' + classes + ' c-list-row-head" aria-hidden="true">' +
      '<span class="c-list-row-name">' + ctx.t('list.col.name') + '</span>' +
      '<span class="c-list-row-note">' + ctx.t('list.col.note') + '</span>' +
      '<span class="c-list-row-price">' + ctx.t('list.col.price') + '</span></div>';
  }
  var name = props.name || ctx.d('items.0.name', '');
  var price = props.price === undefined ? ctx.d('items.0.price', 0) : props.price;
  var note = props.note || ctx.d('items.0.note', '');
  var edit = action ? '<span class="c-list-row-action">' + ctx.c('button', {
    label: ctx.t('list.edit'), named: ctx.t('list.edit.named', {name: name}), variant: 'quiet', act: 'next-step'
  }) + '</span>' : '';
  return UIX.html`<div class="${classes}" role="listitem"><span class="c-list-row-name"><bdi>${name}</bdi></span><span class="c-list-row-note"><bdi>${note}</bdi></span><span class="c-list-row-price">${UIX.raw(ctx.n(price))}</span>${UIX.raw(edit)}</div>`;
});
