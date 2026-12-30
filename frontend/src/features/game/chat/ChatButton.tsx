import { CountMark } from '@/components/CountMark'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { SheetIcon } from '../hand/art'
import type { GameChat } from './useGameChat'

/** Opens and closes the chat, and says how many messages are new. */
export function ChatButton({
  chat: { isOpen, setIsOpen, unread },
  variant,
}: {
  chat: GameChat
  variant: 'ghost' | 'secondary'
}) {
  return (
    <Button
      variant={variant}
      size="icon"
      aria-label={t.chat.open(unread)}
      aria-expanded={isOpen}
      data-chat-button
      onClick={() => setIsOpen(!isOpen)}
    >
      <SheetIcon name="chat" />
      {unread > 0 && <CountMark>{unread > 9 ? '9+' : String(unread)}</CountMark>}
    </Button>
  )
}
