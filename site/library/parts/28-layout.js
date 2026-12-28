const {$, $$, on, word} = LIB, rtl = el => getComputedStyle(el).direction === 'rtl';
const part = b => b.scrollTop / Math.max(1, b.scrollHeight - b.clientHeight);
on('layout-more', root => { const p = $(root, '.lay-clamp'), b = $(root, 'button'); b.onclick = () => { const o = p.classList.toggle('is-open'); b.setAttribute('aria-expanded', o); $(b, '[data-label]').textContent = o ? word(b, 'Show less', 'اعرض أقل') : word(b, 'Read all', 'اقرأ الكل'); }; });
on('layout-panes', root => {
  const box = $(root, '.lay-panes'), g = $(root, '[role=separator]'), set = v => { v = Math.round(Math.max(25, Math.min(75, v))); box.style.setProperty('--a', v + '%'); g.setAttribute('aria-valuenow', v); };
  g.onpointerdown = e => g.setPointerCapture(e.pointerId);
  g.onpointermove = e => { if (!g.hasPointerCapture(e.pointerId)) return; const r = box.getBoundingClientRect(); set((rtl(box) ? r.right - e.clientX : e.clientX - r.left) / r.width * 100); };
  g.onkeydown = e => { const now = +g.getAttribute('aria-valuenow'), s = rtl(box) ? -5 : 5, to = { ArrowRight: now + s, ArrowLeft: now - s, Home: 25, End: 75 }[e.key]; if (to !== undefined) { e.preventDefault(); set(to); } };
});
on('layout-scroll', root => {
  const b = $(root, '.lay-box__in'), t = $(root, '.lay-bar>i'), far = () => b.scrollHeight - b.clientHeight; let from = null;
  const draw = () => { const h = b.clientHeight / b.scrollHeight; t.style.setProperty('--h', h * 100 + '%'); t.style.setProperty('--y', part(b) * (1 - h) * 100 + '%'); b.style.setProperty('--fa', Math.min(44, b.scrollTop) + 'px'); b.style.setProperty('--fb', Math.min(44, far() - b.scrollTop) + 'px'); };
  t.onpointerdown = e => { t.setPointerCapture(e.pointerId); from = [e.clientY, b.scrollTop]; }; t.onpointerup = () => { from = null; };
  t.onpointermove = e => { if (from) b.scrollTop = from[1] + (e.clientY - from[0]) * b.scrollHeight / t.parentElement.clientHeight; };
  b.addEventListener('scroll', draw, { passive: true }); new ResizeObserver(draw).observe(b);
});
on('layout-side', root => $$(root, 'nav .item').forEach(b => b.addEventListener('click', () => { $(root, '[data-title]').textContent = $(b, 'span').textContent; })));
on('layout-reading', root => {
  const b = $(root, '.lay-read__in'), m = $(root, '.meter'), left = $(root, '[data-left]');
  const draw = () => { const p = part(b), n = Math.ceil((1 - p) * 4); m.style.setProperty('--v', p * 100 + '%'); left.textContent = p > .98 ? word(b, 'Finished', 'انتهى') : word(b, `${n} min left`, n === 1 ? 'بقيت دقيقة' : n === 2 ? 'بقيت دقيقتان' : `بقيت ${n} دقائق`); };
  b.addEventListener('scroll', draw, { passive: true }); b.scrollTop = (b.scrollHeight - b.clientHeight) / 2; draw();
});
on('layout-toolbar', root => {
  const bar = $(root, '[role=toolbar]'), all = $$(bar, 'button'), text = $(root, '.lay-sample');
  all.forEach((b, i) => { b.tabIndex = i ? -1 : 0; });
  $$(bar, '[data-cls]').forEach(b => { b.onclick = () => b.setAttribute('aria-pressed', text.classList.toggle(b.dataset.cls)); });
  $(bar, '[data-reset]').onclick = () => $$(bar, '[data-cls]').forEach(b => { b.setAttribute('aria-pressed', false); text.classList.remove(b.dataset.cls); });
  bar.onkeydown = e => { const s = rtl(bar) ? -1 : 1, by = { ArrowRight: s, ArrowLeft: -s }[e.key]; if (!by) return; e.preventDefault(); const n = all[(all.indexOf(document.activeElement) + by + all.length) % all.length]; all.forEach(b => { b.tabIndex = b === n ? 0 : -1; }); n.focus(); };
});
on('layout-top', root => { const l = $(root, 'ol'), b = $(root, 'button'); l.addEventListener('scroll', () => { b.hidden = l.scrollTop < 60; }, { passive: true }); b.onclick = () => { l.focus(); l.scrollTo({ top: 0, behavior: 'smooth' }); }; l.scrollTop = 100; });
