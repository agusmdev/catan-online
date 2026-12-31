/** The files that assets/packsound makes, and where each sound is in the one of its pack. */
import effectsUrl from './files/effects.mp3?url&no-inline'
import hallUrl from './files/hall.mp3?url&no-inline'
import report from './files/sounds.json'

export const SOUNDS = report.effects
export type SoundName = keyof typeof SOUNDS
export const soundNames = Object.keys(SOUNDS) as SoundName[]
export const HALL = report.hall
export const FILES = { effects: effectsUrl, hall: hallUrl }

/** The sounds of an expansion, in a file of their own. It brings them itself: see `sound` in parts.ts. */
export interface SoundPack<Name extends string = string> {
  url: string
  sounds: Readonly<Record<Name, { start: number; seconds: number }>>
}
