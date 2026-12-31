// Run from the root: node handoff-mareas/tools/look.mjs faros flat|low|high 1440x900 [night]
// First serve a build of the frontend: ENVIRONMENT=local PORT=43117 HOST=127.0.0.1 bun run frontend/.output/server/index.mjs
// /dev/partida needs no backend. A path in place of the scenario shows a view of its own (views_of_large_tables.py).
import { createRequire } from 'node:module'
const { chromium } = createRequire(process.cwd() + '/frontend/')('@playwright/test')
import { readFileSync } from 'node:fs'
const C='contracts/examples/'
const read=p=>JSON.parse(readFileSync(C+p+'.json','utf8'))
const [n,view,size,night]=process.argv.slice(2)
const [width,height]=size.split('x').map(Number)
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
const ctx=await b.newContext({viewport:{width,height},reducedMotion:'reduce',locale:'es-419',colorScheme:night?'dark':'light'})
await ctx.addInitScript(v=>{localStorage.setItem('board-view',v);localStorage.setItem('board-view.patient','yes')},view)
const page=await ctx.newPage()
page.on('pageerror',e=>console.log('PAGE',e.message.slice(0,600)))
page.on('console',m=>['error','warning'].includes(m.type())&&console.log('LOG',m.text().slice(0,400)))
page.on('requestfailed',r=>console.log('FAILED',r.url(),r.failure()?.errorText))
const v=n.startsWith('/')?JSON.parse(readFileSync(n,'utf8')):read(`engine/View/mareas_${n}.owner`)
const m=(name,ch={})=>({type:'message',message:{...read('socket/ServerMessage/'+name),...ch}})
const s=m('seat_snapshot').message
const snap={view:v,players:v.public.players.map((p,i)=>({...s.players[i%s.players.length],seat:i,colour:p.colour})),recent:[]}
const script=[{type:'token',token:'one'},{type:'follow',target:{type:'game',game_id:s.game_id}},{type:'opened'},m('welcome'),m('seat_snapshot',snap)]
await page.goto('http://127.0.0.1:43117/dev/partida',{timeout:120000})
const area=page.locator('textarea').first(); await area.waitFor({timeout:90000})
await area.fill(JSON.stringify(script)); await page.getByRole('button').first().click()
const t0=Date.now()
if(view!=='flat') await page.locator('canvas').waitFor({timeout:240000}).catch(e=>console.log('no canvas'))
console.log('canvas after',(Date.now()-t0)/1000)
await page.getByText('Preparando').waitFor({state:'detached',timeout:200000}).catch(()=>console.log('still loading'))
await page.waitForTimeout(Number(process.env.WAIT??20000))
console.log(await page.locator('[data-view]').first().getAttribute('data-view').catch(()=>'?'))
await page.screenshot({path:`/tmp/look-mareas/${n.split('/').pop().replace('.json','')+(n.startsWith('/')?'6':'')}-${view}-${width}${night?'-night':''}.png`,timeout:200000})
console.log('done',(Date.now()-t0)/1000)
await b.close()
