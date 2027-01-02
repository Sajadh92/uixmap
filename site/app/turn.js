/* Two small things of every page of the site: the way from light to dark, and the way back to the top.
   TURN(from, change): a sheet of folded paper comes out of the button that was pressed, opens over the window, and goes on down. The new theme lies
   behind it. The sheet moves from the first frame after the press, and change(), which turns the theme, runs while the sheet covers everything:
   however long a page needs for its new colours, nobody waits for a movement. Without motion the theme changes at once. */
window.TURN = (() => {
  let busy = false;
  // the sheet at one moment: its left, right, top and lower edge, and how deep its folds are. Always as many corners, so that it can move
  const cut = (left, right, top, low, deep, folds) => {
    const up = [], down = [];
    for (let n = 0; n <= folds; n++) { const at = (left + (right - left) * n / folds).toFixed(1), d = n % 2 ? deep : 0; up.push(`${at}px ${(top + d).toFixed(1)}px`); down.unshift(`${at}px ${(low - d).toFixed(1)}px`); }
    return `polygon(${[...up, ...down].join()})`;
  };
  return (from, change) => {
    if (busy || !from || document.hidden || !Element.prototype.animate || matchMedia('(prefers-reduced-motion:reduce)').matches) return change()?.();
    busy = true;
    const r = from.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, W = innerWidth, H = innerHeight, folds = W < 700 ? 4 : 8, D = W < 700 ? 34 : 56, sheet = document.createElement('div');
    sheet.className = 'turn-sheet'; sheet.style.setProperty('--fold', 100 / folds + '%'); document.body.append(sheet);
    const over = cut(-12, W + 12, -D - 12, H + D + 12, D, folds), end = () => { sheet.remove(); busy = false; };
    const open = sheet.animate({ clipPath: [cut(x - 22, x + 22, y - 22, y + 22, 8, folds), cut(x * .4, x + (W - x) * .6, y * .3, y + (H - y) * .38, D, folds), over], offset: [0, .45, 1] }, { duration: 360, easing: 'cubic-bezier(.3,.3,.5,1)', fill: 'both' });
    open.finished.then(() => {
      let after; try { after = change(); } catch (e) { end(); throw e; }
      requestAnimationFrame(() => requestAnimationFrame(() => {      // the new colours are painted behind the sheet before it goes on
        sheet.animate({ clipPath: [over, cut(-12, W + 12, H + 12, H + D + 24, D, folds)] }, { duration: 460, easing: 'cubic-bezier(.5,0,.3,1)', fill: 'both' }).finished.finally(() => { end(); after?.(); });
      }));
    }, () => { change()?.(); end(); });
  };
})();
addEventListener('DOMContentLoaded', () => {
  const up = document.createElement('button'), name = () => { const text = document.documentElement.lang === 'ar' ? 'إلى الأعلى' : 'Back to the top'; if (up.ariaLabel !== text) up.ariaLabel = up.title = text; };
  up.type = 'button'; up.className = 'to-top'; up.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 7-7 7 7"/><path d="M12 19V5"/></svg>';
  const see = () => { const on = scrollY > innerHeight * .9, foot = document.querySelector('.end,.hm-foot')?.getBoundingClientRect().top ?? innerHeight; if (on) name(); up.inert = !on; up.classList.toggle('is-on', on); up.style.setProperty('--foot', Math.max(0, innerHeight - foot) + 'px'); };   // it stands above the footer
  up.addEventListener('click', () => { scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth' }); document.querySelector('.logo,.g-logo')?.focus({ preventScroll: true, focusVisible: false }); });
  addEventListener('scroll', see, { passive: true }); addEventListener('resize', see); document.body.append(up); see();
});
