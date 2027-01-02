/* What a page shows while it runs. Run it in the page with a browser tool: it returns one JSON text and changes nothing.
   Save the text in a file, then: migrate.py seen --id <source> --name <screen-state> --from <file> */
(() => {
  const out = { v: 1, title: document.title, address: location.pathname + location.hash, width: innerWidth, dir: document.dir || getComputedStyle(document.documentElement).direction,
    lang: document.documentElement.lang, texts: [], colour: {}, font: {}, size: {}, corner: {}, shadow: {}, names: {} };
  const said = new Set(), count = (kind, value) => { out[kind][value] = (out[kind][value] || 0) + 1; };
  const say = (text) => { const one = (text || '').replace(/\s+/g, ' ').trim(); if (/\p{L}/u.test(one) && !said.has(one)) { said.add(one); out.texts.push(one); } };
  const colour = (value) => { if (value && value !== 'rgba(0, 0, 0, 0)' && value !== 'transparent') count('colour', value); };
  const walk = (root, view) => {
    for (const node of root.querySelectorAll('*')) {
      if (/^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT|HEAD|META|LINK|TITLE)$/.test(node.tagName)) continue;
      if (node.shadowRoot) walk(node.shadowRoot, view);
      if (node.tagName === 'IFRAME') { try { if (node.contentDocument) walk(node.contentDocument, node.contentWindow); } catch (error) { /* another site */ } }
      const box = node.getBoundingClientRect(), style = view.getComputedStyle(node);
      if (!box.width || !box.height || style.visibility === 'hidden' || style.opacity === '0') continue;
      ['placeholder', 'aria-label', 'alt', 'title'].forEach((name) => say(node.getAttribute(name)));
      if (node.tagName === 'INPUT' && /^(submit|button|reset)$/.test(node.type)) say(node.value);
      const own = [...node.childNodes].filter((one) => one.nodeType === 3 && one.data.trim());
      if (own.length) {
        own.forEach((one) => say(one.data));
        colour(style.color); count('size', style.fontSize); count('font', style.fontFamily.split(',')[0].replace(/["']/g, '').trim());
      }
      colour(style.backgroundColor);
      if (parseFloat(style.borderTopWidth)) colour(style.borderTopColor);
      if (parseFloat(style.borderTopLeftRadius)) count('corner', style.borderTopLeftRadius);
      if (style.boxShadow !== 'none') count('shadow', style.boxShadow);
    }
  };
  walk(document, window);
  for (const sheet of document.styleSheets) {
    try { for (const rule of sheet.cssRules) if (rule.style && /(^|,)\s*(:root|html|body|\[data-)/.test(rule.selectorText || '')) for (const name of rule.style) if (name.startsWith('--')) out.names[rule.selectorText + ' ' + name] = rule.style.getPropertyValue(name).trim(); } catch (error) { /* a style of another site */ }
  }
  return JSON.stringify(out);
})()
