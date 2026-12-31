import { useEffect, useRef } from 'react'
import { partsOf } from '@/features/expansions/registry'
import type { Seat } from '@/lib/engine/contract'
import { useChatNews } from '@/lib/socket/hooks'
import type { Game, ShownReaction } from '@/lib/socket/machine'
import type { Stage } from '../motion/stage'
import { useSeatCountdown } from '../status/clocks'
import { isAsked } from '../trade/useTradeStrip'
import { sounds } from './player'

/** How often to look whether the board is there, in ms. */
const LOOK = 300

interface TableSoundsProps {
  stage: Stage
  /** What the screen may speak of: while the dice roll, the state before them. */
  game: Game
  me: Seat | null
  /** A bot plays for the viewer, or the game is over. */
  isWaiting: boolean
  reactions: ShownReaction[]
}

/**
 * What sounds without a movement: my turn, my clock, a message. All of it is on the screen too, and
 * the sounds of the moves come from the stage. It is a part of its own so that the table does not
 * render again with each second.
 */
export function TableSounds({ stage, game, me, isWaiting, reactions }: TableSoundsProps) {
  const { view } = game
  const { phase, must_act, expansion } = view.public
  const pack = expansion && partsOf(expansion).sound?.pack

  useEffect(() => {
    const close = sounds.open(pack)
    let idle: number | undefined
    // The files wait until the game can be played, and then until the browser has nothing to do.
    const look = setInterval(() => {
      if (!stage.isPlayable()) return
      clearInterval(look)
      const ready = () => sounds.ready()
      if ('requestIdleCallback' in window) idle = requestIdleCallback(ready, { timeout: 4000 })
      else ready()
    }, LOOK)
    return () => {
      clearInterval(look)
      if (idle !== undefined) cancelIdleCallback(idle)
      close()
    }
  }, [stage, pack])

  const isMain = phase.type === 'main'
  const isMine =
    me !== null && !isWaiting && must_act.includes(me) && (!isMain || phase.turn.active === me)
  useOnce(isMine, () => sounds.signal('turn'))

  const countdown = useSeatCountdown(game, me ?? -1)
  useOnce(!!countdown?.isEnding && countdown.seconds > 0 && !isWaiting, () => sounds.signal('time'))

  // An offer to me is a message too. My own answer to it is not.
  useOnce(!isWaiting && isAsked(view), () => sounds.signal('message'))
  const last = reactions.at(-1)
  const heard = useRef(last?.id ?? 0)
  useEffect(() => {
    if (!last || last.id <= heard.current) return
    heard.current = last.id
    if (last.seat !== me) sounds.signal('message')
  }, [last, me])
  useChatNews(({ message }) => {
    const own = game.players.find(({ seat }) => seat === me)
    const isMine = own?.type === 'person' && own.player.user_id === message.player.user_id
    if (!isMine) sounds.signal('message')
  })
  return null
}

/** When something becomes true while the table is on screen, and not when it was so before. */
function useOnce(isNow: boolean, tell: () => void) {
  const was = useRef(isNow)
  useEffect(() => {
    if (isNow && !was.current) tell()
    was.current = isNow
  })
}
