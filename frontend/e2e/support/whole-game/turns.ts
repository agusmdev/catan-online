/**
 * A whole game takes longer than one turn at the machine (tools/slot). So it gives
 * its slot back every few minutes, between two moves, and waits for the next one. The pages stay
 * open meanwhile, and the game has no clock. One with a clock asks for the time it needs.
 */
import { spawn, type ChildProcess } from 'node:child_process'
import { once } from 'node:events'
import { fileURLToPath } from 'node:url'

const SLOT = fileURLToPath(new URL('../../../../tools/slot', import.meta.url))
const SECONDS = 270

export class Turns {
  private holder: ChildProcess | null = null
  /** Time spent waiting for others, in ms. */
  waited = 0

  /** Returns at once during a turn, and else when the next one begins. */
  async wait(seconds = SECONDS): Promise<void> {
    if (process.env.WHOLE_GAMES_IN_SLOT) return // whoever started it holds one
    if (this.holder && this.holder.exitCode === null) return
    const start = Date.now()
    // The slot is taken while this runs. It ends by itself, also when the game was killed.
    const holder = spawn(SLOT, ['bash', '-c', `echo mine; exec sleep ${seconds}`], {
      stdio: ['ignore', 'pipe', 'inherit'],
      detached: true,
    })
    this.holder = holder
    await Promise.race([
      once(holder.stdout, 'data'),
      once(holder, 'exit').then(() => {
        throw new Error('tools/slot gave no turn')
      }),
    ])
    this.waited += Date.now() - start
  }

  end() {
    const { holder } = this
    if (holder?.pid && holder.exitCode === null) process.kill(-holder.pid)
    this.holder = null
  }
}
