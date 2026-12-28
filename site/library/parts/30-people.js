const {$, $$, on, num, word} = LIB;
const bubble = (list, text, me) => { const li = document.createElement('li'), box = document.createElement('div'), p = document.createElement('p'); li.className = 'ppl-msg' + (me ? ' is-me' : ''); p.className = 'ppl-bub'; p.dir = 'auto'; p.textContent = text; box.append(p); li.append(box); list.append(li); };
const react = root => $$(root, '[data-react]').forEach(b => { const base = +b.dataset.react - (b.getAttribute('aria-pressed') === 'true'); b.onclick = () => { const yes = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', yes); $(b, '[data-n]').textContent = num(base + yes); }; });
on('people-reactions', react); on('people-post', react);
on('people-write', root => {
  const f = $(root, 'form'), t = $(f, 'textarea'), b = $(f, 'button:not([type])');
  t.oninput = () => { b.disabled = !t.value.trim(); }; t.onkeydown = e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !b.disabled) f.requestSubmit(); };
  f.onsubmit = e => { e.preventDefault(); if (!t.value.trim()) return; bubble($(root, '[data-out]'), t.value.trim(), true); t.value = ''; b.disabled = true; t.focus(); };
});
on('people-follow', root => { const b = $(root, '[data-follow]'); b.onclick = () => { const yes = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', yes); b.classList.toggle('btn--main', !yes); b.innerHTML = yes ? LIB.ico('check') + word(b, 'Following', 'تتابعها') : word(b, 'Follow', 'تابع'); $(root, '[data-n]').textContent = num(2310 + yes); }; });
on('people-poll', root => { const all = $$(root, 'label'); root.addEventListener('change', () => { const v = all.map(l => +l.dataset.votes + $(l, 'input').checked), sum = v.reduce((a, b) => a + b); all.forEach((l, i) => { const p = Math.round(v[i] / sum * 100) + '%', n = $(l, 'b'); l.style.setProperty('--v', p); n.hidden = false; n.textContent = p; }); $(root, '[data-sum]').textContent = word(root, `${sum} answers, thank you`, `${sum} جوابا، شكرا لك`); }); });
on('people-call', root => {
  const c = $(root, '[data-clock]'), end = $(root, '[data-end]'); let s = 768;
  const beat = setInterval(() => { if (!root.isConnected) return clearInterval(beat); s++; c.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }, 1000);
  end.onclick = () => { clearInterval(beat); end.disabled = true; end.textContent = word(end, 'Call ended', 'انتهت المكالمة'); $$(root, '.btn--icon').forEach(b => { b.disabled = true; }); };
});
on('people-support', root => {
  const out = $(root, '[data-out]'), f = $(root, 'form'), i = $(f, 'input'), quick = $(root, '[data-quick]');
  const talk = (q, a) => { bubble(out, q, true); quick.hidden = true; setTimeout(() => bubble(out, a), 700); };
  $$(root, '[data-a]').forEach(b => { b.onclick = () => talk(b.textContent, b.dataset.a); });
  f.onsubmit = e => { e.preventDefault(); if (i.value.trim()) talk(i.value.trim(), word(root, 'Thank you, I am looking.', 'شكرا، سأنظر في الأمر.')); i.value = ''; };
});
