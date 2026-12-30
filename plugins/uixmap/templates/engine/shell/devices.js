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

  window.UIXDEVICES = { kindOf: kindOf, modelsOf: modelsOf };
})();
