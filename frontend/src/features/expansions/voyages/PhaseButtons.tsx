import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import { SheetIcon } from '@/features/game/hand/art'
import type { Play } from '@/features/game/screen/table'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import type { VoyagesMove } from '@/lib/engine/contract'
import { movesIn, send } from './moves'

const text = t.voyages.act

/** What a ship does where it is, with one tap. To sail and to found a settlement need a place. */
const ACTIONS = {
  land_crew: 'voyages/crew',
  give_crate: 'voyages/crate',
  pick_bloom: 'voyages/bloom',
  deliver_bloom: 'voyages/infirmary',
  chase: 'voyages/raider',
  fair_wind: 'voyages/fair-wind',
} satisfies Partial<Record<VoyagesMove['type'], IconName>>
type Action = Extract<VoyagesMove, { type: keyof typeof ACTIONS }>
const isAction = (move: VoyagesMove): move is Action => move.type in ACTIONS

/** Whom the raider robs, or what the ships can do where they are. */
export function PhaseButtons({ play, className }: { play: Play; className?: string }) {
  const moves = movesIn(play.moves?.moves ?? [])
  const { players } = play.view.public
  const actions = moves.filter(isAction)
  const ships = new Set(actions.map(({ ship }) => ship))
  return (
    <>
      {moves.map(move => {
        if (move.type !== 'raid') return null
        const { colour, resource_cards: cards } = players[move.seat]
        return (
          <Button
            key={move.seat}
            variant="secondary"
            className={className}
            disabled={play.busy}
            aria-label={text.raid(play.names[move.seat], cards)}
            onClick={() => play.send(send(move))}
          >
            <Crest colour={colour} className="h-7 shrink-0" />
            <span className="min-w-0 truncate">{play.names[move.seat]}</span>
          </Button>
        )
      })}
      {actions.map(move => {
        const label = text[move.type]
        return (
          <Button
            key={JSON.stringify(move)}
            variant="secondary"
            className={className}
            disabled={play.busy}
            onClick={() => play.send(send(move))}
          >
            <SheetIcon name={ACTIONS[move.type]} className="size-6 shrink-0" />
            {ships.size > 1 ? text.of(move.ship + 1, label) : label}
          </Button>
        )
      })}
    </>
  )
}
