/* UIX-Map self-check: measures of what is really drawn, in unscaled pixels. Five of them run inside each frame.
   Four more are for the pages of the board itself (the board around the frames, the map, and the boards that the engine draws):
   small text, order of headings, text over other text, and an empty side beside a crowded one. */
(function () {
  'use strict';

  var CONTROLS = 'a[href],button,input:not([type="hidden"]),select,textarea,[role="button"],[role="link"],[role="checkbox"],[role="radio"],' +
    '[role="switch"],[role="tab"],[role="menuitem"],[role="option"],[tabindex]:not([tabindex="-1"])';
  var MAX_ISSUES = 300;
  var timer = 0;

  /* ---------------------------------------------------------------- helpers */

  /* Every element of the page, open shadow roots included. */
  function everything(root, out) {
    Array.prototype.forEach.call(root.querySelectorAll('*'), function (node) {
      out.push(node);
      if (node.shadowRoot) everything(node.shadowRoot, out);
    });
    return out;
  }
  function parentOf(node) {
    if (node.assignedSlot) return node.assignedSlot;
    if (node.parentElement) return node.parentElement;
    var root = node.getRootNode();
    return root && root.host ? root.host : null;
  }
  function chain(node) { var out = []; while (node) { out.push(node); node = parentOf(node); } return out; }
  function within(node, selector) { return chain(node).some(function (one) { return one.matches(selector); }); }
  function ownText(node) {
    return Array.prototype.some.call(node.childNodes, function (child) { return child.nodeType === 3 && child.nodeValue.trim(); });
  }
  function hiddenText(node, style) {
    return (node.clientWidth <= 2 && node.clientHeight <= 2 && style.display !== 'inline') || /inset\((50%|100%)/.test(style.clipPath);
  }
  function shown(node, style) {
    if (style.display === 'none' || style.visibility !== 'visible' || Number(style.opacity) === 0) return false;
    var box = node.getBoundingClientRect();
    if (box.width <= 0 || box.height <= 0) return false;
    return !node.checkVisibility || node.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  }
  function path(node) {
    var steps = [];
    while (node && node !== document.body && node !== document.documentElement && steps.length < 3) {
      var step = node.localName;
      if (node.id) { steps.unshift(step + '#' + node.id); break; }
      if (node.classList.length) step += '.' + node.classList[0];
      var parent = node.parentElement, same = parent ? Array.prototype.filter.call(parent.children, function (one) { return one.localName === node.localName; }) : [];
      if (same.length > 1) step += ':nth-of-type(' + (same.indexOf(node) + 1) + ')';
      steps.unshift(step);
      node = parentOf(node);
    }
    return steps.join(' > ') || 'body';
  }

  /* ---------------------------------------------------------------- 1. touch size */

  function inSentence(node, style) {
    if (node.localName !== 'a' || style.display !== 'inline' || !node.parentNode) return false;
    return Array.prototype.some.call(node.parentNode.childNodes, function (one) { return one.nodeType === 3 && one.nodeValue.trim(); });
  }
  /* 1: the finger lands on the control. 0: it lands on something else. null: the point cannot be measured. */
  /* The part of the window that shows the page. In a right to left page the scroll bar takes room on the start side of x. */
  function pageBox() {
    var root = document.documentElement, start = root.getBoundingClientRect().left + window.scrollX;
    return { start: start, end: start + root.clientWidth };
  }
  function probe(node, x, y, page, high) {
    if (x < page.start || y < 0 || x >= page.end || y >= high) return null;
    var root = node.getRootNode(), hit = (root.elementFromPoint ? root : document).elementFromPoint(x, y);
    /* Beside a scroll bar on the start side a browser gives no element for the last pixels of the page. */
    if (!hit) return null;
    if (hit === node || node.contains(hit) || (node.shadowRoot && node.shadowRoot.contains(hit))) return 1;
    var label = hit.closest('label');
    return label && label.control === node ? 1 : 0;
  }
  /* The next parent, also out of a shadow root. */
  function above(node) { return node.parentElement || node.getRootNode().host || null; }
  function underBar(node, x, y) {
    var root = node.getRootNode(), hit = (root.elementFromPoint ? root : document).elementFromPoint(x, y), own = [], one;
    for (one = node; one; one = above(one)) own.push(one);
    for (; hit && own.indexOf(hit) === -1; hit = above(hit)) {
      if (/^(sticky|fixed)$/.test(getComputedStyle(hit).position)) return true;
    }
    return false;
  }
  /* A bar that stays at an edge of the screen: no scroll brings out what another bar hides of it. */
  function stays(bar) {
    var style = getComputedStyle(bar), box = bar.getBoundingClientRect(), near = function (at, gap) { return gap !== 'auto' && Math.abs(at - parseFloat(gap)) < 2; };
    return style.position === 'fixed' || style.position === 'sticky' && (near(box.top, style.top) || near(window.innerHeight - box.bottom, style.bottom));
  }
  function buried(node, x, y, out) {
    if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) return;
    var bar = chain(node).filter(stays)[0], hit = document.elementFromPoint(x, y), over = hit && chain(hit).filter(stays)[0];
    if (!bar || !over || bar === over || bar.contains(over) || over.contains(bar) || over.getBoundingClientRect().height > window.innerHeight / 2) return;
    out.add('touch', node, 'always behind another bar that stays on the screen, so it can never be pressed');
  }
  /* How far a press still lands on the control, along one line through its middle. */
  function reach(node, x, y, across, down, min, page, high) {
    return [-1, 1].reduce(function (sum, way) {
      for (var step = 0, px, py; step < min; step += 2) {
        px = x + way * across * (step + 2); py = y + way * down * (step + 2);
        if (probe(node, px, py, page, high) === 0 && !underBar(node, px, py)) break;
      }
      return sum + step;
    }, 0);
  }
  function touch(node, style, ctx, out) {
    if (within(node, '[aria-hidden="true"],[inert]') || inSentence(node, style)) return;
    var box = node.getBoundingClientRect(), page = pageBox(), high = window.innerHeight;
    if (hiddenText(node, style)) return;
    var min = ctx.device.touch ? ctx.device.touchMin : 24, half = min / 2 - 1;
    var x = box.left + box.width / 2, y = box.top + box.height / 2;
    var centre = probe(node, x, y, page, high);
    /* A control that is out of view, or covered by a sheet, cannot be pressed now. */
    if (centre !== 1) { buried(node, x, y, out); out.unmeasured += 1; return; }
    var around = [probe(node, x - half, y, page, high), probe(node, x + half, y, page, high),
      probe(node, x, y - half, page, high), probe(node, x, y + half, page, high)];
    var big = box.width >= min && box.height >= min;
    /* The last choice in sight of a rail stands half under "+4", which brings it in on a press. */
    if (big && within(node, '.uix-run')) { out.unmeasured += 1; return; }
    /* The part that answers may be larger than the box, such as a whole row whose name is the button. */
    if (around.indexOf(0) !== -1 && !big && Math.min(reach(node, x, y, 1, 0, min, page, high), reach(node, x, y, 0, 1, min, page, high)) >= min - 2) return;
    /* So is one at the edge of a box that scrolls by itself. */
    if (around.indexOf(0) !== -1 && chain(node).slice(1).some(function (one) { var at = one.getBoundingClientRect(); return one !== document.body && one !== document.documentElement && one.scrollHeight > one.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(one).overflowY) && (y + half > at.bottom || y - half < at.top); })) { out.unmeasured += 1; return; }
    /* A control that is half under a sticky bar is free again after a small scroll. */
    if (around.indexOf(0) !== -1 && [[-half, 0], [half, 0], [0, -half], [0, half]].every(function (step, at) {
      return around[at] !== 0 || underBar(node, x + step[0], y + step[1]);
    })) { out.unmeasured += 1; return; }
    if (around.indexOf(0) !== -1) {
      out.add('touch', node, Math.round(box.width) + ' x ' + Math.round(box.height) + ' px, ' + (big ? 'but another element covers a part of it' : 'needs ' + min + ' x ' + min));
    } else if (around.indexOf(null) !== -1) out.unmeasured += 1;
  }

  /* ---------------------------------------------------------------- 2. cut text */

  function cuts(value) { return value === 'hidden' || value === 'clip'; }
  function blockOf(node, styleOf) {
    while (node && (styleOf(node).display === 'inline' || styleOf(node).display === 'contents')) node = parentOf(node);
    return node;
  }
  function wanted(node) {
    return chain(node).slice(0, 3).some(function (one) { return one.getAttribute('data-truncate') === 'ok'; });
  }
  /* A name in the header of a board may end after its last line when the whole name shows under the pointer. */
  function toldInFull(box, style) {
    var teller = box.closest('.wb [title]');
    return Boolean(teller && (style.webkitLineClamp !== 'none' || style.textOverflow === 'ellipsis') && teller.title.indexOf(box.textContent.trim()) !== -1);
  }
  function cutText(node, styleOf, seen, out) {
    var box = blockOf(node, styleOf);
    if (!box || seen.has(box)) return;
    seen.add(box);
    var style = styleOf(box);
    if (hiddenText(box, style) || wanted(node) || toldInFull(box, style)) return;
    var side = cuts(style.overflowX) && box.scrollWidth > box.clientWidth + 1;
    var down = cuts(style.overflowY) && box.scrollHeight > box.clientHeight + 1;
    if (side || down) {
      out.add('cut', box, 'text is cut: ' + (side ? box.scrollWidth + ' px wide in ' + box.clientWidth : box.scrollHeight + ' px high in ' + box.clientHeight));
    }
  }
  function outside(node, styleOf, page) {
    var box = node.getBoundingClientRect();
    if (box.right <= page.end + 1 && box.left >= page.start - 1) return false;
    /* Inside a box that scrolls or clips, the edge of the page is not what hides it. */
    return !chain(node).slice(1).some(function (one) {
      return one !== document.body && one !== document.documentElement && styleOf(one).overflowX !== 'visible';
    });
  }

  /* ---------------------------------------------------------------- 3. contrast */

  var canvas = null, colours = {};
  /* Any CSS colour becomes four 8-bit numbers by drawing it. */
  function colour(value) {
    if (value in colours) return colours[value];
    if (!canvas) {
      var node = document.createElement('canvas');
      node.width = node.height = 1;
      canvas = node.getContext('2d', { willReadFrequently: true });
    }
    canvas.clearRect(0, 0, 1, 1);
    canvas.fillStyle = 'rgba(0,0,0,0)';
    canvas.fillStyle = value;
    canvas.fillRect(0, 0, 1, 1);
    var pixel = canvas.getImageData(0, 0, 1, 1).data;
    colours[value] = [pixel[0], pixel[1], pixel[2], pixel[3] / 255];
    return colours[value];
  }
  function over(top, under, share) {
    return [0, 1, 2].map(function (at) { return top[at] * share + under[at] * (1 - share); });
  }
  function light(rgb) {
    var part = rgb.map(function (value) { value /= 255; return value <= 0.04045 ? value / 12.92 : Math.pow((value + 0.055) / 1.055, 2.4); });
    return 0.2126 * part[0] + 0.7152 * part[1] + 0.0722 * part[2];
  }
  function ratio(a, b) { var x = light(a), y = light(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  /* The colours a person sees: every background, alpha and opacity from the page down to the text. */
  function seenColours(nodes, styleOf) {
    var text = colour(styleOf(nodes[nodes.length - 1]).color);
    if (text[3] === 0) return null;
    var clear = true;
    var down = function (at, behind) {
      var style = styleOf(nodes[at]), fill = colour(style.backgroundColor), ground = over(fill, behind, fill[3]);
      if (fill[3] === 1) clear = true;
      if (style.backgroundImage !== 'none' || (style.backdropFilter && style.backdropFilter !== 'none') ||
        style.filter !== 'none' || style.mixBlendMode !== 'normal') clear = false;
      var pair = at === nodes.length - 1 ? { back: ground, front: over(text, ground, text[3]) } : down(at + 1, ground);
      var opacity = Number(style.opacity);
      return opacity >= 1 ? pair : { back: over(pair.back, behind, opacity), front: over(pair.front, behind, opacity) };
    };
    var result = down(0, [255, 255, 255]);
    return clear ? result : null;
  }
  function contrast(node, style, styleOf, out) {
    if (hiddenText(node, style) || within(node, ':disabled,[aria-disabled="true"]')) return;
    var pair = seenColours(chain(node).reverse(), styleOf);
    if (!pair) { out.unmeasured += 1; return; }
    var size = parseFloat(style.fontSize), bold = Number(style.fontWeight) >= 700;
    var need = size >= 24 || (size >= 18.66 && bold) ? 3 : 4.5, now = ratio(pair.front, pair.back);
    if (now < need) out.add('contrast', node, 'contrast ' + (Math.floor(now * 100) / 100).toFixed(2) + ':1, needs ' + need + ':1');
  }

  /* ---------------------------------------------------------------- 4 and 5. sideways scroll, unnamed control */

  function sideways(node, style, out) {
    if (node.getAttribute('data-scroll-x') === 'ok' || node.scrollWidth <= node.clientWidth + 1) return;
    if (style.overflowX === 'auto' || style.overflowX === 'scroll') {
      out.add('scroll', node, 'scrolls sideways: ' + node.scrollWidth + ' px in ' + node.clientWidth);
    }
  }
  function named(node) {
    var has = function (value) { return Boolean(value && value.trim()); };
    if (has(node.getAttribute('aria-label')) || has(node.getAttribute('title'))) return true;
    var ids = (node.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean), root = node.getRootNode();
    if (ids.some(function (id) { var other = root.getElementById(id); return other && has(other.textContent); })) return true;
    if (node.matches('input,select,textarea')) {
      if (/^(button|submit|reset)$/.test(node.type) && has(node.value)) return true;
      if (node.type === 'image' && has(node.alt)) return true;
      return Array.prototype.some.call(node.labels || [], function (label) { return has(label.textContent); });
    }
    if (has(node.textContent)) return true;
    return Array.prototype.some.call(node.querySelectorAll('img[alt],svg title,[aria-label]'), function (one) {
      return has(one.getAttribute('alt')) || has(one.getAttribute('aria-label')) || (one.localName === 'title' && has(one.textContent));
    });
  }

  /* A page that draws behind the bars of a phone keeps its words and controls out of them. What scrolls under them is fine, so at
     the lower edge only what stands still counts. With the keyboard open, a bar that stands still may not hide the field. */
  function system(node, box, still, ctx, out) {
    var safe = ctx.device.safe || {}, high = window.innerHeight, wide = window.innerWidth;
    var where = safe.top && box.top < safe.top - 1 && box.bottom > 0 && (still || !document.scrollingElement.scrollTop) ? 'top'
      : safe.end && still && box.bottom > high - safe.end + 1 && box.top < high ? 'lower edge'
        : safe.left && box.left < safe.left - 1 || safe.right && box.right > wide - safe.right + 1 ? 'side' : '';
    if (where) out.add('system', node, 'stands under the bars of the phone at the ' + where + '. Keep var(--safe-top), var(--safe-end), var(--safe-left) and var(--safe-right) free');
  }
  function typing(nodes, ctx, out) {
    var one = ctx.device.keys && nodes.filter(function (node) { return node.matches('input:not([type]),input:is([type=text],[type=search],[type=email],[type=tel],[type=url],[type=number],[type=password]),textarea') && !node.disabled && !node.readOnly; })[0];
    if (!one) return;
    var box = one.getBoundingClientRect(), x = box.left + box.width / 2;
    if ([box.top + 3, box.bottom - 3].some(function (y) { return y < 0 || y > window.innerHeight || underBar(one, x, y); })) out.add('keyboard', one, 'cannot be seen while the keyboard is open');
  }

  /* A logo or a photo keeps its own shape. With object-fit the browser keeps it, whatever the box is. A turned picture tells no size. */
  function picture(node, style, out) {
    if (node.localName !== 'img' || !node.naturalWidth || !node.naturalHeight || style.objectFit !== 'fill' || style.transform !== 'none') return;
    var wide = node.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    var high = node.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
    if (wide < 8 || high < 8) return;
    var own = node.naturalWidth / node.naturalHeight, off = Math.max(wide / high, own) / Math.min(wide / high, own);
    /* One pixel of rounding is no stretch, and it counts for more in a small picture. */
    if (off > 1.03 + 1 / Math.min(wide, high)) out.add('stretched', node, 'a picture of ' + node.naturalWidth + ' x ' + node.naturalHeight + ' is drawn as ' + Math.round(wide) + ' x ' + Math.round(high) + ' px');
  }

  /* ---------------------------------------------------------------- 6 to 9. the page of a board */

  var SMALLEST = 12, EMPTY = 0.4, WIDE = 800, TALL = 260;

  /* The rows that the words of this element really fill, not its box. */
  function rows(node) {
    var out = [], own = node.getBoundingClientRect(), look = getComputedStyle(node), shut = cuts(look.overflowY), dots = cuts(look.overflowX);
    Array.prototype.forEach.call(node.childNodes, function (child) {
      if (child.nodeType !== 3 || !child.nodeValue.trim()) return;
      var range = document.createRange();
      range.selectNodeContents(child);
      Array.prototype.forEach.call(range.getClientRects(), function (box) {
        /* What ends in dots is seen only as far as its own box goes, and its hidden end is no second line. */
        if (dots) { var left = Math.max(box.left, own.left), right = Math.min(box.right, own.right); if (out.length && Math.abs(out[0].top - box.top) < 3) return; box = { left: left, right: right, top: box.top, bottom: box.bottom, width: right - left, height: box.height }; }
        if (box.width > 1 && box.height > 1 && !(shut && (box.top >= own.bottom - 2 || box.bottom <= own.top + 2))) out.push(box); });
    });
    return out;
  }
  function floats(node, styleOf) {
    return chain(node).some(function (one) { return /^(fixed|sticky)$/.test(styleOf(one).position); });
  }
  function headings(nodes, out) {
    var last = 0;
    nodes.forEach(function (node) {
      if (!/^h[1-6]$/.test(node.localName)) return;
      var level = Number(node.localName.charAt(1));
      if (last && level > last + 1) out.add('order', node, 'heading ' + level + ' comes right after heading ' + last);
      last = level;
    });
  }
  function covered(texts, out) {
    var list = [];
    texts.forEach(function (node) { rows(node).forEach(function (box) { list.push({ node: node, box: box }); }); });
    list.sort(function (a, b) { return a.box.top - b.box.top; });
    var told = new Set();
    list.forEach(function (one, at) {
      /* A row of text is higher than its letters, so only a real overlap counts. */
      for (var next = at + 1; next < list.length && list[next].box.top < one.box.bottom; next += 1) {
        var other = list[next];
        if (other.node === one.node || told.has(other.node) || one.node.contains(other.node) || other.node.contains(one.node)) continue;
        var wide = Math.min(one.box.right, other.box.right) - Math.max(one.box.left, other.box.left);
        var high = Math.min(one.box.bottom, other.box.bottom) - other.box.top;
        if (wide > 3 && high > Math.min(one.box.height, other.box.height) * 0.45) {
          told.add(other.node);
          out.add('over', other.node, 'stands over the text of ' + path(one.node));
        }
      }
    });
  }
  /* A wide and high part whose words and pictures all stand at one side. Only the outer part is told. */
  function emptySide(nodes, filled, styleOf, out) {
    var told = [];
    nodes.forEach(function (node) {
      if (node.children.length < 2 || told.some(function (one) { return one.contains(node); })) return;
      var box = node.getBoundingClientRect(), style = styleOf(node);
      if (box.width < WIDE || box.height < TALL || style.display === 'inline') return;
      var start = Infinity, end = -Infinity;
      filled.forEach(function (one) {
        if (!node.contains(one.node)) return;
        start = Math.min(start, one.left);
        end = Math.max(end, one.right);
      });
      if (end < start) return;
      /* What scrolls in a rail may run on past the edge. */
      start = Math.max(start, box.left);
      end = Math.min(end, box.right);
      var free = Math.abs((start - box.left) - (box.right - end)) / box.width;
      if (free > EMPTY) {
        told.push(node);
        out.add('empty', node, Math.round(free * 100) + ' percent of the width is empty at one side');
      }
    });
  }
  /* A card whose words all stand at one side while the other holds only an arrow (LK13). Low cards of one or two lines may. */
  var CARD = 300, LINES = 88;
  function oneSided(nodes, styleOf, out) {
    nodes.forEach(function (node) {
      var box = node.getBoundingClientRect(), style = styleOf(node);
      if (box.width < CARD || box.width > WIDE || box.height < LINES || box.height > TALL || style.borderTopWidth === '0px' || style.borderTopLeftRadius === '0px') return;
      if (node.matches('td,th,tr,table,fieldset,textarea') || node.querySelector('input,textarea,select,table,img,canvas,video,iframe,[data-picture]')) return;
      var start = Infinity, end = -Infinity, count = 0;
      Array.prototype.forEach.call(node.querySelectorAll('*'), function (one) {
        if (!ownText(one) || within(one, 'svg')) return;
        rows(one).forEach(function (row) { start = Math.min(start, row.left); end = Math.max(end, row.right); count += 1; });
      });
      if (count < 3) return;
      var free = Math.abs((start - box.left) - (box.right - end)) / box.width;
      /* Plain text may end early. The fault is a card that still puts something over there, and it is only a mark. */
      var far = Array.prototype.some.call(node.querySelectorAll('svg'), function (mark) { var at = mark.getBoundingClientRect(), mid = (at.left + at.right) / 2; return at.width && (mid < start - box.width * EMPTY / 2 || mid > end + box.width * EMPTY / 2); });
      if (far && free > EMPTY) out.add('empty', node, 'a card with all its words at one side, ' + Math.round(free * 100) + ' percent of it is empty');
    });
  }
  /* The header of a board (BD39): two boxes of one width, then lines of choices that start at one edge, in one order, with no line left half empty while another follows. */
  var SHARED = ['lang', 'theme', 'size', 'dev'], SPARE = 2;
  function barOf(out) {
    var lead = document.querySelector('.uix-lead'), rtl = document.documentElement.dir === 'rtl';
    if (!lead) return;
    var nav = lead.querySelector('.uix-nav').getBoundingClientRect(), gear = lead.querySelector('.uix-gear').getBoundingClientRect();
    if (getComputedStyle(lead).display !== 'contents' && gear.top >= nav.bottom && Math.abs(nav.width - gear.width) > SPARE) out.add('bar', lead, 'the two boxes are ' + Math.round(nav.width) + ' and ' + Math.round(gear.width) + ' px wide');
    /* On a narrow window the boxes stand in lines: equally high on one line, and a line without choices reaches the edge that the name reaches (LY53). */
    if (getComputedStyle(lead).display === 'contents') {
      var sums = document.querySelector('#uix-top .uix-sums'), beside = Array.prototype.some.call(document.querySelectorAll('#uix-own > .grp:not([hidden])'), function (node) { var box = node.getBoundingClientRect(); return box.width && box.top < gear.bottom - 4; });
      var boxes = [gear].concat(sums && sums.getBoundingClientRect().width ? [sums.getBoundingClientRect()] : []), final = boxes[boxes.length - 1];
      if (boxes[1] && boxes[1].top < gear.bottom - 4 && Math.abs(boxes[1].height - gear.height) > SPARE) out.add('bar', sums, 'the boxes of one line are ' + Math.round(gear.height) + ' and ' + Math.round(boxes[1].height) + ' px high');
      if (!beside && Math.abs(rtl ? final.left - nav.left : final.right - nav.right) > SPARE) out.add('bar', sums || lead, 'this line ends ' + Math.round(Math.abs(rtl ? final.left - nav.left : final.right - nav.right)) + ' px before the line above it');
    }
    /* The name of the board: one line, in the middle between what stands before and after it. */
    var name = lead.querySelector('.uix-name-w > span'), words = name && name.lastElementChild, arrow = lead.querySelector('.uix-more > svg');
    if (words && rows(words).length > 1) out.add('bar', words, 'the name of the board breaks into lines');
    if (words && arrow) {
      var row = name.parentNode.parentNode.getBoundingClientRect(), stop = arrow.getBoundingClientRect(), group = [name.firstElementChild.getBoundingClientRect(), words.getBoundingClientRect()];
      var middle = (Math.min(group[0].left, group[1].left) + Math.max(group[0].right, group[1].right)) / 2, off = middle - (rtl ? stop.right + row.right : row.left + stop.left) / 2;
      if (Math.abs(off) > 8) out.add('bar', words, 'the name stands ' + Math.round(Math.abs(off)) + ' px beside the middle');
    }
    var gearOf = lead.querySelector('.uix-gear'), parts = Array.prototype.map.call(document.querySelectorAll('#uix-own > .grp:not([hidden]),#uix-ctl > .grp:not([hidden])'), function (node) { return { node: node, id: node.dataset.grp, box: node.getBoundingClientRect() }; }).filter(function (one) { return one.box.width; });
    /* What stands beside the two boxes starts at the top, on the line of the name (BD45). */
    var about = document.querySelector('#uix-about p'), first = about && gear.top >= nav.bottom && rows(about)[0], side = first && (rtl ? first.right <= nav.left : first.left >= nav.right);
    if (side && Math.abs((first.top + first.bottom) / 2 - (nav.top + nav.bottom) / 2) > 6) out.add('bar', about, 'the words start ' + Math.round((first.top + first.bottom) / 2 - (nav.top + nav.bottom) / 2) + ' px away from the line of the name');
    if (!parts.length) return;
    var from = function (box) { return rtl ? -box.right : box.left; }, to = function (box) { return rtl ? -box.left : box.right; };
    var lines = [];
    parts.forEach(function (one) {
      var line = lines[lines.length - 1];
      if (line && one.box.top < line[0].box.bottom - 4) line.push(one); else lines.push([one]);
    });
    var home = document.querySelector('#uix-own:has(.grp:not([hidden]))') || document.getElementById('uix-ctl');
    /* On a narrow window the button of the settings starts the first line of choices. */
    if (getComputedStyle(home).display === 'contents') { home = document.getElementById('uix-top'); lines[0].unshift({ node: gearOf, box: gear }); }
    var style = getComputedStyle(home), room = home.getBoundingClientRect(), gap = parseFloat(style.columnGap) || 0;
    var edge = to(room) - parseFloat(rtl ? style.paddingLeft : style.paddingRight), start = from(lines[0][0].box);
    lines.forEach(function (line, at) {
      if (Math.abs(from(line[0].box) - start) > SPARE) out.add('bar', line[0].node, 'this line of choices starts ' + Math.round(Math.abs(from(line[0].box) - start)) + ' px away from the first one');
      var next = lines[at + 1];
      /* Two lines may stay short. With three, room for the next group at its longest must be used. */
      if (next && lines.length > 2 && edge - to(line[line.length - 1].box) >= Math.max(next[0].box.width, Number(next[0].node.dataset.most) || 0) + gap + SPARE) out.add('bar', next[0].node, 'starts a new line while the line above has room for it');
    });
    var rank = function (id) { var at = SHARED.indexOf(id); return at !== -1 ? at : id === 'st' ? 90 : id === 'scr' ? 50 : id === 'ax-role' ? null : 10; }, last = -1;
    parts.forEach(function (one) {
      var now = rank(one.id);
      if (now === null) return;
      if (now < last) out.add('bar', one.node, 'stands after a group that must come later');
      last = Math.max(last, now);
    });
    parts.forEach(function (one) {
      var inside = one.node.querySelector('.seg'), all = inside ? inside.children : [];
      if (!all.length) return;
      var first = Infinity, end = -Infinity, rows = {};
      Array.prototype.forEach.call(all, function (choice) { var box = choice.getBoundingClientRect(); first = Math.min(first, box.left); end = Math.max(end, box.right); rows[Math.round(box.top)] = 1; });
      if (Object.keys(rows).length === 1 && one.box.width - (end - first) > 24) out.add('bar', one.node, 'is wider than its choices');
    });
  }
  /* Every page of a project is one numbered row (BD48): 1 to the last with no jump, the same row in the menu of every page, and one count of what is approved. */
  function oneRow(out) {
    var data = (window.UIXHOST || {}).data, nav = data && data.nav;
    if (!nav) return;
    var all = (nav.first || []).concat(nav.boards || []).filter(function (one, at, list) { return list.map(function (row) { return row.id; }).indexOf(one.id) === at && one.kind !== 'index' && one.effective !== 'retired'; });
    var steps = all.map(function (one) { return Number(one.step); }).sort(function (a, b) { return a - b; });
    steps.some(function (step, at) { if (step !== at + 1) out.add('number', document.querySelector('.uix-lead') || document.body, 'the numbers of the pages jump: ' + (at + 1) + ' is missing'); return step !== at + 1; });
    /* One way to write a number: 6, never 06 beside 6 or 103. */
    document.querySelectorAll('.uix-ring,.uix-pin span,.uix-head h1 i,.uix-head-l b').forEach(function (one) { if (/^0\d/.test(one.textContent.trim())) out.add('number', one, 'this number is written with a zero before it'); });
    var menu = document.getElementById('uix-menu');
    if (menu && !menu.hidden && !menu.querySelector('input[type="search"]:not(:placeholder-shown),[data-id]:is([aria-pressed="true"],[aria-checked="true"]):not([data-id=""])') && menu.querySelectorAll('.uix-row').length < all.length) out.add('number', menu, 'the menu shows ' + menu.querySelectorAll('.uix-row').length + ' of ' + all.length + ' pages');
  }
  /* Two facts beside each other need a gap (LK13). One piece of text longer than WALL is a wall: it needs parts with titles (BD50). A long number does not fit a small circle. */
  var WALL = 700, GAP = 3;
  function stuck(texts, styleOf, out) {
    texts.forEach(function (node) {
      if (node.localName === 'p' && node.textContent.trim().length > WALL) out.add('wall', node, 'one piece of ' + node.textContent.trim().length + ' letters, needs parts with a title each');
      if (node.matches('.uix-ring,.uix-pin span') && rows(node).length > 1) out.add('number', node, 'the number breaks into lines');
      var next = node.nextElementSibling;
      if (!next || texts.indexOf(next) === -1 || inSentence(node, styleOf(node)) || node.matches('td,th,bdi') || next.matches('bdi') || /\s$/.test(node.textContent) || node.nextSibling && node.nextSibling.nodeType === 3) return;
      var a = rows(node).pop(), b = rows(next)[0];
      if (a && b && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > Math.min(a.bottom - a.top, b.bottom - b.top) / 2 && Math.max(b.left - a.right, a.left - b.right) < GAP) out.add('stuck', next, 'stands ' + Math.max(0, Math.round(Math.max(b.left - a.right, a.left - b.right))) + ' px from the words before it');
    });
  }
  /* A box with a border or a colour of its own and nothing in it (BD49). A drawing, a bar and a swatch say what they are with aria-hidden or a picture. */
  function blank(nodes, styleOf, out) {
    nodes.forEach(function (node) {
      if (node.children.length || node.textContent.trim() || !node.matches('div,section,article,li,ul,p') || within(node, '[aria-hidden="true"],[data-picture],[role]')) return;
      var box = node.getBoundingClientRect(), style = styleOf(node);
      if (box.width > 160 && box.height > 28 && (style.borderTopWidth !== '0px' || !/^rgba\(0, 0, 0, 0\)$/.test(style.backgroundColor))) out.add('empty', node, 'a box with nothing in it');
    });
  }
  /* A bar of progress fills from the start, and what is empty stands at the end (DT60). */
  /* The links of the footer lead to different places, and a style is named by an id of the library. */
  function places(out) {
    var links = Array.prototype.slice.call(document.querySelectorAll('.uix-foot nav a')), seen = {};
    links.forEach(function (one) { if (seen[one.href]) out.add('cut', one, 'leads to the same place as the link beside it'); seen[one.href] = 1; });
  }
  function holes(out) {
    document.querySelectorAll('.uix-pills').forEach(function (bar) { if (bar.querySelector('i:not([data-on]) + i[data-on]')) out.add('number', bar, 'a hole in the bar of progress: the full parts come first'); });
  }
  /* Sides of one folded sheet that meet have one line where they meet, beside each other and below each other, and nothing that is read stands on a fold
     (BD51, LY48). Read from what is drawn, not from how it was made. */
  function seams(out) {
    var long = function (text, size) {
      var sum = 0, sign = 1;
      text.replace(/^calc\(|\)$/g, '').split(/\s+/).forEach(function (one) { if (one === '-' || one === '+') sign = one === '-' ? -1 : 1; else sum += sign * parseFloat(one) * (/%$/.test(one) ? size / 100 : 1); });
      return sum;
    };
    var shape = function (node) {
      var box = node.getBoundingClientRect(), drawn = /^polygon\((.+)\)$/.exec(getComputedStyle(node).clipPath);
      var points = drawn ? drawn[1].split(/,\s*/).map(function (pair) { var two = pair.match(/calc\([^)]*\)|\S+/g); return [box.left + long(two[0], box.width), box.top + long(two[1], box.height)]; }) : [[box.left, box.top], [box.right, box.top], [box.right, box.bottom], [box.left, box.bottom]];
      return { node: node, box: box, points: points };
    };
    /* where the outline crosses a line: at = the place on the axis, axis 0 is from side to side */
    var cross = function (one, axis, at) {
      var all = [];
      one.points.forEach(function (p, n) {
        var q = one.points[(n + 1) % one.points.length], low = Math.min(p[axis], q[axis]), high = Math.max(p[axis], q[axis]);
        if (at < low - 1 || at > high + 1) return;
        if (high - low < 1) all.push(p[1 - axis], q[1 - axis]); else all.push(p[1 - axis] + (q[1 - axis] - p[1 - axis]) * (Math.max(low, Math.min(high, at)) - p[axis]) / (q[axis] - p[axis]));
      });
      return [Math.min.apply(null, all), Math.max.apply(null, all)];
    };
    var broken = function (a, b, step) { if (step > 1.5) out.add('seam', b.node, 'the folded sheet breaks here: a step of ' + Math.round(step) + ' px beside ' + path(a.node)); };
    /* The head of a page: where two panels meet there is a fold of the whole sheet, and only words of the title may cross one (LY52). */
    document.querySelectorAll('.uix-head-s').forEach(function (sheet) {
      var paper = sheet.querySelector(':scope > .uix-creased'), whole = sheet.getBoundingClientRect(), folds = paper ? paper.dataset.folds.split(' ').filter(Boolean).map(Number) : [];
      if (!whole.width) return;
      if (!folds.length) out.add('seam', sheet, 'this sheet has no fold');
      sheet.querySelectorAll('.uix-head-n li,.uix-head-l').forEach(function (one) {
        var box = one.getBoundingClientRect();
        [box.left - whole.left, box.right - whole.left].forEach(function (x) { if (x > 3 && x < whole.width - 3 && !folds.some(function (at) { return Math.abs(at - x) < 3; })) out.add('seam', one, 'this panel ends where the sheet has no fold'); });
        if (one.matches('li')) one.querySelectorAll('b,span').forEach(function (word) { rows(word).forEach(function (row) { if (folds.some(function (at) { return row.left - whole.left < at - 1 && row.right - whole.left > at + 1; })) out.add('seam', word, 'stands across a fold of the sheet'); }); });
      });
    });
    document.querySelectorAll('.uix-map').forEach(function (sheet) {
      var all = Array.prototype.map.call(sheet.querySelectorAll('.uix-part'), shape), map = true;
      all.forEach(function (a) { all.forEach(function (b) {
        if (a === b) return;
        var tall = Math.min(a.box.bottom, b.box.bottom) - Math.max(a.box.top, b.box.top), wide = Math.min(a.box.right, b.box.right) - Math.max(a.box.left, b.box.left);
        if (Math.abs(a.box.right - b.box.left) <= 2 && tall >= 40) {
          var one = cross(a, 0, a.box.right), two = cross(b, 0, b.box.left);
          broken(a, b, Math.max(Math.abs(one[0] - two[0]), Math.abs(one[1] - two[1])));
        } else if (map && wide > 20 && b.box.top > a.box.top + 20 && b.box.top - a.box.bottom < 2 && a.box.bottom - b.box.top < 40) {
          if (a.box.bottom - b.box.top < 2) { var up = cross(a, 1, a.box.bottom), down = cross(b, 1, b.box.top); broken(a, b, Math.max(Math.abs(up[0] - down[0]), Math.abs(up[1] - down[1]))); }
          else a.points.concat(b.points).forEach(function (p) { if (p[0] >= Math.max(a.box.left, b.box.left) - 1 && p[0] <= Math.min(a.box.right, b.box.right) + 1) broken(a, b, Math.abs(cross(a, 0, p[0])[1] - cross(b, 0, p[0])[0])); });
        }
      }); });
      if (map) all.forEach(function (one) {
        var folds = one.points.map(function (p) { return p[0]; }).filter(function (x) { return x > one.box.left + 30 && x < one.box.right - 30; });
        one.node.querySelectorAll('a,h2,p').forEach(function (node) {
          rows(node).concat(node.localName === 'a' ? [node.getBoundingClientRect()] : []).forEach(function (box) { if (box.width && folds.some(function (x) { return box.left < x - 1 && box.right > x + 1; })) out.add('seam', node, 'stands across a fold of the sheet'); });
        });
      });
    });
  }
  /* Cards of one group have the same inner room (LY50). */
  function room(out) {
    document.querySelectorAll('.uix-cards').forEach(function (group) {
      var first = null;
      Array.prototype.forEach.call(group.children, function (card) {
        if (!card.matches('.uix-card') || !card.getBoundingClientRect().width) return;
        var now = getComputedStyle(card).padding;
        if (first === null) first = now; else if (now !== first) out.add('uneven', card, 'the room inside this card (' + now + ') is not that of the first of its group (' + first + ')');
      });
    });
  }
  /* A fact has one place on every card of the page (LY50): as far from the start and the bottom of its card on a wide one as on a narrow one. */
  function seat(out) {
    var first = null, rtl = getComputedStyle(document.documentElement).direction === 'rtl';
    document.querySelectorAll('.uix-board').forEach(function (card) {
      var box = card.getBoundingClientRect(), chip = card.querySelector('.uix-state > :first-child'), name = card.querySelector('b'), since = card.querySelector('.uix-since');
      if (!box.width || !chip) return;
      var at = chip.getBoundingClientRect(), top = name.getBoundingClientRect(), last = since && since.getBoundingClientRect();
      var mine = [rtl ? box.right - at.right : at.left - box.left, last && last.top >= at.bottom ? 0 : box.bottom - at.bottom, top.top - box.top];
      if (!first) first = mine;
      if (mine.some(function (n, k) { return n && first[k] && Math.abs(n - first[k]) > 2; })) out.add('seat', chip, 'the status or the name stands at another place on this card than on the first one');
      if (!since && card.localName === 'a') out.add('seat', card, 'says neither its version nor its time');
      else if (since && !since.querySelector('time')) out.add('seat', since, 'says a version and no time');
    });
  }
  /* Points that stand in columns beside each other keep their own spaces: a long one in the next column opens no gap under a short one (LY49).
     Cards with a border, rows of a table and a list of one row are something else: there the row belongs together. */
  function apart(nodes, styleOf, out) {
    nodes.forEach(function (list) {
      var style = list.matches('ul,ol,dl') && styleOf(list);
      if (!style || style.display !== 'grid' || style.gridTemplateColumns.split(' ').length < 2 || list.matches('[role="table"],[role="grid"]')) return;
      var all = Array.prototype.filter.call(list.children, function (one) { var own = styleOf(one); return one.getBoundingClientRect().width && own.borderInlineStartWidth === '0px' && own.backgroundColor === 'rgba(0, 0, 0, 0)' && own.gridColumnEnd === 'auto'; });
      if (all.length < 3 || all.length !== list.children.length || list.matches('dl') && all[0].localName === 'dt') return;
      all.forEach(function (one) {
        var box = one.getBoundingClientRect(), range = document.createRange(), under = all.filter(function (two) { var at = two.getBoundingClientRect(); return Math.abs(at.left - box.left) < 2 && at.top > box.top + 2; })[0];
        range.selectNodeContents(one);
        var gap = under && under.getBoundingClientRect().top - range.getBoundingClientRect().bottom - (parseFloat(style.rowGap) || 0) - parseFloat(styleOf(one).paddingBottom);
        if (gap > 12) out.add('gap', one, 'the longer one in the next column opens a gap of ' + Math.round(gap) + ' px under it: each column keeps its own spaces');
      });
    });
  }
  /* The head of a page says which board this is and what the bar does not show, and every figure that opens something has its list (BD52). */
  function heading(out) {
    var box = document.querySelector('.uix-head'), name = box && box.querySelector('h1');
    if (!box) return;
    if (!((window.UIXHOST || {}).data || {}).own && (!box.querySelector('h1 i') || !box.querySelector('.uix-said'))) out.add('head', name, 'the number or the status of this board is missing');
    box.querySelectorAll('.uix-head-n a[href^="#"]').forEach(function (one) {
      var id = { '#rules': 'method', '#new': 'owner', '#waits': 'waits' }[one.getAttribute('href')];
      if (!id || !document.getElementById('uix-part-' + id)) out.add('head', one, 'this figure opens a list that is not on the page');
    });
    /* Title, figures and related board stand on one middle line: each group has as much room above it as below (BD51). */
    [['.uix-head-t', 'h1,p,.uix-facts'], ['.uix-head-n', 'b,span'], ['.uix-head-l', '.uix-ring,span']].forEach(function (one) {
      var side = box.querySelector(one[0]), all = side ? Array.prototype.map.call(side.querySelectorAll(one[1]), function (node) { return node.getBoundingClientRect(); }) : [];
      if (!all.length) return;
      var whole = side.getBoundingClientRect(), above = Math.min.apply(null, all.map(function (a) { return a.top; })) - whole.top, below = whole.bottom - Math.max.apply(null, all.map(function (a) { return a.bottom; }));
      if (Math.abs(above - below) > 4) out.add('head', side, 'stands off the middle line of the head: ' + Math.round(above) + ' px above it and ' + Math.round(below) + ' px below');
    });
    /* A table of counts shows nothing as a dash (DT61). */
    document.querySelectorAll('.uix-table td').forEach(function (one) { if (one.textContent.trim() === '0' && !one.querySelector('.uix-nil')) out.add('zero', one, 'a 0 in a table of counts, write it with look.nil'); });
    /* The head of a section that opens: its end in the middle of the name and its line, the line close to the name, and the same room above the letters as below them (LY47). */
    document.querySelectorAll('.uix-leaf:not([data-stuck])').forEach(function (leaf) {
      var line = leaf.querySelector(':scope > .uix-under'), end = line && line.querySelector('.uix-ic'), name = leaf.querySelector('h2'), words = line && line.firstElementChild;
      if (!end || !leaf.getClientRects().length) return;
      var air = function (node) { var style = getComputedStyle(node); return (parseFloat(style.lineHeight) - parseFloat(style.fontSize) * 0.7) / 2; }, box = function (node) { return node.getBoundingClientRect(); };
      var top = box(leaf).top, low = box(line).bottom, above = box(name).top - top + air(name), below = low - box(words).bottom + air(words), between = box(words).top - box(name).bottom + air(name) + air(words), off = box(end).top + box(end).height / 2 - (top + low) / 2;
      if (Math.abs(off) > 2) out.add('head', end, 'stands ' + Math.round(Math.abs(off)) + ' px off the middle of the name and its line');
      if (Math.abs(above - below) > 3) out.add('head', name, Math.round(above) + ' px above the name and ' + Math.round(below) + ' px below its line');
      if (between >= Math.min(above, below)) out.add('head', words, 'stands ' + Math.round(between) + ' px under its name, no closer than the border');
    });
    /* A column of numbers stands in the middle, and the name of every column stands like its cells (DT63). On a phone a row is a block, so there is nothing to compare. */
    document.querySelectorAll('.uix-table table').forEach(function (table) {
      var head = table.tHead && table.tHead.getClientRects().length && window.innerWidth > 820 ? table.tHead.rows[0] : null;
      Array.prototype.forEach.call(head ? head.cells : [], function (name, at) {
        var cells = Array.prototype.map.call(table.tBodies[0].rows, function (row) { return row.cells[at]; }).filter(Boolean), side = getComputedStyle(name).textAlign;
        if (at && cells.length && name.getClientRects().length && cells.every(function (one) { return !one.textContent.trim() && !one.querySelector('svg,img,input,button,[class]'); })) out.add('column', name, 'this column is empty in every row, leave it out');
        else if (cells.some(function (one) { return getComputedStyle(one).textAlign !== side; })) out.add('column', name, 'the name of this column stands at another side than its cells');
        else if (side !== 'center' && cells.length && cells.every(function (one) { return /^[\d.,:%\u2013-]+$/.test(one.textContent.trim()); })) out.add('column', name, 'a column of numbers that does not stand in the middle');
      });
    });
    /* What a cell holds stays in the cell: wider than its column, it covers its neighbour (LK13). */
    document.querySelectorAll('.uix-ui table :is(th,td)').forEach(function (one) {
      var room = one.getBoundingClientRect(), wide = room.width > 2 ? Array.prototype.filter.call(one.children, function (kid) { var is = kid.getBoundingClientRect(); return is.left < room.left - 1 || is.right > room.right + 1; })[0] : null;
      if (wide) out.add('column', wide, 'is wider than its cell and covers the one beside it');
    });
    /* All figures stand on one line, and no word of one is beside or above its figure. */
    var first = null;
    box.querySelectorAll('.uix-head-n li').forEach(function (one) {
      var figure = one.querySelector('b').getBoundingClientRect(), words = one.querySelector('span').getBoundingClientRect();
      if (first === null) first = figure.top;
      if (Math.abs(figure.top - first) > 1) out.add('head', one, 'this figure is ' + Math.round(Math.abs(figure.top - first)) + ' px off the line of the others');
      if (words.top < figure.bottom - 1) out.add('head', one, 'the words of this figure do not start below it');
    });
  }
  /* "All" with one or two others is a choice of one (BD40). A longer row stays one line with its count and X outside the moving part (BD53),
     and has the switch between one and several (BD54). No choice has a circle drawn beside its words. */
  function choices(out) {
    document.querySelectorAll('.uix-chips').forEach(function (row) {
      var run = row.querySelector('.uix-run'), all = row.querySelectorAll('.uix-run > button'), on = row.querySelectorAll('[aria-checked="true"]');
      if (row.closest('[hidden]') || !row.getBoundingClientRect().width) return;
      if (!run) { out.add('choice', row, 'a row of choices that is not on the one-line rail'); return; }
      if (!all.length) return;
      var radio = row.getAttribute('role') === 'radiogroup', top = all[0].getBoundingClientRect().top, more = run.scrollWidth - run.clientWidth > 2;
      if (all.length <= 3 && !radio) out.add('choice', row, all.length + ' choices work as check boxes, they need to work as a radio');
      if (radio && on.length !== 1) out.add('choice', row, on.length + ' of the choices of one are chosen');
      var lit = Array.prototype.filter.call(all, function (one) { return one.matches('[aria-checked="true"],[aria-pressed="true"]'); });
      if (!lit.length || (lit.length > 1 && lit.indexOf(all[0]) !== -1)) out.add('choice', row, lit.length ? '"All" is chosen together with others' : 'nothing is chosen, not even "All"');
      /* The filters of a section stand in the line of its title, never on it (BD58). */
      var head = row.closest('.uix-sec > header'), name = head && head.querySelector('h2 button,h2');
      if (name) { var a = name.getBoundingClientRect(), b = row.getBoundingClientRect(); if (a.left < b.right - 1 && b.left < a.right - 1) out.add('choice', row, 'stands on the title of its section'); }
      /* Held under the header too: the frame with its name is whole, and has the same room above and below (BD58). */
      if (head && head.parentElement.hasAttribute('data-stuck') && head.parentElement.hasAttribute('data-open')) {
        var label = row.querySelector(':scope > em'), line = head.getBoundingClientRect(), up = (label || row).getBoundingClientRect().top - line.top, down = line.bottom - 2 - row.getBoundingClientRect().bottom;
        if (up < 6 || down < 6 || Math.abs(up - down) > 4) out.add('head', row, 'held under the header it has ' + Math.round(up) + ' px above and ' + Math.round(down) + ' px below');
      }
      if (all.length > 3 && !row.querySelector('.uix-way')) out.add('choice', row, 'no switch between one choice and several');
      if (Array.prototype.some.call(all, function (one) { return Math.abs(one.getBoundingClientRect().top - top) > 1; })) out.add('choice', row, 'the choices stand on more than one line');
      if (more && !row.querySelector('.uix-past:not([hidden])')) out.add('choice', row, 'choices are hidden and nothing says how many');
      /* What shows only after a choice keeps no room before it, and the row ends where its choices end (BD53). */
      var count = row.querySelector(':scope > p'), way = row.querySelector(':scope > .uix-way'), circle = row.querySelector('[data-past="after"]:not([hidden])');
      if (count && count.hasAttribute('data-off') && count.getBoundingClientRect().width) out.add('choice', count, 'keeps ' + Math.round(count.getBoundingClientRect().width) + ' px for something that is not shown');
      if (row.hasAttribute('data-full') && Math.abs(row.parentElement.clientWidth - row.getBoundingClientRect().width) > 30 && getComputedStyle(row.parentElement).display === 'block') out.add('choice', row, 'choices are hidden, and the row is not as wide as the page');
      if (way && way.getBoundingClientRect().width && Math.abs(run.scrollLeft) < 2) {
        var from = (circle || all[all.length - 1]).getBoundingClientRect(), to = (count && count.getBoundingClientRect().width ? count : way).getBoundingClientRect(), empty = Math.max(to.left - from.right, from.left - to.right);
        if (empty > 30 && !row.hasAttribute('data-full')) out.add('choice', row, Math.round(empty) + ' px stand empty before the end of the row');
      }
      Array.prototype.forEach.call(row.querySelectorAll(':scope > p:not([hidden]),:scope > .uix-way'), function (end) {
        var box = end.getBoundingClientRect(), edge = row.getBoundingClientRect();
        /* On a phone the count and the other switch are put away. */
        if (!box.width) return;
        if (box.left < edge.left - 1 || box.right > edge.right + 1 || Math.abs(box.top + box.height / 2 - edge.top - edge.height / 2) > 4) out.add('choice', end, 'the end of the row left its place');
      });
    });
  }
  /* One bar over every device: one height, one width and one middle with its device, and no name cut (BD55). */
  function devices(out) {
    var first = null;
    document.querySelectorAll('.uix-devbar').forEach(function (bar) {
      var box = bar.getBoundingClientRect(), body = bar.closest('.dev').querySelector('.uix-body-of').getBoundingClientRect(), name = bar.querySelector('b'), room = bar.querySelector('.uix-pick');
      if (!box.width) return;
      if (!first) first = box;
      if (Math.abs(box.width - first.width) > 1 || Math.abs(box.height - first.height) > 1) out.add('device', bar, 'is ' + Math.round(box.width) + ' x ' + Math.round(box.height) + ' px and the first one is ' + Math.round(first.width) + ' x ' + Math.round(first.height));
      if (Math.abs(box.left + box.right - body.left - body.right) > 6) out.add('device', bar, 'does not stand over the middle of its device');
      if (name.scrollWidth > room.clientWidth) out.add('device', name, 'the name of the device does not fit');
    });
  }
  /* What a button opens stands on the side of that button, and stays where the button stays (NV36). A part as wide as most of the window has no side. */
  function sides(nodes, out) {
    var page = window.innerWidth;
    nodes.forEach(function (node) {
      var id = node.getAttribute('aria-expanded') === 'true' && node.getAttribute('aria-controls'), part = id && document.getElementById(id.split(' ')[0]);
      if (!part || !/^(fixed|absolute)$/.test(getComputedStyle(part).position)) return;
      var a = node.getBoundingClientRect(), b = part.getBoundingClientRect(), stays = function (one) { for (; one && one.nodeType === 1; one = one.parentElement) if (/^(fixed|sticky)$/.test(getComputedStyle(one).position)) return true; return false; };
      if (b.width && stays(node) && !stays(part)) out.add('side', part, 'scrolls away while its button stays: ' + path(node));
      if (!b.width || b.width > page * 0.6 || Math.min(a.right, b.right) > Math.max(a.left, b.left)) return;
      if ((a.left + a.right < page) !== (b.left + b.right < page)) out.add('side', part, 'opens at the other side of the page than its button ' + path(node));
    });
  }
  /* Parts of one kind in one row have one width and one top (LK15). Tables have their own columns. */
  function evenOf(nodes, styleOf, out) {
    nodes.forEach(function (node) {
      if (styleOf(node).display !== 'grid' || node.children.length < 2) return;
      var all = Array.prototype.filter.call(node.children, function (one) { return one.getBoundingClientRect().width && !/absolute|fixed/.test(styleOf(one).position); }), kind = all[0] && all[0].className;
      if (all.length < 2 || !kind || typeof kind !== 'string' || all.some(function (one) { return one.className !== kind || styleOf(one).borderTopWidth === '0px' || styleOf(one).gridColumnEnd !== 'auto'; })) return;
      var first = all[0].getBoundingClientRect();
      var odd = all.filter(function (one) { return Math.abs(one.getBoundingClientRect().width - first.width) > SPARE; })[0];
      if (odd && styleOf(node).justifyItems !== 'start') out.add('uneven', odd, 'is ' + Math.round(odd.getBoundingClientRect().width) + ' px wide and the first of its kind is ' + Math.round(first.width));
    });
  }
  function pageOf(nodes, styleOf, out) {
    nodes = nodes.filter(function (node) { return !within(node, '.uix-paper,.stage,.uix-vh'); });
    var texts = nodes.filter(function (node) { return ownText(node) && !hiddenText(node, styleOf(node)); }), filled = [];
    texts.forEach(function (node) {
      var size = parseFloat(styleOf(node).fontSize);
      if (size < SMALLEST) out.add('small', node, 'text of ' + size + ' px, the smallest is ' + SMALLEST);
      rows(node).forEach(function (box) { filled.push({ node: node, left: box.left, right: box.right }); });
    });
    nodes.forEach(function (node) {
      var style = styleOf(node);
      if (!node.matches('img,svg,canvas,video,iframe,input,hr,td,th,[data-picture],[aria-expanded]') && style.backgroundImage === 'none' && (node.children.length || style.borderTopWidth === '0px')) return;
      var box = node.getBoundingClientRect();
      filled.push({ node: node, left: box.left, right: box.right });
    });
    /* What stands on the stage is measured by itself, and here it only counts as a place that is used. */
    document.querySelectorAll('.stage').forEach(function (stage) { var box = stage.getBoundingClientRect(); if (box.height) filled.push({ node: stage, left: box.left, right: box.right }); });
    headings(nodes, out);
    covered(texts.filter(function (node) { return !floats(node, styleOf) && !within(node, 'svg,.uix-past,.uix-pins,.uix-spot'); }), out);
    emptySide(nodes, filled, styleOf, out);
    oneSided(nodes, styleOf, out);
    evenOf(nodes, styleOf, out);
    barOf(out);
    oneRow(out);
    stuck(texts, styleOf, out);
    blank(nodes, styleOf, out);
    seams(out);
    apart(nodes, styleOf, out);
    seat(out);
    room(out);
    holes(out);
    places(out);
    choices(out);
    devices(out);
    heading(out);
    var heads = document.querySelectorAll('h1');
    if (heads.length !== 1) out.add('order', heads[1] || document.body, 'the page has ' + heads.length + ' main headings, it needs one');
  }

  /* A common word split over two lines without a hyphen: the box is too narrow for its words. */
  function broken(node, style, out) {
    if (!/anywhere|break-word/.test(style.overflowWrap + style.wordBreak) || rows(node).length < 2 || within(node, 'code,pre,[data-fixed]')) return;
    Array.prototype.some.call(node.childNodes, function (child) {
      if (child.nodeType !== 3) return false;
      var find = /[A-Za-z\u00C0-\u024F\u0620-\u06FF]{2,16}/g, word, range = document.createRange();
      while ((word = find.exec(child.nodeValue))) {
        if (/\S/.test(child.nodeValue.charAt(word.index - 1) + child.nodeValue.charAt(find.lastIndex)) && /[\w@/._-]/.test(child.nodeValue.charAt(word.index - 1) + child.nodeValue.charAt(find.lastIndex))) continue;
        range.setStart(child, word.index); range.setEnd(child, find.lastIndex);
        var tops = Array.prototype.map.call(range.getClientRects(), function (box) { return box.top; });
        if (Math.max.apply(null, tops) - Math.min.apply(null, tops) > 4) { out.add('cut', node, 'the word "' + word[0] + '" is split over two lines'); return true; }
      }
      return false;
    });
  }

  /* SP5: a soft shadow fades out. It is reported where a box around it, or the cut shape of the thing itself, ends it at a line that can be seen.
     A thing that fills its box to the edge shows no shadow there, and the edge of the screen ends everything. */
  var SEEN = 0.02;
  function shadowsOf(style) {
    var out = [], find, hit;
    [[style.boxShadow, /((?:rgba?|color|oklch|oklab|lab|lch)\([^)]*\)) (-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px (-?[\d.]+)px( inset)?/g, 2],
      [style.filter, /drop-shadow\(((?:rgba?|color|oklch|oklab|lab|lch)\([^)]*\)) (-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px/g, 1]].forEach(function (kind) {
      find = kind[1];
      while ((hit = find.exec(kind[0]))) {
        var ink = colour(hit[1]), soft = Number(hit[4]) / kind[2];
        if (!hit[6] && soft > 0) out.push({ x: Number(hit[2]), y: Number(hit[3]), soft: soft, wide: Number(hit[5] || 0), ink: ink ? (ink.length > 3 ? ink[3] : 1) : 0, box: kind[2] === 2 });
      }
    });
    return out;
  }
  function shade(node, style, styleOf, out) {
    if (style.boxShadow === 'none' && style.filter.indexOf('drop-shadow') === -1) return;
    var list = shadowsOf(style), box = node.getBoundingClientRect(), place = style.position, one, own, clip, sides;
    if (!list.length) return;
    if (style.clipPath !== 'none' && list.some(function (one) { return one.box && one.ink > SEEN; })) { out.add('shadow', node, 'its own cut shape takes the shadow away: put the shadow on the box around it'); return; }
    for (one = parentOf(node); one && one !== document.body && one !== document.documentElement && place !== 'fixed'; one = parentOf(one)) {
      own = styleOf(one);
      if (place === 'absolute' && own.position === 'static') continue;
      place = own.position;
      if (own.overflowX === 'visible' && own.overflowY === 'visible') continue;
      clip = one.getBoundingClientRect();
      sides = [
        ['left', box.left - clip.left - one.clientLeft, -1, 0, own.overflowX, one.scrollWidth > one.clientWidth + 1, clip.left <= 1],
        ['right', clip.left + one.clientLeft + one.clientWidth - box.right, 1, 0, own.overflowX, one.scrollWidth > one.clientWidth + 1, clip.right >= document.documentElement.clientWidth - 1],
        ['top', box.top - clip.top - one.clientTop, 0, -1, own.overflowY, one.scrollHeight > one.clientHeight + 1, false],
        ['bottom', clip.top + one.clientTop + one.clientHeight - box.bottom, 0, 1, own.overflowY, one.scrollHeight > one.clientHeight + 1, false]
      ].filter(function (side) {
        return side[1] >= 1 && side[4] !== 'visible' && !(side[5] && !cuts(side[4])) && !side[6] && list.some(function (one) {
          var past = side[1] - one.wide - one.x * side[2] - one.y * side[3];
          return one.ink / (1 + Math.exp(1.7 * past / one.soft)) > SEEN;
        });
      });
      if (sides.length) { out.add('shadow', node, 'its shadow ends at a line, ' + sides.map(function (side) { return Math.round(side[1]) + ' px at the ' + side[0]; }).join(', ') + ', because ' + path(one) + ' cuts what reaches outside it'); return; }
    }
  }

  /* LK8: what is chosen looks the same in every row of choices: not a solid fill in one and a light tint in another. */
  function picked(nodes, styleOf, out) {
    var full = null, light = null;
    nodes.forEach(function (node) {
      if (!node.matches('button[aria-pressed="true"],[role="radio"][aria-checked="true"],[role="tab"][aria-selected="true"]') || !/\S{2}/.test(node.textContent)) return;
      var own = colour(styleOf(node).backgroundColor), one = parentOf(node), behind = null;
      while (one && !behind) { var ground = colour(styleOf(one).backgroundColor); if (ground[3] === 1) behind = ground; one = parentOf(one); }
      if (own[3] < 0.05 || styleOf(node).backgroundImage !== 'none') return;
      var far = ratio(over(own, behind || [255, 255, 255], own[3]), behind || [255, 255, 255]);
      if (far >= 3 && !full) full = node;
      if (far < 1.6 && far > 1.02 && !light) light = node;
    });
    if (full && light) out.add('chosen', full, 'what is chosen here is a solid fill, and a light tint in ' + path(light) + ': one look for both');
  }

  /* LY36: one page, one scroll. An area that scrolls up and down inside a page that does the same hides its own title and its inner space.
     What floats (a menu, a dialog), code, and an area marked data-scroll-y="ok" because its content needs it, such as a map, may. */
  function nested(nodes, styleOf, out) {
    if (document.documentElement.scrollHeight <= window.innerHeight + 1) return;
    nodes.forEach(function (node) {
      if (!/auto|scroll/.test(styleOf(node).overflowY) || node.clientHeight < 2 || node.scrollHeight <= node.clientHeight + 1 || node === document.body || node === document.documentElement) return;
      if (within(node, 'textarea,select,pre,code,dialog,[role="dialog"],[role="menu"],[role="listbox"],[role="tree"],[data-scroll-y="ok"]')) return;
      if (chain(node).some(function (one) { return /fixed|absolute/.test(styleOf(one).position); })) return;
      out.add('nest', node, 'scrolls inside a page that scrolls: ' + node.scrollHeight + ' px in ' + node.clientHeight + '. Let the page hold it, or write data-scroll-y="ok" if its content needs it');
    });
  }

  /* A value that the code never turned into words. */
  function codeWord(node, out) {
    var found = /\[object \w+\]|<\/?(?:span|div|bdi|b|a|p|svg)\b|\b(?:data|aria)-[a-z]+=|(?:^|\s)(?:undefined|null|NaN)(?=$|[\s,.%])/.exec(Array.prototype.map.call(node.childNodes, function (one) { return one.nodeType === 3 ? one.nodeValue : ''; }).join(' '));
    if (found && !within(node, 'code,pre,[data-fixed],input,textarea')) out.add('draw', node, 'shows "' + found[0].trim() + '", a value of the code and not a text');
  }

  /* ---------------------------------------------------------------- run */

  /* A bar that is fixed at the bottom needs its own height free at the end of the page. Without it the last lines stay behind it, however far one scrolls. */
  function under(nodes, styleOf, out) {
    var fixed = function (node) { return chain(node).some(function (one) { return styleOf(one).position === 'fixed'; }); };
    var bars = nodes.filter(function (node) {
      var box = node.getBoundingClientRect();
      return styleOf(node).position === 'fixed' && box.width > window.innerWidth / 2 && box.height < window.innerHeight / 2 && window.innerHeight - box.bottom < 40 && box.top > window.innerHeight / 2;
    });
    if (!bars.length) return;
    var top = Math.min.apply(null, bars.map(function (one) { return one.getBoundingClientRect().top; })), left = document.scrollingElement.scrollHeight - window.innerHeight - window.scrollY, last = null;
    nodes.forEach(function (node) {
      if (!ownText(node) && !node.matches(CONTROLS) || fixed(node)) return;
      var low = node.getBoundingClientRect().bottom - left;
      if (!last || low > last.low) last = { node: node, low: low };
    });
    if (last && last.low > top + 4) out.add('cut', last.node, 'the bar at the bottom hides ' + Math.round(last.low - top) + ' px of it, also at the end of the scroll');
  }
  function measure(ctx, board) {
    var issues = [], styles = new Map(), seen = new Set(), edges = pageBox();
    var out = { unmeasured: 0, add: function (kind, node, msg) { if (issues.length < MAX_ISSUES) issues.push({ kind: kind, sel: path(node), msg: msg }); } };
    var styleOf = function (node) {
      var style = styles.get(node);
      if (!style) { style = getComputedStyle(node); styles.set(node, style); }
      return style;
    };
    var offPage = [], drawn = [];
    everything(document.body, []).forEach(function (node) {
      if (node.closest('.uix-fail,[data-review],[data-uix-skip]') || node.closest('svg') && node.localName !== 'svg') return;
      var style = styleOf(node);
      if (!shown(node, style)) return;
      drawn.push(node);
      if (node.matches(CONTROLS)) {
        touch(node, style, ctx, out);
        if (!within(node, '[aria-hidden="true"],[inert]') && !named(node)) out.add('name', node, 'a control without a name');
      }
      /* Words kept for a screen reader only, also deep inside the box that hides them, are not looked at. */
      if (ownText(node) && !chain(node).slice(1).some(function (one) { return hiddenText(one, styleOf(one)); })) {
        cutText(node, styleOf, seen, out);
        contrast(node, style, styleOf, out);
        codeWord(node, out);
        broken(node, style, out);
      }
      if (ctx.device.safe && (ownText(node) || node.matches(CONTROLS)) && !hiddenText(node, style)) system(node, node.getBoundingClientRect(), floats(node, styleOf), ctx, out);
      sideways(node, style, out);
      picture(node, style, out);
      shade(node, style, styleOf, out);
      if (!offPage.some(function (one) { return one.contains(node); }) && outside(node, styleOf, edges)) {
        offPage.push(node);
        out.add('cut', node, 'reaches outside the page');
      }
    });
    typing(drawn, ctx, out);
    sides(drawn, out);
    picked(drawn, styleOf, out);
    nested(drawn, styleOf, out);
    if (!board) under(drawn, styleOf, out);
    var page = document.scrollingElement;
    if (page.scrollWidth > page.clientWidth + 1 && document.body.getAttribute('data-scroll-x') !== 'ok') {
      issues.push({ kind: 'scroll', sel: 'html', msg: 'the page scrolls sideways: ' + page.scrollWidth + ' px in ' + page.clientWidth });
    }
    if (board) pageOf(drawn, styleOf, out);
    return { issues: issues, unmeasured: out.unmeasured, look: board ? '' : lookOf(drawn, styleOf) };
  }
  /* What a reader sees of this view, as one short number: two states with the same number look the same. */
  function lookOf(nodes, styleOf) {
    var sum = 5381, text = nodes.map(function (node) {
      var box = node.getBoundingClientRect(), style = styleOf(node);
      var words = Array.prototype.map.call(node.childNodes, function (one) { return one.nodeType === 3 ? one.nodeValue.trim() : ''; }).join('');
      return [node.localName, Math.round(box.left), Math.round(box.top), Math.round(box.width), Math.round(box.height), words, node.value || '', style.color, style.backgroundColor, style.opacity].join();
    }).join(';');
    for (var at = 0; at < text.length; at += 1) sum = (sum * 33 + text.charCodeAt(at)) % 4294967296;
    return sum.toString(36);
  }
  function run(job) {
    var ctx = job.ctx, found = measure(ctx, Boolean(document.querySelector('.uix-fluid'))), issues = found.issues;
    if (job.problem) issues.unshift({ kind: 'draw', sel: 'body', msg: 'the frame could not be drawn: ' + job.problem });
    job.send({ type: 'check', device: ctx.device.id, turn: job.turn, result: { device: ctx.device.id, lang: ctx.lang, theme: ctx.theme,
      screen: ctx.screen, state: ctx.state, role: ctx.role, data: ctx.variant, text: ctx.text, issues: issues, unmeasured: found.unmeasured, look: found.look } });
  }
  function schedule(job) {
    clearTimeout(timer);
    var fonts = document.fonts && document.fonts.status !== 'loaded' ? document.fonts.ready : Promise.resolve();
    fonts.then(function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        try { run(job); } catch (error) {
          console.error(error);
          job.send({ type: 'check', device: job.ctx.device.id, turn: job.turn, result: { device: job.ctx.device.id, lang: job.ctx.lang, theme: job.ctx.theme,
            screen: job.ctx.screen, state: job.ctx.state, role: job.ctx.role, data: job.ctx.variant, text: job.ctx.text,
            issues: [{ kind: 'draw', sel: 'body', msg: 'the self-check stopped: ' + error.message }], unmeasured: 0 } });
        }
      }, job.fast ? 0 : 200);
    });
  }

  window.UIXCHECK = { schedule: schedule, measure: measure };
})();
