const latin = s => s.replace(/[٠-٩]/g, c => c.charCodeAt() - 1632).replace(/[۰-۹]/g, c => c.charCodeAt() - 1776);
LIB.on('text-password', root => {
  const input = LIB.$(root, 'input'), eye = LIB.$(root, 'button'), word = LIB.$(root, '[data-word]');
  eye.onclick = () => { const show = input.type === 'password'; input.type = show ? 'text' : 'password'; eye.setAttribute('aria-pressed', show); };
  const check = () => { const v = latin(input.value), ok = { long: v.length >= 8, digit: /\d/.test(v), mix: /[^\p{L}\d\s]/u.test(v) };
    LIB.$$(root, '[data-rule]').forEach(li => li.classList.toggle('is-done', ok[li.dataset.rule]));
    const n = Object.values(ok).filter(Boolean).length; LIB.$(root, '.txt-power').dataset.level = n;
    word.textContent = [LIB.word(root, 'Empty', 'فارغة'), LIB.word(root, 'Weak', 'ضعيفة'), LIB.word(root, 'Good', 'جيدة'), LIB.word(root, 'Strong', 'قوية')][v ? Math.max(n, 1) : 0]; };
  input.oninput = check; check();
});
LIB.on('text-area', root => { const t = LIB.$(root, 'textarea'), c = LIB.$(root, '[data-count]'), go = () => { c.textContent = t.value.length + ' / ' + t.maxLength; c.classList.toggle('is-near', t.value.length > t.maxLength * .85); }; t.oninput = go; go(); });
LIB.on('text-clear', root => { const i = LIB.$(root, 'input'), b = LIB.$(root, 'button'); i.oninput = () => { b.hidden = !i.value; }; b.onclick = () => { i.value = ''; b.hidden = true; i.focus(); }; });
LIB.on('text-inplace', root => {
  const read = LIB.$(root, '[data-read]'), edit = LIB.$(root, '[data-edit]'), value = LIB.$(root, '[data-value]'), input = LIB.$(root, 'input');
  const open = on => { read.hidden = on; edit.hidden = !on; if (on) { input.value = value.textContent; input.select(); } else read.focus(); };
  const save = () => { if (input.value.trim()) value.textContent = input.value.trim(); open(false); LIB.say(root, LIB.word(root, 'Saved', 'تم الحفظ')); };
  read.onclick = () => open(true); LIB.$(root, '[data-save]').onclick = save; LIB.$(root, '[data-cancel]').onclick = () => open(false);
  input.onkeydown = e => { if (e.key === 'Enter') save(); if (e.key === 'Escape') open(false); };
});
LIB.on('text-joined', root => { LIB.$(root, 'form').onsubmit = e => { e.preventDefault(); const v = LIB.$(root, 'input').value.trim(); LIB.$(root, '.help').textContent = !v ? LIB.word(root, 'Write the code first.', 'اكتب الرمز أولا.') : v.toUpperCase() === 'SPRING10' ? LIB.word(root, 'Done: 10% less on this order.', 'تم: خصم \u206610%\u2069 على هذا الطلب.') : LIB.word(root, 'We do not know this code. Check the letters.', 'لا نعرف هذا الرمز. تأكد من الحروف.'); }; });
LIB.on('text-url', root => {
  const i = LIB.$(root, 'input'), line = LIB.$(root, '.txt-good');
  i.oninput = () => { const ok = /^[a-z0-9-]{3,}$/.test(i.value); line.classList.toggle('is-bad', !ok); LIB.$(line, '.ico').outerHTML = ok ? LIB.ico('circle-check') : LIB.ico('circle-alert');
    LIB.$(line, '[data-say]').textContent = ok ? LIB.word(root, 'This address is free.', 'هذا العنوان متاح.') : LIB.word(root, 'Use 3 or more English letters, numbers or -', 'استخدم 3 أحرف إنجليزية أو أرقام أو - على الأقل'); };
  i.onchange = () => { i.value = latin(i.value).trim().toLowerCase().replace(/^https?:\/\//, '').replace(/^shop\.example\//, '').replace(/[\s_]+/g, '-').replace(/\/+$/, ''); i.oninput(); };
});
LIB.on('text-tags', root => {
  const input = LIB.$(root, 'input'), list = LIB.$(root, '[data-list]'), all = () => LIB.$$(list, '.txt-tag');
  const dress = t => { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', LIB.word(root, 'Remove ', 'إزالة ') + t.textContent); b.innerHTML = LIB.ico('x'); b.onclick = () => { t.remove(); input.focus(); }; t.append(b); };
  all().forEach(dress);
  input.onkeydown = e => {
    if (e.key === 'Backspace' && !input.value) all().pop()?.remove();
    const v = input.value.trim(); if (e.isComposing || !['Enter', ',', '،'].includes(e.key)) return; e.preventDefault();
    if (!v || all().length > 5 || all().some(t => t.textContent === v)) return;
    const t = document.createElement('span'); t.className = 'txt-tag'; t.textContent = v; dress(t); list.append(t); input.value = '';
  };
});
LIB.on('text-otp', root => {
  const input = LIB.$(root, 'input'), boxes = LIB.$$(root, '.txt-otp i'), say = LIB.$(root, '[data-say]'), again = LIB.$(root, '[data-again]'), was = again.textContent;
  input.removeAttribute('maxlength');
  const draw = () => { const v = input.value = latin(input.value).replace(/\D/g, '').slice(0, 6), left = 6 - v.length;
    boxes.forEach((b, n) => { b.textContent = v[n] || ''; b.classList.toggle('is-full', n < v.length); b.classList.toggle('is-next', n === Math.min(v.length, 5)); });
    say.textContent = !left ? LIB.word(root, 'Checking the code...', 'جار التحقق من الرمز...') : LIB.word(root, left + (left > 1 ? ' numbers left' : ' number left'), left === 1 ? 'بقي رقم واحد' : left === 2 ? 'بقي رقمان' : `بقي ${left} أرقام`); };
  input.oninput = draw; input.onclick = () => input.setSelectionRange(6, 6); draw();
  again.onclick = () => { if (again.getAttribute('aria-disabled')) return; let s = 30; again.setAttribute('aria-disabled', true); const tick = () => { again.textContent = s ? LIB.word(root, `Sent. Again in ${s} s`, `أُرسل. مرة أخرى بعد ${s} ث`) : was; if (s--) setTimeout(tick, 1000); else again.removeAttribute('aria-disabled'); }; tick(); };
});
LIB.on('text-mention', root => {
  const t = LIB.$(root, 'textarea'), pop = LIB.$(root, '[data-people]'), all = LIB.$$(pop, '[role=option]');
  const typed = () => t.value.slice(0, t.selectionStart).match(/@([^\s@]*)$/);
  const mark = b => all.forEach(o => o.setAttribute('aria-selected', o === b));
  t.oninput = () => { const m = typed(); all.forEach(b => { b.hidden = !m || !LIB.$(b, '[data-n]').textContent.toLowerCase().includes(m[1].toLowerCase()); }); const on = all.filter(b => !b.hidden); pop.hidden = !on.length; mark(on[0]); };
  const pick = b => { const m = typed(), at = t.selectionStart, start = m ? at - m[0].length : at, name = '@' + LIB.$(b, '[data-n]').textContent + ' '; t.value = t.value.slice(0, start) + name + t.value.slice(at); pop.hidden = true; t.focus(); t.setSelectionRange(start + name.length, start + name.length); };
  all.forEach(b => { b.onclick = () => pick(b); b.onfocus = () => mark(b); }); t.setSelectionRange(t.value.length, t.value.length);
  t.onkeydown = e => { const on = all.filter(b => !b.hidden); if (pop.hidden || !on.length) return; if (e.key === 'ArrowDown') { e.preventDefault(); (on[1] || on[0]).focus(); } if (e.key === 'Enter') { e.preventDefault(); pick(on[0]); } if (e.key === 'Escape') pop.hidden = true; };
  pop.onkeydown = e => { if (e.key === 'Escape') { pop.hidden = true; t.focus(); } };
});
LIB.on('text-error', root => {
  const i = LIB.$(root, 'input'), ctl = LIB.$(root, '.ctl'), err = LIB.$(root, '.err'), ok = () => /^\S+@\S+\.\S+$/.test(i.value);
  const show = bad => { ctl.classList.toggle('is-bad', bad); ctl.classList.toggle('is-ok', !bad); err.hidden = !bad; i.setAttribute('aria-invalid', bad); LIB.$(ctl, '.ico').outerHTML = (bad ? LIB.ico('circle-alert') : LIB.ico('circle-check')).replace('"ico"', bad ? '"ico txt-bad"' : '"ico txt-okay"'); };
  i.oninput = () => { if (ok()) show(false); }; i.onchange = () => show(!ok());
});
LIB.on('text-ready', root => { const t = LIB.$(root, 'textarea'); LIB.$$(root, '.chip').forEach(c => { c.onclick = () => { t.value = c.dataset.text; }; }); t.oninput = () => LIB.$$(root, '.chip').forEach(c => c.setAttribute('aria-pressed', c.dataset.text === t.value)); });
