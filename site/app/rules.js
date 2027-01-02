/* The filters of the rules. Without this script the page is the whole list, and the sheet leads to each subject. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], W = JSON.parse($('#words').dataset.words), root = document.documentElement;
  root.classList.add('js');
  // one form for the letters that people write in more than one way
  const plain = t => t.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f\u064b-\u065f\u0670\u0640]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/colou?r/g, 'colour').replace(/[’']/g, "'");
  const rules = $$('.rule').map(n => ({ n, id: n.id, s: n.closest('.subject').dataset.s, l: n.dataset.l.split(' '), p: n.dataset.p.split(' '), f: n.dataset.f.split(' '), text: plain(n.id + ' ' + n.textContent) }));
  const places = $$('.place'), sets = $$('.set'), subjects = $$('.subject'), q = $('#q'), part = $('#part'), fits = $('#fits'), bar = $('.bar'), atlas = $('.atlas');
  const S = { q: '', s: [], l: [], p: '', f: '' }, ways = { s: 'one', l: 'one' };
  try { Object.assign(ways, JSON.parse(localStorage.getItem('uixmap.ways'))); } catch { /* a private window */ }
  const url = new URLSearchParams(location.search), known = (list, all) => (list || '').split(',').filter(v => all.includes(v));
  S.q = url.get('q') || ''; S.s = known(url.get('s'), places.map(p => p.dataset.s)); S.l = known(url.get('l'), sets.map(b => b.dataset.l).filter(Boolean));
  for (const [k, box] of [['p', part], ['f', fits]]) S[k] = [...box.options].some(o => o.value === url.get(k)) ? url.get(k) : '';
  if (S.s.length > 1) ways.s = 'many'; if (S.l.length > 1) ways.l = 'many';
  const passes = (r, words, but) => (but === 's' || !S.s.length || S.s.includes(r.s)) && (but === 'l' || !S.l.length || S.l.some(l => r.l.includes(l))) && (!S.p || r.p.includes(S.p)) && (!S.f || r.f.includes(S.f)) && words.every(x => r.text.includes(x));
  const light = words => {                                   // the found words, marked without touching the text
    if (!window.Highlight || !CSS.highlights) return;
    CSS.highlights.delete('found'); if (!words.length || words.join('').length < 2) return;
    const ranges = [];
    for (const r of rules) if (!r.n.hidden) for (const p of r.n.querySelectorAll('p')) for (const t of p.childNodes) {
      if (t.nodeType !== 3) continue;
      const text = [...t.data].map(c => plain(c)[0] || '\u200b').join(''); if (text.length !== t.data.length) continue;
      for (const x of words) for (let at = text.indexOf(x); at > -1 && ranges.length < 3000; at = text.indexOf(x, at + x.length)) { const g = new Range(); g.setStart(t, at); g.setEnd(t, at + x.length); ranges.push(g); }
    }
    CSS.highlights.set('found', new Highlight(...ranges));
  };
  const count = n => n === 1 ? W.one : n === 2 && W.two ? W.two : (n % 100 > 2 && n % 100 < 11 ? W.few : W.many).replace('{n}', n);
  function show(quiet) {
    const words = plain(S.q).split(/\s+/).filter(Boolean), bySubject = {}, byLevel = {}; let n = 0, every = 0;
    for (const r of rules) {
      const on = passes(r, words); r.n.hidden = !on; n += on;
      if (passes(r, words, 's')) bySubject[r.s] = (bySubject[r.s] || 0) + 1;
      if (passes(r, words, 'l')) { every++; r.l.forEach(l => byLevel[l] = (byLevel[l] || 0) + 1); }
    }
    for (const p of places) { const c = bySubject[p.dataset.s] || 0; p.firstElementChild.textContent = c; p.toggleAttribute('data-none', !c); p.setAttribute('aria-pressed', S.s.includes(p.dataset.s)); }
    for (const b of sets) { const l = b.dataset.l, c = l ? byLevel[l] || 0 : every, on = l ? S.l.includes(l) : !S.l.length; b.querySelector('.num').textContent = c; b.toggleAttribute('data-none', !c); b.setAttribute('aria-pressed', on); }
    for (const d of subjects) { const c = d.querySelectorAll('.rule:not([hidden])').length; d.hidden = !c; d.querySelector('summary .num').textContent = c; }
    for (const [box, v] of [[part, S.p], [fits, S.f]]) { box.value = v; box.toggleAttribute('data-on', !!v); }
    if (q.value !== S.q) q.value = S.q;
    for (const k of ['s', 'l']) $$(`.way[data-way=${k}] button`).forEach(b => b.setAttribute('aria-pressed', b.value === ways[k]));
    const label = { s: v => $(`.place[data-s="${v}"] span`).textContent, l: v => $(`.set[data-l="${v}"]`).firstChild.textContent, p: v => part.selectedOptions[0].textContent, f: v => fits.selectedOptions[0].textContent };
    const chosen = [...S.s.map(v => ['s', v]), ...S.l.map(v => ['l', v]), ...(S.p ? [['p', S.p]] : []), ...(S.f ? [['f', S.f]] : [])], any = chosen.length || S.q;
    $('#n').textContent = any ? W.of.replace('{a}', n).replace('{b}', rules.length) : count(rules.length);
    $('#chips').replaceChildren(...chosen.map(([k, v]) => { const b = document.createElement('button'); b.className = 'chip'; b.type = 'button'; b.dataset.k = k; b.dataset.v = v; b.append(label[k](v)); b.insertAdjacentHTML('beforeend', $('#x').innerHTML); b.setAttribute('aria-label', W.remove + ' ' + label[k](v)); return b; }));
    $('#clear').hidden = !any; $('.none').hidden = !!n; $('#fold').hidden = !n;
    const inside = S.l.length + !!S.p + !!S.f, badge = $('.more b'); badge.hidden = !inside; badge.textContent = inside;
    light(words);
    const to = new URLSearchParams(); if (S.q) to.set('q', S.q); for (const k of ['s', 'l']) if (S[k].length) to.set(k, S[k].join(',')); for (const k of ['p', 'f']) if (S[k]) to.set(k, S[k]);
    const search = to.size ? '?' + to.toString().replaceAll('%2C', ',').replaceAll('%3A', ':') : '';
    if (!quiet) try { history.replaceState(null, '', location.pathname + search); } catch { /* too many in a short time */ }
    const other = $('.lang'); other.href = other.href.split(/[?#]/)[0] + search.replace(/([?&])q=[^&]*&?/, '$1').replace(/[?&]$/, '');
  }
  const toTop = () => { const y = bar.offsetTop; if (scrollY > y) scrollTo({ top: y }); };   // a new choice starts at its first rule
  const take = (k, v) => { S[k] = !v ? [] : S[k].includes(v) ? S[k].filter(x => x !== v) : ways[k] === 'one' ? [v] : [...S[k], v]; };
  const clear = () => { Object.assign(S, { q: '', s: [], l: [], p: '', f: '' }); show(); };
  const openAll = on => subjects.forEach(d => { d.open = on; });
  const folded = () => { const all = subjects.filter(d => !d.hidden).every(d => !d.open); $('#fold').dataset.to = all ? 'open' : 'shut'; $('#fold span:last-child').textContent = all ? W.open : W.shut; };
  places.forEach(p => { p.setAttribute('role', 'button'); p.removeAttribute('href'); p.tabIndex = 0; });
  document.addEventListener('click', e => {
    const t = e.target.closest('.place,.set,.chip,.way button,#clear,.again,#fold,.wipe,.more,.unfold'); if (!t) return;
    if (t.matches('.place')) { take('s', t.dataset.s); openAll(true); show(); }
    else if (t.matches('.set')) { take('l', t.dataset.l); show(); toTop(); }
    else if (t.matches('.chip')) { const { k, v } = t.dataset, at = [...t.parentNode.children].indexOf(t); S[k] = Array.isArray(S[k]) ? S[k].filter(x => x !== v) : ''; show(); ($('#chips').children[at] || $('#chips').lastElementChild || q).focus({ preventScroll: true }); }
    else if (t.matches('.way button')) { const k = t.parentNode.dataset.way; ways[k] = t.value; if (t.value === 'one') S[k] = S[k].slice(-1); try { localStorage.setItem('uixmap.ways', JSON.stringify(ways)); } catch { /* this visit only */ } show(); }
    else if (t.matches('#clear,.again')) { clear(); q.focus({ preventScroll: true }); }
    else if (t.matches('#fold')) { openAll(t.dataset.to === 'open'); folded(); toTop(); }
    else if (t.matches('.wipe')) { S.q = ''; show(); q.focus(); }
    else if (t.matches('.more')) { const on = bar.toggleAttribute('data-open'); t.setAttribute('aria-expanded', on); }
    else { const on = atlas.toggleAttribute('data-folded'); t.setAttribute('aria-expanded', !on); t.querySelector('span:last-child').textContent = on ? W.unfold : W.refold; }
  });
  document.addEventListener('keydown', e => {
    if (e.target.matches('.place') && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); e.target.click(); }
    else if (e.key === '/' && !e.target.closest('input,select,textarea') && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); q.focus(); q.select(); }
    else if (e.key === 'Escape' && e.target === q && S.q) { S.q = ''; show(); }
    else if (e.key === 'Escape' && bar.hasAttribute('data-open')) { bar.removeAttribute('data-open'); $('.more').setAttribute('aria-expanded', false); $('.more').focus(); }
  });
  let soon; q.addEventListener('input', () => { clearTimeout(soon); soon = setTimeout(() => { S.q = q.value.trim(); openAll(true); show(); toTop(); }, 120); });
  part.addEventListener('change', () => { S.p = part.value; show(); toTop(); }); fits.addEventListener('change', () => { S.f = fits.value; show(); toTop(); });
  subjects.forEach(d => d.addEventListener('toggle', folded));
  new ResizeObserver(() => root.style.setProperty('--bar', (bar.hasAttribute('data-open') ? $('.find').offsetHeight + 26 : bar.offsetHeight) + 'px')).observe(bar);
  // a link to one rule shows it, whatever was filtered before
  const aim = () => { const r = /^#[A-Z]{2}\d+$/.test(location.hash) && $(location.hash); if (!r) return; if (r.hidden) { const h = location.hash; clear(); history.replaceState(null, '', location.pathname + h); } r.closest('details').open = true; requestAnimationFrame(() => r.scrollIntoView({ block: 'start' })); };
  addEventListener('hashchange', aim);
  bar.hidden = false; $('.seen').hidden = false; show(true); folded(); aim();
})();
