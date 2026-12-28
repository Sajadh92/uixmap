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
/* marks the typed part inside a text */
function hit(el, q) { const t = el.textContent, at = q ? norm(t).indexOf(norm(q)) : -1; el.textContent = t; if (at < 0) return; const m = document.createElement('mark'); m.className = 'src-hit'; m.textContent = t.slice(at, at + q.length); el.replaceChildren(t.slice(0, at), m, t.slice(at + q.length)); }
const hits = (root, q) => $$(root, '[role=option] [data-text]').forEach(e => hit(e, q)), put = (root, name, en, ar) => { $(root, `[data-${name}]`).textContent = LIB.word(root, en, ar); };
const digits = s => +s.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/\D/g, ''), many = (n, one, two, few, lot) => n === 1 ? one : n === 2 ? two : n > 2 && n < 11 ? n + ' ' + few : n + ' ' + lot;
LIB.on('search-field', root => { const i = $(root, 'input'), x = $(root, '[data-clear]'), rows = $$(root, 'li'); i.oninput = () => { rows.forEach(r => { r.hidden = !has(r, i.value); }); x.hidden = !i.value; const n = rows.filter(r => !r.hidden).length; put(root, 'tell', n ? n + (n === 1 ? ' order' : ' orders') : 'No order with these words', n ? many(n, 'طلب واحد', 'طلبان', 'طلبات', 'طلبا') : 'لا يوجد طلب بهذه الكلمات'); }; x.onclick = () => { i.value = ''; i.oninput(); i.focus(); }; });
LIB.on('search-suggest', root => { const said = (o, i) => { i.value = text(o); put(root, 'said', 'Opened: ' + text(o), 'تم فتح: ' + text(o)); }, c = combo(root, { pick: said, after: q => { hits(root, q); $(root, '[data-word]').textContent = q; $(root, '[data-all]').hidden = !q; } }); c.sift(); $(root, '[data-clear]').onclick = () => { c.inp.value = ''; c.show(true); c.sift(); c.inp.focus(); }; $(root, '[data-all]').onclick = () => { put(root, 'said', 'All results for ' + c.inp.value, 'كل النتائج عن ' + c.inp.value); c.show(false); c.inp.focus(); }; });
LIB.on('search-scope', root => { const s = $(root, 'select'), i = $(root, 'input'), hint = { n: ['Any word', 'أي كلمة'], o: ['Order number or name', 'رقم الطلب أو الاسم'], c: ['Name or phone', 'الاسم أو الهاتف'], p: ['Name of the plant', 'اسم النبتة'] }, part = () => s.selectedOptions[0].textContent; s.onchange = () => { i.placeholder = LIB.word(root, ...hint[s.value]); put(root, 'said', 'Searching in: ' + part(), 'البحث في: ' + part()); }; $(root, 'form').onsubmit = e => { e.preventDefault(); put(root, 'said', `Results for "${i.value}" in: ${part()}`, `نتائج "${i.value}" في: ${part()}`); }; });
LIB.on('search-recent', root => { const i = $(root, 'input'), list = $(root, '[data-list]'), wipe = $(root, '[data-wipe]'), draw = () => { const n = list.children.length; $(root, '[data-none]').hidden = n > 0; wipe.hidden = !n; }, pop = $(root, '[data-recent]'); i.onfocus = i.oninput = i.onclick = () => { pop.hidden = !!i.value; }; root.onkeydown = e => { if (e.key === 'Escape') { i.focus(); pop.hidden = true; } };
  root.onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b === wipe) { list.replaceChildren(); draw(); i.focus(); } if ('off' in b.dataset) { const li = b.closest('li'), to = li.nextElementSibling || li.previousElementSibling; li.remove(); draw(); to ? $(to, '[data-off]').focus() : i.focus(); } if ('again' in b.dataset) { i.value = text(b); i.focus(); pop.hidden = true; } }; });
