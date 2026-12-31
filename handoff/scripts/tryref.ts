// bun tryref.ts SEED PLAYERS CHOICE : a game of the engine, judged by the referee of the whole games.
import { execFileSync } from 'node:child_process'
const ROOT = '/home/agustin/.t3/worktrees/catan-online/t3-eb6806a8-1a5e611ba2500845'
const { judge } = await import(`${ROOT}/frontend/e2e/support/whole-game/referee.ts`)
const { caravanasRules } = await import(`${ROOT}/frontend/e2e/support/whole-game/expansions/caravanas-rules.ts`)
const [scenario, players, variants = '', ...seeds] = process.argv.slice(2)
const on = variants.split(',')
const choice = { type: 'caravanas', scenario, variants: Object.fromEntries(['chronicles', 'gentle_robber', 'harbour_guild'].map(v => [v, on.includes(v)])) }
for (const seed of seeds) {
  const out = execFileSync(`${ROOT}/backend/.venv/bin/python`, ['/tmp/cv/selfplay.py', `${ROOT}/backend`, seed, players, JSON.stringify(choice)], { cwd: `${ROOT}/backend`, maxBuffer: 1 << 30 }).toString().trim().split('\n').map(l => JSON.parse(l))
  const moments = (s: any) => s.views.map((view: any, i: number) => ({ view, events: s.events[i] }))
  const faults = new Map<string, [number, string]>()
  out.forEach((step, i) => {
    if (!i) return
    for (const f of judge(moments(out[i - 1]), moments(step), caravanasRules)) {
      const kind = f.replace(/\d+/g, 'n').slice(0, 60)
      const had = faults.get(kind)
      faults.set(kind, [(had?.[0] ?? 0) + 1, had?.[1] ?? `${step.seq} ${JSON.stringify(step.move).slice(0, 120)} ${f}`])
    }
  })
  if (process.env.MUT) {
    // One number of one event of the expansion is another one: does the referee see it?
    const seenBy: Record<string, [number, number]> = {}
    out.forEach((step, i) => {
      if (!i) return
      step.events[0].forEach((event: any, at: number) => {
        if (event.type !== 'expansion') return
        for (const key of Object.keys(event.event.event)) {
          const value = event.event.event[key]
          if (typeof value !== 'number' && typeof value !== 'boolean') continue
          const wrong = structuredClone(step)
          for (const list of wrong.events) list[at].event.event[key] = typeof value === 'boolean' ? !value : value + 1
          let found = 1
          try { found = judge(moments(out[i - 1]), moments(wrong), caravanasRules).length } catch { found = 1 }
          const name = `${event.event.event.type}.${key}`
          const had = seenBy[name] ?? [0, 0]
          seenBy[name] = [had[0] + 1, had[1] + (found > 0 ? 1 : 0)]
        }
      })
    })
    console.log('  changed and seen:', Object.entries(seenBy).map(([k, [n, f]]) => `${k} ${f}/${n}`).join(', '))
  }
  const last = out.at(-1).views[0].public
  console.log(scenario, players, variants, 'seed', seed, 'moves', out.length - 1, last.phase.type, 'turn', last.phase.turn?.number, 'faults', [...faults.values()].reduce((a, [n]) => a + n, 0))
  for (const [n, f] of [...faults.values()].slice(0, 12)) console.log('  ', n, f.slice(0, 700))
}
