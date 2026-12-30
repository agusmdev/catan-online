/** What the player wants to hear. Kept in this browser, like the theme and the view of the board. */
import { useSyncExternalStore } from 'react'
import { FIRST_SOUND, SOUND_KEY, type SoundSettings } from '@/types/sound'

let settings: SoundSettings | null = null
const listeners = new Set<() => void>()

const flag = (value: unknown, other: boolean) => (typeof value === 'boolean' ? value : other)
const volume = (value: unknown, other: number) =>
  typeof value === 'number' && value >= 0 && value <= 100 ? value : other

export function getSoundSettings(): SoundSettings {
  if (settings) return settings
  let kept: Partial<Record<keyof SoundSettings, unknown>> = {}
  try {
    kept = JSON.parse(localStorage.getItem(SOUND_KEY) ?? 'null') ?? {}
  } catch {
    // Storage can be blocked, or hold something else.
  }
  settings = {
    effects: flag(kept.effects, FIRST_SOUND.effects),
    effectsVolume: volume(kept.effectsVolume, FIRST_SOUND.effectsVolume),
    hall: flag(kept.hall, FIRST_SOUND.hall),
    hallVolume: volume(kept.hallVolume, FIRST_SOUND.hallVolume),
    turn: flag(kept.turn, FIRST_SOUND.turn),
  }
  return settings
}

export function changeSound(change: Partial<SoundSettings>) {
  settings = { ...getSoundSettings(), ...change }
  try {
    localStorage.setItem(SOUND_KEY, JSON.stringify(settings))
  } catch {
    // The choice then lasts until the page is reloaded.
  }
  listeners.forEach(notify => notify())
}

export function subscribeToSound(notify: () => void) {
  listeners.add(notify)
  return () => void listeners.delete(notify)
}

export const useSoundSettings = () =>
  useSyncExternalStore(subscribeToSound, getSoundSettings, () => FIRST_SOUND)
