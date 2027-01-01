import { t } from '@/i18n/es'
import { wallsGame } from '@/i18n/es/murallas-game'
import { RULES } from './rules'

/** The texts of the expansion. Most are not in `t`, so that only its games and rooms download them. */
export const words = { ...t.murallas, ...wallsGame(t.terms, RULES) }
