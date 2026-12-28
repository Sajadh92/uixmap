LIB.on('message-toast-undo', root => {
  const again = LIB.$(root, '.ms-again'), toast = LIB.$(root, '.ms-toast');
  again.onclick = () => { toast.hidden = false; LIB.$(root, '.ms-undo').focus(); };
  LIB.$(root, '.ms-undo').onclick = () => { toast.hidden = true; LIB.say(root, LIB.word(root, 'The order is back', 'عاد الطلب')); again.focus(); };
  LIB.$(root, '.ms-time').onanimationend = () => { if (!matchMedia('(prefers-reduced-motion:reduce)').matches) toast.hidden = true; };
});
LIB.on('message-toasts', root => { const b = LIB.$(root, '.btn'); b.onclick = () => { const open = LIB.$(root, '.ms-pile').classList.toggle('is-open'); b.setAttribute('aria-expanded', open); b.textContent = open ? LIB.word(b, 'Show less', 'أظهر أقل') : LIB.word(b, 'Show all 3', 'أظهر الثلاثة'); }; });
LIB.on('message-centre', root => {
  const count = LIB.$(root, '[data-name=count]'), read = a => { a.classList.remove('is-new'); LIB.$(a, '.ms-dot')?.remove(); const n = LIB.$$(root, '.is-new').length; count.textContent = n; count.hidden = !n; };
  LIB.$$(root, '.item').forEach(a => { a.onclick = e => { e.preventDefault(); read(a); }; });
  LIB.$(root, '[data-name=all]').onclick = () => { LIB.$$(root, '.is-new').forEach(read); LIB.say(root, LIB.word(root, 'All are read', 'كلها مقروءة')); };
});
LIB.on('message-field-error', root => { const i = LIB.$(root, 'input'), e = LIB.$(root, '.err'), c = LIB.$(root, '.ctl'), digits = () => i.value.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/\D/g, '').length;
  const show = () => { const n = digits(), bad = n !== 11; c.classList.toggle('is-bad', bad); c.classList.toggle('is-ok', !bad); i.setAttribute('aria-invalid', bad); e.hidden = !bad; LIB.$(e, 'span').textContent = LIB.word(e, `The number needs 11 digits. This one has ${n}.`, `يحتاج الرقم إلى 11 رقما. وهذا فيه ${n}.`); };
  i.oninput = () => digits() === 11 && show(); i.onblur = show; });
LIB.on('message-form-errors', root => LIB.$$(root, '[data-to]').forEach(a => { a.onclick = () => LIB.$(root, `[data-name="${a.dataset.to}"]`).focus(); }));
LIB.on('message-offline', root => { const b = LIB.$(root, '.btn'), was = b.textContent; b.onclick = () => { if (b.getAttribute('aria-disabled')) return; b.setAttribute('aria-disabled', true); b.textContent = LIB.word(b, 'Trying...', 'نحاول...'); setTimeout(() => { b.removeAttribute('aria-disabled'); b.textContent = was; LIB.$(root, '[data-name=text]').textContent = LIB.word(b, 'Still no connection. What you typed is kept.', 'ما زال الاتصال مقطوعا. وما كتبته محفوظ.'); }, 1500); }; });
LIB.on('message-session', root => { const t = LIB.$(root, '[data-name=time]'); let left = 120; setInterval(() => { if (left && t.isConnected) t.textContent = Math.floor(--left / 60) + ':' + String(left % 60).padStart(2, '0'); }, 1000); LIB.$(root, '[data-name=stay]').onclick = () => { left = 120; t.textContent = '2:00'; LIB.say(root, LIB.word(root, 'You stay signed in', 'بقيت داخل الحساب')); }; });
