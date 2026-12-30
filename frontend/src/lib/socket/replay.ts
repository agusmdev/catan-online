/** Runs a written script through the state machine, for the developer page only. No socket, no clock. */
import { initialState, step, type Effect, type Input, type SocketState } from './machine'

/** `wait` lets time pass: whatever is due in it happens at its own moment. */
export type ScriptLine = Input | { type: 'wait'; ms: number }

export interface Replay {
  state: SocketState
  /** When it ended, on the clock of `state.due`. */
  now: number
  /** What the machine did, and after how many milliseconds. */
  trace: { at: number; effect: Effect }[]
}

export function replay(script: ScriptLine[]): Replay {
  let state = initialState
  let now = 0
  const trace: Replay['trace'] = []
  const run = (input: Input) => {
    const result = step(state, input, { now, random: 0.5 })
    state = result.state
    trace.push(...result.effects.map(effect => ({ at: now, effect })))
  }
  for (const line of script) {
    if (line.type !== 'wait') {
      run(line)
      continue
    }
    const end = now + line.ms
    for (;;) {
      const next = Math.min(...Object.values(state.due))
      if (next > end) break
      now = Math.max(now, next)
      run({ type: 'tick' })
    }
    now = end
  }
  return { state, now, trace }
}
