/**
 * A whole game in the browser, for the tutorial only. Real games live on the server, and the
 * browser never holds their State. Import this file nowhere else.
 */
import type {
  ApplyInput,
  ApplyOk,
  Config,
  Move,
  NewInput,
  NewOk,
  Seat,
  State,
  ViewInput,
  ViewOk,
  Viewer,
} from './contract'
import type { Engine, EngineExport, EngineFailure } from './engine'

/** An engine from `loadLocalEngine`. */
export type LocalEngine = Engine<EngineExport>

/** Bytes that each call needs (NewEntropy and ApplyEntropy in the contract). */
const NEW_BYTES = 192
const APPLY_BYTES = 8

/** Random bytes in hexadecimal. A script that must always play the same passes its own instead. */
export function entropy(bytes: number): string {
  const values = crypto.getRandomValues(new Uint8Array(bytes))
  return Array.from(values, value => value.toString(16).padStart(2, '0')).join('')
}

export function newGame(
  engine: LocalEngine,
  config: Config,
  random = entropy(NEW_BYTES)
): NewOk | EngineFailure {
  return engine.call<NewOk>('engine_new', { config, entropy: random } satisfies NewInput)
}

export function applyMove(
  engine: LocalEngine,
  state: State,
  seat: Seat,
  move: Move,
  random = entropy(APPLY_BYTES)
): ApplyOk | EngineFailure {
  const input: ApplyInput = { state, seat, move, entropy: random }
  return engine.call<ApplyOk>('engine_apply', input)
}

export function viewOf(engine: LocalEngine, state: State, viewer: Viewer): ViewOk | EngineFailure {
  return engine.call<ViewOk>('engine_view', { state, viewer } satisfies ViewInput)
}
