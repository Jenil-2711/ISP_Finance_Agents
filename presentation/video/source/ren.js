const {chromium}=require('playwright');const fs=require('fs');const [,,out,a,b,step,mod,rem]=process.argv;
(async()=>{const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await br.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log(m.text()));
 await p.goto('http://127.0.0.1:8200/film.html');await p.waitForFunction('window.ready',null,{timeout:60000});fs.mkdirSync(out,{recursive:true});
 for(let i=+a;i<+b;i+=+step){if(mod&&Math.floor((i-a)/step)%mod!=rem)continue;const f=`${out}/${String(i).padStart(5,'0')}.jpg`;await p.evaluate(t=>seek(t),i/30);await p.screenshot({path:f,type:'jpeg',quality:96})}
 await br.close()})()
