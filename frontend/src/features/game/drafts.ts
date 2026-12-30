import { createContext, useContext, useState } from 'react'

/** What the player has chosen in a task and not sent yet. */
export interface Drafts {
  read: (name: string) => unknown
  keep: (name: string, value: unknown) => void
}

/** The drafts of the task in hand. Those of the one before are gone when another begins. */
export function createDrafts() {
  let owner = ''
  const kept = new Map<string, unknown>()
  return {
    of: (task: string): Drafts => {
      const own = () => {
        if (owner !== task) kept.clear()
        owner = task
        return kept
      }
      return { read: name => own().get(name), keep: (name, value) => own().set(name, value) }
    },
    /** The task is over, or the player closed it. */
    clear: () => kept.clear(),
  }
}

export const DraftsContext = createContext<Drafts>({ read: () => undefined, keep: () => {} })

/**
 * State that outlives its component for as long as the task does: a tablet that is turned gets
 * another layout, and with it new components.
 */
export function useDraft<Value>(name: string, start: () => Value) {
  const drafts = useContext(DraftsContext)
  const [value, setValue] = useState(() => (drafts.read(name) as Value | undefined) ?? start())
  const change = (next: Value) => {
    drafts.keep(name, next)
    setValue(next)
  }
  return [value, change] as const
}
