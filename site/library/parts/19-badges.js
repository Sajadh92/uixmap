LIB.on('badge-tag-remove', root => {
  const back = LIB.$(root, '.bg-back'), gone = [], left = () => LIB.$$(root, '.bg-tag:not([hidden])');
  LIB.$$(root, '.bg-x').forEach(x => { x.onclick = () => { const tag = x.parentElement, at = left().indexOf(tag); tag.hidden = true; gone.push(tag); back.hidden = false; (left()[Math.min(at, left().length - 1)]?.querySelector('button') || back).focus(); LIB.say(root, LIB.word(root, 'Removed: ', 'أزيل: ') + tag.textContent); }; });
  back.onclick = () => { const tag = gone.pop(); tag.hidden = false; back.hidden = !gone.length; LIB.$(tag, 'button').focus(); };
});
