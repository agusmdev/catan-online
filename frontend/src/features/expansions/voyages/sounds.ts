import url from '@/features/game/sound/files/voyages.mp3?url&no-inline'
import report from '@/features/game/sound/files/voyages.json'
import type { SoundPack } from '@/features/game/sound/files'

/** The names are those of the pack: assets/sound/README.md. */
export type VoyagesSound = keyof typeof report.effects

export const pack: SoundPack<VoyagesSound> = { url, sounds: report.effects }
