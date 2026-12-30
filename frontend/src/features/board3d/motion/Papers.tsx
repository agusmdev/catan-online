import { Crest } from '@/components/Crest'
import { GameIcon } from '@/components/GameIcon'
import { AwardPicture, CardPicture } from '@/features/game/hand/art'
import { reducedMotion, type Stage } from '@/features/game/motion/stage'
import { at, fadeAt, IN_OUT, OUT, sceneClass, useScene } from '@/features/game/motion/useScene'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type PublicView, type Seat } from '@/lib/engine/contract'
import { painting } from '@/lib/painting'
import { cn } from '@/lib/utils'
import { TIME, type Anchor, type Paper } from './story'

interface PaperSceneProps {
  stage: Stage
  id: number
  paper: Paper
  view: PublicView
  me: Seat | null
  names: string[]
}
type PaperProps<Kind extends Paper['kind']> = Omit<PaperSceneProps, 'paper'> & {
  paper: Extract<Paper, { kind: Kind }>
}

/** What goes over the panels while the scene plays below: cards, awards and what they mean. */
export function PaperScene({ paper, ...rest }: PaperSceneProps) {
  switch (paper.kind) {
    case 'sum':
      return <Sum paper={paper} {...rest} />
    case 'card':
      return <Card paper={paper} {...rest} />
    case 'played':
      return <Played paper={paper} {...rest} />
    case 'gain':
      return <Gain paper={paper} {...rest} />
    case 'award':
      return <Award paper={paper} {...rest} />
    case 'victory':
      return <Victory paper={paper} {...rest} />
  }
}

type Point = { x: number; y: number }
const nameOf = (anchor: Anchor) =>
  'bank' in anchor ? `bank-${anchor.bank}` : 'seat' in anchor ? `seat-${anchor.seat}` : anchor.lies
const label = 'surface-vellum rounded-lg border border-line-strong shadow-float'

/** A thing of paper lies on the table, is lifted, and lies down again somewhere else. */
function carry(element: HTMLElement, from: Point, to: Point, options: CarryOptions) {
  const { side, duration, delay, lift, spin = 0, grow = 1.22 } = options
  const [far, across] = [Math.hypot(to.x - from.x, to.y - from.y) || 1, 0.09]
  const bend = {
    x: (-(to.y - from.y) / far) * Math.min(60, far * across) * side,
    y: ((to.x - from.x) / far) * Math.min(60, far * across) * side,
  }
  const lying = 'perspective(700px) translate(0, 0) scale(0.82) rotateX(34deg)'
  const timing = { duration, delay, fill: 'backwards' as const }
  const way = element.animate(
    [
      { transform: at(from), opacity: 0, easing: 'linear' },
      { transform: at(from), opacity: 1, offset: 0.1, easing: 'cubic-bezier(0.55, 0, 0.25, 1)' },
      { transform: at(to), opacity: 1, offset: 0.88 },
      { transform: at(to), opacity: 0 },
    ],
    timing
  )
  const paper = element.querySelector('[data-part=paper]')?.animate(
    [
      { transform: `${lying} rotateZ(${side * -7}deg) rotateY(0deg)`, easing: OUT },
      {
        transform: `perspective(700px) translate(${bend.x}px, ${bend.y - lift}px) scale(${grow}) rotateX(6deg) rotateZ(${side * 5}deg) rotateY(${spin / 2}deg)`,
        offset: 0.42,
        easing: 'cubic-bezier(0.5, 0, 0.6, 1)',
      },
      { transform: `${lying} rotateZ(${side * 2}deg) rotateY(${spin}deg)`, offset: 0.88 },
      { transform: `${lying} rotateZ(${side * 2}deg) rotateY(${spin}deg)` },
    ],
    timing
  )
  // The shadow stays on the table: the space between them is the height.
  const shade = element.querySelector('[data-part=shade]')?.animate(
    [
      { transform: 'translate(0, 3px) scale(0.8)', opacity: 0.55, easing: OUT },
      {
        transform: `translate(${bend.x + 12}px, ${bend.y + 16}px) scale(1.1)`,
        opacity: 0.26,
        offset: 0.42,
        easing: 'cubic-bezier(0.5, 0, 0.6, 1)',
      },
      { transform: 'translate(0, 2px) scale(0.8)', opacity: 0.55, offset: 0.88 },
      { transform: 'translate(0, 2px) scale(0.8)', opacity: 0.55 },
    ],
    timing
  )
  return [way, ...(paper ? [paper] : []), ...(shade ? [shade] : [])]
}
interface CarryOptions {
  side: number
  duration: number
  delay: number
  /** Pixels over the table. */
  lift: number
  /** Degrees around its height, in all. */
  spin?: number
  grow?: number
}

