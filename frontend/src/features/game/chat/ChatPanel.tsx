import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import { XIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { t } from '@/i18n/es'
import type { PublicPlayer } from '@/lib/engine/contract'
import type { GamePlayer, Uuid } from '@/lib/socket/messages'
import { NewsLine } from '../news'
import type { GameLayout } from '../screen/useLayout'
import { ChatForm, useDraft } from './ChatForm'
import { Messages, type AuthorOf } from './Messages'
import type { GameChat } from './useGameChat'
import { useVisibleWindow } from './useVisibleWindow'

const text = t.chat

/** The island stays in view: above it on an upright phone, at its left in a low window. */
const SHEET: Record<Exclude<GameLayout, 'wide'>, string> = {
  column:
    'h-[min(62dvh,34rem)] min-h-[min(20rem,85dvh)] md:top-auto md:mb-0 md:max-w-xl md:rounded-b-none md:data-[state=open]:animate-sheet-in md:data-[state=closed]:animate-sheet-out',
  side: 'h-dvh max-h-dvh md:mr-0 md:ml-auto md:h-dvh md:w-[min(26rem,64vw)] md:max-w-none md:rounded-none',
}

interface ChatPanelProps {
  chat: GameChat
  gameId: string
  layout: GameLayout
  /** Its place on a wide table, over the actions. */
  place: HTMLElement | null
  /** By seat, from `seatNames`. */
  names: string[]
  players: PublicPlayer[]
  people: GamePlayer[]
  /** The user. */
  me: Uuid
}

/**
 * What the players write to each other. On a wide table it lies over the actions, and everything
 * else stays usable; elsewhere it is a sheet. Stay mounted: it keeps what is typed while it is closed, and
 * when the window gets another layout.
 */
export function ChatPanel({
  chat,
  gameId,
  layout,
  place,
  names,
  players,
  people,
  me,
}: ChatPanelProps) {
  const { isOpen, setIsOpen } = chat
  const draft = useDraft()
  const input = useRef<HTMLInputElement>(null)
  const visible = useVisibleWindow()

  const authorOf: AuthorOf = userId => {
    const seat = people.find(one => one.type === 'person' && one.player.user_id === userId)?.seat
    return seat === undefined ? null : { name: names[seat], colour: players[seat].colour }
  }
  const messages = <Messages {...chat} authorOf={authorOf} me={me} />
  const form = <ChatForm {...draft} gameId={gameId} input={input} />

  if (layout !== 'wide') {
    return (
      <Sheet open={isOpen} onOpenChange={setIsOpen}>
        <SheetContent
          title={text.title}
          note={<NewsLine className="px-4 pb-2 sm:px-6" />}
          footer={form}
          style={visible}
          className={SHEET[layout]}
          overlayClassName="bg-transparent bg-linear-to-b from-transparent from-30% to-overlay"
        >
          {messages}
        </SheetContent>
      </Sheet>
    )
  }
  if (!isOpen || !place) return null
  return createPortal(
    <Beside onClose={() => setIsOpen(false)} input={input}>
      <div className="min-h-0 flex-1 px-4">{messages}</div>
      <div className="px-3 pt-2 pb-3">{form}</div>
    </Beside>,
    place
  )
}

/** A sheet of vellum on the table. It opens with the focus in the field. */
function Beside({
  onClose,
  input,
  children,
}: {
  onClose: () => void
  input: React.RefObject<HTMLInputElement | null>
  children: React.ReactNode
}) {
  useEffect(() => input.current?.focus(), [input])
  const close = () => {
    onClose()
    document.querySelector<HTMLElement>('[data-chat-button]')?.focus()
  }
  return (
    // Escape anywhere in it closes it, as in the log, and does not also take back a piece.
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <section
      aria-label={text.title}
      onKeyDown={event => {
        if (event.key !== 'Escape') return
        event.preventDefault()
        close()
      }}
      className="surface-vellum t3-sheet t3-solid motion-safe:starting:-translate-y-2 flex h-full flex-col transition-[opacity,transform] duration-ui ease-out starting:opacity-0"
    >
      <div className="flex min-h-12 items-center justify-between py-1 pr-1 pl-4">
        <h2 className="text-xl">{text.title}</h2>
        <Button variant="ghost" size="icon" aria-label={t.common.close} onClick={close}>
          <XIcon aria-hidden />
        </Button>
      </div>
      {children}
    </section>
  )
}
