/* UIX-Map host: state, storage, header, frames, messages, self-check, print view.
   Classic scripts. look.js and devices.js come before this one, spec.js, panel.js and map.js after it, so the start waits for the document. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var look = window.UIXLOOK, el = look.el, icon = look.icon;
  var raw = $('uix-data').textContent, data = JSON.parse(raw), board = data.board || {};
  /* The frames get every name in all its languages. The board page uses the language of the reader. */
  var forFrames = JSON.parse(JSON.stringify({ project: data.project, board: board, nav: data.nav }));
  var KIND = board.kind, INDEX = KIND === 'index', FLUID = KIND !== 'screens';     /* fluid: one page that follows the window */
  var KEYS = { project: 'uixmap:' + data.project.id, board: 'uixmap:' + data.project.id + ':' + board.id, tool: 'uixmap:' + data.project.id + ':boards' };
  var A11Y = { motion: ['full', 'reduce'], text: ['100', '200'], vision: ['none', 'protan', 'deutan', 'tritan', 'achroma'] };
  var MAX_ISSUES_SHOWN = 10;
  var MAX_FLUID = 250000;                   /* CSS pixels */
  /* The tools for checking a board are only there with ?review=1 in the address. The owner never meets them. */
  var REVIEW = new URLSearchParams(location.search).get('review') === '1';

  /* Words of the board page that are not in bar.<lang>.json. */
  var WORDS = {
    en: { made: 'Made', edited: 'Last change', agreed: 'Approved', controls: 'Choices for the design', skip: 'Skip to the design', note: 'Project note', running: 'Self-check is running', stop: 'Stop ({n} of {m})', why: 'Why:', tryIt: 'Try:',
      page: 'Page', gone: '{n} more are in the build report.', combos: 'Combinations checked: {n}', changed: 'Last change',
      skipped: 'Combinations skipped by the limit: {n}', silent: 'Frames that gave no answer in time: {n}',
      issues_one: '1 issue', frames_one: '1 frame', size: 'Size', fit: 'Fit', real: '100%', grow: 'Expand', shut: 'This role does not open this screen', light: 'Light', dark: 'Dark', model: 'Device model', turn: 'Turn the device', keys: 'Show the keyboard', room: 'page {n}', roomT: 'What the system and the browser leave free for the page', shownAt: '{n}% of its real size',
      f_rule_one: 'UIX-Map rule applied', f_rule_other: 'UIX-Map rules applied', f_new_one: 'new rule from this board', f_new_other: 'new rules from this board', f_wait_one: 'point waits for you', f_wait_other: 'points wait for you',
      twin: 'The same page on the other side', sketch: 'From your sketch', moved: 'Beside the original',
      back: 'Back to the board', drawing: 'Drawing {n} of {m} frames', left: 'Frames left out by the limit: {n}', status: 'Status', build: 'Build', project: 'Project', board: 'Board',
      sign: 'Sign-off', signature: 'Signature', shown: 'Shown here', toText: 'Back to the text', unmark: 'Remove the border', nowhere: 'This part is not on the screen now' },
    ar: { made: 'أُنشئت', edited: 'آخر تعديل', agreed: 'اعتُمدت', controls: 'خيارات التصميم', skip: 'انتقل إلى التصميم', note: 'ملاحظة المشروع', running: 'الفحص الذاتي يعمل', stop: 'إيقاف ({n} من {m})', why: 'السبب:', tryIt: 'جرّب:',
      page: 'الصفحة', gone: 'الباقي ({n}) موجود في تقرير البناء.', combos: 'التركيبات المفحوصة: {n}', changed: 'آخر تغيير',
      skipped: 'تركيبات تركها الحد الأعلى: {n}', silent: 'إطارات لم ترد في الوقت: {n}',
      issues_one: 'مشكلة واحدة', issues_two: 'مشكلتان', issues_few: '{n} مشاكل', issues_many: '{n} مشكلة',
      frames_one: 'إطار واحد', frames_two: 'إطاران', frames_few: '{n} إطارات', frames_many: '{n} إطارا',
      size: 'الحجم', fit: 'ملائم', real: '100%', grow: 'وسّع العرض', shut: 'هذا الدور لا يفتح هذه الشاشة', light: 'فاتح', dark: 'داكن', model: 'نوع الجهاز', turn: 'أدر الجهاز', keys: 'أظهر لوحة المفاتيح', room: 'الصفحة {n}', roomT: 'ما يتركه النظام والمتصفح للصفحة', shownAt: '{n}% من حجمه الحقيقي',
      f_rule_one: 'قاعدة UIX-Map مطبقة', f_rule_few: 'قواعد UIX-Map مطبقة', f_rule_other: 'قاعدة UIX-Map مطبقة', f_new_one: 'قاعدة جديدة من هذه اللوحة', f_new_few: 'قواعد جديدة من هذه اللوحة', f_new_other: 'قاعدة جديدة من هذه اللوحة',
      f_wait_one: 'نقطة تنتظرك', f_wait_few: 'نقاط تنتظرك', f_wait_other: 'نقطة تنتظرك',
      twin: 'الصفحة نفسها في الجهة الأخرى', sketch: 'من رسمتك', moved: 'بجانب الأصل',
      back: 'ارجع إلى اللوحة', drawing: 'يُرسم الإطار {n} من {m}', left: 'إطارات تركها الحد الأعلى: {n}', status: 'الحالة', build: 'البناء', project: 'المشروع', board: 'اللوحة',
      sign: 'الاعتماد', signature: 'التوقيع', shown: 'المعروض هنا', toText: 'ارجع إلى الشرح', unmark: 'أزل الإطار', nowhere: 'هذا الجزء ليس على الشاشة الآن' }
  };
  var words = WORDS.en;

  function fill(text, vars) {
    return String(text).replace(/\{(\w+)\}/g, function (all, name) { return vars && name in vars ? vars[name] : all; });
  }
  /* The font of UIX-Map stands in the page once. A frame that wears our look gets it from here. */
  function frameDoc() { var FONT = ((document.querySelector('style') || {}).textContent || '').split('/*uix-font-end*/')[0]; return data.frameDoc.replace('/*uix-font*/', function () { return FONT.indexOf('@font-face') === -1 ? '' : FONT; }); }
  function bar(key, vars) { var text = (data.bar || {})[key]; return fill(text === undefined ? key : text, vars); }
  function word(key, vars) { return fill(words[key] || WORDS.en[key] || look.same(data.project.barLang)[key], vars); }
  /* A number with its noun. bar.<lang>.json holds the general form; the forms for one, two and a few are here. */
  var known, plural;
  function speak() {
    known = WORDS[data.project.barLang] || {};
    words = WORDS[data.project.barLang] || WORDS.en;
    plural = new Intl.PluralRules(known === words ? data.project.barLang : 'en');
  }
  speak();
  function amount(noun, n) {
    var form = noun + '_' + plural.select(n);
    if (form.slice(-4) === '_two' && !known[form]) form = noun + '_few';
    if (known[form]) return fill(known[form], { n: n });
    return words[noun + '_other'] ? word(noun + '_other', { n: n }) : bar('check.' + noun, { n: n });
  }
  function has(list, id) { return list.some(function (row) { return row.id === id; }); }

  /* ---------------------------------------------------------------- the language and the look of the board page */

  /* Settings of the reader for all boards of this project. They never touch the design. */
  var tool = { lang: '', theme: '', order: [], models: {}, view: 'cards' };
  var darkQuery = window.matchMedia('(prefers-color-scheme: dark)');
  function toolTheme() { return tool.theme || (darkQuery.matches ? 'dark' : 'light'); }
  /* Every name and word in the language of the reader, from the data as the build wrote it. */
  function adopt() {
    var bars = data.bars || {}, first = data.first || data.project.barLang;
    data = JSON.parse(raw);
    data.first = first;
    var lang = bars[tool.lang] || tool.lang === first ? tool.lang : first;
    if (bars[lang]) data.bar = bars[lang];
    data.project.barLang = lang;
    data.project.barDir = lang === first ? data.project.barDir : /^(ar|ckb|fa|he|ur|ps|sd|ug|yi|dv)\b/.test(lang) ? 'rtl' : 'ltr';
    board = data.board || {};
    [data.project, board, data.nav, data.screens, data.axes, (data.spec || {}).contents].forEach(function (one) { look.rename(one, lang); });
    /* The number of a board is its place in the list, so it is the same here, in the list and on the index. */
    var mine = look.gather(data.nav || {}).filter(function (one) { return one.current; })[0];
    if (mine) { board.step = mine.step; board.part = mine.part; board.title = mine.title; }
    (data.axes || []).forEach(function (axis) {
      if (axis.id !== 'role' && axis.id !== 'data') return;
      axis.label = bar('grp.' + axis.id);
      if (axis.id === 'data') axis.values.forEach(function (value) { if ((data.bar || {})['data.' + value.id]) value.label = bar('data.' + value.id); });
    });
    speak();
    devices = FLUID ? [] : data.devices || [];
    screens = data.screens || [];
    rules = (data.rules || []).filter(function (rule) { return rule.demo; });
    fluidDevice.label = word('page');
    var root = document.documentElement;
    root.lang = data.project.barLang;
    root.dir = data.project.barDir;
    root.dataset.ui = paper ? 'light' : toolTheme();
  }
  function setTool(key, value) {
    tool[key] = value;
    store(KEYS.tool, { v: 1, lang: tool.lang, theme: tool.theme, order: tool.order, models: tool.models, view: tool.view });
    adopt();
    keepFocus(chrome);
    if (key === 'order') buildStage(); else fit();
    if (key === 'lang' || key === 'theme') sendAll(S); else if (key === 'models') render();
    follow();
  }

  /* ---------------------------------------------------------------- what the board offers */

  var devices = [], screens = [], rules = [];
  var fluidDevice = { id: 'fluid', label: '', w: 0, h: 0, touch: false, touchMin: 24, group: 'desk' };

  function themeChoices() {
    var list = (data.themes || []).slice();
    if (data.systemTheme && list.length > 1) list.push({ id: 'system', label: bar('theme.system') });
    return list;
  }
  /* The devices in the order of the reader. One that the reader has not placed yet comes last. */
  function ordered() {
    var place = function (device) { var at = tool.order.indexOf(device.id); return at === -1 ? 1000 + devices.indexOf(device) : at; };
    return devices.slice().sort(function (a, b) { return place(a) - place(b); });
  }
  function deviceChoices() { var devices = ordered(); return devices.length > 1 ? [{ id: 'all', label: bar('dev.all') }].concat(devices) : devices; }
  function screenOf(id) { return screens.filter(function (screen) { return screen.id === id; })[0] || screens[0] || { id: '', states: [] }; }
  /* A screen may narrow the Role axis to the roles that can open it. */
  function axisValues(axis, screenId) {
    var roles = axis.id === 'role' && screenOf(screenId).roles;
    if (!roles || !roles.length) return axis.values;
    var kept = axis.values.filter(function (value) { return roles.indexOf(value.id) !== -1; });
    return kept.length ? kept : axis.values;
  }

  /* ---------------------------------------------------------------- state and storage */

  var S = { v: 1, lang: '', theme: '', dev: '', scr: '', st: '', ax: {}, a11y: { motion: 'full', text: 100, vision: 'none' }, rule: null, size: 'fit', turned: {}, keys: {}, models: {} };

  function readStore(key) {
    try { var value = JSON.parse(localStorage.getItem(key)); return value && value.v === 1 ? value : {}; } catch (error) { return {}; }
  }
  function store(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (error) { /* No storage: the choices last until the page closes. */ }
  }
  function save() {
    store(KEYS.board, { v: 1, dev: S.dev, scr: S.scr, st: S.st, ax: S.ax, size: S.size, turned: S.turned, keys: S.keys, models: S.models });
    store(KEYS.project, { v: 1, lang: S.lang, theme: S.theme, a11y: S.a11y });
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
    S.size = S.size === 'real' ? 'real' : 'fit';
    if (!rules.some(function (rule) { return rule.id === S.rule; })) S.rule = null;
  }
  function plainObject(value) { return value && typeof value === 'object' && !Array.isArray(value) ? value : {}; }
  function load() {
    var project = readStore(KEYS.project), own = readStore(KEYS.board);
    S.lang = project.lang; S.theme = project.theme; S.a11y = REVIEW ? project.a11y || {} : {};
    S.dev = own.dev; S.scr = own.scr; S.st = own.st; S.ax = own.ax || {};
    S.size = own.size; S.turned = plainObject(own.turned); S.keys = plainObject(own.keys); S.models = plainObject(own.models);
    fromAddress();
    normalise();
  }
  /* A journey links to one screen and state: board.html#s=list&st=empty. */
  /* A figure of the head, and the list of all rules, lead to a part of the explanation: board.html#rules. */
  function toRules() {
    var id = { '#rules': 'method', '#new': 'owner', '#waits': 'waits' }[location.hash], part = id && document.getElementById('uix-part-' + id);
    if (part) window.UIXSPEC.reach(part, true);
  }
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

  function concreteTheme(id) {
    if (id !== 'system') return id;
    var find = function (kind) { return data.themes.filter(function (theme) { return theme.kind === kind; })[0]; };
    var theme = darkQuery.matches ? find('dark') || find('dim') : find('light');
    return (theme || data.themes[0]).id;
  }

  /* ---------------------------------------------------------------- header */

  /* Buttons stay in place when only the choice changes, so the keyboard focus is never lost. */
  function segment(box, key, items, current) {
    var signature = JSON.stringify(items.map(function (item) { return [item.id, item.label]; }));
    if (box.dataset.sig !== signature) {
      box.dataset.sig = signature;
      box.replaceChildren.apply(box, items.map(function (item) {
        return el('button', { type: 'button', 'data-k': key, 'data-v': item.id, 'data-w': item.icon ? null : item.short || item.label, lang: item.lang, dir: item.dir || 'auto', title: item.icon ? item.label : null,
          'aria-label': item.icon ? item.label : null, text: item.icon ? null : item.short || item.label }, item.icon ? [icon(item.icon)] : []);
      }));
    }
    Array.prototype.forEach.call(box.children, function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.v === String(current)));
      if (key !== 'ax:role') return;
      button.disabled = Boolean((items.filter(function (item) { return item.id === button.dataset.v; })[0] || {}).off);
      if (button.disabled) button.title = word('shut'); else button.removeAttribute('title');
    });
  }
  /* A group of choices: its name stands in its border, and every choice is in sight. Fewer than two choices need no group. */
  function group(place, name, key, label, items, current, least) {
    var box = $('c-' + name);
    if (!box) {
      box = el('div', { class: 'seg', id: 'c-' + name });
      $(place).append(el('div', { class: 'grp', role: 'group', 'data-grp': name }, [el('span', { 'aria-hidden': 'true' }), box]));
    }
    var holder = box.parentElement;
    holder.setAttribute('aria-label', label);
    holder.firstElementChild.textContent = label;
    holder.hidden = items.length < (least || 2);
    segment(box, key, items, current);
    return holder;
  }
  function a11yItems(name) { return A11Y[name].map(function (id) { return { id: id, label: bar(name + '.' + id) }; }); }

  /* The order is one rule for every board: first what all boards share, then what stays the same on this board, then what follows from another choice. */
  function controls() {
    if (!INDEX) {
      var short = data.langs.every(function (lang) { return lang.id.length <= 3; });
      group('uix-own', 'lang', 'lang', bar('grp.lang'), data.langs.map(function (lang) {
        return { id: lang.id, label: lang.label, short: short && data.langs.length > 1 ? lang.id.toUpperCase() : lang.label, lang: lang.id, dir: lang.dir };
      }), S.lang);
      var marks = { light: 'sun', dark: 'moon', system: 'auto' }, themes = themeChoices(), plainThemes = themes.every(function (theme) { return marks[theme.id]; });
      group('uix-own', 'theme', 'theme', bar('grp.theme'), themes.map(function (theme) {
        return { id: theme.id, label: theme.label, icon: plainThemes ? marks[theme.id] : null };
      }), S.theme);
    }
    if (!FLUID) {
      $('uix-own').classList.add('uix-line');
      group('uix-own', 'size', 'size', word('size'), [{ id: 'fit', label: word('fit') }, { id: 'real', label: word('real') }], S.size);
      group('uix-own', 'dev', 'dev', bar('grp.dev'), window.UIXBIG.on ? ordered() : deviceChoices(), window.UIXBIG.on || S.dev);
      var follows = function (axis) { return axis.id === 'role' && screens.some(function (screen) { return screen.roles && screen.roles.length; }); };
      var axes = function (late) {
        return (data.axes || []).filter(function (axis) { return follows(axis) === late; }).map(function (axis) {
          /* Every value stays in sight. One that this step does not have can not be pressed, so the groups after it do not move. */
          var open = axisValues(axis, S.scr);
          return group('uix-ctl', 'ax-' + axis.id, 'ax:' + axis.id, axis.label || bar('grp.' + axis.id), axis.values.map(function (value) { return Object.assign({ off: open.indexOf(value) === -1 }, value); }), S.ax[axis.id]);
        });
      };
      var line = axes(false), steady;
      line.push(group('uix-ctl', 'rules', 'rule', bar('grp.rules'), rules.map(function (rule) { return { id: rule.id, label: rule.name || rule.id }; }), S.rule, 1));
      steady = line.length;
      line.push(group('uix-ctl', 'scr', 'scr', bar('grp.scr'), screens, S.scr));
      line = line.concat(axes(true));
      /* The states are always there: they say which states exist. */
      line.push(group('uix-ctl', 'st', 'st', bar('grp.st'), screenOf(S.scr).states || [], S.st, 1));
      pack(line, steady);
      ruleText();
    }
    if (REVIEW) Object.keys(A11Y).forEach(function (name) { group('uix-review', name, name, bar('grp.' + name), a11yItems(name), S.a11y[name]); });
    $('uix-ctl').hidden = !$('uix-ctl').querySelector('.grp:not([hidden])');
    stick();
  }
  /* Two lines of choices stay as they are. When a third is needed, the groups of the board move up, in their order, into the free end of the line of the shared ones.
     The count is made once for a width, with the longest states of any step, so no choice ever moves a group. */
  var packed = { key: '' };
  function linesOf(widths, room, gap) {
    var n = widths.length ? 1 : 0, at = 0;
    widths.forEach(function (width) {
      if (at && at + gap + width > room) { n += 1; at = 0; }
      at += (at ? gap : 0) + width;
      if (width > room) { n += Math.ceil(width / room) - 1; at = room; }
    });
    return n;
  }
  function wide(node) {
    var old = node.style.cssText;
    node.style.cssText = 'inline-size:max-content;max-inline-size:none;flex:none';
    var size = node.getBoundingClientRect().width + 0.05;
    node.style.cssText = old;
    return size;
  }
  /* The room that a group needs at its longest: the states of the longest step, and every role. */
  function longest(place, node) {
    var name = node.dataset.grp, lists = name === 'st' ? screens.map(function (screen) { return screen.states || []; })
      : (data.axes || []).filter(function (axis) { return 'ax-' + axis.id === name; }).map(function (axis) { return axis.values; });
    return Math.max.apply(null, lists.map(function (list) {
      var copy = el('div', { class: 'grp', style: 'position:absolute;visibility:hidden;inline-size:max-content' }, [el('div', { class: 'seg' }, list.map(function (one) { return el('button', { type: 'button', tabindex: '-1', 'data-w': one.label, text: one.label }); }))]);
      place.append(copy);
      var size = copy.getBoundingClientRect().width + 0.05;
      copy.remove();
      return size;
    }).concat(wide(node)));
  }
  /* How many groups go up, in this order, before two lines are enough or the shared line is full. */
  function climb(up, down, room, gap) {
    var first = linesOf(up, room, gap), n = 0, total = function () { return linesOf(up, room, gap) + linesOf(down.slice(n), room, gap); };
    while (n < down.length && total() > 2) {
      if (up.length && linesOf(up.concat(down[n]), room, gap) > first) break;
      up = up.concat(down[n]);
      n += 1;
    }
    return { n: n, lines: total() };
  }
  /* The groups that never change may change places with each other, so that a short one fills the end of a line. The step and what follows from it keep their order. */
  function filled(up, down, steady, room, gap) {
    var at = 0, left = down.slice(0, steady).map(function (size, place) { return place; }), out = [];
    up.forEach(function (size) { at = at && at + gap + size <= room ? at + gap + size : size; });
    while (left.length) {
      var next = left.filter(function (place) { return !at || at + gap + down[place] <= room; })[0];
      if (next === undefined) { at = 0; continue; }
      at += (at ? gap : 0) + down[next];
      left.splice(left.indexOf(next), 1);
      out.push(next);
    }
    return out.concat(down.slice(steady).map(function (size, place) { return steady + place; }));
  }
  function pack(line, steady) {
    var own = $('uix-own'), ctl = $('uix-ctl'), key = [document.documentElement.clientWidth, document.fonts ? document.fonts.status : '', data.project.barLang].join();
    if (packed.key === key) return;
    line.forEach(function (node) { ctl.append(node); });
    ctl.hidden = false;
    var seen = line.filter(function (node) { return !node.hidden; }), style = getComputedStyle(ctl), gap = parseFloat(style.columnGap) || 0;
    var room = ctl.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    var up = Array.prototype.filter.call(own.children, function (node) { return !node.hidden; }).map(wide);
    var down = seen.map(function (node) { return longest(ctl, node); }), size = function (node) { return down[seen.indexOf(node)]; };
    var order = filled(up, down, line.slice(0, steady).filter(function (node) { return !node.hidden; }).length, room, gap);
    var plain = climb(up, down, room, gap), full = climb(up, order.map(function (place) { return down[place]; }), room, gap);
    var ready = full.lines < plain.lines ? order.map(function (place) { return seen[place]; }) : seen, n = Math.min(full.lines, plain.lines) === plain.lines ? plain.n : full.n, at = 0;
    Array.prototype.forEach.call(document.querySelectorAll('.uix-break'), function (node) { node.remove(); });
    ready.forEach(function (node, place) {
      node.dataset.most = size(node);
      if (place < n) { own.append(node); return; }
      /* A group that needs a new line at its longest starts there always, so it does not jump when the step changes. */
      if (at && at + gap + size(node) > room) { ctl.append(el('i', { class: 'uix-break' })); at = 0; }
      at += (at ? gap : 0) + size(node);
      ctl.append(node);
    });
    packed.key = key;
  }
  function ruleText() {
    var line = $('uix-rule'), rule = rules.filter(function (one) { return one.id === S.rule; })[0];
    line.hidden = !rule;
    if (!rule) return;
    line.replaceChildren(el('b', { class: 'uix-code', text: rule.id }), ' ', el('span', { dir: 'auto', text: rule.text || '' }));
    if (rule.why) line.append(' ', el('span', { dir: 'auto', text: word('why') + ' ' + rule.why }));
    if (rule.try) line.append(' ', el('span', { dir: 'auto', text: word('tryIt') + ' ' + rule.try }));
  }

  function staleReason(stale) { return stale && typeof stale === 'object' ? stale.reason : stale; }
  function statusLabel(entry) {
    var text = bar('status.' + entry.effective), reason = entry.effective === 'stale' && staleReason(entry.stale);
    return reason ? text + ' (' + bar('stale.' + reason) + ')' : text;
  }
  function statusOf(entry) { return { effective: entry.effective || entry.status || 'todo', stale: entry.stale }; }
  function wasSeen() { return Boolean(board.seen && board.seen.build && board.seen.build === data.build); }
  function nice(text) { return look.nice(text, data.project.barLang); }
  function logo() {
    var mark = data.project.logo, box = el('span', { class: 'uix-logo', 'aria-hidden': 'true' });
    if (!mark) return null;
    if (mark.svg) box.innerHTML = mark.svg; else box.append(el('img', { alt: '', srcset: mark.uri + ' 1x' }));
    return box;
  }
  function header() {
    var nav = data.nav || {}, now = statusOf(board), at = board.at || board.changed;
    var own = $('uix-own'), ctl = $('uix-ctl'), key = [document.documentElement.clientWidth, document.fonts ? document.fonts.status : '', data.project.barLang].join();
    if (packed.key === key) return;
    line.forEach(function (node) { ctl.append(node); });
    ctl.hidden = false;
    var seen = line.filter(function (node) { return !node.hidden; }), style = getComputedStyle(ctl), gap = parseFloat(style.columnGap) || 0;
    var room = ctl.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    var up = Array.prototype.filter.call(own.children, function (node) { return !node.hidden; }).map(wide);
    var down = seen.map(function (node) { return longest(ctl, node); }), size = function (node) { return down[seen.indexOf(node)]; };
    var order = filled(up, down, line.slice(0, steady).filter(function (node) { return !node.hidden; }).length, room, gap);
    var plain = climb(up, down, room, gap), full = climb(up, order.map(function (place) { return down[place]; }), room, gap);
    var ready = full.lines < plain.lines ? order.map(function (place) { return seen[place]; }) : seen, n = Math.min(full.lines, plain.lines) === plain.lines ? plain.n : full.n, at = 0;
    Array.prototype.forEach.call(document.querySelectorAll('.uix-break'), function (node) { node.remove(); });
    ready.forEach(function (node, place) {
      node.dataset.most = size(node);
      if (place < n) { own.append(node); return; }
      /* A group that needs a new line at its longest starts there always, so it does not jump when the step changes. */
      if (at && at + gap + size(node) > room) { ctl.append(el('i', { class: 'uix-break' })); at = 0; }
      at += (at ? gap : 0) + size(node);
      ctl.append(node);
    });
    packed.key = key;
  }
  function ruleText() {
    var line = $('uix-rule'), rule = rules.filter(function (one) { return one.id === S.rule; })[0];
    line.hidden = !rule;
    if (!rule) return;
    line.replaceChildren(el('b', { class: 'uix-code', text: rule.id }), ' ', el('span', { dir: 'auto', text: rule.text || '' }));
    if (rule.why) line.append(' ', el('span', { dir: 'auto', text: word('why') + ' ' + rule.why }));
    if (rule.try) line.append(' ', el('span', { dir: 'auto', text: word('tryIt') + ' ' + rule.try }));
  }

  function staleReason(stale) { return stale && typeof stale === 'object' ? stale.reason : stale; }
  function statusLabel(entry) {
    var text = bar('status.' + entry.effective), reason = entry.effective === 'stale' && staleReason(entry.stale);
    return reason ? text + ' (' + bar('stale.' + reason) + ')' : text;
  }
  function statusOf(entry) { return { effective: entry.effective || entry.status || 'todo', stale: entry.stale }; }
  function wasSeen() { return Boolean(board.seen && board.seen.build && board.seen.build === data.build); }
  function nice(text) { return look.nice(text, data.project.barLang); }
  function logo() {
    var mark = data.project.logo, box = el('span', { class: 'uix-logo', 'aria-hidden': 'true' });
    if (!mark) return null;
    if (mark.svg) box.innerHTML = mark.svg; else box.append(el('img', { alt: '', srcset: mark.uri + ' 1x' }));
    return box;
  }
  function header() {
    var nav = data.nav || {}, now = statusOf(board), at = board.at || board.changed;
    var gear = el('button', { type: 'button', class: 'uix-gear', id: 'uix-gear', 'aria-expanded': 'false', 'aria-controls': 'uix-set' }, [icon('set'), el('span', { text: word('settings') })]);
    var own = $('uix-own') || el('div', { class: 'uix-own', id: 'uix-own' });
    var full = board.step + ' ' + board.title, said = statusLabel(now) + (at ? ', ' + nice(at) : '');
    $('uix-top').replaceChildren(look.lead({ wide: look.longest((nav.boards || []).concat([board]).map(function (one) { return one.title; })), title: INDEX ? data.project.name : board.title, project: INDEX,
      mark: INDEX ? logo() : look.mark(now.effective, board.step), back: INDEX || !nav.index ? null : [nav.index, word('nav')], more: { title: full + ' (' + said + '). ' + word('menu'), said: said + '. ' + word('menu') }, gear: look.gear(data.project.barLang) }),
    INDEX ? el('div', { class: 'uix-about', id: 'uix-about' }) : own);
    $('uix-ctl').setAttribute('aria-label', word('controls'));
  }
  /* The head of the page: one useful line, what the rules gave this board, what waits for the reader, and one related board.
     What the bar above already shows (devices, screens, states, roles) is not counted again (BD52). */
  function figures() {
    var out = [], add = function (noun, n, to) { out.push([n, amount('f_' + noun, n), n ? '#' + to : null]); };
    var given = (data.spec || {}).rules, sum = (given || {}).coverage, fresh = window.UIXSPEC.fresh(data).length;
    if (sum) add('rule', (sum.applied || 0) + (sum.inherited || 0) + (sum.kept || 0), 'rules');
    if (given || fresh) add('new', fresh, 'new');
    add('wait', window.UIXSPEC.waits(data).length, 'waits');
    return out;
  }
  function related() {
    var nav = data.nav || {}, list = nav.boards || [], at = list.map(function (row) { return row.current; }).indexOf(true);
    if (nav.twin) return { file: nav.twin.file, over: word('twin'), title: nav.twin.title };
    var next = at === -1 ? null : list.slice(at + 1).filter(function (row) { return statusOf(row).effective !== 'todo' && statusOf(row).effective !== 'retired'; })[0];
    return next ? { file: next.file, over: word('next'), title: next.step + ' ' + next.title } : null;
  }
  /* What the board is now and since when: made, last changed, approved. A time nobody recorded is not shown. */
  function times() {
    return [['made', board.made], ['edited', board.edited || board.changed], ['agreed', board.approvedAt]].filter(function (row) { return row[1]; }).map(function (row) { return [word(row[0]), row[1], nice(row[1])]; });
  }
  function extras() {
    return [el('span', { class: 'uix-num', text: word('version') + ' ' + board.version }),
      (data.nav || {}).sketch ? el('a', { href: data.nav.sketch.file, title: data.nav.sketch.title, text: word(data.nav.sketch.kind === 'moved' ? 'moved' : 'sketch') }) : null, data.project.demo ? el('span', { text: bar('meta.demo') }) : null, REVIEW && !wasSeen() ? el('span', { text: bar('check.unseen') }) : null];
  }
  function pageHead() {
    if (INDEX) return;
    var now = statusOf(board);
    $('uix-head').replaceChildren(look.head({ part: look.partOf(board), no: board.step, title: board.title, line: window.UIXSPEC.intro(data) || (board.purposes || {})[data.project.barLang] || (data.summary || [])[0],
      status: [now.effective, statusLabel(now)], times: times(), facts: extras(), figures: figures(), link: related() }));
  }
  function footer() { look.foot($('uix-foot'), data.project.barLang, data.project.style); }
  /* The header stays in sight only where it leaves enough room for the design. */
  function stick() {
    var wrap = $('wb'), high = wrap.getBoundingClientRect().height, on = window.innerWidth > 1000 && high < window.innerHeight * 0.26;
    wrap.toggleAttribute('data-stick', on);
    document.documentElement.style.setProperty('--_bar', (on ? Math.round(high) : 0) + 'px');
  }
  function reviewTools() {
    if (!REVIEW || $('wb-check')) return;
    $('uix-review').hidden = false;
    $('uix-review').append(el('div', { class: 'wb-check', id: 'wb-check', role: 'status', 'aria-live': 'polite' }, [el('b', { class: 'wb-badge', id: 'wb-badge', 'data-level': 'none' }),
      el('button', { type: 'button', class: 'wb-btn', id: 'wb-copy' }), el('button', { type: 'button', class: 'wb-btn', id: 'wb-all' }), el('button', { type: 'button', class: 'wb-btn', id: 'wb-print' })]));
    $('wb-copy').addEventListener('click', copy);
    $('wb-all').addEventListener('click', checkAll);
    $('wb-print').addEventListener('click', printBoard);
  }
  function printBoard() { window.UIXBIG.leave(); openPaper(function () { window.print(); }); }
  /* A part of the page that is drawn again gives the focus back to the same control. */
  function keepFocus(run) {
    var now = document.activeElement, id = now && now.id, k = now && now.dataset && now.dataset.k, v = now && now.dataset && now.dataset.v;
    run();
    if (!now || now.isConnected) return;
    var again = k ? document.querySelector('[data-k="' + CSS.escape(k) + '"]' + (v === undefined ? '' : '[data-v="' + CSS.escape(v) + '"]')) : id && $(id);
    if (again) again.focus({ preventScroll: true });
  }
  /* Everything around the frames. */
  function chrome() {
    header();
    reviewTools();
    if (REVIEW) { $('wb-copy').textContent = bar('check.copy'); $('wb-all').textContent = bar('check.all'); $('wb-print').textContent = bar('print'); }
    $('uix-skip').textContent = word('skip');
    controls();
    banner();
    note();
    pageHead();
    captions();
    if (INDEX) window.UIXMAP.show(window.UIXHOST); else window.UIXSPEC.show(data, bar);
    window.UIXPANEL.draw();
    footer();
    window.UIXBIG.draw();
    look.layAll(document);
    badge();
  }
  function banner() {
    var errors = data.errors || [], box = $('uix-banner');
    if (!errors.length) return;
    var list = el('ul', { dir: 'ltr' });
    errors.slice(0, MAX_ISSUES_SHOWN).forEach(function (line) { list.append(el('li', { dir: 'ltr', text: line })); });
    box.replaceChildren(el('p', { text: bar('banner.draft', { n: errors.length }) }), list);
    if (errors.length > MAX_ISSUES_SHOWN) box.append(el('p', { text: word('gone', { n: errors.length - MAX_ISSUES_SHOWN }) }));
    box.hidden = false;
  }
  function note() {
    var box = $('uix-note');
    box.setAttribute('aria-label', word('note'));
    box.innerHTML = data.note || '';
    /* a note may stand in several languages, each paragraph with its own lang: the reader sees theirs, or the first */
    var all = Array.prototype.slice.call(box.children), told = all.filter(function (one) { return one.lang; }), mine = told.filter(function (one) { return one.lang === data.project.barLang; });
    if (told.length) told.forEach(function (one) { if ((mine.length ? mine : told.slice(0, 1)).indexOf(one) < 0) one.remove(); });
    all.forEach(function (one) { if (!one.dir) one.dir = 'auto'; });
    box.hidden = INDEX || !box.textContent.trim();
  }

  /* ---------------------------------------------------------------- stage and frames */

  var frames = {};      /* device id: {device, iframe, shell, badge, ready} */
  var results = {};     /* device id: the last self-check result */
  var turn = 0;         /* number of the last render; an older answer is ignored */
  var waiting = null;   /* set while "Check all" waits for answers */
  var EDGE = { ios: 11, android: 11, tablet: 18, desk: 14, tv: 16 }, BASE = 80;      /* the drawn device around the screen, in its own pixels */

  /* The device as it is drawn now: the model that was chosen here, then the one of the settings, then the size of the project. */
  function real(device) {
    var models = window.UIXDEVICES.modelsOf(device), name = S.models[device.id] || tool.models[device.id];
    var model = models.filter(function (one) { return one.name === name; })[0] || models[0], turned = canTurn(device) && S.turned[device.id];
    var made = Object.assign({}, device, { model: model.name, w: turned ? model.h : model.w, h: turned ? model.w : model.h });
    made.room = window.UIXDEVICES.roomOf(made, SURFACE.runs, hasKeys(device) && S.keys[device.id]);
    return made;
  }
  /* Where the pages of this interface run: in a browser, installed, or as an app. "behind" is a page that draws under the bars itself. */
  var SURFACE = Object.assign({ runs: 'browser', behind: false }, data.surface);
  function hasKeys(device) { return canTurn(device) && device.touch !== false; }
  /* The part of the glass that the frame takes: what the system leaves free, or all of it for a page that draws behind the bars. */
  function pane(device) {
    var room = device.room;
    return SURFACE.behind ? { x: 0, y: 0, w: device.w, h: device.h - room.keys } : { x: room.left, y: room.top, w: room.w, h: room.h };
  }
  function lay(iframe, shell, device, z) {
    var box = pane(device);
    iframe.style.cssText = 'width:' + box.w + 'px;height:' + box.h + 'px;top:' + box.y * z + 'px;left:' + box.x * z + 'px;transform-origin:0 0;transform:scale(' + z + ')';
    shell.style.width = device.w * z + 'px';
    shell.style.height = device.h * z + 'px';
    Array.prototype.forEach.call(shell.querySelectorAll('.uix-glass'), function (one) { one.remove(); });
    shell.insertAdjacentHTML('beforeend', window.UIXDEVICES.glass(device, device.room, SURFACE.behind));
  }
  /* The bars take the colour of the page beside them. */
  function tint(shell, message) {
    ['top', 'end'].forEach(function (side) {
      var one = message[side] || {};
      if (/^rgb\([\d, ]+\)$/.test(one.g)) shell.style.setProperty('--g-' + side, one.g);
      if (/^(?:#000|#fff)$/.test(one.i)) shell.style.setProperty('--i-' + side, one.i);
    });
    shell.toggleAttribute('data-night', (message.top || {}).i === '#fff');
  }
  function canTurn(device) { return ['desk', 'tv'].indexOf(window.UIXDEVICES.kindOf(device)) === -1; }
  function isMonitor(device) { return /^Monitor/.test(device.model); }

  function deviceBlock(device) {
    var iframe = el('iframe', { class: 'frame', 'data-f': device.id });
    if (device.id === 'fluid') {
      iframe.title = board.title;
      iframe.style.cssText = 'width:100%;height:600px';
      var page = el('div', { class: 'shell', dir: 'ltr', 'data-fluid': true }, [iframe]);
      frames.fluid = { device: device, iframe: iframe, shell: page, badge: null, ready: false };
      return el('section', { class: 'dev', 'data-dev': device.id, 'aria-label': word('page') }, [page]);
    }
    var kind = window.UIXDEVICES.kindOf(device), shell = el('div', { class: 'shell', dir: 'ltr' }, [iframe]);
    var section = el('section', { class: 'dev', 'data-dev': device.id, 'data-kind': kind }, [el('div', { class: 'dev-h' }), el('div', { class: 'uix-body-of', dir: 'ltr' }, [shell]), el('i', { class: 'uix-base', 'aria-hidden': 'true' })]);
    frames[device.id] = { device: device, iframe: iframe, shell: shell, section: section, badge: null, ready: false };
    return section;
  }
  /* What can be changed on one device: the model, turned or not, the keyboard. */
  function tools(device) {
    var id = device.id, choice = el('select', { 'data-model': id, 'data-k': 'model', 'data-v': id, 'aria-label': word('model') + ': ' + device.label },
      window.UIXDEVICES.modelsOf(device0(id)).map(function (one) { return el('option', { value: one.name, selected: one.name === device.model, text: one.name }); }));
    var flip = function (key, name, state) { return el('button', { type: 'button', class: 'uix-turn', ['data-' + key]: id, 'data-k': key, 'data-v': id, 'aria-pressed': String(Boolean(state[id])), title: word(name), 'aria-label': word(name) }, [icon(key)]); };
    return [canTurn(device) ? flip('turn', 'turn', S.turned) : '', hasKeys(device) ? flip('keys', 'keys', S.keys) : '', el('span', { class: 'uix-pick' }, [choice, icon('down')])].filter(Boolean);
  }
  /* The bar above a device. It is one joined bar with the same parts, height and width on every kind of device (BD55): turn, keyboard, the name with its
     size and scale as a quiet line inside the same button, then expand. A part that a device does not have is left out, and the name takes its room. */
  function captions() {
    Object.keys(frames).forEach(function (id) {
      var frame = frames[id];
      if (id === 'fluid') { frame.iframe.title = board.title; return; }
      var device = frame.device = real(devices.filter(function (one) { return one.id === id; })[0]), line = frame.section.firstElementChild;
      frame.badge = REVIEW ? el('em', { class: 'dev-chk', 'data-level': 'none', text: '…' }) : null;
      var parts = tools(device), pick = parts.pop(), room = pane(device), less = room.h < device.h ? word('roomT') + ': ' + word('room', { n: room.w + ' × ' + room.h }) : null;
      pick.append(el('b', { dir: 'auto' }, [device.model, pick.lastChild]), el('small', { dir: 'ltr', title: less }, [el('span', { class: 'uix-num', text: device.w + ' × ' + device.h }), el('span', { class: 'uix-num uix-scale' })]));
      if (less) pick.firstChild.title = less;
      line.replaceChildren.apply(line, [el('div', { class: 'uix-devbar' }, parts.concat(pick, el('button', { type: 'button', class: 'uix-turn', 'data-grow': id, 'data-k': 'grow', 'data-v': id, title: word('grow'), 'aria-label': word('grow') + ': ' + device.label }, [icon('grow')]))), frame.badge].filter(Boolean));
      frame.iframe.title = device.model + ', ' + device.w + ' × ' + device.h;
      frame.section.setAttribute('aria-label', device.label);
    });
  }
  function device0(id) { return devices.filter(function (one) { return one.id === id; })[0]; }
  function shownDevices() {
    if (FLUID) return [fluidDevice];
    return S.dev === 'all' ? ordered() : devices.filter(function (device) { return device.id === S.dev; });
  }
  function buildStage() {
    if (INDEX) return;
    var stage = $('stage'), list = shownDevices();
    frames = {}; results = {};
    stage.replaceChildren.apply(stage, list.map(deviceBlock));
    captions();
    fit();
    /* The document goes in after the element is in the page. */
    Object.keys(frames).forEach(function (id) { frames[id].iframe.srcdoc = frameDoc(); });
  }
  /* The devices stand whole on the board, in rows that fill its width. A row takes one more device while all of them stay big
     enough to read. The page scrolls up and down only. */
  function widthOf(device) {
    var kind = window.UIXDEVICES.kindOf(device);
    return device.w + 2 * EDGE[kind] + (kind === 'desk' && !isMonitor(device) ? 2 * BASE : 0);
  }
  var BAR = 262;      /* the bar is 288 wide, and 30 is free between two devices */
  function rowsOf(list, room, gap) {
    var rows = [], big = function (device) { return device.group === 'desk' || device.group === 'tv'; };
    var sum = function (row) { return row.reduce(function (all, device) { return all + widthOf(device); }, 0); };
    var scale = function (row) { return Math.min(1, (room - gap * (row.length - 1) - 1) / sum(row)); };
    list.forEach(function (device) {
      var last = rows[rows.length - 1], more = last && last.concat(device);
      /* The bar above a device needs its own width too. */
      var least = more && S.size !== 'real' ? Math.min.apply(null, more.map(widthOf)) * scale(more) : BAR;
      if (more && least >= BAR && (S.size === 'real' ? sum(more) + gap * (more.length - 1) <= room : scale(more) >= (more.some(big) ? 0.8 : 0.6))) rows[rows.length - 1] = more;
      else rows.push([device]);
    });
    return rows.map(function (row) { return { list: row, scale: S.size === 'real' ? Math.min(1, (room - 1) / Math.max.apply(null, row.map(widthOf))) : scale(row) }; });
  }
  /* The big view may show a device that the row leaves out. Leaving it brings the row back as it was. */
  function ensure(id) {
    if (frames[id]) return;
    $('stage').append(deviceBlock(device0(id)));
    captions();
    frames[id].iframe.srcdoc = frameDoc();
  }
  function settle() {
    var wanted = shownDevices().map(function (one) { return one.id; });
    Object.keys(frames).forEach(function (id) { if (wanted.indexOf(id) === -1) { frames[id].section.remove(); delete frames[id]; } });
    captions();
    fit();
  }
  function fit() {
    if (window.UIXBIG.fit()) return;
    var stage = $('stage'), room = stage.clientWidth, gap = window.innerWidth <= 640 ? 18 : 30;
    if (FLUID || !room || !Object.keys(frames).length) return;
    stage.style.columnGap = gap + 'px';
    Array.prototype.forEach.call(stage.querySelectorAll('.uix-break'), function (one) { one.remove(); });
    rowsOf(shownDevices().map(real), room, gap).forEach(function (row, at) {
      if (at) stage.insertBefore(el('i', { class: 'uix-break', 'aria-hidden': 'true' }), frames[row.list[0].id].section);
      row.list.forEach(function (device) {
        var frame = frames[device.id], z = row.scale;
        frame.scale = z;
        frame.section.style.setProperty('--_z', z);
        frame.section.toggleAttribute('data-monitor', isMonitor(device));
        frame.section.toggleAttribute('data-turned', device.w > device.h);
        lay(frame.iframe, frame.shell, device, z);
        frame.section.querySelector('.uix-scale').textContent = Math.round(z * 100) + '%';
        frame.section.querySelector('.uix-scale').title = word('shownAt', { n: Math.round(z * 100) });
      });
    });
    placeSpot();
  }
  function context(device, view) {
    var lang = data.langs.filter(function (one) { return one.id === view.lang; })[0];
    var rule = rules.filter(function (one) { return one.id === view.rule; })[0];
    var own = {};
    Object.keys(view.ax).forEach(function (id) { if (id !== 'role' && id !== 'data') own[id] = view.ax[id]; });
    /* A page is told the room it has. "safe" is what it must keep free itself: nothing, when the frame ends at the bars. */
    if (device.room) {
      var box = pane(device), room = device.room;
      device = Object.assign({}, device, { w: box.w, h: box.h, keys: room.keys > 0,
        safe: SURFACE.behind ? { top: room.top, end: room.keys ? 0 : room.end, left: room.left, right: room.right } : { top: 0, end: 0, left: 0, right: 0 } });
    }
    return { lang: lang.id, dir: lang.dir, theme: concreteTheme(view.theme), device: device, screen: view.scr, state: view.st,
      role: view.ax.role || '', data: view.ax.data || 'normal', axes: own, motion: view.a11y.motion, text: view.a11y.text,
      rule: rule ? rule.demo : null };
  }
  /* The pages that UIX-Map draws itself also need what only the host knows, and the language and look of the reader. */
  function extras() {
    if (!FLUID) return undefined;
    return Object.assign({ ui: { lang: data.project.barLang, dir: data.project.barDir, theme: document.documentElement.dataset.ui } }, forFrames);
  }
  function send(id, view, fast) {
    var frame = frames[id];
    if (!frame || !frame.ready) return;
    frame.iframe.contentWindow.postMessage({ uix: 1, type: 'render', turn: turn, fast: Boolean(fast),
      ctx: context(frame.device, view), host: FLUID ? Object.assign({ holds: true }, extras()) : undefined }, '*');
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
    captions();
    fit();
    window.UIXBIG.draw();
    vision();
    badge();
    sendAll(S);
  }

  /* ---------------------------------------------------------------- "see it on the screen" */

  /* The right screen and state come first, then a border around the exact part, with the code and the name of the point.
     The border lies over the page, so nothing in the design moves. It stays through every change while the part it names is there, follows it, and leaves with it (BD61). */
  var spot = null, spots = 0;      /* {n, target, code, title, back, own: what the point is about, seen: {device id: rect}, id, quiet: the border follows a change} */
  /* A point belongs to the step, the role and the view it names. It belongs to a state only when it speaks about it: not for the first one, where everything is as usual, unless that is its very name.
     A text that is marked belongs to nothing but itself. */
  function ownOf(where, title) {
    var own = { ax: where.ax || {} }, list = screenOf(where.screen || S.scr).states || [], usual = list[0], said = list.filter(function (one) { return one.id === where.state; })[0];
    if (String(where.part).charAt(0) === '@') return { ax: {} };
    if (where.screen) own.scr = where.screen;
    if (where.state && said && (said !== usual || said.label === title)) own.st = where.state;
    return own;
  }
  function holds(own) { return (!own.scr || own.scr === S.scr) && (!own.st || own.st === S.st) && Object.keys(own.ax).every(function (id) { return S.ax[id] === own.ax[id]; }); }
  /* After any change on the board: another step or state than the point is about takes the border away, everything else is asked again. */
  function follow() {
    if (!spot) return;
    if (!holds(spot.own)) { dropSpot(); return; }
    var all = window.UIXSPEC.points(), now = spot.back ? all.filter(function (one) { return one.code === spot.code && one.show.part === spot.target; })[0] : all[Number(spot.code) - 1];
    if (now) { spot.title = now.title; if (spot.back) spot.back = now.back; }
    spots += 1;
    Object.assign(spot, { n: spots, seen: {}, id: '', quiet: true });
    ask();
  }
  function see(point) {
    var where = point.show, change = false;
    if (where.screen && where.screen !== S.scr && has(screens, where.screen)) { S.scr = where.screen; S.st = ''; change = true; }
    if (where.state && where.state !== S.st) { S.st = where.state; change = true; }
    Object.keys(where.ax || {}).forEach(function (id) { if (S.ax[id] !== where.ax[id]) { S.ax[id] = where.ax[id]; change = true; } });
    var first = where.device && has(devices, where.device) && S.dev !== 'all' && S.dev !== where.device && !window.UIXBIG.on;
    if (first) S.dev = 'all';
    if (window.UIXBIG.on && where.device && has(devices, where.device)) window.UIXBIG.show(where.device);
    spots += 1;
    spot = { n: spots, target: where.part, code: point.code, title: point.title, back: point.back, own: ownOf(where, point.title), wanted: where.device, seen: {}, id: '', silent: point.silent, lost: point.lost };
    if (change) forgetAddress();
    if (change || first) render(first);
    ask();
  }
  function ask() {
    if (!spot) return;
    Object.keys(frames).forEach(askOne);
    var mine = spot, n = spot.n, tries = 0, wait = function () {
      if (spot !== mine || mine.n !== n || mine.id) return;
      tries += 1;
      if (tries < 6 && Object.keys(frames).some(function (id) { return !frames[id].ready; })) { setTimeout(wait, 700); return; }      /* a device that was just put on the board is still loading */
      choose(true);
    };
    setTimeout(wait, 700);
  }
  function askOne(id) { if (frames[id].ready) frames[id].iframe.contentWindow.postMessage({ uix: 1, type: 'where', n: spot.n, target: spot.target }, '*');
  }
  /* The answers of the frames. The first device that shows most of the part gets the border. */
  function heard(id, message) {
    if (!spot || message.n !== spot.n) return;
    spot.seen[id] = message.rect;
    if (spot.id) { if (spot.id === id) placeSpot(); return; }
    if (Object.keys(spot.seen).length >= Object.keys(frames).length) choose(false);
  }
  function choose(late) {
    var ids = Object.keys(frames), rank = function (id) {
      var rect = spot.seen[id];
      return !rect ? -1 : (spot.wanted === id ? 10 : 0) + (rect.part > 0.6 ? 2 : rect.part) - ids.indexOf(id) / 1000;
    };
    if (window.UIXBIG.on) ids = ids.filter(function (id) { return id === window.UIXBIG.on; });
    var best = ids.filter(function (id) { return rank(id) > 0.2; }).sort(function (a, b) { return rank(b) - rank(a); })[0];
    if (!best) {
      if (!late && ids.some(function (id) { return !(id in spot.seen); })) return;
      /* One device that does not show the part only hides the border. It is back with a device that does. */
      if (spot.quiet && (S.dev !== 'all' || window.UIXBIG.on)) { $('uix-spot').hidden = true; return; }
      var back = !spot.quiet && (spot.lost || spot.back);
      dropSpot();
      if (back) back(word('nowhere'));
      return;
    }
    spot.id = best;
    var close = el('button', { type: 'button', 'aria-label': word('unmark'), title: word('unmark') }, [icon('close')]);
    var again = el('button', { type: 'button' }, [icon('up'), word('toText')]), old = spot.back;
    close.addEventListener('click', function () { old = spot && spot.back; dropSpot(); if (old) old(); });
    again.addEventListener('click', function () { old = spot && spot.back; dropSpot(); if (!old) return; if (window.UIXBIG.on) window.UIXBIG.back(function () { old('', 'now'); }); else old('', true); });
    $('uix-spot').replaceChildren(el('div', { role: 'group', 'aria-label': [spot.code, spot.title].join(' ') }, [el('i', { dir: 'ltr', text: spot.code }), el('b', { dir: 'auto', text: spot.title }), old ? again : null, close]));
    $('uix-spot').hidden = false;
    placeSpot();
    if (spot.quiet) return;
    var box = $('uix-spot').getBoundingClientRect(), top = ($('wb').hasAttribute('data-stick') ? $('wb').offsetHeight : 0) + 56, room = window.innerHeight - top - 40;
    var calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (window.UIXBIG.on) { window.UIXBIG.reach(box); placeSpot(); }
    else window.scrollTo({ top: Math.max(0, box.top + window.scrollY - top - Math.max(0, (room - box.height) / 2)), behavior: calm ? 'auto' : 'smooth' });
    if (!calm && $('uix-spot').animate) $('uix-spot').animate([{ boxShadow: '0 0 0 0 currentcolor' }, { boxShadow: '0 0 0 14px transparent' }], { duration: 900, iterations: 4, easing: 'ease-out' });
    close.focus({ preventScroll: true });
  }
  function placeSpot() {
    if (!spot || !spot.id) return;
    var frame = frames[spot.id], rect = spot.seen[spot.id], mark = $('uix-spot');
    if (!frame || !rect) { mark.hidden = true; return; }
    var at = frame.iframe.getBoundingClientRect(), z = spot.id === 'fluid' ? 1 : frame.scale, page = document.documentElement.clientWidth, edge = 4;
    var start = Math.max(3, at.left + rect.x * z - edge), end = Math.min(page - 3, at.left + (rect.x + rect.w) * z + edge), rtl = document.documentElement.dir === 'rtl';
    mark.hidden = false;
    mark.style.cssText = 'inset-block-start:' + (at.top + window.scrollY + rect.y * z - edge) + 'px;inset-inline-start:' + (rtl ? page - end : start) + 'px;inline-size:' + (end - start) + 'px;block-size:' + (rect.h * z + 2 * edge) + 'px';
    var label = mark.firstElementChild, wide = label.offsetWidth, from = rtl ? page - end : start;
    label.style.insetInlineStart = Math.max(6 - from, Math.min(page - 6 - from - wide, -3)) + 'px';
  }
  function dropSpot() {
    if (!spot) return;
    spot = null;
    $('uix-spot').hidden = true;
    Object.keys(frames).forEach(function (id) { if (frames[id].ready) frames[id].iframe.contentWindow.postMessage({ uix: 1, type: 'where', n: 0, target: '' }, '*'); });
  }

  /* Where each text of this board comes up first. The first frame looks through every view once and answers one time.
     No answer yet, because nothing is drawn: null. */
  var places = null, asking = [];
  function whereTexts(done) {
    if (places) { done(places); return; }
    asking.push(done);
    var id = Object.keys(frames).filter(function (one) { return frames[one].ready; })[0], seen = {};
    if (asking.length > 1) return;
    if (!id || FLUID) { asking.length = 0; done(null); return; }
    var list = combinations().map(function (one) { return { screen: one.scr, state: one.st, role: one.ax.role, data: one.ax.data, axes: one.ax }; }).filter(function (one) {
      var key = JSON.stringify(one), old = seen[key];
      seen[key] = true;
      return !old;
    });
    frames[id].iframe.contentWindow.postMessage({ uix: 1, type: 'texts', list: list }, '*');
  }

  /* Another board of the same folder, and nothing else. */
  function openBoard(file) {
    if (/^[\w.-]+\.html(?:#.*)?$/.test(file)) location.assign(window.UIXBIG.with(file));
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
      if (spot && !spot.id) askOne(id);
    } else if (message.type === 'go') {
      if (!has(screens, message.screen)) return;
      var changed = message.screen !== S.scr;
      forgetAddress();
      S.scr = message.screen;
      S.st = message.state || (changed ? '' : S.st);
      render();
      follow();
    } else if (message.type === 'parts' && id === 'fluid') {
      window.UIXREAD.parts($('uix-parts'), frames[id].iframe, message, function (on) { frames[id].iframe.contentWindow.postMessage({ uix: 1, type: 'parts', chosen: on }, '*'); });
    } else if (message.type === 'places') {
      window.UIXBIG.pins(id, message);
    } else if (message.type === 'where') {
      heard(id, message);
    } else if (message.type === 'key' || message.type === 'two') {
      window.UIXBIG.hear(message);
    } else if (message.type === 'texts') {
      places = message.found || {};
      asking.splice(0).forEach(function (done) { done(places); });
    } else if (message.type === 'edges') {
      tint(frames[id].shell, message);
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

  /* The board around the frames is measured too, after the last change has settled. */
  var own = null, ownTimer = 0;
  function measureOwn() {
    clearTimeout(ownTimer);
    ownTimer = setTimeout(function () {
      var hand = matchMedia('(pointer:coarse)').matches;
      try { own = UIXCHECK.measure({ device: { touch: hand, touchMin: hand ? 44 : 24 } }, true).issues; }
      catch (error) { console.error(error); own = [{ kind: 'draw', sel: 'body', msg: 'the self-check of the board stopped: ' + error.message }]; }
      paintBadge();
    }, 600);
  }
  function badge() {
    if (!REVIEW) return;
    own = null;
    paintBadge();
    measureOwn();
  }
  function paintBadge() {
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
    if (!box) return;
    if (own && own.length) { issues += own.length; where.unshift(word('board') + ' ' + own.length); }
    if (!own || done.length < ids.length) {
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
    (own || []).forEach(function (issue) {
      found.push(['board', data.project.barLang + ' ' + toolTheme(), innerWidth + ' px', issue.kind, issue.sel, issue.msg].join(' | '));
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
  /* Puts a text on the clipboard. done(true) when it is there. */
  function copyText(text, done) {
    var second = function () { done(copyByCommand(text)); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { done(true); }, second); else second();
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
  /* Two states of one screen that look the same: nobody can tell them apart without their names. Only with the normal data,
     because the state "empty" and a data set with nothing in it are the same view on purpose. */
  function alike(looks, result) {
    if (!result.look || !result.state || (result.data || 'normal') !== 'normal') return;
    var key = [result.device, result.lang, result.theme, result.screen, result.role, result.look].join('|');
    if (looks[key] === undefined) looks[key] = result.state;
    else if (looks[key] !== result.state) result.issues.push({ kind: 'alike', sel: 'body', msg: 'the states "' + looks[key] + '" and "' + result.state + '" look the same' });
  }
  /* A choice in the bar that never changes the picture (AC52): each view is compared with the same view under another value. */
  function weigh(axes, result) {
    if (!result.look) return;
    ['role', 'data'].forEach(function (id) {
      var one = axes[id] = axes[id] || { seen: {}, n: 0, live: false }, value = String(result[id] || '');
      var key = [result.device, result.lang, result.theme, result.screen, result.state, result[id === 'role' ? 'data' : 'role']].join('|'), old = one.seen[key];
      if (!old) { one.seen[key] = { value: value, look: result.look }; return; }
      if (old.value === value) return;
      one.n += 1;
      if (old.look !== result.look) one.live = true;
    });
  }
  function idle(axes) {
    return Object.keys(axes).filter(function (id) { return axes[id].n && !axes[id].live; }).map(function (id) {
      return ['-', '-', '-', '-', 'idle', 'the choice "' + id + '"', 'changes nothing in the ' + axes[id].n + ' views that were compared'].join(' | ');
    });
  }
  var cancel = null;
  function stopAll() { if (cancel) cancel(); }
  function checkAll() {
    if (cancel) { cancel(); render(); return; }
    var button = $('wb-all'), all = combinations(), cap = (data.checks || {}).checkAllCap || 200;
    var list = all.slice(0, cap), at = 0, timer = 0;
    var looks = {}, axes = {};
    walked = { lines: [], combos: 0, skipped: all.length - list.length, silent: 0, unmeasured: 0, stopped: false };
    var end = function (stopped) {
      clearTimeout(timer);
      cancel = null; waiting = null;
      walked.stopped = stopped;
      if (!stopped) walked.lines = walked.lines.concat(idle(axes));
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
        alike(looks, result);
        weigh(axes, result);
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
    if (!line) { line = el('span', { id: 'uix-walk', class: 'uix-quiet' }); $('wb-all').after(line); }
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
        shownDevices().map(function (device) { return FLUID ? device : real(device); }).forEach(function (device) {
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
    if (!fluid) lay(one.iframe, one.shell, device, one.scale);
    return el('figure', { class: 'uix-sheet', 'data-fluid': fluid }, [fluid ? null : el('figcaption', {}, [el('b', { dir: 'auto', text: one.name }), ' ',
      el('bdi', { text: device.label }), ' ', el('bdi', { dir: 'ltr', text: device.w + ' × ' + device.h })]), one.shell]);
  }
  function openPaper(ready) {
    if (paper) return;
    stopAll();
    normalise();
    dropSpot();
    var all = INDEX ? [] : sheets(), cap = (data.checks || {}).checkAllCap || 200, list = all.slice(0, cap), done = 0, timer = 0;
    var label = function (rows, id) { return (rows.filter(function (row) { return row.id === id; })[0] || {}).label; };
    var approved = (board.effective || board.status) === 'approved', status = statusLabel({ effective: board.effective || board.status, stale: board.stale });
    var state = el('span', { role: 'status', text: word('drawing', { n: 0, m: list.length }) });
    var again = el('button', { type: 'button', class: 'wb-btn', disabled: true, text: bar('print') });
    var back = el('button', { type: 'button', class: 'wb-btn', text: word('back') });
    var line = [label(data.langs, S.lang), label(themeChoices(), S.theme)];
    (data.axes || []).forEach(function (axis) { line.push(label(axis.values, S.ax[axis.id])); });
    var cover = el('section', { class: 'uix-paper', id: 'uix-paper', 'aria-labelledby': 'uix-paper-h' }, [
      el('div', { class: 'uix-tools' }, [again, back, state]),
      el('h1', { id: 'uix-paper-h', dir: 'auto', text: INDEX ? data.project.name : board.step + ' ' + board.title }),
      facts([[word('project'), data.project.name], [word('board'), board.id], [word('version'), 'v' + board.version],
        [word('status'), approved ? status : status + ' · ' + bar('print.unsigned')], [word('build'), data.build], [bar('sign.date'), today()],
        [word('shown'), line.filter(Boolean).join(' · ')]]),
      all.length > list.length ? el('p', { class: 'uix-rest', text: word('left', { n: all.length - list.length }) }) : null,
      el('div', { class: 'uix-sheets' }, list.map(sheet))]);
    var sign = el('section', { class: 'uix-sign', 'aria-labelledby': 'uix-sign-h' }, [el('h2', { class: 'uix-h', id: 'uix-sign-h', text: word('sign') }),
      facts([[bar('sign.name'), ''], [bar('sign.date'), ''], [word('signature'), '']]),
      el('p', { class: 'uix-quiet', text: board.title + ' · ' + board.id + ' · v' + board.version + ' · ' + data.build })]);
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
    $('uix-main').after(sign);
    /* On paper the mark stands in the margin of every page, where it covers nothing. An older browser keeps it over the page. */
    var margin = mark && window.CSSMarginRule ? el('style', { text: '@page{@bottom-center{content:' + JSON.stringify(mark.textContent) + '}}' }) : null;
    if (margin) { mark.classList.add('uix-screen'); document.head.append(margin); }
    if (mark) document.body.append(mark);
    document.body.toggleAttribute('data-print', true);
    document.documentElement.dataset.ui = 'light';
    again.addEventListener('click', function () { window.print(); });
    back.addEventListener('click', function () { paper.close(); });
    paper = {
      hear: function (from, message) {
        var one = list.filter(function (row) { return row.iframe.contentWindow === from; })[0];
        if (!one) return false;
        if (message.type === 'ready') {
          from.postMessage({ uix: 1, type: 'render', turn: 0, fast: true, ctx: context(one.device, one.view), host: extras() }, '*');
        } else if (message.type === 'edges') {
          tint(one.shell, message);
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
        paper = null;
        document.documentElement.dataset.ui = toolTheme();
        try { history.replaceState(null, '', location.pathname + location.hash); } catch (error) { /* The address stays. */ }
        if (!INDEX) render(true);
        $('uix-gear').focus();
      }
    };
    timer = setTimeout(finish, list.length ? 4000 + 250 * list.length : 300);
    list.forEach(function (one) { one.iframe.srcdoc = frameDoc(); });
    window.scrollTo(0, 0);
    back.focus({ preventScroll: true });
  }

  /* ---------------------------------------------------------------- choices */

  function set(key, value) {
    var rebuild = false;
    if (key === 'dev' && window.UIXBIG.on) { window.UIXBIG.show(value); follow(); return; }
    if (key === 'lang' || key === 'theme' || key === 'st' || key === 'size') S[key] = value;
    else if (key === 'scr') { S.scr = value; S.st = ''; }
    else if (key === 'dev') { rebuild = value !== S.dev; S.dev = value; }
    else if (key.indexOf('ax:') === 0) S.ax[key.slice(3)] = value;
    else if (key === 'rule') S.rule = S.rule === value ? null : value;
    else if (key in A11Y) S.a11y[key] = key === 'text' ? Number(value) : value;
    else return;
    if (key === 'scr' || key === 'st') forgetAddress();
    render(rebuild);
    if (key !== 'size') follow();
  }
  document.addEventListener('click', function (event) {
    var button = event.target.closest('.seg button[data-k]'), turned = event.target.closest('[data-turn]'), typed = event.target.closest('[data-keys]');
    if (button) set(button.dataset.k, button.dataset.v);
    if (typed) S.keys[typed.dataset.keys] = !S.keys[typed.dataset.keys];
    if (typed) { keepFocus(function () { render(); }); follow(); }
    if (!turned) return;
    S.turned[turned.dataset.turn] = !S.turned[turned.dataset.turn];
    keepFocus(function () { render(); });
    follow();
  });
  document.addEventListener('change', function (event) {
    var id = event.target.dataset && event.target.dataset.model;
    if (!id) return;
    S.models[id] = event.target.value;
    keepFocus(function () { render(); });
    follow();
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && spot && !window.UIXPANEL.open()) { var back = spot.back; event.preventDefault(); dropSpot(); if (back) back(); }
  });
  /* Arrow keys, Home and End move inside a group; Tab still reaches every button. */
  document.addEventListener('keydown', function (event) {
    var button = event.target.closest && event.target.closest('.seg button');
    if (!button || event.ctrlKey || event.metaKey || event.altKey) return;
    var all = Array.prototype.filter.call(button.parentElement.children, function (one) { return one.matches('button:not(:disabled)'); }), at = all.indexOf(button);
    var ahead = getComputedStyle(button.parentElement).direction === 'rtl' ? 'ArrowLeft' : 'ArrowRight';
    var behind = ahead === 'ArrowLeft' ? 'ArrowRight' : 'ArrowLeft';
    var to = event.key === ahead ? at + 1 : event.key === behind ? at - 1 : event.key === 'Home' ? 0 : event.key === 'End' ? all.length - 1 : null;
    if (to === null) return;
    event.preventDefault();
    all[(to + all.length) % all.length].focus();
  });

  function start() {
    var own = readStore(KEYS.tool);
    tool.lang = own.lang || '';
    tool.theme = own.theme === 'dark' || own.theme === 'light' ? own.theme : '';
    tool.order = Array.isArray(own.order) ? own.order : [];
    tool.models = plainObject(own.models);
    tool.view = ['cards', 'compact', 'table'].indexOf(own.view) === -1 ? 'cards' : own.view;
    $('stage').tabIndex = -1;
    adopt();
    load();
    chrome();
    /* The address with ?print=1 is the printed form of the board. export.py opens it for a PDF. */
    if (new URLSearchParams(location.search).get('print') === '1') openPaper(); else if (!INDEX) render(true);
    if (!FLUID && !paper) window.UIXBIG.start();
    window.addEventListener('hashchange', toRules);
    toRules();
    window.addEventListener('hashchange', function () { if (!paper && fromAddress()) render(); });
    new ResizeObserver(fit).observe($('stage'));
    new ResizeObserver(function () { stick(); window.UIXBIG.place(); placeSpot(); }).observe($('wb'));
    /* A new width, a scroll bar that appears, or the real font: the lines are counted again. */
    var again = function () { if (FLUID) stick(); else controls(); placeSpot(); }, width = document.documentElement.clientWidth;
    window.addEventListener('resize', again);
    new ResizeObserver(function () {
      if (width === document.documentElement.clientWidth) return;
      width = document.documentElement.clientWidth;
      again();
    }).observe(document.documentElement);
    if (document.fonts) document.fonts.ready.then(again);
    var themeChanged = function () {
      if (paper) return;
      if (!tool.theme) { document.documentElement.dataset.ui = toolTheme(); if (FLUID) sendAll(S); }
      if (S.theme === 'system') render();
    };
    if (darkQuery.addEventListener) darkQuery.addEventListener('change', themeChanged);
  }

  window.UIXHOST = { S: S, set: set, render: render, report: report, get data() { return data; }, tool: tool, setTool: setTool, toolTheme: toolTheme, see: see, whereTexts: whereTexts, copyText: copyText,
    review: REVIEW, statusOf: statusOf, statusLabel: statusLabel, nice: nice, bar: bar, print: printBoard, devices: function () { return ordered(); },
    /* for the big view */
    frames: function () { return frames; }, device: device0, real: real, lay: lay, widthOf: widthOf, isMonitor: isMonitor, EDGE: EDGE, tools: tools, ensure: ensure, settle: settle, placeSpot: placeSpot, drop: dropSpot, view: function () { return S; }, choices: controls, refocus: keepFocus };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else setTimeout(start, 0);
})();
