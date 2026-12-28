/* props: title, level (2 to 6), over (small line above), text, value, overLabel, textLabel, valueLabel (say what the fact is), media, badge, actions (these three are safe HTML), note (says why it is off), variant (still, link), go, act, state (hover, focus, pressed, selected, loading, disabled); uses: - */
UIX.component('card', function (props, ctx) {
  if (props.state === 'loading') {
    return '<div class="c-card is-loading" role="status"><span class="c-card-hidden">' + ctx.t('c.card.loading') + '</span>' +
      '<span class="c-card-bar"></span><span class="c-card-bar"></span><span class="c-card-bar"></span></div>';
  }
  var level = Math.min(6, Math.max(2, Number(props.level) || 3)), off = props.state === 'disabled';
  var forced = ['hover', 'focus', 'pressed', 'selected', 'disabled'].indexOf(props.state) === -1 ? '' : ' is-' + props.state;
  var title = UIX.html`<bdi>${props.title}</bdi>`;
  var word = function (label) { return label ? UIX.html`<span class="c-card-word">${label}:</span> ` : ''; };
  /* One press target: the title. It is stretched over the card, and the actions stay above it. */
  if (props.variant === 'link') {
    title = '<button type="button" class="c-card-press"' + (off ? ' disabled' : '') + (props.go ? UIX.html` data-go="${props.go}"` : '') + (props.act ? UIX.html` data-act="${props.act}"` : '') + '>' + title + '</button>';
  }
  return '<article class="c-card c-card-' + (props.variant === 'link' ? 'link' : 'still') + forced + '">' +
    (props.media ? '<div class="c-card-media">' + props.media + '</div>' : '') +
    (props.over ? '<p class="c-card-over">' + word(props.overLabel) + UIX.html`<bdi>${props.over}</bdi></p>` : '') +
    '<h' + level + ' class="c-card-title">' + title + '</h' + level + '>' +
    (props.state === 'selected' ? '<p class="c-card-chosen">' + ctx.icon('check') + ctx.t('c.card.selected') + '</p>' : '') +
    (props.badge ? '<div class="c-card-badge">' + props.badge + '</div>' : '') +
    (props.text ? '<p class="c-card-text">' + word(props.textLabel) + UIX.html`<bdi>${props.text}</bdi></p>` : '') +
    (props.value === undefined || props.value === '' ? '' : '<p class="c-card-value">' + word(props.valueLabel) + ctx.n(props.value) + '</p>') +
    (off ? UIX.html`<p class="c-card-note">${props.note || ctx.t('c.card.off')}</p>` : '') +
    (props.actions ? '<div class="c-card-actions">' + props.actions + '</div>' : '') + '</article>';
});
