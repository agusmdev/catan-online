import type { ComponentType } from 'react'
import type {
  Board,
  Colour,
  ExpansionChoice,
  ExpansionEvent,
  ExpansionMove,
  ExpansionView,
  ExpansionViewPhase,
  Move,
  MoveExpansion,
  PublicView,
  ResourceCounts,
  Seat,
  SeatView,
  ViewPhase,
} from '@/lib/engine/contract'
import type { Who } from '@/i18n/es/status'
import type { RoomSettings } from '@/lib/socket/messages'
import type { Density } from '@/lib/art'
import type { TableCamera } from '@/features/board3d/camera'
import type { Level } from '@/features/board3d/level'
import type { Lifts } from '@/features/board3d/lift'
import type { Models } from '@/features/board3d/models'
import type { Terrain } from '@/features/board3d/palette'
import type { Spot } from '@/features/board3d/world'
import type { Play } from '@/features/game/screen/table'

export type ExpansionType = ExpansionChoice['type']
/** The member of a union that belongs to an expansion. */
type Of<Union, Type> = Extract<Union, { type: Type }>

/** The view of a player in a game of this expansion. */
export type SeatViewOf<Type extends ExpansionType> = SeatView & {
  public: { expansion: Of<ExpansionView, Type> }
}
/** A legal move of this expansion, as the engine wrote it. */
export type MoveOf<Type extends ExpansionType> = MoveExpansion & { move: Of<ExpansionMove, Type> }

/** Something that the player may start from the panel for building. */
export interface PieceOffer {
  piece: string
  /** In upper case, as the title of its row. */
  name: string
  /** Decorative. It gets its size from `className`. */
  icon: ComponentType<{ className?: string }>
  /** Cards of the hand, or a short text for any other price. No cards at all: it is free. */
  cost: Partial<ResourceCounts> | string
  /** How many the player still has, if they can run out. */
  left?: number
  /** What it needs on the board, for when it has no place: "Necesitas un embarcadero". */
  needs?: string
}

/** A place on the board, and the piece of the expansion that it is about. */
export interface PieceSpot {
  at: 'corner' | 'edge' | 'hex'
  id: number
  piece: string
}

/**
 * A place that the player may choose for a piece: with the move that it is, or with the piece that is
 * asked for after it, for a move in two steps. The second one goes on at once, with no confirmation.
 */
export type PiecePlace = Omit<PieceSpot, 'piece'> &
  ({ move: Move; next?: undefined } | { next: string; move?: undefined })

export interface PieceText {
  /** What to do now: "Elige dónde va tu velero". */
  ask: string
  /** The question about the chosen place: "¿Un velero aquí?" */
  trial: string
  /** The button that sends it: "Construir". It is also the button of its offer. */
  confirm: string
}

/**
 * The pieces that go on a place of the board. Marks, keys, touch, names of places and the bar with
 * the buttons are the same as for a road: features/game/placing and both boards look after them.
 * `piece` is any name that the expansion likes, such as `ship`, or `ship-from:12` for a second step.
 */
export interface ExpansionPieces<Type extends ExpansionType> {
  /** What the player may start in their turn, also what they cannot pay now. */
  offers(view: SeatViewOf<Type>, moves: readonly MoveOf<Type>[]): PieceOffer[]
  /**
   * The piece that a phase of the expansion asks this player for, with no choice, or null. It is asked
   * of every seat in `must_act`, whoever has the turn. A piece without a place is not asked for.
   */
  asked(
    phase: Of<ExpansionViewPhase, Type>,
    view: SeatViewOf<Type>,
    moves: readonly MoveOf<Type>[]
  ): string | null
  /** The piece that a phase of the base game asks this player for in place of its own, or null. */
  askedInstead?(view: SeatViewOf<Type>): string | null
  /**
   * Pieces that go where a settlement of the base game may go, with the same move, but have words and
   * a picture of their own. They need nothing in `places`.
   */
  asSettlement?: readonly string[]
  /**
   * Where it may go now: only what `moves` allow. Something may stand there, such as a city that gets a
   * wall: then the mark is wider and the piece stays in view under the `Ghost`, which draws beside it.
   */
  places(piece: string, moves: readonly MoveOf<Type>[], view: SeatViewOf<Type>): PiecePlace[]
  text(piece: string): PieceText
  /**
   * The piece on the flat board while it is offered, on trial or on its way. The board makes it pale
   * and marks its place with gold. Null for a step that only chooses what already stands there.
   */
  Ghost: ComponentType<{ spot: PieceSpot; view: PublicView; colour: Colour; density: Density }>
}

