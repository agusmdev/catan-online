/**
 * The rules engine in the browser. It answers at once what a seat may do; the server still judges
 * every move, so the game goes on without it. Screens use `useLegalMoves`.
 */
import wasmUrl from 'virtual:engine.wasm?url'
import localUrl from 'virtual:engine-local.wasm?url'
import { reloadOrOffer } from '@/lib/reload'
import type { ErrorCode, LegalOk, SeatView } from './contract'

/**
 * `trap`: the engine stopped halfway; it has recovered for the next call. `not_loaded`: no working
 * engine file; the next call tries again.
 */
export type EngineFailureCode = ErrorCode | 'trap' | 'not_loaded'

export interface EngineFailure {
  type: 'error'
  error: { code: EngineFailureCode; rule: string | null }
}

export type EngineExport = 'engine_new' | 'engine_apply' | 'engine_view' | 'engine_legal'

type Call = (input: number, inputSize: number, output: number, room: number) => bigint

type Exports<Name extends EngineExport> = Record<Name, Call> & {
  memory: WebAssembly.Memory
  __wasm_call_ctors?: () => void
  blood_alloc: (size: number, align: number) => number
  blood_free: (at: number, size: number) => void
}

const reported = new Set<EngineFailureCode>()

/** One line in the console for each kind of failure, however often it happens. */
function fail(code: 'trap' | 'not_loaded', cause: unknown): EngineFailure {
  if (!reported.has(code)) {
    reported.add(code)
    console.error(`engine: ${code}`, cause)
  }
  return { type: 'error', error: { code, rule: null } }
}

/** `Name`: what this file of the engine can do. That of real games has the legal moves and no more. */
export class Engine<Name extends EngineExport = 'engine_legal'> {
  private exports: Exports<Name | 'engine_legal'> | null
  /** Room for the answer. It grows when one does not fit. */
  private room = 16 * 1024

  constructor(private readonly module: WebAssembly.Module) {
    this.exports = this.start()
  }

  private start(): Exports<Name | 'engine_legal'> {
    const exports = new WebAssembly.Instance(this.module).exports as unknown as Exports<
      Name | 'engine_legal'
    >
    exports.__wasm_call_ctors?.()
    return exports
  }

  /** Runs `work`. A trap leaves the memory in any state, so it costs the instance. */
  private guard<T>(work: (exports: Exports<Name | 'engine_legal'>) => T): T | EngineFailure {
    try {
      return work((this.exports ??= this.start()))
    } catch (cause) {
      this.exports = null
      return fail('trap', cause)
    }
  }

  /** One JSON object in, one out (contracts/README.md). `Ok` is the export's `ok` answer. */
  call<Ok extends { type: 'ok' }>(name: Name | 'engine_legal', input: object): Ok | EngineFailure {
    const bytes = new TextEncoder().encode(JSON.stringify(input))
    return this.guard(exports => {
      const from = exports.blood_alloc(bytes.length, 16) >>> 0
      new Uint8Array(exports.memory.buffer).set(bytes, from)
      for (;;) {
        const room = this.room
        const to = exports.blood_alloc(room, 16) >>> 0
        const size = Number(exports[name](from, bytes.length, to, room))
        const text =
          size <= room && new TextDecoder().decode(new Uint8Array(exports.memory.buffer, to, size))
        exports.blood_free(to, room)
        if (text !== false) {
          exports.blood_free(from, bytes.length)
          return JSON.parse(text) as Ok | EngineFailure
        }
        this.room = size
      }
    })
  }

  /** What the seat of this view may do now. */
  legal(view: SeatView): LegalOk | EngineFailure {
    return this.call<LegalOk>('engine_legal', { view })
  }

  /** For the developer page and its tests: a real trap, from an input outside the memory. */
  crash(): EngineFailure | bigint {
    return this.guard(exports => exports.engine_legal(0xfffffff0, 4096, 0, 0))
  }
}

/** A download that gives nothing for this long is dead. A slow one that moves on may take its time. */
const STALLED = 10_000

async function download(url: string, cache: RequestCache): Promise<ArrayBuffer> {
  const abort = new AbortController()
  let timer: ReturnType<typeof setTimeout> | undefined
  const moving = () => {
    clearTimeout(timer)
    timer = setTimeout(() => abort.abort(new Error('the download stalled')), STALLED)
  }
  try {
    moving()
    const response = await fetch(url, { cache, signal: abort.signal })
    // Each build has its own file, so this page is older than the last deploy.
    if (response.status === 404 || response.status === 410) reloadOrOffer(`gone ${url}`)
    if (!response.ok || !response.body) throw new Error(`HTTP ${response.status}`)
    const parts: BlobPart[] = []
    const reader = response.body.getReader()
    for (;;) {
      moving()
      const { done, value } = await reader.read()
      if (done) return await new Blob(parts).arrayBuffer()
      parts.push(value)
    }
  } finally {
    clearTimeout(timer)
  }
}

/** Fetches and compiles one engine file, once. After a failure the next call tries again. */
export function engineLoader<Name extends EngineExport = 'engine_legal'>(
  url: string
): () => Promise<Engine<Name> | EngineFailure> {
  let loading: Promise<Engine<Name> | EngineFailure> | null = null
  let module: WebAssembly.Module | null = null
  let downloads = 0
  // The browser keeps the file for a year, a damaged one too. So only the first download may come
  // from its cache; the others also replace what is there.
  const fetchModule = async () =>
    WebAssembly.compile(await download(url, downloads++ === 0 ? 'default' : 'reload'))

  const start = async () => {
    try {
      module ??= await fetchModule().catch((cause: unknown) => {
        if (cause instanceof WebAssembly.CompileError && downloads === 1) return fetchModule()
        throw cause
      })
      return new Engine<Name>(module)
    } catch (cause) {
      loading = null
      return fail('not_loaded', cause)
    }
  }
  return () => (loading ??= start())
}

/** The app's engine. Nothing is downloaded before the first call. */
export const loadEngine = engineLoader(wasmUrl)

/** One that plays a whole game in the browser, for `local-game.ts`. A real game never downloads it. */
export const loadLocalEngine = engineLoader<EngineExport>(localUrl)
