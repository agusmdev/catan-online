interface ActionRowProps {
  /** The sign or the card, decorative. */
  picture: React.ReactNode
  title: React.ReactNode
  /** Beside the title, smaller. */
  note?: React.ReactNode
  /** The button. */
  action?: React.ReactNode
  children?: React.ReactNode
}

/** One thing to buy or play: what it is, what to know, and its button on the right. */
export function ActionRow({ picture, title, note, action, children }: ActionRowProps) {
  return (
    <li className="flex items-center gap-3 py-2.5">
      <span className="mt-0.5 shrink-0 self-start">{picture}</span>
      {/* With large text the button goes under the words. */}
      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-2">
        <div className="min-w-0 flex-1 basis-36">
          <p className="flex flex-wrap items-baseline gap-x-2">
            <span className="font-bold">{title}</span>
            {note && <span className="text-sm text-muted-foreground">{note}</span>}
          </p>
          {children}
        </div>
        {action}
      </div>
    </li>
  )
}
