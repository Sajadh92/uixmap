/* UIX-Map devices: real models with the size of their screen in CSS pixels. The size of a project device comes first when no
   model has it. Turned means width and height change places. */
(function () {
  'use strict';

  var MODELS = {
    ios: [['iPhone 18 Pro', 402, 874], ['iPhone 18 Pro Max', 440, 956], ['iPhone 17', 402, 874], ['iPhone 17 Pro Max', 440, 956], ['iPhone Air', 420, 912],
      ['iPhone 17e', 390, 844], ['iPhone 16', 393, 852], ['iPhone 16 Plus', 430, 932], ['iPhone 15', 393, 852], ['iPhone 14', 390, 844],
      ['iPhone 13 mini', 375, 812], ['iPhone SE', 375, 667]],
    android: [['Pixel 10', 412, 924], ['Pixel 10 Pro XL', 448, 997], ['Galaxy S25', 360, 780], ['Galaxy S25+', 384, 832], ['Galaxy S26 Ultra', 412, 891],
      ['Galaxy A56', 360, 780], ['Galaxy A17', 412, 892], ['Redmi Note 14 Pro', 394, 875], ['Xiaomi 15', 424, 943], ['OnePlus 13', 450, 990],
      ['Galaxy Z Flip 7', 360, 840], ['Galaxy Z Fold 7', 984, 1092]],
    tablet: [['iPad mini', 744, 1133], ['iPad 11', 820, 1180], ['iPad Pro 11', 834, 1210], ['iPad Air 13', 1024, 1366], ['iPad Pro 13', 1032, 1376],
      ['Galaxy Tab S9', 800, 1280], ['Galaxy Tab S10+', 876, 1400], ['Galaxy Tab S10 Ultra', 924, 1480]],
    desk: [['MacBook Air 13″', 1470, 956], ['MacBook Pro 14″', 1512, 982], ['MacBook Air 15″', 1710, 1107], ['MacBook Pro 16″', 1728, 1117],
      ['Windows 14″', 1280, 720], ['Windows 15.6″', 1536, 864], ['Windows 16″', 1536, 960], ['Monitor 24″', 1920, 1080], ['Monitor 27″', 2560, 1440]],
    tv: [['Samsung TV', 1920, 1080], ['LG webOS', 1920, 1080], ['Google TV', 960, 540]]
  };

  function kindOf(device) {
    var name = String(device.id + ' ' + device.label).toLowerCase();
    if (device.group === 'tv') return 'tv';
    if (device.group === 'desk') return 'desk';
    if (Math.min(device.w, device.h) >= 600) return 'tablet';
    return /ios|iphone/.test(name) ? 'ios' : 'android';
  }
  /* The models a device can be. The first one has the size that the project gives. */
  function modelsOf(device) {
    var list = MODELS[kindOf(device)].map(function (one) { return { name: one[0], w: one[1], h: one[2] }; });
    var same = list.filter(function (one) { return one.w === device.w && one.h === device.h; })[0];
    if (same) list.splice(list.indexOf(same), 1);
    return [same || { name: device.label, w: device.w, h: device.h }].concat(list);
  }

  /* ---------------------------------------------------------------- what the system and the browser keep for themselves */

  /* A phone gives the page less than its whole glass. These are the usual sizes with the bars of the browser open, the smallest
     room that a page gets. The top of an iPhone follows its model, and what stands at the top stands at both sides when it is turned. */
  var TOPS = { 'iPhone Air': 68, 'iPhone 16': 59, 'iPhone 16 Plus': 59, 'iPhone 15': 59, 'iPhone 17e': 47, 'iPhone 14': 47, 'iPhone 13 mini': 50, 'iPhone SE': 20 };
  /* Models whose camera stands in a notch, and one with a button and no line at the bottom. */
  var NOTCH = /17e|iPhone 14|13 mini/, BUTTON = /iPhone SE/;

  function roomOf(device, runs, keys) {
    var kind = kindOf(device), turned = device.w > device.h, browser = runs === 'browser', out = { top: 0, end: 0, left: 0, right: 0, bar: 0, tools: 0, keys: 0, kind: kind };
    if (kind === 'ios') {
      var top = TOPS[device.model] || 62, plain = BUTTON.test(device.model);
      out.bar = turned ? 0 : top;
      out.left = out.right = turned && !plain ? top : 0;
      out.line = plain ? 0 : turned ? 20 : 34;
      out.tools = browser ? 50 : 0;
      out.top = out.bar + (turned ? out.tools : 0);
      out.end = out.line + (turned ? 0 : out.tools);
      out.keys = keys ? (turned ? 209 : 336) : 0;
    } else if (kind === 'android' || kind === 'tablet') {
      var pad = /iPad/.test(device.model) || kind === 'tablet' && /ipad/i.test(device.label);
      out.bar = pad ? 32 : kind === 'tablet' ? 24 : turned ? 24 : 40;
      out.line = pad ? 20 : 24;
      out.tools = browser ? 56 : 0;
      out.top = out.bar + out.tools;
      out.end = out.line;
      out.left = kind === 'android' && turned ? 40 : 0;
      out.keys = !keys ? 0 : kind === 'tablet' ? (turned ? 420 : 330) : turned ? 200 : 300;
    }
    if (out.keys) out.end = out.keys;
    out.w = device.w - out.left - out.right;
    out.h = device.h - out.top - out.end;
    return out;
  }

  /* The drawing of those parts. Only numbers go in, never a word of the project. It is never mirrored, as on a real phone. */
  function n(value) { return String(Math.round(value * 10) / 10); }
  function rect(x, y, w, h, r, name) { return '<rect x="' + n(x) + '" y="' + n(y) + '" width="' + n(Math.max(0, w)) + '" height="' + n(Math.max(0, h)) + '" rx="' + r + '" class="' + name + '"/>'; }
  function dots(x, y, up) { return [-8, 0, 8].map(function (step) { return '<circle cx="' + n(x + (up ? 0 : step)) + '" cy="' + n(y + (up ? step : 0)) + '" r="2" class="f"/>'; }).join(''); }
  function signs(x, y) {
    return [4, 6.5, 9, 11.5].map(function (high, at) { return rect(x + at * 4.6, y + 11.5 - high, 3, high, 1, 'f'); }).join('') +
      '<g transform="translate(' + n(x + 25) + ',' + n(y - 1) + ')"><path d="M1 5a11 11 0 0 1 15 0M3.7 8a7 7 0 0 1 9.6 0" class="l"/><circle cx="8.5" cy="11.3" r="1.7" class="f"/></g>' +
      '<g transform="translate(' + n(x + 48) + ',' + n(y - 1) + ')"><rect x=".5" y=".5" width="24" height="12" rx="3.5" class="l"/>' + rect(2.5, 2.5, 18, 8, 2, 'f') + rect(26, 4.3, 1.6, 4.4, 0.8, 'f') + '</g>';
  }
  function clock(x, y, size) { return '<text x="' + n(x) + '" y="' + n(y) + '" font-size="' + size + '" class="f">9:41</text>'; }
  function address(x, y, w) {
    return rect(x, y, w, 40, 20, 's') + '<path transform="translate(' + n(x + 16) + ',' + n(y + 11) + ')" d="M2 8V5.500a4.500 4.500 0 0 1 9 0V8M.5 8h12v9H.5z" class="l"/>' + rect(x + 38, y + 17, Math.min(110, w - 60), 6, 3, 'm');
  }
  function keyboard(w, h, room) {
    var top = h - room.keys, line = room.line, rows = [10, 9, 9, 5], gap = 6, high = (room.keys - line - 16) / 4 - gap, out = rect(0, top, w, room.keys, 0, 'k');
    rows.forEach(function (count, row) {
      var y = top + 10 + row * (high + gap), one = (Math.min(w, 1000) - gap * 11) / 10, from = (w - count * one - (count - 1) * gap) / 2;
      for (var at = 0; at < count; at += 1) {
        if (row < 3) out += rect(from + at * (one + gap), y, one, high, 5, 'c');
      }
      if (row === 3) out += rect(gap, y, one * 2, high, 5, 'c') + rect(one * 2 + gap * 2, y, w - one * 4 - gap * 4, high, 5, 'c') + rect(w - one * 2 - gap, y, one * 2, high, 5, 'c');
    });
    return out;
  }
  function glass(device, room, behind) {
    var w = device.w, h = device.h, out = '', turned = w > h, phone = room.kind !== 'tablet', middle = w / 2;
    if (!room.kind || room.kind === 'desk' || room.kind === 'tv') return '';
    if (!behind) {
      out += rect(0, 0, w, room.top + 0.5, 0, 'a') + rect(0, h - room.end - 0.5, w, room.end + 0.5, 0, 'b') +
        (room.left ? rect(0, 0, room.left + 0.5, h, 0, 'a') : '') + (room.right ? rect(w - room.right - 0.5, 0, room.right + 0.5, h, 0, 'a') : '');
    }
    if (room.kind === 'ios') {
      if (BUTTON.test(device.model)) out += turned ? '' : clock(middle - 14, 15, 13) + '<g transform="translate(' + n(w - 62) + ',2) scale(.8)">' + signs(0, 3) + '</g>';
      else if (NOTCH.test(device.model)) out += turned ? rect(-20, h / 2 - 80, 50, 160, 20, 'h') : rect(middle - 80, -20, 160, 50, 20, 'h') + clock(28, 30, 16) + signs(w - 90, 18);
      else out += turned ? rect(14, h / 2 - 62, 37, 124, 18.5, 'h') : rect(middle - 62, 14, 124, 37, 18.5, 'h') + clock(middle / 2 - 54, 39, 17) + signs(w - middle / 2 - 27, 27);
      if (room.tools && turned) out += address(room.left + 60, 5, w - room.left - room.right - 120) + dots(w - room.right - 24, 25);
      else if (room.tools && !room.keys) {
        out += '<g class="low" transform="translate(0,' + n(h - room.end + 5) + ')">' + '<circle cx="36" cy="20" r="20" class="s"/><path d="M39 12l-8 8 8 8" class="l"/>' + address(66, 0, w - 132) + '<circle cx="' + n(w - 36) + '" cy="20" r="20" class="s"/>' + dots(w - 36, 20) + '</g>';
      }
    } else {
      out += phone && turned ? '<circle cx="20" cy="' + n(h / 2) + '" r="9" class="h"/>' : phone ? '<circle cx="' + n(middle) + '" cy="20" r="9" class="h"/>' : '';
      out += clock(room.left + 24, room.bar / 2 + 5, 14) + signs(w - 100, room.bar / 2 - 6);
      if (room.tools) out += address(room.left + 16, room.bar + 8, w - room.left - 84) + dots(w - 24, room.bar + 28, true) + rect(w - 56, room.bar + 19, 17, 17, 4, 'l');
    }
    if (room.keys) out += keyboard(w, h, room);
    if (room.line) out += '<g class="low"' + (room.keys ? ' data-keys' : '') + '>' + rect(middle - (phone ? w * 0.17 : 90), h - (room.kind === 'ios' ? 13 : 12), phone ? w * 0.34 : 180, room.kind === 'ios' ? 5 : 4, 2.5, 'f') + '</g>';
    return '<svg class="uix-glass" aria-hidden="true" focusable="false" direction="ltr" viewBox="0 0 ' + n(w) + ' ' + n(h) + '">' + out + '</svg>';
  }

  window.UIXDEVICES = { kindOf: kindOf, modelsOf: modelsOf, roomOf: roomOf, glass: glass };
})();
