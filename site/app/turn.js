/* Two small things of every page of the site: the way from light to dark, and the way back to the top.
   TURN(from, change): the new theme comes out of the button that was pressed as a sheet of folded paper. It opens fold by fold, then lies flat
   and is the page. change() is what turns the theme. Without motion, or in a browser that cannot do it, the theme changes at once. */
window.TURN = (() => {
  const calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches, root = document.documentElement;
  let sheet;
  // the sheet at one moment: how wide and how far down it is open, and how deep its folds still are. Always as many corners, so that it can move
  const cut = (x, y, W, H, wide, down, deep, folds) => {
    const left = x + (-12 - x) * wide, right = x + (W + 12 - x) * wide, top = y + (-12 - y) * wide, end = y + (H + 12 - y) * down, up = [], low = [];
    for (let n = 0; n <= folds; n++) { const at = (left + (right - left) * n / folds).toFixed(1), d = n % 2 ? deep : 0; up.push(`${at}px ${(top + d).toFixed(1)}px`); low.unshift(`${at}px ${(end - d).toFixed(1)}px`); }
    return `polygon(${[...up, ...low].join()})`;
  };
  return (from, change) => {
    if (!document.startViewTransition || calm() || !from || document.hidden) return change();
    const r = from.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, W = innerWidth, H = innerHeight, folds = W < 700 ? 4 : 8;
    sheet?.remove(); sheet = document.createElement('div'); sheet.className = 'turn-sheet'; sheet.style.setProperty('--fold', 100 / folds + '%');
    const mine = sheet, move = document.startViewTransition(() => { change(); document.body.append(mine); });
    move.ready.then(() => {
      const way = [cut(x, y, W, H, .01, .01, 0, folds), cut(x, y, W, H, .55, .3, 46, folds), cut(x, y, W, H, 1, .8, 60, folds), cut(x, y, W, H, 1, 1.02, 0, folds)], how = { duration: 820, easing: 'cubic-bezier(.45,.15,.3,1)', fill: 'both' };
      for (const one of ['root', 'sheet']) root.animate({ clipPath: way, offset: [0, .38, .72, 1] }, { ...how, pseudoElement: `::view-transition-new(${one})` });
      root.animate({ opacity: [1, 1, .6, 0], offset: [0, .38, .72, 1] }, { ...how, pseudoElement: '::view-transition-new(sheet)' });
    }).catch(() => {});
    move.finished.finally(() => mine.remove());
  };
})();
addEventListener('DOMContentLoaded', () => {
  const up = document.createElement('button'), name = () => { const text = document.documentElement.lang === 'ar' ? 'إلى الأعلى' : 'Back to the top'; if (up.ariaLabel !== text) up.ariaLabel = up.title = text; };
  up.type = 'button'; up.className = 'to-top'; up.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 7-7 7 7"/><path d="M12 19V5"/></svg>';
  const see = () => { const on = scrollY > innerHeight * .9, foot = document.querySelector('.end,.hm-foot')?.getBoundingClientRect().top ?? innerHeight; if (on) name(); up.inert = !on; up.classList.toggle('is-on', on); up.style.setProperty('--foot', Math.max(0, innerHeight - foot) + 'px'); };   // it stands above the footer
  up.addEventListener('click', () => { scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth' }); document.querySelector('.logo,.g-logo')?.focus({ preventScroll: true, focusVisible: false }); });
  addEventListener('scroll', see, { passive: true }); addEventListener('resize', see); document.body.append(up); see();
});
