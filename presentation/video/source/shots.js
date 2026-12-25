const {chromium}=require('playwright');const B='http://127.0.0.1:8124';
const api=async(p,b)=>{const r=await fetch(B+p,b?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(b)}:{});const d=await r.json();if(!r.ok)throw Error(p+JSON.stringify(d));return d};
(async()=>{
 const cs=(await api('/data/cases.json')).cases;const ids={};
 for(const k of ['DC01','DC02','DC04','DC05']){const c=cs.find(x=>x.id===k),g=c.person_gives||{};if(g.investment_return_pct)await api('/api/facts/investment-return',{borrower_id:c.borrower_id,annual_return_pct:g.investment_return_pct,return_basis:g.return_basis});
  ids[k]=(await api('/api/events',c.event)).case_id;for(let i=0;i<60;i++){const d=await api('/api/cases/'+ids[k]);if(!d.running)break;await new Promise(r=>setTimeout(r,250))}}
 require('fs').writeFileSync('ids.json',JSON.stringify(ids));console.log(ids);
 const b=await chromium.launch();const ctx=await b.newContext({viewport:{width:1280,height:720}});
 await ctx.addInitScript(()=>{sessionStorage.setItem('lp.preview','1');sessionStorage.setItem('lp.introSeen','1')});
 const V={home:'#/',port:'#/portfolio/B0005',loan:'#/loan/LN00005',ref1:'#/refinance/'+ids.DC01,ref2:'#/refinance/'+ids.DC02,scen4:'#/scenarios/'+ids.DC04,scen5:'#/scenarios/'+ids.DC05,exp1:'#/explanation/'+ids.DC01,app1:'#/approval/'+ids.DC01,trace5:'#/trace/'+ids.DC05,trust:'#/trust',how:'#/how',rules:'#/rules/LN00001',tryit:'#/try',upload:'#/upload'};
 await Promise.all(Object.entries(V).map(async([n,h])=>{const p=await ctx.newPage();await p.goto(B+'/'+h);await p.waitForSelector('#splash',{state:'detached',timeout:30000});await p.waitForTimeout(2500);await p.screenshot({path:`shots/${n}.png`,fullPage:n!=='home'});require('fs').writeFileSync(`shots/${n}.txt`,await p.locator('#main').innerText())}));
 await b.close()})().catch(e=>{console.error(e);process.exit(1)})
