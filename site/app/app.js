/* The site: a documentation of the library that wears the style you choose. No framework and no server. */
(() => {
  const D = window.UIXMAP, app = document.getElementById('app'), root = document.documentElement;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let serial = 0;
  const ico = (n, more = '') => `<i class="ico" ${more}><svg viewBox="0 0 24 24" aria-hidden="true">${D.icons[n] || ''}</svg></i>`;
  LIB.ico = ico;
  const draw = (html, lang) => { const id = 'u' + (++serial); return html
    .replace(/\{\{([^|{}]*)\|([^{}]*)\}\}/g, (_, en, ar) => lang === 'ar' ? ar : en).replace(/\$id/g, id)
    .replace(/(<i class="ico[^>]*data-i="([\w-]+)"[^>]*>)<\/i>/g, (_, tag, n) => `${tag}<svg viewBox="0 0 24 24" aria-hidden="true">${D.icons[n] || ''}</svg></i>`)
    .replace(/(<i class="art[^>]*data-art="([\w-]+)"[^>]*>)<\/i>/g, (_, tag, n) => `${tag}<svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${D.art[n] || ''}</svg></i>`); };
  const loaded = new Set();
  const font = s => { if (s?.fonts && !loaded.has(s.id)) { loaded.add(s.id); document.head.insertAdjacentHTML('beforeend', `<link rel="stylesheet" href="${D.fonts ? D.fonts + s.id + '.css' : `https://fonts.googleapis.com/css2?family=${s.fonts}&display=swap`}">`); } };

  addEventListener('submit', e => e.preventDefault());   // the forms here are samples

  /* ---- one group alone, for pictures */
  const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  if ('bare' in q) {
    const lang = q.lang || 'en'; root.lang = lang; root.dir = lang === 'ar' ? 'rtl' : 'ltr'; font(D.styles.find(s => s.id === q.style));
    root.dataset.style = q.style; root.dataset.mode = q.mode || 'light'; app.innerHTML = `<main class="g-bare" data-style="${esc(q.style)}" data-mode="${esc(q.mode || 'light')}">` + D.groups.filter(g => !q.group || q.group.split(',').includes(g.id)).map(g => `<h2 class="h3" style="margin-block:32px 20px">${g[lang]}</h2><div class="g-grid">${g.items.map(i => `<section class="g-cell" data-size="${i.size}"><h3 class="g-name">${i[lang]}</h3><div data-item="${i.id}">${draw(i.html, lang)}</div></section>`).join('')}</div>`).join('') + '</main>';
    LIB.start(app); return;
  }

  /* ---- what the visitor chose */
  const keep = { get: (k, or) => { try { return JSON.parse(localStorage.getItem('uixmap.' + k)) ?? or; } catch { return or; } }, set: (k, v) => { try { localStorage.setItem('uixmap.' + k, JSON.stringify(v)); } catch { /* private window */ } } };
  const S = { lang: keep.get('lang', /^ar|^ku|^ckb/.test(navigator.language) ? 'ar' : 'en'), mode: keep.get('mode', matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light'), style: keep.get('style', D.styles[0]?.id), mix: keep.get('mix', {}) };
  if (!D.styles.some(s => s.id === S.style)) S.style = D.styles[0]?.id || 'base';
  const w = (en, ar) => S.lang === 'ar' ? ar : en, name = o => o?.[S.lang] ?? '';
  const many = (n, few, one) => `${n} ${n % 100 > 2 && n % 100 < 11 ? few : one}`;   // Arabic counts 3 to 10 with the plural, and 11 and more with the singular
  const groups = D.groups.filter(g => g.kind !== 'model'), models = D.groups.filter(g => g.kind === 'model').flatMap(g => g.items);
  const items = groups.flatMap(g => g.items.map(i => ({ ...i, group: g }))), byId = Object.fromEntries([...items, ...models].map(i => [i.id, i]));
  const RANGES = [['Type and enter', 'الكتابة والإدخال', 'buttons text-fields numbers dates sliders upload'], ['Choose and find', 'الاختيار والبحث', 'select menus choices search forms'], ['Move around', 'التنقل', 'navigation tabs steps'], ['Show', 'العرض', 'cards lists tables text badges charts'], ['Tell', 'الإخبار', 'messages loaders dialogs empty'], ['Pictures and pages', 'الصور والصفحات', 'images gallery media sections layout'], ['People and shop', 'الناس والتسوق', 'people shop']];
  const look = (s, inner, size) => `<article class="g-look" data-style="${s.id}" data-mode="${S.mode}"><header><a class="strong" href="#/style/${s.id}">${esc(name(s))}</a>${inner.pick || ''}</header><div>${inner.html}</div></article>`;
  const sample = () => `<div class="g-sample"><div class="h3">${w('Mint seeds', 'بذور النعناع')}</div><div class="ctl">${ico('search')}<input aria-label="${w('Search', 'بحث')}" placeholder="${w('Search', 'بحث')}"></div><div class="row"><button class="btn btn--main">${w('Order now', 'اطلب الآن')}</button><button class="btn btn--line">${w('Details', 'التفاصيل')}</button></div><div class="row"><input class="check" type="checkbox" checked aria-label="${w('Yes', 'نعم')}"><input class="radio" type="radio" checked aria-label="${w('One', 'واحد')}"><input class="switch" type="checkbox" checked aria-label="${w('On', 'مفعل')}"><span class="badge badge--ok">${w('Ready', 'جاهز')}</span></div></div>`;
  const cell = i => `<section class="g-cell" data-size="${i.size}"><h3 class="g-name"><a href="#/part/${i.id}">${esc(name(i))}${ico('chevron-right', 'data-turn')}</a></h3><div data-item="${i.id}">${draw(i.html, S.lang)}</div></section>`;
  const head = (title, text) => `<header class="g-head"><h1 class="h2">${esc(title)}</h1>${text ? `<p class="muted">${esc(text)}</p>` : ''}</header>`;
  const copy = (text, label) => `<button class="btn btn--soft btn--sm" data-act="copy" data-text="${esc(text)}">${ico('copy')}<span data-label>${label}</span></button>`;
  const rule = id => D.rules[id] ? `<li class="card"><p>${esc(D.rules[id][S.lang])}</p><p class="small muted">${esc(D.rules[id][S.lang === 'ar' ? 'why_ar' : 'why'] || '')}</p><p class="tiny muted num">${id}</p></li>` : '';
  const mixText = () => Object.entries(S.mix).map(([id, s]) => `${id}=${s}`).join(', ');

  const pages = {
    home: () => HOME({ D, S, w, esc, name, ico, draw, many, count: items.length }),
    library: () => `<div class="g-hero"><h1 class="h1">${w('Design that does not look like everyone else', 'تصميم لا يشبه غيره')}</h1><p class="h4 muted" style="font-weight:var(--w-body)">${w(`${items.length} components, each in ${D.styles.length} styles. Choose a style and the whole site puts it on. Take what you like as a start, then make it yours.`, `${many(items.length, 'عناصر', 'عنصرا')}، كل واحد منها بـ${many(D.styles.length, 'أشكال', 'شكلا')}. اختر شكلا فيلبسه الموقع كله. خذ ما يعجبك بداية، ثم اجعله لك.`)}</p><div class="row"><a class="btn btn--main btn--lg" href="#/group/buttons">${w('See the components', 'شاهد العناصر')}</a><a class="btn btn--line btn--lg" href="#/models">${w('Finished screens', 'شاشات جاهزة')}</a></div></div>
      <section class="g-part"><h2 class="h3">${w('The styles', 'الأشكال')}</h2><div class="g-looks">${D.styles.map(s => look(s, { html: sample(), pick: `<button class="btn btn--soft btn--sm end" data-wear="${s.id}">${w('Put it on', 'ألبسه للموقع')}</button>` })).join('')}</div></section>
      <section class="g-part"><h2 class="h3">${w('Groups', 'المجموعات')}</h2><div class="g-groups">${groups.map(g => `<a class="card is-link" href="#/group/${g.id}"><span class="strong">${esc(name(g))}</span><span class="small muted">${w(`${g.items.length} components`, many(g.items.length, 'عناصر', 'عنصرا'))}</span></a>`).join('')}</div></section>`,
    group: id => { const g = groups.find(g => g.id === id); return g && head(name(g), w(`${g.items.length} components. Open one to see it in all styles.`, `${many(g.items.length, 'عناصر', 'عنصرا')}. افتح أي عنصر لتراه بكل الأشكال.`)) + `<div class="g-grid">${g.items.map(cell).join('')}</div>`; },
    part: id => { const i = byId[id]; if (!i || !i.group) return; const ask = w(`Use UIX-Map: take "${i.id}" from the style "${S.style}" as a start for my project.`, `استخدم UIX-Map: خذ "${i.id}" من الشكل "${S.style}" بداية لمشروعي.`);
      return `<nav class="row tight small" aria-label="${w('You are here', 'أنت هنا')}"><a class="link" href="#/group/${i.group.id}">${esc(name(i.group))}</a>${ico('chevron-right', 'data-turn')}<span>${esc(name(i))}</span></nav>` + head(name(i), i.use?.[S.lang])
        + `<div class="row">${copy(ask, w('Copy for the plugin', 'انسخ للإضافة'))}${copy(draw(i.html, S.lang), w('Copy the HTML', 'انسخ HTML'))}</div>
        <section class="g-part"><h2 class="h3">${w(`In ${D.styles.length} styles`, `بـ${many(D.styles.length, 'أشكال', 'شكلا')}`)}</h2><div class="g-looks" data-size="${i.size}">${D.styles.map(s => look(s, { html: `<div data-item="${i.id}">${draw(i.html, S.lang)}</div>`, pick: `<button class="btn btn--sm btn--soft end" data-pick="${i.id}:${s.id}" aria-pressed="${S.mix[i.id] === s.id}">${ico('check')}${w('I like this', 'هذا يعجبني')}</button>` })).join('')}</div></section>
        ${i.rules?.length ? `<section class="g-part"><h2 class="h3">${w('The rules behind it', 'القواعد التي بني عليها')}</h2><ul class="cols-2">${i.rules.map(rule).join('')}</ul></section>` : ''}
        <section class="g-part"><h2 class="h3">HTML</h2><pre class="g-code" tabindex="0">${esc(i.html.replace(/\{\{([^|{}]*)\|([^{}]*)\}\}/g, (_, en, ar) => S.lang === 'ar' ? ar : en))}</pre></section>`; },
    models: () => head(w('Finished screens', 'شاشات جاهزة'), w('How the components come together. Each one follows the rules of use and of look.', 'كيف تجتمع العناصر معا. كل شاشة تتبع قواعد الاستخدام وقواعد الشكل.')) + `<div class="g-shots">${models.map(m => `<article class="card g-shot"><div class="g-thumb" inert aria-hidden="true"><div data-item="${m.id}">${draw(m.html, S.lang)}</div></div><h2 class="h4"><a href="#/model/${m.id}">${esc(name(m))}</a></h2><p class="small muted">${esc(m.use?.[S.lang] || '')}</p></article>`).join('')}</div>`,
    model: id => { const m = byId[id]; if (!m) return; const used = (m.uses || '').split(' ').filter(u => byId[u]);
      return `<nav class="small"><a class="link" href="#/models">${w('Finished screens', 'شاشات جاهزة')}</a></nav>` + head(name(m), m.use?.[S.lang]) + `<div class="g-model"><div data-item="${m.id}">${draw(m.html, S.lang)}</div></div>`
        + (used.length ? `<section class="g-part"><h2 class="h3">${w('Made of', 'مكونة من')}</h2><div class="row">${used.map(u => `<a class="chip" href="#/part/${u}">${esc(name(byId[u]))}</a>`).join('')}</div></section>` : '')
        + (m.rules?.length ? `<section class="g-part"><h2 class="h3">${w('The rules behind it', 'القواعد التي بنيت عليها')}</h2><ul class="cols-2">${m.rules.map(rule).join('')}</ul></section>` : ''); },
    style: id => { const s = D.styles.find(s => s.id === id); return s && `<div class="g-look" data-style="${s.id}" data-mode="${S.mode}"><header><h1 class="h2">${esc(name(s))}</h1><a class="btn btn--main end" href="#/group/buttons">${w('All components in it', 'كل العناصر به')}</a></header><div><p class="h4" style="font-weight:var(--w-body);max-inline-size:60ch">${esc(name(s.idea))}</p><p class="muted" style="margin-block:8px 28px">${w('Fits: ', 'يناسب: ')}${esc(name(s.fits))}</p><div class="g-grid">${['button-kinds', ...groups.slice(1).map(g => g.items[0]?.id)].map(i => byId[i]).filter(Boolean).map(cell).join('')}</div></div></div>`; },
    plugin: () => head(w('With Claude Code', 'مع Claude Code'), w('The library is a start, never a finished answer. The plugin asks about your product, reads it, and draws at least three looks of its own. It may take a part from here and then changes it to fit you.', 'المكتبة بداية وليست جوابا نهائيا. تسأل الإضافة عن منتجك وتقرؤه، وترسم ثلاثة أشكال خاصة به على الأقل. وقد تأخذ جزءا من هنا ثم تغيره ليناسبك.'))
      + `<ol class="col" style="max-inline-size:70ch"><li class="card"><p class="strong">${w('Choose here', 'اختر من هنا')}</p><p class="muted">${w('Press "I like this" on the parts you like. They may come from different styles.', 'اضغط "هذا يعجبني" على الأجزاء التي تحبها. ويمكن أن تكون من أشكال مختلفة.')}</p></li><li class="card"><p class="strong">${w('Copy your choice', 'انسخ اختيارك')}</p><p class="muted">${w('One sentence holds all of it. Paste it in Claude Code.', 'جملة واحدة تجمعه كله. الصقها في Claude Code.')}</p></li><li class="card"><p class="strong">${w('It becomes yours', 'يصير لك')}</p><p class="muted">${w('Colours, type and shape change to your product before anything is built.', 'تتغير الألوان والخط والهيئة لتناسب منتجك قبل بناء أي شيء.')}</p></li></ol><p class="small muted" style="margin-block-start:24px">${w('Icons: Lucide, ISC license. Fonts: Google Fonts, SIL Open Font License.', 'الأيقونات: Lucide برخصة ISC. الخطوط: Google Fonts برخصة SIL Open Font License.')}</p>`
  };

  /* ---- the frame around the pages */
  const side = at => `<nav class="g-side" id="g-side" aria-label="${w('Components', 'العناصر')}">${[['#/library', 'layout-grid', w('The library', 'المكتبة')], ['#/models', 'monitor', w('Finished screens', 'شاشات جاهزة')], ['#/plugin', 'terminal', w('With Claude Code', 'مع Claude Code')]].map(([h, i, t]) => `<a class="item" href="${h}" ${at === h ? 'aria-current="page"' : ''}>${ico(i)}${t}</a>`).join('')}<a class="item" href="${D.links.github}" target="_blank" rel="noopener">${ico('external-link')}<bdi>GitHub</bdi></a>${RANGES.map(([en, ar, ids]) => { const list = ids.split(' ').map(id => groups.find(g => g.id === id)).filter(Boolean); return list.length ? `<h2>${w(en, ar)}</h2>${list.map(g => `<a class="item" href="#/group/${g.id}" ${at === '#/group/' + g.id ? 'aria-current="page"' : ''}>${esc(name(g))}<span class="num">${g.items.length}</span></a>`).join('')}` : ''; }).join('')}</nav>`;
  const mark = '<span class="g-mark" aria-hidden="true"></span>';
  const top = () => `<header class="g-top g-bar"><div class="g-start"><button class="btn btn--icon btn--ghost btn--sm g-menu" aria-label="${w('Menu', 'القائمة')}" aria-expanded="false" data-menu>${ico('menu')}</button><a class="g-logo" href="#/">${mark}<span dir="ltr">UIX-Map</span></a></div>
    <div class="g-pick"><label class="ctl g-style">${ico('palette')}<span class="g-style__t">${w('Style', 'الشكل')}</span><select aria-label="${w('Style of the site', 'شكل الموقع')}" data-style-select>${D.styles.map(s => `<option value="${s.id}" ${s.id === S.style ? 'selected' : ''}>${esc(name(s))}</option>`).join('')}</select></label>
    <button class="ctl g-find" data-open-find>${ico('search')}<span class="grow clip g-long">${w('Search a component, a style, a rule', 'ابحث عن عنصر أو شكل أو قاعدة')}</span><span class="g-short">${w('Search', 'بحث')}</span><kbd class="badge num">/</kbd></button></div>
    <div class="g-tools">${tools()}</div></header>`;
  const tools = () => `<button class="btn btn--icon btn--line btn--sm" data-mode-switch aria-label="${S.mode === 'dark' ? w('Light theme', 'المظهر الفاتح') : w('Dark theme', 'المظهر الداكن')}">${ico(S.mode === 'dark' ? 'sun' : 'moon')}</button><button class="btn btn--line btn--sm" data-lang-switch lang="${S.lang === 'ar' ? 'en' : 'ar'}">${S.lang === 'ar' ? 'English' : 'العربية'}</button>`;
  const beside = ([id, en, ar]) => `<a href="${D.fonts ? '' : D.links.site}${S.lang === 'ar' ? '/ar' : ''}/${id}/">${w(en, ar)}</a>`;
  const homeTop = () => `<header class="g-top"><a class="g-logo" href="#/">${mark}<span dir="ltr">UIX-Map</span></a>${tools()}<details class="hm-box"><summary class="btn btn--icon btn--line btn--sm" aria-label="${w('Menu', 'القائمة')}">${ico('menu')}</summary><nav class="hm-nav" aria-label="${w('Main', 'الرئيسية')}"><button data-go="hm-how">${w('How it works', 'كيف يعمل')}</button>${[['rules', 'Rules', 'القواعد'], ['reference', 'A whole project', 'مشروع كامل']].map(beside).join('')}<a href="#/library">${w('Library', 'المكتبة')}</a>${beside(['changes', 'What is new', 'ما الجديد'])}<button data-go="hm-use">${w('Install', 'التثبيت')}</button><a href="${D.links.github}" target="_blank" rel="noopener"><bdi>GitHub</bdi></a></nav></details></header>`;
  const finder = () => `<div class="g-over" hidden><div class="dlg" role="dialog" aria-modal="true" aria-label="${w('Search', 'بحث')}"><div class="ctl">${ico('search')}<input type="search" role="combobox" aria-expanded="true" aria-controls="g-hits" aria-label="${w('Search', 'بحث')}" placeholder="${w('checkbox, calendar, toast...', 'مربع اختيار، تقويم، تنبيه...')}"></div><div class="g-hits" id="g-hits" role="listbox" aria-label="${w('Results', 'النتائج')}" style="margin-block-start:12px"></div></div></div>`;
  const plain = s => s.toLowerCase().replace(/[\u064b-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
  const index = [...items.map(i => [`#/part/${i.id}`, i, w('Component', 'عنصر'), `${i.id} ${i.group.en} ${i.group.ar} ${i.use?.en || ''} ${i.use?.ar || ''}`]), ...models.map(m => [`#/model/${m.id}`, m, 'screen', m.id]), ...groups.map(g => [`#/group/${g.id}`, g, 'group', g.id]), ...D.styles.map(s => [`#/style/${s.id}`, s, 'style', `${s.idea.en} ${s.idea.ar}`])].map(([href, o, kind, more]) => ({ href, o, kind, main: plain(`${o.en} ${o.ar}`), more: plain(more), tight: plain(`${o.en} ${o.ar}`).replace(/\s+/g, '') }));
  const kinds = { screen: ['Screen', 'شاشة'], group: ['Group', 'مجموعة'], style: ['Style', 'شكل'] };
  const search = text => { const words = plain(text).split(/\s+/).filter(Boolean), joined = words.join(''); return index.map(x => ({ x, n: words.length && (words.every(t => x.main.includes(t) || x.more.includes(t)) || joined.length > 3 && x.tight.includes(joined)) ? words.reduce((n, t) => n + (x.main.startsWith(t) ? 4 : x.main.includes(t) ? 3 : 1), 0) + (x.kind.length < 6 ? 1 : 0) : 0 })).filter(r => r.n).sort((a, b) => b.n - a.n).slice(0, 14).map(r => r.x); };
  const point = id => { const i = app.querySelector('.g-over input'); if (id) i.setAttribute('aria-activedescendant', id); else i.removeAttribute('aria-activedescendant'); };
  const hits = text => { const list = app.querySelector('#g-hits'), found = search(text), rules = text.length > 2 ? Object.entries(D.rules).filter(([id, r]) => plain(id + ' ' + r.en + ' ' + r.ar).includes(plain(text))).slice(0, 3) : [];
    list.innerHTML = found.map((x, n) => `<a class="item" role="option" id="g-hit-${n}" aria-selected="${!n}" tabindex="-1" href="${x.href}"><span>${esc(name(x.o))}</span><span class="small muted end">${esc(x.o.group ? name(x.o.group) : w(...(kinds[x.kind] || ['', ''])))}</span></a>`).join('') + rules.map(([id, r]) => `<div class="item small"><span class="badge num">${id}</span><span>${esc(r[S.lang])}</span></div>`).join('') || `<p class="muted" style="padding:16px">${text ? w('Nothing found. Try a shorter word.', 'لا نتيجة. جرب كلمة أقصر.') : w('Write what you need.', 'اكتب ما تحتاجه.')}</p>`; point(found.length ? 'g-hit-0' : ''); };
  let opener;
  const find = open => { const o = app.querySelector('.g-over'); if (open && o.hidden) opener = document.activeElement; o.hidden = !open; if (open) { const i = o.querySelector('input'); i.value = ''; hits(''); i.focus(); } else (opener?.isConnected && opener !== document.body ? opener : app.querySelector('[data-open-find]') || app.querySelector('.g-main')).focus({ preventScroll: true }); };
  const mixBar = () => { const n = Object.keys(S.mix).length; return n ? `<aside class="card g-mix" aria-label="${w('Your choice', 'اختيارك')}"><span class="strong">${w(`You chose ${n}`, `اخترت ${n}`)}</span><span class="small muted grow clip">${Object.entries(S.mix).map(([i, s]) => `${esc(name(byId[i]))}: ${esc(name(D.styles.find(x => x.id === s)))}`).join('، ')}</span>${copy(w('Use UIX-Map: these parts of the library are a start for my look, change them to fit my product: ', 'استخدم UIX-Map: هذه الأجزاء من المكتبة بداية لشكل مشروعي، وغيّرها لتناسب منتجي: ') + mixText(), w('Copy my choice', 'انسخ اختياري'))}<button class="btn btn--ghost btn--sm" data-clear>${w('Clear', 'مسح')}</button></aside>` : ''; };

  // After a redraw the keyboard stands where it stood: on the same control, found again by its data attribute.
  const KEEP = ['data-wear', 'data-pick', 'data-style-select', 'data-mode-switch', 'data-lang-switch'];
  const decode = s => { try { return decodeURIComponent(s); } catch { return s; } };
  // Each entry of the history remembers how far it was read, so that "back" returns to that place.
  let shown, resting; history.scrollRestoration = 'manual';
  addEventListener('scroll', () => { clearTimeout(resting); resting = setTimeout(() => { if (shown === location.hash) try { history.replaceState({ y: scrollY }, ''); } catch { /* too many in a short time */ } }, 150); }, { passive: true });
  function show(stay) {
    const first = shown === undefined; clearTimeout(resting); shown = location.hash;
    const was = document.activeElement, attr = stay && KEEP.find(a => was?.hasAttribute?.(a)), back = attr && `[${attr}="${CSS.escape(was.getAttribute(attr))}"]`;
    const [, page = '', id = ''] = (location.hash || '#/').split('/'), make = pages[page || 'home'];
    root.lang = S.lang; root.dir = S.lang === 'ar' ? 'rtl' : 'ltr';
    if (page === 'style' && D.styles.some(s => s.id === id)) { S.style = id; keep.set('style', id); }   // to enter a style is to put it on
    const all = page === 'library' || page === 'part' || page === 'style'; if (!make || make === pages.home) font(HOME_FONT); font(D.styles.find(s => s.id === S.style)); if (all) D.styles.forEach(font);
    const body = make && make(decode(id)), at = scrollY, open = page === 'part' ? '#/group/' + byId[id]?.group?.id : page === 'model' ? '#/models' : location.hash || '#/', home = make === pages.home;
    for (const e of [root, app]) { e.dataset.style = home ? 'home' : S.style; e.dataset.mode = S.mode; }   // the page itself too: its scroll bar belongs to the style
    app.innerHTML = home ? homeTop() + `<main class="g-main" tabindex="-1">${body}</main>` + finder() : top() + `<div class="g-wrap">${side(open)}<main class="g-main" tabindex="-1">${body || head(w('This page is not here', 'هذه الصفحة غير موجودة'), w('Choose from the menu or search.', 'اختر من القائمة أو ابحث.'))}${mixBar()}</main></div>` + finder();
    document.title = home ? w('UIX-Map: UI and UX design boards for Claude Code', 'UIX-Map: لوحات تصميم الواجهات لبرنامج Claude Code') : (app.querySelector('h1')?.textContent || '') + ' | UIX-Map'; LIB.start(app); PAPER.start(app); scrollTo({ top: stay ? at : history.state?.y || 0, behavior: 'instant' }); if (!first) (back && app.querySelector(back) || app.querySelector('.g-main')).focus({ preventScroll: true });
    const looks = app.querySelector('.hm-looks'); if (looks) { const eye = new IntersectionObserver(seen => { if (seen.some(x => x.isIntersecting)) { D.styles.forEach(font); eye.disconnect(); } }, { rootMargin: '600px' }); eye.observe(looks); font(D.styles.find(s => s.id === 'play')); }   // ten families of type wait until they are near
    app.querySelector('.g-side [aria-current]')?.scrollIntoView({ block: 'nearest' });
  }
  const HOME_FONT = { id: 'home', fonts: 'Fredoka:wght@500..700&family=Zain:wght@400;700;800' };
  const turn = () => {   // only the theme changes: what is drawn stays, so a page of many parts does not wait
    const was = S.mode, now = S.mode = was === 'dark' ? 'light' : 'dark', button = app.querySelector('[data-mode-switch]'); keep.set('mode', now);
    // what is out of the window sleeps now, in its own size, and wakes piece by piece when the new colours are there: each part costs time
    const far = [...app.querySelectorAll('.hm-shot,.g-looks>*,main>section:not(:has(.hm-shot)),main>footer')].map(e => [e, e.getBoundingClientRect()]).filter(([, r]) => r.bottom < 0 || r.top > innerHeight);
    for (const [e, r] of far) { e.style.blockSize = r.height + 'px'; e.style.contentVisibility = 'hidden'; }
    for (const e of [root, app, ...app.querySelectorAll('.g-look,.hm-shot>div')]) if (e.dataset.mode) e.dataset.mode = now;
    if (button) { button.ariaLabel = now === 'dark' ? w('Light theme', 'المظهر الفاتح') : w('Dark theme', 'المظهر الداكن'); button.innerHTML = ico(now === 'dark' ? 'sun' : 'moon'); }
    const wake = () => { const [e] = far.shift() || []; if (e) { e.style.contentVisibility = e.style.blockSize = ''; setTimeout(wake, 30); } };
    return wake;
  };
  const set = (key, value) => { S[key] = value; keep.set(key, value); show(true); };
  addEventListener('hashchange', () => show());
  // A link to the page that is already open changes nothing, so the menu or the search over it closes here.
  const here = () => { const m = app.querySelector('.g-side.is-open') && app.querySelector('.g-menu'); if (m) m.click(); if (!app.querySelector('.g-over').hidden) find(false); };
  addEventListener('click', e => { const same = e.target.closest?.('.g-side a[href^="#"]'); if (same && same.getAttribute('href') === location.hash) here(); });
  addEventListener('click', e => { const t = e.target.closest?.('[data-wear],[data-pick],[data-clear],[data-menu],[data-open-find],[data-go],[data-mode-switch],[data-lang-switch],.g-over,main a[href="#"],main a[href^="#u"]'); if (!t || (t.closest('[data-item]') && !t.matches('main a'))) return; const d = t.dataset;   // a component inside the page keeps its own buttons
    if (t.matches('main a')) { e.preventDefault(); const to = t.getAttribute('href').slice(1); if (to) document.getElementById(to)?.focus(); }
    else if (d.wear) set('style', d.wear); else if (d.pick) { const [i, s] = d.pick.split(':'); const m = { ...S.mix }; if (m[i] === s) delete m[i]; else m[i] = s; set('mix', m); }
    else if ('clear' in d) set('mix', {}); else if ('openFind' in d) find(true); else if (d.go) { const box = t.closest('details'); if (box) box.open = false; const to = document.getElementById(d.go); to.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' }); to.focus({ preventScroll: true }); }
    else if ('modeSwitch' in d) TURN(t, turn); else if ('langSwitch' in d) set('lang', S.lang === 'ar' ? 'en' : 'ar');
    else if ('menu' in d) { const open = app.querySelector('.g-side').classList.toggle('is-open'); t.setAttribute('aria-expanded', open); app.querySelector('.g-top').classList.toggle('is-over', open); }
    else if (e.target === t || e.target.closest('a.item')) find(false); });
  addEventListener('change', e => { if (!e.target.matches('[data-style-select]')) return; if (location.hash.startsWith('#/style/')) location.hash = '#/style/' + e.target.value; else set('style', e.target.value); });
  addEventListener('input', e => { if (e.target.closest('.g-over')) hits(e.target.value.trim()); });
  addEventListener('keydown', e => { const over = app.querySelector('.g-over'), open = over && !over.hidden;
    if ((e.key === '/' && !e.target.matches('input,textarea,select,[contenteditable]')) || (e.key === 'k' && (e.metaKey || e.ctrlKey))) { e.preventDefault(); find(true); }
    else if (open && e.key === 'Escape') find(false);
    else if (e.key === 'Escape' && app.querySelector('.g-side.is-open')) { const m = app.querySelector('[data-menu].g-menu'); m.click(); m.focus(); }
    else if (open && /^Arrow(Down|Up)$|^Enter$/.test(e.key)) { const all = [...over.querySelectorAll('a.item')], n = all.findIndex(a => a.getAttribute('aria-selected') === 'true'); if (!all.length) return; e.preventDefault(); if (e.key === 'Enter') { const to = all[Math.max(n, 0)].getAttribute('href'); if (to === location.hash) here(); else location.hash = to; return; } const to = (n + (e.key === 'ArrowDown' ? 1 : -1) + all.length) % all.length; all.forEach((a, k) => a.setAttribute('aria-selected', k === to)); all[to].scrollIntoView({ block: 'nearest' }); point(all[to].id); }
    else if (open && e.key === 'Tab') { e.preventDefault(); } });
  show();
})();
