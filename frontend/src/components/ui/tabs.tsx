import * as React from 'react'
import { cn } from '@/lib/utils'

export interface TabItem<Value extends string> {
  value: Value
  label: React.ReactNode
  content: React.ReactNode
}

interface TabsProps<Value extends string> {
  /** Names the group for screen readers. */
  label: string
  items: TabItem<Value>[]
  defaultValue?: Value
  className?: string
}

/** Two to four views of one panel. Arrow keys, Home and End move between them. */
function Tabs<Value extends string>({ label, items, defaultValue, className }: TabsProps<Value>) {
  const id = React.useId()
  const [value, setValue] = React.useState(defaultValue ?? items[0]?.value)
  const list = React.useRef<HTMLDivElement>(null)

  const select = (index: number) => {
    const next = (index + items.length) % items.length
    setValue(items[next]?.value)
    list.current?.querySelectorAll<HTMLElement>('[role=tab]')[next]?.focus()
  }

  const handleKeyDown = (event: React.KeyboardEvent, index: number) => {
    const target = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: items.length - 1 }[
      event.key
    ]
    if (target === undefined) return
    event.preventDefault()
    select(target)
  }

  return (
    <div className={className}>
      <div
        ref={list}
        role="tablist"
        aria-label={label}
        className="flex flex-wrap border-b border-line-strong"
      >
        {items.map((item, index) => {
          const selected = item.value === value
          return (
            <button
              key={item.value}
              type="button"
              role="tab"
              id={`${id}-tab-${item.value}`}
              aria-selected={selected}
              aria-controls={`${id}-panel-${item.value}`}
              tabIndex={selected ? 0 : -1}
              onClick={() => setValue(item.value)}
              onKeyDown={event => handleKeyDown(event, index)}
              className={cn(
                'focus-ring -mb-px flex min-h-touch flex-1 items-center justify-center gap-1.5 rounded-t-md border border-transparent px-3 text-sm whitespace-nowrap text-muted-foreground -outline-offset-3!',
                'transition-[color,background-color] duration-press hover:bg-wash hover:text-foreground',
                selected &&
                  'border-line-strong border-b-background bg-background font-bold text-foreground hover:bg-background'
              )}
            >
              {item.label}
            </button>
          )
        })}
      </div>
      {items.map(item => (
        <div
          key={item.value}
          role="tabpanel"
          id={`${id}-panel-${item.value}`}
          aria-labelledby={`${id}-tab-${item.value}`}
          hidden={item.value !== value}
          className="pt-3"
        >
          {item.content}
        </div>
      ))}
    </div>
  )
}

export { Tabs }
