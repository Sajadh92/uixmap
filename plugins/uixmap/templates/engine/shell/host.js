/* UIX-Map host: state, storage, review bar, stage, scaling, messages, copy, check all.
   A classic script. spec.js follows in the same script element, so the start waits for the document. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var data = JSON.parse($('uix-data').textContent);
  var board = data.board || {};
  /* The frames get every name in all its languages. The bar and the specification use the language of the bar. */
  var forFrames = JSON.parse(JSON.stringify({ project: data.project, board: board, nav: data.nav }));
  (function rename(value) {
    if (!value || typeof value !== 'object') return;
    ['title', 'label'].forEach(function (key) {
      var own = value[key + 's'] && value[key + 's'][data.project.barLang];
      if (typeof own === 'string' && own.trim()) value[key] = own;
    });
    Object.keys(value).forEach(function (key) { rename(value[key]); });
  })([board, data.nav, data.screens, data.axes, (data.spec || {}).contents]);
  var FLUID = board.kind !== 'screens';     /* one page that follows the window */
  var KEYS = { project: 'uixmap:' + data.project.id, board: 'uixmap:' + data.project.id + ':' + board.id };
  var A11Y = { motion: ['full', 'reduce'], text: ['100', '200'], vision: ['none', 'protan', 'deutan', 'tritan', 'achroma'] };
  var MAX_ISSUES_SHOWN = 10;
  var MAX_FLUID = 250000;                   /* CSS pixels */

  /* Words of the review tool that are not in bar.<lang>.json. */
  var WORDS = {
    en: { controls: 'Review controls', hide: 'Hide', show: 'Show', hideAll: 'Hide controls', showAll: 'Show controls', skip: 'Skip to the frames',
      note: 'Project note', running: 'Self-check is running', stop: 'Stop ({n} of {m})', why: 'Why:', tryIt: 'Try:',
      error: 'could not be drawn', page: 'Page', gone: '{n} more are in the build report.', by: 'by', combos: 'Combinations checked: {n}',
      skipped: 'Combinations skipped by the limit: {n}', silent: 'Frames that gave no answer in time: {n}', nav: 'Boards', view: 'View checks', changed_one: '{n} changed', changed_other: '{n} changed',
      issues_one: '1 issue', frames_one: '1 frame',
      back: 'Back to the board', drawing: 'Drawing {n} of {m} frames', left: 'Frames left out by the limit: {n}', status: 'Status', build: 'Build', project: 'Project', board: 'Board',
      version: 'Version', sign: 'Sign-off', signature: 'Signature', shown: 'Shown here' },
    ar: { controls: 'أدوات المراجعة', hide: 'إخفاء', show: 'إظهار', hideAll: 'إخفاء الأدوات', showAll: 'إظهار الأدوات', skip: 'انتقل إلى الإطارات',
      note: 'ملاحظة المشروع', running: 'الفحص الذاتي يعمل', stop: 'إيقاف ({n} من {m})', why: 'السبب:', tryIt: 'جرّب:',
      error: 'تعذر رسمه', page: 'الصفحة', gone: 'الباقي ({n}) موجود في تقرير البناء.', by: 'في', combos: 'التركيبات المفحوصة: {n}',
      skipped: 'تركيبات تركها الحد الأعلى: {n}', silent: 'إطارات لم ترد في الوقت: {n}', nav: 'اللوحات', view: 'فحوص العرض', changed_one: 'تغيير واحد', changed_two: 'تغييران', changed_few: '{n} تغييرات', changed_other: '{n} تغييرا',
      issues_one: 'مشكلة واحدة', issues_two: 'مشكلتان', issues_few: '{n} مشاكل', issues_many: '{n} مشكلة',
      frames_one: 'إطار واحد', frames_two: 'إطاران', frames_few: '{n} إطارات', frames_many: '{n} إطارا',
      back: 'ارجع إلى اللوحة', drawing: 'يُرسم الإطار {n} من {m}', left: 'إطارات تركها الحد الأعلى: {n}', status: 'الحالة', build: 'البناء', project: 'المشروع', board: 'اللوحة',
      version: 'النسخة', sign: 'الاعتماد', signature: 'التوقيع', shown: 'المعروض هنا' }
  };
  var words = WORDS[data.project.barLang] || WORDS.en;

  function fill(text, vars) {
    return String(text).replace(/\{(\w+)\}/g, function (all, name) { return vars && name in vars ? vars[name] : all; });
  }
  function bar(key, vars) { var text = (data.bar || {})[key]; return fill(text === undefined ? key : text, vars); }
  function word(key, vars) { return fill(words[key] || WORDS.en[key], vars); }
  /* A number with its noun. bar.<lang>.json holds the general form; the forms for one, two and a few are here. */
  var known = WORDS[data.project.barLang] || {}, plural = new Intl.PluralRules(known === words ? data.project.barLang : 'en');
  function amount(noun, n) {
    var form = noun + '_' + plural.select(n);
    if (known[form]) return fill(known[form], { n: n });
    return words[noun + '_other'] ? word(noun + '_other', { n: n }) : bar('check.' + noun, { n: n });
  }
  function el(tag, props, children) {
    var node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (name) {
      if (props[name] === null || props[name] === undefined || props[name] === false) return;
      if (name === 'text') node.textContent = props[name];
      else node.setAttribute(name, props[name] === true ? '' : props[name]);
    });
    (children || []).forEach(function (child) { if (child) node.append(child); });
    return node;
  }
  function has(list, id) { return list.some(function (row) { return row.id === id; }); }

  /* ---------------------------------------------------------------- what the board offers */

  var devices = FLUID ? [] : data.devices || [];
  var screens = data.screens || [];
  var rules = (data.rules || []).filter(function (rule) { return rule.demo; });
  var fluidDevice = { id: 'fluid', label: word('page'), w: 0, h: 0, touch: false, touchMin: 24, group: 'desk' };

  function themeChoices() {
    var list = (data.themes || []).slice();
    if (data.systemTheme && list.length > 1) list.push({ id: 'system', label: bar('theme.system') });
    return list;
  }
  function deviceChoices() { return devices.length > 1 ? [{ id: 'all', label: bar('dev.all') }].concat(devices) : devices; }
  function screenOf(id) { return screens.filter(function (screen) { return screen.id === id; })[0] || screens[0] || { id: '', states: [] }; }
  /* A screen may narrow the Role axis to the roles that can open it. */
  function axisValues(axis, screenId) {
    var roles = axis.id === 'role' && screenOf(screenId).roles;
    if (!roles || !roles.length) return axis.values;
    var kept = axis.values.filter(function (value) { return roles.indexOf(value.id) !== -1; });
    return kept.length ? kept : axis.values;
  }

  /* ---------------------------------------------------------------- state and storage */

  var S = { v: 1, lang: '', theme: '', dev: '', scr: '', st: '', ax: {}, a11y: { motion: 'full', text: 100, vision: 'none' }, rule: null };

  function readStore(key) {
    try { var value = JSON.parse(localStorage.getItem(key)); return value && value.v === 1 ? value : {}; } catch (error) { return {}; }
  }
  function save() {
    try {
      localStorage.setItem(KEYS.board, JSON.stringify({ v: 1, dev: S.dev, scr: S.scr, st: S.st, ax: S.ax }));
      localStorage.setItem(KEYS.project, JSON.stringify({ v: 1, lang: S.lang, theme: S.theme, a11y: S.a11y }));
    } catch (error) { /* No storage: the choices last until the page closes. */ }
  }
  function pick(list, wanted, fallback) { return has(list, wanted) ? wanted : fallback !== undefined ? fallback : (list[0] || { id: '' }).id; }
  /* Every value becomes one that this board offers. */
  function normalise() {
    var themes = themeChoices();
    S.lang = pick(data.langs, S.lang);
    S.theme = pick(themes, S.theme, has(themes, 'system') ? 'system' : undefined);
    S.dev = pick(deviceChoices(), S.dev);
    var screen = screenOf(S.scr);
    S.scr = screen.id;
    S.st = pick(screen.states || [], S.st);
    var ax = {};
    (data.axes || []).forEach(function (axis) { ax[axis.id] = pick(axisValues(axis, S.scr), S.ax[axis.id]); });
    S.ax = ax;
    var a11y = S.a11y || {};
    S.a11y = {
      motion: A11Y.motion.indexOf(a11y.motion) > 0 ? a11y.motion : 'full',
      text: Number(a11y.text) === 200 ? 200 : 100,
      vision: A11Y.vision.indexOf(a11y.vision) > 0 ? a11y.vision : 'none'
    };
    if (!rules.some(function (rule) { return rule.id === S.rule; })) S.rule = null;
  }
  function load() {
    var project = readStore(KEYS.project), own = readStore(KEYS.board);
    S.lang = project.lang; S.theme = project.theme; S.a11y = project.a11y || {};
    S.dev = own.dev; S.scr = own.scr; S.st = own.st; S.ax = own.ax || {};
    fromAddress();
    normalise();
  }
  /* A journey links to one screen and state: board.html#s=list&st=empty. */
  function fromAddress() {
    var wanted = new URLSearchParams(location.hash.slice(1)), screen = wanted.get('s');
    if (!screen || !has(screens, screen)) return false;
    S.scr = screen;
    S.st = wanted.get('st') || '';
    return true;
  }
  /* Once the reader picks another view, the address must not bring the old one back. */
  function forgetAddress() {
    if (location.hash.indexOf('#s=') !== 0) return;
    try { history.replaceState(null, '', location.pathname + location.search); } catch (error) { /* The address stays. */ }
  }

  var darkQuery = window.matchMedia('(prefers-color-scheme: dark)');
  function concreteTheme(id) {
    if (id !== 'system') return id;
    var find = function (kind) { return data.themes.filter(function (theme) { return theme.kind === kind; })[0]; };
    var theme = darkQuery.matches ? find('dark') || find('dim') : find('light');
    return (theme || data.themes[0]).id;
  }

  /* ---------------------------------------------------------------- bar */

  /* Buttons stay in place when only the choice changes, so the keyboard focus is never lost. */
  function segment(box, key, items, current) {
    var signature = JSON.stringify(items.map(function (item) { return [item.id, item.label]; }));
    if (box.dataset.sig !== signature) {
      box.dataset.sig = signature;
      box.replaceChildren.apply(box, items.map(function (item) {
        return el('button', { type: 'button', 'data-k': key, 'data-v': item.id, lang: item.lang, dir: item.dir, text: item.label });
      }));
    }
    Array.prototype.forEach.call(box.children, function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.v === String(current)));
    });
  }
  function group(name, label, count) {
    var box = document.querySelector('.grp[data-grp="' + name + '"]');
    box.setAttribute('aria-label', label);
    box.firstElementChild.textContent = label;
    box.hidden = count < 2;
    return box;
  }
  function row(name, visible) { document.querySelector('.wb-row2[data-row="' + name + '"]').hidden = !visible; }
  function a11yItems(name) { return A11Y[name].map(function (id) { return { id: id, label: bar(name + '.' + id) }; }); }

  function controls() {
    var langs = data.langs.map(function (lang) { return { id: lang.id, label: lang.label, lang: lang.id, dir: lang.dir }; });
    group('lang', bar('grp.lang'), langs.length);
    segment($('c-lang'), 'lang', langs, S.lang);
    group('theme', bar('grp.theme'), themeChoices().length);
    segment($('c-theme'), 'theme', themeChoices(), S.theme);
    group('dev', bar('grp.dev'), FLUID ? 0 : deviceChoices().length);
    segment($('c-dev'), 'dev', deviceChoices(), S.dev);

    var many = !FLUID && screens.length > 1, states = screenOf(S.scr).states || [];
    group('scr', bar('grp.scr'), many ? 2 : 0);
    segment($('c-scr'), 'scr', screens, S.scr);
    row('scr', many);
    /* The State group is always there on a screens board: it says which states exist. */
    group('st', bar('grp.st'), FLUID ? 0 : 2);
    segment($('c-st'), 'st', states, S.st);
    row('st', !FLUID);

    var shown = 0;
    (data.axes || []).forEach(function (axis) {
      var box = $('c-ax-' + axis.id);
      if (!box) {
        box = el('div', { class: 'seg', id: 'c-ax-' + axis.id });
        $('wb-axes').append(el('div', { class: 'grp', role: 'group', 'data-grp': 'ax-' + axis.id }, [el('span'), box]));
      }
      var values = FLUID ? [] : axisValues(axis, S.scr);
      group('ax-' + axis.id, axis.label || bar('grp.' + axis.id), values.length);
      segment(box, 'ax:' + axis.id, values, S.ax[axis.id]);
      if (values.length > 1) shown += 1;
    });
    row('axes', shown > 0);

    group('rules', bar('grp.rules'), !FLUID && rules.length ? 2 : 0);
    segment($('c-rules'), 'rule', rules.map(function (rule) { return { id: rule.id, label: rule.name || rule.id }; }), S.rule);
    row('rules', !FLUID && rules.length > 0);
    ruleText();

    Object.keys(A11Y).forEach(function (name) {
      group(name, bar('grp.' + name), 2);
      segment($('c-' + name), name, a11yItems(name), S.a11y[name]);
    });
    choices();
  }
  function ruleText() {
    var line = $('uix-rule');
    if (!line) {
      line = el('p', { class: 'uix-rule', id: 'uix-rule' });
      document.querySelector('.wb-row2[data-row="rules"]').append(line);
    }
    var rule = rules.filter(function (one) { return one.id === S.rule; })[0];
    line.hidden = !rule;
    if (!rule) return;
    line.replaceChildren(el('b', { class: 'uix-id', text: rule.id }), rule.text || '');
    if (rule.why) line.append(' ', el('span', { text: word('why') + ' ' + rule.why }));
    if (rule.try) line.append(' ', el('span', { text: word('tryIt') + ' ' + rule.try }));
  }

  function staleReason(stale) { return stale && typeof stale === 'object' ? stale.reason : stale; }
  function statusLabel(entry) {
    var text = bar('status.' + entry.effective), reason = entry.effective === 'stale' && staleReason(entry.stale);
    return reason ? text + ' (' + bar('stale.' + reason) + ')' : text;
  }
  function wasSeen() { return Boolean(board.seen && board.seen.build && board.seen.build === data.build); }
  function title() {
    $('wb-name').textContent = bar('step') + ' ' + board.step + ' · ' + board.title;
    var meta = screens.map(function (screen) { return screen.label; });
    if (board.version !== undefined && board.version !== null) meta.push('v' + board.version);
    meta.push(statusLabel({ effective: board.effective || board.status, stale: board.stale }));
    if (board.changed) meta.push(board.changed);
    if (data.project.demo) meta.push(bar('meta.demo'));
    if (!wasSeen()) meta.push(bar('check.unseen'));
    $('wb-meta').textContent = meta.join(' · ');
  }
  function boardLink(file, label, entry) {
    var children = [], status = entry && entry.effective;
    if (status) children.push(el('i', { class: 'dot', 'data-status': status, 'aria-hidden': 'true' }));
    children.push(el('span', { text: label }));
    if (status) children.push(el('span', { class: 'uix-vh', text: ', ' + statusLabel(entry) }));
    return el('a', { class: 'wb-link', href: file, 'aria-current': entry && entry.current ? 'page' : null,
      title: status ? statusLabel(entry) : null }, children);
  }
  function boardsRow() {
    var nav = data.nav || {}, list = nav.boards || [], box = el('div', { class: 'wb-list', id: 'uix-boards' });
    $('c-boards').setAttribute('aria-label', word('nav'));
    $('c-boards').append(el('span', { class: 'uix-lab', 'aria-hidden': 'true', text: word('nav') }), box);
    if (nav.index) box.append(boardLink(nav.index, bar('nav.index'), { current: board.kind === 'index' }));
    list.forEach(function (entry) {
      if (entry.file === nav.index) return;
      box.append(boardLink(entry.file, (entry.step === undefined ? '' : entry.step + ' · ') + entry.title, entry));
    });
    if (nav.twin) {
      box.append(boardLink(nav.twin.file, bar('nav.twin') + ' · ' + nav.twin.title));
    }
    /* The list is one line that scrolls. A side fades while more boards are there. */
    var fade = function () {
      var room = box.getBoundingClientRect(), all = Array.prototype.map.call(box.children, function (one) { return one.getBoundingClientRect(); });
      var before = room.left - Math.min.apply(null, all.map(function (one) { return one.left; }));
      var after = Math.max.apply(null, all.map(function (one) { return one.right; })) - room.right;
      box.style.setProperty('--_before', (before > 1 ? 28 : 0) + 'px');
      box.style.setProperty('--_after', (after > 1 ? 28 : 0) + 'px');
    };
    box.addEventListener('scroll', fade, { passive: true });
    /* A mouse wheel moves the list while it can move. After that it moves the page again. */
    box.addEventListener('wheel', function (event) {
      if (event.deltaX || event.shiftKey || event.ctrlKey) return;
      var old = box.scrollLeft;
      box.scrollLeft += event.deltaY * (getComputedStyle(box).direction === 'rtl' ? -1 : 1);
      if (box.scrollLeft !== old) event.preventDefault();
    }, { passive: false });
    /* This board comes into view when the list appears or gets another width. */
    new ResizeObserver(function () {
      var here = box.querySelector('[aria-current]'), room = box.getBoundingClientRect(), at = here && here.getBoundingClientRect();
      if (at && room.width) box.scrollLeft += at.left + at.width / 2 - room.left - room.width / 2;
      if (room.width) fade();
    }).observe(box);
  }
  /* The bar is folded to its title row, the active choices and the self-check: when the reader asks for it, when the
     window is small, and when the page is scrolled. While it is stuck to the top, the space after it makes up for every
     change of its height, so the page under it does not move. */
  var small = window.matchMedia('(max-width: 700px), (max-height: 560px)');
  var fold = { min: false, stuck: false, open: false, view: false, base: 0, from: 0 };
  function foldStore(value) {
    try {
      if (value) localStorage.setItem(KEYS.project + ':bar', JSON.stringify(value));
      else return JSON.parse(localStorage.getItem(KEYS.project + ':bar')) || {};
    } catch (error) { /* Not stored. */ }
    return {};
  }
  function folded() { return fold.stuck ? !fold.open : fold.min; }
  function drawFold() {
    var wrap = document.querySelector('.wb'), button = $('uix-min'), now = folded();
    /* A control that is about to disappear gives the focus to the button that brings it back. */
    var lost = now && wrap.contains(document.activeElement) && document.activeElement.closest('.grp, .wb-nav, #uix-view');
    wrap.toggleAttribute('data-min', now);
    wrap.toggleAttribute('data-stuck', fold.stuck);
    wrap.toggleAttribute('data-view', fold.view);
    button.setAttribute('aria-expanded', String(!now));
    button.textContent = word(now ? 'show' : 'hide');
    button.setAttribute('aria-label', word(now ? 'showAll' : 'hideAll'));
    $('uix-view').setAttribute('aria-expanded', String(fold.view));
    if (lost) button.focus({ preventScroll: true });
    var room = fold.stuck ? fold.base - wrap.getBoundingClientRect().height : 0;
    $('uix-room').style.blockSize = Math.max(0, room) + 'px';
    wrap.style.marginBlockEnd = Math.min(0, room) + 'px';
  }
  function onScroll() {
    var wrap = document.querySelector('.wb'), at = window.scrollY;
    if (!fold.stuck && at > 40) {
      fold.base = wrap.getBoundingClientRect().height; fold.stuck = true; fold.open = false; drawFold();
    } else if (fold.stuck && at < 8) {
      fold.stuck = fold.open = false; drawFold();
    } else if (fold.open && Math.abs(at - fold.from) > 80) { fold.open = false; drawFold(); }
  }
  function foldButtons() {
    var stored = foldStore();
    fold.min = small.matches || stored.min === true;
    fold.view = stored.view === true;
    var keep = function () { foldStore({ min: small.matches ? stored.min === true : fold.min, view: fold.view }); };
    var button = el('button', { type: 'button', class: 'wb-btn uix-min', id: 'uix-min' });
    button.addEventListener('click', function () {
      if (fold.stuck) { fold.open = !fold.open; fold.from = window.scrollY; } else { fold.min = !fold.min; keep(); }
      drawFold();
    });
    $('wb-title').after(button, el('p', { class: 'uix-now', id: 'uix-now' }));
    document.querySelector('.wb').after(el('div', { id: 'uix-room' }));
    var view = el('button', { type: 'button', class: 'wb-btn uix-view', id: 'uix-view' });
    view.addEventListener('click', function () { fold.view = !fold.view; keep(); drawFold(); });
    document.querySelector('.wb-row2[data-row="check"]').prepend(view);
    drawFold();
    window.addEventListener('scroll', onScroll, { passive: true });
    small.addEventListener('change', function () { fold.min = small.matches || foldStore().min === true; drawFold(); });
    new ResizeObserver(function () { if (fold.stuck) drawFold(); }).observe(document.querySelector('.wb'));
  }
  /* The active choices in words, for the folded bar, and the mark on "View checks". */
  function choices() {
    var label = function (list, id) { var found = list.filter(function (one) { return one.id === id; })[0]; return found && found.label; };
    var list = [label(data.langs, S.lang), label(themeChoices(), S.theme)];
    if (!FLUID) {
      if (devices.length) list.push(label(deviceChoices(), S.dev));
      if (screens.length > 1) list.push(label(screens, S.scr));
      list.push(label(screenOf(S.scr).states || [], S.st));
      (data.axes || []).forEach(function (axis) { if (axis.values.length > 1) list.push(label(axis.values, S.ax[axis.id])); });
    }
    var changed = Object.keys(A11Y).filter(function (name) { return String(S.a11y[name]) !== A11Y[name][0]; });
    changed.forEach(function (name) { list.push(bar('grp.' + name) + ': ' + bar(name + '.' + S.a11y[name])); });
    $('uix-now').replaceChildren.apply($('uix-now'), list.filter(Boolean).map(function (text) { return el('bdi', { text: text }); }));
    var view = $('uix-view');
    view.textContent = word('view') + (changed.length ? ' · ' + amount('changed', changed.length) : '');
    view.toggleAttribute('data-on', changed.length > 0);
  }
  function banner() {
    var errors = data.errors || [], box = $('uix-banner');
    if (!errors.length) return;
    var list = el('ul');
    errors.slice(0, MAX_ISSUES_SHOWN).forEach(function (line) { list.append(el('li', { dir: 'ltr', text: line })); });
    box.replaceChildren(el('p', { text: bar('banner.draft', { n: errors.length }) }), list);
    if (errors.length > MAX_ISSUES_SHOWN) box.append(el('p', { text: word('gone', { n: errors.length - MAX_ISSUES_SHOWN }) }));
    box.hidden = false;
  }
  function note() {
    var box = $('uix-note');
    box.setAttribute('aria-label', word('note'));
    box.innerHTML = data.note || '';
    Array.prototype.forEach.call(box.children, function (one) { if (!one.dir) one.dir = 'auto'; });
    box.hidden = !String(data.note || '').trim();
  }

  /* ---------------------------------------------------------------- stage and frames */

  var frames = {};      /* device id: {device, iframe, shell, badge, ready} */
  var results = {};     /* device id: the last self-check result */
  var turn = 0;         /* number of the last render; an older answer is ignored */
  var waiting = null;   /* set while "Check all" waits for answers */

  function deviceBlock(device) {
    var fluid = device.id === 'fluid', size = device.w + ' × ' + device.h;
    var iframe = el('iframe', { class: 'frame', 'data-f': device.id });
    var shell = el('div', { class: 'shell' }, [iframe]), badge = null, section;
    if (fluid) {
      iframe.title = board.title;
      iframe.style.cssText = 'width:100%;height:600px';
      shell.setAttribute('data-fluid', '');
      section = el('section', { class: 'dev', 'data-dev': device.id }, [shell]);
      section.style.setProperty('--dw', '100%');
    } else {
      iframe.title = device.label + ', ' + device.w + ' by ' + device.h;
      iframe.setAttribute('width', device.w);
      iframe.setAttribute('height', device.h);
      iframe.style.cssText = 'width:' + device.w + 'px;height:' + device.h + 'px';
      shell.style.aspectRatio = device.w + '/' + device.h;
      badge = el('em', { class: 'dev-chk', 'data-level': 'none', text: '…' });
      section = el('section', { class: 'dev', 'data-dev': device.id }, [
        el('div', { class: 'dev-h' }, [el('b', { text: device.label }), el('span', { dir: 'ltr', text: size }), badge]), shell]);
      section.style.setProperty('--dw', device.w + 'px');
    }
    frames[device.id] = { device: device, iframe: iframe, shell: shell, badge: badge, ready: false };
    return section;
  }
  function shownDevices() {
    if (FLUID) return [fluidDevice];
    return S.dev === 'all' ? devices : devices.filter(function (device) { return device.id === S.dev; });
  }
  function buildStage() {
    var stage = $('stage'), list = shownDevices(), hand = [], rest = [];
    frames = {}; results = {};
    list.forEach(function (device) { (device.group === 'hand' && S.dev === 'all' ? hand : rest).push(device); });
    rest.sort(function (a, b) { return (a.group === 'tv') - (b.group === 'tv'); });
    stage.replaceChildren();
    if (hand.length) stage.append(el('div', { class: 'row2' }, hand.map(deviceBlock)));
    rest.forEach(function (device) { stage.append(deviceBlock(device)); });
    stage.style.maxWidth = !FLUID && list.length === 1 ? list[0].w + 'px' : '';
    fit();
    /* The document goes in after the element is in the page. */
    Object.keys(frames).forEach(function (id) { frames[id].iframe.srcdoc = data.frameDoc; });
  }
  function fit() {
    var origin = getComputedStyle($('stage')).direction === 'rtl' ? '100% 0' : '0 0';
    Object.keys(frames).forEach(function (id) {
      var frame = frames[id];
      if (id === 'fluid') return;
      frame.iframe.style.transformOrigin = origin;
      frame.iframe.style.transform = 'scale(' + frame.shell.clientWidth / frame.device.w + ')';
    });
  }
  function context(device, view) {
    var lang = data.langs.filter(function (one) { return one.id === view.lang; })[0];
    var rule = rules.filter(function (one) { return one.id === view.rule; })[0];
    var own = {};
    Object.keys(view.ax).forEach(function (id) { if (id !== 'role' && id !== 'data') own[id] = view.ax[id]; });
    return { lang: lang.id, dir: lang.dir, theme: concreteTheme(view.theme), device: device, screen: view.scr, state: view.st,
      role: view.ax.role || '', data: view.ax.data || 'normal', axes: own, motion: view.a11y.motion, text: view.a11y.text,
      rule: rule ? rule.demo : null };
  }
  /* The index and the design system also need what only the host knows. */
  function extras() {
    if (!FLUID) return undefined;
    return forFrames;
  }
  function send(id, view, fast) {
    var frame = frames[id];
    if (!frame || !frame.ready) return;
    frame.iframe.contentWindow.postMessage({ uix: 1, type: 'render', turn: turn, fast: Boolean(fast),
      ctx: context(frame.device, view), host: extras() }, '*');
  }
  function sendAll(view, fast) {
    turn += 1;
    Object.keys(frames).forEach(function (id) { send(id, view, fast); });
  }
  function vision() {
    Object.keys(frames).forEach(function (id) {
      frames[id].shell.style.filter = S.a11y.vision === 'none' ? '' : 'url(#uix-cb-' + S.a11y.vision + ')';
    });
  }
  /* A page that follows the window must not grow without end, whatever is on it. */
  function tall(height) { return Math.min(MAX_FLUID, Math.max(120, Math.ceil(Number(height) || 0))); }
  function render(rebuild) {
    stopAll();
    normalise();
    save();
    controls();
    results = {};
    if (rebuild || !Object.keys(frames).length) buildStage();
    vision();
    badge();
    sendAll(S);
  }

  /* Another board of the same folder, and nothing else. */
  function openBoard(file) {
    if (/^[\w.-]+\.html(?:#.*)?$/.test(file)) location.assign(file);
  }

  window.addEventListener('message', function (event) {
    var message = event.data;
    if (!message || message.uix !== 1) return;
    if (paper && paper.hear(event.source, message)) return;
    var id = Object.keys(frames).filter(function (one) { return frames[one].iframe.contentWindow === event.source; })[0];
    if (!id) return;
    if (message.type === 'ready') {
      frames[id].ready = true;
      send(id, S);
    } else if (message.type === 'go') {
      if (!has(screens, message.screen)) return;
      var changed = message.screen !== S.scr;
      forgetAddress();
      S.scr = message.screen;
      S.st = message.state || (changed ? '' : S.st);
      render();
    } else if (message.type === 'open') {
      openBoard(message.file);
    } else if (message.type === 'size' && id === 'fluid') {
      frames[id].iframe.style.height = tall(message.height) + 'px';
    } else if (message.type === 'check' && message.turn === turn) {
      if (waiting) waiting(id, message.result);
      else { results[id] = message.result; badge(); }
    }
  });

  /* ---------------------------------------------------------------- self-check: badge, report, copy, check all */

  var walked = null;    /* {lines, combos, skipped, silent, unmeasured} of the last "Check all" */

  function badge() {
    var ids = Object.keys(frames), done = ids.filter(function (id) { return results[id]; });
    var issues = 0, unmeasured = 0, where = [];
    ids.forEach(function (id) {
      var result = results[id], chip = frames[id].badge, count = result ? result.issues.length : 0;
      if (chip) {
        chip.dataset.level = !result ? 'none' : count ? 'bad' : 'ok';
        chip.textContent = result ? String(count) : '…';
        chip.title = result ? count ? amount('issues', count) : bar('check.ok') : word('running');
        chip.setAttribute('aria-label', chip.title);
      }
      if (!result) return;
      issues += count;
      unmeasured += result.unmeasured || 0;
      if (count) where.push(frames[id].device.label + ' ' + count);
    });
    var box = $('wb-badge');
    if (!done.length || done.length < ids.length) {
      box.dataset.level = 'none';
      box.textContent = word('running');
      return;
    }
    var text = issues ? amount('issues', issues) + ' · ' + where.join(', ')
      : bar('check.ok') + ' · ' + amount('frames', ids.length);
    box.dataset.level = issues ? 'bad' : 'ok';
    box.textContent = text + (unmeasured ? ' · ' + bar('check.unmeasured', { n: unmeasured }) : '');
  }
  function lines(result) {
    var head = [result.device, result.lang + ' ' + result.theme, (result.screen || '-') + '/' + (result.state || '-'),
      (result.role || '-') + ' ' + result.data + (Number(result.text) === 200 ? ' text200' : '')];
    return result.issues.map(function (issue) { return head.concat([issue.kind, issue.sel, issue.msg]).join(' | '); });
  }
  /* Plain English lines: the text is pasted into the chat and read by the agent. */
  function report() {
    var out = ['UIX-Map self-check · ' + board.id + ' · build ' + data.build + ' · ' + today()];
    var found = [], unmeasured = 0, answered = 0, ids = Object.keys(frames);
    ids.forEach(function (id) {
      if (!results[id]) return;
      answered += 1;
      unmeasured += results[id].unmeasured || 0;
      found = found.concat(lines(results[id]));
    });
    if (walked) {
      unmeasured += walked.unmeasured;
      walked.lines.forEach(function (line) { if (found.indexOf(line) === -1) found.push(line); });
    }
    out = out.concat(found);
    out.push('total: ' + found.length + ' issues, ' + answered + ' of ' + ids.length + ' frames answered');
    out.push('not measured: ' + unmeasured);
    if (walked) {
      out.push('check all: ' + walked.combos + ' combinations, ' + walked.skipped + ' skipped by the limit, ' +
        walked.silent + ' frames gave no answer in time' + (walked.stopped ? ', stopped by the user' : ''));
    }
    return out.join('\n');
  }

  function copied(button) {
    button.textContent = bar('check.copied');
    setTimeout(function () { button.textContent = bar('check.copy'); }, 2000);
  }
  function copyByCommand(text) {
    var area = el('textarea', { class: 'uix-vh', readonly: true, tabindex: '-1', 'aria-hidden': 'true' }), back = document.activeElement, ok = false;
    area.value = text;
    document.body.append(area);
    area.select();
    try { ok = document.execCommand('copy'); } catch (error) { ok = false; }
    area.remove();
    if (back && back.focus) back.focus();
    return ok;
  }
  function copyByHand(text) {
    var old = $('uix-copybox');
    if (old) old.remove();
    var area = el('textarea', { readonly: true, dir: 'ltr' });
    area.value = text;
    $('wb-check').append(el('label', { class: 'uix-copybox', id: 'uix-copybox' }, [el('span', { text: bar('check.select') }), area]));
    area.focus();
    area.select();
  }
  function copy() {
    var text = report(), button = $('wb-copy');
    var second = function () { if (copyByCommand(text)) copied(button); else copyByHand(text); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { copied(button); }, second);
    } else second();
  }

  function combinations() {
    var list = [], axis = function (id) { return (data.axes || []).filter(function (one) { return one.id === id; })[0]; };
    var values = function (id, screenId) { return axis(id) ? axisValues(axis(id), screenId).map(function (v) { return v.id; }) : [undefined]; };
    data.langs.forEach(function (lang) {
      data.themes.forEach(function (theme) {
        (FLUID || !screens.length ? [{ id: '', states: [] }] : screens).forEach(function (screen) {
          (screen.states.length ? screen.states : [{ id: '' }]).forEach(function (state) {
            values('role', screen.id).forEach(function (role) {
              values('data', screen.id).forEach(function (variant) {
                var ax = Object.assign({}, S.ax);
                if (role !== undefined) ax.role = role;
                if (variant !== undefined) ax.data = variant;
                list.push({ lang: lang.id, theme: theme.id, scr: screen.id, st: state.id, ax: ax, a11y: S.a11y, rule: null });
              });
            });
          });
        });
      });
    });
    return spread(list);
  }
  /* The limit may cut the list. So every screen and state comes first, each time in another language and theme;
     then the same again in the next pair; the other roles and data come last. */
  function spread(list) {
    var pairs = [], states = [], roles = [], first = {}, find = function (all, key) { var at = all.indexOf(key); return at === -1 ? all.push(key) - 1 : at; };
    var rank = list.map(function (one) {
      return [find(roles, one.ax.role + '|' + one.ax.data), find(states, one.scr + '|' + one.st), find(pairs, one.lang + '|' + one.theme)];
    });
    /* The first role and data of its own screen: a screen may leave out the first role of the board. */
    list.forEach(function (one, at) { if (first[one.scr] === undefined) first[one.scr] = rank[at][0]; });
    return list.map(function (one, at) {
      var mine = rank[at];
      return { one: one, key: [mine[0] === first[one.scr] ? 0 : 1, (mine[2] + mine[1] + mine[0]) % pairs.length, mine[0], mine[1], at] };
    }).sort(function (a, b) {
      for (var at = 0; at < a.key.length; at += 1) if (a.key[at] !== b.key[at]) return a.key[at] - b.key[at];
      return 0;
    }).map(function (entry) { return entry.one; });
  }
  var cancel = null;
  function stopAll() { if (cancel) cancel(); }
  function checkAll() {
    if (cancel) { cancel(); render(); return; }
    var button = $('wb-all'), all = combinations(), cap = (data.checks || {}).checkAllCap || 200;
    var list = all.slice(0, cap), at = 0, timer = 0;
    walked = { lines: [], combos: 0, skipped: all.length - list.length, silent: 0, unmeasured: 0, stopped: false };
    var end = function (stopped) {
      clearTimeout(timer);
      cancel = null; waiting = null;
      walked.stopped = stopped;
      button.textContent = bar('check.all');
      $('wb-badge').title = word('combos', { n: walked.combos }) + '. ' + word('skipped', { n: walked.skipped }) + '. ' +
        word('silent', { n: walked.silent }) + '.';
    };
    cancel = function () { end(true); };
    var step = function () {
      if (at >= list.length) { end(false); render(); summary(); return; }
      var ids = Object.keys(frames), left = ids.length;
      button.textContent = word('stop', { n: at + 1, m: list.length });
      var next = function () { clearTimeout(timer); waiting = null; at += 1; walked.combos = at; setTimeout(function () { if (cancel) step(); }, 0); };
      waiting = function (id, result) {
        lines(result).forEach(function (line) { if (walked.lines.indexOf(line) === -1) walked.lines.push(line); });
        walked.unmeasured += result.unmeasured || 0;
        left -= 1;
        if (!left) next();
      };
      timer = setTimeout(function () { walked.silent += left; next(); }, 500 * ids.length);
      sendAll(list[at], true);
    };
    step();
  }
  /* One line for a fault that many views show: how many views, then the first one. The copied report has them all. */
  function grouped(all) {
    var found = {}, order = [];
    all.forEach(function (line) {
      var part = line.split(' | '), key = [part[0], part[4], part[5]].join(' | ');
      if (!found[key]) { found[key] = { n: 0, first: part }; order.push(key); }
      found[key].n += 1;
    });
    return order.map(function (key) {
      var one = found[key], part = one.first;
      return part.slice(4).join(' | ') + ' (x' + one.n + ', first: ' + part.slice(0, 4).join(', ') + ')';
    });
  }
  /* What "Check all" found stays visible after the view is back. */
  function summary() {
    var line = $('uix-walk');
    if (!line) { line = el('span', { id: 'uix-walk', class: 'uix-lead' }); $('wb-all').after(line); }
    line.textContent = amount('issues', walked.lines.length) + ' · ' + word('combos', { n: walked.combos }) +
      (walked.skipped ? ' · ' + word('skipped', { n: walked.skipped }) : '') + (walked.silent ? ' · ' + word('silent', { n: walked.silent }) : '');
    var old = $('uix-found');
    if (old) old.remove();
    if (!walked.lines.length) return;
    $('wb-check').append(el('ul', { id: 'uix-found', class: 'uix-found', dir: 'ltr', tabindex: '0', 'aria-label': amount('issues', walked.lines.length) },
      grouped(walked.lines).map(function (text) { return el('li', { text: text }); })));
  }

  /* ---------------------------------------------------------------- print view */

  var paper = null;     /* the open print view: {hear, close} */
  var PAPER = { w: 690, h: 880, hand: 300, fluid: 1000 };      /* CSS pixels that fit on A4 and on Letter */

  function today() {
    var now = new Date(), two = function (n) { return (n < 10 ? '0' : '') + n; };
    return now.getFullYear() + '-' + two(now.getMonth() + 1) + '-' + two(now.getDate());
  }
  function facts(rows) {
    return el('dl', { class: 'uix-facts' }, rows.map(function (row) { return el('div', {}, [el('dt', { text: row[0] }), el('dd', {}, [el('bdi', { text: row[1] })])]); }));
  }
  /* Every screen and state in the language, theme, role and data that are chosen now. */
  function sheets() {
    var list = [];
    (FLUID || !screens.length ? [{ id: '', states: [] }] : screens).forEach(function (screen) {
      var ax = {};
      (data.axes || []).forEach(function (axis) { ax[axis.id] = pick(axisValues(axis, screen.id), S.ax[axis.id]); });
      ((screen.states || []).length ? screen.states : [{ id: '' }]).forEach(function (state) {
        shownDevices().forEach(function (device) {
          list.push({ device: device, name: [screen.label, state.label || state.id].filter(Boolean).join(' · '),
            view: { lang: S.lang, theme: S.theme, scr: screen.id, st: state.id, ax: ax, a11y: S.a11y, rule: null } });
        });
      });
    });
    return list;
  }
  function sheet(one) {
    var device = one.device, fluid = device.id === 'fluid', wide = fluid ? PAPER.fluid : device.w;
    var room = !fluid && device.group === 'hand' && device.w < device.h ? PAPER.hand : PAPER.w;
    one.scale = Math.min(1, room / wide, fluid ? 1 : PAPER.h / device.h);
    one.iframe = el('iframe', { class: 'frame', title: [one.name, device.label].filter(Boolean).join(', ') });
    one.iframe.style.cssText = 'width:' + wide + 'px;height:' + (fluid ? 600 : device.h) + 'px;transform-origin:0 0;transform:scale(' + one.scale + ')';
    one.shell = el('div', { class: 'shell', dir: 'ltr' }, [one.iframe]);
    one.shell.style.cssText = 'width:' + wide * one.scale + 'px;height:' + (fluid ? 600 : device.h) * one.scale + 'px';
    return el('figure', { class: 'uix-sheet', 'data-fluid': fluid }, [fluid ? null : el('figcaption', {}, [el('b', { dir: 'auto', text: one.name }), ' ',
      el('bdi', { text: device.label }), ' ', el('bdi', { dir: 'ltr', text: device.w + ' × ' + device.h })]), one.shell]);
  }
  function openPaper(ready) {
    if (paper) return;
    stopAll();
    normalise();
    var all = sheets(), cap = (data.checks || {}).checkAllCap || 200, list = all.slice(0, cap), done = 0, timer = 0;
    var label = function (rows, id) { return (rows.filter(function (row) { return row.id === id; })[0] || {}).label; };
    var approved = (board.effective || board.status) === 'approved', status = statusLabel({ effective: board.effective || board.status, stale: board.stale });
    var state = el('span', { role: 'status', text: word('drawing', { n: 0, m: list.length }) });
    var again = el('button', { type: 'button', class: 'wb-btn', disabled: true, text: bar('print') });
    var back = el('button', { type: 'button', class: 'wb-btn', text: word('back') });
    var line = [label(data.langs, S.lang), label(themeChoices(), S.theme)];
    (data.axes || []).forEach(function (axis) { line.push(label(axis.values, S.ax[axis.id])); });
    var cover = el('section', { class: 'uix-paper', id: 'uix-paper', 'aria-labelledby': 'uix-paper-h' }, [
      el('div', { class: 'uix-tools' }, [again, back, state]),
      el('h1', { id: 'uix-paper-h', text: bar('step') + ' ' + board.step + ' · ' + board.title }),
      facts([[word('project'), data.project.name], [word('board'), board.id], [word('version'), 'v' + board.version],
        [word('status'), approved ? status : status + ' · ' + bar('print.unsigned')], [word('build'), data.build], [bar('sign.date'), today()],
        [word('shown'), line.filter(Boolean).join(' · ')]]),
      all.length > list.length ? el('p', { class: 'uix-left', text: word('left', { n: all.length - list.length }) }) : null,
      el('div', { class: 'uix-sheets' }, list.map(sheet))]);
    var sign = el('section', { class: 'uix-sign', 'aria-labelledby': 'uix-sign-h' }, [el('h2', { class: 'uix-h', id: 'uix-sign-h', text: word('sign') }),
      facts([[bar('sign.name'), ''], [bar('sign.date'), ''], [word('signature'), '']]),
      el('p', { class: 'uix-lead', text: board.title + ' · ' + board.id + ' · v' + board.version + ' · ' + data.build })]);
    var mark = approved ? null : el('p', { class: 'uix-mark', 'aria-hidden': 'true', text: bar('print.unsigned') });
    var finish = function () {
      if (!timer) return;
      clearTimeout(timer);
      timer = 0;
      again.disabled = false;
      state.textContent = '';
      if (ready) ready();
    };
    /* The frames of the normal view are taken out: they would only cost memory now. */
    frames = {}; results = {};
    $('stage').replaceChildren();
    $('stage').before(cover);
    $('uix-summary').after(sign);
    /* On paper the mark stands in the margin of every page, where it covers nothing. An older browser keeps it over the page. */
    var margin = mark && window.CSSMarginRule ? el('style', { text: '@page{@bottom-center{content:' + JSON.stringify(mark.textContent) + '}}' }) : null;
    if (margin) { mark.classList.add('uix-screen'); document.head.append(margin); }
    if (mark) document.body.append(mark);
    document.body.toggleAttribute('data-print', true);
    document.documentElement.style.colorScheme = 'light';     /* the margins of the paper */
    again.addEventListener('click', function () { window.print(); });
    back.addEventListener('click', function () { paper.close(); });
    paper = {
      hear: function (from, message) {
        var one = list.filter(function (row) { return row.iframe.contentWindow === from; })[0];
        if (!one) return false;
        if (message.type === 'ready') {
          from.postMessage({ uix: 1, type: 'render', turn: 0, fast: true, ctx: context(one.device, one.view), host: extras() }, '*');
        } else if (message.type === 'open') {
          openBoard(message.file);
        } else if (message.type === 'size' && one.device.id === 'fluid') {
          var high = tall(message.height);
          one.iframe.style.height = high + 'px';
          one.shell.style.height = high * one.scale + 'px';
        } else if (message.type === 'check' && !one.drawn) {
          one.drawn = true;
          done += 1;
          state.textContent = word('drawing', { n: done, m: list.length });
          if (done === list.length) finish();
        }
        return true;
      },
      close: function () {
        clearTimeout(timer);
        [cover, sign, mark, margin].forEach(function (part) { if (part) part.remove(); });
        document.body.removeAttribute('data-print');
        document.documentElement.style.colorScheme = '';
        paper = null;
        try { history.replaceState(null, '', location.pathname + location.hash); } catch (error) { /* The address stays. */ }
        render(true);
        $('wb-print').focus();
      }
    };
    timer = setTimeout(finish, 4000 + 250 * list.length);
    list.forEach(function (one) { one.iframe.srcdoc = data.frameDoc; });
    window.scrollTo(0, 0);
    back.focus({ preventScroll: true });
  }

  /* ---------------------------------------------------------------- choices */

  function set(key, value) {
    var rebuild = false;
    if (key === 'lang' || key === 'theme' || key === 'st') S[key] = value;
    else if (key === 'scr') { S.scr = value; S.st = ''; }
    else if (key === 'dev') { rebuild = value !== S.dev; S.dev = value; }
    else if (key.indexOf('ax:') === 0) S.ax[key.slice(3)] = value;
    else if (key === 'rule') S.rule = S.rule === value ? null : value;
    else if (key in A11Y) S.a11y[key] = key === 'text' ? Number(value) : value;
    else return;
    if (key === 'scr' || key === 'st') forgetAddress();
    render(rebuild);
  }
  document.addEventListener('click', function (event) {
    var button = event.target.closest('.seg button[data-k]');
    if (button) set(button.dataset.k, button.dataset.v);
  });
  /* Arrow keys, Home and End move inside a group; Tab still reaches every button. */
  document.addEventListener('keydown', function (event) {
    var button = event.target.closest && event.target.closest('.seg button');
    if (!button || event.ctrlKey || event.metaKey || event.altKey) return;
    var all = Array.prototype.slice.call(button.parentElement.children), at = all.indexOf(button);
    var ahead = getComputedStyle(button.parentElement).direction === 'rtl' ? 'ArrowLeft' : 'ArrowRight';
    var behind = ahead === 'ArrowLeft' ? 'ArrowRight' : 'ArrowLeft';
    var to = event.key === ahead ? at + 1 : event.key === behind ? at - 1 : event.key === 'Home' ? 0 : event.key === 'End' ? all.length - 1 : null;
    if (to === null) return;
    event.preventDefault();
    all[(to + all.length) % all.length].focus();
  });

  function start() {
    var skip = el('a', { class: 'uix-skip', href: '#stage', text: word('skip') });
    document.body.prepend(skip);
    $('stage').tabIndex = -1;
    document.querySelector('.wb').setAttribute('aria-label', word('controls'));
    load();
    title();
    foldButtons();
    boardsRow();
    banner();
    note();
    $('wb-copy').textContent = bar('check.copy');
    $('wb-all').textContent = bar('check.all');
    $('wb-print').textContent = bar('print');
    $('wb-print').addEventListener('click', function () { openPaper(function () { window.print(); }); });
    $('wb-copy').addEventListener('click', copy);
    $('wb-all').addEventListener('click', checkAll);
    /* The address with ?print=1 is the printed form of the board. export.py opens it for a PDF. */
    if (new URLSearchParams(location.search).get('print') === '1') { controls(); openPaper(); } else render(true);
    window.addEventListener('hashchange', function () { if (!paper && fromAddress()) render(); });
    new ResizeObserver(fit).observe($('stage'));
    var themeChanged = function () { if (S.theme === 'system' && !paper) render(); };
    if (darkQuery.addEventListener) darkQuery.addEventListener('change', themeChanged);
    if (window.UIXSPEC) window.UIXSPEC.show(data, bar);
  }

  window.UIXHOST = { S: S, set: set, render: render, report: report, data: data };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else setTimeout(start, 0);
})();
