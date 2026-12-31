import { memo } from 'react'
import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'
import { layoutOf, type Layout } from './geometry'
import { hexName, placeName } from './names'
import { stretchesOf } from './stretches'

type Described = Pick<
  PublicView,
  'board' | 'robber' | 'buildings' | 'roads' | 'players' | 'longest_road'
>

const rowsOf = ({ map: { hexes } }: Layout) =>
  [...new Set(hexes.map(({ y }) => y))].map(y => hexes.filter(hex => hex.y === y))

/** Everything the images show, as lists that only a screen reader finds. */
export const BoardDescription = memo(function BoardDescription({
  board,
  robber,
  buildings,
  roads,
  players,
  longest_road: longestRoad,
  expanded,
}: Described & {
  /** Only in a game with an expansion, which says what else is there. */
  expanded: PublicView | null
}) {
  const text = t.board.description
  const colour = (seat: number) => players[seat].colour
  const island = layoutOf(board)
  const built = island.map.corners.flatMap(({ corner }) => {
    const building = buildings[corner]
    // A seat that is no player: its expansion speaks of it.
    return building && building.seat < players.length ? [{ corner, ...building }] : []
  })
  const paved = players
    .map(({ seat, route_length: longest }) => ({
      seat,
      longest,
      stretches: stretchesOf({ board, roads, buildings }, seat),
    }))
    .filter(({ stretches }) => stretches.length > 0)

  const { describe } = (expanded?.expansion && partsOf(expanded.expansion)) ?? {}
  const more =
    expanded &&
    describe?.(
      expanded,
      players.map(({ colour: name }) => t.status.player.colour[name]),
      place => placeName(board, place)
    )

  return (
    <div className="sr-only">
      <p>{text.terrains}</p>
      <ul>
        {rowsOf(island).map((row, index) => (
          <li key={index}>
            {text.row(
              index + 1,
              row.map(({ hex }) => {
                const name = hexName(board, hex)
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
      {more && more.sentences.length > 0 && (
        <>
          <p>{more.title}</p>
          <ul>
            {more.sentences.map((sentence, index) => (
              // Two places at sea may have the same words.
              <li key={index}>{sentence}.</li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
})
