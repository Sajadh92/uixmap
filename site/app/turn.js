/* Two small things of every page of the site: the way from light to dark, and the way back to the top.
   TURN(from, change): the page in its new colours opens round from the button that was pressed and grows over the page in its old colours. Its edge
   is soft, so one theme runs into the other. There is nothing between the two: no third colour and no cover. change() turns the theme, and may give
   back what is to be done when the way is over. Without motion, or in a browser that cannot do it, the theme changes at once. */
window.TURN = (from, change) => {
  if (!document.startViewTransition || !from || document.hidden || matchMedia('(prefers-reduced-motion:reduce)').matches) return change()?.();
  const r = from.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, full = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y)) / .86;
  const round = s => ({ maskSize: `${(2 * s).toFixed(1)}px ${(2 * s).toFixed(1)}px`, maskPosition: `${(x - s).toFixed(1)}px ${(y - s).toFixed(1)}px` });
  let after;
  const way = document.startViewTransition(() => { after = change(); });
  way.ready.then(() => document.documentElement.animate([round(30), round(full)], { duration: 640, easing: 'cubic-bezier(.45,.05,.35,1)', fill: 'both', pseudoElement: '::view-transition-new(root)' })).catch(() => {});
  way.finished.finally(() => after?.());
};
addEventListener('DOMContentLoaded', () => {
  const up = document.createElement('button'), name = () => { const text = document.documentElement.lang === 'ar' ? 'إلى الأعلى' : 'Back to the top'; if (up.ariaLabel !== text) up.ariaLabel = up.title = text; };
  up.type = 'button'; up.className = 'to-top'; up.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 7-7 7 7"/><path d="M12 19V5"/></svg>';
  const see = () => { const on = scrollY > innerHeight * .9, foot = document.querySelector('.end,.hm-foot')?.getBoundingClientRect().top ?? innerHeight; if (on) name(); up.inert = !on; up.classList.toggle('is-on', on); up.style.setProperty('--foot', Math.max(0, innerHeight - foot) + 'px'); };   // it stands above the footer
  up.addEventListener('click', () => { scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth' }); document.querySelector('.logo,.g-logo')?.focus({ preventScroll: true, focusVisible: false }); });
  addEventListener('scroll', see, { passive: true }); addEventListener('resize', see); document.body.append(up); see();
});
