import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { t } from '@/i18n/es'
import type { View } from '@/lib/engine/contract'
import { useChatNews, type Connection } from '@/lib/socket/hooks'
import type { Game } from '@/lib/socket/machine'
import { useSeatCountdown } from '../status/clocks'
import { seatNames } from '../status/names'
import { turnPrompt } from '../status/turn-prompt'
import { seatOf } from '../trade/trade-state'
import { askOf, changesOf, silentEnding, type Change, type Reader } from './news'
import { Teller } from './teller'

interface Told {
  seq: number
  view: View
  isBot: boolean
  isStopped: boolean
}

/** A line that comes back at once is no news. */
const LOST_MS = 600

interface Line {
  id: number
  text: string
}

/**
 * The one voice of the game screen, for screen readers only. Nothing else on it speaks about what
 * happened. It reads the log and not `useGameSteps`: the log has each move once too, also those that
 * a snapshot brings after a lost connection, and the developer pages have one.
 *
 * `aria-live` is written out because that is what keeps both regions in the accessibility tree while
 * a sheet hides the rest of the page.
 */
export function Announcer({ game, connection }: { game: Game; connection: Connection }) {
  const { view, seq, players, log } = game
  const me = seatOf(view)
  const own = players.find(({ seat }) => seat === me)
  const isBot = own?.type === 'person' && own.control.type === 'bot'
  const isStopped = game.outcome?.ending === 'stopped'

  const [polite, setPolite] = useState<Line | null>(null)
  const [urgent, setUrgent] = useState<Line | null>(null)
  const teller = useRef<Teller | null>(null)
  const told = useRef<Told | null>(null)

  useEffect(() => {
    let id = 0
    const voice = new Teller(speech => {
      const line = { id: ++id, text: speech.text }
      if (speech.urgent) {
        setUrgent(line)
        // It interrupts the other region, whose last words may be old by now: a lost connection.
        setPolite(null)
      } else setPolite(line)
    })
    teller.current = voice
    return () => {
      voice.stop()
      told.current = null
    }
  }, [])

  const tell = useEffectEvent(() => {
    const last = told.current
    told.current = { seq, view, isBot, isStopped }
    const names = seatNames(players, view.public.players)
    const reader: Reader = { me, names, view }
    const important = (text: string): Change => ({
      type: 'say',
      news: { text, weight: 3, urgent: true, topic: 'end' },
    })
    if (!last) {
      const { text } = turnPrompt({ view: view.public, names, me, legal: null })
      const now = isStopped ? t.status.turn.stopped : isBot ? t.status.turn.botPlaysForYou : text
      // Whom the game waits for must hear it to its end. For the others it is only how things are,
      // and a theft from them may interrupt it.
      const isMine = isBot || (me !== null && view.public.must_act.includes(me))
      const weight = isStopped || isMine ? 3 : 2
      return [{ type: 'say', news: { text: now, weight, topic: 'ask' } } satisfies Change]
    }
    if (isStopped) return last.isStopped ? [] : [important(t.status.turn.stopped)]
    const changes = log
      .filter(move => move.seq > last.seq)
      .flatMap((move, index, moves) => {
        const later = () => moves.slice(index + 1).flatMap(({ events }) => events)
        return changesOf(move, { ...reader, later })
      })
    const ending = last.view === view ? null : silentEnding(last.view, reader)
    if (ending) changes.push(ending)
    if (isBot) {
      if (!last.isBot) {
        const { youLeft, botPlaysForYou } = t.status.turn
        const isFinal = own.control.type === 'bot' && own.control.reason === 'left'
        changes.push({
          type: 'say',
          news: { text: isFinal ? youLeft : botPlaysForYou, weight: 3, urgent: true, topic: 'ask' },
        })
      }
      return changes
    }
    return [...changes, ...askOf(last.isBot ? null : last.view, reader)]
  })
  useEffect(() => {
    const changes = tell()
    if (changes.length > 0) teller.current?.add(changes)
  }, [seq, view, isBot, isStopped])

  useChatNews(({ message: { player, text } }) => {
    const seat = players.find(p => p.type === 'person' && p.player.user_id === player.user_id)?.seat
    if (seat === undefined || seat === me) return
    const news = {
      text: t.chat.said(seatNames(players, view.public.players)[seat], text),
      weight: 2,
    } as const
    teller.current?.add([{ type: 'say', news }])
  })

  const countdown = useSeatCountdown(game, me ?? -1)
  const isEnding = !!countdown?.isEnding && countdown.seconds > 0 && !isStopped
  const warn = useEffectEvent(() => {
    if (!countdown) return
    const text = t.aloud.ending(t.status.clock.spoken(countdown.seconds))
    teller.current?.add([{ type: 'say', news: { text, weight: 3, urgent: true, topic: 'time' } }])
  })
  useEffect(() => {
    if (isEnding) warn()
  }, [isEnding])

  useEffect(() => {
    if (connection === 'online') {
      const news = { text: t.aloud.online, weight: 3 } as const
      teller.current?.add([{ type: 'close', topic: 'line', news }])
    }
    if (connection !== 'reconnecting' && connection !== 'restarting') return
    const text = t.connection.note[connection]
    const timer = setTimeout(
      () => teller.current?.add([{ type: 'say', news: { text, weight: 3, topic: 'line' } }]),
      LOST_MS
    )
    return () => clearTimeout(timer)
  }, [connection])

  return (
    <div className="sr-only" data-testid="aloud">
      <div role="status" aria-live="polite">
        {polite && <p key={polite.id}>{polite.text}</p>}
      </div>
      <div role="alert" aria-live="assertive">
        {urgent && <p key={urgent.id}>{urgent.text}</p>}
      </div>
    </div>
  )
}
