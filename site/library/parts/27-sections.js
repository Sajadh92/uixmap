const {$, $$, on, word} = LIB;
on('section-opening-search', root => $$(root, '[data-word]').forEach(b => { b.onclick = () => { const i = $(root, 'input'); i.value = b.textContent; i.focus(); }; }));
on('section-prices', root => $$(root, '[data-pay]').forEach(b => b.addEventListener('click', () => { const y = b.dataset.pay === 'y'; $$(root, '[data-m]').forEach(p => { p.textContent = y ? p.dataset.y : p.dataset.m; }); $(root, '[data-per]').textContent = y ? word(b, 'a year', 'في السنة') : word(b, 'a month', 'في الشهر'); })));
on('section-newsletter', root => { const f = $(root, 'form'), i = $(f, 'input'), help = $(f, '.help'); f.onsubmit = e => { e.preventDefault(); const ok = i.value && i.checkValidity(); i.parentElement.classList.toggle('is-bad', !ok); i.setAttribute('aria-invalid', !ok); help.className = ok ? 'help strong' : 'err'; help.textContent = ok ? word(root, 'Done. The first letter comes on the first of the month.', 'تم. تصل أول رسالة في أول الشهر.') : word(root, 'Write a full address, like name@example.com', 'اكتب عنوانا كاملا مثل name@example.com'); if (!ok) i.focus(); }; });
on('section-app', root => {   // a drawn sign, not a real code: three corners and a fixed pattern
  const s = $(root, '[data-code]'), corner = (x, y) => `M${x} ${y}h7v7h-7zM${x + 1} ${y + 1}v5h5v-5zM${x + 2} ${y + 2}h3v3h-3z`; let d = corner(0, 0) + corner(14, 0) + corner(0, 14);
  for (let y = 0; y < 21; y++) for (let x = 0; x < 21; x++) if (!(x < 8 && y < 8) && !(x > 12 && y < 8) && !(x < 8 && y > 12) && (x * 7 + y * 11 + x * y) % 5 < 2) d += `M${x} ${y}h1v1h-1z`;
  s.innerHTML = `<path fill-rule="evenodd" d="${d}"/>`;
});
