/**
 * What the whole games need to know about an expansion. Everything about one of them is in its own
 * file under expansions/, and the list at the end is the only place that names them.
 */
import type { Page } from '../../fixtures'
import type { GameEvent, Move, PublicView, Seat, SeatView } from '../../../src/types/play'
import type { RoomSettings } from '../../../src/types/room'
import { caravanas } from './expansions/caravanas'
import { murallas } from './expansions/murallas'
import type { Hands } from './hands'
import type { HouseRules } from './referee'

export type Choice = NonNullable<RoomSettings['expansion']>
export type ExpansionType = Choice['type']

/** A player as the sentences of the log name them. */
export interface Who {
  name: string
  me: boolean
}

/** A number that a plate shows, with its words and the award that it holds. */
export interface Fact {
  value: number
  label: string
  award?: string | false
}

export interface ExpansionPlay {
  /** With what a room begins that gets this expansion. */
  start: Choice
  /** The words after `caravanas:` on the command line. */
  parse: (words: string[]) => Choice
  /** How many can play it, or null for as many as the base game. */
  seats: (choice: Choice) => number[] | null
  /** The host makes this choice in the room by hand. The expansion itself is chosen already. */
  choose: (page: Page, choice: Choice) => Promise<void>

  /** The kinds of move that this game adds, and which one a move is. Null for a move of the base game. */
  kinds: (choice: Choice) => string[]
  kindOf: (move: Move) => string | null
  /** A legal move of a kind that no person made yet, if this is a good moment for it. */
  wish: (view: SeatView, legal: Move[], made: ReadonlySet<string>) => Move | null
  perform: (hands: Hands, view: SeatView, move: Move) => Promise<void>

  rules: HouseRules
  screen: ExpansionScreen
  /** What the server told and is not in the contract, or not for everybody. */
  leaks: (game: PublicView) => string[]
}

/** What a page must show beside the base game. */
export interface ExpansionScreen {
  sentence: (event: GameEvent, who: (seat: Seat) => Who, game: PublicView) => string
  actorOf: (event: GameEvent) => Seat | null
  prompt: (view: SeatView, names: string[]) => { own: string; other: string }
  dice: (game: PublicView) => [number, number] | null
  /** The picture in place of the usual one for a road or a building. */
  picture: (game: PublicView, at: 'edge' | 'corner', id: number) => string | null
  /** What else stands on the board, as `name picture`. */
  things: (game: PublicView) => string[]
  /** What it draws there that is no picture: `data-NAME` elements, as `NAME id text/parts`. */
  marks?: { names: string[]; of: (game: PublicView) => string[] }
  /** The board in words: a title and its sentences. */
  described: (game: PublicView, colours: string[]) => string[]
  /** The numbers on the plate of a player. */
  facts: (game: PublicView, seat: Seat) => Fact[]
  /** What the panel beside a wide board says, and the strip of a small screen. */
  panel: (view: SeatView, names: string[], colours: string[]) => string[]
  strip: (view: SeatView, names: string[]) => string[]
  /** What the results say of a player beside the points. */
  result?: (game: PublicView, seat: Seat) => string
}

export const EXPANSIONS: Partial<Record<ExpansionType, ExpansionPlay>> = { caravanas, murallas }

export const playOf = (choice: Choice | null | undefined): ExpansionPlay | null => {
  if (!choice) return null
  const play = EXPANSIONS[choice.type]
  if (!play) throw new Error(`no whole games of ${choice.type} yet: add a file to expansions/`)
  return play
}

/** `caravanas:lanterns:chronicles,harbour_guild`, or the choice as JSON. */
export function readChoice(text: string): Choice {
  if (text.startsWith('{')) return JSON.parse(text) as Choice
  const [type, ...words] = text.split(':')
  const play = EXPANSIONS[type as ExpansionType]
  if (!play) throw new Error(`no expansion ${type}: ${Object.keys(EXPANSIONS).join(', ')}`)
  return play.parse(words)
}
