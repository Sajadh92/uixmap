const { $, $$ } = LIB, norm = s => Array.from(s.toLowerCase(), c => ({ 'ة': 'ه', 'ى': 'ي' })[c] || c.normalize('NFD')[0]).join('');
const text = o => ($(o, '[data-text]') || o).textContent.trim(), has = (o, q) => norm(o.textContent + ' ' + (o.dataset.also || '')).includes(norm(q.trim()));
/* closes after focus has left, and only when the press or the key is over, so that nothing moves under the finger */
const leave = (box, shut) => box.addEventListener('focusout', e => { if (!e.relatedTarget || box.contains(e.relatedTarget)) return; const end = () => { removeEventListener('click', end); removeEventListener('keyup', end); if (!box.contains(document.activeElement)) shut(); }; addEventListener('click', end); addEventListener('keyup', end); });
/* a field with a list: focus stays in the field, the arrows move the marked option */
function combo(box, { pick, after, keep } = {}) {
  const inp = $(box, '[role=combobox]'), list = $(box, '[role=listbox]'), pop = $(box, '[data-pop]') || list, every = () => $$(list, '[role=option]'), seen = () => $$(list, '[role=option]:not([hidden])');
  const mark = o => { every().forEach((x, i) => { x.id ||= list.id + '-' + i; x.setAttribute('aria-selected', x === o); }); o ? inp.setAttribute('aria-activedescendant', o.id) : inp.removeAttribute('aria-activedescendant'); };
  const show = on => { pop.hidden = !on; inp.setAttribute('aria-expanded', on); if (!on) mark(); };
  const sift = (q = inp.value) => { every().forEach(o => { o.hidden = 'gone' in o.dataset || (!('always' in o.dataset) && !!q.trim() && !has(o, q)); }); $$(list, '[role=group]').forEach(g => { g.hidden = !$(g, '[role=option]:not([hidden])'); }); const none = $(box, '[data-empty]'); if (none) none.hidden = seen().length > 0; mark(q.trim() ? seen()[0] : null); after?.(q.trim(), seen()); };
  const choose = o => { pick?.(o, inp); if (!keep) show(false); inp.focus(); };
  inp.addEventListener('input', () => { show(true); sift(); });
  inp.addEventListener('click', () => { if (pop.hidden) { show(true); sift(''); } });
  inp.addEventListener('keydown', e => {
    const s = seen(), at = s.findIndex(o => o.getAttribute('aria-selected') === 'true'), step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (step) { e.preventDefault(); if (pop.hidden) { show(true); sift(''); return; } const o = s[at < 0 ? (step > 0 ? 0 : s.length - 1) : (at + step + s.length) % s.length]; mark(o); o?.scrollIntoView({ block: 'nearest' }); }
    if (e.key === 'Enter' && !pop.hidden && s[at]) { e.preventDefault(); choose(s[at]); }
    if (e.key === 'Escape' && !pop.hidden) { e.stopPropagation(); show(false); }
  });
  list.addEventListener('pointerdown', e => e.preventDefault());
  list.addEventListener('click', e => { const o = e.target.closest('[role=option]'); if (o) choose(o); });
  if (pop.getAttribute('role') !== 'dialog') leave(box, () => show(false));
  return { inp, list, show, sift, seen };
}
const flip = (btn, pop, open) => { pop.hidden = !open; btn.setAttribute('aria-expanded', open); };
/* a button with a list: focus goes into the list, library.js moves it by arrows */
function single(box, done) {
  const btn = $(box, '[aria-haspopup=listbox]'), list = $(box, '[role=listbox]'), val = $(box, '[data-value]'), seen = () => $$(list, '[role=option]:not([hidden])');
  const shut = back => { flip(btn, list, false); if (back) btn.focus(); }, open = () => { flip(btn, list, true); (seen().find(o => o.getAttribute('aria-selected') === 'true') || seen()[0]).focus(); };
  btn.onclick = () => list.hidden ? open() : shut(true);
  btn.onkeydown = e => { if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); open(); } if (e.key === 'Escape') shut(); };
  list.onclick = e => { const o = e.target.closest('[role=option]'); if (!o) return; $$(list, '[role=option]').forEach(x => x.setAttribute('aria-selected', x === o)); val.innerHTML = $(o, 'plain' in box.dataset ? '[data-text]' : '[data-show]').innerHTML; val.classList.remove('sel-none'); shut(true); done?.(o); };
  list.onkeydown = e => { const s = seen(), at = s.indexOf(document.activeElement); if (e.key === 'Escape') { e.stopPropagation(); shut(true); } if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); s.at(e.key === 'Home' ? 0 : -1).focus(); } if (e.key.length === 1 && e.key !== ' ') [...s.slice(at + 1), ...s.slice(0, at + 1)].find(o => norm(text(o)).startsWith(norm(e.key)))?.focus(); };
  leave(box, () => shut());
}
for (const id of ['simple', 'grouped', 'people', 'described', 'inline']) LIB.on('select-' + id, root => single($(root, '[data-sel]')));
LIB.on('select-error', root => single($(root, '[data-sel]'), () => { $(root, '[data-err]').hidden = true; $(root, '[data-bad]').classList.remove('is-bad'); }));
LIB.on('select-linked', root => {
  const [city, area] = $$(root, '[data-sel]'), val = $(area, '[data-value]'), tell = $(root, '[data-tell]'), first = val.textContent; let now = 'bag';
  single(area, o => { tell.textContent = LIB.word(root, 'We deliver to ', 'نوصل إلى ') + text(o); });
  single(city, o => { if (o.dataset.city === now) return; now = o.dataset.city; const had = !val.classList.contains('sel-none'); $$(area, '[role=option]').forEach(x => { x.hidden = x.dataset.of !== now; x.setAttribute('aria-selected', false); }); val.textContent = first; val.classList.add('sel-none');
    tell.textContent = LIB.word(root, (had ? 'The city changed, so choose the area again. ' : '') + '3 areas in ' + text(o), (had ? 'تغيرت المدينة، فاختر المنطقة من جديد. ' : '') + '3 مناطق في ' + text(o)); });
});
const clear = (root, c) => $$(root, '[data-clear]').forEach(b => { b.onclick = () => { c.inp.value = ''; c.show(true); c.sift(); c.inp.focus(); }; });
const chosen = (list, o) => $$(list, '[role=option]').forEach(x => x.toggleAttribute('data-chosen', x === o));
LIB.on('select-search', root => { const c = combo(root, { pick: (o, i) => { i.value = text(o); chosen(c.list, o); } }); clear(root, c); });
LIB.on('select-empty', root => { const c = combo(root, { pick: (o, i) => { i.value = text(o); chosen(c.list, o); }, after: q => { $(root, '[data-word]').textContent = q; } }); clear(root, c); c.sift(); });
LIB.on('select-add', root => {
  const add = $(root, '[data-always]'), c = combo(root, { after: (q, s) => { $(add, '[data-word]').textContent = q; add.hidden = !q || s.some(o => o !== add); }, pick: (o, i) => {
    if (o === add) { const n = $(c.list, '[role=option]').cloneNode(true); n.removeAttribute('id'); $(n, '[data-text]').textContent = i.value.trim(); add.before(n); o = n; LIB.say(root, LIB.word(root, 'Added ', 'أضيف ') + text(n)); }
    i.value = text(o); chosen(c.list, o); } }); clear(root, c); c.sift(); add.setAttribute('aria-selected', true);
});
LIB.on('select-country', root => {
  const btn = $(root, '[data-open]'), pop = $(root, '[data-pop]'), c = combo(root, { pick: (o, i) => { $(btn, '[data-iso]').textContent = o.dataset.iso; $(btn, '[data-code]').textContent = o.dataset.code; btn.setAttribute('aria-label', LIB.word(root, 'Country code: ', 'رمز الدولة: ') + text(o) + ' ' + o.dataset.code); chosen(c.list, o); i.value = ''; c.sift(); } });
  btn.onclick = () => { c.show(pop.hidden); if (!pop.hidden) c.inp.focus(); };
  new MutationObserver(() => { btn.setAttribute('aria-expanded', !pop.hidden); if (pop.hidden && root.contains(document.activeElement)) $(root, '[type=tel]').focus(); }).observe(pop, { attributes: true, attributeFilter: ['hidden'] });
});
LIB.on('select-chips', root => {
  const chips = $(root, '[data-chips]'), c = combo(root, { keep: true, pick: (o, i) => { const n = $(root, '[data-new]').content.firstElementChild.cloneNode(true), b = $(n, 'button'); n.firstElementChild.textContent = text(o); b.setAttribute('aria-label', LIB.word(root, 'Remove ', 'إزالة ') + text(o)); chips.append(n); o.dataset.gone = ''; i.value = ''; c.sift(); } });
  const off = n => { const t = n.firstElementChild.textContent; delete $$(c.list, '[role=option]').find(o => text(o) === t).dataset.gone; n.remove(); c.sift(); c.inp.focus(); LIB.say(root, LIB.word(root, 'Removed ', 'أزيل ') + t); };
  chips.onclick = e => { const b = e.target.closest('button'); if (b) off(b.parentElement); };
  c.inp.addEventListener('keydown', e => { if (e.key === 'Backspace' && !c.inp.value && chips.lastElementChild) off(chips.lastElementChild); });
});
LIB.on('select-checks', root => {
  const btn = $(root, '.sel-btn'), pop = $(root, '.sel-pop'), every = $(root, '[data-every]'), ones = $$(root, '[data-one]'), val = $(root, '[data-value]'), count = $(root, '[data-count]'), shut = () => { flip(btn, pop, false); btn.focus(); };
  const draw = () => { const on = ones.filter(x => x.checked); every.checked = on.length === ones.length; every.indeterminate = on.length > 0 && !every.checked; count.textContent = on.length; count.hidden = !on.length; val.textContent = on.length === ones.length ? LIB.word(root, 'All', 'الكل') : on.map(x => x.nextElementSibling.textContent).join(LIB.word(root, ', ', '، ')) || LIB.word(root, 'Choose', 'اختر'); };
  every.onchange = () => { ones.forEach(x => { x.checked = every.checked; }); draw(); }; ones.forEach(x => { x.onchange = draw; });
  $(root, '[data-none]').onclick = () => { ones.forEach(x => { x.checked = false; }); draw(); }; $(root, '[data-done]').onclick = shut; btn.onclick = () => { flip(btn, pop, pop.hidden); if (!pop.hidden) every.focus(); };
  pop.onkeydown = e => { const all = [every, ...ones], step = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (e.key === 'Escape') shut(); if (step) { e.preventDefault(); all[(all.indexOf(document.activeElement) + step + all.length) % all.length].focus(); } };
  leave(root, () => flip(btn, pop, false));
});
LIB.on('select-tree', root => {
  const btn = $(root, '.sel-btn'), tree = $(root, '[role=tree]'), all = () => $$(tree, '[role=treeitem]'), seen = () => all().filter(i => !i.closest('[hidden]')), shut = () => { flip(btn, tree, false); btn.focus(); };
  const open = () => { flip(btn, tree, true); (seen().find(i => i.getAttribute('aria-selected') === 'true') || seen()[0]).focus(); }, fold = (i, on) => { i.nextElementSibling.hidden = !on; i.setAttribute('aria-expanded', on); };
  btn.onclick = () => tree.hidden ? open() : shut(); btn.onkeydown = e => { if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); open(); } if (e.key === 'Escape') shut(); };
  tree.onclick = e => { const i = e.target.closest('[role=treeitem]'); if (!i) return; if (i.hasAttribute('aria-expanded')) return fold(i, i.getAttribute('aria-expanded') !== 'true'); all().forEach(x => { if (x.hasAttribute('aria-selected')) x.setAttribute('aria-selected', x === i); }); $(root, '[data-value]').textContent = text(i); shut(); };
  tree.onkeydown = e => { const s = seen(), i = document.activeElement, rtl = getComputedStyle(tree).direction === 'rtl', into = rtl ? 'ArrowLeft' : 'ArrowRight', out = rtl ? 'ArrowRight' : 'ArrowLeft', st = i.getAttribute('aria-expanded'), to = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (e.key === 'Escape') return shut(); if (to) s[(s.indexOf(i) + to + s.length) % s.length].focus(); else if (e.key === into && st) st === 'true' ? s[s.indexOf(i) + 1].focus() : fold(i, true); else if (e.key === out) st === 'true' ? fold(i, false) : i.closest('[role=group]')?.previousElementSibling.focus(); else return; e.preventDefault(); };
  leave(root, () => flip(btn, tree, false));
});
LIB.on('select-sheet', root => {
  const btn = $(root, '.sel-btn'), sheet = $(root, '.sel-sheet'), shut = () => { flip(btn, sheet, false); btn.focus(); };
  btn.onclick = () => { flip(btn, sheet, true); $(sheet, ':checked').focus(); }; $$(root, '[data-shut]').forEach(b => { b.onclick = shut; });
  sheet.onchange = e => { $(root, '[data-value]').textContent = $(e.target.closest('label'), '[data-text]').textContent; }; sheet.onkeydown = e => { if (e.key === 'Escape') shut(); };
});
