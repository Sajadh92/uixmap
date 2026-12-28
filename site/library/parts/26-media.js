const {$, $$, on, word} = LIB;
const clock = s => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
// one player for every item: [data-player data-len data-at] with [data-play] [data-seek] [data-skip] [data-speed] [data-parts] inside
const player = root => {
  const box = $(root, '[data-player]'), len = +box.dataset.len, seek = $(box, '[data-seek]'), wave = $(box, '[data-wave]'), parts = $$(box, '[data-parts] [data-from]'), lines = $$(box, '.med-parts>i');
  let at = +box.dataset.at, speed = 1, beat = 0;
  if (wave) for (let i = 0; i < 34; i++) { const b = document.createElement('i'); b.style.setProperty('--h', 18 + Math.abs(Math.sin(i * 1.7) * Math.cos(i * .45)) * 80 + '%'); wave.append(b); }
  const put = (q, t) => { const e = $(box, q); if (e) e.textContent = t; };
  const draw = () => {
    if (seek) { seek.max = len; seek.value = at; seek.style.setProperty('--v', at / len * 100 + '%'); seek.setAttribute('aria-valuetext', word(root, `${clock(at)} of ${clock(len)}`, `${clock(at)} من ${clock(len)}`)); }
    put('[data-time]', clock(at) + ' / ' + clock(len)); put('[data-now]', clock(at)); put('[data-left]', clock(len - at));
    if (wave) [...wave.children].forEach((b, i, all) => b.classList.toggle('is-past', i / all.length < at / len));
    parts.forEach((p, i) => { const end = +(parts[i + 1]?.dataset.from || len), from = +p.dataset.from; p.setAttribute('aria-current', at >= from && at < end); lines[i]?.style.setProperty('--f', Math.max(0, Math.min(1, (at - from) / (end - from))) * 100 + '%'); });
  };
  const go = s => { at = Math.max(0, Math.min(len, s)); draw(); };
  const play = yes => { clearInterval(beat); if (yes && at >= len) at = 0; if (yes) beat = setInterval(() => { if (!root.isConnected) return clearInterval(beat); go(at + speed / 4); if (at >= len) play(false); }, 250); box.classList.toggle('is-playing', yes); $$(box, '[data-play]').forEach(b => b.setAttribute('aria-pressed', yes)); };
  $$(box, '[data-play]').forEach(b => { b.onclick = () => play(b.getAttribute('aria-pressed') !== 'true'); });
  if (seek) seek.oninput = () => go(+seek.value);
  $$(box, '[data-skip]').forEach(b => { b.onclick = () => go(at + +b.dataset.skip); }); parts.forEach(p => { p.onclick = () => go(+p.dataset.from); });
  const s = $(box, '[data-speed]'); if (s) s.onclick = () => { speed = { 1: 1.5, 1.5: 2, 2: 1 }[speed]; s.textContent = speed + 'x'; s.setAttribute('aria-label', word(s, 'Speed ', 'السرعة ') + speed + 'x'); };
  draw();
};
['sound-player', 'voice-note', 'video-chapters', 'sound-transcript'].forEach(i => on(i, player));
on('video-player', root => { player(root); const c = $(root, '[data-ccbtn]'), box = $(root, '[data-player]'); c.onclick = () => { const yes = c.getAttribute('aria-pressed') !== 'true'; c.setAttribute('aria-pressed', yes); $(root, '[data-cc]').hidden = !yes; }; $(root, '[data-full]').onclick = () => document.fullscreenElement ? document.exitFullscreen() : box.requestFullscreen?.(); });
on('video-poster', root => { $(root, '[data-watch]').onclick = () => { $(root, '[data-state]').textContent = word(root, 'Playing now', 'يعمل الآن'); $(root, '.med-round').innerHTML = LIB.ico('pause'); }; });
on('video-playlist', root => $$(root, '[data-to]').forEach(b => b.addEventListener('click', () => { $$(root, '.med-screen>.art').forEach(a => { a.hidden = a.dataset.art !== b.dataset.to; }); $(root, '[data-title]').textContent = $(b, '[data-name="t"]').textContent; })));
on('video-short', root => { const b = $(root, '[data-like]'); b.onclick = () => { const yes = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', yes); $(root, '[data-n]').textContent = LIB.num(1204 + yes); }; });
on('video-captions', root => { const cc = $(root, '[data-cc]'), pick = $(root, '[data-pick]'); $(root, '[data-on]').onchange = e => { cc.hidden = !e.target.checked; }; pick.onchange = () => $$(cc, '[data-lang]').forEach(s => { s.hidden = s.dataset.lang !== pick.value; }); pick.value = word(root, 'en', 'ar'); pick.onchange(); $(root, '[data-size]').oninput = e => cc.style.setProperty('--cc', e.target.value + 'px'); });
on('sound-record', root => {
  const b = $(root, '.med-rec__dot'), c = $(root, '[data-clock]'), w = $(root, '[data-word]'), after = $(root, '[data-after]'), hint = $(root, '[data-hint]'); let t = 0, beat = 0;
  const state = (rec, done) => { clearInterval(beat); b.setAttribute('aria-pressed', rec); after.hidden = !done; hint.hidden = done; w.textContent = rec ? word(b, 'Recording...', 'جار التسجيل...') : done ? word(b, 'Recorded', 'تم التسجيل') : word(b, 'Ready to record', 'جاهز للتسجيل'); };
  b.onclick = () => { if (b.getAttribute('aria-pressed') === 'true') return state(false, true); t = 0; c.textContent = '0:00'; state(true, false); beat = setInterval(() => { c.textContent = clock(++t); if (t >= 120 || !root.isConnected) state(false, true); }, 1000); };
  $(root, '[data-drop]').onclick = () => { c.textContent = '0:00'; state(false, false); b.focus(); };
});
