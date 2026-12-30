/**
 * The ten whole games of contracts/games. The server replays each one, and the board must end with
 * the pieces of the recorded end. The tests of the engine and of the server replay the same files.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import { createGuest, expect, gamePage, storeFinishedGame, test } from './fixtures'

type Colour = 'blue' | 'orange' | 'red' | 'white'
type Hex =
  | { type: 'desert' }
  | { type: 'land'; terrain: Exclude<keyof typeof t.board.terrain, 'desert'>; number: number }

/** The parts of the files that the board shows. */
interface Recorded {
  new: { config: { colours: Colour[] } }
  moves: unknown[]
  end: {
    board: { hexes: Hex[] }
    robber: number
    buildings: ({ seat: number; piece: 'settlement' | 'city' } | null)[]
    roads: (number | null)[]
  }
}

const games = fileURLToPath(new URL('../../contracts/games', import.meta.url))

/** The first hex of each row of the island, and the end. */
const ROWS = [0, 3, 7, 12, 16, 19]

/** The pieces of the recorded end, by place: "corner-12 city-red", "edge-4 road-blue". */
function piecesOf({ end, new: { config } }: Recorded) {
  const buildings = end.buildings.flatMap((building, corner) =>
    building ? [`corner-${corner} ${building.piece}-${config.colours[building.seat]}`] : []
  )
  const roads = end.roads.flatMap((seat, edge) =>
    seat === null ? [] : [`edge-${edge} road-${config.colours[seat]}`]
  )
  return [...buildings, ...roads].sort()
}

/** The rows of the island in words, with the robber on its hex. */
function rowsOf({ end }: Recorded) {
  const { description, hex } = t.board
  const names = end.board.hexes.map((land, id) => {
    const name = land.type === 'desert' ? hex('desert') : hex(land.terrain, land.number)
    return id === end.robber ? description.blocked(name) : name
  })
  return ROWS.slice(1).map((next, row) => description.row(row + 1, names.slice(ROWS[row], next)))
}

for (let number = 1; number <= 10; number++) {
  const file = `${String(number).padStart(2, '0')}.json`

  test(`the board ends as recorded in ${file}`, async ({ api, loginAs }) => {
    const recorded = JSON.parse(readFileSync(`${games}/${file}`, 'utf8')) as Recorded
    const ana = await createGuest(api)
    const bots = recorded.new.config.colours.slice(1).map(() => null)
    const gameId = await storeFinishedGame(api, [ana, ...bots], { recorded: file })
    const page = await loginAs(ana)
    await page.goto(`/partida/${gameId}/repeticion`)

    const last = recorded.moves.length
    await expect(page.getByText(t.end.replay.move(0, last))).toBeVisible()
    await page.keyboard.press('End')
    await expect(page.getByText(t.end.replay.move(last, last))).toBeVisible()

    const { board } = gamePage(page)
    const drawn = () =>
      board.locator('[data-piece]:not([data-piece=robber])').evaluateAll(pieces =>
        pieces
          .map(piece => {
            const sprites = [...piece.querySelectorAll<HTMLElement>('[data-sprite]')]
            const name = sprites
              .map(sprite => sprite.dataset.sprite!)
              .find(s => !s.endsWith('-shadow'))
            // A road also has its direction in its name.
            return `${(piece as HTMLElement).dataset.piece} ${name?.match(/^pieces\/(\w+-[a-z]+)/)?.[1]}`
          })
          .sort()
      )
    await expect.poll(drawn).toEqual(piecesOf(recorded))
    await expect(board.getByRole('listitem').filter({ hasText: /^Fila/ })).toHaveText(
      rowsOf(recorded)
    )
  })
}
