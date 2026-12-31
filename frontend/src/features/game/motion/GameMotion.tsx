import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from 'react'
import { Crest } from '@/components/Crest'
import { DieFace, SpriteFace } from '@/components/DiceRoll'
import { layoutOf, type Layout, type Place } from '@/features/board/geometry'
import { UNIT } from '@/features/board/Sprite'
import { t } from '@/i18n/es'
import { BOARD_ART, pictureUrl, sprite, type SpriteName } from '@/lib/art'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { useGameSteps, type GameStep } from '@/lib/socket/hooks'
import { cn } from '@/lib/utils'
import { AwardPicture, CardPicture } from '../hand/art'
import { PaperScene } from '@/features/board3d/motion/Papers'
import { cardDelay, piecesOf, TIME, type Scene } from './scenes'
import { useLocalSteps } from './source'
import { reducedMotion, Stage, type Shown } from './stage'
import { at, fadeAt, IN_OUT, OUT, sceneClass, useScene } from './useScene'

/** Makes the stage, and says whether the dice still roll and whether the end of the game is shown. */
export function useStage() {
  const [stage] = useState(() => new Stage())
  const isCelebrating = useSyncExternalStore(stage.subscribe, stage.isCelebrating, () => false)
  const isThrowing = useSyncExternalStore(stage.subscribe, stage.isThrowing, () => false)
  return { stage, setBoard: stage.setBoard, isCelebrating, isThrowing }
}

interface GameMotionProps {
  stage: Stage
  view: PublicView
  /** The seat of the viewer, or null for a spectator. */
  me: Seat | null
  names: string[]
}

/**
 * Plays what happens in the game over the table, which already shows the result. Nothing waits for
 * it and nothing in it takes a tap; any tap or key ends it. Put it at the root of the table: it
 * finds players and cards by `data-plate`, `data-hand`, `data-card` and `data-table`.
 */
export function GameMotion({ stage, view, me, names }: GameMotionProps) {
  const layer = useRef<HTMLDivElement>(null)
  const shown = useSyncExternalStore(stage.subscribe, stage.getShown, stage.getShown)

  useLayoutEffect(() => {
    stage.setLayer(layer.current)
    return () => stage.setLayer(null)
  }, [stage])

  const onStep = (step: GameStep) => {
    // For the tests: every step that came, in order.
    const isWatched = step.type === 'move' && step.watched
    layer.current?.setAttribute('data-step', [step.type, step.seq, isWatched].join(' '))
    stage.perform(step, me)
  }
  useGameSteps(onStep)
  useLocalSteps(step => {
    onStep(step)
    return stage.told()
  })

  useEffect(() => {
    const clear = () => stage.clear()
    const leave = () => stage.leave()
    // Capture, but never stop it: the same tap still does what it is for.
    const listening = { capture: true, passive: true }
    window.addEventListener('click', leave, listening)
    window.addEventListener('keydown', leave, listening)
    document.addEventListener('visibilitychange', clear)
    return () => {
      window.removeEventListener('click', leave, listening)
      window.removeEventListener('keydown', leave, listening)
      document.removeEventListener('visibilitychange', clear)
      clear()
    }
  }, [stage])

  return (
    <div
      ref={layer}
      aria-hidden
      data-testid="motion"
      className="pointer-events-none absolute inset-0 z-hud overflow-clip"
    >
      {shown.map(scene => {
        switch (scene.kind) {
          case 'dice':
            return <DiceScene key={scene.id} stage={stage} {...scene} view={view} />
          case 'drawn':
            return <DrawnScene key={scene.id} stage={stage} {...scene} view={view} />
          case 'card':
            return <CardScene key={scene.id} stage={stage} {...scene} />
          case 'piece':
            return <PieceScene key={scene.id} stage={stage} {...scene} view={view} />
          case 'award':
            return <AwardScene key={scene.id} stage={stage} {...scene} />
          case 'paper':
            return <PaperScene key={scene.id} stage={stage} {...scene} {...{ view, me, names }} />
          case 'victory':
            return <VictoryScene key={scene.id} stage={stage} {...scene} {...{ view, me, names }} />
        }
      })}
    </div>
  )
}

