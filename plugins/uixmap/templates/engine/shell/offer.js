/* The page that offers the rules of this project to the library of UIX-Map. Nothing leaves it by itself: the owner picks rules,
   reads and changes the text, and GitHub gets it only when they press Create there, with their own account. */
(function () {
  'use strict';

  var look = window.UIXLOOK, el = look.el, icon = look.icon;
  /* GitHub refuses a link much longer than FULL. Who is not signed in goes through its sign-in page, which writes the link once more
     in its own and loses one that is longer than SAFE there: then the text is copied as well, so that an empty page is no dead end.
     The text goes in the plain description: boards live for years, and a form of ours or its field could have another name by then. */
  var ISSUE = 'https://github.com/Sajadh92/uixmap/issues/new', FULL = 7500, SAFE = 7000;
  var WORDS = {
    en: { all: 'All', clear: 'Clear', from: 'Where they come from', show: 'Show only', kind: 'Kind', fresh: 'New', change: 'Changes to the library', shown: '{n} of {m}', every: 'Choose all', none: 'Choose none', everySeen: 'Choose all {n} shown',
      how: 'What you read here is what the issue will say. Take out names and details that are only yours. If you know where a rule fits and where it does not, add it.', edit: 'Edit the text', close: 'Close', back: 'Back to the first text', text: 'Text of {id}',
      hidden: { one: 'One chosen rule is hidden by the filter.', other: '{n} chosen rules are hidden by the filter.' },
      go: 'Open on GitHub', copy: 'Copy the text', copied: 'Copied.', isPublic: 'Everybody can read the issue, and its words can enter the library under the MIT license. Nothing is sent before you press Create there, with your own account.',
      both: 'The text is copied too. If the description on GitHub is empty, paste it there.', here: 'Paste the copied text here.',
      long: 'The text is too long for a link, so it is copied when you press. Paste it into the description on GitHub.', pasted: 'The text is copied. Paste it into the description on the page that opened.', hand: 'The text could not be copied. Choose fewer rules.' },
    ar: { all: 'الكل', clear: 'مسح', from: 'من أين جاءت', show: 'عرض', kind: 'النوع', fresh: 'جديدة', change: 'تعديل على المكتبة', shown: '{n} من {m}', every: 'اختر الكل', none: 'ألغِ الكل', everySeen: 'اختر كل المعروض ({n})',
      how: 'ما تقرؤه هنا هو ما سيُكتب في الطلب. احذف الأسماء والتفاصيل التي تخصك وحدك. وإن كنت تعرف أين تنفع القاعدة وأين لا تنفع فأضف ذلك.', edit: 'عدّل النص', close: 'أغلق', back: 'ارجع إلى النص الأول', text: 'نص {id}',
      hidden: { one: 'قاعدة مختارة يخفيها الفلتر.', two: 'قاعدتان مختارتان يخفيهما الفلتر.', few: '{n} قواعد مختارة يخفيها الفلتر.', other: '{n} قاعدة مختارة يخفيها الفلتر.' },
      go: 'افتح على GitHub', copy: 'انسخ النص', copied: 'نُسخ.', isPublic: 'يستطيع الجميع قراءة الطلب، وقد تدخل كلماته المكتبة برخصة MIT. ولا يُرسل شيء قبل أن تضغط Create هناك من حسابك.',
      both: 'نُسخ النص أيضا. إن كانت خانة الوصف على GitHub فارغة فالصقه فيها.', here: 'الصق هنا النص المنسوخ.',
      long: 'النص أطول من أن يحمله رابط، فيُنسخ حين تضغط. الصقه في خانة الوصف على GitHub.', pasted: 'نُسخ النص. الصقه في خانة الوصف في الصفحة التي فُتحت.', hand: 'لم يُنسخ النص. اختر قواعد أقل.' }
  };
  /* The names of the lines under a rule, on the page and in the text that is sent. */
  var TEXT = { en: { fresh: 'A new rule', why: 'Why', about: 'About', when: 'Only when', suits: 'Fits best', over: 'Changes' },
    ar: { fresh: 'قاعدة جديدة', why: 'السبب', about: 'عن', when: 'فقط عندما', suits: 'تناسب أكثر', over: 'تعدل' } };
  /* What the reader chose and wrote outlives a new drawing, such as another language. */
  var on = {}, written = {}, filter = { group: [], kind: [] };

  /* One rule as the page shows it and as the issue says it: the same words, without the name of the product. */
  function parts(rule, lang, names) {
    var say = TEXT[lang] || TEXT.en, nameless = function (text) { return names.reduce(function (all, name) { return all.split(name).join('(product)'); }, String(text || '')); };
    return { name: nameless(rule.name), head: nameless(rule.name) || say.fresh, text: nameless(rule.text), lines: [[say.why, nameless(rule.why)]].concat(['about', 'when', 'suits', 'over'].map(function (key) { return [say[key], (rule[key] || []).join(lang === 'ar' ? '، ' : ', ')]; })).filter(function (line) { return line[1]; }) };
  }
  function proposal(one) { return ['### ' + one.head, one.text, ''].concat(one.lines.map(function (line) { return '- ' + line[0] + ': ' + line[1]; })).join('\n').trim(); }
  function copy(text, done) {
    var second = function () {
      var area = el('textarea', { style: 'position:fixed;inset-block-start:0;opacity:0' }), was = document.activeElement, good = false;
      area.value = text;
      document.body.append(area);
      area.select();
      try { good = document.execCommand('copy'); } catch (error) { /* said below */ }
      area.remove();
      if (was && was.focus) was.focus({ preventScroll: true });
      done(good);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { done(true); }, second); else second();
  }

  function draw(rules, given) {
    var w = WORDS[given.lang] || WORDS.en, own = written[given.lang] = written[given.lang] || {}, ids = {}, groups = [], first = {}, long = false, risk = false;
    rules.forEach(function (rule) {
      if (!ids[rule.group]) groups.push(ids[rule.group] = { id: rule.group || 'product', title: rule.from, rules: [] });
      ids[rule.group].rules.push(rule);
      first[rule.id] = proposal(parts(rule, given.lang, given.names));
    });
    var said = el('p', { class: 'uix-offer-told', role: 'status' }), away = el('p', { class: 'uix-offer-told' });
    var go = el('a', { class: 'uix-main-go', target: '_blank', rel: 'noopener' }, [el('span', { text: w.go }), el('b', { class: 'uix-num' })]), take = el('button', { type: 'button', class: 'uix-go' }, [icon('copy'), w.copy]);
    var whole = el('input', { type: 'checkbox' }), wholeName = el('span');
    var words = function (rule) { return own[rule.id] === undefined ? first[rule.id] : own[rule.id]; };
    var chosen = function () { return rules.filter(function (rule) { return on[rule.id] && words(rule).trim(); }); };
    var all = function () { return chosen().map(function (rule) { return words(rule).trim(); }).join('\n\n'); };

    /* The link carries exactly the text that stands on the page. */
    function link() {
      var n = chosen().length, title = n === 1 ? 'Rule: one proposal from a project' : 'Rule: ' + n + ' proposals from a project', plain = ISSUE + '?title=' + encodeURIComponent(title), full = plain + '&body=' + encodeURIComponent(all());
      long = full.length > FULL;
      risk = !long && encodeURIComponent(full).length > SAFE;
      if (n) go.setAttribute('href', long ? plain + '&body=' + encodeURIComponent(w.here) : full); else go.removeAttribute('href');
      go.toggleAttribute('data-off', !n);
      if (n) go.removeAttribute('aria-disabled'); else go.setAttribute('aria-disabled', 'true');
      go.lastElementChild.textContent = n || '';
      go.lastElementChild.hidden = !n;
      take.disabled = !n;
      said.textContent = long ? w.long : '';
    }
    /* A button that chooses many is about the rules that the filter shows, never about one that nobody sees. */
    function seen(box) { return box.rules.filter(function (rule) { return !box.cards[rule.id].node.hidden; }); }
    function full(list) { return list.every(function (rule) { return on[rule.id]; }); }
    function put(list, to) { list.forEach(function (rule) { on[rule.id] = to; }); show(); }
    function everySeen() { return boxes.reduce(function (out, box) { return out.concat(seen(box)); }, []); }
    function show() {
      var list = everySeen(), n = list.filter(function (rule) { return on[rule.id]; }).length, off = chosen().length - list.filter(function (rule) { return on[rule.id] && words(rule).trim(); }).length;
      boxes.forEach(function (box) {
        box.rules.forEach(function (rule) { box.cards[rule.id].tick.checked = Boolean(on[rule.id]); });
        box.every.hidden = seen(box).length < 2;
        box.every.textContent = full(seen(box)) ? w.none : w.every;
      });
      whole.checked = n > 0 && n === list.length;
      whole.indeterminate = n > 0 && n < list.length;
      wholeName.textContent = list.length === rules.length ? w.every : w.everySeen.replace('{n}', list.length);
      away.textContent = off > 0 ? (w.hidden[new Intl.PluralRules(given.lang === 'ar' ? 'ar' : 'en').select(off)] || w.hidden.other).replace('{n}', off) : '';
      link();
    }

    /* One rule: its box, its words, and a field in the same place for who wants other words. */
    function card(rule) {
      var one = parts(rule, given.lang, given.names), tick = el('input', { type: 'checkbox' }), pen = el('button', { type: 'button', class: 'uix-quiet-go' }), area = el('textarea', { rows: 3, dir: 'auto', spellcheck: 'false', 'aria-label': w.text.replace('{id}', one.name || rule.id) });
      var body = el('span', {}, [el('span', { dir: 'auto', text: one.text })].concat(one.lines.map(function (line) { return el('small', {}, [el('i', { text: line[0] }), ' ', el('span', { dir: 'auto', text: line[1] })]); })));
      var grow = function () { area.style.blockSize = 'auto'; area.style.blockSize = area.scrollHeight + 2 + 'px'; };
      var open = function (yes) { area.hidden = !yes; body.hidden = yes; pen.textContent = !yes ? w.edit : own[rule.id] === undefined ? w.close : w.back; pen.setAttribute('aria-expanded', yes); if (yes) grow(); };
      area.value = words(rule);
      area.addEventListener('input', function () {
        if (area.value === first[rule.id]) delete own[rule.id]; else own[rule.id] = area.value;
        open(true);
        link();
      });
      pen.addEventListener('click', function () {
        if (!area.hidden) { delete own[rule.id]; area.value = first[rule.id]; open(false); show(); return; }
        on[rule.id] = true;
        open(true);
        show();
        area.focus({ preventScroll: true });
      });
      tick.addEventListener('change', function () { on[rule.id] = tick.checked; show(); });
      return { tick: tick, grow: grow, open: open, node: el('li', {}, [el('label', {}, [tick, el('span', {}, [one.name ? el('b', { dir: 'auto', text: one.name }) : null, body])]), area, pen]) };
    }
    var boxes = groups.map(function (group) {
      var cards = {}, every = el('button', { type: 'button', class: 'uix-go' }), box;
      group.rules.forEach(function (rule) { cards[rule.id] = card(rule); });
      every.addEventListener('click', function () { put(seen(box), !full(seen(box))); });
      return box = { id: group.id, rules: group.rules, cards: cards, every: every, node: el('section', { class: 'uix-sec', id: 's-' + group.id.replace(/[^\w-]/g, '-') }, [el('header', {}, [el('h2', { dir: 'auto', text: group.title }), every]),
        el('ul', {}, group.rules.map(function (rule) { return cards[rule.id].node; }))]) };
    });
    whole.addEventListener('change', function () { put(everySeen(), whole.checked); });
    take.addEventListener('click', function () { copy(all(), function (done) { said.textContent = done ? w.copied : w.hand; }); });
    go.addEventListener('click', function () { if (long || risk) copy(all(), function (done) { said.textContent = long ? (done ? w.pasted : w.hand) : done ? w.both : ''; }); });

    /* By the screen that a rule was made for, and by kind when there are both kinds. */
    function sift() {
      var kind = function (rule) { return !filter.kind.length || filter.kind.indexOf(rule.over.length ? 'change' : 'fresh') !== -1; }, n = 0;
      boxes.forEach(function (box) {
        var open = !filter.group.length || filter.group.indexOf(box.id) !== -1, left = 0;
        box.rules.forEach(function (rule) { var yes = open && kind(rule); box.cards[rule.id].node.hidden = !yes; left += yes; });
        box.node.hidden = !left;
        n += left;
      });
      show();
      return [n, rules.length];
    }
    var count = function (n, m) { return w.shown.replace('{n}', n).replace('{m}', m); }, changes = rules.filter(function (rule) { return rule.over.length; }).length, filters = [];
    if (changes && changes < rules.length) filters.push(look.chips([{ id: 'fresh', label: w.fresh, n: rules.length - changes }, { id: 'change', label: w.change, n: changes }], { key: 'offer-kind', all: w.all, clear: w.clear, name: w.show, short: w.kind, count: count }, filter.kind, sift));
    if (groups.length > 1) filters.push(look.chips(groups.map(function (group) { return { id: group.id, label: group.title, n: group.rules.length }; }), { key: 'offer', all: w.all, clear: w.clear, name: w.show, short: w.from, count: count }, filter.group, sift));
    given.filters.replaceChildren.apply(given.filters, filters);

    given.box.className = 'uix-offer';
    given.box.replaceChildren.apply(given.box, [el('p', { class: 'uix-quiet', text: w.how })].concat(boxes.map(function (box) { return box.node; }), [
      el('div', { class: 'uix-offer-foot' }, [el('div', {}, [el('label', {}, [whole, wholeName]), go, take]), away, said, el('p', { class: 'uix-quiet', text: w.isPublic })])]));
    sift();
    var fit = function () { rules.forEach(function (rule) { boxes.forEach(function (box) { var one = box.cards[rule.id]; if (one && !one.node.querySelector('textarea').hidden) one.grow(); }); }); };
    rules.forEach(function (rule) { boxes.forEach(function (box) { if (box.cards[rule.id]) box.cards[rule.id].open(own[rule.id] !== undefined); }); });
    /* A field is as high as its words, also in a window of another width: it never scrolls by itself. */
    if (watcher) window.removeEventListener('resize', watcher);
    window.addEventListener('resize', watcher = fit);
  }

  var watcher = null;
  window.UIXOFFER = { draw: draw };
})();
