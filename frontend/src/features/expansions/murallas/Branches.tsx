import { ResourceChip } from '@/components/ResourceChip'
import { Button } from '@/components/ui/button'
import { ActionRow } from '@/features/game/hand/ActionRow'
import { countOf, kindsIn, missingFrom, totalOf } from '@/features/game/hand/resources'
import type { Play } from '@/features/game/screen/table'
import { whoIs } from '@/features/game/status/names'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { t } from '@/i18n/es'
import type { MurallasBranch } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import {
  BRANCHES,
  findMoves,
  isRuin,
  levelCost,
  LEVELS,
  murallasOf,
  ownMoves,
  standingOf,
  takesLandmark,
} from './facts'
import { siteOf } from './pieces'
import { Medal, Sign } from './signs'

const text = t.murallas.branch

/** Four steps, those that were taken in gold. The third has the mark of the landmark. */
export function Steps({ level, className }: { level: number; className?: string }) {
  return (
    <span aria-hidden className={cn('inline-flex items-center gap-[3px]', className)}>
      {LEVELS.cost.map((_, index) => (
        <span
          key={index}
          className={cn(
            'art h-[10px] w-[16px] rounded-[2px] border border-quill',
            index < level ? 'bg-gold' : 'bg-transparent',
            index === LEVELS.landmark - 1 && 'h-[15px]'
          )}
        />
      ))}
    </span>
  )
}

/** Why the branch cannot be raised now, or null when it can. */
function reasonOf({ view, moves }: Play, branch: MurallasBranch, lacksCards: boolean) {
  const { seat, public: all } = view
  const { phase } = all
  const level = murallasOf(all)?.levels[seat][branch] ?? 0
  if (level === LEVELS.top) return text.top
  if (!(phase.type === 'main' && phase.turn.active === seat)) return text.waits
  if (standingOf(all, seat).length === 0) return text.needsCity
  if (lacksCards) return null
  const isLegal = findMoves(
    ownMoves(moves?.moves.filter(move => move.type === 'expansion')),
    'improve'
  ).some(({ own }) => own.branch === branch)
  return !isLegal && takesLandmark(all, seat, branch) ? text.needsSite(branch) : null
}

function Branch({
  play,
  branch,
  onPlace,
}: {
  play: Play
  branch: MurallasBranch
  onPlace: (piece: string) => void
}) {
  const { view, names, busy, legal, send } = play
  const { seat, own, public: all } = view
  const murallas = murallasOf(all)
  if (!murallas) return null
  const level = murallas.levels[seat][branch]
  const holder = murallas.landmarks[branch]
  const price = levelCost(branch, level)
  const missing = missingFrom(own.resources, price)
  const options = findMoves(ownMoves(legal?.expansion), 'improve').filter(
    ({ own: move }) => move.branch === branch
  )
  const reason = reasonOf(play, branch, totalOf(missing) > 0)
  const ability = text.ability[branch]
  const hasIt = level >= LEVELS.ability
  const name = text.raiseNamed(branch, level + 1)
  const takes = takesLandmark(all, seat, branch)
  return (
    <ActionRow
      picture={<Medal name={branch} className="size-[42px]" />}
      title={t.murallas.branches[branch]}
      note={
        <span className="inline-flex items-center gap-2">
          <Steps level={level} />
          <span className="sr-only">{text.level(level)}</span>
        </span>
      }
      action={
        level < LEVELS.top &&
        // The level that takes a landmark needs a city for it, which is chosen on the board.
        (takes ? (
          <Button
            variant="secondary"
            className={cn('px-3', options.length > 0 && 'border-gold-ink')}
            aria-label={name}
            disabled={busy || options.length === 0}
            onClick={() => onPlace(siteOf(branch))}
          >
            {text.raise}
          </Button>
        ) : (
          <MoveButton
            variant="secondary"
            className={cn('px-3', options.length > 0 && 'border-gold-ink')}
            aria-label={name}
            move={options[0]?.move ?? null}
            busy={busy}
            onMove={send}
          >
            {text.raise}
          </MoveButton>
        ))
      }
    >
      {level < LEVELS.top && (
        <div className="flex flex-wrap items-center gap-x-1">
          {kindsIn(price).map(kind => (
            <ResourceChip
              key={kind}
              resource={kind}
              count={countOf(price, kind)}
              missing={countOf(missing, kind) > 0}
            />
          ))}
          {takes && <span className="text-sm font-bold text-gold-ink">{text.takes(branch)}</span>}
        </div>
      )}
      {reason && <p className="text-sm">{reason}</p>}
      <p className={cn('text-sm leading-snug', !hasIt && 'text-muted-foreground')}>
        <span className="font-bold">
          {ability.name} ({hasIt ? text.hasAbility : text.fromLevel}):
        </span>{' '}
        {ability.text}
      </p>
      {!takes && (
        <p className="text-sm leading-snug text-muted-foreground">
          {text.landmark(
            branch,
            holder && whoIs(names, seat, holder.seat),
            !!holder && isRuin(all, holder.corner)
          )}
        </p>
      )}
    </ActionRow>
  )
}

/** The three branches: how far, what the next level costs and gives, and who holds the landmark. */
export function Branches({ play, onPlace }: { play: Play; onPlace: (piece: string) => void }) {
  return (
    <section aria-label={text.title} className="mt-2 border-t border-line-strong pt-2">
      <h3 className="flex items-center gap-2 font-bold">
        <Sign name="improve" className="text-muted-foreground" />
        {text.title}
      </h3>
      <ul className="divide-y divide-line">
        {BRANCHES.map(branch => (
          <Branch key={branch} play={play} branch={branch} onPlace={onPlace} />
        ))}
      </ul>
    </section>
  )
}
