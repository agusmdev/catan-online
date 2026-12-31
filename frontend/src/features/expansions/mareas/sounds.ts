import url from '@/features/game/sound/files/mareas.mp3?url&no-inline'
import report from '@/features/game/sound/files/mareas.json'
import type { SoundPack } from '@/features/game/sound/files'

/** The names are those of the pack: assets/sound/README.md. */
export type MareasSound = keyof typeof report.effects

export const pack: SoundPack<MareasSound> = { url, sounds: report.effects }
