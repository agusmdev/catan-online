import { z } from 'zod'
import { t } from '@/i18n/es'
import { REPORT_REASONS } from '@/types/moderation'

/** REPORT_TEXT_MAX_LENGTH in backend/app/modules/moderation/models.py. */
export const REPORT_TEXT_MAX_LENGTH = 500

export const reportSchema = z.object({
  game_id: z.string(),
  reason: z.enum(REPORT_REASONS, { message: t.moderation.report.chooseReason }),
  text: z.string().trim().max(REPORT_TEXT_MAX_LENGTH, t.moderation.report.tooLong),
})

export type ReportFormInput = z.input<typeof reportSchema>
export type ReportFormData = z.output<typeof reportSchema>
