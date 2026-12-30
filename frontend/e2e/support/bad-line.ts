/**
 * The line between the browser and the server of the pages: a real HTTP proxy, so the page does not
 * know of it. It holds files back or breaks off in the middle of one, as networks do. Every byte that
 * arrives comes from the server.
 */
import { createServer, request } from 'node:http'
import { connect, type AddressInfo } from 'node:net'

export async function openBadLine() {
  /** Every address that the browser asked for, in order. */
  const asked: string[] = []
  let held: RegExp | null = null
  let waiting: (() => void)[] = []
  let broken = (_path: string) => false

  const server = createServer((message, answer) => {
    const url = new URL(message.url ?? '')
    asked.push(url.pathname)
    const { method, headers } = message
    const forward = () => {
      const onward = request(url, { method, headers }, reply => {
        answer.writeHead(reply.statusCode ?? 502, reply.headers)
        if (!broken(url.pathname)) return void reply.pipe(answer)
        // The head and a first piece arrive, and then nothing more.
        reply.once('data', (piece: Buffer) => {
          answer.write(piece.subarray(0, 1000), () => answer.destroy())
          reply.destroy()
        })
      })
      onward.on('error', () => answer.destroy())
      message.pipe(onward)
    }
    if (held?.test(url.pathname)) waiting.push(forward)
    else forward()
  })
  // The socket of the game, if a page opens one.
  server.on('connect', (message, browser) => {
    const [host, port] = (message.url ?? '').split(':')
    const onward = connect(Number(port), host, () => {
      browser.write('HTTP/1.1 200 Connection established\r\n\r\n')
      browser.pipe(onward).pipe(browser)
    })
    for (const socket of [browser, onward]) {
      socket.on('error', () => [browser, onward].forEach(each => each.destroy()))
    }
  })
  await new Promise<void>(ready => server.listen(0, '127.0.0.1', ready))

  return {
    address: `http://127.0.0.1:${(server.address() as AddressInfo).port}`,
    asked,
    /** Files with these names wait until `release`. */
    hold(names: RegExp) {
      held = names
    },
    release() {
      held = null
      waiting.splice(0).forEach(forward => forward())
      waiting = []
    },
    /** Breaks off in the middle of these files, the first `times` times that somebody asks. */
    breakOff(names: RegExp, times = Infinity) {
      const before = broken
      let left = times
      broken = path => (names.test(path) && left-- > 0) || before(path)
    },
    async close() {
      server.closeAllConnections()
      await new Promise(closed => server.close(closed))
    },
  }
}
export type BadLine = Awaited<ReturnType<typeof openBadLine>>
