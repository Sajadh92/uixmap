const { $, $$ } = LIB, tell = (root, en, ar) => { $(root, '[data-tell]').textContent = LIB.word(root, en, ar); }, on = root => $(root, 'input:checked');
LIB.on('choice-check-list', root => {
  const every = $(root, '[data-every]'), ones = $$(root, '[data-one]'), draw = () => { const n = ones.filter(x => x.checked).length; every.checked = n === ones.length; every.indeterminate = n > 0 && n < ones.length; $(root, '[data-count]').textContent = n + ' / ' + ones.length; };
  every.onchange = () => { ones.forEach(x => { x.checked = every.checked; }); draw(); }; ones.forEach(x => { x.onchange = draw; });
});
LIB.on('choice-segment', root => { root.onchange = e => { for (const k of 'ab') $(root, `p [data-${k}],p[data-${k}]`).textContent = e.target.dataset[k]; }; });
LIB.on('choice-switch', root => { root.onchange = e => { const o = e.target.checked; $(root, '[data-state]').innerHTML = `<span class="badge ${o ? 'badge--ok' : ''}">${o ? LIB.ico('check') : LIB.ico('pause')}${LIB.word(root, o ? 'Open now' : 'Paused, nobody can order', o ? 'مفتوح الآن' : 'متوقف، لا يمكن لأحد أن يطلب')}</span>`; }; });
LIB.on('choice-switch-wait', root => {
  const s = $(root, '.switch'), spin = $(root, '[data-spin]'), line = $(root, '[data-line]'); let busy = false;
  s.onclick = e => { if (busy) e.preventDefault(); }; s.onchange = () => { busy = true; spin.hidden = false; const o = s.checked; line.textContent = LIB.word(root, o ? 'Connecting...' : 'Disconnecting...', o ? 'جار التوصيل...' : 'جار الفصل...'); setTimeout(() => { busy = false; spin.hidden = true; line.textContent = LIB.word(root, o ? 'Connected, ready to print' : 'Not connected', o ? 'متصلة وجاهزة للطباعة' : 'غير متصلة'); }, 1500); };
});
LIB.on('choice-chips-many', root => { root.onchange = () => { const n = $$(root, 'input:checked').length; n < 3 ? tell(root, n + ' chosen, choose at least 3', 'اخترت ' + n + '، اختر 3 على الأقل') : tell(root, n + ' chosen, that is enough', 'اخترت ' + n + '، وهذا يكفي'); }; });
LIB.on('choice-swatches', root => { root.onchange = () => { $(root, '[data-now]').textContent = on(root).getAttribute('aria-label'); }; });
LIB.on('choice-sizes', root => { root.onchange = () => { const i = on(root), z = i.nextElementSibling.textContent; tell(root, `Size ${z}: ${i.dataset.left} left`, `المقاس ${z}: بقي ${i.dataset.left}`); }; });
LIB.on('choice-stars', root => { root.onchange = () => { $(root, '[data-tell]').textContent = on(root).dataset.word; }; });
LIB.on('choice-like', root => $$(root, '.cho-heart').forEach(b => { b.onclick = () => { const o = b.getAttribute('aria-pressed') !== 'true', c = $(b, '[data-count]'); b.setAttribute('aria-pressed', o); if (c) c.textContent = LIB.num(+b.dataset.n + (o ? 1 : 0)); }; }));
LIB.on('choice-terms', root => {
  const box = $(root, '.check'), go = $(root, '[data-go]'); box.onchange = () => { go.setAttribute('aria-disabled', !box.checked); go.textContent = LIB.word(root, box.checked ? 'Place the order' : 'Accept the terms to go on', box.checked ? 'إرسال الطلب' : 'وافق على الشروط للمتابعة'); };
  go.onclick = () => { if (!box.checked) box.focus(); };
});
LIB.on('choice-other', root => { root.onchange = e => { if (e.target.type === 'radio') $(root, '[data-more]').hidden = !$(root, '[data-other]').checked; }; });
LIB.on('choice-error', root => { root.onchange = () => { $(root, '[data-err]').hidden = true; $(root, '[data-box]').classList.add('is-fine'); }; });
