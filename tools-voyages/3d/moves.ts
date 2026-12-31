import { readFileSync } from 'node:fs'
const R = '/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6'
const m = new WebAssembly.Module(readFileSync(R + '/frontend/node_modules/.engine/engine.wasm'))
const x: any = new WebAssembly.Instance(m).exports; x.__wasm_call_ctors?.()
const call = (input: object) => { const b = new TextEncoder().encode(JSON.stringify(input)); const f = x.blood_alloc(b.length, 16) >>> 0; new Uint8Array(x.memory.buffer).set(b, f); const room = 1 << 20, to = x.blood_alloc(room, 16) >>> 0; const n = Number(x.engine_legal(f, b.length, to, room)); return new TextDecoder().decode(new Uint8Array(x.memory.buffer, to, n)) }
const view = (n: number) => JSON.parse(readFileSync(`${R}/contracts/examples/engine/View/voyages_${n}.json`, 'utf8'))
const say = (what: string, v: any) => { const t = call({ view: v }); console.log(what, t.slice(0, 160), '| ships', [...t.matchAll(/"build_ship","hex":(\d+)/g)].map(a => a[1]).join(), '| wharf', [...t.matchAll(/"build_wharf","corner":(\d+)/g)].map(a => a[1]).join()) }
say('2 as is', view(2))
const b = view(2); Object.assign(b.own.resources, { wood: 1, wool: 1 }); say('2 with cards', b)
const c = view(2); Object.assign(c.own.resources, { wood: 1, wool: 1 }); c.public.players[0].resource_cards = 3; say('2 and their count', c)
const d = view(4); Object.assign(d.own.resources, { wood: 3, brick: 3, wool: 3, wheat: 3, ore: 3 }); say('4 with cards', d)
