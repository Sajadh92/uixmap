/* The self-check finds a cut shadow and two looks for what is chosen, and leaves a whole shadow alone (SP5, LK8), and an area that scrolls inside the page that scrolls (LY36).  node findings.js */
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:900,height:900}});
p.on('pageerror',e=>console.log('ERR',e.message));
const S='box-shadow:0 8px 24px rgba(0,0,0,.25);background:#fff;height:60px';
await p.setContent(`<html lang=en><body style="margin:0;background:#fff"><main>
<div id=A style="overflow:hidden;padding:10px;margin:30px"><div id=a style="${S}">cut all around</div></div>
<div id=B style="overflow:hidden;margin:30px"><div id=b style="${S}">flush</div></div>
<div id=C style="overflow:hidden;padding:50px;margin:30px"><div id=c style="${S}">room</div></div>
<div id=D style="overflow-x:auto;overflow-y:hidden;padding:8px 20px 4px;margin:30px;display:flex"><div id=d style="${S};flex:0 0 1200px">carousel</div></div>
<div id=e style="${S};clip-path:polygon(0 0,100% 0,100% 90%,0 100%);margin:30px">own shape</div>
<div id=N style="overflow-y:auto;height:80px;margin:30px"><p style="height:300px">inner scroll</p></div><div data-scroll-y=ok style="overflow-y:auto;height:80px;margin:30px"><p style="height:300px">a map</p></div><div style="height:900px"></div>
<div id=F style="overflow:hidden;padding:10px;margin:30px"><div id=f style="height:60px;background:#fff;filter:drop-shadow(0 4px 12px rgba(0,0,0,.3))">filter</div></div>
<div><button id=g aria-pressed=true style="min-height:44px;min-width:44px;background:#2b46e0;color:#fff">Solid one</button><button id=h aria-pressed=true style="min-height:44px;background:#e3e7fb">Tint two</button></div></main></body></html>`);
await p.addScriptTag({content:fs.readFileSync(__dirname + '/../../../plugins/uixmap/templates/engine/shell/selfcheck.js','utf8')});
const got=(await p.evaluate(()=>UIXCHECK.measure({device:{touch:true,touchMin:44}}).issues.filter(i=>/shadow|chosen|nest/.test(i.kind)).map(i=>i.kind+' '+i.sel).join()));await b.close();const want='shadow div#a,shadow div#d,shadow div#e,shadow div#f,chosen button#g,nest div#N';console.log(got===want?'ok':'found '+got+', not '+want);process.exit(got===want?0:1)})()