type SceneProps<Kind extends Scene['kind']> = { stage: Stage } & Extract<Shown, { kind: Kind }>

const PAINTS = ['ivory', 'red'] as const

/** A die in the air. It is seen only while it rolls. */
function DieFrame({ name }: { name: SpriteName }) {
  const { size, style } = sprite(name, '1x')
  return (
    <span
      className="art absolute -inset-1 m-auto opacity-0"
      style={{ aspectRatio: `${size[0]} / ${size[1]}`, ...style }}
    />
  )
}

/** The dice fall on the board, with their sum at once, and go to their place on the table. */
function DiceScene({
  stage,
  id,
  seat,
  dice,
  stays,
  own,
  view,
}: SceneProps<'dice'> & { view: PublicView }) {
  const sum = dice[0] + dice[1]
  const ref = useScene(stage, id, element => {
    const board = stage.locate('board')
    if (!board) return []
    if (reducedMotion()) return [fadeAt(element, at(board), TIME.dice)]
    const home = stays ? stage.find('[data-table=dice]') : null
    const last = home ? at(home, home.h / element.offsetHeight) : at(board, 0.96)
    const whole = element.animate(
      [
        { transform: at(board, 0.92), opacity: 0, easing: OUT },
        { transform: at(board), opacity: 1, offset: 0.12 },
        { transform: at(board), opacity: 1, offset: 0.7, easing: IN_OUT },
        { transform: last, opacity: 0 },
      ],
      TIME.dice
    )
    const falls = [...element.querySelectorAll<HTMLElement>('[data-die]')].flatMap((die, index) => {
      const delay = index * TIME.secondDie
      const side = index ? 1 : -1
      const [face, ...frames] = die.children
      const seen = (part: Element, opacity: number, start: number, duration: number) =>
        part.animate([{ opacity }, { opacity }], { delay: start, duration })
      return [
        die.animate(
          [{ transform: `translate(${side * 34}px, -48px) rotate(${side * 150}deg)` }, {}],
          { duration: TIME.fall, delay, easing: OUT, fill: 'backwards' }
        ),
        seen(face, 0, 0, delay + frames.length * TIME.frame),
        ...frames.map((frame, turn) => seen(frame, 1, delay + turn * TIME.frame, TIME.frame)),
      ]
    })
    return [whole, ...falls]
  })
  return (
    <div
      ref={ref}
      data-motion="dice"
      data-values={dice.join()}
      data-own-die={own?.sprite}
      className={cn(
        sceneClass,
        'surface-vellum flex items-center gap-3 rounded-lg border border-line-strong px-4 py-2 shadow-float'
      )}
    >
      <Crest colour={view.players[seat].colour} className="h-9" />
      {PAINTS.map((paint, index) => (
        <span key={paint} data-die className="relative h-[52px]">
          <DieFace value={dice[index]} paint={paint} />
          {BOARD_ART.dice.frames.map(frame => (
            <DieFrame key={frame} name={`dice/${paint}-${frame}`} />
          ))}
        </span>
      ))}
      {own && (
        <span data-die className="relative h-[52px]">
          <SpriteFace name={own.sprite} />
          {own.frames.map(frame => (
            <DieFrame key={frame} name={frame} />
          ))}
        </span>
      )}
      <span className={cn('min-w-8 text-center font-display text-4xl', sum === 7 && 'text-link')}>
        {sum}
      </span>
    </div>
  )
}

