import { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useSendChat } from '@/hooks/useChat'
import { t } from '@/i18n/es'
import { holdReload } from '@/lib/reload'
import { CHAT_TEXT_MAX_LENGTH } from '@/types/chat'

const text = t.chat

/** What is typed. Keep it where it outlives the field. */
export function useDraft() {
  const [draft, setDraft] = useState('')
  const hasDraft = draft !== ''
  useEffect(() => (hasDraft ? holdReload(() => true) : undefined), [hasDraft])
  return { draft, setDraft }
}

export function ChatForm({
  gameId,
  draft,
  setDraft,
  input,
}: ReturnType<typeof useDraft> & {
  gameId: string
  input: React.RefObject<HTMLInputElement | null>
}) {
  const { mutate, isPending } = useSendChat(gameId)
  const send = (event: React.FormEvent) => {
    event.preventDefault()
    input.current?.focus() // It keeps the keyboard of a phone open.
    const said = draft.replace(/\s+/g, ' ').trim()
    if (!said || isPending) return
    // Until it is stored it stays in the field, and what was typed meanwhile stays after that.
    const sent = draft
    mutate(said, {
      onSuccess: () =>
        setDraft(now => (now.startsWith(sent) ? now.slice(sent.length).trimStart() : now)),
    })
  }
  return (
    <form onSubmit={send} className="flex flex-wrap items-center justify-end gap-2">
      <Input
        ref={input}
        aria-label={text.write}
        placeholder={text.write}
        value={draft}
        onChange={event => setDraft(event.target.value)}
        maxLength={CHAT_TEXT_MAX_LENGTH}
        autoComplete="off"
        className="min-w-0 flex-1 basis-44"
      />
      <Button type="submit" variant="secondary">
        {text.send}
      </Button>
    </form>
  )
}
