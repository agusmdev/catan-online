import { pack, SOUNDS } from '@/features/expansions/murallas/sounds'
import { words } from '@/features/expansions/murallas/texts'
import { t } from '@/i18n/es'
import { murallasSounds } from '@/i18n/es/murallas-sounds'
import type { Pack } from './packs'

/** The pack of Murallas y Estandartes with its measures and its words. */
export const murallas: Pack = {
  title: words.name,
  pack,
  measures: SOUNDS,
  ...murallasSounds(t.terms),
}
