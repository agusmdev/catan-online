/**
 * Ratings and finished games for the ranking screens. Only a whole ranked game between people
 * makes one, which takes minutes, so the backend's own test helpers store them.
 */
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { DB_URL } from './stack'

interface StoredSeat {
  /** The player's id. Null is a bot. */
  user: string | null
  points: number
  place: number
  outcome?: 'finished' | 'abandoned' | 'replaced_by_bot'
  /** The rating before and after a ranked game. */
  change?: [number, number]
}

export interface StoredData {
  ratings?: { user: string; rating: number; games: number }[]
  games?: { kind: 'private' | 'ranked'; finished_at: string; seats: StoredSeat[] }[]
}

const STORE = `
import json, sys
from tests.e2e.helpers import create_game
from tests.e2e.stack import Database
db = Database(sys.argv[1])
data = json.loads(sys.argv[2])
for line in data.get("ratings", []):
    db.execute(
        "INSERT INTO ratings (user_id, rating, games_played, created_at, updated_at) "
        "VALUES (%s, %s, %s, now(), now())",
        (line["user"], line["rating"], line["games"]),
    )
for game in data.get("games", []):
    seats, at = game["seats"], game["finished_at"]
    winner = next(n for n, seat in enumerate(seats) if seat["place"] == 1)
    game_id = create_game(
        db, *[seat["user"] for seat in seats], status="finished", kind=game["kind"],
        players=len(seats), started_at=at, finished_at=at, winner_seat=winner,
    )
    for number, seat in enumerate(seats):
        db.execute(
            "UPDATE game_seats SET points = %s, place = %s, outcome = %s, colour = %s "
            "WHERE game_id = %s AND seat = %s",
            (seat["points"], seat["place"], seat.get("outcome", "finished"),
             ["blue", "red", "orange", "white"][number], game_id, number),
        )
        if "change" in seat:
            db.execute(
                "INSERT INTO rating_changes "
                "(game_id, user_id, rating_before, rating_after, created_at) "
                "VALUES (%s, %s, %s, %s, %s)",
                (game_id, seat["user"], *seat["change"], at),
            )
`

export function store(data: StoredData): void {
  execFileSync('uv', ['run', 'python', '-c', STORE, DB_URL, JSON.stringify(data)], {
    cwd: fileURLToPath(new URL('../../../backend', import.meta.url)),
    encoding: 'utf8',
  })
}