const Shade = ({ className }: { className?: string }) => (
  <div
    data-part="shade"
    className={cn('absolute inset-0 rounded-md bg-ink opacity-40 blur-[5px]', className)}
  />
)
const Back = ({ development = false }: { development?: boolean }) => (
  <img
    {...painting(development ? 'cards/back-development' : 'cards/back-resource', 210)}
    sizes="8rem"
    alt=""
    className="block aspect-2/3 w-full"
  />
)

/** From hand to hand, or to and from the bank. Its back hides what this viewer may not know. */
function Card({ stage, id, paper }: PaperProps<'card'>) {
  const { card, from, to, side } = paper
  const ref = useScene(stage, id, element =>
    carry(element, stage.spot(from), stage.spot(to), {
      side,
      duration: TIME.card,
      delay: paper.at,
      lift: 30,
    })
  )
  return (
    <div
      ref={ref}
      data-paper
      data-motion="card"
      data-card-shown={card ?? 'back'}
      data-from={nameOf(from)}
      data-to={nameOf(to)}
      className={cn(sceneClass, 'w-11 md:w-14')}
    >
      <Shade />
      <div data-part="paper" className="relative">
        {card ? <CardPicture card={card} /> : <Back development={'bank' in from} />}
      </div>
    </div>
  )
}

/** Somebody plays a development card: it rises from their place, turns over and is read. */
function Played({ stage, id, paper }: PaperProps<'played'>) {
  const { card, from } = paper
  const ref = useScene(stage, id, element => {
    const board = stage.free()
    if (!board) return []
    const start = stage.spot(from)
    const way = 0.62
    const stop = {
      x: start.x + (board.x - start.x) * way,
      y: start.y + (board.y - start.y) * way,
    }
    if (reducedMotion()) return [fadeAt(element, at(stop), TIME.played, paper.at)]
    const timing = { duration: TIME.played, delay: paper.at, fill: 'backwards' as const }
    const turning = element.querySelector('[data-part=paper]')
    return [
      element.animate(
        [
          { transform: at(start, 0.42), opacity: 0, easing: 'linear' },
          { transform: at(start, 0.46), opacity: 1, offset: 0.06, easing: OUT },
          { transform: at(stop), opacity: 1, offset: 0.42 },
          { transform: at(stop), opacity: 1, offset: 0.86, easing: OUT },
          { transform: at(stop, 0.9), opacity: 0 },
        ],
        timing
      ),
      ...(turning
        ? [
            turning.animate(
              [
                { transform: 'perspective(800px) rotateX(24deg) rotateY(180deg)', easing: OUT },
                { transform: 'perspective(800px) rotateX(0deg) rotateY(0deg)', offset: 0.46 },
                { transform: 'perspective(800px) rotateX(0deg) rotateY(0deg)' },
              ],
              timing
            ),
          ]
        : []),
    ]
  })
  return (
    <div
      ref={ref}
      data-paper
      data-motion="played"
      data-card-shown={card}
      className={cn(sceneClass, 'w-24 md:w-32')}
    >
      <Shade className="translate-x-2 translate-y-4 blur-[9px]" />
      <div data-part="paper" className="relative transform-3d">
        <CardPicture card={card} className="backface-hidden" />
        <div className="absolute inset-0 rotate-y-180 backface-hidden">
          <Back development />
        </div>
      </div>
    </div>
  )
}

/**
 * The dice of the screen wait until the thrown ones lie in their place, and then show the sum. When
 * the screen does not keep them, as before the first turn, the sum stands beside the thrown dice.
 */
