import { chromium } from '/home/agustin/.t3/worktrees/catan-online/feat-expansion-horizont-47b1f5000e04da90/frontend/node_modules/@playwright/test/index.mjs'
const b=await chromium.launch({args:['--no-sandbox']}); const p=await b.newPage({viewport:{width:900,height:600}})
const t0=Date.now(); let n=0,last='',slow=[]
p.on('console',m=>['error','warning'].includes(m.type())&&console.log('C',m.text().slice(0,250))); p.on('pageerror',e=>console.log('ERR',e.message.slice(0,250)))
const open=new Set();p.on('request',r=>open.add(r.url()));p.on('requestfinished',r=>open.delete(r.url()));p.on('requestfinished',r=>{n++;last=r.url()}); p.on('requestfailed',r=>console.log('FAIL',r.url().slice(-90),r.failure()?.errorText))
const r=await p.goto('http://localhost:3417/dev/partida',{waitUntil:'commit',timeout:60000}); console.log(r.status())
for(let i=0;i<5;i++){await p.waitForTimeout(6000);const f=await p.locator('#script').count();console.log((Date.now()-t0)/1000,'requests',n,'field',f,last.slice(-60));if(f)break}
console.log('OPEN',[...open].slice(0,12).join('\n'));await p.screenshot({path:'/tmp/voyages-look/panels/dbg.png'}); await b.close()
