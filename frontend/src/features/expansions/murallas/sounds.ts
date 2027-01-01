import url from '@/features/game/sound/files/murallas.mp3?url&no-inline'
import report from '@/features/game/sound/files/murallas.json'
import type { SoundName, SoundPack } from '@/features/game/sound/files'

export type PackSound = keyof typeof report.effects
/** What an event may sound like: the pack of the expansion, and the sounds of every game. */
export type MurallasSound = PackSound | SoundName

export const SOUNDS = report.effects
export const pack: SoundPack<PackSound> = { url, sounds: report.effects }
