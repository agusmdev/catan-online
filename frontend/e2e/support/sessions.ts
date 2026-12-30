import { sql } from './game-state'

/** Makes the sessions of a user an hour old, as after a while of playing. */
export function ageSessions(email: string) {
  sql(`UPDATE session SET created_at = now() - interval '1 hour'
       WHERE user_id = (SELECT id FROM "user" WHERE email = '${email}')`)
}
