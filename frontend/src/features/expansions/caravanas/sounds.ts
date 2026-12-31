import url from '@/features/game/sound/files/caravanas.mp3?url&no-inline'
import report from '@/features/game/sound/files/caravanas.json'
import type { SoundName, SoundPack } from '@/features/game/sound/files'

type PackSound = keyof typeof report.effects
/** What an event may sound like: the pack of the expansion, and the sounds of every game. */
export type CaravanasSound = PackSound | SoundName

export const pack: SoundPack<PackSound> = { url, sounds: report.effects }
