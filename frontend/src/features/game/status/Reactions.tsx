import { useEffect, useId, useRef, useState } from 'react'
import { Button, buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import { cn } from '@/lib/utils'
import { EMOTE_VALUES, PHRASE_VALUES, type Emote, type Reaction } from '@/lib/socket/messages'
import { SheetIcon } from '../hand/art'

const EMOTE_ICON: Record<Exclude<Emote, 'thinking'>, IconName> = {
  laugh: 'laughing',
  cry: 'sad',
  angry: 'angry',
  surprised: 'surprised',
  applause: 'applause',
}

/** Decorative: its word is always next to it. */
function EmoteIcon({ emote }: { emote: Emote }) {
  if (emote !== 'thinking') return <SheetIcon name={EMOTE_ICON[emote]} className="size-7" />
  // PLACEHOLDER in the style of the sheet, which has no such face yet.
  return (
    <svg
      aria-hidden
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      className="size-7 shrink-0"
    >
      <circle cx="12" cy="12" r="9" />
      <path d="M8.5 10.5h.01M15.5 10.5h.01" strokeWidth="2.75" />
      <path d="m7.5 7.5 2.5-1M9 16l6-1.5" />
    </svg>
  )
}

const reactionText = ({ type, key }: Reaction) =>
  type === 'phrase' ? t.status.reaction.phrase[key] : t.status.reaction.emote[key]

/** What a player says, over their plate and below their name. */
export function ReactionBubble({ reaction, name }: { reaction: Reaction; name: string }) {
  const text = reactionText(reaction)
  return (
    <span
      role="status"
      className="surface-vellum animate-pop-in pointer-events-none absolute top-10 right-1 z-hud inline-flex min-h-9 items-center gap-1.5 rounded-lg rounded-tr-none border border-line-strong px-2.5 text-base font-bold shadow-float"
    >
      <span className="sr-only">{t.status.reaction.says(name, text)}</span>
      {reaction.type === 'emote' && <EmoteIcon emote={reaction.key} />}
      <span aria-hidden>{text}</span>
    </span>
  )
}

/** One reaction every 3 s for each socket (WS-LIMIT-1). */
const REST_MS = 3000

/**
 * The button that opens the phrases and emotes. It rests 3 s after each one.
 * Size: a 2.75rem button; the panel is 18rem wide.
 */
export function ReactionPicker({ onReact }: { onReact: (reaction: Reaction) => void }) {
  const text = t.status.reaction
  const id = useId()
  const anchor = `--${id.replace(/\W/g, '')}`
  const panel = useRef<HTMLDivElement>(null)
  const [sent, setSent] = useState(0)
  const [isResting, setIsResting] = useState(false)

  useEffect(() => {
    if (sent === 0) return
    const timer = setTimeout(() => setIsResting(false), REST_MS)
    return () => clearTimeout(timer)
  }, [sent])

  const send = (reaction: Reaction) => {
    panel.current?.hidePopover()
    setSent(count => count + 1)
    setIsResting(true)
    onReact(reaction)
  }
  const itemClass = cn(buttonVariants({ variant: 'ghost' }), 'min-w-0 px-2 font-normal')

  return (
    <>
      <button
        type="button"
        popoverTarget={id}
        aria-label={text.open}
        className={buttonVariants({ variant: 'secondary', size: 'icon' })}
        style={{ anchorName: anchor } as React.CSSProperties}
      >
        <SheetIcon name="laughing" className="size-6" />
      </button>
      <div
        ref={panel}
        id={id}
        popover="auto"
        style={{ positionAnchor: anchor } as React.CSSProperties}
        className="floating surface-vellum w-72 max-w-[calc(100vw-1.5rem)] rounded-lg border border-line-strong p-2 shadow-float"
      >
        {isResting && <p className="px-2 py-1 text-sm text-muted-foreground">{text.wait}</p>}
        <div role="group" aria-label={text.emotes} className="grid grid-cols-3 gap-1">
          {EMOTE_VALUES.map(key => (
            <Button
              key={key}
              variant="ghost"
              disabled={isResting}
              className="h-16! flex-col gap-0.5 px-1 text-sm font-normal"
              onClick={() => send({ type: 'emote', key })}
            >
              <EmoteIcon emote={key} />
              {text.emote[key]}
            </Button>
          ))}
        </div>
        <div
          role="group"
          aria-label={text.phrases}
          className="mt-2 grid grid-cols-2 gap-1 border-t border-line pt-2"
        >
          {PHRASE_VALUES.map(key => (
            <button
              key={key}
              type="button"
              disabled={isResting}
              className={itemClass}
              onClick={() => send({ type: 'phrase', key })}
            >
              {text.phrase[key]}
            </button>
          ))}
        </div>
      </div>
    </>
  )
}
