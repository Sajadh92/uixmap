/* UIX-Map spec viewer: explains the board under the stage, then the summary for the owner. Runs in the host page. */
(function () {
  'use strict';

  var WORDS = {
    en: { spec: 'Specification', lead: 'Everything a reviewer or a developer needs to know about this board.', parts: 'Parts of the specification',
      contents: 'What is on this board', owner: 'Rules of the owner', ownerLead: 'This list wins over every other rule.', method: 'Design rules used',
      methodLead: 'Rules from the library that were applied to this board, and the ones left out with the reason.', components: 'Components used',
      componentsLead: 'Shared parts. A change in a component reaches every board that uses it.', sizes: 'Frame sizes',
      sizesLead: 'Each frame has the real size of its device and is scaled to fit your window.', motion: 'Motion',
      motionLead: 'Every movement, what starts it, and what a person sees who asked for less motion.', texts: 'Texts in every language',
      textsLead: 'The exact words, by key.', exceptions: 'Exceptions', exceptionsLead: 'Where the design leaves a rule on purpose, and who decided it.',
      log: 'Change log', logLead: 'What changed in each version, and what the last build did.', summary: 'Summary for the owner',
      noRules: 'No rules are recorded for this board yet.', noMethod: 'No rule data in this build yet.', noExceptions: 'No exceptions.',
      noLog: 'No versions are recorded yet.', noComponents: 'This board uses no shared component.', noMotion: 'Nothing on this board moves.', noTexts: 'This board has no texts of its own.',
      behaviour: 'Behaviour', behaviourLead: 'What happens when a person does something, and what a still picture cannot show.', noBehaviour: 'No behaviour is written down yet.', does: 'What happens', act: 'When',
      access: 'Accessibility', accessLead: 'How people use this board with a keyboard, a screen reader, large text or less motion.', noAccess: 'Nothing is written down yet about access.', how: 'How', subject: 'What',
      a11yParts: 'What each component promises', role: 'Role and name', keys: 'Keyboard', focus: 'Focus', announces: 'What is read out', native: 'Native name', noNative: 'no name yet',
      id: 'Id', rule: 'Rule', why: 'Why', source: 'Source', status: 'Status', tryIt: 'Try', reason: 'Reason', name: 'Name', states: 'States',
      variants: 'Variants', what: 'What moves', trigger: 'Starts when', duration: 'Time', easing: 'Curve', reduced: 'With less motion', key: 'Key',
      version: 'Version', date: 'Date', change: 'Change', device: 'Device', size: 'Size', touch: 'Smallest control', advice: 'Advised instead', words: 'Words of the user', onRecord: 'Approved by the owner',
      applied: 'applied', skipped: 'left out', na: 'does not apply here', ask: 'open question', approved: 'approved', proposed: 'waits for approval', inherited: 'comes from a base board',
      design: 'design decision', screens: 'Screens', langs: 'Languages', themes: 'Themes', devices: 'Devices', roles: 'Roles', data: 'Data sets',
      covered: 'Rules that match this board: {m}. Applied: {n}. From a base board: {b}. Left out with a reason: {s}. Do not apply here: {a}. Not decided yet: {k}.', report: 'Last build', api: 'Backend check', apiLead: 'What the server must give each element, and whether it does today.', noApi: 'No element is linked to the backend yet.',
      screen: 'Screen', element: 'Element', endpoint: 'Endpoint', field: 'Field', needsBoards: 'Boards this one builds on', notApplicable: 'States that do not apply', file: 'Source folder', rulesOf: 'Rules',
      be_yes: 'ready', be_partial: 'partly there', be_missing: 'missing', be_later: 'later', be_changed: 'design changed', be_done: 'done now',
      gaps: 'What the backend lacks', gapsLead: 'Each gap has a number that never changes. The developers use the same number.', noGaps: 'Nothing is missing for this board.',
      noGapsFile: 'Nobody has compared this board with the backend yet.', gap: 'Gap', asks: 'What it needs', priority: 'Priority', issue: 'Issue', noIssue: 'none', closed: 'closed',
      high: 'high', medium: 'medium', low: 'low' },
    ar: { spec: 'المواصفات', lead: 'كل ما يحتاج المراجع أو المطور معرفته عن هذه اللوحة.', parts: 'أقسام المواصفات',
      contents: 'ما الموجود في هذه اللوحة', owner: 'قواعد صاحب المشروع', ownerLead: 'هذه القائمة تغلب كل قاعدة أخرى.', method: 'قواعد التصميم المستخدمة',
      methodLead: 'قواعد المكتبة التي طُبقت على هذه اللوحة، والقواعد المتروكة مع السبب.', components: 'المكونات المستخدمة',
      componentsLead: 'أجزاء مشتركة. أي تغيير في مكون يصل إلى كل لوحة تستخدمه.', sizes: 'قياسات الإطارات',
      sizesLead: 'كل إطار بالحجم الحقيقي لجهازه، ومصغر حسب عرض نافذتك.', motion: 'الحركة',
      motionLead: 'كل حركة، وما الذي يبدأها، وماذا يرى من طلب تقليل الحركة.', texts: 'النصوص بكل اللغات',
      textsLead: 'النص الحرفي لكل مفتاح.', exceptions: 'الاستثناءات', exceptionsLead: 'أين يترك التصميم قاعدة عن قصد، ومن قرر ذلك.',
      log: 'سجل التغيير', logLead: 'ما الذي تغير في كل نسخة، وماذا فعل آخر بناء.', summary: 'ملخص لصاحب المشروع',
      noRules: 'لا توجد قواعد مسجلة لهذه اللوحة بعد.', noMethod: 'لا توجد بيانات قواعد في هذا البناء بعد.', noExceptions: 'لا توجد استثناءات.',
      noLog: 'لا توجد نسخ مسجلة بعد.', noComponents: 'لا تستخدم هذه اللوحة أي مكون مشترك.', noMotion: 'لا شيء يتحرك في هذه اللوحة.', noTexts: 'لا توجد نصوص خاصة بهذه اللوحة.',
      behaviour: 'السلوك', behaviourLead: 'ماذا يحدث عندما يفعل الشخص شيئا، وما لا تظهره الصورة الثابتة.', noBehaviour: 'لم يُكتب أي سلوك بعد.', does: 'ماذا يحدث', act: 'عندما',
      access: 'إمكانية الوصول', accessLead: 'كيف يُستخدم هذا التصميم بلوحة المفاتيح أو قارئ الشاشة أو النص الكبير أو الحركة المخففة.', noAccess: 'لم يُكتب شيء عن إمكانية الوصول بعد.', how: 'كيف', subject: 'الموضوع',
      a11yParts: 'ما الذي يضمنه كل مكون', role: 'الدور والاسم', keys: 'لوحة المفاتيح', focus: 'التركيز', announces: 'ما يُقرأ بصوت', native: 'الاسم في المنصة', noNative: 'لا يوجد اسم بعد',
      id: 'الرقم', rule: 'القاعدة', why: 'السبب', source: 'المصدر', status: 'الحالة', tryIt: 'جرّب', reason: 'السبب', name: 'الاسم', states: 'الحالات',
      variants: 'الأشكال', what: 'ما الذي يتحرك', trigger: 'متى يبدأ', duration: 'المدة', easing: 'المنحنى', reduced: 'مع تقليل الحركة', key: 'المفتاح',
      version: 'النسخة', date: 'التاريخ', change: 'التغيير', device: 'الجهاز', size: 'القياس', touch: 'أصغر عنصر تحكم', advice: 'النصيحة البديلة', words: 'كلام المستخدم', onRecord: 'وافق عليها المالك',
      applied: 'مطبقة', skipped: 'متروكة', na: 'لا تنطبق هنا', ask: 'سؤال مفتوح', approved: 'معتمدة', proposed: 'تنتظر الاعتماد', inherited: 'من لوحة أساسية',
      design: 'قرار تصميم', screens: 'الشاشات', langs: 'اللغات', themes: 'المظاهر', devices: 'الأجهزة', roles: 'الأدوار', data: 'مجموعات البيانات',
      covered: 'القواعد المطابقة لهذه اللوحة: {m}. المطبقة: {n}. من لوحة أساسية: {b}. المتروكة بسبب: {s}. لا تنطبق هنا: {a}. لم تُحسم بعد: {k}.', report: 'آخر بناء', api: 'فحص الخادم', apiLead: 'ما الذي يجب أن يعطيه الخادم لكل عنصر، وهل يعطيه اليوم.', noApi: 'لا يوجد عنصر مربوط بالخادم بعد.',
      screen: 'الشاشة', element: 'العنصر', endpoint: 'نقطة الاتصال', field: 'الحقل', needsBoards: 'اللوحات التي تعتمد عليها', notApplicable: 'حالات لا تنطبق', file: 'مجلد المصدر', rulesOf: 'القواعد',
      be_yes: 'موجود', be_partial: 'موجود جزئيا', be_missing: 'ناقص', be_later: 'لاحقا', be_changed: 'تغير التصميم', be_done: 'اكتمل',
      gaps: 'ما ينقص الخادم', gapsLead: 'لكل نقص رقم لا يتغير أبدا، والمطورون يستخدمون الرقم نفسه.', noGaps: 'لا شيء ناقص لهذه اللوحة.',
      noGapsFile: 'لم يقارن أحد هذه اللوحة بالخادم بعد.', gap: 'النقص', asks: 'ما المطلوب', priority: 'الأولوية', issue: 'رابط المتابعة', noIssue: 'لا يوجد', closed: 'مغلق',
      high: 'عالية', medium: 'متوسطة', low: 'منخفضة' }
  };
  var words = WORDS.en, say = function (key) { return key; };     /* say: the words of the bar file, given by the host */
  function w(key) { return words[key] || WORDS.en[key] || key; }

  /* the time of a yes: kept in UTC, read in the time of this device */
  function when(said) {
    var at = said.at && new Date(said.at);
    if (!at || isNaN(at)) return said.date;
    var two = function (n) { return ('0' + n).slice(-2); };
    return at.getFullYear() + '-' + two(at.getMonth() + 1) + '-' + two(at.getDate()) + ' ' + two(at.getHours()) + ':' + two(at.getMinutes());
  }

  function el(tag, props, children) {
    var node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (name) {
      if (props[name] === null || props[name] === undefined) return;
      if (name === 'text') node.textContent = props[name]; else node.setAttribute(name, props[name]);
    });
    (children || []).forEach(function (child) { if (child !== null && child !== undefined && child !== '') node.append(child); });
    return node;
  }
  function plain(value) {
    if (value === null || value === undefined) return '';
    if (Array.isArray(value)) return value.map(plain).filter(Boolean).join(', ');
    if (typeof value === 'object') return plain(value.label || value.title || value.name || value.text || value.id || '');
    return String(value);
  }
  function auto(text) { return el('span', { dir: 'auto', text: plain(text) }); }
  function code(text) { return el('span', { class: 'uix-id', dir: 'ltr', text: plain(text) }); }
  function tag(text) { return el('span', { class: 'uix-tag', text: text }); }
  function bullets(items) { return el('ul', {}, items.map(function (item) { return el('li', { dir: 'auto', text: plain(item) }); })); }
  /* A wide table scrolls inside its own box, and the keyboard can reach that box. */
  function table(label, heads, rows) {
    var head = el('tr', {}, heads.map(function (text) { return el('th', { scope: 'col', text: text }); }));
    var body = el('tbody', {}, rows.map(function (cells) {
      return el('tr', {}, cells.map(function (cell, at) {
        return el(at ? 'td' : 'th', at ? {} : { scope: 'row' }, [cell && cell.nodeType ? cell : auto(cell)]);
      }));
    }));
    return el('div', { class: 'uix-scroll', tabindex: '0', role: 'region', 'aria-label': label }, [el('table', {}, [el('thead', {}, [head]), body])]);
  }
  /* Only a real web address becomes a link. */
  function link(text, url) {
    if (!/^https:\/\//.test(url || '')) return auto(text);
    return el('a', { href: url, target: '_blank', rel: 'noopener noreferrer', dir: 'auto', text: text });
  }
  function source(value) {
    if (!value) return '';
    return typeof value === 'object' ? code([value.type, value.ref].filter(Boolean).join(': ')) : code(value);
  }

  function contents(data) {
    var given = (data.spec || {}).contents || {}, screens = given.screens || data.screens || [], out = [], extra = [];
    var line = function (key, rows) { if (rows && rows.length) out.push(w(key) + ': ' + rows.map(plain).join(', ')); };
    screens.forEach(function (screen) {
      out.push(w('screen') + ' ' + plain(screen) + '. ' + w('states') + ': ' + (screen.states || []).map(plain).join(', '));
      Object.keys(screen.notApplicable || {}).forEach(function (state) { extra.push([plain(screen), code(state), screen.notApplicable[state]]); });
    });
    line('langs', data.langs);
    line('themes', data.themes);
    if (screens.length) line('devices', data.devices);
    (data.axes || []).forEach(function (axis) {
      line(axis.id === 'role' ? 'roles' : axis.id === 'data' ? 'data' : axis.label, axis.values);
    });
    var held = ((data.spec || {}).fonts || []).filter(function (font) { return !font.embedded; }).map(function (font) { return font.family; });
    if (held.length) out.push(say('font.withheld', { n: held.filter(function (name, at) { return held.indexOf(name) === at; }).join(', ') }));
    var parts = [bullets(out)];
    if (extra.length) parts.push(el('h4', { text: w('notApplicable') }), table(w('notApplicable'), [w('screen'), w('status'), w('reason')], extra));
    if ((given.needs || []).length) {
      parts.push(el('h4', { text: w('needsBoards') }), el('ul', {}, given.needs.map(function (one) {
        return el('li', {}, [el('a', { href: one.file, dir: 'auto', text: one.title || one.id })]);
      })));
    }
    return parts;
  }
  /* The gap an element means: named in its row as gap:<key or number>, or the only one with the same endpoint. */
  function gapOf(one, gaps) {
    var named = /\bgap:\s*([a-z0-9-]+)/.exec([one.field, one.endpoint].join(' '));
    var found = gaps.filter(function (gap) { return named ? gap.key === named[1] || String(gap.n) === named[1] : one.backend !== 'yes' && gap.endpoint !== '-' && gap.endpoint === one.endpoint; });
    return found.length === 1 ? found[0] : null;
  }
  function api(data) {
    var rows = ((data.spec || {}).contents || {}).elements || [], known = (data.spec || {}).gaps || [];
    if (!rows.length) return [el('p', { text: w('noApi') })];
    return [table(w('api'), [w('element'), w('screen'), w('endpoint'), w('field'), w('status'), w('gap')], rows.map(function (one) {
      var gap = gapOf(one, known), field = plain(one.field).replace(/\bgap:\s*[a-z0-9-]+/, '').trim();
      return [one.element, code(one.screen), code(one.endpoint), code(field), tag(WORDS.en['be_' + one.backend] ? w('be_' + one.backend) : plain(one.backend)),
        gap ? el('a', { href: '#uix-gap-' + gap.n, dir: 'ltr', text: '#' + gap.n }) : ''];
    }))];
  }
  function gaps(data) {
    var rows = (data.spec || {}).gaps;
    if (!rows || !rows.length) return [el('p', { text: w(rows ? 'noGaps' : 'noGapsFile') })];
    return [table(w('gaps'), ['#', w('gap'), w('asks'), w('priority'), w('issue')], rows.map(function (one) {
      var asks = [one.endpoint].concat((one.fields || []).map(function (field) { return field.name + ': ' + field.type; })).filter(function (text) { return text && text !== '-'; });
      return [el('span', { id: 'uix-gap-' + one.n, class: 'uix-id', dir: 'ltr', text: '#' + one.n }),
        el('span', {}, [el('span', { class: 'uix-line' }, [auto(one.what), one.status === 'closed' ? ' ' : null, one.status === 'closed' ? tag(w('closed')) : null]), el('span', { class: 'uix-line' }, [auto(one.why)])]),
        el('span', {}, asks.map(function (text) { return el('span', { class: 'uix-line' }, [code(text)]); })),
        w(one.priority), one.issue ? link(one.issue, one.issue) : w('noIssue')];
    }))];
  }
  function ownerRules(data, rules) {
    var rows = (rules && rules.owner_rules || []).slice(), known = rows.map(function (rule) { return rule.id; });
    (data.rules || []).forEach(function (rule) { if (known.indexOf(rule.id) === -1) rows.push(rule); });
    if (!rows.length) return [el('p', { text: w('noRules') })];
    return [table(w('owner'), [w('id'), w('rule'), w('why'), w('source'), w('status'), w('tryIt')], rows.map(function (rule) {
      return [code(rule.id), (rule.name ? rule.name + '. ' : '') + plain(rule.text), rule.why, source(rule.source),
        rule.status ? w(rule.status) : '', rule.try];
    }))];
  }
  /* The library has every rule in English and Arabic: Arabic only for a bar in Arabic. */
  function inBarLang(data, rule) {
    return (data.project.barLang === 'ar' ? rule.ar || rule.en : rule.en || rule.ar) || rule.text || '';
  }
  function methodRules(data, rules) {
    if (!rules) return [el('p', { text: w('noMethod') })];
    var out = [], sum = rules.coverage, rows = rules.method_rules || [];
    if (sum) {
      out.push(el('p', { text: w('covered').replace('{n}', sum.applied).replace('{m}', sum.matched).replace('{k}', sum.undecided)
        .replace('{b}', sum.inherited || 0).replace('{s}', sum.skipped || 0).replace('{a}', sum.na || 0) }));
    }
    if (!rows.length) return out.length ? out : [el('p', { text: w('noMethod') })];
    out.push(table(w('method'), [w('id'), w('rule'), w('status'), w('reason'), w('source')], rows.map(function (rule) {
      var from = el('span');
      (rule.official || []).forEach(function (one, at) { from.append(at ? ', ' : '', link(plain(one.name) + (one.title ? ': ' + one.title : ''), one.url)); });
      if (!(rule.official || []).length && !rule.inherited) from.append(w('design'));
      return [code(rule.id), inBarLang(data, rule), tag(rule.inherited ? w('inherited') : w(rule.status)), rule.reason, from];
    })));
    return out;
  }
  function components(data) {
    var rows = (data.spec || {}).components || [];
    if (!rows.length) return [el('p', { text: w('noComponents') })];
    return [table(w('components'), [w('name'), w('variants'), w('states'), w('native'), w('rulesOf'), w('file')], rows.map(function (one) {
      var fresh = one.starter && one.starter.unchanged;
      return [el('span', {}, [code(one.name), fresh ? ' ' : null, fresh ? tag(say('starter.unchanged')) : null]), one.variants, one.states,
        natives(one.native || []), code(one.rules), code(one.path)];
    }))];
  }
  /* A name is only a proposal until somebody opened the official page. The table says so. */
  function natives(rows) {
    return el('span', {}, rows.map(function (one) {
      var checked = one.checked && one.checked.date;
      return el('span', { class: 'uix-line' }, one.name ? [code(one.platform + ': ' + one.name), ' ', checked ? link(one.checked.date, one.checked.url) : tag(say('native.unchecked'))]
        : [code(one.platform + ':'), ' ' + w('noNative')]);
    }));
  }
  function behaviour(data) {
    var rows = (data.spec || {}).behaviour || [];
    if (!rows.length) return [el('p', { text: w('noBehaviour') })];
    return [table(w('behaviour'), [w('act'), w('does')], rows.map(function (one) { return [one.what, one.does]; }))];
  }
  function access(data) {
    var rows = (data.spec || {}).access || [], out = [];
    var parts = ((data.spec || {}).components || []).filter(function (one) { return one.a11y; });
    if (rows.length) out.push(table(w('access'), [w('subject'), w('how')], rows.map(function (one) { return [one.what, one.how]; })));
    if (parts.length) {
      out.push(el('h4', { text: w('a11yParts') }), table(w('a11yParts'), [w('name'), w('role'), w('keys'), w('focus'), w('announces'), w('touch'), w('reduced'), w('source')], parts.map(function (one) {
        var a = one.a11y;
        return [code(one.name), [a.role, a.name], el('span', {}, (a.keys || []).map(function (row) {
          return el('span', { class: 'uix-line' }, [code(row.key), ' ', auto(row.does)]);
        })), a.focus, a.announces, a.touch, a.reduced, code(a.source)];
      })));
    }
    return out.length ? out : [el('p', { text: w('noAccess') })];
  }
  function sizes(data) {
    return [table(w('sizes'), [w('device'), w('size'), w('touch')], data.devices.map(function (device) {
      return [device.label, code(device.w + ' × ' + device.h), code(device.touchMin + ' px')];
    }))];
  }
  function motion(data) {
    var rows = (data.spec || {}).motion || [];
    if (!rows.length) return [el('p', { text: w('noMotion') })];
    return [table(w('motion'), [w('what'), w('trigger'), w('duration'), w('easing'), w('reduced')], rows.map(function (one) {
      return [one.what, one.trigger, code(one.duration), code(one.easing), one.reduced];
    }))];
  }
  function texts(data) {
    var rows = (data.spec || {}).texts || [], langs = data.langs || [];
    if (!rows.length) return [el('p', { text: w('noTexts') })];
    return [table(w('texts'), [w('key')].concat(langs.map(function (lang) { return lang.label; })), rows.map(function (one) {
      return [code(one.key)].concat(langs.map(function (lang) {
        return el('span', { lang: lang.id, dir: lang.dir, text: plain((one.values || {})[lang.id]) });
      }));
    }))];
  }
  function exceptions(data, rules) {
    var rows = rules && rules.exceptions || [];
    if (!rows.length) return [el('p', { text: w(rules ? 'noExceptions' : 'noMethod') })];
    return [table(w('exceptions'), [w('id'), w('rule'), w('reason'), w('advice'), w('words'), w('date')], rows.map(function (one) {
      var said = one.approved || {};
      return [code(one.id || one.kind), code(plain(one.rules) || [one.check, one.target].filter(Boolean).join(' ')), one.reason, one.advice, said.words || w('onRecord'), code(when(said))];
    }))];
  }
  function log(data) {
    var spec = data.spec || {}, rows = spec.log || [], out = [], built = (spec.report || {}).boards || [];
    out.push(rows.length ? table(w('log'), [w('version'), w('date'), w('change')], rows.map(function (one) {
      return [code('v' + one.version), code(one.date), one.text];
    })) : el('p', { text: w('noLog') }));
    if (built.length) {
      out.push(el('h4', { text: w('report') }), el('ul', {}, built.map(function (one) {
        return el('li', {}, [code(one.id + ': ' + one.action + ((one.why || []).length ? ' (' + one.why.join(', ') + ')' : ''))]);
      })));
    }
    return out;
  }

  /* The numbers are those of the board anatomy. A part that a later phase adds keeps its place. */
  var PARTS = [
    [1, 'contents', '', contents], [2, 'owner', 'ownerLead', ownerRules], [3, 'method', 'methodLead', methodRules],
    [4, 'components', 'componentsLead', components], [5, 'sizes', 'sizesLead', sizes], [6, 'behaviour', 'behaviourLead', behaviour],
    [7, 'motion', 'motionLead', motion], [8, 'access', 'accessLead', access],
    [9, 'texts', 'textsLead', texts], [10, 'api', 'apiLead', api], [11, 'gaps', 'gapsLead', gaps],
    [13, 'exceptions', 'exceptionsLead', exceptions], [14, 'log', 'logLead', log]];

  /* A board without screens leaves out the parts that speak about screens, unless something is written there. */
  function fits(data, key) {
    if ((data.screens || []).length || ['sizes', 'behaviour', 'motion', 'access', 'texts', 'api', 'gaps'].indexOf(key) === -1) return true;
    return ['behaviour', 'motion', 'access'].indexOf(key) !== -1 && ((data.spec || {})[key] || []).length > 0;
  }
  function show(data, bar) {
    if (bar) say = bar;
    words = WORDS[data.project.barLang] || WORDS.en;
    var rules = (data.spec || {}).rules || null, box = document.getElementById('spec'), sum = document.getElementById('uix-summary');
    var parts = PARTS.filter(function (part) { return fits(data, part[1]); });
    box.replaceChildren(
      el('div', {}, [el('h2', { class: 'uix-h', id: 'uix-spec-h', text: w('spec') }), el('p', { class: 'uix-lead', text: w('lead') })]),
      el('ul', { class: 'uix-toc', 'aria-label': w('parts') }, parts.map(function (part) {
        return el('li', {}, [el('a', { href: '#uix-part-' + part[0], text: part[0] + '. ' + w(part[1]) })]);
      })));
    box.setAttribute('aria-labelledby', 'uix-spec-h');
    parts.forEach(function (part) {
      var id = 'uix-part-' + part[0];
      box.append(el('section', { class: 'uix-part', id: id, 'aria-labelledby': id + '-h' }, [
        el('h3', { id: id + '-h' }, [el('span', { text: part[0] + '. ' }), w(part[1])]),
        part[2] ? el('p', { text: w(part[2]) }) : null].concat(part[3](data, rules))));
    });
    var lines = data.summary || [];
    sum.hidden = !lines.length;
    if (!lines.length) return;
    sum.setAttribute('aria-labelledby', 'uix-sum-h');
    sum.replaceChildren(el('h2', { class: 'uix-h', id: 'uix-sum-h', text: w('summary') }), bullets(lines));
  }

  window.UIXSPEC = { show: show };
})();
