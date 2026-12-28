const { $, $$ } = LIB, digits = s => +s.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/\D/g, '');
/* one field says if it is right: colour, message and aria together */
const bad = (i, on) => { i.closest('.ctl')?.classList.toggle('is-bad', on); i.setAttribute('aria-invalid', on); const e = i.closest('.fld')?.querySelector('[data-err]'); if (e) e.hidden = !on; };
const short = i => i.type === 'checkbox' ? !i.checked : !i.value.trim() || !i.validity.valid || (i.dataset.len && i.value.length < +i.dataset.len) || ('ok' in i.dataset && i.dataset.ok !== 'true');
/* checks required fields when leaving and when sending, forgives while typing, and goes to the first wrong one */
function check(root, done) {
  const form = $(root, '[data-check]'), need = $$(form, '[required]'), note = $(form, '[data-done]');
  need.forEach(i => { i.addEventListener('blur', () => { if (i.value && short(i)) bad(i, true); }); i.addEventListener('input', () => { note.hidden = true; if (!short(i)) bad(i, false); }); });
  form.onreset = () => { need.forEach(i => bad(i, false)); note.hidden = true; };
  form.onsubmit = e => { e.preventDefault(); need.forEach(i => bad(i, !!short(i))); const first = need.find(short); note.hidden = !!first; first ? first.focus() : done?.(form); };
}
const eye = root => $$(root, '[data-eye]').forEach(b => { b.onclick = () => { const i = b.parentElement.querySelector('input'), on = i.type === 'password'; i.type = on ? 'text' : 'password'; b.setAttribute('aria-pressed', on); }; });
for (const id of ['section', 'columns', 'signin', 'short']) LIB.on('form-' + id, root => { check(root); eye(root); });
LIB.on('form-address', root => { check(root); const b = $(root, '[data-here]'); b.onclick = () => { const i = $(root, '[autocomplete=street-address]'); i.value = LIB.word(root, 'Street 62, house 14', 'شارع 62، دار 14'); i.dispatchEvent(new Event('input', { bubbles: true })); b.lastElementChild.textContent = LIB.word(root, 'Found you', 'وجدنا موقعك'); }; });
LIB.on('form-steps', root => {
  const pages = $$(root, '[data-page]'), steps = $$(root, '[data-go]'), next = $(root, '[data-next]'), back = $(root, '[data-back]'), done = $(root, '[data-done]'), say = [['Next: where', 'التالي: أين'], ['Next: when', 'التالي: متى'], ['Send the order', 'أرسل الطلب']]; let at = 1;
  const go = (n, focus) => { steps[at].dataset.was = ''; at = n; pages.forEach((p, i) => { p.hidden = i !== n; }); steps.forEach((s, i) => i === n ? s.setAttribute('aria-current', 'step') : s.removeAttribute('aria-current')); back.style.visibility = n ? '' : 'hidden'; $(next, '[data-label]').textContent = LIB.word(root, ...say[n]); done.hidden = true; if (focus) $(pages[n], 'input,select').focus(); };
  steps.forEach((s, i) => { s.onclick = () => go(i); }); back.onclick = () => go(at - 1, true); next.onclick = () => { if (at < 2) go(at + 1, true); else done.hidden = false; }; $(root, 'form').onsubmit = e => { e.preventDefault(); next.click(); };
});
LIB.on('form-errors', root => {
  const rule = { phone: v => v.replace(/\D/g, '').length > 10, mail: v => /^\S+@\S+\.\S+$/.test(v), any: v => !!v.trim() }, all = $$(root, '[data-rule]'), sum = $(root, '[data-sum]'), done = $(root, '[data-done]'), link = i => $$(root, '[data-to]').find(a => a.dataset.to === i.id), wrong = i => !rule[i.dataset.rule](i.value);
  const title = n => { $(sum, '[data-title]').textContent = LIB.word(root, n === 1 ? 'One thing to correct before saving' : n + ' things to correct before saving', n === 1 ? 'شيء واحد يحتاج تصحيحا قبل الحفظ' : n === 2 ? 'شيئان يحتاجان تصحيحا قبل الحفظ' : n + ' أشياء تحتاج تصحيحا قبل الحفظ'); };
  const draw = () => { const n = all.filter(i => i.getAttribute('aria-invalid') === 'true').length; all.forEach(i => { link(i).parentElement.hidden = i.getAttribute('aria-invalid') !== 'true'; }); sum.hidden = !n; title(n); };
  all.forEach(i => { i.oninput = () => { done.hidden = true; if (!wrong(i)) { bad(i, false); draw(); } }; link(i).onclick = e => { e.preventDefault(); i.focus(); }; });
  $(root, 'form').onsubmit = e => { e.preventDefault(); all.forEach(i => bad(i, wrong(i))); draw(); done.hidden = !sum.hidden; if (!sum.hidden) sum.focus(); };
});
LIB.on('form-autosave', root => {
  const st = $(root, '[data-state]'), when = $(root, '[data-when]'); let t; const set = (ok, en, ar) => { st.className = 'badge' + (ok ? ' badge--ok' : ''); st.innerHTML = (ok ? LIB.ico('cloud-check') : '<span class="spin" style="--size:14px"></span>') + `<span>${LIB.word(root, en, ar)}</span>`; };
  root.oninput = () => { clearTimeout(t); if (!$(st, '.spin')) set(false, 'Saving...', 'جار الحفظ...'); t = setTimeout(() => { set(true, 'Saved', 'تم الحفظ'); const d = new Date().toTimeString().slice(0, 5); when.textContent = LIB.word(root, 'Last saved at ', 'آخر حفظ الساعة ') + d; }, 900); };
});
LIB.on('form-bar', root => {
  const all = $$(root, 'input'), st = $(root, '[data-state]'), save = $(root, '[data-save]'), undo = $(root, '[data-undo]'); let was = all.map(i => i.value);
  const draw = () => { const n = all.filter((i, k) => i.value !== was[k]).length; st.classList.toggle('is-new', n > 0); st.textContent = n ? LIB.word(root, n === 1 ? '1 change is not saved' : n + ' changes are not saved', n === 1 ? 'تعديل واحد لم يحفظ' : n === 2 ? 'تعديلان لم يحفظا' : n + ' تعديلات لم تحفظ') : LIB.word(root, 'All is saved', 'كل شيء محفوظ'); undo.hidden = !n; return n; };
  root.oninput = draw; undo.onclick = () => { all.forEach((i, k) => { i.value = was[k]; }); draw(); all[0].focus(); }; $(root, 'form').onsubmit = e => { e.preventDefault(); was = all.map(i => i.value); draw(); }; all[0].value += LIB.word(root, ' and Pots', ' والأصص'); draw();
});
LIB.on('form-card', root => {
  check(root); const show = (k, v) => { $(root, `[data-show="${k}"]`).textContent = v; }, num = i => i.value.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/\D/g, '');
  $(root, '[data-in=no]').addEventListener('input', e => { const v = num(e.target).slice(0, 16); e.target.value = v.replace(/(.{4})(?=.)/g, '$1 '); show('no', v.padEnd(16, '•').replace(/(.{4})(?=.)/g, '$1 ')); });
  $(root, '[data-in=name]').addEventListener('input', e => show('name', e.target.value.toUpperCase() || LIB.word(root, 'YOUR NAME', 'اسمك')));
  $(root, '[data-in=date]').addEventListener('input', e => { const v = num(e.target).slice(0, 4); e.target.value = v.length > 2 ? v.slice(0, 2) + '/' + v.slice(2) : v; show('date', e.target.value || '••/••'); });
});
LIB.on('form-create', root => {
  const p = $(root, '[data-pass]'), name = $(root, '[autocomplete=name]'), draw = () => { const v = p.value, ok = { len: v.length > 7, num: /\d/.test(v), word: !!v && !name.value.toLowerCase().split(' ').some(w => w.length > 2 && v.toLowerCase().includes(w)) }; for (const k in ok) $(root, `li[data-rule=${k}]`).classList.toggle('is-ok', ok[k]); p.dataset.ok = ok.len && ok.num && ok.word; };
  p.addEventListener('input', draw); name.addEventListener('input', draw); draw(); check(root); eye(root);
});
LIB.on('form-forgot', root => { const ask = $(root, '[data-ask]'), sent = $(root, '[data-sent]'), i = $(root, 'input'); $(root, 'form').onsubmit = e => { e.preventDefault(); if (!i.value.trim() || !i.validity.valid) { bad(i, true); return i.focus(); } bad(i, false); $(root, '[data-mail]').textContent = i.value; ask.hidden = true; sent.hidden = false; sent.focus(); }; $(root, '[data-change]').onclick = () => { ask.hidden = false; sent.hidden = true; i.focus(); i.select(); }; });
LIB.on('form-code', root => {
  const i = $(root, '.frm-code__in'), cells = $$(root, '.frm-cells>i'), st = $(root, '[data-state]'), again = $(root, '[data-again]'), say = (en, ar) => { st.textContent = LIB.word(root, en, ar); };
  const draw = () => { i.value = i.value.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/\D/g, ''); const n = 6 - i.value.length; cells.forEach((c, k) => { c.textContent = i.value[k] || ''; c.classList.toggle('is-at', k === Math.min(i.value.length, 5)); }); n ? say(n === 1 ? '1 digit left' : n + ' digits left', n === 1 ? 'بقي رقم واحد' : n === 2 ? 'بقي رقمان' : `بقيت ${n} أرقام`) : say('Press Confirm', 'اضغط تأكيد'); };
  i.oninput = draw; i.onfocus = () => i.setSelectionRange(6, 6); draw(); $(root, 'form').onsubmit = e => { e.preventDefault(); if (i.value.length < 6) i.focus(); else say('The code is right', 'الرمز صحيح'); }; again.onclick = () => { i.value = ''; draw(); say('A new code is on its way', 'رمز جديد في الطريق'); i.focus(); };
});
LIB.on('form-contact', root => { check(root); const t = $(root, '[data-long]'); t.oninput = () => { $(root, '[data-n]').textContent = t.value.length + ' / 300'; }; });
LIB.on('form-review', root => {
  $$(root, '[data-edit]').forEach(b => { const part = b.closest('section'), was = b.textContent; b.onclick = () => { const open = !$(part, '.ctl').hidden; $$(part, 'dd').forEach(d => { const v = $(d, '[data-val]'), c = $(d, '.ctl'), i = $(d, 'input'); if (open) { if (i.value.trim()) v.textContent = i.value.trim(); } else i.value = v.textContent; c.hidden = open; v.hidden = !open; }); b.textContent = open ? was : LIB.word(root, 'Done', 'تم'); b.removeAttribute('aria-label'); if (!open) $(part, 'input').focus(); }; });
  $(root, '[data-send]').onclick = e => { $(root, '[data-done]').hidden = false; e.target.hidden = true; };
});
LIB.on('form-rows', root => {
  const list = $(root, '[data-list]'), note = $(root, '[data-undo]'); let gone, before;
  const draw = () => { let all = 0; [...list.children].forEach(r => { const s = digits($(r, '[data-q]').value) * digits($(r, '[data-p]').value); all += s; $(r, '[data-sum]').textContent = LIB.num(s); $(r, '[data-off]').disabled = list.children.length < 2; }); $(root, '[data-total]').textContent = LIB.num(all); };
  root.oninput = draw; root.addEventListener('change', e => { if (e.target.matches('[data-p],[data-q]')) { e.target.value = LIB.num(digits(e.target.value)); draw(); } }); $(root, 'form').onsubmit = e => e.preventDefault();
  $(root, '[data-add]').onclick = () => { const r = list.lastElementChild.cloneNode(true); $$(r, 'input').forEach(i => { i.value = ''; }); $(r, '[data-q]').value = 1; list.append(r); draw(); $(r, 'input').focus(); };
  list.onclick = e => { const b = e.target.closest('[data-off]'); if (!b) return; gone = b.closest('li'); before = gone.nextElementSibling; const to = before || gone.previousElementSibling; gone.remove(); $(note, '[data-gone]').textContent = LIB.word(root, 'Removed: ', 'أزيل: ') + ($(gone, '[data-item]').value || '-'); note.hidden = false; draw(); $(to, '[data-off]').focus(); };
  $(note, '[data-back]').onclick = () => { list.insertBefore(gone, before?.isConnected ? before : null); note.hidden = true; draw(); $(gone, 'input').focus(); }; draw();
});
LIB.on('form-settings', root => { root.onchange = e => { $(root, '[data-state]').textContent = LIB.word(root, 'Saved: ', 'تم حفظ: ') + e.target.getAttribute('aria-label'); }; });
LIB.on('form-inline', root => $$(root, '.frm-spot').forEach(s => {
  const b = $(s, '[data-open]'), f = $(s, 'form'), i = $(f, 'input'), v = $(s, '[data-val]'), shut = () => { f.hidden = true; b.hidden = false; b.focus(); };
  b.onclick = () => { i.value = v.textContent; f.hidden = false; b.hidden = true; i.focus(); i.select(); }; f.onsubmit = e => { e.preventDefault(); if (i.value.trim()) { v.textContent = i.value.trim(); LIB.say(root, LIB.word(root, 'Saved', 'تم الحفظ')); } shut(); }; $(f, '[data-no]').onclick = shut; f.onkeydown = e => { if (e.key === 'Escape') shut(); };
}));
