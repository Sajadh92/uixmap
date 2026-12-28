const {$, $$, on, word} = LIB;
const start = (track, el) => { const a = track.getBoundingClientRect(), b = el.getBoundingClientRect(); return getComputedStyle(track).direction === 'rtl' ? b.right - a.right : b.left - a.left; };
const calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth';
const off = (b, no) => no ? b.setAttribute('aria-disabled', true) : b.removeAttribute('aria-disabled');
on('gallery-carousel', root => {
  const track = $(root, '[data-track]'), all = [...track.children], dots = $(root, '[data-dots]'); let now = 0;
  const go = n => { if (all[n]) track.scrollBy({ left: start(track, all[n]), behavior: calm() }); };
  const mark = n => { now = n; [...dots.children].forEach((d, i) => d.setAttribute('aria-current', i === n)); $$(root, '[data-go]').forEach(b => off(b, !all[n + +b.dataset.go])); };
  all.forEach((_, i) => { const d = document.createElement('button'); d.setAttribute('aria-label', word(root, `Picture ${i + 1} of ${all.length}`, `الصورة ${i + 1} من ${all.length}`)); d.onclick = () => go(i); dots.append(d); });
  $$(root, '[data-go]').forEach(b => { b.onclick = () => go(now + +b.dataset.go); });
  track.addEventListener('scroll', () => mark(all.reduce((best, s, i) => Math.abs(start(track, s)) < Math.abs(start(track, all[best])) ? i : best, 0)), { passive: true });
  mark(0);
});
on('gallery-strip', root => { const t = $(root, '[data-track]'), s = getComputedStyle(t).direction === 'rtl' ? -1 : 1; $$(root, '[data-go]').forEach(b => { b.onclick = () => t.scrollBy({ left: s * b.dataset.go * t.clientWidth * .7, behavior: calm() }); }); });
on('gallery-viewer', root => {
  const view = $(root, '.gal-view'), all = [...$(root, '[data-slides]').children], open = $(root, '[data-open]'); let n = 0;
  const show = i => { n = (i + all.length) % all.length; all.forEach((a, k) => { a.hidden = k !== n; }); $(root, '[data-count]').textContent = word(root, `${n + 1} of ${all.length}`, `${n + 1} من ${all.length}`); $(root, '[data-cap]').textContent = all[n].getAttribute('aria-label'); };
  const turn = on => { view.hidden = !on; open.hidden = on; $(root, on ? '[data-close]' : '[data-open]').focus(); };
  $$(root, '[data-go]').forEach(b => { b.onclick = () => show(n + +b.dataset.go); }); $(root, '[data-close]').onclick = () => turn(false); open.onclick = () => turn(true);
  view.onkeydown = e => { const s = getComputedStyle(view).direction === 'rtl' ? -1 : 1; if (e.key === 'ArrowRight') show(n + s); if (e.key === 'ArrowLeft') show(n - s); if (e.key === 'Escape') turn(false); };
  show(0);
});
on('gallery-stories', root => $$(root, '[data-story]').forEach(b => { b.onclick = () => { b.removeAttribute('data-new'); $(b, '[data-state]').textContent = word(b, 'seen', 'شوهدت'); }; }));
on('gallery-story-open', root => {
  const all = [...$(root, '[data-slides]').children], lines = $$(root, '.gal-open__lines>i'), stop = $(root, '[data-stop]'); let n = 0, f = 40;
  const draw = () => { all.forEach((a, i) => { a.hidden = i !== n; }); lines.forEach((l, i) => l.style.setProperty('--f', (i < n ? 100 : i > n ? 0 : f) + '%')); };
  const go = d => { n = Math.max(0, Math.min(all.length - 1, n + d)); f = 0; draw(); };
  $$(root, '[data-go]').forEach(b => { b.onclick = () => go(+b.dataset.go); });
  stop.onclick = () => stop.setAttribute('aria-pressed', stop.getAttribute('aria-pressed') !== 'true');
  const beat = setInterval(() => { if (!root.isConnected) return clearInterval(beat); if (stop.getAttribute('aria-pressed') === 'true') return; f += 2; if (f >= 100) n < all.length - 1 ? go(1) : (f = 100, stop.setAttribute('aria-pressed', true)); draw(); }, 100);
  draw();
});
on('gallery-choose', root => {
  const all = $$(root, '.check'), btn = $(root, '[data-do]').parentElement;
  const draw = () => { const n = all.filter(c => c.checked).length; $(root, '[data-count]').textContent = word(root, `${n} of ${all.length} chosen`, `اخترت ${n} من ${all.length}`); $(root, '[data-do]').textContent = n ? word(root, `Share ${n}`, `شارك ${n}`) : word(root, 'Choose a picture', 'اختر صورة'); btn.disabled = !n; $(root, '[data-all]').textContent = n === all.length ? word(root, 'Clear', 'إلغاء الاختيار') : word(root, 'Choose all', 'اختر الكل'); };
  $(root, '[data-all]').onclick = () => { const on = !all.every(c => c.checked); all.forEach(c => { c.checked = on; }); draw(); };
  root.addEventListener('change', draw); draw();
});
