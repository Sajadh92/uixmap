/* UIX-Map design system: every token and shared component, drawn from the same source the boards use. */
(function () {
  'use strict';

  var WORDS = {
    en: { title: 'Design system', lead: 'Every colour, size, movement and shared part of the product, in one place. All boards read from here, so a change on this page reaches all of them.',
      parts: 'Sections', rules: 'Rules', step: 'Step', pass: 'Pass', fail: 'Fail', needs: 'needs {n}:1', none: 'The project has no values here yet.', theme: 'Theme',
      glance: 'At a glance', glanceT: 'The colours by the room they take on a screen, the letters, and the main parts together.', shares: 'Colours by the room they take', letters: 'Letters',
      usedOf: '{n} of {m} steps in use', usedDot: 'A dot marks a step that a colour by job uses.', ground: 'Each colour, and what it does', job: 'Job', contrast: 'Contrast', allPass: 'All {n} pairs pass', someFail: '{n} of {m} pairs fail',
      min: 'Needs {n}:1 or more', own: 'On a colour of its own', g_bg: 'Surfaces', g_text: 'Texts', g_border: 'Borders', g_action: 'Buttons and actions', g_link: 'Links', g_focus: 'Focus', g_status: 'Statuses', g_other: 'Others', parts0: 'Main parts', digits: 'Digits',
      s0: 'The style', p0: 'The look that was chosen for this product. Every part below, and every page, follows it.', remember: 'What people remember', laws: 'Its laws',
      r0: ['A new part is drawn by these laws, as if it had been there from the start.', 'A part that needs to break a law is a question for the owner.'], near: 'Closest style of the library: {n}', main: 'The main parts in this style',
      s1: 'Colour ramps', p1: 'The only place where a colour is written as a number. Each family has steps from light to dark.',
      idle: 'Not in use', idleT: 'No role takes its colour from these families. They wait here until a role needs them.',
      r1: ['A screen never uses a step directly. It uses a colour by its job, from the next section.', 'The colour of the brand stays exactly as it was given.'],
      s2: 'Colours by job', p2: 'Each colour is named after what it does. Every pair that is used together shows its measured contrast.',
      r2: ['Text needs 4.5:1 on its background. Large text, borders and the focus ring need 3:1.', 'Colour never carries a meaning alone. Add a word or an icon.'],
      noPairs: 'No pairs are declared for this theme.',
      ways: 'The main button, two ways', waysT: 'The brand colour is too light to stand out from a light page by itself. Both ways below can be read. Say which one you want.',
      way_brand: 'The brand colour as it is, with a dark label and a darker edge', way_deep: 'A darker shade of the brand colour', chosen: 'In use now', wayFill: 'Fill', wayText: 'Label', wayEdge: 'Edge',
      alike: 'Colours that look alike', alikeT: 'Do not tell these apart by colour alone: {n}. Use an icon and a word.', noAlike: 'No two colour families are too close to tell apart.',
      s3: 'Type', p3: 'Sizes, weights, and the font and line height of each language.',
      r3: ['Use these sizes only. A new size is a decision for the whole product.', 'Each language keeps its own line height, because letters differ in height.'],
      sizes: 'Sizes', weights: 'Weights', langs: 'Languages', leading: 'line height {n}',
      s4: 'Space', p4: 'The distance between things. Small steps join what belongs together, large steps separate groups.',
      r4: ['Use a step from this list, never a number between two steps.'],
      s5: 'Corners and borders', p5: 'How round a corner is, and how thick a line is.', r5: ['Parts of the same kind have the same corner.', 'A border that marks a control needs 3:1 against the page.'],
      radius: 'Corners', border: 'Borders',
      s6: 'Shadows', p6: 'A shadow says that something lies above the page.', r6: ['Do not use a shadow as the only edge of a control.'],
      s7: 'Motion', p7: 'How long a change takes and how it speeds up and slows down. Press the button to see each one.',
      r7: ['Motion explains a change. It never delays the user.', 'With less motion, nothing travels. The state changes at once.'],
      play: 'Play', reduced: 'Motion is reduced now: only the colour changes.', curves: 'Curves', times: 'Times', distance: 'Distances',
      s8: 'Base layer', p8: 'Things a browser draws in its own way if nobody designs them. Try each one.',
      r8: ['Nothing is left at the look of the browser.', 'Check boxes, lists and date fields are components. They never appear as raw browser controls.'],
      select: 'Select this sentence with the mouse to see the selection colour.', scroll: 'Scroll this box to see the scroll bar.', line: 'Line {n}',
      focus: 'Press Tab to move through the controls and see the focus ring.', field: 'Text field', hint: 'Example text', area: 'Long text', button: 'Button', disabled: 'Not available', link: 'A link in a sentence',
      cursors: 'Pointer shapes', cText: 'over text', cPointer: 'over a button or link', cGrab: 'over something to drag', cNo: 'over something not available',
      s9: 'Touch size', p9: 'The smallest area a finger or a pointer can press.', r9: ['The picture may be smaller, but the area that reacts may not.'],
      token: 'this project', floor: 'lowest value the standard allows',
      s10: 'Components', p10: 'Shared parts with their shapes and states. Boards use these and never draw their own copy.',
      r10: ['Hover: point at the part. Focus: reach it with Tab. Both are live here.'], states: 'States: {n}', variants: 'Shapes: {n}', plain: 'default', noComponents: 'This board lists no components yet.',
      cannot: 'This part needs its own data and cannot be shown alone.', sample: 'Sample',
      fonts: 'Font files', inside: 'inside this file', withheld: 'not inside this file, so another font may be shown here', licence: 'licence: {n}', noLicence: 'licence unknown',
      s11: 'Icons', p11: 'One set for the whole product, with one grid and one line.',
      r11: ['An icon never stands alone when a word fits. A button with only an icon still has a name.', 'An icon that points forward or back turns around from right to left. A clock, a magnifier or a check mark never does.'],
      noIcons: 'The project has no icons yet.', iconList: 'Icons: {n}', iconT: 'An icon that turns around is drawn two times: from left to right, then from right to left.',
      turns_yes: 'turns around', turns_no: 'never turns around', turns_open: 'not decided yet',
      access: 'For every way of using it', role: 'Role', called: 'Name', keys: 'Keyboard', focusOf: 'Focus', announces: 'Read out', touch: 'Touch', still: 'Less motion', mirrors: 'Turns around from right to left', fixed: 'Never turns around',
      native: 'Native name', unchecked: 'not checked', noNative: 'no name yet', comma: ', ', used: 'Used on: {n}', unused: 'No board uses it yet.', starter: 'Starter, not changed yet' },
    ar: { title: 'نظام التصميم', lead: 'كل لون وقياس وحركة وجزء مشترك في المنتج، في مكان واحد. كل اللوحات تقرأ من هنا، فأي تغيير هنا يصل إليها كلها.',
      parts: 'الأقسام', rules: 'القواعد', step: 'الخطوة', pass: 'ناجح', fail: 'غير كاف', needs: 'المطلوب {n}:1', none: 'لا توجد قيم في المشروع هنا بعد.', theme: 'المظهر',
      glance: 'لمحة سريعة', glanceT: 'الألوان بقدر المساحة التي تأخذها من الشاشة، والحروف، والأجزاء الأساسية معا.', shares: 'الألوان بقدر مساحتها', letters: 'الحروف',
      usedOf: 'المستخدم {n} من {m} درجة', usedDot: 'النقطة تعني درجة يستخدمها لون حسب الوظيفة.', ground: 'كل لون وعمله', job: 'العمل', contrast: 'التباين', allPass: 'كل الأزواج ناجحة: {n}', someFail: 'غير كاف: {n} من {m}',
      min: 'المطلوب {n}:1 أو أكثر', own: 'فوق لون خاص به', g_bg: 'الأرضيات', g_text: 'النصوص', g_border: 'الحدود', g_action: 'الأزرار والأفعال', g_link: 'الروابط', g_focus: 'التركيز', g_status: 'الحالات', g_other: 'غيرها', parts0: 'الأجزاء الأساسية', digits: 'الأرقام',
      s0: 'الستايل', p0: 'الشكل الذي اختير لهذا المنتج. كل جزء في الأسفل وكل صفحة تتبعه.', remember: 'ما يتذكره الناس', laws: 'قوانينه',
      r0: ['أي جزء جديد يُرسم حسب هذه القوانين، كأنه كان موجودا من البداية.', 'الجزء الذي يحتاج أن يخالف قانونا هو سؤال لصاحب المشروع.'], near: 'أقرب ستايل من المكتبة: {n}', main: 'الأجزاء الأساسية بهذا الستايل',
      s1: 'درجات الألوان', p1: 'المكان الوحيد الذي يُكتب فيه اللون كرقم. كل عائلة لها درجات من الفاتح إلى الغامق.',
      idle: 'غير مستخدمة', idleT: 'لا توجد وظيفة تأخذ لونها من هذه العائلات. تبقى هنا إلى أن تحتاجها وظيفة.',
      r1: ['الشاشة لا تستخدم الدرجة مباشرة، بل تستخدم اللون حسب وظيفته من القسم التالي.', 'لون الهوية يبقى كما أُعطي بالضبط.'],
      s2: 'الألوان حسب الوظيفة', p2: 'كل لون اسمه حسب عمله. وكل زوج يُستخدم معا يظهر معه تباينه المقاس.',
      r2: ['النص يحتاج 4.5:1 فوق خلفيته. النص الكبير والحدود وحلقة التركيز تحتاج 3:1.', 'اللون لا يحمل المعنى وحده. أضف كلمة أو أيقونة.'],
      noPairs: 'لا توجد أزواج معلنة لهذا المظهر.',
      ways: 'الزر الرئيسي بطريقتين', waysT: 'لون الهوية فاتح، فلا يبرز وحده فوق صفحة فاتحة. الطريقتان أدناه مقروءتان. قل أيهما تريد.',
      way_brand: 'لون الهوية كما هو، مع نص داكن وحد أغمق', way_deep: 'درجة أغمق من لون الهوية', chosen: 'المستخدمة الآن', wayFill: 'التعبئة', wayText: 'النص', wayEdge: 'الحد',
      alike: 'ألوان متشابهة', alikeT: 'لا تفرق بين هذه باللون وحده: {n}. استخدم أيقونة وكلمة.', noAlike: 'لا توجد عائلتان متقاربتان لدرجة يصعب معها التفريق.',
      s3: 'النص', p3: 'الأحجام والأوزان، وخط كل لغة وارتفاع سطرها.',
      r3: ['استخدم هذه الأحجام فقط. أي حجم جديد قرار للمنتج كله.', 'لكل لغة ارتفاع سطر خاص، لأن ارتفاع الحروف يختلف.'],
      sizes: 'الأحجام', weights: 'الأوزان', langs: 'اللغات', leading: 'ارتفاع السطر {n}',
      s4: 'المسافات', p4: 'البعد بين الأشياء. المسافة الصغيرة تجمع ما ينتمي لبعضه، والكبيرة تفصل المجموعات.',
      r4: ['استخدم درجة من هذه القائمة، ولا تستخدم رقما بين درجتين.'],
      s5: 'الزوايا والحدود', p5: 'مقدار استدارة الزاوية وسمك الخط.', r5: ['الأجزاء من نفس النوع لها نفس الزاوية.', 'الحد الذي يبين عنصر تحكم يحتاج 3:1 مقابل الصفحة.'],
      radius: 'الزوايا', border: 'الحدود',
      s6: 'الظلال', p6: 'الظل يقول إن الشيء فوق الصفحة.', r6: ['لا تجعل الظل الحافة الوحيدة لعنصر تحكم.'],
      s7: 'الحركة', p7: 'كم يستغرق التغيير، وكيف يسرع ويبطئ. اضغط الزر لترى كل واحدة.',
      r7: ['الحركة تشرح التغيير ولا تؤخر المستخدم.', 'مع تقليل الحركة لا شيء ينتقل، والحالة تتغير فورا.'],
      play: 'شغّل', reduced: 'الحركة مخففة الآن: اللون فقط يتغير.', curves: 'المنحنيات', times: 'المدد', distance: 'المسافات',
      s8: 'الطبقة الأساسية', p8: 'أشياء يرسمها المتصفح بطريقته إذا لم يصممها أحد. جرّب كل واحدة.',
      r8: ['لا شيء يبقى على شكل المتصفح.', 'مربعات الاختيار والقوائم وحقول التاريخ مكونات، ولا تظهر أبدا كعناصر متصفح خام.'],
      select: 'حدد هذه الجملة بالمؤشر لترى لون التحديد.', scroll: 'مرر هذا الصندوق لترى شريط التمرير.', line: 'السطر {n}',
      focus: 'اضغط Tab للتنقل بين العناصر ورؤية حلقة التركيز.', field: 'حقل نص', hint: 'نص للمثال', area: 'نص طويل', button: 'زر', disabled: 'غير متاح', link: 'رابط داخل جملة',
      cursors: 'أشكال المؤشر', cText: 'فوق النص', cPointer: 'فوق زر أو رابط', cGrab: 'فوق شيء يُسحب', cNo: 'فوق شيء غير متاح',
      s9: 'حجم اللمس', p9: 'أصغر مساحة يمكن ضغطها بالإصبع أو المؤشر.', r9: ['يمكن أن يكون الرسم أصغر، أما المساحة التي تستجيب فلا.'],
      token: 'هذا المشروع', floor: 'أقل قيمة يسمح بها المعيار',
      s10: 'المكونات', p10: 'أجزاء مشتركة مع أشكالها وحالاتها. اللوحات تستخدمها ولا ترسم نسخة خاصة.',
      r10: ['المرور: ضع المؤشر فوق الجزء. التركيز: صل إليه بـ Tab. الاثنان يعملان هنا.'], states: 'الحالات: {n}', variants: 'الأشكال: {n}', plain: 'الأساسي', noComponents: 'لا تذكر هذه اللوحة أي مكون بعد.',
      cannot: 'هذا الجزء يحتاج بياناته الخاصة ولا يمكن عرضه وحده.', sample: 'مثال',
      fonts: 'ملفات الخطوط', inside: 'داخل هذا الملف', withheld: 'ليس داخل هذا الملف، فقد يظهر هنا خط آخر', licence: 'الرخصة: {n}', noLicence: 'الرخصة غير معروفة',
      s11: 'الأيقونات', p11: 'مجموعة واحدة للمنتج كله، بشبكة واحدة وسمك خط واحد.',
      r11: ['الأيقونة لا تقف وحدها إذا كان هناك مكان لكلمة. والزر الذي فيه أيقونة فقط يبقى له اسم.', 'الأيقونة التي تشير إلى الأمام أو الخلف تنقلب من اليمين إلى اليسار. الساعة والعدسة وعلامة الصح لا تنقلب أبدا.'],
      noIcons: 'لا توجد أيقونات في المشروع بعد.', iconList: 'الأيقونات: {n}', iconT: 'الأيقونة التي تنقلب مرسومة مرتين: من اليسار إلى اليمين، ثم من اليمين إلى اليسار.',
      turns_yes: 'تنقلب', turns_no: 'لا تنقلب أبدا', turns_open: 'لم يُقرر بعد',
      access: 'لكل طريقة استخدام', role: 'الدور', called: 'الاسم', keys: 'لوحة المفاتيح', focusOf: 'التركيز', announces: 'يُقرأ بصوت', touch: 'اللمس', still: 'حركة مخففة', mirrors: 'ينقلب من اليمين إلى اليسار', fixed: 'لا ينقلب أبدا',
      native: 'الاسم في المنصة', unchecked: 'لم يُتحقق منه', noNative: 'لا يوجد اسم بعد', comma: '، ', used: 'مستخدم في: {n}', unused: 'لا تستخدمه أي لوحة بعد.', starter: 'قالب جاهز لم يتغير بعد' }
  };
  var SENTENCES = { en: 'Clear words help people decide: 0123456789', ar: 'الكلمات الواضحة تساعد الناس على القرار: 0123456789',
    ckb: 'وشەی ڕوون یارمەتی خەڵک دەدات بڕیار بدەن: 0123456789' };
  var LETTERS = { en: 'Aa Bb Cc Dd Ee Ff Gg Hh Ii Jj Kk Ll Mm Nn Oo Pp Qq Rr Ss Tt Uu Vv Ww Xx Yy Zz', ar: 'ا ب ت ث ج ح خ د ذ ر ز س ش ص ض ط ظ ع غ ف ق ك ل م ن ه و ي',
    ckb: 'ا ب پ ت ج چ ح خ د ر ڕ ز ژ س ش ع غ ف ڤ ق ک گ ل ڵ م ن و ۆ ھ ە ی ێ' };
  var FLOOR = 24;

  /* ---------------------------------------------------------------- reading the tokens */

  /* Custom properties of the page, by reading its own style sheets. */
  function rootRules(use) {
    Array.prototype.forEach.call(document.styleSheets, function (sheet) {
      Array.prototype.forEach.call(sheet.cssRules || [], function (rule) { if (rule.selectorText && rule.style) use(rule); });
    });
  }
  function names(prefix) {
    var out = [];
    rootRules(function (rule) {
      if (rule.selectorText.indexOf(':root') === -1) return;
      Array.prototype.forEach.call(rule.style, function (name) { if (name.indexOf(prefix) === 0 && out.indexOf(name) === -1) out.push(name); });
    });
    return out;
  }
  function read(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  function langRead(lang, name) {
    var value = '';
    rootRules(function (rule) {
      if (new RegExp('\\[lang=["\']?' + lang + '["\']?\\]').test(rule.selectorText)) value = rule.style.getPropertyValue(name).trim() || value;
    });
    var other = /^var\((--[\w-]+)\)$/.exec(value);
    return other ? read(other[1]) : value || read(name);
  }
  function hex(value) {
    return '#' + value.slice(0, value[3] === 255 ? 3 : 4).map(function (part) { return (part < 16 ? '0' : '') + part.toString(16); }).join('');
  }
  function css(value) { return 'rgba(' + value[0] + ',' + value[1] + ',' + value[2] + ',' + (value[3] / 255) + ')'; }

  /* The same contrast rule as the build: alpha is laid over what is behind it first. */
  function over(top, under) { var a = top[3] / 255; return [0, 1, 2].map(function (at) { return top[at] * a + under[at] * (1 - a); }).concat(255); }
  function light(value) {
    var part = value.slice(0, 3).map(function (one) { one /= 255; return one <= 0.04045 ? one / 12.92 : Math.pow((one + 0.055) / 1.055, 2.4); });
    return 0.2126 * part[0] + 0.7152 * part[1] + 0.0722 * part[2];
  }
  function ratio(front, back, page) {
    if (back[3] < 255) back = over(back, page);
    if (front[3] < 255) front = over(front, back);
    var a = light(front), b = light(back);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  }

  UIX.action('t-system-play', function (button) {
    var ball = button.closest('.t-system-cell').querySelector('.t-system-ball');
    ball.classList.toggle('is-on');
  });

  UIX.template('system', function (page, ctx) {
    var data = UIX.data, host = UIX.host || {}, tokens = data.tokens || {}, html = UIX.html;
    var say = window.UIXPAGE.speak(WORDS, ctx), w = say.w, paper = function (name) { return window.UIXPAGE.paper(ctx, name); };
    var themes = data.themes || [], langs = data.langs || [], colours = tokens.colors || {}, numbers = tokens.numbers || {};
    var code = function (text) { return html`<span class="t-system-code" dir="ltr">${text}</span>`; };
    var quiet = function (text) { return html`<span class="t-system-quiet"><bdi>${text}</bdi></span>`; };
    var none = function () { return html`<p class="uix-none">${w('none')}</p>`; };
    var short = function (name, prefix) { return name.slice(prefix.length); };
    /* Names come from the style sheet. The number of the token file is shown when there is one. */
    var size = function (name) {
      var key = Object.keys(numbers).filter(function (one) { return '--' + one.replace(/\./g, '-') === name; })[0];
      return key === undefined ? read(name) : numbers[key] + (/^--motion-duration/.test(name) ? ' ms' : ' px');
    };
    var amount = function (name) { return parseFloat(size(name)) || 0; };
    var sorted = function (prefix) { return names(prefix).sort(function (a, b) { return amount(a) - amount(b); }); };

    /* A text in one language, or in several. The words of the project may be in another language than the board. */
    var pick = function (value) { return typeof value === 'string' ? value : value ? value[say.lang] || value[ctx.lang] || value.en || value[Object.keys(value)[0]] || '' : ''; };
    var roles = colours[ctx.theme] || colours[(themes[0] || {}).id] || {};
    var ink = function (value) { var dark = [0, 0, 0, 255], pale = [255, 255, 255, 255]; return css(ratio(dark, value, pale) >= ratio(pale, value, pale) ? dark : pale); };
    /* The first look at the product: its colours by the room they take, its letters, and its main parts. */
    var glance = function () {
      var big = ['bg.surface', 'bg.page', 'text.main', 'action.bg'].filter(function (name) { return roles[name]; });
      var few = Object.keys(roles).filter(function (name) { return /^status\..*\.solid$/.test(name); });
      return html`<div class="t-system-glance">
        ${big.length ? html`<div class="uix-box"><h3>${w('shares')}</h3><div class="t-system-share">${big.map(function (name) {
          return html`<div style="background:${css(roles[name])};color:${ink(roles[name])}"><b dir="ltr">${name}</b><span dir="ltr">${hex(roles[name])}</span></div>`;
        })}${few.length ? html`<div class="t-system-few" aria-hidden="true">${few.map(function (name) { return html`<i style="background:${css(roles[name])}"></i>`; })}</div>` : ''}</div></div>` : ''}
        <div class="uix-box"><h3>${w('letters')}</h3><div ${paper('t-system-letters')} aria-hidden="true"><span>${(LETTERS[ctx.lang] || LETTERS.en).split(' ').slice(0, 2).join(' ')} 128</span></div>${code(langRead(ctx.lang, '--type-family').split(',').slice(0, 2).join(','))}</div></div>`;
    };
    var style = function () {
      var one = data.look, main = ['button', 'field', 'text-field', 'select', 'choice', 'switch', 'tabs', 'status', 'message', 'toast'];
      var known = data.components || [], shown = main.map(function (name) { return known.filter(function (row) { return row.name === name; })[0]; }).filter(Boolean).slice(0, 6);
      /* A project with few parts of these kinds shows what it has. */
      known.forEach(function (row) { if (shown.length < 3 && shown.indexOf(row) === -1) shown.push(row); });
      return html`${one ? html`<div class="uix-box t-system-cell t-system-look"><p class="t-system-idea" dir="auto">${pick(one.idea)}</p>
          <dl class="t-system-facts">${pick(one.remember) ? html`<div><dt>${w('remember')}</dt><dd dir="auto">${pick(one.remember)}</dd></div>` : ''}${one.near ? html`<div><dt>${w('near', pick(one.nearName || one.near))}</dt><dd dir="auto">${pick(one.different)}</dd></div>` : ''}</dl></div>` : ''}${glance()}
        ${shown.length ? html`<h3>${w(one ? 'main' : 'parts0')}</h3><div data-even="260">${shown.map(function (row) { return sampleOf(row, (row.variants || [])[0] || '', (row.states || []).indexOf('open') === -1 ? '' : 'open'); })}</div>` : ''}
        ${one && one.laws.length ? html`<h3>${w('laws')}</h3><ol class="t-system-laws">${one.laws.map(function (law) { return html`<li class="uix-box" dir="auto">${pick(law)}</li>`; })}</ol>` : ''}`;
    };

    /* One family is one row: its name, then its steps from light to dark with the value inside. */
    var ramps = function () {
      var groups = {}, inUse = tokens.used || [];
      Object.keys(tokens.primitives || {}).forEach(function (name) {
        var parts = name.split('.'), family = parts.slice(1, -1).join('.') || parts[0];
        (groups[family] = groups[family] || []).push([parts[parts.length - 1], tokens.primitives[name], inUse.indexOf(name) !== -1]);
      });
      var list = Object.keys(groups);
      if (!list.length) return none();
      /* A family that no role points to is still here, but it does not stand among the colours of the product. */
      var idle = tokens.roles ? list.filter(function (family) { return tokens.roles.indexOf(family) === -1; }) : [];
      var draw = function (family) {
        var steps = groups[family];
        return html`<li><div><h3 dir="ltr">${family}</h3>${inUse.length ? quiet(w('usedOf', steps.filter(function (one) { return one[2]; }).length, steps.length)) : ''}</div><div class="t-system-ramp" dir="ltr">${steps.map(function (one) {
          return html`<div class="t-system-step"${one[2] ? html` data-used` : ''} style="background:${css(one[1])};color:${ink(one[1])}"><b>${one[0]}</b><span>${hex(one[1])}</span></div>`;
        })}</div></li>`;
      };
      return html`<ul class="t-system-ramps">${list.filter(function (family) { return idle.indexOf(family) === -1; }).map(draw)}</ul>${inUse.length ? html`<p class="t-system-quiet t-system-dot">${w('usedDot')}</p>` : ''}${idle.length
        ? html`<h3>${w('idle')}</h3><p class="t-system-quiet">${w('idleT')}</p><ul class="t-system-ramps">${idle.map(draw)}</ul>` : ''}`;
    };

    /* Contrast, by how much a pair needs. Colours on the surfaces of the product make a table, and the rest stand on a colour of their own. */
    var pairs = function (theme) {
      var own = colours[theme.id] || {}, pageColour = own['bg.page'] || [255, 255, 255, 255], failed = 0;
      var list = (tokens.pairs || []).filter(function (pair) { return (!pair.theme || pair.theme === theme.id) && own[pair.fg] && own[pair.bg]; });
      if (!list.length) return html`<div class="uix-box"><h3>${theme.label}</h3><p class="uix-none">${w('noPairs')}</p></div>`;
      var cell = function (pair) {
        var now = ratio(own[pair.fg], own[pair.bg], pageColour), good = now >= pair.min, back = own[pair.bg][3] < 255 ? over(own[pair.bg], pageColour) : own[pair.bg];
        return html`<span class="t-system-on" data-uix-skip style="background:${css(back)};color:${ink(back)}"><b aria-hidden="true" style="color:${css(own[pair.fg])}">Aa</b> <span dir="ltr">${(Math.floor(now * 100) / 100).toFixed(2)}</span></span>${good ? '' : html`<span class="t-system-word" data-mark data-pass="no">${w('fail')}</span>`}`;
      };
      var once = function (key, rows) { return rows.map(function (pair) { return pair[key]; }).filter(function (name, at, all) { return all.indexOf(name) === at; }); };
      list.forEach(function (pair) { if (ratio(own[pair.fg], own[pair.bg], pageColour) < pair.min) failed += 1; });
      return html`<div class="uix-box"><div class="t-system-top"><h3>${theme.label}</h3><span class="t-system-word" data-pass="${failed ? 'no' : 'yes'}">${failed ? w('someFail', failed, list.length) : w('allPass', list.length)}</span></div>
        ${once('min', list).sort(function (a, b) { return b - a; }).map(function (min) {
          var same = list.filter(function (pair) { return pair.min === min; }), flat = same.filter(function (pair) { return /^bg\./.test(pair.bg); }), rest = same.filter(function (pair) { return flat.indexOf(pair) === -1; }), backs = once('bg', flat);
          return html`<h4>${w('min', min)}</h4>${flat.length ? html`<div class="t-system-wide"><table class="t-system-table t-system-pairs" style="--_n:${backs.length}" data-sides><thead><tr><td></td>${backs.map(function (name) { return html`<th scope="col">${code(name)}</th>`; })}</tr></thead><tbody>${once('fg', flat).map(function (name) {
            var uses = flat.filter(function (pair) { return pair.fg === name && pair.use; }).map(function (pair) { return pair.use; }).filter(function (use, at, all) { return all.indexOf(use) === at; });
            return html`<tr><th scope="row">${code(name)}${uses.length ? quiet(uses.join(', ')) : ''}</th>${backs.map(function (back) {
              var pair = flat.filter(function (one) { return one.fg === name && one.bg === back; })[0];
              return html`<td data-l="${back}">${pair ? cell(pair) : ''}</td>`;
            })}</tr>`;
          })}</tbody></table></div>` : ''}${rest.length ? html`<h5>${w('own')}</h5><ul class="t-system-owns">${rest.map(function (pair) {
            return html`<li>${cell(pair)}${code(pair.fg)}${code(pair.bg)}${pair.use ? quiet(pair.use) : ''}</li>`;
          })}</ul>` : ''}`;
        })}</div>`;
    };
    /* Every colour by its job, with its value in every theme side by side. The groups fill two columns of the same height. */
    var semantic = function () {
      var groups = {}, names = [], columns = [[], []], high = [0, 0];
      themes.forEach(function (theme) { Object.keys(colours[theme.id] || {}).forEach(function (name) { if (names.indexOf(name) === -1) names.push(name); }); });
      if (!names.length) return none();
      names.forEach(function (name) { var id = name.split('.')[0]; (groups[id] = groups[id] || []).push(name); });
      /* A colour that is alone in its group stands with the other single ones, not under a heading of its own. */
      var single = Object.keys(groups).filter(function (id) { return groups[id].length === 1; });
      if (single.length > 1) { groups.other = single.map(function (id) { var name = groups[id][0]; delete groups[id]; return name; }); }
      Object.keys(groups).sort(function (a, b) { return (a === 'other') - (b === 'other') || groups[b].length - groups[a].length; }).forEach(function (id) {
        var at = high[0] <= high[1] ? 0 : 1;
        columns[at].push(id);
        high[at] += groups[id].length + 1;
      });
      return html`<div data-even="${220 + 120 * themes.length}">${columns.filter(function (ids) { return ids.length; }).map(function (ids) {
        return html`<div class="uix-box t-system-wide">${ids.map(function (id) {
          return html`<table class="t-system-table t-system-jobs" data-sides><thead><tr><th scope="col">${say.words['g_' + id] || id}</th>${themes.map(function (theme) { return html`<th scope="col">${theme.label}</th>`; })}</tr></thead><tbody>${groups[id].map(function (name) {
            return html`<tr><th scope="row">${code(name)}</th>${themes.map(function (theme) {
              var value = (colours[theme.id] || {})[name];
              return html`<td>${value ? html`<span class="t-system-value"><i style="background:${css(value)}" aria-hidden="true"></i>${code(hex(value))}</span>` : ''}</td>`;
            })}</tr>`;
          })}</tbody></table>`;
        })}</div>`;
      })}</div>`;
    };
    /* A light brand colour gives the owner a choice. Both answers are drawn on the page colour of the theme. */
    var ways = function () {
      var list = tokens.buttons || [];
      if (!list.length) return '';
      return html`<h3>${w('ways')}</h3><p class="t-system-quiet t-system-ask">${w('waysT')}</p>${list.map(function (row) {
        var theme = themes.filter(function (one) { return one.id === row.theme; })[0];
        return theme ? html`<div class="t-system-ways">${['brand', 'deep'].map(function (way) {
          var one = row[way];
          return html`<div class="uix-box t-system-cell"><span class="t-system-row"><b>${w('way_' + way)}</b>${tokens.button === way ? html` <span class="t-system-tag">${w('chosen')}</span>` : ''}${themes.length > 1 ? quiet(theme.label) : ''}</span>
            <div ${window.UIXPAGE.paper({ lang: say.lang, dir: say.dir, theme: theme.id })}><button type="button" class="t-system-button" style="--_bg:${one.bg};--_text:${one.text};--_edge:${one.edge}">${w('button')}</button></div>
            <span class="t-system-row">${[['wayFill', 'bg'], ['wayText', 'text'], ['wayEdge', 'edge']].map(function (part) { return html`<span>${quiet(w(part[0]))} ${code(one[part[1]])}</span>`; })}</span></div>`;
        })}</div>` : '';
      })}`;
    };
    var alike = function () {
      var list = (tokens.collisions || []).map(function (one) {
        if (typeof one === 'string') return one;
        if (Array.isArray(one)) return one.slice(0, 2).join(' / ');
        return [one.a || one.role, one.b || one.with].filter(Boolean).join(' / ');
      });
      return list.length ? html`<ul class="t-system-rules">${list.map(function (one) { return html`<li>${w('alikeT', one)}</li>`; })}</ul>` : html`<p class="uix-none">${w('noAlike')}</p>`;
    };

    var type = function () {
      var sizes = sorted('--type-size-'), weights = sorted('--type-weight-');
      var sentence = function (id) { return SENTENCES[id] || ((data.strings || {})[id] || {})[Object.keys((data.strings || {})[id] || {})[0]] || SENTENCES.en; };
      var brief = function (id) { return sentence(id).split(':')[0]; }, both = langs.length ? langs.slice(0, 3) : [{ id: ctx.lang, dir: ctx.dir, label: ctx.lang }];
      /* A size for a wall needs one large figure to be judged. A sentence of it would fill the board. */
      var fit = function (id, px) { return px >= 80 ? '128' : px >= 40 ? brief(id).split(' ').slice(0, 2).join(' ') : brief(id); };
      var line = function (one, style, px) { return html`<span lang="${one.id}" dir="${one.dir}" style="font-family:${langRead(one.id, '--type-family')};line-height:${langRead(one.id, '--type-leading')};${style}">${fit(one.id, px)}</span>`; };
      return html`<h3>${w('sizes')}</h3><ul class="uix-box t-system-sizes">${sizes.slice().reverse().map(function (name) {
        return html`<li><p>${code(short(name, '--type-size-'))}${quiet(size(name))}</p><div ${paper('t-system-lines')}>${both.map(function (one) { return line(one, 'font-size:var(' + name + ')', amount(name)); })}</div></li>`;
      })}</ul><h3>${w('weights')}</h3><div data-even="260">${weights.map(function (name) {
        return html`<div class="uix-box t-system-cell"><div ${paper('t-system-weight')}><span style="font-weight:var(${name})">${brief(ctx.lang)}</span></div><span class="t-system-row">${code(short(name, '--type-weight-'))}${quiet(read(name))}</span></div>`;
      })}</div><h3>${w('langs')}</h3><div data-even="260">${langs.map(function (one) {
        var height = langRead(one.id, '--type-leading');
        return html`<div class="uix-box t-system-cell"><span class="t-system-top"><b lang="${one.id}" dir="${one.dir}">${one.label}</b>${quiet(w('leading', height))}</span>
          <div ${window.UIXPAGE.paper({ lang: one.id, dir: one.dir, theme: ctx.theme })}><div style="font-family:${langRead(one.id, '--type-family')};line-height:${height}">${LETTERS[one.id] ? html`<p class="t-system-abc">${LETTERS[one.id]}</p>` : ''}<p>${sentence(one.id)}. ${sentence(one.id)}.</p></div></div>${code(langRead(one.id, '--type-family'))}</div>`;
      })}</div>${(data.fonts || []).length ? html`<h3>${w('fonts')}</h3><ul class="uix-box">${data.fonts.map(function (font) {
        return html`<li class="t-system-row"><b><bdi>${font.family} ${font.weight}</bdi></b>${quiet(font.license ? w('licence', font.license) : w('noLicence'))}<span>${w(font.embedded ? 'inside' : 'withheld')}</span></li>`;
      })}</ul>` : ''}`;
    };
    var bars = function (prefix) {
      var list = sorted(prefix);
      return list.length ? html`<ul class="uix-box t-system-bars">${list.map(function (name) {
        return html`<li>${code(short(name, prefix))}${quiet(size(name))}<i class="t-system-bar" style="inline-size:var(${name})" aria-hidden="true"></i></li>`;
      })}</ul>` : none();
    };
    var boxes = function (prefix, style) {
      var list = sorted(prefix).filter(function (name) { return prefix !== '--border-' || amount(name) > 0; });
      return list.length ? html`<div class="t-system-tiles">${list.map(function (name) {
        return html`<div class="uix-box t-system-cell"><i class="t-system-box" data-what="${style}" style="${style}:var(${name})" aria-hidden="true"></i><span class="t-system-row">${code(short(name, prefix))}${quiet(size(name))}</span></div>`;
      })}</div>` : none();
    };
    var motion = function () {
      var times = sorted('--motion-duration-'), curves = names('--motion-easing-'), steps = sorted('--motion-distance-');
      var line = function (name, prefix, time, curve) {
        return html`<div class="uix-box t-system-cell"><div class="t-system-top"><span class="t-system-row">${code(short(name, prefix))}${quiet(prefix === '--motion-duration-' ? size(name) : read(name))}</span><button type="button" class="uix-go" data-act="t-system-play" aria-label="${w('play')}: ${short(name, prefix)}">${w('play')}</button></div>
          <span class="t-system-track" aria-hidden="true"><i class="t-system-ball" style="transition:inset-inline-start var(${time}) var(${curve}),background-color var(${time}) var(${curve})"></i></span></div>`;
      };
      if (!times.length) return none();
      return html`${ctx.motion === 'reduce' ? html`<p>${w('reduced')}</p>` : ''}<h3>${w('times')}</h3><div data-even="260">${times.map(function (name) {
        return line(name, '--motion-duration-', name, curves[0] || '--none');
      })}</div><h3>${w('curves')}</h3><div data-even="260">${curves.map(function (name) {
        return line(name, '--motion-easing-', times[times.length - 1], name);
      })}</div>${steps.length ? html`<h3>${w('distance')}</h3>${bars('--motion-distance-')}` : ''}`;
    };
    var base = function () {
      var lines = [], mine = window.UIXPAGE.paper({ lang: say.lang, dir: say.dir, theme: ctx.theme }, 't-system-cell');
      for (var at = 1; at <= 12; at += 1) lines.push(html`<p>${w('line', at)}</p>`);
      return html`<div data-even="260">
        <div ${mine}><p>${w('select')}</p><p>${w('focus')}</p><p>${w('sample')}: <a href="#">${w('link')}</a>.</p></div>
        <div ${mine}><p id="t-system-scroll">${w('scroll')}</p><div class="t-system-scroller" tabindex="0" role="region" aria-labelledby="t-system-scroll">${lines}</div></div>
        <div ${mine}><label class="t-system-field">${w('field')}<input type="text" placeholder="${w('hint')}"></label><label class="t-system-field">${w('area')}<textarea rows="2" placeholder="${w('hint')}"></textarea></label></div>
        <div ${mine}><span class="t-system-row"><button type="button" class="t-system-button">${w('button')}</button><button type="button" class="t-system-button" disabled>${w('disabled')}</button></span></div></div>
        <h3>${w('cursors')}</h3><div data-even="260">${[['text', 'cText'], ['pointer', 'cPointer'], ['grab', 'cGrab'], ['not-allowed', 'cNo']].map(function (one) {
          return html`<div class="t-system-cursor" style="cursor:${one[0]}">${w(one[1])}</div>`;
        })}</div>`;
    };
    var touch = function () {
      var own = numbers['size.touch.min'] || parseFloat(read('--size-touch-min')) || FLOOR;
      return html`<div class="uix-box t-system-touch">${[[own, 'token'], [FLOOR, 'floor']].map(function (one) {
        return html`<div class="t-system-row"><span class="t-system-finger" style="inline-size:${one[0]}px;block-size:${one[0]}px" aria-hidden="true">${one[0]}</span><span>${w(one[1])} ${quiet(one[0] + ' × ' + one[0] + ' px')}</span></div>`;
      })}</div>`;
    };
    /* What a component promises besides its look: names, keys, direction, native part, and who uses it. */
    var about = function (one) {
      var a = one.a11y || {}, turn = one.dir || {}, usage = (data.usage || {})[one.name] || [], titles = {};
      ((host.nav || {}).boards || []).forEach(function (row) { titles[row.id] = row; });
      var list = function (value) { return [].concat(value || []).map(pick).join(w('comma')); };
      var rows = [['role', pick(a.role)], ['called', pick(a.name)], ['keys', (a.keys || []).length ? html`<ul>${a.keys.map(function (row) { return html`<li>${code(row.key)} <bdi>${pick(row.does)}</bdi></li>`; })}</ul>` : ''],
        ['focusOf', pick(a.focus)], ['announces', pick(a.announces)], ['touch', pick(a.touch)], ['still', pick(a.reduced)], ['mirrors', list(turn.mirrors)], ['fixed', list(turn.fixed)],
        ['native', (one.native || []).length ? html`<ul>${one.native.map(function (row) {
          return html`<li>${code(row.platform + (row.name ? ': ' + row.name : ''))} ${!row.name ? quiet(w('noNative')) : row.checked && row.checked.date ? quiet(row.checked.date) : html`<span class="t-system-tag">${w('unchecked')}</span>`}</li>`;
        })}</ul>` : '']].filter(function (row) { return row[1]; });
      return html`${rows.length ? html`<dl class="t-system-facts" aria-label="${w('access')}">${rows.map(function (row) {
        return html`<div><dt>${w(row[0])}</dt><dd dir="${typeof row[1] === 'string' && !(/[\u0590-\u08ff]/.test(row[1])) ? 'auto' : say.dir || 'auto'}">${row[1]}</dd></div>`;
      })}</dl>` : ''}${data.usage ? html`<p class="t-system-quiet">${usage.length ? w('used', '') : w('unused')}${usage.map(function (id, at) {
        var row = titles[id];
        return html`${at ? w('comma') : ''}${row && row.file ? html`<a href="${row.file}" target="_top">${ctx.name(row, say.lang)}</a>` : code(id)}`;
      })}</p>` : ''}`;
    };
    /* The hash of an unchanged starter is only known to the build. Without its answer nothing is claimed. */
    var fresh = function (one) { return one.starter && one.starter.sha && one.starter.unchanged ? html` <span class="t-system-tag">${w('starter')}</span>` : ''; };
    /* One page holds the same part many times. A landmark whose name was already used gets a number, so a screen reader can
       tell them apart. */
    var heard = {};
    var apart = function (drawn) {
      return UIX.raw(String(drawn).replace(/<[a-z][^>]*>/g, function (tag) {
        if (!/^<(?:nav|header|footer|aside|section|form|search)\b|\srole="(?:navigation|region|banner|search|complementary|contentinfo|form)"/.test(tag)) return tag;
        return tag.replace(/(\saria-label=")([^"]*)"/, function (all, start, name) {
          heard[name] = (heard[name] || 0) + 1;
          return start + name + (heard[name] > 1 ? ' · ' + heard[name] : '') + '"';
        });
      }));
    };
    var item = Array.isArray(ctx.data.items) ? ctx.data.items[0] : null, made = 0, sampleWord = (WORDS[ctx.lang] || WORDS.en).sample;
    var sampleOf = function (one, variant, state) {
      var opens = (one.states || []).indexOf('open') !== -1, drawn;
      var given = Object.assign({ align: 'start' }, item, { label: sampleWord, title: sampleWord }, UIX.props(one.sample), { id: 't-system-' + one.name + '-' + (made += 1), variant: variant || undefined, state: state || 'default', disabled: state === 'disabled' });
      try { drawn = apart(ctx.c(one.name, given)); } catch (error) { console.error(error); drawn = quiet(w('cannot')); }
      return html`<div class="uix-box t-system-cell">${caption(one, [variant, state].filter(Boolean))}<div ${paper('t-system-sample')} data-tall="${opens && !(one.sample || {}).inline ? 'yes' : 'no'}">${drawn}</div></div>`;
    };
    /* The word for a person, and the id that the code uses beside it. */
    var wordOf = function (one, id) { return pick((one.words || {})[id]) || id; };
    var caption = function (one, ids) {
      return html`<p class="t-system-quiet t-system-row">${ids.length ? ids.map(function (id) { var word = wordOf(one, id); return html`<span>${word}${word.toLowerCase() === id ? '' : html` ${code(id)}`}</span>`; }) : w('plain')}</p>`;
    };
    var nameOf = function (one) { return pick(one.titles) || one.name; };
    var words = function (one, ids) { return ids.map(function (id) { return wordOf(one, id); }).join(w('comma')); };
    var headOf = function (one) { var name = nameOf(one); return html`<bdi>${name}</bdi>${name === one.name ? '' : html` ${code(one.name)}`}${fresh(one)}`; };
    var part = function (one) {
        var variants = one.variants && one.variants.length ? one.variants : [''], states = one.states || [], opens = states.indexOf('open') !== -1;
        /* Hover and focus are live. Every other state is drawn. A closed dialog shows nothing, so what can open is drawn open. */
        var still = states.filter(function (state) { return ['default', 'hover', 'focus', 'active', 'pressed', 'open'].indexOf(state) === -1; });
        var sample = function (variant, state) { return sampleOf(one, variant, state); };
        return html`<div class="t-system-field t-system-one">${one.variants && one.variants.length ? quiet(w('variants', words(one, one.variants))) : ''}${states.length ? quiet(w('states', words(one, states))) : ''}
          <div data-even="400">${variants.map(function (variant) { return sample(variant, opens ? 'open' : ''); })}${still.map(function (state) { return sample(variants[0], state); })}</div>${about(one)}</div>`;
    };
    var parts = function () {
      var list = data.components || [];
      if (!list.length) return html`<p class="uix-none">${w('noComponents')}</p>`;
      return list.map(function (one) { return html`<h3>${headOf(one)}</h3>${part(one)}`; });
    };

    /* Every icon in both directions, with the answer that its symbol gives. */
    var icons = function () {
      var list = data.icons || [], sizes = sorted('--size-icon-');
      if (!list.length) return html`<p class="uix-none">${w('noIcons')}</p>`;
      var turns = function (one) { return one.mirrors === true ? 'yes' : one.mirrors === false ? 'no' : 'open'; };
      var one = list[0];
      return html`${sizes.length ? html`<h3>${w('sizes')}</h3><div class="t-system-row">${sizes.map(function (name) {
        return html`<span class="t-system-row"><span class="t-system-icon" style="--_icon:var(${name})">${ctx.icon(one.id)}</span>${code(short(name, '--size-icon-'))}${quiet(size(name))}</span>`;
      })}</div>` : ''}<h3>${w('iconList', list.length)}</h3><p class="t-system-quiet">${w('iconT')}</p>
        <ul class="t-system-icons">${list.map(function (one) {
          return html`<li class="uix-box t-system-cell" data-turns="${turns(one)}"><span class="t-system-row" dir="ltr"><span class="t-system-icon">${ctx.icon(one.id)}</span>${one.mirrors === true
            ? html`<span class="t-system-icon t-system-turned">${ctx.icon(one.id)}</span>` : ''}</span><b class="t-system-code" dir="ltr">${one.id}</b><span class="t-system-quiet">${w('turns_' + turns(one))}</span></li>`;
        })}</ul>`;
    };

    var draw = {
      'DS-00': style,
      'DS-01': ramps,
      'DS-02': function () {
        return html`${ways()}<h3>${w('ground')}</h3>${semantic()}<h3>${w('contrast')}</h3><div data-even="400">${themes.map(pairs)}</div><h3>${w('alike')}</h3>${alike()}`;
      },
      'DS-03': type,
      'DS-04': function () { return bars('--space-'); },
      'DS-05': function () { return html`<h3>${w('radius')}</h3>${boxes('--radius-', 'border-radius')}<h3>${w('border')}</h3>${boxes('--border-', 'border-width')}`; },
      'DS-06': function () { return boxes('--shadow-', 'box-shadow'); },
      'DS-07': motion, 'DS-08': base, 'DS-09': touch, 'DS-10': parts, 'DS-11': icons
    };
    var boards = (host.nav || {}).boards || [], shared = boards.some(function (row) { return !row.current && /\/\d+-components$/.test(row.id); });
    /* The components have a board of their own. Without one, or when this board asks for them, they are drawn here. */
    var gallery = /\/\d+-components$/.test((host.board || {}).id || '');
    var order = ((data.sections || []).length ? data.sections : gallery ? ['DS-10'] : Object.keys(draw).filter(function (id) { return id !== 'DS-10' || !shared; })).filter(function (id) { return draw[id]; });
    /* The first look stands above everything, on every design system board. */
    if (!gallery && (data.look || order.indexOf('DS-01') !== -1) && order[0] !== 'DS-00') order = ['DS-00'].concat(order.filter(function (id) { return id !== 'DS-00'; }));
    /* Two short sections share a line, so the touch size stands beside the shadows. */
    if (order.indexOf('DS-06') !== -1 && order.indexOf('DS-09') !== -1) { order.splice(order.indexOf('DS-09'), 1); order.splice(order.indexOf('DS-06') + 1, 0, 'DS-09'); }
    var brief = ['DS-04', 'DS-05', 'DS-06', 'DS-09'];
    var rules = function (n) { return html`<ul class="t-system-rules" aria-label="${w('rules')}">${w('r' + n).map(function (rule) { return html`<li>${rule}</li>`; })}</ul>`; };
    var sizeOf = { 'DS-10': (data.components || []).length, 'DS-11': (data.icons || []).length };
    var list = data.components || [];
    /* A board that holds only the components has one filter for each of them. */
    var blocks = order.length === 1 && order[0] === 'DS-10' && list.length ? list.map(function (one, at) {
      return { id: 'ds-10-' + one.name, title: headOf(one), chip: nameOf(one), body: html`${part(one)}${at === list.length - 1 ? rules(10) : ''}` };
    }) : order.map(function (id) {
      var n = Number(id.slice(3));
      return { id: id.toLowerCase(), code: id, short: brief.indexOf(id) !== -1, title: n === 0 && !data.look ? w('glance') : n === 0 && pick(data.look.name) ? html`${w('s0')}: <bdi>${pick(data.look.name)}</bdi>` : w('s' + n), chip: n === 0 ? w(data.look ? 's0' : 'glance') : undefined, lead: n === 0 && !data.look ? w('glanceT') : w('p' + n), n: sizeOf[id], body: html`${draw[id]()}${n === 0 && !data.look ? '' : rules(n)}` };
    });
    return window.UIXPAGE.page({ kind: 'system', say: say, lead: order.length === 1 && order[0] === 'DS-10' ? w('p10') : w('lead'), blocks: blocks });
  });
})();
