import { memo, useId } from 'react'
import { t } from '@/i18n/es'
import type { Board, Colour, Hex } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { shadowOf, type Density, type SpriteName } from '@/lib/art'
import { hexPath, layoutOf, placeKey, type Layout } from './geometry'
import { placeName } from './names'
import { boardStyle, Picture, Sprite, UNIT } from './Sprite'
import { sameTarget, type BoardTarget } from './aim'
import { inReadingOrder, useTabStop } from './arrows'

interface TargetsProps {
  board: Board
  targets: readonly BoardTarget[]
  /** They react and are not marked: see `BoardProps`. */
  quiet: readonly BoardTarget[]
  selection: BoardTarget | null
  pending: BoardTarget | null
  /** Colour of the player who chooses. */
  colour: Colour
  density: Density
}

const KINDS = ['settlement', 'city', 'road', 'robber'] as const
/** Size of the control in W. It only has to surround the drawing: a tap finds the nearest one. */
const CONTROL = { corner: 0.5, edge: 0.44, hex: 0.8 }
/** Up to this many places also get a glow: a few pale pieces are easy to miss. */
const FEW = 12
/** While the robber is in the player's hand it is above its shadow, in W. */
const LIFT = 0.06

/**
 * The offered places: real buttons, from the top of the board down, grouped by what goes there. Each
 * group is one stop of the Tab key, and the arrows go from place to place: see ./arrows.
 */
export const Targets = memo(function Targets(props: TargetsProps) {
  const { board, targets, quiet, selection, pending, colour, density } = props
  const hint = useId()
  const island = layoutOf(board)
  const { stopOf, handlers } = useTabStop(selection)
  const groups = KINDS.map(kind => {
    const offered = inReadingOrder(
      island,
      targets.filter(target => target.as === kind)
    )
    if (offered.length === 0) return null
    const stop = stopOf(offered)
    return (
      <div
        key={kind}
        role="group"
        aria-label={t.board.places(kind)}
        aria-describedby={hint}
        className="animate-fade-in"
        {...handlers}
      >
        {offered.map(target => (
          <Target
            key={placeKey(target)}
            island={island}
            target={target}
            name={placeName(board, target)}
            selected={sameTarget(target, selection)}
            isStop={target === stop}
            lit={offered.length <= FEW}
            colour={colour}
            density={density}
          />
        ))}
      </div>
    )
  })
  return (
    <>
      <div aria-hidden>
        {quiet.map(target => (
          <div
            key={`${target.as} ${placeKey(target)}`}
            data-mark={placeKey(target)}
            className="group"
          >
            <Mark island={island} target={target} state="quiet" colour={colour} density={density} />
          </div>
        ))}
      </div>
      {groups}
      <p id={hint} hidden>
        {t.board.placesHint}
      </p>
      {pending && (
        <div aria-hidden data-pending={placeKey(pending)}>
          <Mark
            island={island}
            target={pending}
            state="pending"
            colour={colour}
            density={density}
          />
        </div>
      )}
    </>
  )
})

interface TargetProps {
  island: Layout
  target: BoardTarget
  name: string
  selected: boolean
  /** The one of its group that the Tab key reaches. */
  isStop: boolean
  lit: boolean
  colour: Colour
  density: Density
}

const Target = memo(
  function Target(props: TargetProps) {
    const { island, target, name, selected, isStop, lit, colour, density } = props
    const { x, y } = island.placePoint(target)
    const size = CONTROL[target.at]
    return (
      <div data-mark={placeKey(target)} className="group">
        <button
          type="button"
          data-target={placeKey(target)}
          aria-label={name}
          aria-pressed={selected}
          tabIndex={isStop ? 0 : -1}
          className={cn(
            'pointer-events-auto absolute rounded-full outline-none',
            target.at !== 'hex' &&
              'focus-visible:shadow-[0_0_0_5px_var(--color-ink),0_0_0_13px_var(--color-gold),0_0_0_18px_var(--color-ink)]'
          )}
          style={{
            ...boardStyle({ x: x - size / 2, y: y - size / 2 }),
            width: size * UNIT,
            height: size * UNIT,
          }}
        />
        {target.at === 'hex' && <HexFocus island={island} hex={target.id} />}
        <Mark
          island={island}
          target={target}
          state={selected ? 'selected' : lit ? 'lit' : 'offered'}
          colour={colour}
          density={density}
        />
      </div>
    )
  },
  (a, b) =>
    a.island === b.island &&
    a.name === b.name &&
    a.selected === b.selected &&
    a.isStop === b.isStop &&
    a.lit === b.lit &&
    a.colour === b.colour &&
    a.density === b.density &&
    a.target.as === b.target.as &&
    sameTarget(a.target, b.target)
)

