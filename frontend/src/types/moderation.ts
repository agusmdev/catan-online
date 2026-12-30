import type { Profile } from './friends'

/** `BlockResponse` of backend/app/modules/moderation/schemas.py. */
export interface Block {
  player: Profile
  blocked_at: string
}

/** `ReportReason` of backend/app/modules/moderation/models.py, in the order players see them. */
export const REPORT_REASONS = [
  'offensive_name',
  'stalling',
  'teaming',
  'cheating',
  'chat',
  'reactions',
  'other',
] as const

export type ReportReason = (typeof REPORT_REASONS)[number]

/** Body of POST /reports. */
export interface ReportData {
  game_id: string
  user_id: string
  reason: ReportReason
  text: string | null
}
