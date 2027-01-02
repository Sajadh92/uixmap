/* UIX-Map frame: the UIX registry, ctx, page expansion, and drawing on a message from the host.
   One source draws every language, theme, device, state, role and data set. Runs inside each frame. */
(function () {
  'use strict';

  var kinds = { component: {}, template: {}, page: {}, rule: {}, action: {} };
  var HOLD = '\uE000';     /* splits "{{" in inserted text, so it is never read as a placeholder; removed at the end */
  var MAX_LEVELS = 8;
  var frameData = null;
  var trusted = new Set(); /* strings that already are safe HTML in this drawing */
  var ctx = null, last = null, undo = null, stress = {};
  var said = {};           /* {text key: the words as they stand in this drawing}, for "see it on the screen" */

  /* ---------------------------------------------------------------- safe text */

  function safe(html) { trusted.add(html); return html; }
  function escape(value) {
    return String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;').replace(/\{\{/g, '{' + HOLD + '{');
  }
  /* Text from ctx.t, ctx.c, UIX.html and so on is already safe and is not escaped again. */
  function toHtml(value) {
    if (value === null || value === undefined || value === false) return '';
    if (Array.isArray(value)) return value.map(toHtml).join('');
    var text = String(value);
    return trusted.has(text) ? text : escape(text);
  }
  function html(parts) {
    var out = parts[0];
    for (var at = 1; at < arguments.length; at += 1) out += toHtml(arguments[at]) + parts[at];
    return safe(out);
  }

  /* ---------------------------------------------------------------- data */

  /* The data script is found by its type, wherever the build put it in this document. */
  function readData() {
    if (frameData) return frameData;
    var script = document.querySelector('script[type="application/json"]');
    if (!script) throw new Error('This frame has no data script.');
    frameData = JSON.parse(script.textContent);
    return frameData;
  }
  function isMap(value) { return Boolean(value) && typeof value === 'object' && !Array.isArray(value); }
  function merge(base, over) {
    if (!isMap(base) || !isMap(over)) return over === undefined ? base : over;
    var out = Object.assign({}, base);
    Object.keys(over).forEach(function (key) { out[key] = merge(base[key], over[key]); });
    return out;
  }
  function number(value, at) {
    if (typeof value === 'string') return value.replace(/\{i\}/g, String(at));
    if (Array.isArray(value)) return value.map(function (one) { return number(one, at); });
    if (!isMap(value)) return value;
    var out = {};
    Object.keys(value).forEach(function (key) { out[key] = number(value[key], at); });
    return out;
  }
  /* {"$repeat": 1000, "item": {...}} becomes a list of 1000 items. */
  function repeat(value) {
    if (Array.isArray(value)) return value.map(repeat);
    if (!isMap(value)) return value;
    if (typeof value.$repeat === 'number') {
      var list = [];
      for (var at = 1; at <= value.$repeat; at += 1) list.push(number(value.item, at));
      return list;
    }
    var out = {};
    Object.keys(value).forEach(function (key) { out[key] = repeat(value[key]); });
    return out;
  }
  function dataFor(lang, variant) {
    var key = lang + ' ' + variant;
    if (!(key in stress)) {
      var all = frameData.data || {}, own = all[lang] || all[(frameData.langs[0] || {}).id] || {};
      /* A merge into "normal" would keep the keys of a list, so a list from $repeat replaces it. */
      var normal = repeat(own.normal || {});
      stress[key] = variant === 'normal' ? normal : merge(normal, repeat(own[variant] || {}));
    }
    return stress[key];
  }
  function walk(value, path) {
    if (!path) return value;
    return path.split('.').reduce(function (one, key) { return one === null || one === undefined ? undefined : one[key]; }, value);
  }

  /* ---------------------------------------------------------------- ctx */

  function makeCtx(given) {
    var strings = frameData.strings || {}, table = strings[given.lang] || {};
    var pages = frameData.pages || {}, screen = (frameData.screens || []).filter(function (one) { return one.id === given.screen; })[0];
    var page = pages[screen ? screen.page : (frameData.board || {}).id] || null;
    var parts = {};
    var made = {
      lang: given.lang, dir: given.dir, theme: given.theme, device: Object.freeze(given.device), screen: given.screen,
      state: given.state, role: given.role, axes: Object.freeze(given.axes || {}), motion: given.motion, text: given.text,
      data: dataFor(given.lang, given.data || 'normal'), variant: given.data || 'normal', page: page,
      t: function (key, vars) {
        var text = table[key];
        if (typeof text !== 'string') return safe('[' + escape(key) + ']');
        var words = safe(escape(text).replace(/\{(\w+)\}/g, function (all, name) { return vars && name in vars ? toHtml(vars[name]) : all; }));
        var list = said[key] = said[key] || [];
        if (list.length < 20 && list.indexOf(words) === -1) list.push(words);
        return words;
      },
      /* Text comes back escaped. Lists, objects and numbers come back as they are. */
      d: function (path, fallback) { return present(walk(made.data, path), fallback); },
      c: function (name, props) {
        var draw = kinds.component[name];
        if (!draw) throw new Error('There is no component "' + name + '". Add it to "components" in board.json.');
        return safe(String(draw(props || {}, made)));
      },
      part: function (name) {
        if (!page || !page.parts || !(name in page.parts)) throw new Error('The page has no part "' + name + '".');
        if (!(name in parts)) parts[name] = safe(page.parts[name]);
        return parts[name];
      },
      n: function (value) {
        var text = typeof value === 'number' ? value.toLocaleString('en-US') : value === null || value === undefined ? '' : value;
        return safe('<bdi class="b-n" dir="ltr">' + toHtml(text) + '</bdi>');
      },
      icon: function (id) { return safe('<svg class="b-ic" aria-hidden="true" focusable="false"><use href="#' + escape(id) + '"></use></svg>'); },
      /* The name of a board, screen, state or role in the language of the page, or in "lang" for the words of the board itself. Without it, the plain name. */
      name: function (row, lang) {
        lang = lang || given.lang;
        var own = (row.titles || row.labels || row.names || {})[lang], found = typeof own === 'string' && own.trim();
        var plain = [row.title, row.label, row.name, row.id].filter(Boolean)[0];
        return safe(found ? '<bdi lang="' + escape(lang) + '">' + escape(own) + '</bdi>' : '<bdi>' + escape(plain === undefined ? '' : plain) + '</bdi>');
      },
      is: function () { return Array.prototype.indexOf.call(arguments, given.state) !== -1; },
      can: function () { return Array.prototype.indexOf.call(arguments, given.role) !== -1; }
    };
    return Object.freeze(made);
  }
  function present(value, fallback) {
    if (value === undefined || value === null) value = fallback === undefined ? '' : fallback;
    return typeof value === 'string' ? safe(toHtml(value)) : value;
  }

  /* ---------------------------------------------------------------- expansion */

  /* "$items.0.name" reads the data, "$.name" and ".name" read the item of data-each. */
  function lookup(path, item) {
    if (path.charAt(0) === '$') path = path.slice(1);
    return path.charAt(0) === '.' ? walk(item, path.slice(1)) : walk(ctx.data, path);
  }
  /* "@key" is a text, "$path" is data, "\@" and "\$" are the sign itself. */
  function prop(value, item) {
    if (Array.isArray(value)) return value.map(function (one) { return prop(one, item); });
    if (value && typeof value === 'object') return props(value, item);
    if (typeof value !== 'string') return value;
    if (value.charAt(0) === '\\' && (value.charAt(1) === '@' || value.charAt(1) === '$')) return value.slice(1);
    if (value.charAt(0) === '@') return ctx.t(value.slice(1));
    if (value.charAt(0) === '$') { var found = lookup(value, item); return typeof found === 'string' ? present(found) : found; }
    return value;
  }
  function props(given, item) {
    var out = {};
    Object.keys(given || {}).forEach(function (key) { out[key] = prop(given[key], item); });
    return out;
  }
  function decode(text) {
    var box = document.createElement('textarea');
    box.innerHTML = text;
    return box.value;
  }
  var TOKEN = /\{\{\s*([tdn]):\s*([^{}\s]+)\s*\}\}/g;
  function token(kind, key, item) {
    if (kind === 't') return ctx.t(key);
    var value = lookup(key, item);
    if (kind === 'n') return ctx.n(value);
    return typeof value === 'object' && value !== null ? toHtml(JSON.stringify(value)) : toHtml(present(value));
  }
  function matches(rule) {
    var device = ctx.device;
    return rule.trim().split(/\s+/).every(function (one) {
      var cut = one.indexOf(':'), axis = one.slice(0, cut), wanted = one.slice(cut + 1).split(',');
      var now = axis === 'data' ? [ctx.variant] : axis === 'device' ? [device.id, device.group, device.touch ? 'touch' : 'pointer']
        : axis in ctx.axes ? [ctx.axes[axis]] : ['state', 'role', 'screen', 'lang', 'dir', 'theme', 'motion', 'text'].indexOf(axis) !== -1 ? [String(ctx[axis])] : [];
      return now.some(function (value) { return wanted.indexOf(value) !== -1; });
    });
  }
  function fragment(source) {
    var box = document.createElement('template');
    box.innerHTML = source;
    return box.content;
  }
  function expandNode(node, item) {
    if (node.nodeType === 3) {
      if (node.nodeValue.indexOf('{{') === -1) return;
      var text = escapeText(node.nodeValue).replace(TOKEN, function (all, kind, key) { return token(kind, key, item); });
      node.replaceWith(fragment(text));
      return;
    }
    if (node.nodeType !== 1) return;
    if (node.hasAttribute('data-each')) {
      var list = lookup(node.getAttribute('data-each'), item);
      node.removeAttribute('data-each');
      (Array.isArray(list) ? list : []).forEach(function (one) {
        var copy = node.cloneNode(true);
        node.before(copy);
        expandNode(copy, one);
      });
      node.remove();
      return;
    }
    if (node.hasAttribute('data-when')) {
      if (!matches(node.getAttribute('data-when'))) { node.remove(); return; }
      node.removeAttribute('data-when');
    }
    var component = node.localName === 'uix-c';
    Array.prototype.slice.call(node.attributes).forEach(function (attribute) {
      if (attribute.value.indexOf('{{') === -1) return;
      attribute.value = attribute.value.replace(TOKEN, function (all, kind, key) {
        return kind === 'n' ? String(lookup(key, item)) : decode(token(kind, key, item));
      });
    });
    Array.prototype.slice.call(node.childNodes).forEach(function (child) { expandNode(child, item); });
    if (component) place(node, item, 1);
  }
  /* Like escape, but the placeholders in the author's text stay readable. */
  function escapeText(value) { return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function place(node, item, level) {
    if (level > MAX_LEVELS) throw new Error('Components are nested deeper than ' + MAX_LEVELS + ' levels: ' + node.getAttribute('name'));
    var given = {}, name = node.getAttribute('name');
    Array.prototype.slice.call(node.attributes).forEach(function (attribute) {
      if (attribute.name === 'name' || attribute.name === 'data-el') return;
      if (attribute.name === 'props') { Object.assign(given, props(JSON.parse(attribute.value), item)); return; }
      var key = attribute.name.replace(/-([a-z])/g, function (all, letter) { return letter.toUpperCase(); }), value = attribute.value;
      given[key] = value === '' || value === 'true' ? true : value === 'false' ? false : prop(value, item);
    });
    if (node.innerHTML.trim()) given.children = safe(node.innerHTML);
    var drawn = fragment(ctx.c(name, given)), root = drawn.firstElementChild;
    /* The name of the element, for the list "elements" of the board, stays on what the component draws. */
    if (root && node.hasAttribute('data-el') && !root.hasAttribute('data-el')) root.setAttribute('data-el', node.getAttribute('data-el'));
    Array.prototype.slice.call(drawn.querySelectorAll('uix-c')).forEach(function (inner) {
      if (drawn.contains(inner)) place(inner, item, level + 1);
    });
    node.replaceWith(drawn);
  }
  function expand(source) {
    var box = document.createElement('div');
    box.append(fragment(source));
    Array.prototype.slice.call(box.childNodes).forEach(function (node) { expandNode(node, undefined); });
    return box.innerHTML.split(HOLD).join('');
  }

  function source() {
    var board = frameData.board || {}, page = ctx.page;
    if (!page) {
      var engine = kinds.template[board.kind];
      if (!engine && !(frameData.screens || []).length) {
        var soon = /^(ar|fa|ur|ckb)/.test(ctx.lang) ? ['هذه اللوحة لم تبدأ بعد', 'تظهر شاشاتها هنا عندما تُرسم.'] : ['This board has not begun yet', 'Its screens show here once they are drawn.'];
        return { html: '<div class="uix-soon" dir="auto" data-fixed><b>' + soon[0] + '</b>' + soon[1] + '</div>', done: true };
      }
      if (!engine) throw new Error('No page is set for the screen "' + ctx.screen + '".');
      return { html: String(engine({ id: board.id, props: {} }, ctx)), done: true };
    }
    var id = page.id || (frameData.screens || []).filter(function (one) { return one.id === ctx.screen; }).map(function (one) { return one.page; })[0] || board.id;
    if (kinds.page[id]) return { html: String(kinds.page[id](ctx)) };
    if (page.template) {
      var draw = kinds.template[page.template];
      if (!draw) throw new Error('There is no template "' + page.template + '".');
      return { html: String(draw({ id: id, level: page.level, template: page.template, props: props(page.props) }, ctx)) };
    }
    if (!page.html) throw new Error('The page "' + id + '" has no HTML.');
    return { html: page.html };
  }

  /* ---------------------------------------------------------------- drawing */

  function rootMarks() {
    var root = document.documentElement;
    root.lang = ctx.lang;
    root.dir = ctx.dir;
    var marks = { theme: ctx.theme, device: ctx.device.id, touch: ctx.device.touch, screen: ctx.screen, state: ctx.state, role: ctx.role,
      data: ctx.variant, motion: ctx.motion, text: ctx.text };
    var safe = ctx.device.safe || {};
    ['top', 'end', 'left', 'right'].forEach(function (side) { root.style.setProperty('--safe-' + side, (safe[side] || 0) + 'px'); });
    root.toggleAttribute('data-bare', Boolean(ctx.device.touch) && ctx.device.id !== 'fluid');
    Object.keys(marks).forEach(function (name) { root.setAttribute('data-' + name, String(marks[name] === undefined ? '' : marks[name])); });
  }
  function endRule() {
    if (typeof undo === 'function') { try { undo(); } catch (error) { console.error(error); } }
    undo = null;
  }
  function draw() {
    var problem = '', before = last.before, scroll = document.scrollingElement;
    var place = [ctx.screen, ctx.state, ctx.role, ctx.variant].join(' '), top = before === place ? scroll.scrollTop : 0;
    last.before = place;
    endRule();
    trusted.clear();
    said = {};
    rootMarks();
    try {
      var made = source();
      document.body.innerHTML = made.done ? made.html.split(HOLD).join('') : expand(made.html);
      if (last.rule) {
        if (!kinds.rule[last.rule]) throw new Error('There is no rule demo "' + last.rule + '".');
        undo = kinds.rule[last.rule](document.body, ctx);
      }
    } catch (error) {
      console.error(error);
      problem = error && error.message ? error.message : String(error);
      var box = document.createElement('div'), head = document.createElement('b');
      box.className = 'uix-fail';
      box.dir = 'ltr';
      head.textContent = 'This frame could not be drawn';
      box.append(head, problem);
      document.body.prepend(box);
    }
    scroll.scrollTop = top;
    if (ctx.device.keys) toField();
    size();
    edges();
    if (window.UIXCHECK) window.UIXCHECK.schedule({ ctx: ctx, turn: last.turn, fast: last.fast, problem: problem, send: post });
  }

  /* With the keyboard open, a phone brings the field into the room that is left. The first field that can be typed in stands for it. */
  function toField() {
    var one = document.querySelector('input:not([type]),input:is([type=text],[type=search],[type=email],[type=tel],[type=url],[type=number],[type=password]),textarea');
    if (one && !one.disabled && !one.readOnly) one.scrollIntoView({ block: 'nearest' });
  }
  /* The colours at the upper and the lower edge, so that the bars of the phone continue the page. */
  var pen = null, told = '';
  function ground(y) {
    pen = pen || document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    pen.fillStyle = 'dark' === getComputedStyle(document.documentElement).colorScheme ? '#121212' : '#fff';
    pen.fillRect(0, 0, 1, 1);
    /* The colour of the page itself fills the window, also where the body ends early. A bar reaches the side, a card does not. */
    [document.documentElement, document.body].concat(document.elementsFromPoint(2, y).reverse()).forEach(function (node) {
      pen.fillStyle = 'transparent';
      pen.fillStyle = getComputedStyle(node).backgroundColor;
      pen.fillRect(0, 0, 1, 1);
    });
    var one = pen.getImageData(0, 0, 1, 1).data;
    return { g: 'rgb(' + one[0] + ', ' + one[1] + ', ' + one[2] + ')', i: one[0] * 0.299 + one[1] * 0.587 + one[2] * 0.114 > 140 ? '#000' : '#fff' };
  }
  function edges() {
    if (!ctx || !ctx.device.safe) return;
    var made = { top: ground(1), end: ground(window.innerHeight - 2) }, now = JSON.stringify(made);
    if (now === told) return;
    told = now;
    post(Object.assign({ type: 'edges' }, made));
  }
  var later = 0;
  window.addEventListener('scroll', function () {
    if (later) return;
    later = setTimeout(function () { later = 0; edges(); }, 80);
  }, { passive: true });

  function post(message) { window.parent.postMessage(Object.assign({ uix: 1 }, message), '*'); }
  function ownId() { try { return window.frameElement.dataset.f; } catch (error) { return ''; } }
  /* A fluid frame is as high as its content. The body may be stretched, so the children are measured. */
  var sizes = window.ResizeObserver ? new ResizeObserver(size) : null, known = new WeakSet();
  function size() {
    if (!ctx || ctx.device.id !== 'fluid') return;
    var end = 0;
    Array.prototype.forEach.call(document.body.children, function (child) {
      if (sizes && !known.has(child)) { known.add(child); sizes.observe(child); }      /* the page itself never gets lower than its frame, so what it holds is watched */
      end = Math.max(end, child.getBoundingClientRect().bottom);
    });
    var padding = parseFloat(getComputedStyle(document.body).paddingBlockEnd) || 0;
    post({ type: 'size', device: 'fluid', height: Math.ceil(end + window.scrollY + padding) });
  }

  /* Where each text comes up first: every view is made once in memory, nothing on the screen changes. */
  function places(list) {
    var now = ctx, words = said, found = {}, end = performance.now() + 2500;
    list.some(function (view) {
      said = {};
      try {
        ctx = makeCtx(Object.assign({}, last.given, view, { axes: Object.assign({}, last.given.axes, view.axes) }));
        var made = source();
        if (!made.done) expand(made.html);
      } catch (error) { /* the drawing itself reports it */ }
      Object.keys(said).forEach(function (key) { if (!found[key]) found[key] = { screen: view.screen, state: view.state, axes: view.axes }; });
      return performance.now() > end;
    });
    ctx = now;
    said = words;
    return found;
  }
  window.UIXSAID = function (key) { return (said[key] || []).map(function (words) { return decode(words.split(HOLD).join('').replace(/<[^>]*>/g, '')); }); };

  window.addEventListener('message', function (event) {
    if (event.source !== window.parent || !event.data || event.data.uix !== 1) return;
    if (event.data.type === 'texts' && last) { post({ type: 'texts', found: places(event.data.list) }); return; }
    if (event.data.type !== 'render') return;
    var message = event.data;
    readData();
    UIX.data = frameData;
    UIX.host = message.host || UIX.host || {};
    last = { turn: message.turn, fast: message.fast, rule: message.ctx.rule, before: last && last.before, given: message.ctx };
    ctx = makeCtx(message.ctx);
    draw();
  });

  /* ---------------------------------------------------------------- presses */

  var api = {
    go: function (screen, state) { post({ type: 'go', screen: screen, state: state }); },
    rerender: function () { if (ctx) draw(); }
  };
  function off(node) { return node.closest(':disabled,[aria-disabled="true"],[inert]'); }
  function press(event, node) {
    if (off(node)) { event.preventDefault(); return; }
    if (node.hasAttribute('data-go')) {
      var to = node.getAttribute('data-go').split(':');
      event.preventDefault();
      api.go(to[0], to[1]);
      return;
    }
    var name = node.getAttribute('data-act'), run = kinds.action[name];
    if (!run) { console.error('There is no action "' + name + '".'); return; }
    if (node.localName === 'a') event.preventDefault();
    run(node, ctx, api);
  }
  document.addEventListener('click', function (event) {
    var node = event.target.closest('[data-go],[data-act]'), link = event.target.closest('a[href]');
    if (node) { press(event, node); return; }
    /* A plain link would load another document into the frame. */
    if (!link || link.target === '_blank') return;
    if (link.target === '_top') {
      /* The page opens the board itself: where the boards are shown inside another page, a frame may not do it. */
      if (/^[\w.-]+\.html(?:#.*)?$/.test(link.getAttribute('href')) && window.parent !== window
          && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
        event.preventDefault();
        post({ type: 'open', file: link.getAttribute('href') });
      }
      return;
    }
    event.preventDefault();
    var hash = link.getAttribute('href');
    var target = hash.length > 1 && hash.charAt(0) === '#' && document.getElementById(decodeURIComponent(hash.slice(1)));
    if (target) target.scrollIntoView();
  });
  document.addEventListener('keydown', function (event) {
    var node = event.target;
    if (event.key !== 'Enter' && event.key !== ' ') return;
    if (!node.matches || !node.matches('[data-go],[data-act]') || node.matches('button,a[href],input,select,textarea,summary')) return;
    event.preventDefault();
    press(event, node);
  });
  document.addEventListener('submit', function (event) { event.preventDefault(); });

  /* In the big view the board needs a few keys and gestures. It gets only those that nothing in the design uses. */
  var big = false, two = null;
  window.addEventListener('message', function (event) { if (event.source === window.parent && event.data && event.data.uix === 1 && event.data.type === 'big') big = Boolean(event.data.on); });
  function hand(event) {
    var free = document.activeElement === document.body || !document.activeElement, up = event.type === 'keyup';
    if (!big || !free || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || ['Escape', ' ', '+', '=', '-', '0'].indexOf(event.key) === -1) return;
    event.preventDefault();
    post({ type: 'key', key: event.key, up: up });
  }
  window.addEventListener('keydown', hand);
  window.addEventListener('keyup', hand);
  window.addEventListener('wheel', function (event) {
    if (!big || !event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    post({ type: 'two', x: 0, y: 0, times: Math.exp(-event.deltaY / 300) });
  }, { passive: false });
  window.addEventListener('touchmove', function (event) {
    if (!big || event.touches.length !== 2) { two = null; return; }
    var a = event.touches[0], b = event.touches[1], now = { x: (a.screenX + b.screenX) / 2, y: (a.screenY + b.screenY) / 2, far: Math.hypot(a.screenX - b.screenX, a.screenY - b.screenY) || 1 };
    event.preventDefault();
    if (two) post({ type: 'two', x: now.x - two.x, y: now.y - two.y, times: now.far / two.far });
    two = now;
  }, { passive: false });
  window.addEventListener('touchend', function () { two = null; });

  /* ---------------------------------------------------------------- registry */

  function register(kind) {
    return function (name, value) {
      if (typeof value !== 'function') throw new Error('UIX.' + kind + '("' + name + '") needs a function.');
      kinds[kind][name] = value;
    };
  }
  var UIX = {
    component: register('component'), template: register('template'), page: register('page'), rule: register('rule'), action: register('action'),
    html: html, raw: function (value) { return safe(String(value)); }, props: props, api: api, data: null, host: {}
  };
  window.UIX = UIX;

  function start() {
    /* The icons live beside the body, because every drawing replaces the body. */
    var sprite = document.getElementById('uix-sprite');
    try { readData(); } catch (error) { console.error(error); }
    if (sprite) document.documentElement.append(sprite);
    if (sizes) sizes.observe(document.documentElement);
    post({ type: 'ready', device: ownId() });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else setTimeout(start, 0);
})();
