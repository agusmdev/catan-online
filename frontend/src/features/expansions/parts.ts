import type { ComponentType } from 'react'
import type { Place, Point } from '@/features/board/geometry'
import type { SoundPack } from '@/features/game/sound/files'
import type { Cue } from '@/features/game/sound/player'
import type {
  Board,
  CardKind,
  Colour,
  ExpansionChoice,
  ExpansionEvent,
  ExpansionMove,
  ExpansionView,
  ExpansionViewPhase,
  Corner,
  Edge,
  Good,
  Hex,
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
import type { ArtExpansion, Density, PictureName, SpriteName } from '@/lib/art'
import type { LoggedMove } from '@/lib/socket/machine'
import type { TableCamera } from '@/features/board3d/camera'
import type { Level } from '@/features/board3d/level'
import type { Lifts } from '@/features/board3d/lift'
import type { Clearing } from '@/features/board3d/clearing'
import type { Models } from '@/features/board3d/models'
import type { Spot } from '@/features/board3d/world'
import type { Play } from '@/features/game/screen/table'

export type ExpansionType = ExpansionChoice['type']
/** The member of a union that belongs to an expansion. */
type Of<Union, Type> = Extract<Union, { type: Type }>

/** Something that stands on the flat board among the buildings. */
export interface Standing {
  /** Stays the same while the thing moves, so that it is seen to move. */
  key: string
  /** One over the other, all with their anchor at `at`. */
  sprites: SpriteName[]
  at: Point
  /** What is nearer to the player is painted later: the y of its foot. */
  foot: number
  /** A small number on it. */
  count?: number
  /** The player chooses where it goes next: it turns pale, as the robber does. */
  isLeaving?: boolean
}

/** What an expansion changes on the flat board, beside its `Layer`. */
export interface FlatParts {
  /** Its art in assets/pack, which only its games load. */
  art: ArtExpansion
  /** The page under the board, for a frame that the base game does not have. */
  page?(board: Board): SpriteName
  /** Painted on that page, under the tiles of the land, such as the shores of the islands. */
  Shore?: ComponentType<{ board: Board; density: Density }>
  /** Painted on the tiles, under the harbours and the roads. */
  Ground?: ComponentType<{ view: PublicView; density: Density }>
  /**
   * The picture in place of the road or building of a seat, or null for the usual one. The pieces of
   * a seat that is no player need one, or they are not painted.
   */
  road?(view: PublicView, edge: Edge): SpriteName | null
  building?(view: PublicView, corner: Corner): SpriteName | null
  /** `placing` is the piece whose place is being chosen, as for `Layer`. */
  standing?(view: PublicView, placing: string | null): Standing[]
  /** Painted over the buildings, under what the player chooses. */
  Above?: Expansion<ExpansionType>['Layer']
}

/** The view of a player in a game of this expansion. */
export type SeatViewOf<Type extends ExpansionType> = SeatView & {
  public: { expansion: Of<ExpansionView, Type> }
}
/** A legal move of this expansion, as the engine wrote it. */
export type MoveOf<Type extends ExpansionType> = MoveExpansion & { move: Of<ExpansionMove, Type> }

/** What a phase of the base game may ask for. */
export type BaseAsked = 'settlement' | 'road' | 'robber'

/** Something that the player may start from the panel for building. */
export interface PieceOffer {
  piece: string
  /** In upper case, as the title of its row. */
  name: string
  /** Decorative. It gets its size from `className`. */
  /** `painted`: those of the base game are painted objects there, and not flat signs. */
  icon: ComponentType<{ className?: string; painted?: boolean }>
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
export type PiecePlace = Omit<PieceSpot, 'piece'> & {
  /** What stands there, when the name of the place does not tell it from others: "Navío 2, vacío". */
  name?: string
} & ({ move: Move; next?: undefined } | { next: string; move?: undefined })

export interface PieceText {
  /** What to do now: "Elige dónde va tu velero". */
  ask: string
  /** The question about the chosen place: "¿Un velero aquí?" */
  trial: string
  /** The button that sends it: "Construir". It is also the button of its offer. */
  confirm: string
  /** For a piece that goes in place of one of the base game: the button that changes to it. */
  swap?: string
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
  /** What the bar says for the road of the placement rounds, where it does not go to a settlement. */
  setupRoad?: string
  /**
   * The piece that may go in place of the one that a phase of the base game asks for, such as a ship for
   * a free road. The bar then has a button to change between the two. Null: there is none.
   */
  instead?(asked: BaseAsked): string | null
  /**
   * Where it may go now: only what `moves` allow. Something may stand there, such as a city that gets a
   * wall: then the mark is wider and the piece stays in view under the `Ghost`, which draws beside it.
   */
  places(piece: string, moves: readonly MoveOf<Type>[], view: SeatViewOf<Type>): PiecePlace[]
  text(piece: string, view: PublicView): PieceText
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
  /** Like `Ghost`, for all places at once. The marks on the ground are there already. */
  Ghost: ComponentType<Ghost3DProps>

  // What takes the place of a part of the base game. Without it, that part stays as it is.

  /** For a frame that the base game does not have: its sea, its rim, and how the room makes way for them. */
  stage?(board: Board): Stage3D
  /**
   * The model in place of the land, or of the road or building of a seat, or null for the usual one. As
   * in `flat`, the pieces of a seat that is no player need one, or they are not drawn.
   */
  land?(view: PublicView, hex: Hex): string | null
  road?(view: PublicView, edge: Edge): string | null
  building?(view: PublicView, corner: Corner): string | null
  /** Whether the land lies in the shade, because it produces nothing, as under the robber. */
  isDim?(view: PublicView, hex: Hex): boolean
  /** Whether this piece goes in place of the settlement on its corner, which makes room for it. */
  replaces?(piece: string): boolean
  /**
   * Places on every land where something of the expansion may stand, from the middle of the hexagon, 24
   * at most. Trees, rocks and animals make way where `cleared` says so, with a bit for each place in
   * their order. `Model.grounds` of the land says how high its ground is there.
   */
  clearings?: readonly Clearing[]
  /** `chosen` is what the player has chosen but not sent, or what is on its way. */
  cleared?(view: PublicView, hex: Hex, chosen: PieceSpot | null): number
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
/** What an expansion changes about cards. Where a part is missing, the rule of the base game holds. */
export interface CardParts {
  /** Kinds of card beyond the five resources. */
  goods?: readonly Good[]
  /** What a road costs now, when it is not the price of the base game. */
  roadCost?(view: PublicView): ResourceCounts | null
  /** How many cards the building on this corner gives for a hex, when its piece does not say it. */
  yieldOf?(view: PublicView, corner: Corner): number | null
  /** Why a player has this rate with the supply, when no port gives it. */
  rateNote?(view: PublicView, seat: Seat, kind: CardKind, rate: number): string | null
  /** How many cards the next trade with the supply gives. */
  tradeGives?(view: PublicView, kind: CardKind): number
}

/**
 * A panel of the expansion, open to everybody. It opens where the costs do: over the actions of a wide
 * table, and in a sheet on a small screen.
 */
export interface OwnPanel {
  /** Its key. */
  name: string
  title: string
  Panel: ComponentType<{
    view: PublicView
    /** By seat, from `seatNames`. */
    names: string[]
    /** Null for who only watches. */
    play: Play | null
    /** Begins to choose the place of a piece of `pieces`, also one that is not in `offers`. */
    onPlace: (piece: string) => void
  }>
  /** Its button beside "Construir", for the players. */
  button?: { label: string; icon: ComponentType<{ className?: string }> }
  /**
   * What it is about, small, on a button that everybody always sees: beside the strip under the turn
   * of an upright phone, and over the actions in a wider window. `brief`: there is room for signs only.
   */
  Sign?: ComponentType<{ view: PublicView; play: Play | null; brief: boolean }>
}

/**
 * Everything the pages ask of an expansion. Each lives in a folder of its own beside this file, which
 * only its games and rooms download.
 */
export interface Expansion<Type extends ExpansionType> {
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
  /**
   * What happened, in one short text, and the seat that it is about. `told` is what the event itself
   * does not say.
   */
  sentence(event: Of<ExpansionEvent, Type>, who: (seat: Seat) => Who, view?: PublicView): string
  actor(event: Of<ExpansionEvent, Type>): Seat | null
  /** The sign beside it in the log. */
  EventIcon: ComponentType<{ event: Of<ExpansionEvent, Type> }>
  /** The buttons near the thumb in a phase of the expansion, for who must act. */
  Buttons?: ComponentType<{ play: Play; className?: string }>
  /**
   * Whether this phase has any of them. Where the board asks for everything, the bar keeps the buttons of
   * the base game, as while the robber is moved. Without it, every phase has some.
   */
  hasButtons?(phase: Of<ExpansionViewPhase, Type>): boolean
  /**
   * Whether nobody may steal from this player now (R-ROB-3): the screen then promises no theft from
   * them. Without it, everybody with a building there can be robbed.
   */
  isSafeFromRobber?(view: PublicView, seat: Seat): boolean
  /**
   * Whether this move says all that it is about, so that the server refuses it when it comes late. It
   * is then sent also in the moment after somebody else's move, as an answer to a trade is.
   */
  hasOwnTerms?(move: Of<ExpansionMove, Type>): boolean
  /**
   * More buttons beside "Terminar turno", for the player whose `main` it is. `onPlace` asks for a place
   * of one of its `pieces`, as a row of the panel for building does.
   */
  MainButtons?: ComponentType<{
    play: Play
    className?: string
    onPlace: (piece: string) => void
  }>
  /**
   * What the player buys without a place on the board, under the prices of the pieces. It lists also
   * what they cannot pay now, and says why, as the prices do.
   */
  Shop?: ComponentType<{ play: Play }>
  panels?: readonly OwnPanel[]
  cards?: CardParts
  /**
   * What a player has beyond cards and pieces, such as coins: one or two signs in the row of their
   * numbers. Everybody sees them, so only what is public. Use `Stat` of features/game/status.
   */
  SeatNote?: ComponentType<{ view: PublicView; seat: Seat }>
  /** False: its games have no robber, cities, development cards or awards, so no page shows them. */
  hasBaseExtras?: false
  /** With `hasBaseExtras` false: of all that, its games have the longest road. */
  hasLongestRoad?: true
  /** What the expansion is about in this game: its goal, how far everybody is, what it changes. */
  Guide?: ComponentType<{ view: PublicView; names: string[] }>
  /** Painted over the roads of the flat board, and under its buildings. */
  Layer?: ComponentType<{
    view: PublicView
    density: Density
    /** The piece whose place is being chosen: what leaves its place for it can turn pale. */
    placing: string | null
  }>
  /** The rest of the flat board. An expansion with this and no 3D board is always played flat. */
  flat?: FlatParts
  /**
   * How the scenario stands: prices, orders, what comes next. It lies beside the board on a wide
   * table. `brief` is one or two lines for a small screen, where the whole one opens in a sheet.
   */
  Status?: ComponentType<{
    view: PublicView
    /** By seat, from `seatNames`. */
    names: string[]
    me: Seat | null
    /** The cards of the reader, for advice that begins with what they can pay. */
    hand?: ResourceCounts
    /** What happened, the newest last: for what the view does not repeat, such as a bid. */
    moves: readonly Pick<LoggedMove, 'seq' | 'events'>[]
    brief?: boolean
    /** With what belongs to each player, where their plates do not say it. */
    withSeats?: boolean
  }>
  /** The help for who has no game yet: in the room. */
  RoomGuide?: ComponentType<{ choice: Of<ExpansionChoice, Type> }>
  /** What a phase asks for and needs a panel, as a discard does. It opens by itself. */
  Task?: {
    /** The title of the panel, or null when `Buttons` or the board are enough. */
    title(phase: Of<ExpansionViewPhase, Type>): string | null
    Panel: ComponentType<{ play: Play }>
  }
  /** What the pictures of its flat board show, in sentences, for who does not see them. */
  describe?(
    view: PublicView,
    /** The word for the colour of each seat. */
    colours: string[],
    placeName: (place: Place) => string
  ): { title: string; sentences: string[] }
  /**
   * Where something happened, for the ring of the replay. `isNew` when a road or a building of the
   * base game now stands there, which then comes down like one. `view` is the state after it.
   */
  placeOf?(event: Of<ExpansionEvent, Type>, view: PublicView): (Place & { isNew?: boolean }) | null
  /** Cards that came from the supply, or went there. They are seen to fly. */
  cardsOf?(event: Of<ExpansionEvent, Type>): { seat: Seat; card: CardKind; isLost?: boolean }[]
  /** The picture of the card that this event drew in place of the dice, which stand on it. */
  drawnOf?(event: Of<ExpansionEvent, Type>): PictureName | null
  /**
   * What of one move is easy to miss, in one short text, or null. The line over the hand of this reader
   * says it for some seconds.
   */
  newsOf?(
    events: Of<ExpansionEvent, Type>[],
    me: Seat,
    who: (seat: Seat) => Who,
    view: PublicView | undefined
  ): string | null
  /** What a player had at the end beside their points, for the results: "1 laurel y 1 ciudad en ruinas". */
  resultOf?(view: PublicView, seat: Seat): string | null
  /** Little news: said aloud only when there is time for it. */
  isMinor?(event: Of<ExpansionEvent, Type>): boolean
  sound?: {
    /** Its file, which only its games load. */
    pack: SoundPack
    /** What an event sounds like, or null. It says the kind of thing, never a secret. */
    of(event: Of<ExpansionEvent, Type>): Cue['sound'] | null
  }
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
