import * as React from 'react'
import { cn } from '@/lib/utils'

type TriggerProps = Pick<React.HTMLAttributes<HTMLElement>, 'aria-describedby'>

const OPEN_DELAY = 400

/**
 * A hint for mouse and keyboard. Phones never show it, so it may only repeat or
 * add to what the screen already says. Its only child is the control it describes.
 */
function Tooltip({
  text,
  className,
  children,
}: {
  text: string
  className?: string
  children: React.ReactElement<TriggerProps>
}) {
  const id = React.useId()
  const anchorName = `--${id.replace(/[^a-zA-Z0-9]/g, '')}`
  const tip = React.useRef<HTMLSpanElement>(null)
  const timer = React.useRef<ReturnType<typeof setTimeout>>(undefined)

  const show = () => tip.current?.showPopover?.()
  const hide = () => {
    clearTimeout(timer.current)
    tip.current?.hidePopover?.()
  }
  React.useEffect(() => () => clearTimeout(timer.current), [])

  return (
    <>
      <span
        role="presentation"
        className="inline-flex"
        style={{ anchorName } as React.CSSProperties}
        onPointerEnter={event => {
          if (event.pointerType === 'mouse') timer.current = setTimeout(show, OPEN_DELAY)
        }}
        onPointerLeave={hide}
        onFocus={event => {
          if (event.target.matches(':focus-visible')) show()
        }}
        onBlur={hide}
        onKeyDown={event => {
          if (event.key === 'Escape') hide()
        }}
      >
        {React.cloneElement(React.Children.only(children), { 'aria-describedby': id })}
      </span>
      <span
        ref={tip}
        id={id}
        role="tooltip"
        popover="manual"
        style={{ positionAnchor: anchorName } as React.CSSProperties}
        className={cn(
          'floating pointer-events-none w-max max-w-64 rounded-sm bg-foreground px-2.5 py-1.5 text-sm text-background shadow-float open:animate-fade-in',
          className
        )}
      >
        {text}
      </span>
    </>
  )
}

export { Tooltip }
