import { memo } from 'react'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'
import { LARGE, layoutOf, SMALL, type Layout } from './geometry'
import { placeName } from './names'
import { stretchesOf } from './stretches'

type Described = Pick<
  PublicView,
  'board' | 'robber' | 'buildings' | 'roads' | 'players' | 'longest_road'
>

const rowsOf = ({ map: { hexes } }: Layout) =>
  [...new Set(hexes.map(({ y }) => y))].map(y => hexes.filter(hex => hex.y === y))
const ROWS = new Map([SMALL, LARGE].map(island => [island, rowsOf(island)]))

/** Everything the images show, as lists that only a screen reader finds. */
export const BoardDescription = memo(function BoardDescription({
  board,
  robber,
  buildings,
  roads,
  players,
  longest_road: longestRoad,
}: Described) {
  const text = t.board.description
  const colour = (seat: number) => players[seat].colour
  const island = layoutOf(board)
  const built = island.map.corners.flatMap(({ corner }) => {
    const building = buildings[corner]
    return building ? [{ corner, ...building }] : []
  })
  const paved = players
    .map(({ seat, route_length: longest }) => ({
      seat,
      longest,
      stretches: stretchesOf({ board, roads, buildings }, seat),
    }))
    .filter(({ stretches }) => stretches.length > 0)

  return (
    <div className="sr-only">
      <p>{text.terrains}</p>
      <ul>
        {ROWS.get(island)!.map((row, index) => (
          <li key={index}>
            {text.row(
              index + 1,
              row.map(({ hex }) => {
                const name = placeName(board, { at: 'hex', id: hex })
                return hex === robber ? text.blocked(name) : name
              })
            )}
          </li>
        ))}
      </ul>
      <p>{text.ports}</p>
      <ul>
        {board.ports.map(({ edge }) => (
          <li key={edge}>{text.port(placeName(board, { at: 'edge', id: edge }))}</li>
        ))}
      </ul>
      <p>{text.pieces}</p>
      {built.length + paved.length === 0 ? (
        <p>{text.noPieces}</p>
      ) : (
        <ul>
          {built.map(({ corner, seat, piece }) => (
            <li key={corner}>
              {text.building(piece, colour(seat), placeName(board, { at: 'corner', id: corner }))}
            </li>
          ))}
          {paved.map(({ seat, longest, stretches }) => (
            <li key={`roads-${seat}`}>
              <p>
                {text.roads(
                  colour(seat),
                  stretches.reduce((sum, { edges }) => sum + edges.length, 0),
                  longest,
                  longestRoad === seat
                )}
              </p>
              <ul>
                {stretches.map(({ edges, ends }) => (
                  <li key={edges[0]}>
                    {text.stretch(
                      edges.length,
                      ends.map(id => placeName(board, { at: 'corner', id }))
                    )}
                    {edges.length > 1 && (
                      <details>
                        {/* A screen reader finds it while it reads. The Tab key would stop at
                            something that is not on screen. */}
                        <summary tabIndex={-1}>{text.eachRoad}</summary>
                        <ol>
                          {edges.map(id => (
                            <li key={id}>{placeName(board, { at: 'edge', id })}.</li>
                          ))}
                        </ol>
                      </details>
                    )}
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
})
