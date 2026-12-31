// node voy-look.mjs "N:SILVER:W:H:NAME:STEP>STEP" ...   pictures of contracts/examples/engine/View/voyages_N on the game screen
import { chromium } from '/home/agustin/.t3/worktrees/catan-online/feat-expansion-horizont-47b1f5000e04da90/frontend/node_modules/@playwright/test/index.mjs'
import { readFileSync } from 'node:fs'
const C='/home/agustin/.t3/worktrees/catan-online/feat-expansion-horizont-47b1f5000e04da90/contracts/examples/'
const read=p=>JSON.parse(readFileSync(C+p+'.json','utf8'))
const s=read('socket/ServerMessage/seat_snapshot')
const b=await chromium.launch({args:['--no-sandbox']})
const c=await b.newContext()
await Promise.all(process.argv.slice(2).map(async one=>{
  const [n,silver,w,h,name,click]=one.split(':')
  const view=JSON.parse(readFileSync('/tmp/voyages-look/views/voyages_'+n+'.json','utf8')); if(silver!=='-'){if(+silver<50)view.public.expansion.game.players[view.seat].silver=+silver;else view.own.resources={wood:3,brick:3,wool:3,wheat:3,ore:3},view.public.players[view.seat].resource_cards=15}
  if(name.includes('villages')){const x=view.public.board.hexes;x[35]={type:'village',people:'nerevi',wants:'wheat'};x[37]={type:'village',people:'veluma',wants:'wheat'}}
  const m={...s,view,players:s.players.slice(0,view.public.players.length),clocks:{...s.clocks,seats:[]},recent:[]}
  const script=[{type:'token',token:'one'},{type:'follow',target:{type:'game',game_id:s.game_id}},{type:'opened'},{type:'message',message:read('socket/ServerMessage/welcome')},{type:'message',message:m}]
  const p=await c.newPage(); await p.setViewportSize({width:+w,height:+h}); p.on('pageerror',e=>console.log(name,'ERR',e.message.slice(0,300)))
  try{
    await p.goto('http://localhost:3417/dev/partida',{waitUntil:'commit',timeout:60000})
    await p.locator('#script').fill(JSON.stringify(script),{timeout:75000}); await p.getByRole('button',{name:'Ver la pantalla'}).click()
    await p.waitForTimeout(7000); for(const step of (click??'').split('>').filter(Boolean)){
      // "Construir" presses a button, "#hex-12" a place of the board.
      if(step[0]==='#') await p.locator(`[data-target="${step.slice(1)}"]`).first().dispatchEvent('click',{},{timeout:8000}); else await p.getByRole('button',{name:step}).first().click({timeout:8000})
      await p.waitForTimeout(1200)}
    if(process.env.LIST) console.log(name,JSON.stringify(await p.locator('[data-target]').evaluateAll(all=>all.map(e=>e.dataset.target+' '+(e.getAttribute('aria-label')??e.textContent)))).slice(0,900))
    console.log(name,'sent',(await p.getByTestId('sent').textContent().catch(()=>''))?.slice(-160))
  }catch(e){console.log(name,e.message.slice(0,250))}
  await p.screenshot({path:`/tmp/voyages-look/panels/${name}.png`}); console.log(name,'done')
}))
await b.close()
