const {chromium}=require('playwright');const fs=require('fs');const B='http://127.0.0.1:8124';
const api=async(p,b)=>{const r=await fetch(B+p,b?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(b)}:{});const d=await r.json();if(!r.ok)throw Error(p+JSON.stringify(d));return d};
const ids=JSON.parse(fs.readFileSync('ids.json'));const E=x=>x<0?0:x>1?1:x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const kf=(t,k)=>{if(t<=k[0][0])return k[0].slice(1);for(let i=1;i<k.length;i++)if(t<k[i][0]){const u=E((t-k[i-1][0])/(k[i][0]-k[i-1][0]));return k[i].slice(1).map((v,j)=>k[i-1][j+1]+(v-k[i-1][j+1])*u)}return k[k.length-1].slice(1)};
// scroll:[t,y] mouse:[t,x,y] click:t
const C={
 home:{h:'#/',dur:6,mouse:[[0,900,520],[1,860,470],[6,420,400]],drag:[1,5.8]},
 ref1:{h:'#/refinance/'+ids.DC01,dur:5.4,scroll:[[1.5,0],[2.4,430],[3.8,430],[4.7,980]],mouse:[[0,900,150],[1.4,420,430],[2.6,420,430],[3.6,470,330],[5,560,400]]},
 ref2:{h:'#/refinance/'+ids.DC02,dur:2.6,mouse:[[0,700,330],[1.6,330,440]]},
 scen4:{h:'#/scenarios/'+ids.DC04,dur:6.6,scroll:[[1.2,0],[2.4,800]],mouse:[[0,820,300],[1,700,470],[2.6,600,200],[3.6,470,130],[5.2,700,480]]},
 loan5:{h:'#/loan/LN00005',dur:3.6,mouse:[[0,600,130],[1.2,300,300],[2.4,870,300]]},
 scen5:{h:'#/scenarios/'+ids.DC05,dur:4.2,mouse:[[0,900,180],[1.2,900,430],[2.6,760,490]]},
 trace5:{h:'#/trace/'+ids.DC05,dur:5,scroll:[[.5,380],[4.6,1120]],mouse:[[0,900,300],[5,640,380]]},
 exp1:{h:'#/explanation/'+ids.DC01,dur:6,scroll:[[3,0],[4,400]],mouse:[[0,1000,300],[1.3,420,455],[2.6,330,488],[4.4,700,400]]},
 app1:{h:'#/approval/',dur:6.2,scroll:[[.9,0],[1.9,480]],mouse:[[0,900,200],[2,640,430],[2.9,220,0],[3.6,60,0]],click:3.9},
 trust:{h:'#/trust',dur:3.4,scroll:[[0,0],[3.4,420]],mouse:[[0,900,300],[3.4,900,340]]},
};
(async()=>{const names=process.argv.slice(2);const b=await chromium.launch();
 for(const n of names){const c=C[n];if(n==='app1'){const cs=(await api('/data/cases.json')).cases.find(x=>x.id==='DC01');const id=(await api('/api/events',cs.event)).case_id;await new Promise(r=>setTimeout(r,1500));c.h+=id}
  const ctx=await b.newContext({viewport:{width:1280,height:720},deviceScaleFactor:2});
  await ctx.addInitScript(()=>{sessionStorage.setItem('lp.preview','1');sessionStorage.setItem('lp.introSeen','1')});
  const p=await ctx.newPage();await p.clock.install();await p.goto(B+'/'+c.h);await p.waitForSelector('#splash',{state:'detached',timeout:30000});
  await p.addStyleTag({content:'#user{visibility:hidden!important}main{outline:none!important}::-webkit-scrollbar{display:none}'});
  await p.waitForTimeout(1800);const now=await p.evaluate(()=>Date.now());await p.clock.pauseAt(now+300);
  const dir=`raw/${n}`;fs.mkdirSync(dir,{recursive:true});
  let btn=null;if(n==='app1'){btn=await p.evaluate(()=>{scrollTo(0,480);const b=[...document.querySelectorAll('#main button')];const f=t=>{const r=b.find(x=>x.innerText.trim().startsWith(t)).getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2,scrollY]};const o=[f('Approve'),f('Change'),f('Reject')];scrollTo(0,0);return o});console.log('buttons',btn);
   c.mouse=[[0,900,200],[2,640,360],[2.6,btn[2][0],btn[2][1]],[3.1,btn[1][0],btn[1][1]],[3.7,btn[0][0],btn[0][1]]]}
  const N=Math.round(c.dur*30);let clicked=false,down=false;
  for(let i=0;i<N;i++){const t=i/30;
   if(c.scroll)await p.evaluate(y=>scrollTo({top:y,behavior:'instant'}),kf(t,c.scroll)[0]);
   if(c.mouse){const m=kf(t,c.mouse);await p.mouse.move(m[0],m[1])}
   if(c.drag){if(!down&&t>=c.drag[0]){await p.mouse.down();down=true}if(down&&t>=c.drag[1]){await p.mouse.up();down=false}}
   if(c.click&&!clicked&&t>=c.click){clicked=true;await p.mouse.down();await p.mouse.up();await p.waitForTimeout(700)}
   await p.clock.runFor(33);
   await p.evaluate(()=>{window.__v=(window.__v||0)+33.3333;for(const a of document.getAnimations()){if(a.__s===undefined){a.__s=window.__v-(+a.currentTime||0);a.pause()}try{a.currentTime=window.__v-a.__s;const e=a.effect.getComputedTiming().endTime;if(a.currentTime>=e)a.finish()}catch(e){}}});
   await p.screenshot({path:`${dir}/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93});}
  console.log(n,N,'done');await ctx.close()}
 await b.close()})().catch(e=>{console.error(e);process.exit(1)})
