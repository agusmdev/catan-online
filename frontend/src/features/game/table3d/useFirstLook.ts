import { useEffect, useState } from 'react'
import type { Game } from '@/lib/socket/machine'

/** The games whose opening this browser has shown, or was too late for: the last ones. */
const SEEN_KEY = 'board-view.opened'
const KEPT = 30
/** With less than this left for a move of their own a player gets no opening, in ms. */
const LITTLE = 15_000

function seen(): string[] {
  try {
    const kept: unknown = JSON.parse(localStorage.getItem(SEEN_KEY) ?? '[]')
    return Array.isArray(kept) ? kept.filter(id => typeof id === 'string') : []
  } catch {
    return []
  }
}

/**
 * Whether who opens this game sits down at it for the first time. A player does so while they roll for
 * who starts (the pieces of a beginners' game stand already then), or before they placed anything:
 * later they come back to it. A spectator does so whenever they first look. A game that is over has
 * only its results to show.
 */
function isFirstLook({ game_id, view, outcome }: Game): boolean {
  const { phase, buildings } = view.public
  if (outcome || phase.type === 'finished' || seen().includes(game_id)) return false
  if (view.type === 'spectator') return true
  if (phase.type === 'first_player') return true
  const isSetup = phase.type === 'setup_settlement' || phase.type === 'setup_road'
  return isSetup && !buildings.some(building => building?.seat === view.seat)
}

/**
 * Until when the opening shot of the 3D table may begin (`BoardProps.opensBefore`), or null: once for
 * each game, and never when the player has little time for a move that is already theirs.
 */
export function useFirstLook(game: Game): number | null {
  const { game_id } = game
  const [before] = useState(() => {
    if (!isFirstLook(game)) return null
    const { view, clocks, arrivedAt } = game
    const clock =
      view.type === 'seat' ? clocks.seats.find(({ seat }) => seat === view.seat) : undefined
    if (!clock) return Infinity
    const left = clock.type === 'running' ? clock.deadline - clocks.server_time : clock.remaining_ms
    const last = arrivedAt + left - LITTLE
    return last > performance.now() ? last : null
  })
  useEffect(() => {
    try {
      const others = seen().filter(id => id !== game_id)
      localStorage.setItem(SEEN_KEY, JSON.stringify([...others, game_id].slice(-KEPT)))
    } catch {
      // Without storage a reload at the very beginning shows it again.
    }
  }, [game_id])
  return before
}
