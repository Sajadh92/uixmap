// each <div data-cha="kind" data-v="numbers" data-l="names"> is drawn as svg at its real width, and drawn again when the width changes
const {$$, on, num} = LIB;
const nums = s => s.split(',').map(Number), row = (x, y, w, h, c, r = 5) => `<rect class="${c}" x="${x}" y="${y}" width="${Math.max(0, w)}" height="${Math.max(0, h)}" rx="${r}"/>`;
const say = (x, y, t, c = '', a = 'middle') => `<text x="${x}" y="${y}" class="${c}" text-anchor="${a}">${t}</text>`;
const cap = (x, y, w, h, c) => h < 1 ? '' : `<path class="${c}" d="M${x} ${y + h}v${-Math.max(0, h - 6)}q0-6 6-6h${w - 12}q6 0 6 6v${Math.max(0, h - 6)}z"/>`;
const nice = m => { const p = 10 ** Math.floor(Math.log10(m)); return [1, 1.5, 2, 3, 4, 5, 8, 10].map(k => k * p).find(k => k >= m); };
const arc = (cx, cy, r, a, b) => { const p = t => `${cx + r * Math.sin(t * 2 * Math.PI)} ${cy - r * Math.cos(t * 2 * Math.PI)}`; return `M${p(a)}A${r} ${r} 0 ${b - a > .5 ? 1 : 0} 1 ${p(b)}`; };
const kinds = {
  bars(d, W, H, X) {
    const v = nums(d.v), l = d.l.split(','), low = 'low' in d, best = low ? Math.min(...v) : Math.max(...v), top = Math.max(...v), n = v.length, s = W / n, w = Math.min(56, s * .68), y = k => H - 26 - (H - 56) * k / top;
    return v.map((k, i) => { const x = X(s * (i + .5)); return cap(x - w / 2, y(k), w, H - 26 - y(k), k === best ? 'c-1' : 'c-1b') + say(x, y(k) - 8, low ? k.toFixed(1) : k, 't-num' + (k === best ? ' t-big' : '')) + say(x, H - 6, l[i]); }).join('') + `<path class="c-base" d="M0 ${H - 26}H${W}"/>`;
  },
  rows(d, W, H, X, rtl) {
    const v = nums(d.v), l = d.l.split(','), top = Math.max(...v), full = W - 44;
    return [v.map((k, i) => { const w = full * k / top, y = i * 46; return say(X(0), y + 14, l[i], 't-name', rtl ? 'end' : 'start') + row(rtl ? W - w : 0, y + 22, w, 14, i ? 'c-1b' : 'c-1') + say(X(w + 8), y + 34, k, 't-num', rtl ? 'end' : 'start'); }).join(''), v.length * 46 - 6];
  },
  lines(d, W, H, X, rtl) {
    const a = nums(d.v), b = nums(d.w), l = d.l.split(','), names = d.n.split(','), top = nice(Math.max(...a, ...b)), L = 34, R = 74, n = a.length, x = i => X(L + (W - L - R) * i / (n - 1)), y = k => H - 26 - (H - 40) * k / top, line = s => s.map((k, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(k)).join('');
    const end = (s, name, c) => `<circle class="c-dot ${c}" cx="${x(n - 1)}" cy="${y(s[n - 1])}" r="5"/>` + say(X(W - R + 12), y(s[n - 1]) + 1, num(s[n - 1]), 't-num', rtl ? 'end' : 'start') + say(X(W - R + 12), y(s[n - 1]) + 16, name, '', rtl ? 'end' : 'start');
    return [0, .5, 1].map(k => `<path class="c-grid" d="M${X(L)} ${y(top * k)}L${X(W - R)} ${y(top * k)}"/>` + say(X(L - 8), y(top * k) + 4, num(top * k), '', rtl ? 'start' : 'end')).join('') + l.map((t, i) => say(x(i * 2), H - 6, t)).join('') + `<path class="c-line c-line2" d="${line(b)}"/><path class="c-line" d="${line(a)}"/>` + end(b, names[1], 'c-dot2') + end(a, names[0], '');
  },
  area(d, W, H, X, rtl) {
    const v = nums(d.v), l = d.l.split(','), hi = Math.max(...v), top = nice(hi), n = v.length, L = 34, x = i => X(L + (W - L - 38) * i / (n - 1)), y = k => H - 26 - (H - 48) * k / top, line = v.map((k, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(k)).join(''), at = v.indexOf(hi);
    return [0, .5, 1].map(k => `<path class="c-grid" d="M${X(L)} ${y(top * k)}L${X(W)} ${y(top * k)}"/>` + say(X(L - 8), y(top * k) + 4, num(top * k), '', rtl ? 'start' : 'end')).join('') + `<path class="c-area" d="${line}L${x(n - 1)} ${y(0)}L${x(0)} ${y(0)}z"/><path class="c-line" d="${line}"/>` + l.map((t, i) => say(x([0, 6, 12, 18, 23][i]), H - 6, t)).join('')
      + [at, n - 1].map(i => `<circle class="c-dot" cx="${x(i)}" cy="${y(v[i])}" r="5"/>` + (i === at ? say(x(i), y(v[i]) - 12, v[i], 't-num') : say(X(W - 28), y(v[i]) + 5, v[i], 't-num', rtl ? 'end' : 'start'))).join('');
  },
  ring(d, W, H, X, rtl) { let a = 0; const r = W / 2 - 14; return [nums(d.v).map((k, i) => { const s = `<path class="c-ring s-${i + 1}" d="${arc(W / 2, W / 2, r, a + .006, a + k / 100 - .006)}"/>`; a += k / 100; return s; }).join(''), W, rtl]; },
  gauge(d, W, H, X, rtl) { const r = W / 2 - 14, p = -.25 + d.v / 200, a = (f, t, c) => `<path class="c-ring ${c}" d="${arc(W / 2, W / 2, r, f, t)}"/>`; return [a(-.25, .25, 's-back') + a(-.25, p, 's-1'), W / 2 + 6, rtl]; },
  spark(d, W, H, X) { const v = nums(d.v), lo = Math.min(...v), hi = Math.max(...v), x = i => X(4 + (W - 12) * i / (v.length - 1)), y = k => H - 8 - (H - 18) * (k - lo) / (hi - lo), line = v.map((k, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(k)).join(''), e = v.length - 1; return `<path class="c-line" d="${line}"/><circle class="c-dot" cx="${x(e)}" cy="${y(v[e])}" r="5"/>`; },
  cal(d, W, H, X, rtl) {
    const m = d.l.split(','), days = d.d.split(','), L = 52, n = 16, s = Math.min(36, (W - L) / n); let o = '';
    for (let w = 0; w < n; w++) for (let k = 0; k < 7; k++) { const z = Math.abs(Math.sin(w * 12.9 + k * 78.2) * 43758) % 1, q = k === 5 ? 0 : k === 0 ? 3 : z < .4 ? 0 : z < .7 ? 1 : z < .9 ? 2 : 3, e = s * [.34, .54, .72, .9][q]; o += row(X(L + s * (w + .5)) - e / 2, 22 + s * (k + .5) - e / 2, e, e, 'k-' + q, 3); }
    return [o + m.map((t, i) => say(X(L + s * (i * 4)), 12, t, '', rtl ? 'end' : 'start')).join('') + days.map((t, i) => say(X(0), 22 + s * (i * 2 + .5) + 4, t, '', rtl ? 'end' : 'start')).join(''), 22 + s * 7];
  },
  stack(d, W, H, X) {
    const p = d.v.split('/').map(nums), l = d.l.split(','), n = l.length, all = l.map((_, i) => p.reduce((t, s) => t + s[i], 0)), top = Math.max(...all), s = W / n, w = Math.min(60, s * .7), u = (H - 56) / top;
    return l.map((t, i) => { const x = X(s * (i + .5)); let y = H - 26; return p.map((q, j) => { const h = q[i] * u; y -= h; return row(x - w / 2, y + 1, w, h - 2, 'c-' + (j + 1), 3); }).join('') + say(x, y - 8, all[i], 't-num') + say(x, H - 6, t); }).join('') + `<path class="c-base" d="M0 ${H - 26}H${W}"/>`;
  },
  funnel(d, W, H, X, rtl) {
    const v = nums(d.v), l = d.l.split(','), h = 34, g = 28, w = k => Math.max(6, (W - 52) * k / v[0]), at = (k, y) => [X(0), X(w(k))].map(x => x + ' ' + y);
    return [v.map((k, i) => { const y = i * (h + g), next = v[i + 1], a = at(k, y + 20), b = at(k, y + 20 + h), c = next && at(next, y + g + h + 20); return say(X(0), y + 14, l[i], 't-name', rtl ? 'end' : 'start') + (c ? `<path class="c-back" d="M${b[0]}L${b[1]}L${c[1]}L${c[0]}z"/>` : '') + `<path class="${i === 3 ? 'c-2' : 'c-1'}" d="M${a[0]}L${a[1]}L${b[1]}L${b[0]}z"/>` + say(X(w(k) + 8), y + 20 + h / 2 + 5, num(k), 't-num', rtl ? 'end' : 'start'); }).join(''), v.length * (h + g)];
  },
  goal(d, W, H, X, rtl) { const w = W * d.v / 100, t = X(W * d.t / 100); return [row(0, 26, W, 20, 'c-back', 10) + row(rtl ? W - w : 0, 26, w, 20, 'c-1', 10) + `<path class="c-tick" d="M${t} 20V52"/>` + say(t, 12, d.l, 't-name'), 54]; },
  change(d, W, H, X, rtl) {
    const v = d.v.split('/').map(nums), l = d.l.split(','), top = Math.max(...v.flat()), L = 74, x = k => X(L + (W - L - 30) * k / top);
    return [v.map(([a, b], i) => { const y = i * 44 + 26, dir = Math.sign(x(b) - x(a)), c = b < a ? '1' : '2', e = x(b) - dir * 2; return say(X(0), y + 5, l[i], 't-name', rtl ? 'end' : 'start') + `<path class="c-ring s-${c}" style="stroke-width:4" d="M${x(a) + dir * 7} ${y}H${e - dir * 8}"/><path class="c-${c}" d="M${e} ${y}l${-dir * 12} -8v16z"/><circle class="c-4" cx="${x(a)}" cy="${y}" r="6"/>` + say(x(a), y - 13, a) + say(x(b), y - 13, b, 't-num'); }).join(''), v.length * 44];
  }
};
const start = root => $$(root, '[data-cha]').forEach(box => {
  let was = 0;
  const draw = () => {
    const W = Math.floor(box.clientWidth), rtl = getComputedStyle(box).direction === 'rtl'; if (!W || W === was) return; was = W;
    const out = kinds[box.dataset.cha](box.dataset, W, +box.dataset.h || 0, x => rtl ? W - x : x, rtl), [svg, h] = Array.isArray(out) ? out : [out, +box.dataset.h];
    box.innerHTML = `<svg viewBox="0 0 ${W} ${h}" height="${h}" aria-hidden="true"${out[2] === true ? ' style="scale:-1 1"' : ''}>${svg}</svg>`;
  };
  draw(); new ResizeObserver(draw).observe(box);
});
'bars rows lines ring area gauge small calendar stacked funnel goal change numbers table'.split(' ').forEach(i => on('chart-' + i, start));
