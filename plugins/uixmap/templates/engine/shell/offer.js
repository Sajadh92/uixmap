/* The page that offers the rules of this project to the library of UIX-Map. Nothing leaves it by itself: the owner picks rules,
   reads and changes the text, and GitHub gets it only when they send the form there, with their own account. */
(function () {
  'use strict';

  var look = window.UIXLOOK, el = look.el, icon = look.icon;
  /* Who is not signed in goes through the sign-in page of GitHub, which writes the link once more in its own. It loses a link that is longer than this there, and the owner would find an empty form. */
  var FORM = 'https://github.com/Sajadh92/uixmap/issues/new?template=rule.yml', LONGEST = 7000;
  var WORDS = {
    en: { all: 'All', clear: 'Clear', from: 'Where they come from', show: 'Show only', kind: 'Kind', fresh: 'New', change: 'Changes to the library', shown: '{n} of {m}', every: 'Choose all', none: 'Choose none', why: 'Why', fits: 'Fits', changes: 'Changes {id}',
      sent: 'What the issue will say', how: 'Every word here can be changed. Take out names and details that are only yours. If you know where a rule fits and where it does not, write it.', empty: 'Choose a rule, and its text stands here.', drop: 'Take out', text: 'Text of {id}',
      go: 'Open on GitHub', copy: 'Copy the text', copied: 'Copied.', isPublic: 'Everybody can read the issue. Nothing is sent before you press Create there, with your own account.',
      long: 'The text is too long for a link, so it is copied when you press. Paste it into the form.', pasted: 'The text is copied. Paste it into the form that opened.', hand: 'The text could not be copied. Mark it here and copy it yourself.' },
    ar: { all: 'الكل', clear: 'مسح', from: 'من أين جاءت', show: 'عرض', kind: 'النوع', fresh: 'جديدة', change: 'تعديل على المكتبة', shown: '{n} من {m}', every: 'اختر الكل', none: 'ألغِ الكل', why: 'السبب', fits: 'تناسب', changes: 'تعدل {id}',
      sent: 'ما سيُكتب في الطلب', how: 'كل كلمة هنا قابلة للتغيير. احذف الأسماء والتفاصيل التي تخصك وحدك. وإن كنت تعرف أين تنفع القاعدة وأين لا تنفع فاكتب ذلك.', empty: 'اختر قاعدة ليظهر نصها هنا.', drop: 'أزلها', text: 'نص {id}',
      go: 'افتح على GitHub', copy: 'انسخ النص', copied: 'نُسخ.', isPublic: 'يستطيع الجميع قراءة الطلب. ولا يُرسل شيء قبل أن تضغط Create هناك من حسابك.',
      long: 'النص أطول من أن يحمله رابط، فيُنسخ حين تضغط. الصقه في النموذج.', pasted: 'نُسخ النص. الصقه في النموذج الذي فُتح.', hand: 'لم يُنسخ النص. حدده هنا وانسخه بنفسك.' }
  };
  /* The words of the text itself, in the language that the rules are read in. */
  var TEXT = { en: { fresh: 'A new rule', change: 'A change to ', rule: 'Rule', why: 'Why', about: 'About', when: 'Only when', suits: 'Fits best' },
    ar: { fresh: 'قاعدة جديدة', change: 'تعديل على ', rule: 'القاعدة', why: 'السبب', about: 'عن', when: 'فقط عندما', suits: 'تناسب أكثر' } };
  /* What the reader chose and wrote outlives a new drawing, such as another language. */
  var on = {}, written = {}, filter = { group: [], kind: [] };

  function proposal(rule, lang, names) {
    var say = TEXT[lang] || TEXT.en, nameless = function (text) { return names.reduce(function (all, name) { return all.split(name).join('(product)'); }, String(text || '')); };
    return ['### ' + (rule.over.length ? say.change + rule.over.join(', ') : say.fresh), '- ' + say.rule + ': ' + nameless(rule.text), rule.why ? '- ' + say.why + ': ' + nameless(rule.why) : ''].concat(['about', 'when', 'suits'].map(function (key) {
      return (rule[key] || []).length ? '- ' + say[key] + ': ' + rule[key].join(', ') : '';
    })).filter(Boolean).join('\n');
  }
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
    var w = WORDS[given.lang] || WORDS.en, own = written[given.lang] = written[given.lang] || {}, ids = {}, groups = [], texts = {};
    rules.forEach(function (rule) {
      if (!ids[rule.group]) groups.push(ids[rule.group] = { id: rule.group || 'product', title: rule.from, rules: [] });
      ids[rule.group].rules.push(rule);
    });
    var said = el('p', { class: 'uix-offer-told', role: 'status' }), sent = el('div', { class: 'uix-offer-texts' });
    var go = el('a', { class: 'uix-main-go', target: '_blank', rel: 'noopener' }, [el('span', { text: w.go }), el('b', { class: 'uix-num' })]), take = el('button', { type: 'button', class: 'uix-go' }, [icon('copy'), w.copy]);
    var chosen = function () { return rules.filter(function (rule) { return on[rule.id]; }); };
    var whole = function () { return chosen().map(function (rule) { return own[rule.id].trim(); }).filter(Boolean).join('\n\n'); }, long = false;

    function grow(area) { area.style.blockSize = 'auto'; area.style.blockSize = area.scrollHeight + 2 + 'px'; }
    function text(rule) {
      if (own[rule.id] === undefined) own[rule.id] = proposal(rule, given.lang, given.names);
      var area = el('textarea', { rows: 3, dir: 'auto', spellcheck: 'false', 'aria-label': w.text.replace('{id}', rule.id) });
      area.value = own[rule.id];
      area.addEventListener('input', function () { own[rule.id] = area.value; grow(area); link(); });
      return { area: area, node: el('div', {}, [el('div', {}, [el('b', { dir: 'auto', text: rule.name || rule.id }), el('button', { type: 'button', class: 'uix-offer-x', 'data-clear': true, 'aria-label': w.drop + ': ' + (rule.name || rule.id), title: w.drop, 'data-drop': rule.id }, [icon('close')])]), area]) };
    }
    /* The link carries exactly the text that stands on the page. */
    function link() {
      var n = chosen().filter(function (rule) { return own[rule.id].trim(); }).length, title = n === 1 ? 'Rule: one proposal from a project' : 'Rule: ' + n + ' proposals from a project', plain = FORM + '&title=' + encodeURIComponent(title), full = plain + '&rules=' + encodeURIComponent(whole());
      long = encodeURIComponent(full).length > LONGEST;
      if (n) go.setAttribute('href', long ? plain : full); else go.removeAttribute('href');
      go.toggleAttribute('data-off', !n);
      if (n) go.removeAttribute('aria-disabled'); else go.setAttribute('aria-disabled', 'true');
      go.lastElementChild.textContent = n || '';
      go.lastElementChild.hidden = !n;
      take.disabled = !n;
      said.textContent = long ? w.long : '';
    }
    function show() {
      var all = chosen(), keep = {};
      all.forEach(function (rule) { keep[rule.id] = texts[rule.id] || text(rule); });
      texts = keep;
      sent.replaceChildren.apply(sent, all.length ? all.map(function (rule) { return texts[rule.id].node; }) : [el('p', { class: 'uix-quiet', text: w.empty })]);
      all.forEach(function (rule) { grow(texts[rule.id].area); });
      boxes.forEach(function (box) {
        box.rules.forEach(function (rule) { box.ticks[rule.id].checked = Boolean(on[rule.id]); });
        ways(box);
      });
      link();
    }
    /* The button of a group is about the rules that the filter shows, never about one that nobody sees. */
    function seen(box) { return box.rules.filter(function (rule) { return !box.rows[rule.id].hidden; }); }
    function full(box) { return seen(box).every(function (rule) { return on[rule.id]; }); }
    function ways(box) { box.every.hidden = seen(box).length < 2; box.every.textContent = full(box) ? w.none : w.every; }
    var boxes = groups.map(function (group) {
      var ticks = {}, rows = {}, every = el('button', { type: 'button', class: 'uix-go' }), box;
      var list = el('ul', { class: 'uix-lines' }, group.rules.map(function (rule) {
        var fits = [].concat(rule.about || [], rule.when || [], rule.suits || []);
        ticks[rule.id] = el('input', { type: 'checkbox' });
        ticks[rule.id].addEventListener('change', function () { on[rule.id] = ticks[rule.id].checked; show(); });
        return rows[rule.id] = el('li', {}, [el('label', {}, [ticks[rule.id], el('span', {}, [rule.name ? el('b', { dir: 'auto', text: rule.name }) : null, el('span', { dir: 'auto', text: rule.text }),
          rule.why ? el('small', {}, [el('i', { text: w.why }), ' ', el('span', { dir: 'auto', text: rule.why })]) : null, fits.length ? el('small', {}, [el('i', { text: w.fits }), ' ', fits.join(given.lang === 'ar' ? '، ' : ', ')]) : null,
          rule.over.length ? el('small', {}, [el('em', { text: w.changes.replace('{id}', rule.over.join(', ')) })]) : null])])]);
      }));
      every.addEventListener('click', function () {
        var to = !full(box);
        seen(box).forEach(function (rule) { on[rule.id] = to; });
        show();
      });
      return box = { id: group.id, rules: group.rules, ticks: ticks, rows: rows, every: every, node: el('section', { class: 'uix-sec', id: 's-' + group.id.replace(/[^\w-]/g, '-') }, [el('header', {}, [el('h2', { dir: 'auto', text: group.title }), every]), list]) };
    });
    sent.addEventListener('click', function (event) { var one = event.target.closest('[data-drop]'); if (one) { on[one.dataset.drop] = false; show(); } });
    take.addEventListener('click', function () { copy(whole(), function (done) { said.textContent = done ? w.copied : w.hand; }); });
    go.addEventListener('click', function () { if (long) copy(whole(), function (done) { said.textContent = done ? w.pasted : w.hand; }); });

    /* By the screen that a rule was made for, and by kind when there are both kinds. */
    function sift() {
      var kind = function (rule) { return !filter.kind.length || filter.kind.indexOf(rule.over.length ? 'change' : 'fresh') !== -1; }, n = 0;
      boxes.forEach(function (box) {
        var open = !filter.group.length || filter.group.indexOf(box.id) !== -1, left = 0;
        box.rules.forEach(function (rule) { var yes = open && kind(rule); box.rows[rule.id].hidden = !yes; left += yes; });
        box.node.hidden = !left;
        ways(box);
        n += left;
      });
      return [n, rules.length];
    }
    var said2 = function (n, m) { return w.shown.replace('{n}', n).replace('{m}', m); }, changes = rules.filter(function (rule) { return rule.over.length; }).length, filters = [];
    if (changes && changes < rules.length) filters.push(look.chips([{ id: 'fresh', label: w.fresh, n: rules.length - changes }, { id: 'change', label: w.change, n: changes }], { key: 'offer-kind', all: w.all, clear: w.clear, name: w.show, short: w.kind, count: said2 }, filter.kind, sift));
    if (groups.length > 1) filters.push(look.chips(groups.map(function (group) { return { id: group.id, label: group.title, n: group.rules.length }; }), { key: 'offer', all: w.all, clear: w.clear, name: w.show, short: w.from, count: said2 }, filter.group, sift));
    given.filters.replaceChildren.apply(given.filters, filters);

    given.box.className = 'uix-offer';
    given.box.replaceChildren(el('div', { class: 'uix-offer-list' }, boxes.map(function (box) { return box.node; })), el('div', { class: 'uix-offer-side' }, [
      el('section', { class: 'uix-offer-sent', 'aria-label': w.sent }, [el('h2', { text: w.sent }), el('p', { class: 'uix-quiet', text: w.how }), sent]),
      el('div', { class: 'uix-offer-foot' }, [el('div', { class: 'uix-gos' }, [go, take]), said, el('p', { class: 'uix-quiet', text: w.isPublic })])]));
    sift();
    show();
  }

  window.UIXOFFER = { draw: draw };
})();