/** A card is turned over on the board, with the two dice that it stands for. */
function DrawnScene({
  stage,
  id,
  seat,
  dice,
  picture,
  view,
}: SceneProps<'drawn'> & { view: PublicView }) {
  const ref = useScene(stage, id, element => {
    const board = stage.locate('board')
    if (!board) return []
    if (reducedMotion()) return [fadeAt(element, at(board), TIME.drawn)]
    return [
      element.animate(
        [
          { transform: `${at(board, 0.9)} rotateY(80deg)`, opacity: 0, easing: OUT },
          { transform: at(board), opacity: 1, offset: 0.18 },
          { transform: at(board), opacity: 1, offset: 0.85, easing: IN_OUT },
          { transform: at(board, 0.96), opacity: 0 },
        ],
        TIME.drawn
      ),
    ]
  })
  return (
    <div
      ref={ref}
      data-motion="drawn"
      data-values={dice.join()}
      className={cn(sceneClass, 'w-40 drop-shadow-lg')}
    >
      <img src={pictureUrl(picture)} alt="" className="art block aspect-2/3 w-full" />
      {/* The band of plain vellum that the picture leaves for them: assets/src/cards/README.md. */}
      <span className="absolute inset-x-[20%] top-[76%] flex h-[20%] items-center justify-center gap-1.5">
        {PAINTS.map((paint, index) => (
          <span key={paint} className="h-[36px]">
            <DieFace value={dice[index]} paint={paint} />
          </span>
        ))}
      </span>
      <Crest colour={view.players[seat].colour} className="absolute -top-3 -left-3 h-9" />
    </div>
  )
}

const spotName = (spot: SceneProps<'card'>['from']) =>
  spot === 'board' ? spot : 'hex' in spot ? `hex-${spot.hex}` : `seat-${spot.seat}`

/** A card goes from a hex to who gets it, or from hand to hand. Its back hides what is secret. */
function CardScene({ stage, id, card, from, to, order, afterDice }: SceneProps<'card'>) {
  const ref = useScene(stage, id, element => {
    const start = stage.locate(from)
    const end = stage.locate(to)
    if (!start || !end) return []
    const shift = ((order % 3) - 1) * 12
    const lifted = { x: start.x + shift, y: start.y - 22 }
    return [
      element.animate(
        [
          { transform: at(start, 0.5), opacity: 0, easing: OUT },
          { transform: at(lifted), opacity: 1, offset: 0.3, easing: IN_OUT },
          { transform: at(end, 0.9), opacity: 1, offset: 0.88 },
          { transform: at(end, 0.7), opacity: 0 },
        ],
        {
          duration: TIME.card,
          delay: cardDelay(order, afterDice),
        }
      ),
    ]
  })
  return (
    <div
      ref={ref}
      data-motion="card"
      data-card-shown={card ?? 'back'}
      data-from={spotName(from)}
      data-to={spotName(to)}
      className={cn(sceneClass, 'w-10 md:w-12')}
    >
      {card ? (
        <CardPicture card={card} />
      ) : (
        <img
          src={pictureUrl('cards/back-resource')}
          alt=""
          className="art block aspect-2/3 w-full"
        />
      )}
    </div>
  )
}

/** Moves a piece of the board around its own foot. Its element lies on the corner of the world. */
function around({ placePoint }: Layout, place: Place, change: string) {
  const { x, y } = placePoint(place)
  return `translate(${x * UNIT}px, ${y * UNIT}px) ${change} translate(${-x * UNIT}px, ${-y * UNIT}px)`
}

/** Somebody else's piece comes down on the board. The player's own is there: it only settles. */
function PieceScene({ stage, id, place, own, view }: SceneProps<'piece'> & { view: PublicView }) {
  const island = layoutOf(view.board)
  const ref = useScene(stage, id, () => {
    const piece = stage.piece(place)
    if (!piece) return []
    if (reducedMotion()) return own ? [] : [piece.animate([{ opacity: 0 }, {}], TIME.fade)]
    const start = own
      ? { transform: around(island, place, 'scale(1.14)') }
      : { transform: around(island, place, 'translateY(-46px) scale(1.3)'), opacity: 0 }
    return [
      piece.animate([start, { transform: around(island, place, 'scale(1)') }], {
        duration: TIME.piece,
        easing: OUT,
      }),
    ]
  })
  return <div ref={ref} data-motion="piece" data-place={`${place.at}-${place.id}`} data-own={own} />
}

