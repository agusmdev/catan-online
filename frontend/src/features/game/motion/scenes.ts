/** What each move of the game shows. Nothing here touches the screen. */
import {
  BOARD,
  type Award,
  type Corner,
  type Dice,
  type GameEvent,
  type Hex,
  type PublicView,
  type CardKind,
  type Resource,
  type ResourceCounts,
  type Seat,
} from '@/lib/engine/contract'
import { layoutOf, type Place } from '@/features/board/geometry'
import { partsOf } from '@/features/expansions/registry'
import type { Paper } from '@/features/board3d/motion/story'
import type { OwnDie } from '@/features/expansions/parts'
import type { PictureName } from '@/lib/art'
import type { GameStep } from '@/lib/socket/hooks'
import { cardPartsOf } from '../hand/kinds'
import { countOf } from '../hand/resources'

/** In ms. With the longest row of cards, a roll and what it gives take 1.2 s. */
export const TIME = {
  dice: 900,
  fall: 260,
  secondDie: 60,
  frame: 60,
  /** The cards leave while the dice still lie there: the number is already read. */
  cardsAfterDice: 380,
  card: 520,
  /** Between two cards, and at most for the whole row. */
  row: 45,
  longestRow: 300,
  piece: 240,
  award: 850,
  /** A card in place of the dice: its picture needs a little longer than a number. */
  drawn: 1200,
  victory: 1200,
  fade: 160,
}

/** Where something starts or ends: a hex, a player (with a card: that pile of theirs), the board. */
export type Spot = { hex: Hex } | { seat: Seat; card?: CardKind } | 'board'

export type Scene =
  /** `stays`: these dice are also the ones that lie on the table afterwards. */
  | { kind: 'dice'; seat: Seat; dice: Dice; stays: boolean; own: OwnDie | null }
  /** A card of an expansion that took the place of the dice, with their numbers on it. */
  | { kind: 'drawn'; seat: Seat; dice: Dice; picture: PictureName }
  /** `card` is null when this viewer may not know it. `order` is its place in the row. */
  | { kind: 'card'; card: CardKind | null; from: Spot; to: Spot; order: number; afterDice: boolean }
  /** `own`: it already stands there, as the player's pending piece. */
  | { kind: 'piece'; place: Place; own: boolean }
  | { kind: 'award'; award: Award; from: Spot; to: Spot }
  | { kind: 'victory'; winner: Seat }
  /** Over the 3D table: features/board3d/motion. */
  | { kind: 'paper'; paper: Paper }

/** The die of the expansion that was rolled with the two, or null. */
export function ownDieIn(events: readonly GameEvent[]): OwnDie | null {
  for (const event of events) {
    if (event.type !== 'expansion') continue
    const die = partsOf(event.event).dieOf?.(event.event)
    if (die) return die
  }
  return null
}

export type MoveStep = Extract<GameStep, { type: 'move' }>
export type Harvest = { hex: Hex; card: CardKind }

const cornersOf = ({ board, buildings }: PublicView, seat: Seat): Corner[] =>
  layoutOf(board).map.corners.flatMap(({ corner }) =>
    buildings[corner]?.seat === seat ? corner : []
  )

function cardOf({ board }: PublicView, hex: Hex): Resource | null {
  const content = board.hexes[hex]
  return content.type === 'land' ? BOARD.terrain_resources[content.terrain] : null
}

/** One card for each hex around this corner. */
const around = (view: PublicView, corner: Corner): (Harvest & { card: Resource })[] =>
  layoutOf(view.board).map.corners[corner].hexes.flatMap(hex => {
    const card = cardOf(view, hex)
    return card ? { hex, card } : []
  })

/** Keeps the cards that really came: the supply may not have had them all (R-PROD-5, R-PROD-6). */
function received(due: Harvest[], cards: ResourceCounts): Harvest[] {
  const left = { ...cards }
  return due.filter(({ card }) => {
    const cards = countOf(left, card)
    left[card] = Math.max(0, cards - 1)
    return cards > 0
  })
}

/** The hex of each card that this seat got from a roll. */
export function produced(
  view: PublicView,
  hexes: Hex[],
  seat: Seat,
  cards: ResourceCounts
): Harvest[] {
  const due = cornersOf(view, seat).flatMap(corner => {
    const cards = around(view, corner).filter(({ hex }) => hexes.includes(hex))
    return cards.flatMap((harvest): Harvest[] => {
      const yielded = cardPartsOf(view).yields?.(view, corner, harvest.card)
      if (yielded) return yielded.map(card => ({ ...harvest, card }))
      return view.buildings[corner]?.piece === 'city' ? [harvest, harvest] : [harvest]
    })
  })
  // An expansion may give more than the buildings do: the rest comes from the same hexes.
  const left = { ...cards }
  for (const { card } of due) left[card]--
  const more = due.flatMap(({ card, hex }) => {
    const extra = Math.max(0, left[card])
    left[card] = 0
    return Array.from({ length: extra }, () => ({ card, hex }))
  })
  return received([...due, ...more], cards)
}