interface MarkProps extends Omit<TargetProps, 'name' | 'selected' | 'isStop' | 'lit'> {
  state: 'offered' | 'lit' | 'quiet' | 'selected' | 'pending'
}

/**
 * A pale piece where it may go, the whole piece under the mouse, and with a halo where the player
 * chose. While its move is on its way the piece already looks built and only the halo breathes.
 */
function Mark({ island, target, state, colour, density }: MarkProps) {
  const { edgeRuns, placePoint, robberPoint } = island
  const isWhole = state === 'selected' || state === 'pending'
  const breath = state === 'pending' ? 'animate-breathe [animation-delay:400ms]' : undefined
  if (target.as === 'robber') {
    // HexMarks paints the offer, under the pieces.
    if (!isWhole) return null
    const foot = robberPoint(target.id)
    const lifted = { x: foot.x, y: foot.y - LIFT }
    const shadow = shadowOf('pieces/robber')
    return (
      <>
        {shadow && <Picture name={shadow} {...foot} density={density} />}
        <Picture name="pieces/robber-selected" {...lifted} density={density} className={breath} />
        <Picture name="pieces/robber" {...lifted} density={density} />
      </>
    )
  }
  const point = placePoint(target)
  const run = target.as === 'road' ? edgeRuns[target.id] : null
  const piece: SpriteName = run
    ? `pieces/road-${colour}-${run}`
    : `pieces/${target.as as 'settlement' | 'city'}-${colour}`
  const halo: SpriteName = run
    ? `pieces/road-selected-${run}`
    : `pieces/${target.as as 'settlement' | 'city'}-selected`
  if (isWhole) {
    return (
      <>
        <Picture name={halo} {...point} density={density} className={breath} />
        <Sprite name={piece} {...point} density={density} />
      </>
    )
  }
  return (
    <>
      {state === 'lit' && (
        <Picture name={halo} {...point} density={density} className="opacity-60" />
      )}
      <Picture
        name={piece}
        {...point}
        density={density}
        className={cn(
          'transition-opacity duration-press group-data-aimed:opacity-100',
          state === 'quiet' ? 'opacity-0' : 'opacity-60'
        )}
      />
    </>
  )
}

const outline = ({ hexCentres }: Layout, hex: Hex, scale: number) => ({
  d: hexPath(scale * UNIT),
  transform: `translate(${hexCentres[hex].x * UNIT} ${hexCentres[hex].y * UNIT})`,
})

const HexFocus = ({ island, hex }: { island: Layout; hex: Hex }) => (
  <svg
    aria-hidden
    className="absolute top-0 left-0 size-px overflow-visible fill-none opacity-0 group-has-focus-visible:opacity-100"
    strokeLinejoin="round"
  >
    <path {...outline(island, hex, 0.98)} className="stroke-ink" strokeWidth={18} />
    <path {...outline(island, hex, 0.98)} className="stroke-gold" strokeWidth={8} />
  </svg>
)

/** The hexes where the robber may go: a gold band inside the frame, under roads and buildings. */
export const HexMarks = memo(function HexMarks({
  board,
  targets,
}: Pick<TargetsProps, 'board' | 'targets'>) {
  const island = layoutOf(board)
  const hexes = targets.filter(({ at }) => at === 'hex')
  if (hexes.length === 0) return null
  return (
    <svg
      className="absolute top-0 left-0 size-px animate-fade-in overflow-visible fill-none"
      strokeLinejoin="round"
    >
      {hexes.map(target => (
        <g key={target.id} data-mark={placeKey(target)} className="group">
          <path {...outline(island, target.id, 0.83)} className="stroke-ink" strokeWidth={22} />
          <path
            {...outline(island, target.id, 0.83)}
            className="stroke-gold group-data-aimed:fill-player-white/40"
            strokeWidth={13}
          />
        </g>
      ))}
    </svg>
  )
})
