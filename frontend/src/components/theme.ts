import { useSyncExternalStore } from 'react'

/** 'system' follows the device; the other two are the player's choice, kept in this browser. */
export type Theme = 'system' | 'day' | 'night'

const KEY = 'theme'
const listeners = new Set<() => void>()

const isChoice = (value: string | undefined | null): value is Theme =>
  value === 'day' || value === 'night'

/** Runs in the page before the first paint, so the choice does not flash. */
export const themeScript = `try{var t=localStorage.getItem('${KEY}');if(t==='day'||t==='night')document.documentElement.dataset.theme=t}catch(e){}`

export function setTheme(theme: Theme) {
  const { dataset } = document.documentElement
  if (theme === 'system') delete dataset['theme']
  else dataset['theme'] = theme
  try {
    if (theme === 'system') localStorage.removeItem(KEY)
    else localStorage.setItem(KEY, theme)
  } catch {
    // Storage can be blocked: the choice then lasts until the page is reloaded.
  }
  listeners.forEach(notify => notify())
}

function currentTheme(): Theme {
  const { theme } = document.documentElement.dataset
  return isChoice(theme) ? theme : 'system'
}

function subscribe(notify: () => void) {
  listeners.add(notify)
  return () => listeners.delete(notify)
}

export const useTheme = () => useSyncExternalStore<Theme>(subscribe, currentTheme, () => 'system')
