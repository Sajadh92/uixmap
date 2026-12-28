const {$, $$, on} = LIB;
on('image-ratios', root => $$(root, '[data-r]').forEach(b => b.addEventListener('click', () => $(root, '[data-pic]').style.setProperty('--ratio', b.dataset.r))));
on('image-compare', root => { const i = $(root, 'input'); i.addEventListener('input', () => i.parentElement.style.setProperty('--v', i.value + '%')); });
on('image-zoom', root => {
  const box = $(root, '.img-zoom'), out = $(root, 'output'); let z = 150;
  const middle = () => { const s = getComputedStyle(box).direction === 'rtl' ? -1 : 1; box.scrollTo(s * (box.scrollWidth - box.clientWidth) / 2, (box.scrollHeight - box.clientHeight) / 2); };
  $$(root, '[data-z]').forEach(b => { b.onclick = () => { z = +b.dataset.z ? Math.min(300, Math.max(100, z + +b.dataset.z)) : 100; box.style.setProperty('--z', z + '%'); out.textContent = z + '%'; middle(); }; });
  middle();
});
on('image-missing', root => { const m = $(root, '[data-miss]'), b = $(m, 'button'); b.onclick = () => { b.innerHTML = '<span class="spin" style="--size:18px"></span>' + LIB.word(b, 'Loading...', 'جار التحميل...'); setTimeout(() => { m.hidden = true; m.nextElementSibling.hidden = false; LIB.say(root, LIB.word(root, 'The picture is here', 'وصلت الصورة')); }, 900); }; });
on('image-loading', root => { const b = $(root, 'button'), [sk, art] = $(root, '.img-load').children; b.onclick = () => { sk.hidden = art.hidden; art.hidden = !art.hidden; b.textContent = art.hidden ? LIB.word(b, 'Show the picture', 'أظهر الصورة') : LIB.word(b, 'Load again', 'حمل من جديد'); }; });
