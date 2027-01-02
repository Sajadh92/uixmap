/* One sheet of paper, folded like the map of the mark and like the head of a board. The cells of a box lie on it: paper, light and roads are
   one drawing behind them, in the pixels of the sheet. It is folded anew for the room it has: where two columns meet there is a fold, and it
   runs through every row; where two rows meet the line goes up and down with the folds; one column folds downwards, as a strip.
   box: .paper, a grid without gaps, its cells are its children. data-depth: how far a fold stands out, in px.
   Colour: each cell may say its own (data-a, data-b), or the box says one run of colours for the whole sheet (data-run="#… #…"). */
window.PAPER = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  let made = 0;
  const node = (name, given, to) => { const n = document.createElementNS(NS, name); for (const k in given) n.setAttribute(k, given[k]); to?.append(n); return n; };
  function lay(box) {
    const cells = [...box.children].filter(c => c.tagName !== 'svg' && c.offsetWidth), all = box.getBoundingClientRect(), W = box.offsetWidth, H = box.offsetHeight;
    if (!W || !cells.length) return;
    const rtl = getComputedStyle(box).direction === 'rtl', zoom = all.width / W || 1, rows = [];
    for (const c of cells) {
      const r = c.getBoundingClientRect(), one = { c, from: (rtl ? all.right - r.right : r.left - all.left) / zoom, to: (rtl ? all.right - r.left : r.right - all.left) / zoom, top: (r.top - all.top) / zoom };
      const row = rows.at(-1);
      if (row && Math.abs(row.top - one.top) < 4) row.cells.push(one); else rows.push({ top: one.top, cells: [one] });
    }
    const key = [W, H, rtl, rows.map(r => [r.top, ...r.cells.map(c => c.to)])].join();
    if (box.paper === key) return;
    box.paper = key;
    const most = rows.reduce((a, b) => b.cells.length > a.cells.length ? b : a), strip = most.cells.length === 1 && rows.length > 1;
    const folds = [0, ...most.cells.map(c => c.to)], R = rows.length, N = folds.length - 1, D = Math.min(+box.dataset.depth || 24, strip ? 14 : W / N / 5), far = n => n % 2;
    if (Math.abs(folds[N] - W) < 2) folds[N] = W;
    const side = x => +(rtl ? W - x : x).toFixed(1), high = r => r < R ? rows[r].top : H;
    // where the corner of row r and fold n lies
    const at = (r, n) => strip ? [side(n ? W - far(r) * D : far(r) * D), +high(r).toFixed(1)]
      : [side(folds[n]), +(r === 0 ? far(n) * D : r === R ? H - far(n) * D : high(r) + (far(n) ? -D : D) * .5).toFixed(1)];
    const deep = (x, y) => {                                   // 0 in front, 1 behind
      const v = strip ? y : x, list = strip ? [...rows.map(r => r.top), H] : folds;
      let n = 1; while (n < list.length - 1 && v > list[n]) n++;
      const part = Math.max(0, Math.min(1, (v - list[n - 1]) / (list[n] - list[n - 1])));
      return far(n - 1) ? 1 - part : part;
    };
    const id = 'paper' + ++made, svg = node('svg', { class: 'paper-art', 'aria-hidden': 'true', viewBox: `0 0 ${W} ${H}`, 'data-folds': folds.slice(1, -1).map(side).join(' ') }), defs = node('defs', {}, svg);
    const blend = (name, line, stops) => { const g = node('linearGradient', { id: id + name, gradientUnits: 'userSpaceOnUse', ...line }, defs); stops.forEach(([offset, colour, opacity = 1]) => node('stop', { offset, 'stop-color': colour, 'stop-opacity': opacity }, g)); return `url(#${id}${name})`; };
    const run = (box.dataset.run || '').split(' ').filter(Boolean), slope = strip ? { x1: 0, y1: 0, x2: 0, y2: H } : { x1: side(0), y1: 0, x2: side(W), y2: Math.min(H, W * .35) };
    const whole = run.length ? blend('w', slope, run.map((c, i) => [i / (run.length - 1), c])) : '';
    const sides = [];
    rows.forEach((row, r) => { for (let n = 1; n <= N; n++) {
      const mid = (folds[n - 1] + folds[n]) / 2, cell = row.cells.find(c => mid > c.from && mid < c.to), points = [at(r, n - 1), at(r, n), at(r + 1, n), at(r + 1, n - 1)];
      sides.push({ r, n, cell, points: points.map(p => p.join()).join(' '), list: points });
    } });
    // the outline of the whole sheet, round at its four corners wherever a fold puts them
    const line = (r, list) => list.map(n => at(r, n)), all4 = strip ? [...rows.map((_, r) => at(r, 1)), at(R, 1), at(R, 0), ...rows.map((_, r) => at(R - 1 - r, 0))] : [...line(0, [...folds.keys()]), ...line(R, [...folds.keys()].reverse())];
    const four = [at(0, 0), at(0, N), at(R, N), at(R, 0)].map(String), turn = parseFloat(getComputedStyle(box).getPropertyValue('--paper-r')) || 36, near = (p, o) => { const l = Math.hypot(o[0] - p[0], o[1] - p[1]) || 1, t = Math.min(turn, l / 2) / l; return [p[0] + (o[0] - p[0]) * t, p[1] + (o[1] - p[1]) * t].map(v => v.toFixed(1)).join(); };
    const round = all4.map((p, i) => { const a = all4.at(i - 1), b = all4[(i + 1) % all4.length], c = i ? 'L' : 'M'; return four.includes(String(p)) ? `${c}${near(p, a)}Q${p} ${near(p, b)}` : c + p; }).join('') + 'Z';
    node('path', { d: round }, node('clipPath', { id: id + 'o' }, defs)); svg.style.clipPath = `url(#${id}o)`;
    const clip = node('clipPath', { id: id + 'k' }, defs), art = node('g', {}, svg);
    for (const s of sides) {
      const own = (s.cell || rows[s.r].cells.at(-1)).c.dataset, [x1, y1] = [side(folds[s.n - 1]), high(s.r)], paint = whole || blend(`c${s.r}-${s.n}`, { x1, y1, x2: side(folds[s.n]), y2: high(s.r + 1) }, [[0, own.a], [1, own.b || own.a]]);
      node('polygon', { points: s.points, fill: paint, stroke: paint, 'stroke-width': 1 }, art);
      node('polygon', { points: s.points }, clip);
    }
    // the roads: heights of a map. They go on over every fold and from row to row, and bend there
    const gap = strip ? 74 : 62, wave = (x, y) => y + 20 * Math.sin(x / 210 + y / 260) + 13 * Math.sin(x / 92 + y / 90) + (strip ? 0 : D * 1.1 * (deep(x, y) - .5));
    let d = '';
    for (let y = -10; y < H + 50; y += gap) for (let x = -8; x <= W + 8; x += 8) d += (x < 0 ? 'M' : 'L') + side(x) + ' ' + wave(x, y).toFixed(1);
    node('path', { class: 'paper-road', d, 'clip-path': `url(#${id}k)` }, art);
    for (const s of sides) {
      const lit = (s.n + s.r) % 2 === 0, line = strip ? { x1: 0, x2: 0, y1: high(s.r), y2: high(s.r + 1) } : { x1: side(folds[s.n - 1]), x2: side(folds[s.n]), y1: 0, y2: 0 };
      node('polygon', { points: s.points, fill: blend(`l${s.r}-${s.n}`, line, lit ? [[0, '#fff', .26], [.05, '#fff', .12], [.5, '#fff', 0]] : [[0, '#03030e', .02], [.45, '#03030e', .06], [1, '#03030e', .24]]) }, art);
      // the shape of its side, so that a cell that is pressed or chosen lights up as paper, fold by fold
      if (s.cell) { const c = s.cell, left = rtl ? W - c.to : c.from; c.c.style.setProperty('--cut', `polygon(${s.list.map(([x, y]) => `${(x - left + 40).toFixed(1)}px ${(y - c.top + 40).toFixed(1)}px`).join()})`); }
    }
    box.querySelector(':scope>.paper-art')?.remove();
    box.prepend(svg);
  }
  const eye = window.ResizeObserver && new ResizeObserver(list => list.forEach(e => lay(e.target.matches('.paper') ? e.target : e.target.parentElement)));
  return { lay, start: (root = document) => root.querySelectorAll('.paper').forEach(box => { box.paper = ''; lay(box); eye?.observe(box); [...box.children].forEach(c => c.tagName !== 'svg' && eye?.observe(c)); }) };
})();
