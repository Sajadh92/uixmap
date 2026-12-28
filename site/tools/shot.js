/* node shot.js <style|base> <group> <en|ar> <light|dark> <width> <out.png> [dist] : a picture of one group, and what is wrong in it */
// Playwright: installed here, or named in PLAYWRIGHT, or left by npx on this computer.
const {chromium}=(()=>{const fs=require('fs'),path=require('path'),npx=path.join(require('os').homedir(),'.npm/_npx');
for(const at of [process.env.PLAYWRIGHT,'playwright',...(fs.existsSync(npx)?fs.readdirSync(npx).map(d=>path.join(npx,d,'node_modules/playwright')):[])])try{if(at)return require(at)}catch{}
throw Error('Install playwright, or name its folder in PLAYWRIGHT')})();
(async()=>{const [,,style,group,lang='en',mode='light',width='1200',out,dist]=process.argv;
const b=await chromium.launch({channel:'chrome'}),p=await b.newPage({viewport:{width:+width,height:900}});
p.on('pageerror',e=>console.log('ERROR',e.message));p.on('console',m=>m.type()==='error'&&!/net::|Failed to load/.test(m.text())&&console.log('CONSOLE',m.text()));
await p.goto('file://'+(dist||require('path').join(__dirname,'../dist'))+`/index.html#bare&style=${style}&group=${group}&lang=${lang}&mode=${mode}`);
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(700);
for(const l of await p.evaluate(()=>{const o=[];document.querySelectorAll('[data-item]').forEach(c=>{const r=c.getBoundingClientRect(),id=c.dataset.item;
if(c.scrollWidth>c.clientWidth+1)o.push('WIDE '+id+' '+c.scrollWidth+'>'+c.clientWidth);
c.querySelectorAll('button,a,input:not([type=hidden]),select,textarea').forEach(e=>{const n=(e.getAttribute('aria-label')||e.getAttribute('aria-labelledby')||e.textContent||(e.labels&&[...e.labels].map(l=>l.textContent).join(''))||e.title||'').trim();if(!n)o.push('NO NAME '+id+' '+e.outerHTML.slice(0,90));
const q=e.getBoundingClientRect();if(q.width&&(q.right>r.right+2||q.left<r.left-2)&&!e.closest('[data-scroll]'))o.push('OUTSIDE '+id+' '+e.outerHTML.slice(0,70))})});return [...new Set(o)].slice(0,40)}))console.log(l);
if(out)await p.screenshot({path:out,fullPage:true});await b.close()})().catch(e=>{console.error(e.message);process.exit(1)});