/** The event does not name the second settlement: it is the one whose hexes give these cards. */
export function started(
  view: PublicView,
  seat: Seat,
  cards: ResourceCounts,
  built?: Corner
): Harvest[] {
  const harvests = (built === undefined ? cornersOf(view, seat) : [built]).map(corner =>
    around(view, corner)
  )
  const total = Object.values(cards).reduce((sum, count) => sum + count, 0)
  return harvests.find(due => due.length === total && received(due, cards).length === total) ?? []
}

/** Everything that a move shows, for the person in seat `me`, or for a spectator. */
export function scenesOf({ events, origin, view }: MoveStep, me: Seat | null): Scene[] {
  const table = view.public
  const end = events.find(event => event.type === 'game_finished')
  const scenes: Scene[] = []
  const afterDice = events.some(
    ({ type }) => type === 'dice_rolled' || type === 'first_player_rolled'
  )
  let order = 0
  let picture: PictureName | null = null
  let built: Corner | undefined

  const card = (card: CardKind | null, from: Spot, to: Spot) =>
    scenes.push({ kind: 'card', card, from, to, order: order++, afterDice })
  const give = (seat: Seat, harvests: Harvest[]) => {
    for (const { hex, card: resource } of harvests) {
      card(resource, { hex }, { seat, card: resource })
    }
  }
  const piece = (seat: Seat, place: Place) =>
    scenes.push({ kind: 'piece', place, own: seat === me && origin === 'player' })

  const show = (event: GameEvent) => {
    switch (event.type) {
      case 'first_player_rolled':
      case 'dice_rolled': {
        const { seat, dice } = event
        if (picture) return scenes.push({ kind: 'drawn', seat, dice, picture })
        const stays = event.type === 'dice_rolled' || seat === me
        const own = ownDieIn(events)
        return scenes.push({ kind: 'dice', seat, dice, stays, own })
      }
      case 'resources_produced':
        return event.gains.forEach(({ seat, cards }) =>
          give(seat, produced(table, event.hexes, seat, cards))
        )
      case 'starting_resources':
        return give(event.seat, started(table, event.seat, event.cards, built))
      case 'theft_seen': {
        const { resource, victim, thief } = event
        return card(resource, { seat: victim, card: resource }, { seat: thief, card: resource })
      }
      case 'theft_hidden':
        return card(null, { seat: event.victim }, { seat: event.thief })
      case 'road_built':
        return piece(event.seat, { at: 'edge', id: event.edge })
      case 'settlement_built':
        built = event.corner
        return piece(event.seat, { at: 'corner', id: event.corner })
      case 'city_built':
        return piece(event.seat, { at: 'corner', id: event.corner })
      case 'expansion': {
        const parts = partsOf(event.event)
        picture = parts.drawnOf?.(event.event) ?? picture
        for (const { seat, card: resource, isLost } of parts.cardsOf?.(event.event) ?? []) {
          const own = { seat, card: resource }
          card(resource, isLost ? own : 'board', isLost ? 'board' : own)
        }
        const place = parts.placeOf?.(event.event)
        const actor = parts.actor(event.event)
        if (place?.isNew && actor !== null) piece(actor, place)
        return
      }
      case 'award_changed': {
        // The last moment of the game belongs to the winner.
        if (end) return
        const spot = (seat: Seat | null): Spot => (seat === null ? 'board' : { seat })
        const { award, previous, holder } = event
        return scenes.push({ kind: 'award', award, from: spot(previous), to: spot(holder) })
      }
      case 'game_finished':
        return scenes.push({ kind: 'victory', winner: event.winner })
    }
  }
  events.forEach(show)
  return scenes
}

/** When a card of the row leaves. */
export const cardDelay = (order: number, afterDice: boolean) =>
  Math.min(order * TIME.row, TIME.longestRow) + (afterDice ? TIME.cardsAfterDice : 0)

/** From when on a viewer understands these scenes, in ms, while the rest of them still plays. */
export const toldBy = (scenes: Scene[]) =>
  Math.max(
    0,
    ...scenes.map(scene => {
      switch (scene.kind) {
        case 'dice':
        case 'drawn':
          return TIME.cardsAfterDice
        case 'card':
          return cardDelay(scene.order, scene.afterDice) + TIME.card * 0.88
        case 'piece':
          return TIME.piece
        case 'award':
          return TIME.award * 0.85
        case 'victory':
          return TIME.victory * 0.48
        case 'paper':
          return 0
      }
    })
  )

/** All pieces of a seat on the board. */
export const piecesOf = (view: PublicView, seat: Seat): Place[] => [
  ...cornersOf(view, seat).map((id): Place => ({ at: 'corner', id })),
  ...view.roads.flatMap((owner, id): Place[] => (owner === seat ? [{ at: 'edge', id }] : [])),
]