/** The award goes from the old owner to the new one. The first time it comes from the board. */
function AwardScene({ stage, id, award, from, to }: SceneProps<'award'>) {
  const ref = useScene(stage, id, element => {
    const start = stage.locate(from)
    const end = stage.locate(to)
    if (!start || !end) return []
    if (reducedMotion()) return [fadeAt(element, at(end), TIME.award)]
    return [
      element.animate(
        [
          { transform: at(start, 0.5), opacity: 0, easing: OUT },
          { transform: at(start), opacity: 1, offset: 0.2 },
          { transform: at(start), opacity: 1, offset: 0.35, easing: IN_OUT },
          { transform: at(end), opacity: 1, offset: 0.85, easing: OUT },
          { transform: at(end, 0.5), opacity: 0 },
        ],
        TIME.award
      ),
    ]
  })
  return (
    <div
      ref={ref}
      data-motion="award"
      data-award={award}
      data-from={spotName(from)}
      data-to={spotName(to)}
      className={sceneClass}
    >
      <AwardPicture award={award} className="size-20" />
    </div>
  )
}

/** The winner's pieces rise one after another, and their crest is stamped over the board. */
function VictoryScene({
  stage,
  id,
  winner,
  view,
  me,
  names,
}: SceneProps<'victory'> & { view: PublicView; me: Seat | null; names: string[] }) {
  const text = t.game.screen.over
  const ref = useScene(stage, id, element => {
    const board = stage.locate('board')
    if (!board) return []
    if (reducedMotion()) return [fadeAt(element, at(board), TIME.victory)]
    const banner = element.animate(
      [
        // The board has the first word: the banner would cover the pieces.
        { transform: at(board, 0.92), opacity: 0 },
        { transform: at(board, 0.92), opacity: 0, offset: 0.33, easing: OUT },
        { transform: at(board), opacity: 1, offset: 0.48 },
        { transform: at(board), opacity: 1, offset: 0.93 },
        { transform: at(board), opacity: 0 },
      ],
      TIME.victory
    )
    const crest = element
      .querySelector('[data-crest]')
      ?.animate([{ transform: 'scale(2.2) rotate(-14deg)', opacity: 0 }, {}], {
        delay: 480,
        duration: 280,
        easing: OUT,
        fill: 'backwards',
      })
    const island = layoutOf(view.board)
    const pieces = piecesOf(view, winner).flatMap((place, index) => {
      const rest = { transform: around(island, place, 'scale(1)'), easing: OUT }
      const up = {
        transform: around(island, place, 'translateY(-14px) scale(1.35)'),
        easing: IN_OUT,
      }
      const timing = { duration: 380, delay: Math.min(index * 30, 180) }
      return stage.piece(place)?.animate([rest, up, rest], timing) ?? []
    })
    return [banner, ...(crest ? [crest] : []), ...pieces]
  })
  return (
    <div
      ref={ref}
      data-motion="victory"
      data-winner={winner}
      className={cn(
        sceneClass,
        'surface-vellum w-max max-w-[min(90%,26rem)] overflow-clip rounded-lg border border-line-strong text-center shadow-float'
      )}
    >
      <div className="braid border-t-0" />
      <div className="grid justify-items-center gap-2 px-6 pt-4 pb-5">
        <span data-crest className="block">
          <Crest colour={view.players[winner].colour} className="h-24" />
        </span>
        <p className="font-display text-3xl text-balance">
          {winner === me ? text.youWon : text.won(names[winner])}
        </p>
      </div>
    </div>
  )
}
