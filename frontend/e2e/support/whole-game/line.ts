/**
 * The line between one browser and the server: a real TCP proxy that can go bad.
 *
 * The browser gets it as its HTTP proxy, so the app does not know: it connects to the address of the
 * real server, and a WebSocket goes through a CONNECT tunnel, byte for byte. Nothing answers in the
 * server's place. The line only delays bytes, holds them, repeats a whole message or drops the
 * connection, as networks and bad proxies do.
 *
 * It also reads what passes, for the log and to act at one exact moment: "when the next move goes by".
 * To repeat one compressed message, each must stand alone, so the line adds `no_context_takeover` to the
 * browser's offer of permessage-deflate. Compression itself stays on.
 */
import { createServer, request, type IncomingMessage, type Server } from 'node:http'
import { connect, type AddressInfo, type Socket } from 'node:net'
import type { Duplex } from 'node:stream'
import { constants, inflateRawSync } from 'node:zlib'

/** Any JSON message of contracts/socket.md. */
export type Message = { type: string } & Record<string, unknown>
export type Way = 'to server' | 'to browser'

export interface Passed {
  /** Which connection of this line, from 1. */
  socket: number
  way: Way
  message: Message
}

/** What happens to the next move that the browser sends. */
export type MoveFault =
  /** The line drops with the move on it: the server never sees it. */
  | 'lost'
  /** The server gets it, and nothing it says after that arrives. `cut` ends it. */
  | 'unanswered'

interface Frame {
  fin: boolean
  compressed: boolean
  opcode: number
  payload: Buffer
  /** Exactly as it came. */
  bytes: Buffer
}

const CONTROL = 8
const HEAD_END = '\r\n\r\n'

/** Cuts a stream of bytes into WebSocket frames. */
class Frames {
  private rest: Buffer = Buffer.alloc(0)

  read(chunk: Buffer): Frame[] {
    this.rest = Buffer.concat([this.rest, chunk])
    const whole: Frame[] = []
    for (let frame = this.next(); frame; frame = this.next()) whole.push(frame)
    return whole
  }

  private next(): Frame | null {
    const { rest } = this
    if (rest.length < 2) return null
    let length = rest[1] & 0x7f
    let start = 2
    if (length === 126) {
      if (rest.length < 4) return null
      length = rest.readUInt16BE(2)
      start = 4
    } else if (length === 127) {
      if (rest.length < 10) return null
      length = Number(rest.readBigUInt64BE(2))
      start = 10
    }
    const mask = rest[1] & 0x80 ? rest.subarray(start, start + 4) : null
    if (mask) start += 4
    const end = start + length
    if (rest.length < end) return null
    const payload = Buffer.from(rest.subarray(start, end))
    if (mask) for (let i = 0; i < payload.length; i++) payload[i] ^= mask[i % 4]
    this.rest = rest.subarray(end)
    return {
      fin: (rest[0] & 0x80) !== 0,
      compressed: (rest[0] & 0x40) !== 0,
      opcode: rest[0] & 0x0f,
      payload,
      bytes: Buffer.from(rest.subarray(0, end)),
    }
  }
}

function parse(frames: Frame[]): Message {
  const data = Buffer.concat(frames.map(({ payload }) => payload))
  const text = frames[0].compressed
    ? inflateRawSync(Buffer.concat([data, Buffer.from([0, 0, 0xff, 0xff])]), {
        finishFlush: constants.Z_SYNC_FLUSH,
      })
    : data
  return JSON.parse(text.toString('utf8')) as Message
}

/** Bytes on their way in one direction: in order, late, and held while the line stalls. */
class Pipe {
  private queue: { bytes: Buffer; due: number }[] = []
  private timer: ReturnType<typeof setTimeout> | undefined
  private last = 0

  constructor(
    private readonly to: Duplex,
    private readonly line: Line
  ) {}

  send(bytes: Buffer) {
    this.last = Math.max(this.last, Date.now() + this.line.delay())
    this.queue.push({ bytes, due: this.last })
    this.flow()
  }

  flow() {
    clearTimeout(this.timer)
    while (this.queue.length > 0 && !this.line.isStalled) {
      const wait = this.queue[0].due - Date.now()
      if (wait > 0) {
        this.timer = setTimeout(() => this.flow(), wait)
        return
      }
      const { bytes } = this.queue.shift()!
      if (!this.to.destroyed) this.to.write(bytes)
    }
  }

  end() {
    clearTimeout(this.timer)
    this.queue = []
  }
}

/** One connection of the browser through the line. */
interface Tunnel {
  pipes: Pipe[]
  end: () => void
}

export class Line {
  isStalled = false
  isDown = false
  /** From, to: the time that each piece of data takes, in ms. */
  latency: [number, number] = [0, 0]
  /** Every message, both ways, arrives twice. */
  repeats = false
  /** Called for each message that passes, once however often the line repeats it. */
  onMessage: (passed: Passed) => void = () => {}

  private readonly server: Server
  private readonly tunnels = new Set<Tunnel>()
  private sockets = 0
  private fault: { kind: MoveFault; done: (message: Message) => void } | null = null

  private constructor(
    private readonly target: URL,
    private readonly random: () => number
  ) {
    this.server = createServer((message, answer) => {
      if (this.isDown) return void message.socket.destroy()
      const { pathname, search } = new URL(message.url ?? '/', this.target)
      const { hostname: host, port } = this.target
      const forward = () => {
        const { method, headers } = message
        const onward = request({ host, port, path: pathname + search, method, headers }, reply => {
          setTimeout(() => {
            if (this.isDown) return void message.socket.destroy()
            answer.writeHead(reply.statusCode ?? 502, reply.headers)
            reply.pipe(answer)
          }, this.delay())
        })
        onward.on('error', () => message.socket.destroy())
        message.pipe(onward)
      }
      setTimeout(forward, this.delay())
    })
    this.server.on('connect', (message: IncomingMessage, browser: Duplex) => {
      this.tunnel(message, browser)
    })
    this.server.on('clientError', (_error, socket) => socket.destroy())
  }

