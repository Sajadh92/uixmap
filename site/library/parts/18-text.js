LIB.on('text-more', root => { const b = LIB.$(root, 'button'), p = LIB.$(root, '.tx-clamp'); b.onclick = () => { const open = p.classList.toggle('is-open'); b.setAttribute('aria-expanded', open); LIB.$(b, 'span').textContent = open ? LIB.word(b, 'Show less', 'أظهر أقل') : LIB.word(b, 'Read more', 'اقرأ المزيد'); }; });
LIB.on('text-footnote', root => LIB.$$(root, '[data-to]').forEach(a => { a.onclick = () => LIB.$(root, `[data-name="${a.dataset.to}"]`).focus(); }));
LIB.on('text-terms', root => {
  const box = LIB.$(root, '.tx-terms-body'), links = LIB.$$(root, '[data-to]'), part = a => LIB.$(root, `[data-name="${a.dataset.to}"]`);
  const mark = on => links.forEach(a => a === on ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  links.forEach(a => { a.onclick = () => { box.scrollTo({ top: part(a).offsetTop }); setTimeout(() => mark(a), 60); }; });
  box.onscroll = () => { const end = box.scrollTop + box.clientHeight >= box.scrollHeight - 2; box.classList.toggle('is-end', end); mark(end ? links.at(-1) : links.filter(a => part(a).offsetTop <= box.scrollTop + 40).at(-1)); };
});
