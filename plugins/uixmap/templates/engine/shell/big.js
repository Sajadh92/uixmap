/* UIX-Map big view: one device fills the window. It is the same frame, only larger, so what was typed, opened and scrolled in the design stays.
   The header with every choice of the board stays above it, and one button hides it. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var look = window.UIXLOOK, el = look.el, icon = look.icon;
  var STEPS = [50, 75, 100, 125, 150, 200], LEAST = 0.1, MOST = 4;
  var WORDS = {
    en: { tools: 'Expanded view', board: 'Board', of: '{n} of {m}', prev: 'Previous board', next: 'Next board', none: 'This is the last one', zoom: 'Zoom', fit: 'Fit', out: 'Zoom out', in: 'Zoom in', real: '100% is the real size', hand: 'Move the design by hand. Holding Space does the same', bare: 'Hide the choices', full: 'Show the choices',
      close: 'Leave the expanded view', device: 'Device', here: 'This phone', points: 'Points', pointsT: 'Points of the explanation. Choose one to see it on the screen', shut: 'Close the list' },
    ar: { tools: 'العرض الموسّع', board: 'اللوحة', of: '{n} من {m}', prev: 'اللوحة السابقة', next: 'اللوحة التالية', none: 'لا لوحة بعدها', zoom: 'التكبير', fit: 'ملائم', out: 'صغّر', in: 'كبّر', real: 'الحجم الحقيقي هو 100%', hand: 'حرّك التصميم باليد. الضغط المستمر على المسافة يفعل الشيء نفسه', bare: 'أخفِ الاختيارات', full: 'أظهر الاختيارات',
      close: 'اخرج من العرض الموسّع', device: 'الجهاز', here: 'هذا الهاتف', points: 'النقاط', pointsT: 'نقاط الشرح. اختر نقطة لتراها على الشاشة', shut: 'أغلق القائمة' }
  };
  var on = '', zoom = 'fit', bare = false, hand = false, space = false, list = false, kept = null, late = 0;   /* on: the id of the device. kept: how the page was before. */
  function host() { return window.UIXHOST; }
  function w(key) { return (WORDS[document.documentElement.lang] || WORDS.en)[key]; }
  function small() { return window.innerWidth <= 640; }
  function section() { return on && host().frames()[on] ? host().frames()[on].section : null; }

  /* ---------------------------------------------------------------- size and place */

  /* On a phone the phone in the hand is the frame: the design gets the whole glass, with nothing drawn around it. */
  function inHand(device) { return small() && zoom === 'fit' && ['ios', 'android'].indexOf(window.UIXDEVICES.kindOf(device)) !== -1; }
  function high(device) {
    var kind = window.UIXDEVICES.kindOf(device);
    return device.h + 2 * host().EDGE[kind] + (kind === 'desk' || kind === 'tv' ? 20 : 0);
  }
  function place() {
    var bar = $('uix-big'), box = section(), wb = $('wb');
    if (!box) return;
    var top = bare ? 0 : wb.getBoundingClientRect().height;
    bar.style.insetBlockStart = top + 'px';
    box.style.setProperty('--_top', top + bar.offsetHeight + 'px');
  }
  function fit() {
    var box = section(), frame = host().frames()[on];
    if (!box) return false;
    place();
    var device = frame.device = host().real(host().device(on)), room = { w: box.clientWidth, h: window.innerHeight - parseFloat(box.style.getPropertyValue('--_top')) }, space = 24, z = zoom;
    var bareGlass = inHand(device);
    box.toggleAttribute('data-hand', bareGlass);
    if (bareGlass) {
      z = 1;
      frame.device = device = Object.assign({}, device, { w: room.w, h: Math.round(room.h), model: w('here'), room: Object.assign({}, device.room, { top: 0, end: 0, left: 0, right: 0, keys: 0, w: room.w, h: Math.round(room.h), kind: '' }) });
    } else if (z === 'fit') z = Math.min(2, (room.w - 2 * space) / host().widthOf(device), (room.h - 2 * space) / high(device));
    z = Math.max(LEAST, Math.min(MOST, z));
    /* The point in the middle stays in the middle. */
    var old = frame.scale || z, mid = [box.scrollLeft + box.clientWidth / 2, box.scrollTop + box.clientHeight / 2], full = [box.scrollWidth, box.scrollHeight];
    frame.scale = z;
    box.style.setProperty('--_z', z);
    box.toggleAttribute('data-monitor', host().isMonitor(device));
    host().lay(frame.iframe, frame.shell, device, z);
    if (Math.abs(old - z) > 0.0001) { box.scrollLeft = mid[0] / full[0] * box.scrollWidth - box.clientWidth / 2; box.scrollTop = mid[1] / full[1] * box.scrollHeight - box.clientHeight / 2; }
    said();
    host().placeSpot();
    return true;
  }
  function percent() { return Math.round((host().frames()[on] || { scale: 1 }).scale * 100); }
  function said() {
    var now = $('uix-big').querySelector('.uix-now');
    if (now) now.textContent = percent() + '%';
    Array.prototype.forEach.call($('uix-big').querySelectorAll('[data-zoom]'), function (one) { one.setAttribute('aria-pressed', String(one.dataset.zoom === String(zoom === 'fit' ? 'fit' : Math.round(zoom * 100)))); });
  }
  function to(value) { zoom = value; fit(); }
  /* One step of the buttons goes to the next size of the row, from wherever the zoom is. */
  function step(way) {
    var now = percent(), row = [25].concat(STEPS, [300, 400]), next = way > 0 ? row.filter(function (one) { return one > now + 1; })[0] : row.filter(function (one) { return one < now - 1; }).pop();
    if (next) to(next / 100);
  }

  /* ---------------------------------------------------------------- the row of tools */

  function boards() {
    return ((host().data.nav || {}).boards || []).filter(function (one) { return one.current || one.kind === 'screens' && one.file && host().statusOf(one).effective !== 'todo' && host().statusOf(one).effective !== 'retired'; });
  }
  function group(label, name, parts) { return el('div', { class: 'grp', role: 'group', 'aria-label': label, 'data-part': name }, [el('span', { 'aria-hidden': 'true', text: label }), el('div', { class: 'seg' }, parts)]); }
  function tool(name, sign, label, pressed) { return el('button', { type: 'button', 'data-big': name, 'data-k': 'big', 'data-v': name, title: label, 'aria-label': label, 'aria-pressed': pressed === undefined ? null : String(pressed) }, [icon(sign)]); }
  function draw() {
    var bar = $('uix-big'), html = document.documentElement;
    html.toggleAttribute('data-big', Boolean(on));
    html.toggleAttribute('data-bare', Boolean(on && bare));
    bar.hidden = !on;
    if (!on) { bar.replaceChildren(); return; }
    bar.setAttribute('aria-label', w('tools'));
    var row = boards(), at = row.map(function (one) { return Boolean(one.current); }).indexOf(true), hop = function (one, sign, label) {
      return one ? el('a', { href: with_(one.file), title: label + ': ' + one.step + ' ' + one.title, 'aria-label': label + ': ' + one.step + ' ' + one.title }, [sign ? icon(sign) : el('span', { class: 'uix-flip' }, [icon('next')])])
        : el('button', { type: 'button', disabled: true, title: w('none'), 'aria-label': label }, [sign ? icon(sign) : el('span', { class: 'uix-flip' }, [icon('next')])]);
    };
    var points = window.UIXSPEC.points(), device = host().device(on);
    host().refocus(function () {
      bar.replaceChildren.apply(bar, [
        group(w('board'), 'board', [hop(row[at - 1], '', w('prev')), el('b', { class: 'uix-num', text: w('of').replace('{n}', at + 1).replace('{m}', row.length) }), hop(row[at + 1], 'next', w('next'))]),
        group(w('device'), 'device', host().tools(host().real(device))),
        group(w('zoom'), 'zoom', [tool('out', 'less', w('out'))].concat(el('b', { class: 'uix-num uix-now', role: 'status', title: w('real') }), tool('in', 'more', w('in')), el('button', { type: 'button', 'data-zoom': 'fit', 'data-k': 'zoom', 'data-v': 'fit', text: w('fit') }),
          STEPS.map(function (one) { return el('button', { type: 'button', 'data-zoom': one, 'data-k': 'zoom', 'data-v': one, text: one + '%' }); }), tool('hand', 'hand', w('hand'), hand))),
        points.length ? el('button', { type: 'button', class: 'uix-side', id: 'uix-points', 'data-big': 'points', 'aria-expanded': String(list), 'aria-controls': 'uix-ways', title: w('pointsT') }, [icon('eye'), el('span', {}, [w('points') + ' ', el('small', { text: points.length })])]) : null,
        el('div', { class: 'uix-end' }, [el('button', { type: 'button', class: 'uix-side', 'data-big': 'bare', 'data-k': 'big', 'data-v': 'bare', 'aria-pressed': String(bare), title: bare ? w('full') : w('bare'), 'aria-label': bare ? w('full') : w('bare') }, [icon(bare ? 'down' : 'up'), el('span', { text: bare ? w('full') : w('bare') })]),
          el('button', { type: 'button', class: 'uix-side uix-out-x', id: 'uix-big-x', 'data-big': 'leave', title: w('close'), 'aria-label': w('close') }, [icon('close')])]),
        list ? el('div', { class: 'uix-ways', id: 'uix-ways' }, points.map(function (one, n) { return el('button', { type: 'button', 'data-point': n }, [el('i', { dir: 'ltr', text: one.code }), el('b', { dir: 'auto', text: one.title })]); })) : null].filter(Boolean));
    });
    var box = section();
    if (box) box.toggleAttribute('data-grab', hand || space);
    said();
  }
  /* The next board opens in the same view and on the same device. */
  function with_(file) { return file + (file.indexOf('#') === -1 ? '#' : '&') + 'big=' + encodeURIComponent(on); }

  /* ---------------------------------------------------------------- in and out */

  function mark(id) {
    Object.keys(host().frames()).forEach(function (one) { var box = host().frames()[one].section; if (box) box.toggleAttribute('data-big', one === id); });
  }
  function aside(off) { ['uix-head', 'uix-banner', 'uix-note', 'spec', 'uix-foot'].forEach(function (id) { var one = $(id); if (one) one.inert = off; }); }
  function tell(value) { Object.keys(host().frames()).forEach(function (id) { host().frames()[id].iframe.contentWindow.postMessage({ uix: 1, type: 'big', on: value }, '*'); }); }
  function note(state, push) { try { history[push ? 'pushState' : 'replaceState'](state, ''); } catch (error) { /* Without a history the close button still works. */ } }
  /* how: "press" adds a step to the history, so the back button of the browser leaves the view. */
  function enter(id, how) {
    if (on || !host().device(id)) return;
    kept = { y: window.scrollY, linked: how === 'link', focus: how === 'press' };
    on = id;
    zoom = 'fit';
    bare = small();
    host().ensure(id);
    if (how === 'press') note({ uixBig: id }, true);
    if (how === 'link') note({ uixBig: id, link: true });
    mark(id);
    aside(true);
    draw();
    host().choices();
    fit();
    tell(true);
    if (how === 'press') $('uix-big-x').focus({ preventScroll: true });
  }
  function leave() {
    clearTimeout(late);
    if (!on) return;
    var last = on, box = section(), y = kept.y;
    on = ''; hand = space = list = false;
    mark('');
    aside(false);
    if (box) { box.removeAttribute('data-hand'); box.removeAttribute('data-grab'); box.style.removeProperty('--_top'); }
    draw();
    tell(false);
    host().settle();
    host().choices();
    window.scrollTo({ top: y, behavior: 'instant' });
    var button = document.querySelector('[data-grow="' + CSS.escape(last) + '"]') || document.querySelector('[data-grow]');
    if (button) button.focus({ preventScroll: true });
  }
  /* Leaving by a button also takes the step out of the history. */
  function out() {
    if (history.state && history.state.uixBig && !history.state.link) history.back(); else { note(null); leave(); }
    if (on) late = setTimeout(function () { if (on) { note(null); leave(); } }, 400);
  }
  function show(id) {
    if (id === on || !host().device(id)) return;
    on = id;
    zoom = 'fit';
    host().ensure(id);
    mark(id);
    note(Object.assign({}, history.state, { uixBig: id }));
    draw();
    host().choices();
    fit();
    tell(true);
  }
  window.addEventListener('popstate', function (event) {
    var id = event.state && event.state.uixBig;
    if (id && !on) enter(id, 'back'); else if (id && id !== on) show(id); else if (!id) leave();
  });
  function start() {
    var wanted = new URLSearchParams(location.hash.slice(1)), id = wanted.get('big'), old = history.state && history.state.uixBig;
    if (id) {
      wanted.delete('big');
      try { history.replaceState(null, '', location.pathname + location.search + (String(wanted) ? '#' + wanted : '')); } catch (error) { /* The address stays. */ }
      enter(host().device(id) ? id : (host().devices()[0] || {}).id, 'link');
    } else if (old) enter(old, 'back');
  }

  /* ---------------------------------------------------------------- hand, wheel, fingers and keys */

  var drag = null, fingers = {};
  function by(x, y) { var box = section(); if (box) { box.scrollLeft -= x; box.scrollTop -= y; } }
  function pinch(times) { to(Math.max(LEAST, Math.min(MOST, (percent() / 100) * times))); }
  document.addEventListener('pointerdown', function (event) {
    var box = section();
    if (!box || !box.hasAttribute('data-grab') || !box.contains(event.target) || event.button) return;
    fingers[event.pointerId] = [event.clientX, event.clientY];
    drag = true;
    box.setAttribute('data-held', '');
    event.preventDefault();
  });
  document.addEventListener('pointermove', function (event) {
    var old = fingers[event.pointerId], ids = Object.keys(fingers);
    if (!drag || !old) return;
    var now = [event.clientX, event.clientY], far = function () { var a = fingers[ids[0]], b = fingers[ids[1]]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; }, before = ids.length > 1 ? far() : 0;
    fingers[event.pointerId] = now;
    by((now[0] - old[0]) / ids.length, (now[1] - old[1]) / ids.length);
    if (before) pinch(far() / before);
  });
  function up(event) {
    delete fingers[event.pointerId];
    if (Object.keys(fingers).length) return;
    drag = null;
    if (section()) section().removeAttribute('data-held');
  }
  document.addEventListener('pointerup', up);
  document.addEventListener('pointercancel', up);
  document.addEventListener('wheel', function (event) {
    if (!on || !event.ctrlKey && !event.metaKey || !section().contains(event.target)) return;
    event.preventDefault();
    pinch(Math.exp(-event.deltaY / 300));
  }, { passive: false });
  document.addEventListener('scroll', function () { if (on) host().placeSpot(); }, true);
  function hold(value) {
    if (space === value || !on) return;
    space = value;
    section().toggleAttribute('data-grab', hand || space);
  }
  function key(name) {
    if (name === 'Escape') out();
    else if (name === '+' || name === '=') step(1);
    else if (name === '-') step(-1);
    else if (name === '0') to('fit');
    else return false;
    return true;
  }
  document.addEventListener('keydown', function (event) {
    if (!on || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === 'Escape' && list) { list = false; draw(); $('uix-points').focus(); return; }
    if (event.key === ' ' && !event.target.closest('button,a,select,input,textarea')) { event.preventDefault(); hold(true); return; }
    if (event.target.closest('input,textarea,select') && event.key !== 'Escape') return;
    if (key(event.key)) event.preventDefault();
  });
  document.addEventListener('keyup', function (event) { if (event.key === ' ') hold(false); });
  window.addEventListener('blur', function () { hold(false); });
  /* What the design hands over: a key that nothing in it uses, two fingers, and the wheel with Ctrl. */
  function hear(message) {
    if (!on) return;
    if (message.type === 'key') { if (message.key === ' ') hold(!message.up); else if (!message.up) key(message.key); }
    else if (message.type === 'two') { by(Number(message.x) || 0, Number(message.y) || 0); if (message.times && Math.abs(message.times - 1) > 0.001) pinch(Number(message.times) || 1); }
  }
  document.addEventListener('click', function (event) {
    var grow = event.target.closest('[data-grow]'), button = event.target.closest('#uix-big button'), link = on && event.target.closest('#uix-menu a[href],.uix-nav a[href]');
    if (grow) { enter(grow.dataset.grow, 'press'); return; }
    if (link && link.closest('#uix-menu')) { var goal = boards().filter(function (one) { return one.file === link.getAttribute('href'); })[0]; if (goal) link.setAttribute('href', with_(goal.file)); return; }
    if (!on) return;
    if (!button) { if (list) { list = false; draw(); } return; }
    var name = button.dataset.big;
    if (button.dataset.zoom) to(button.dataset.zoom === 'fit' ? 'fit' : Number(button.dataset.zoom) / 100);
    else if (button.dataset.point) { list = false; draw(); window.UIXSPEC.points()[button.dataset.point].go(); }
    else if (name === 'in' || name === 'out') step(name === 'in' ? 1 : -1);
    else if (name === 'leave') out();
    else if (name) {
      if (name === 'hand') hand = !hand;
      if (name === 'points') list = !list;
      if (name === 'bare') bare = !bare;
      draw();
      fit();
    }
  });
  window.addEventListener('resize', function () { if (on) fit(); });

  window.UIXBIG = { get on() { return on; }, fit: function () { return Boolean(on) && fit(); }, show: show, start: start, draw: function () { if (on) draw(); }, place: function () { if (on) fit(); }, hear: hear, leave: leave, with: function (file) { return on ? with_(file) : file; },
    reach: function (rect) {
      var box = section(), at = box.getBoundingClientRect();
      box.scrollLeft += rect.left + rect.width / 2 - at.left - box.clientWidth / 2;
      box.scrollTop += rect.top + rect.height / 2 - at.top - box.clientHeight / 2;
    } };
})();
