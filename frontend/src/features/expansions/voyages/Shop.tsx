import { SheetIcon } from '@/features/game/hand/art'
import { ActionRow } from '@/features/game/hand/ActionRow'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type Resource, type VoyagesMove } from '@/lib/engine/contract'
import { movesIn, send } from './moves'
import { Overboard } from './Overboard'
import { FRESH } from './rules'

const text = t.voyages.shop

interface ChoiceProps {
  play: Play
  label: (resource: Resource) => string
  /** The move with this resource, if it is legal now. */
  moveOf: (resource: Resource) => VoyagesMove | undefined
}

/** One button for each resource. */
const Choice = ({ play, label, moveOf }: ChoiceProps) => (
  <div className="mt-2 grid grid-cols-5 gap-2">
    {RESOURCE_VALUES.map(resource => {
      const move = moveOf(resource)
      return (
        <MoveButton
          key={resource}
          variant="secondary"
          size="icon"
          className="w-full"
          aria-label={label(resource)}
          move={move ? send(move) : null}
          busy={play.busy}
          onMove={play.send}
        >
          <ResourceSign resource={resource} />
        </MoveButton>
      )
    })}
  </div>
)

/** The favours that need no place on the board (R-VOY-159), and cargo that nobody wants any more. */
export function Shop({ play }: { play: Play }) {
  const { seat, public: view } = play.view
  if (view.expansion?.type !== 'voyages') return null
  const { ships, favours } = view.expansion.game.players[seat]
  const isMyMain = view.phase.type === 'main' && view.phase.turn.active === seat
  const moves = movesIn(play.moves?.moves ?? [])
  const canStow = moves.some(({ type }) => type === 'ask_oskani')
  const empty = RESOURCE_VALUES.filter(resource => view.supply[resource] === 'none')
  return (
    <ul>
      {favours.oskani > 0 && (
        <ActionRow
          picture={<SheetIcon name="voyages/oskani" className="size-7" />}
          title={text.oskani.title}
          note={text.price}
        >
          <p className="text-sm text-muted-foreground">{text.oskani.about}</p>
          {(!isMyMain || favours.oskani === FRESH) && (
            <p className="text-sm">{favours.oskani === FRESH ? text.notNow : text.soon}</p>
          )}
          {isMyMain && favours.oskani !== FRESH && !canStow && (
            <p className="text-sm">{text.noRoom}</p>
          )}
          {canStow &&
            ships.map(
              (_, ship) =>
                moves.some(move => move.type === 'ask_oskani' && move.ship === ship) && (
                  <div key={ship}>
                    {ships.length > 1 && (
                      <p className="mt-2 text-sm font-bold">{t.voyages.guide.ship(ship + 1)}</p>
                    )}
                    <Choice
                      play={play}
                      label={resource => text.oskani.take(resource, ship + 1)}
                      moveOf={resource =>
                        moves.find(
                          move =>
                            move.type === 'ask_oskani' &&
                            move.ship === ship &&
                            move.resource === resource
                        )
                      }
                    />
                  </div>
                )
            )}
        </ActionRow>
      )}
      {favours.veluma > 0 && (
        <ActionRow
          picture={<SheetIcon name="voyages/veluma" className="size-7" />}
          title={text.veluma.title}
          note={text.price}
        >
          <p className="text-sm text-muted-foreground">{text.veluma.about}</p>
          {!isMyMain || favours.veluma === FRESH ? (
            <p className="text-sm">{favours.veluma === FRESH ? text.notNow : text.soon}</p>
          ) : (
            <>
              {empty.length > 0 && <p className="text-sm">{text.empty(empty)}</p>}
              <Choice
                play={play}
                label={resource =>
                  empty.includes(resource) ? text.empty([resource]) : text.veluma.take(resource)
                }
                moveOf={resource =>
                  moves.find(move => move.type === 'ask_veluma' && move.resource === resource)
                }
              />
            </>
          )}
        </ActionRow>
      )}
      <li className="flex flex-wrap gap-2 py-2.5 empty:hidden">
        <Overboard play={play} />
      </li>
    </ul>
  )
}
