import { SOUNDS, type SoundPack } from '@/features/game/sound/files'
import { t } from '@/i18n/es'

const { dev, title } = t.sound

export interface Pack {
  title: string
  /** Its file. The sounds of every game have none. */
  pack: SoundPack | null
  measures: Record<string, { seconds: number; lufs: number; peak_db: number; middle_hz: number }>
  names: Record<string, string>
  when: Record<string, string>
}

const base: Pack = { title, pack: null, measures: SOUNDS, names: dev.names, when: dev.when }

/** What the page can list. The pack of an expansion comes only when it is chosen. */
export const PACKS = {
  base: async () => base,
  murallas: async () => (await import('./murallas')).murallas,
} satisfies Record<string, () => Promise<Pack>>
export type PackName = keyof typeof PACKS