/** What is on the 3D board, in a module of its own that only games of the expansion download. */
export interface Scene3D {
  /** What lies on it. */
  Layer: ComponentType<Layer3DProps>
  /** For a frame that the base game does not have: its sea, its rim, and how the room makes way for them. */
  stage?(board: Board): Stage3D
  /** Like `Ghost`, for all places at once. The marks on the ground are there already. */
  Ghost: ComponentType<Ghost3DProps>
  /** Whether this piece goes in place of the settlement on its corner, which then makes room for it. */
  replaces?(piece: string): boolean
  /**
   * Terrains that this board shows in the plain shape of the low level, on every level. Of so many
   * hexes each is small on the screen, and all of them with every tree cost more than docs/ART3D.md allows.
   */
  plain?(board: Board): readonly Terrain[]
}
export interface Stage3D {
  /** The models of the water and of the rim. The shore is up to the `Layer`. */
  sea: string
  rim: string
  /** Corners of the plain water that lies there until the finished one comes, clockwise. */
  corners: readonly Spot[]
  /** How much farther away the lamps are than over the island of 3 and 4 players. */
  light: number
  /** How far each thing on the table steps aside, by its node. */
  aside: Readonly<Record<string, Spot>>
}
export interface Layer3DProps {
  view: PublicView
  models: Models
  lifts: Lifts
  camera: TableCamera
  level: Level
  isNight: boolean
  placing: string | null
}
export interface Ghost3DProps {
  view: PublicView
  models: Models
  colour: Colour
  /** Where it may go: draw it pale. */
  pale: readonly PieceSpot[]
  /** Under the mouse, on trial or on its way: draw it as it will stand. */
  whole: readonly PieceSpot[]
}

/** Everything the pages ask of an expansion. Each lives in a folder of its own beside this file. */
export interface Expansion<Type extends ExpansionType> {
  /** Whether a room may choose it: see backend/app/modules/rooms/expansions.py. */
  isComplete: boolean
  name: string
  /** One or two sentences for who does not know it. */
  about: string
  /** What a room gets when its host chooses it. */
  start: Of<ExpansionChoice, Type>
  /** The options of the host, below the name of the expansion. */
  RoomOptions: ComponentType<{
    choice: Of<ExpansionChoice, Type>
    /** People in the room: a choice for fewer is not possible. */
    people: number
    onChange: (choice: Of<ExpansionChoice, Type>) => void
  }>
  /** How many can play this choice. Without it, 3 to 6. */
  players?(choice: Of<ExpansionChoice, Type>): readonly RoomSettings['players'][]
  /** The options in a few words, for the others. */
  summary(choice: Of<ExpansionChoice, Type>): string
  /** What a phase of the expansion asks of the reader, and what the others read. */
  prompt(
    phase: Of<ExpansionViewPhase, Type>,
    input: { view: PublicView; names: string[]; me: Seat | null }
  ): { own: string; other: string }
  /** The same for a phase of the placement rounds where the players place something else, or null. */
  setupPrompt?(
    phase: Of<ViewPhase, 'setup_settlement' | 'setup_road'>,
    names: string[]
  ): { own: string; other: string } | null
  /** What happened, in one short text, and the seat that it is about. */
  sentence(event: Of<ExpansionEvent, Type>, who: (seat: Seat) => Who): string
  actor(event: Of<ExpansionEvent, Type>): Seat | null
  /** The sign beside it in the log. */
  EventIcon: ComponentType<{ event: Of<ExpansionEvent, Type> }>
  /** The buttons near the thumb in a phase of the expansion, for who must act. */
  Buttons?: ComponentType<{ play: Play; className?: string }>
  /** More buttons beside "Terminar turno", for the player whose `main` it is. */
  MainButtons?: ComponentType<{ play: Play; className?: string }>
  /**
   * What the player buys without a place on the board, under the prices of the pieces. It lists also
   * what they cannot pay now, and says why, as the prices do.
   */
  Shop?: ComponentType<{ play: Play }>
  /**
   * What a player has beyond cards and pieces, such as coins: one or two signs in the row of their
   * numbers. Everybody sees them, so only what is public. Use `Stat` of features/game/status.
   */
  SeatNote?: ComponentType<{ view: PublicView; seat: Seat }>
  /** False: its games have no robber, cities, development cards or awards, so no page shows them. */
  hasBaseExtras?: false
  /** Painted over the roads of the flat board, and under its buildings. */
  Layer?: ComponentType<{
    view: PublicView
    density: Density
    /** The piece whose place is being chosen: what leaves its place for it can turn pale. */
    placing: string | null
  }>
  /** The same for the 3D board. If a part of it does not come, the game goes on with the flat one. */
  Layer3D?: {
    /** The files it needs: `murallas` is public/assets3d/murallas.glb. No other game loads them. */
    files: readonly string[]
    /** They bring the water, the shore and the rim, and it has no harbours: the sea of the base game stays away. */
    hasSea?: true
    load: () => Promise<Scene3D>
  }
  pieces?: ExpansionPieces<Type>
}
