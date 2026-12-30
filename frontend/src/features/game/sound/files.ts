/** The two files that assets/packsound makes, and where each sound is in the first one. */
import effectsUrl from './files/effects.mp3?url&no-inline'
import hallUrl from './files/hall.mp3?url&no-inline'
import report from './files/sounds.json'

export type SoundName = keyof typeof report.effects
export const SOUNDS = report.effects
export const soundNames = Object.keys(SOUNDS) as SoundName[]
export const HALL = report.hall
export const FILES = { effects: effectsUrl, hall: hallUrl }