function Sum({ stage, id, paper, view }: PaperProps<'sum'>) {
  const { dice, seat, stays } = paper
  const sum = dice[0] + dice[1]
  const duration = TIME.diceLeave - paper.at + 80
  const ref = useScene(stage, id, element => {
    const isStill = reducedMotion()
    const own = stays ? stage.element('[data-table=dice]') : null
    if (own) {
      // It keeps its place, and whoever cannot see still reads it at once: only the eye waits.
      const [hidden, end] = [TIME.diceRest, TIME.diceRest + TIME.diceSwap]
      if (isStill) return []
      return [
        own.animate([{ opacity: 0 }, { opacity: 0, offset: hidden / end }, { opacity: 1 }], end),
      ]
    }
    const spot = stage.sumSpot() ?? stage.free()
    if (!spot) return []
    if (isStill) return [fadeAt(element, at(spot), duration)]
    const { x, y } = spot
    const low = { x, y: y + 12 }
    return [
      element.animate(
        [
          { transform: at(low, 0.7), opacity: 0, easing: OUT },
          { transform: at(spot), opacity: 1, offset: 0.24 },
          { transform: at(spot), opacity: 1, offset: 0.86, easing: OUT },
          { transform: at(low, 0.92), opacity: 0 },
        ],
        { duration, delay: paper.at }
      ),
    ]
  })
  return (
    <div
      ref={ref}
      data-paper
      data-motion="dice"
      data-values={dice.join()}
      className={cn(sceneClass, label, 'flex items-center gap-2 px-3 py-1')}
    >
      <Crest colour={view.players[seat].colour} className="h-7" />
      <span className={cn('font-display text-3xl leading-none', sum === 7 && 'text-link')}>
        {sum}
      </span>
    </div>
  )
}

/** What the land gave to a player, next to their place, while the goods arrive. */
function Gain({ stage, id, paper }: PaperProps<'gain'>) {
  const { seat, cards } = paper
  const ref = useScene(stage, id, element => {
    const box = stage.box({ seat })
    const all = stage.free()
    if (!box || !all) return []
    // On the side of the table, so that it covers nothing of the place itself.
    const isAbove = box.y > all.y
    const half = { w: element.offsetWidth / 2 + 6, h: element.offsetHeight / 2 }
    const edges = [all.x - all.w / 2 + half.w, all.x + all.w / 2 - half.w]
    const spot = {
      x: Math.min(Math.max(edges[0], box.x), Math.max(...edges)),
      y: box.y + (box.h / 2 + half.h - 4) * (isAbove ? -1 : 1),
    }
    if (reducedMotion()) return [fadeAt(element, at(spot), TIME.gain, paper.at)]
    const inside = { x: spot.x, y: spot.y + (isAbove ? 10 : -10) }
    // The place itself answers with one short pulse, over it and without touching it.
    const ring = element.nextElementSibling
    const pulse =
      ring instanceof HTMLElement
        ? [
            ring.animate(
              [
                { transform: `${at(box)} scale(0.98)`, opacity: 0, easing: OUT },
                { transform: `${at(box)} scale(1.01)`, opacity: 1, offset: 0.25 },
                { transform: `${at(box)} scale(1.05)`, opacity: 0 },
              ],
              { duration: 620, delay: paper.at }
            ),
          ]
        : []
    if (ring instanceof HTMLElement) {
      ring.style.width = `${box.w}px`
      ring.style.height = `${box.h}px`
    }
    return [
      ...pulse,
      element.animate(
        [
          { transform: at(inside, 0.86), opacity: 0, easing: OUT },
          { transform: at(spot), opacity: 1, offset: 0.2 },
          { transform: at(spot), opacity: 1, offset: 0.84, easing: OUT },
          { transform: at(inside, 0.96), opacity: 0 },
        ],
        { duration: TIME.gain, delay: paper.at }
      ),
    ]
  })
  return (
    <>
      <div
        ref={ref}
        data-paper
        data-motion="gain"
        data-to={`seat-${seat}`}
        className={cn(sceneClass, label, 'flex items-center gap-2.5 px-2.5 py-1')}
      >
        {RESOURCE_VALUES.map(card => {
          const count = cards[card]
          return count ? (
            <span key={card} className="flex items-center gap-0.5 font-bold">
              <span className="text-success">+{count}</span>
              <GameIcon name={card} className="size-6" />
            </span>
          ) : null
        })}
      </div>
      <div
        data-paper
        className={cn(
          sceneClass,
          'rounded-lg border-2 border-gold shadow-[0_0_18px_2px_var(--color-gold),inset_0_0_14px_var(--color-gold)]'
        )}
      />
    </>
  )
}

