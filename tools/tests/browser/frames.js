// Runs the self-check of the frames on every state, device and language of the page boards. node frames.js <dist folder> [part of a file name]
const {chromium}=require('playwright');(async()=>{const fs=require('fs');const D=process.argv[2]+'/';const b=await chromium.launch();const seen={};
for(const f of fs.readdirSync(D).filter(f=>/html$/.test(f)&&!/^(shared--|start--|index)/.test(f)&&(!process.argv[3]||f.includes(process.argv[3])))){
const c=await b.newContext({viewport:{width:1700,height:1000}});const p=await c.newPage();p.on('pageerror',e=>console.log(f,e.message));await p.goto('file://'+D+f);await p.waitForTimeout(900);
const keys=await p.evaluate(()=>{const o={};document.querySelectorAll('#wb [data-k][data-v]').forEach(n=>{(o[n.dataset.k]=o[n.dataset.k]||[]).push(n.dataset.v)});return o});
const press=async(k,v)=>{const q=p.locator(`#wb [data-k="${k}"][data-v="${v}"]`);if(await q.count())await q.first().evaluate(n=>n.click());};
const devs=(keys.dev||['']).filter(d=>d!=='all');const scrs=keys.scr||[''];
const look=async tag=>{await p.waitForTimeout(450);for(const fr of p.frames().slice(1)){const r=await fr.evaluate(()=>window.UIXCHECK?UIXCHECK.measure({device:{touch:innerWidth<900,touchMin:44}}).issues:[]).catch(()=>[]);for(const i of r){const k=f+' | '+i.kind+' | '+i.sel.slice(-90)+' | '+i.msg;(seen[k]=seen[k]||[]).push(tag)}}};
for(const d of devs){if(d)await press('dev',d);for(const lang of keys.lang||['']){await press('lang',lang);for(const s of scrs){if(s)await press('scr',s);
 const sts=await p.evaluate(()=>[...document.querySelectorAll('#wb [data-k="st"][data-v]')].filter(n=>n.offsetWidth).map(n=>n.dataset.v));
 for(const st of sts){await press('st',st);await look([d,lang,s,st].join('/'))}if(sts[0])await press('st',sts[0]);
 for(const [k,vs] of Object.entries(keys).filter(([k])=>k.startsWith('ax:'))){for(const v of vs){await press(k,v);await look([d,lang,s,k,v].join('/'))}await press(k,vs[0])}}}}
await c.close()}
for(const [k,t] of Object.entries(seen).sort((a,b)=>b[1].length-a[1].length))console.log(t.length,k,'::',t.slice(0,3).join(' '));console.log('done');await b.close()})()
