/* The library in the browser. LIB.on(item, fn) starts one component; the small behaviours below work by attribute.
   Everything stays inside the [data-item] it belongs to, so the same component can stand on a page ten times. */
(() => {
  const starts = {}, LIB = window.LIB = {
    on(item, fn) { starts[item] = fn; },
    $: (root, q) => root.querySelector(q), $$: (root, q) => [...root.querySelectorAll(q)],
    num: (n, o) => new Intl.NumberFormat('en-US', o).format(n),
    word: (el, en, ar) => (el.closest('[lang]')?.lang || 'en').startsWith('ar') ? ar : en,
    say(root, text) { let r = root.querySelector('.sr[aria-live]'); if (!r) { r = document.createElement('p'); r.className = 'sr'; r.setAttribute('aria-live', 'polite'); root.append(r); } r.textContent = text; },
    start(scope) { LIB.$$(scope, '[data-item]').forEach(root => {
      if (root.dataset.started) return; root.dataset.started = 1;
      LIB.$$(root, '.range').forEach(fill); LIB.$$(root, '[data-indeterminate]').forEach(e => { e.indeterminate = true; });
      try { starts[root.dataset.item]?.(root); } catch (e) { console.error(root.dataset.item, e); } }); }
  };
  const fill = r => r.style.setProperty('--v', (r.value - r.min) / ((r.max || 100) - r.min) * 100 + '%');
  const home = el => el.closest('[data-item]') || document;
  addEventListener('input', e => { if (e.target.matches?.('.range')) { fill(e.target); const o = home(e.target).querySelector(`[data-for="${e.target.name}"]`); if (o) o.textContent = LIB.num(e.target.value); } });
  addEventListener('click', e => {
    const el = e.target.closest?.('[data-act]'); if (!el || el.disabled) return;
    const root = home(el), [act, arg] = el.dataset.act.split(':'), to = arg ? root.querySelector(`[data-name="${arg}"]`) : null;
    if (el.localName === 'a') e.preventDefault();
    if (act === 'toggle') { const open = to.hidden; to.hidden = !open; el.setAttribute('aria-expanded', open); }      // shows or hides [data-name=arg]
    if (act === 'close') { (to || el.closest('[data-name],.dlg,.pop,.note')).hidden = true; root.querySelector(`[data-act="toggle:${arg}"]`)?.setAttribute('aria-expanded', false); }
    if (act === 'press') el.setAttribute('aria-pressed', el.getAttribute('aria-pressed') !== 'true');
    if (act === 'one') { for (const s of el.parentElement.closest('[data-group]')?.querySelectorAll('[data-act="one"]') || []) mark(s, s === el); }   // one of a [data-group]
    if (act === 'step') { const i = root.querySelector(`[name="${el.dataset.of}"]`); arg === 'up' ? i.stepUp() : i.stepDown(); i.dispatchEvent(new Event('input', { bubbles: true })); }
    if (act === 'copy') { navigator.clipboard?.writeText(el.dataset.text || ''); const t = el.querySelector('[data-label]') || el, was = t.textContent; t.textContent = LIB.word(el, 'Copied', 'تم النسخ'); setTimeout(() => { t.textContent = was; }, 1500); }
  });
  const mark = (s, on) => { const a = ['aria-pressed', 'aria-checked', 'aria-selected', 'aria-current'].find(a => s.hasAttribute(a)) || 'aria-pressed'; s.setAttribute(a, on); if (s.getAttribute('role') === 'tab') { s.tabIndex = on ? 0 : -1; const p = home(s).querySelector('#' + CSS.escape(s.getAttribute('aria-controls') || 'none')); if (p) p.hidden = !on; } };
  addEventListener('click', e => { const t = e.target.closest?.('[role=tab]'); if (t && !t.dataset.act) t.closest('[role=tablist]').querySelectorAll('[role=tab]').forEach(s => mark(s, s === t)); });
  addEventListener('keydown', e => {
    const t = e.target.closest?.('[role=tab],[role=radio],[role=menuitem],[role=option]'); if (!t) return;
    const all = [...t.closest('[role=tablist],[role=radiogroup],[role=menu],[role=listbox]')?.querySelectorAll(`[role=${t.getAttribute('role')}]:not([hidden])`) || []], rtl = getComputedStyle(t).direction === 'rtl';
    const by = { ArrowDown: 1, ArrowUp: -1, ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1 }[e.key]; if (!by || !all.length) return;
    e.preventDefault(); const n = all[(all.indexOf(t) + by + all.length) % all.length]; n.focus(); if (/tab|radio/.test(t.getAttribute('role'))) n.click();
  });
})();
