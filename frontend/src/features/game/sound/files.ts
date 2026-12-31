/** The files that assets/packsound makes, and where each sound is in the one of its pack. */
import caravanasUrl from './files/caravanas.mp3?url&no-inline'
import caravanas from './files/caravanas.json'
import effectsUrl from './files/effects.mp3?url&no-inline'
import hallUrl from './files/hall.mp3?url&no-inline'
import mareasUrl from './files/mareas.mp3?url&no-inline'
import mareas from './files/mareas.json'
import report from './files/sounds.json'

/** The sounds of an expansion: only its games load them. */
const PACKS = { caravanas: caravanas.effects, mareas: mareas.effects }
export type PackName = keyof typeof PACKS

export const SOUNDS = { ...report.effects, ...caravanas.effects, ...mareas.effects }
export type SoundName = keyof typeof SOUNDS
/** Those of the base game. */
export const soundNames = Object.keys(report.effects) as (keyof typeof report.effects)[]
export const HALL = report.hall
export const FILES = {
  effects: effectsUrl,
  hall: hallUrl,
  caravanas: caravanasUrl,
  mareas: mareasUrl,
}

/** The file that a sound is in. A name belongs to one pack. */
export const fileOf = (sound: SoundName): 'effects' | PackName =>
  (Object.keys(PACKS) as PackName[]).find(pack => sound in PACKS[pack]) ?? 'effects'