/** The award goes from the old owner to the new one. The first time it comes from the table. */
function Award({ stage, id, paper }: PaperProps<'award'>) {
  const { award, from, to } = paper
  const ref = useScene(stage, id, element => {
    const board = stage.free()
    if (!board) return []
    const spot = (seat: Seat | null) => (seat === null ? board : stage.spot({ seat }))
    const end = spot(to)
    if (reducedMotion()) return [fadeAt(element, at(end), TIME.award, paper.at)]
    return carry(element, spot(from), end, {
      side: 1,
      duration: TIME.award,
      delay: paper.at,
      lift: 46,
      spin: 360,
      grow: 1.7,
    })
  })
  const name = (seat: Seat | null) => (seat === null ? 'board' : `seat-${seat}`)
  return (
    <div
      ref={ref}
      data-paper
      data-motion="award"
      data-award={award}
      data-from={name(from)}
      data-to={name(to)}
      className={sceneClass}
    >
      <Shade className="rounded-full" />
      <div data-part="paper" className="relative">
        <AwardPicture award={award} className="size-20" />
      </div>
    </div>
  )
}

/** The name of the winner, once the eye has found their towns. */
function Victory({ stage, id, paper, view, me, names }: PaperProps<'victory'>) {
  const { winner } = paper
  const text = t.game.screen.over
  const ref = useScene(stage, id, element => {
    const board = stage.free()
    if (!board) return []
    // Below the towns, on the wood in front of the island.
    const spot = { x: board.x, y: board.y + board.h / 2 - element.offsetHeight / 2 - 10 }
    if (reducedMotion()) return [fadeAt(element, at(board), 1400)]
    const duration = TIME.victory
    // What no longer matters steps back, and is there again with the first tap.
    const panels = stage.element('.t3-table')
    const crest = element.querySelector('[data-part=crest]')
    return [
      element.animate(
        [
          { transform: at(spot, 0.94), opacity: 0 },
          { transform: at(spot, 0.94), opacity: 0, offset: 0.3, easing: OUT },
          { transform: at(spot), opacity: 1, offset: 0.4 },
          { transform: at(spot), opacity: 1, offset: 0.94, easing: OUT },
          { transform: at(spot, 0.98), opacity: 0 },
        ],
        duration
      ),
      ...(panels
        ? [
            panels.animate(
              [
                { opacity: 1, easing: OUT },
                { opacity: 0.08, offset: 0.12 },
                { opacity: 0.08, offset: 0.9, easing: OUT },
                { opacity: 1 },
              ],
              duration
            ),
          ]
        : []),
      ...(crest
        ? [
            // It is stamped on: large, then still.
            crest.animate([{ transform: 'scale(1.9) rotate(-10deg)', opacity: 0 }, {}], {
              delay: duration * 0.33,
              duration: 340,
              easing: IN_OUT,
              fill: 'backwards',
            }),
          ]
        : []),
    ]
  })
  return (
    <div
      ref={ref}
      data-paper
      data-motion="victory"
      data-winner={winner}
      className={cn(sceneClass, label, 'w-max max-w-[min(90%,26rem)] overflow-clip text-center')}
    >
      <div className="braid border-t-0" />
      <div className="flex items-center gap-3 px-5 pt-1.5 pb-2.5">
        <span data-part="crest" className="block">
          <Crest colour={view.players[winner].colour} className="h-11" />
        </span>
        <p className="font-display text-2xl text-balance">
          {winner === me ? text.youWon : text.won(names[winner])}
        </p>
      </div>
    </div>
  )
}
