import { t } from '@/i18n/es'
import type {
  DenHex,
  GroveHex,
  InfirmaryHex,
  UnchartedHex,
  VillageHex,
} from '@/lib/engine/contract'

export type VoyagesHex = UnchartedHex | DenHex | VillageHex | GroveHex | InfirmaryHex

const text = t.voyages.hex

/** What a screen reader says for a hex that only this expansion has. */
export function voyagesHexName(content: VoyagesHex): string {
  switch (content.type) {
    case 'uncharted':
      return text.uncharted
    case 'den':
      return text.den(
        content.number,
        content.strength,
        content.crews.reduce((sum, count) => sum + count, 0)
      )
    case 'village':
      return text.village(content.people, content.wants)
    case 'grove':
      return text.grove(content.blooms)
    case 'infirmary':
      return text.infirmary
  }
}
