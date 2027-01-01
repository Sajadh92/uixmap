/* props: value, low, high, top, label; uses: - */
UIX.component('dose-range', function (props, ctx) {
  var top = Number(props.top) || 6, at = function (value) { return Math.min(100, value * 100 / top); }, over = props.value > props.high;
  return UIX.html`<figure class="c-dose-range${over ? ' is-over' : ''}" style="--_low:${at(props.low)}%;--_high:${at(props.high)}%;--_at:${at(props.value)}%"><figcaption class="c-dose-range-name">${props.label || ''} <b>` + ctx.n(props.value) + '</b></figcaption><div class="c-dose-range-line" aria-hidden="true"><span class="c-dose-range-mark"></span></div>' +
    UIX.html`<p class="c-dose-range-words">${over ? ctx.t('dose.over', { high: props.high }) : ctx.t('dose.fits', { low: props.low, high: props.high })}</p></figure>`;
});