LIB.on('search-voice', root => { const box = $(root, '[data-voice]'), b = $(root, '[data-mic]'); b.onclick = () => { const on = box.dataset.voice !== 'on'; box.dataset.voice = on ? 'on' : 'off'; b.setAttribute('aria-label', LIB.word(root, on ? 'Stop' : 'Speak', on ? 'إيقاف' : 'تحدث')); put(root, 'state', on ? 'Listening...' : 'We heard', on ? 'أستمع إليك...' : 'سمعنا'); put(root, 'hint', on ? 'Press to stop' : 'Press to speak again', on ? 'اضغط للإيقاف' : 'اضغط للتحدث من جديد'); }; });
LIB.on('search-filter-bar', root => {
  const tops = $$(root, '[data-f]'), pop = b => root.querySelector('#' + b.getAttribute('aria-controls')), show = b => tops.forEach(t => { const o = t === b && pop(t).hidden; pop(t).hidden = !o; t.setAttribute('aria-expanded', o); }), draw = () => tops.forEach(t => { const n = $$(pop(t), ':checked').length, c = $(t, '[data-n]'); c.textContent = n; c.hidden = !n; });
  tops.forEach(t => { t.onclick = () => show(t); pop(t).onkeydown = e => { const all = $$(pop(t), 'input'), s = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (s) { e.preventDefault(); all[(all.indexOf(document.activeElement) + s + all.length) % all.length].focus(); } if (e.key === 'Escape') { show(null); t.focus(); } }; });
  root.onchange = draw; $(root, '[data-clear]').onclick = () => { $$(root, 'input').forEach(i => { i.checked = false; }); draw(); };
});
LIB.on('search-chips', root => { const list = $(root, '[data-list]'), wipe = $(root, '[data-wipe]'), tell = $(root, '[data-tell]'), draw = () => { const n = [163, 96, 58, 37, 24][list.children.length]; put(root, 'tell', n + ' plants', n + ' نبتة'); wipe.hidden = !list.children.length; }; tell.tabIndex = -1; wipe.onclick = () => { list.replaceChildren(); draw(); tell.focus(); }; list.onclick = e => { const b = e.target.closest('[data-off]'); if (!b) return; const li = b.parentElement, to = li.nextElementSibling || li.previousElementSibling; li.remove(); draw(); (to ? $(to, 'button') : tell).focus(); }; });
LIB.on('search-panel', root => {
  const range = $(root, '.range'), kinds = $$(root, '[type=checkbox][value]'), stock = $(root, '.switch'), items = $$(root, '[data-kind]');
  const draw = () => { const on = kinds.filter(k => k.checked).map(k => k.value); items.forEach(i => { i.hidden = (on.length > 0 && !on.includes(i.dataset.kind)) || +i.dataset.price > +range.value || (stock.checked && i.dataset.stock === '0'); }); const n = items.filter(i => !i.hidden).length; put(root, 'tell', n === 1 ? '1 product' : n + ' products', n ? many(n, 'منتج واحد', 'منتجان', 'منتجات', 'منتجا') : 'لا منتجات'); $(root, '[data-none]').hidden = n > 0; };
  root.oninput = draw; $$(root, '[data-reset]').forEach(b => { b.onclick = () => { kinds.forEach(k => { k.checked = false; }); stock.checked = false; range.value = range.max; range.dispatchEvent(new Event('input', { bubbles: true })); }; }); draw();
});
LIB.on('search-price', root => {
  const lo = $(root, '[data-lo]'), hi = $(root, '[data-hi]'), from = $(root, '[data-from]'), to = $(root, '[data-to]'), bars = $$(root, '.src-bars>i'), sets = $$(root, '[data-set]'), max = +hi.max;
  const draw = () => { const a = +lo.value, b = +hi.value; from.value = LIB.num(a); to.value = LIB.num(b); const t = $(root, '.src-track'); t.style.setProperty('--a', a / max * 100 + '%'); t.style.setProperty('--b', 100 - b / max * 100 + '%'); lo.style.zIndex = a > max / 2 ? 1 : 0; bars.forEach((x, i) => { const at = (i + .5) / bars.length * max; x.classList.toggle('is-in', at >= a && at <= b); }); sets.forEach(s => s.setAttribute('aria-pressed', s.dataset.set === a + '-' + b)); };
  lo.oninput = () => { if (+lo.value > +hi.value - 1000) lo.value = +hi.value - 1000; draw(); }; hi.oninput = () => { if (+hi.value < +lo.value + 1000) hi.value = +lo.value + 1000; draw(); };
  from.onchange = () => { lo.value = digits(from.value); lo.oninput(); }; to.onchange = () => { hi.value = digits(to.value); hi.oninput(); }; sets.forEach(s => { s.onclick = () => { [lo.value, hi.value] = s.dataset.set.split('-'); draw(); }; }); draw();
});
LIB.on('search-sort', root => { const list = $(root, '[data-list]'), v = $$(root, '[data-view]'); $(root, 'select').onchange = e => { const k = e.target.value; [...list.children].sort((a, b) => k === 'sold' ? b.dataset.sold - a.dataset.sold : (a.dataset.price - b.dataset.price) * (k === 'low' ? 1 : -1)).forEach(r => list.append(r)); }; v.forEach(b => { b.onclick = () => { v.forEach(x => x.setAttribute('aria-pressed', x === b)); list.classList.toggle('is-grid', b.dataset.view === 'grid'); }; }); });
LIB.on('search-saved', root => {
  const tabs = $(root, '[role=tablist]'), form = $(root, 'form'), said = $(root, '[data-said]'); tabs.addEventListener('click', e => { const t = e.target.closest('[role=tab]'); if (t) said.textContent = t.dataset.q; });
  form.onsubmit = e => { e.preventDefault(); const name = $(form, 'input').value.trim(); if (!name) return $(form, 'input').focus(); const now = $(tabs, '[aria-selected=true]'), t = now.cloneNode(true); t.removeAttribute('id'); t.firstChild.textContent = name; now.after(t); t.click(); t.focus(); form.hidden = true; $(root, '[data-act]').setAttribute('aria-expanded', false); LIB.say(root, LIB.word(root, 'View saved', 'تم حفظ العرض')); };
});
LIB.on('search-builder', root => {
  const list = $(root, '[data-list]'), add = $(root, '[data-add]'), all = { is: ['is', 'يساوي'], not: ['is not', 'لا يساوي'], more: ['is more than', 'أكبر من'], less: ['is less than', 'أصغر من'], has: ['contains', 'يحتوي'] }, ops = { city: ['is', 'not'], total: ['more', 'less', 'is'], name: ['has', 'is'] };
  const draw = () => { const rows = [...list.children], or = $(root, '[value=or]').checked, join = LIB.word(root, or ? 'or' : 'and', or ? 'أو' : 'و'); rows.forEach((r, i) => { $(r, '[data-join]').textContent = i ? join : LIB.word(root, 'Where', 'حيث'); });
    put(root, 'said', 'Orders where ' + rows.map(say).join(` ${join} `), 'الطلبات حيث ' + rows.map(say).join(or ? ' أو ' : '، و')); put(root, 'tell', `${rows.length} of 5 conditions`, `${rows.length} من 5 شروط`); add.disabled = rows.length > 4; $$(list, '[data-off]').forEach(b => { b.hidden = rows.length < 2; }); };
  const say = r => $$(r, 'select').map(s => s.selectedOptions[0].textContent).join(' ') + ' ' + ($(r, '[data-val]').value.trim() || '...'), fit = r => { const [f, o] = $$(r, 'select'); o.replaceChildren(...ops[f.value].map(k => new Option(LIB.word(root, ...all[k]), k))); const v = $(r, '[data-val]'); v.value = ''; v.inputMode = f.value === 'total' ? 'numeric' : 'text'; };
  root.oninput = e => { if (e.target.closest('.src-f')) fit(e.target.closest('li')); draw(); };
  add.onclick = () => { const r = list.lastElementChild.cloneNode(true); list.append(r); fit(r); draw(); $(r, 'select').focus(); };
  list.onclick = e => { const b = e.target.closest('[data-off]'); if (!b) return; const r = b.closest('li'), to = r.nextElementSibling || r.previousElementSibling; r.remove(); draw(); $(to, 'select').focus(); };
  $(root, '[data-apply]').onclick = () => { const empty = $$(list, '[data-val]').find(v => !v.value.trim()); empty ? empty.focus() : put(root, 'tell', '7 orders found', 'وجدنا 7 طلبات'); }; draw();
});
LIB.on('search-none', root => { const i = $(root, 'input'); $(root, '[data-edit]').onclick = () => { i.focus(); i.select(); }; $$(root, '[data-try]').forEach(b => { b.onclick = () => { i.value = b.firstChild.textContent; i.focus(); LIB.say(root, LIB.word(root, 'Searching for ', 'البحث عن ') + i.value); }; }); });
LIB.on('search-dialog', root => {
  const again = $(root, '[data-again]'), c = combo(root, { pick: (o, i) => { i.value = ''; }, after: q => hits(root, q) }), out = () => { c.show(false); again.focus(); }; c.sift();
  $(root, '[data-shut]').onclick = out; again.onclick = () => { c.show(true); c.sift(); c.inp.focus(); }; c.inp.addEventListener('keydown', e => { if (e.key === 'Escape' || e.key === 'Enter') setTimeout(() => { if ($(root, '[data-pop]').hidden) again.focus(); }); });
});
LIB.on('search-phone', root => {
  const sheet = $(root, '.src-sheet'), open = $(root, '[data-open]'), chips = $$(root, '.src-pchip'), show = o => { sheet.hidden = !o; open.setAttribute('aria-expanded', o); (o ? chips[0] : open).focus(); }, draw = () => { const n = chips.filter(c => c.getAttribute('aria-pressed') === 'true').length, b = $(root, '[data-n]'); b.textContent = n; b.hidden = !n; $(root, '[data-count]').textContent = [163, 71, 24, 11, 6, 4, 3, 2, 1][n]; };
  chips.forEach(c => { c.onclick = () => { c.setAttribute('aria-pressed', c.getAttribute('aria-pressed') !== 'true'); draw(); }; }); $(root, '[data-wipe]').onclick = () => { chips.forEach(c => c.setAttribute('aria-pressed', false)); draw(); }; open.onclick = () => show(true); $(root, '[data-shut]').onclick = () => show(false); sheet.onkeydown = e => { if (e.key === 'Escape') show(false); };
});
