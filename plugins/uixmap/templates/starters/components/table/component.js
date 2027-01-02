/* props: caption, columns ([{key, label, kind: what the column holds, which gives its side (text: words, at the start; number: a count, a size, a percent, in the middle; amount: money and long numbers that are compared, the units under each other; code: a code, a date or a time that never breaks, in the middle; mark: a status or an icon, in the middle), side (start, center, end: only when the kind gives the wrong one), sort (none, ascending, descending), main}]), rows (each may hold id, selected, actions as safe HTML), select, variant (stack, scroll: the actions stay in sight), state (hover, focus, pressed, selected, loading, disabled), children (shown instead of rows); uses: checkbox */
(function () {
  function cells(row) { return Array.prototype.slice.call(row.children); }
  /* Reads a number as people write it: Arabic digits, grouping marks, any minus, a currency or a percent sign. No number gives null. */
  function amount(text) {
    var plain = text.replace(/[\u0660-\u0669\u06f0-\u06f9]/g, function (digit) { return String(digit.charCodeAt(0) & 15); })
      .replace(/\u2212/g, '-').replace(/\u066b/g, '.').replace(/[,\u066c\u060c'\u2019_\s\u200e\u200f\u061c\u2066-\u2069]/g, '');
    var found = /\d*\.?\d+(?:e[-+]?\d+)?/i.exec(plain);
    return found ? Number(found[0]) * (plain.slice(0, found.index).indexOf('-') === -1 ? 1 : -1) : null;
  }
  /* way: 1 up, -1 down. A cell without a number stays last both ways. */
  function compare(a, b, lang, way) {
    if (!a.classList.contains('c-table-number')) return a.dataset.value.localeCompare(b.dataset.value, lang, { numeric: true }) * way;
    var one = amount(a.dataset.value), two = amount(b.dataset.value);
    return one === null || two === null ? (one === null) - (two === null) : (one - two) * way;
  }
  /* The side of a column and of its name, from what it holds. Amounts line up on the units, so they keep the same side in both directions. */
  var SIDES = { center: ' c-table-mid', end: ' c-table-end', number: ' c-table-mid', code: ' c-table-mid', mark: ' c-table-mid', amount: ' c-table-units' };
  function side(column) { return SIDES[column.side || column.kind] || ''; } function figure(column) { return column.kind === 'number' || column.kind === 'amount'; }
  UIX.component('table', function (props, ctx) {
    var say = function (value) { return /^@[\w-]+(\.[\w-]+)+$/.test(value) ? ctx.t(value.slice(1)) : value; };
    var columns = props.columns || [], rows = props.rows || [], busy = props.state === 'loading', pick = props.select === true && !busy;
    if (props.state === 'selected') rows = rows.map(function (row, at) { return at ? row : Object.assign({}, row, { selected: true }); });
    var forced = function (names) { return names.indexOf(props.state) === -1 ? '' : ' is-' + props.state; };
    var chosen = rows.filter(function (row) { return row.selected; }).length, acts = rows.some(function (row) { return row.actions; }), main = Math.max(0, columns.findIndex(function (column) { return column.main; }));
    var head = columns.map(function (column) {
      var text = UIX.html`${say(column.label)}`;
      return '<th role="columnheader" scope="col" class="c-table-head' + (figure(column) ? ' c-table-number' : '') + side(column) + (column.sort ? ' c-table-sorts' : '') + '"' +
        (column.sort ? ' aria-sort="' + (column.sort === true ? 'none' : UIX.html`${column.sort}`) + '"' : '') + '>' + (column.sort ?
          '<button type="button" class="c-table-sort' + forced(['focus', 'pressed']) + '" data-act="c-table-sort"' + (busy || props.state === 'disabled' ? ' disabled' : '') + '><span>' + text +
          '</span><span class="c-table-none">' + ctx.icon('sort') + '</span><span class="c-table-way">' + ctx.icon('arrow-up') + '</span></button>' : text) + '</th>';
    }).join('');
    var body = busy ? [0, 1, 2].map(function () {
      return '<tr role="row" class="c-table-row" aria-hidden="true">' + columns.map(function () { return '<td role="cell" class="c-table-cell"><span class="c-table-bar"></span></td>'; }).join('') + '</tr>';
    }).join('') : props.children ? '<tr role="row"><td role="cell" class="c-table-slot" colspan="' + (columns.length + 2) + '">' + props.children + '</td></tr>' : rows.map(function (row, at) {
      var name = columns.length ? row[columns[main].key] : '';
      return '<tr role="row" class="c-table-row' + (at ? '' : forced(['hover'])) + (row.selected ? ' is-selected' : '') + '">' + (pick ? '<td role="cell" class="c-table-pick">' + ctx.c('checkbox', {
        label: ctx.t('c.table.pick', { name: name }), labelHidden: true, checked: Boolean(row.selected) }) + '</td>' : '') + columns.map(function (column, place) {
        var value = row[column.key], number = figure(column), tag = place === main ? 'th' : 'td';
        return '<' + tag + (place === main ? ' role="rowheader" scope="row"' : ' role="cell"') + ' class="c-table-cell' + side(column) + (number ? ' c-table-number' : column.kind === 'code' ? ' c-table-code' : '') + '"' + UIX.html` data-label="${say(column.label)}" data-value="${value}">` +
          (number ? ctx.n(value) : UIX.html`<bdi>${value}</bdi>`) + '</' + tag + '>';
      }).join('') + (acts ? '<td role="cell" class="c-table-actions">' + (row.actions || '') + '</td>' : '') + '</tr>';
    }).join('');
    var scroll = props.variant === 'scroll';
    return '<div class="c-table' + (scroll ? ' c-table-scroll' : ' c-table-stack') + '"' + (scroll ? UIX.html` data-scroll-x="ok" role="region" tabindex="0" aria-label="${say(props.caption)}"` : '') + '>' +
      '<table role="table" class="c-table-grid"' + (busy ? ' aria-busy="true"' : '') + '>' + UIX.html`<caption class="c-table-hidden">${say(props.caption)}</caption>` +
      '<thead role="rowgroup"><tr role="row" class="c-table-top">' + (pick ? '<td role="cell" class="c-table-pick">' + ctx.c('checkbox', {
        label: ctx.t('c.table.all'), labelHidden: true, checked: chosen > 0 && chosen === rows.length, mixed: chosen > 0 && chosen < rows.length }) + '</td>' : '') + head +
      (acts ? '<th role="columnheader" scope="col" class="c-table-head"><span class="c-table-hidden">' + ctx.t('c.table.actions') + '</span></th>' : '') + '</tr></thead><tbody role="rowgroup">' + body + '</tbody></table>' +
      UIX.html`<p class="c-table-hidden" role="status" data-picked="${ctx.t('c.table.picked')}" data-sorted="${ctx.t('c.table.sorted')}">${busy ? ctx.t('c.table.loading') : ''}</p></div>`;
  });
  /* Sorts the rows on the page. A long list is sorted by the server: keep aria-sort, the focus and the spoken line. */
  UIX.action('c-table-sort', function (el, ctx) {
    var head = el.closest('th'), table = el.closest('table'), at = cells(head.parentElement).indexOf(head), down = head.getAttribute('aria-sort') === 'ascending';
    table.querySelectorAll('[aria-sort]').forEach(function (one) { one.setAttribute('aria-sort', one !== head ? 'none' : down ? 'descending' : 'ascending'); });
    var sorted = Array.prototype.slice.call(table.tBodies[0].rows).sort(function (a, b) { return compare(cells(a)[at], cells(b)[at], ctx.lang, down ? -1 : 1); });
    sorted.forEach(function (row) { table.tBodies[0].append(row); });
    var line = table.parentElement.querySelector('[data-sorted]'); line.textContent = line.dataset.sorted.replace('{name}', el.textContent.trim());
  });
  document.addEventListener('change', function (event) {
    var cell = event.target.closest('.c-table-pick'), table = cell && cell.closest('table');
    if (!table) return; var all = table.tHead.querySelector('input'), boxes = Array.prototype.slice.call(table.tBodies[0].querySelectorAll('.c-table-pick input'));
    if (event.target === all) boxes.forEach(function (box) { box.checked = all.checked; });
    var count = boxes.filter(function (box) { box.closest('tr').classList.toggle('is-selected', box.checked); return box.checked; }).length, line = table.parentElement.querySelector('[data-picked]');
    all.checked = count > 0 && count === boxes.length;
    all.indeterminate = count > 0 && count < boxes.length;
    line.textContent = line.dataset.picked.replace('{n}', count);
  });
})();