  /** A line to the server at `target`. `random` decides how late each piece is. */
  static async open(target: string, random: () => number): Promise<Line> {
    const line = new Line(new URL(target), random)
    await new Promise<void>(ready => line.server.listen(0, '127.0.0.1', ready))
    return line
  }

  /** For the browser's proxy setting. */
  get address() {
    return `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`
  }

  delay() {
    const [from, to] = this.latency
    return from + (to - from) * this.random()
  }

  /** Drops every connection. New ones work, unless the line is down. */
  cut() {
    this.fault = null
    for (const tunnel of this.tunnels) tunnel.end()
    this.server.closeAllConnections()
  }

  down() {
    this.isDown = true
    this.cut()
  }

  up() {
    this.isDown = false
    this.resume()
  }

  /** Nothing arrives, either way, and no connection closes: a dead spot. */
  stall() {
    this.isStalled = true
  }

  /** What was held arrives now, in order. */
  resume() {
    this.isStalled = false
    for (const { pipes } of this.tunnels) for (const pipe of pipes) pipe.flow()
  }

  /** Lies in wait for the next move, and gives its message once the line has done this to it. */
  onNextMove(kind: MoveFault): Promise<Message> {
    return new Promise(done => {
      this.fault = { kind, done }
    })
  }

  forgetFault() {
    this.fault = null
  }

  async close() {
    this.down()
    await new Promise(closed => this.server.close(closed))
  }

  private tunnel(connectRequest: IncomingMessage, browser: Duplex) {
    if (this.isDown) return void browser.destroy()
    // Only the backend is behind this line.
    if (connectRequest.url !== this.target.host) return void browser.destroy()
    const number = ++this.sockets
    const server: Socket = connect(Number(this.target.port), this.target.hostname)
    server.setNoDelay(true)
    const toServer = new Pipe(server, this)
    const toBrowser = new Pipe(browser, this)
    /** After a move whose answer gets lost. */
    let isMute = false
    const tunnel: Tunnel = {
      pipes: [toServer, toBrowser],
      end: () => {
        this.tunnels.delete(tunnel)
        toServer.end()
        toBrowser.end()
        browser.destroy()
        server.destroy()
      },
    }
    this.tunnels.add(tunnel)
    for (const socket of [browser, server]) {
      socket.on('error', tunnel.end)
      socket.on('close', tunnel.end)
    }

    const pass = (way: Way, message: Message) => {
      this.onMessage({ socket: number, way, message })
    }
    /** Gives each whole message, once, with its bytes. Control frames come alone. */
    const reader = (found: (bytes: Buffer, message: Message | null) => void) => {
      const frames = new Frames()
      let parts: Frame[] = []
      return (chunk: Buffer) => {
        for (const frame of frames.read(chunk)) {
          if (frame.opcode >= CONTROL) {
            found(frame.bytes, null)
            continue
          }
          parts.push(frame)
          if (!frame.fin) continue
          const whole = parts
          parts = []
          found(Buffer.concat(whole.map(({ bytes }) => bytes)), parse(whole))
        }
      }
    }
    const send = (pipe: Pipe, bytes: Buffer, message: Message | null) => {
      pipe.send(bytes)
      if (message && this.repeats) pipe.send(bytes)
    }

    const fromBrowser = afterHead(
      head => toServer.send(Buffer.from(aloneEach(head))),
      reader((bytes, message) => {
        const fault = message?.type === 'move' ? this.fault : null
        if (message) pass('to server', message)
        if (!fault || !message) return send(toServer, bytes, message)
        this.fault = null
        if (fault.kind === 'lost') {
          this.down()
        } else {
          isMute = true
          send(toServer, bytes, message)
        }
        fault.done(message)
      })
    )
    const fromServer = afterHead(
      head => {
        if (
          /^sec-websocket-extensions:/im.test(head) &&
          !/server_no_context_takeover/i.test(head)
        ) {
          throw new Error(`the server did not agree to compress each message alone:\n${head}`)
        }
        toBrowser.send(Buffer.from(head, 'latin1'))
      },
      reader((bytes, message) => {
        if (isMute) return
        if (message) pass('to browser', message)
        send(toBrowser, bytes, message)
      })
    )
    server.once('connect', () => browser.write(`HTTP/1.1 200 Connection established${HEAD_END}`))
    browser.on('data', fromBrowser)
    server.on('data', fromServer)
  }
}

/** The head of the handshake goes to one function, and all the bytes after it to another. */
function afterHead(onHead: (head: string) => void, onRest: (chunk: Buffer) => void) {
  let head: Buffer | null = Buffer.alloc(0)
  return (chunk: Buffer) => {
    if (!head) return onRest(chunk)
    head = Buffer.concat([head, chunk])
    const end = head.indexOf(HEAD_END)
    if (end < 0) return
    const rest = head.subarray(end + HEAD_END.length)
    onHead(head.subarray(0, end + HEAD_END.length).toString('latin1'))
    head = null
    if (rest.length > 0) onRest(rest)
  }
}

const aloneEach = (head: string) =>
  head.replace(
    /^(sec-websocket-extensions: *permessage-deflate)/im,
    '$1; server_no_context_takeover; client_no_context_takeover'
  )
