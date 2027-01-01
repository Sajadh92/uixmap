/* props: pulse, pressure ("120/80"), oxygen, temp, variant (row, cards), old (true when the monitor is silent), trends ({pulse, oxygen}: lists of numbers); uses: - */
(function () {
  function line(list, hot) {
    if (!list || list.length < 2) return '';
    var low = Math.min.apply(null, list), high = Math.max.apply(null, list), span = high - low || 1;
    return '<svg class="c-vitals-line' + (hot ? ' is-hot' : '') + '" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><polyline points="' + list.map(function (one, at) {
      return (at * 100 / (list.length - 1)).toFixed(1) + ',' + (25 - (one - low) / span * 22).toFixed(1); }).join(' ') + '"/></svg>';
  }
  UIX.component('vitals', function (props, ctx) {
    var trends = props.trends || {}, upper = parseInt(props.pressure, 10);
    var all = [[ctx.t('vitals.pulse'), props.pulse, props.pulse < 50 || props.pulse > 110, trends.pulse], [ctx.t('vitals.pressure'), props.pressure, upper < 100 || upper > 180, trends.pressure],
      [ctx.t('vitals.oxygen'), props.oxygen + '%', props.oxygen < 94, trends.oxygen], [ctx.t('vitals.temp'), Number(props.temp).toFixed(1), props.temp < 35 || props.temp > 38.5, trends.temp]];
    return '<dl class="c-vitals c-vitals-' + (props.variant === 'cards' ? 'cards' : 'row') + (props.old ? ' is-old' : '') + '">' + all.map(function (one) {
      return '<div class="c-vitals-one' + (one[2] ? ' is-hot' : '') + UIX.html`"><dt class="c-vitals-label">${one[0]}</dt><dd class="c-vitals-value">` + ctx.n(one[1]) +
        (one[2] ? '<span class="c-vitals-out">' + ctx.t('vitals.out') + '</span>' : '') + (props.variant === 'cards' ? line(one[3], one[2]) : '') + '</dd></div>';
    }).join('') + '</dl>';
  });
})();
