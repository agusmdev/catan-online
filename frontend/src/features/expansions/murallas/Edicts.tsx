import { useState } from 'react'
import { ResourceChip } from '@/components/ResourceChip'
import { Button } from '@/components/ui/button'
import { countOf } from '@/features/game/hand/resources'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { MURALLAS_CARD_VALUES, type MurallasCard, type PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { OwnPanel } from '../parts'
import { EdictDialog, isAsking } from './EdictDialog'
import {
  edictCost,
  findMoves,
  GOOD_OF,
  hasQuarter,
  isTurnOf,
  kindOf,
  murallasOf,
  ownMoves,
  QUARTERS,
} from './facts'
import { isPlaced } from './pieces'
import { EdictPicture, QuarterPicture } from './signs'
import { words } from './texts'

const text = words.board

const movesFor = (play: Play | null, card: MurallasCard) =>
  findMoves(ownMoves(play?.legal?.expansion), 'proclaim').filter(
    ({ own }) => own.edict.type === card
  )

/** Why it cannot be proclaimed now. Whether it can comes only from the legal moves. */
function blockedReason({ view: { public: all, seat, own }, legal }: Play, card: MurallasCard) {
  const { blocked } = text
  const good = GOOD_OF[kindOf(card)]
  const missing = edictCost(all, seat, card) - countOf(own.resources, good)
  if (!isTurnOf(all, seat)) return blocked.waiting
  if (murallasOf(all)?.turn.proclaimed) return blocked.proclaimed
  if (missing > 0) return blocked.good(good, missing)
  // Without the answer of the rules nobody knows.
  return legal && blocked[card]
}

function Edict({
  view,
  card,
  play,
  onPlace,
  onAsk,
}: {
  view: PublicView
  card: MurallasCard
  play: Play | null
  onPlace: (piece: string) => void
  onAsk: () => void
}) {
  const kind = kindOf(card)
  const good = GOOD_OF[kind]
  const moves = movesFor(play, card)
  const canNow = moves.length > 0
  const seat = play?.view.seat ?? null
  const cost = edictCost(view, seat, card)
  const lacks = !!play && countOf(play.view.own.resources, good) < cost
  const button = {
    variant: 'secondary',
    className: cn('ml-auto px-3', canNow && 'border-gold-ink'),
    'aria-label': text.proclaimNamed(card),
  } as const
  return (
    <li className="flex gap-3 py-3">
      <span className="w-[58px] shrink-0">
        <EdictPicture card={card} />
      </span>
      <div className="min-w-0 flex-1">
        <p className="flex flex-wrap items-center gap-x-2">
          <span className="font-bold">{words.edicts[card]}</span>
          <span className="inline-flex items-center gap-1 text-sm text-muted-foreground">
            <QuarterPicture quarter={kind} className="size-6" />
            {words.quarters[kind]}
          </span>
        </p>
        <p className="text-sm leading-snug">{words.effect[card]}</p>
        {play && !canNow && (
          <p className="text-sm leading-snug font-bold">{blockedReason(play, card)}</p>
        )}
        <div className="mt-1 flex min-h-touch flex-wrap items-center justify-between gap-2">
          <span className="flex min-w-0 flex-wrap items-center gap-x-1.5">
            {cost === 0 ? (
              <span className="font-bold">{text.free}</span>
            ) : (
              <ResourceChip resource={good} count={cost} missing={lacks} />
            )}
            {seat !== null && !hasQuarter(view, seat, kind) && (
              <span className="text-xs text-muted-foreground">({text.dearer(kind)})</span>
            )}
          </span>
          {play &&
            // A target is chosen on the board or in a dialog. The others are one tap.
            (isPlaced(card) || isAsking(card) ? (
              <Button
                {...button}
                disabled={play.busy || !canNow}
                onClick={() => (isPlaced(card) ? onPlace(card) : onAsk())}
              >
                {text.proclaim}
              </Button>
            ) : (
              <MoveButton
                {...button}
                move={moves[0]?.move ?? null}
                busy={play.busy}
                onMove={play.send}
              >
                {text.proclaim}
              </MoveButton>
            ))}
        </div>
      </div>
    </li>
  )
}

/** The three open edicts, for everybody: what each does and costs, and why not now. */
export const Edicts: OwnPanel['Panel'] = ({ view, play, onPlace }) => {
  const all = murallasOf(view)
  const [asking, setAsking] = useState<MurallasCard | null>(null)
  // The time ran out with the question open: forget it, or it would open again next turn.
  if (asking && movesFor(play, asking).length === 0) setAsking(null)
  if (!all) return null
  const gone = MURALLAS_CARD_VALUES.filter(card => all.proclaimed[card] > 0)
  return (
    <>
      <p className="text-sm text-muted-foreground">
        {text.about} {text.changes}
      </p>
      <ul className="divide-y divide-line">
        {QUARTERS.map(kind => (
          <Edict
            key={kind}
            view={view}
            card={all.board[kind]}
            play={play}
            onPlace={onPlace}
            onAsk={() => setAsking(all.board[kind])}
          />
        ))}
      </ul>
      {gone.length > 0 && (
        <p className="border-t border-line pt-2 text-sm text-muted-foreground">
          <span className="font-bold">{text.gone}:</span>{' '}
          {gone.map(card => text.times(card, all.proclaimed[card])).join(', ')}.
        </p>
      )}
      {asking && play && (
        <EdictDialog
          key={asking}
          card={asking}
          play={play}
          options={movesFor(play, asking).map(({ own, move }) => ({ edict: own.edict, move }))}
          onClose={() => setAsking(null)}
        />
      )}
    </>
  )
}

/** The three as pictures, on the button that everybody always sees. A gold edge: I can use it now. */
export const EdictsSign: NonNullable<OwnPanel['Sign']> = ({ view, play, brief }) => {
  const all = murallasOf(view)
  if (!all) return null
  return (
    <span className={cn('flex', brief ? 'mx-auto gap-1' : 'w-full justify-between gap-1')}>
      {QUARTERS.map(kind => {
        const card = all.board[kind]
        const canNow = movesFor(play, card).length > 0
        return (
          <span key={kind} className="flex shrink-0 items-center gap-1.5">
            <span
              className={cn(
                'block shrink-0 rounded-[4px]',
                brief ? 'w-[24px]' : 'w-[30px]',
                canNow && 'outline-2 outline-gold outline-solid'
              )}
            >
              <EdictPicture card={card} />
            </span>
            <span
              className={cn(
                brief
                  ? 'sr-only'
                  : 'w-min min-w-[3.4rem] shrink-0 text-left text-xs leading-tight font-bold'
              )}
            >
              {words.edicts[card]}
            </span>
            <span className="sr-only">{canNow && ` (${text.canNow})`}. </span>
          </span>
        )
      })}
    </span>
  )
}
