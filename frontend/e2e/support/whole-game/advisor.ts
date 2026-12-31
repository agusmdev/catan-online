/** Asks the engine what a player could do (advisor.py), from the view of that player alone. */
import { spawn, type ChildProcess } from 'node:child_process'
import { createInterface, type Interface } from 'node:readline'
import { fileURLToPath } from 'node:url'
import type { Move, SeatView } from '../../../src/types/play'
import { BACKEND } from './site'

const PROGRAM = fileURLToPath(new URL('advisor.py', import.meta.url))

export class Advisor {
  private readonly program: ChildProcess
  private readonly answers: Interface
  private readonly waiting: { done: (line: string) => void; fail: (error: Error) => void }[] = []

  constructor() {
    this.program = spawn(`${BACKEND}/.venv/bin/python`, [PROGRAM], {
      cwd: BACKEND,
      stdio: ['pipe', 'pipe', 'inherit'],
    })
    this.answers = createInterface({ input: this.program.stdout! })
    this.answers.on('line', line => this.waiting.shift()?.done(line))
    this.program.on('exit', code => {
      for (const { fail } of this.waiting.splice(0))
        fail(new Error(`the advisor ended with ${code}`))
    })
  }

  private async ask(what: 'bot' | 'legal', view: SeatView): Promise<unknown> {
    const line = await new Promise<string>((done, fail) => {
      this.waiting.push({ done, fail })
      this.program.stdin!.write(`${JSON.stringify({ what, view })}\n`)
    })
    return JSON.parse(line)
  }

  /** Every legal move with a place or a name. A bid and an offer are not among them. */
  async legal(view: SeatView): Promise<Move[]> {
    return ((await this.ask('legal', view)) as { moves: Move[] }).moves
  }

  /** A good move, or null when this seat has nothing to do. */
  bot = (view: SeatView) => this.ask('bot', view) as Promise<Move | null>

  close() {
    this.answers.close()
    this.program.kill()
  }
}
