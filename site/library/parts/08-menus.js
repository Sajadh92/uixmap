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
/* a button with a menu: arrows, Home and End, Escape, and a side arrow for the second level */
function menu(btn, pop, { pick, shown, opened } = {}) {
  const items = () => $$(pop, '[role^=menuitem]:not([hidden])');
  const show = on => { (shown || pop).hidden = !on; btn.setAttribute('aria-expanded', on); opened?.(on); }, shut = () => { show(false); btn.focus(); }, open = (last) => { show(true); items().at(last ? -1 : 0).focus(); };
  btn.addEventListener('click', () => pop.closest('[hidden]') ? open() : shut());
  btn.addEventListener('keydown', e => { if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); e.stopPropagation(); open(e.key === 'ArrowUp'); } if (e.key === 'Escape') show(false); });
  pop.addEventListener('click', e => { const i = e.target.closest('[role^=menuitem]'); if (!i || i.hasAttribute('aria-haspopup')) return; const role = i.getAttribute('role');
    if (role === 'menuitemcheckbox') { i.setAttribute('aria-checked', i.getAttribute('aria-checked') !== 'true'); pick?.(i); return; }
    if (role === 'menuitemradio') $$(pop, '[role=menuitemradio]').forEach(x => x.setAttribute('aria-checked', x === i));
    if (pick?.(i) !== false) shut(); if (role === 'menuitem') LIB.say(btn.closest('[data-item]'), LIB.word(btn, 'Chosen: ', 'تم اختيار: ') + text(i)); });
  pop.addEventListener('keydown', e => { const s = items(), at = s.indexOf(document.activeElement), to = { ArrowDown: (at + 1) % s.length, ArrowUp: (at - 1 + s.length) % s.length, Home: 0, End: s.length - 1 }[e.key];
    if (to !== undefined) { e.preventDefault(); e.stopPropagation(); s[to].focus(); } if (e.key === 'Escape') { e.stopPropagation(); shut(); } if (e.key === 'Tab') show(false); });
  return { show, shut, open };
}
const plain = (root, pick) => { const b = $(root, '[aria-haspopup=menu]'); return menu(b, $(root, '[role=menu]'), { pick }); }, side = (root, e) => { const r = getComputedStyle(root).direction === 'rtl'; return e.key === (r ? 'ArrowLeft' : 'ArrowRight') ? 1 : e.key === (r ? 'ArrowRight' : 'ArrowLeft') ? -1 : 0; };
const now = (root, i) => { $(root, '[data-now]').textContent = text(i); };
for (const id of ['icons', 'sections', 'account', 'add']) LIB.on('menu-' + id, root => plain(root));
LIB.on('menu-language', root => plain(root, i => now(root, i)));
LIB.on('menu-workspace', root => plain(root, i => { if (i.getAttribute('role') === 'menuitemradio') { now(root, i); $(root, '[data-logo]').textContent = $(i, '.avatar').textContent; } }));
LIB.on('menu-status', root => plain(root, i => { const to = $(root, '[data-now]'), from = $(i, '[data-text]'); to.className = from.className; to.innerHTML = from.innerHTML; $(root, '[aria-haspopup]').setAttribute('aria-label', LIB.word(root, 'State: ', 'الحالة: ') + text(i)); }));
LIB.on('menu-sort', root => plain(root, i => { now(root, i); const list = $(root, '[data-list]'), by = i.dataset.by; [...list.children].sort((a, b) => (a.dataset[by] - b.dataset[by]) * i.dataset.dir).forEach(r => list.append(r)); }));
LIB.on('menu-columns', root => {
  const cols = $$(root, '[data-for-col]'), draw = () => { cols.forEach(c => $$(root, `[data-col="${c.dataset.forCol}"]`).forEach(x => { x.hidden = c.getAttribute('aria-checked') !== 'true'; })); $(root, '[data-count]').textContent = cols.filter(c => c.getAttribute('aria-checked') === 'true').length; };
  plain(root, i => { if ('all' in i.dataset) cols.forEach(c => c.setAttribute('aria-checked', true)); draw(); return false; });
});
LIB.on('menu-nested', root => {
  const [first, second] = $$(root, '[role=menu]'), into = $(root, '[data-into]'), m = menu($(root, '.btn'), first, { opened: on => { if (!on) deep.show(false); } }), deep = menu(into, second, {});
  second.addEventListener('click', e => { if (e.target.closest('[role=menuitem]')) m.shut(); });
  into.addEventListener('keydown', e => { if (side(root, e) === 1) { e.preventDefault(); e.stopPropagation(); deep.open(); } }); second.addEventListener('keydown', e => { if (side(root, e)) { e.preventDefault(); e.stopPropagation(); if (side(root, e) === -1) deep.shut(); } });
  $$(first, '[role=menuitem]').forEach(i => i.addEventListener('pointerenter', () => deep.show(i === into)));
});
LIB.on('menu-row', root => {
  const pop = $(root, '[role=menu]'), rows = $$(root, '.mnu-row'); let at = rows[0]; at.append(pop);
  const shut = back => { pop.hidden = true; const b = $(at, '[aria-haspopup]'); b.setAttribute('aria-expanded', false); if (back) b.focus(); }, items = () => $$(pop, '[role=menuitem]');
  const open = r => { shut(); at = r; r.append(pop); pop.classList.toggle('is-up', rows.indexOf(r) > 1); pop.hidden = false; $(r, '[aria-haspopup]').setAttribute('aria-expanded', true); items()[0].focus(); };
  rows.forEach(r => { const b = $(r, '[aria-haspopup]'); b.onclick = () => r === at && !pop.hidden ? shut(true) : open(r); b.onkeydown = e => { if (e.key === 'ArrowDown') { e.preventDefault(); open(r); } }; });
  pop.onclick = e => { const i = e.target.closest('[role=menuitem]'); if (i) { shut(true); LIB.say(root, LIB.word(root, 'Chosen: ', 'تم اختيار: ') + text(i)); } }; pop.onkeydown = e => { if (e.key === 'Escape') shut(true); if (e.key === 'Tab') shut(); };
});
LIB.on('menu-context', root => {
  const area = $(root, '.mnu-field'), pop = $(root, '[role=menu]'), m = plain(root);
  area.addEventListener('contextmenu', e => { e.preventDefault(); if (pop.contains(e.target)) return; const r = area.getBoundingClientRect(); pop.hidden = false; const max = [r.width - pop.offsetWidth - 8, r.height - pop.offsetHeight - 8]; if (e.clientX) { pop.style.setProperty('--x', Math.max(8, Math.min(e.clientX - r.left, max[0])) + 'px'); pop.style.setProperty('--y', Math.max(8, Math.min(e.clientY - r.top, max[1])) + 'px'); } m.open(); });
});
LIB.on('menu-command', root => {
  const said = $(root, '[data-said]'), c = combo(root, { pick: (o, i) => { said.textContent = LIB.word(root, 'Done: ', 'تم تنفيذ: ') + text(o); i.value = ''; } }); c.sift(); $(root, '[role=option]').setAttribute('aria-selected', true);
  $(root, '[data-again]').onclick = () => { said.textContent = ''; c.show(true); c.sift(''); c.inp.focus(); }; c.inp.addEventListener('keydown', e => { if (e.key === 'Escape' || e.key === 'Enter') setTimeout(() => { if ($(root, '[data-pop]').hidden) $(root, '[data-again]').focus(); }); });
});
LIB.on('menu-bar', root => {
  const tops = $$(root, '.mnu-top'), pops = tops.map(t => root.querySelector('#' + t.getAttribute('aria-controls'))), app = $(root, '.mnu-app');
  const place = t => { const r = app.getBoundingClientRect(), b = t.getBoundingClientRect(), x = getComputedStyle(root).direction === 'rtl' ? r.right - b.right : b.left - r.left; app.style.setProperty('--at', Math.max(0, Math.min(x, r.width - 290)) + 'px'); };
  const all = tops.map((t, i) => menu(t, pops[i], { opened: on => { if (on) { tops.forEach((x, n) => { x.tabIndex = n === i ? 0 : -1; if (n !== i) { pops[n].hidden = true; x.setAttribute('aria-expanded', false); } }); place(t); } } }));
  app.addEventListener('keydown', e => { const s = side(root, e); if (!s) return; e.preventDefault(); e.stopPropagation(); let i = tops.indexOf(document.activeElement); const inside = i < 0 || pops.some(p => !p.hidden); if (i < 0) i = pops.findIndex(p => !p.hidden); i = (i + s + tops.length) % tops.length; inside ? all[i].open() : tops[i].focus(); });
  tops.forEach((t, i) => { t.onpointerenter = () => { if (pops.some(p => !p.hidden) && pops[i].hidden) all[i].show(true); }; });
});
LIB.on('menu-phone', root => { const m = menu($(root, '.mnu-opener'), $(root, '[role=menu]'), { shown: $(root, '[data-sheet]') }); $(root, '[data-shut]').onclick = m.shut; });
