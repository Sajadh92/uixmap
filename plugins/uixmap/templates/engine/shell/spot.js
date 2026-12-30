/* UIX-Map spot: finds one part of the drawn page for "see it on the screen" and says where it is. It changes nothing but the scroll. */
(function () {
  'use strict';

  var now = null, waiting = 0;     /* {n, target} */

  /* A part is named with data-el="name" in the page, or with a selector that starts with . # or [ */
  function parts(target) {
    var found = [];
    try { found = Array.prototype.slice.call(document.body.querySelectorAll(/^[.#[]/.test(target) ? target : '[data-el="' + CSS.escape(target) + '"]')); } catch (error) { return []; }
    return found.filter(function (one) { var box = one.getBoundingClientRect(); return box.width > 1 && box.height > 1 && (!one.checkVisibility || one.checkVisibility({ opacityProperty: true, visibilityProperty: true })); });
  }
  function box(list) {
    var all = list.map(function (one) { return one.getBoundingClientRect(); }), end = function (key, pick) { return pick.apply(null, all.map(function (one) { return one[key]; })); };
    return { left: end('left', Math.min), top: end('top', Math.min), right: end('right', Math.max), bottom: end('bottom', Math.max) };
  }
  /* What is left of the part inside every box that cuts it, and inside the screen. */
  function seen(list) {
    var whole = box(list), at = { left: Math.max(0, whole.left), top: Math.max(0, whole.top), right: Math.min(document.documentElement.clientWidth, whole.right), bottom: Math.min(window.innerHeight, whole.bottom) };
    for (var node = list[0].parentElement; node && node !== document.body; node = node.parentElement) {
      var style = getComputedStyle(node), edge = node.getBoundingClientRect();
      if (style.overflowY !== 'visible') { at.top = Math.max(at.top, edge.top); at.bottom = Math.min(at.bottom, edge.bottom); }
      if (style.overflowX !== 'visible') { at.left = Math.max(at.left, edge.left); at.right = Math.min(at.right, edge.right); }
    }
    var w = Math.max(0, at.right - at.left), h = Math.max(0, at.bottom - at.top), size = (whole.right - whole.left) * (whole.bottom - whole.top);
    return w && h ? { x: at.left, y: at.top, w: w, h: h, part: Math.min(1, w * h / size) } : null;
  }
  function tell(scroll) {
    if (!now) return;
    var list = parts(now.target), rect = null;
    if (list.length) {
      rect = seen(list);
      if (scroll && (!rect || rect.part < 0.99)) { list[0].scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' }); rect = seen(list); }
    }
    window.parent.postMessage({ uix: 1, type: 'where', n: now.n, rect: rect }, '*');
  }
  function later() { clearTimeout(waiting); waiting = setTimeout(function () { tell(false); }, 30); }
  /* The page may still be drawing: a render comes just before the question. */
  window.addEventListener('message', function (event) {
    var message = event.data;
    if (event.source !== window.parent || !message || message.uix !== 1 || message.type !== 'where') return;
    now = message.n ? { n: message.n, target: String(message.target) } : null;
    if (now) requestAnimationFrame(function () { tell(true); });
  });
  document.addEventListener('scroll', later, true);
  window.addEventListener('resize', later);
})();
