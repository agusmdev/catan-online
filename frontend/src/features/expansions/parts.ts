import type { ComponentType } from 'react'
import type { Place, Point } from '@/features/board/geometry'
import type { SoundPack } from '@/features/game/sound/files'
import type { Cue } from '@/features/game/sound/player'
import type {
  Colour,
  ExpansionChoice,
  ExpansionEvent,
  ExpansionMove,
  ExpansionSecret,
  ExpansionView,
  ExpansionViewPhase,
  Corner,
  Edge,
  CardKind,
  Good,
  Move,
  MoveExpansion,
  PublicView,
  Resource,
  ResourceCounts,
  ViewPhase,
  Seat,
  SeatView,
} from '@/lib/engine/contract'
import type { Who } from '@/i18n/es/status'
import type { RoomSettings } from '@/lib/socket/messages'
import type { ArtExpansion, Density, PictureName, SpriteName } from '@/lib/art'
import type { LoggedMove } from '@/lib/socket/machine'
import type { TableCamera } from '@/features/board3d/camera'
import type { Level } from '@/features/board3d/level'
import type { Lifts } from '@/features/board3d/lift'
import type { Models } from '@/features/board3d/models'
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
  /** A gold dot at its foot: it can still do something in this turn. */
  canAct?: boolean
}

/** What an expansion changes on the flat board, beside its `Layer`. */
export interface FlatParts {
  /** Its art in assets/pack, which only its games load. */
  art: ArtExpansion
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
}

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
   * of every seat in `must_act`, whoever has the turn.
   */
  asked(phase: Of<ExpansionViewPhase, Type>, view: SeatViewOf<Type>): string | null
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
  /** Like `Ghost`, for all places at once. The marks on the ground are there already. */
  Ghost: ComponentType<Ghost3DProps>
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
  /** Who holds more than this discards on a 7. */
  handLimit?(view: PublicView, seat: Seat): number
  /** The prices that are not those of the base game now. */
  costs?(view: PublicView, seat: Seat): Partial<Record<'road' | 'city', ResourceCounts>>
  /** What the building on this corner gives for a hex of this resource. */
  yields?(view: PublicView, corner: Corner, resource: Resource): CardKind[]
  /** Why a player has this rate with the supply, when no port gives it. */
  rateNote?(view: PublicView, seat: Seat, kind: CardKind, rate: number): string | null
  /** How many cards the next trade with the supply gives. */
  tradeGives?(view: PublicView, kind: CardKind): number
}

/** Cards of its own that a player holds and plays, in a game that has no development cards. */
export interface OwnCards {
  /** The button of a small screen, and the title of what it opens. */
  title: string
  count(view: PublicView, seat: Seat): number
  /** In the hand, beside the resources. A tap opens the `Panel`. */
  held(view: SeatView): { id: string; name: string; picture: PictureName; about: string }[]
  /** All of them, with what each does. `onPlace` begins to choose a place for a piece of `pieces`. */
  Panel: ComponentType<{ play: Play; onPlace: (piece: string) => void }>
}

/** The side that a die of an expansion shows. */
export interface OwnDie {
  sprite: SpriteName
  /** The pictures while it rolls. */
  frames: readonly SpriteName[]
  /** What the side means, in words. */
  name: string
}

/** What happened, for everybody or only for the reader. */
type Happening<Type> = Of<ExpansionEvent | ExpansionSecret, Type>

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
  /** What happened, in one short text, and the seat that it is about. */
  sentence(event: Happening<Type>, who: (seat: Seat) => Who): string
  actor(event: Happening<Type>): Seat | null
  /** The sign beside it in the log. */
  EventIcon: ComponentType<{ event: Happening<Type> }>
  /** The buttons near the thumb in a phase of the expansion, for who must act. */
  Buttons?: ComponentType<{ play: Play; className?: string }>
  /** More buttons beside "Terminar turno", for the player whose `main` it is. */
  MainButtons?: ComponentType<{ play: Play; className?: string }>
  /**
   * What the player buys without a place on the board, under the prices of the pieces. It lists also
   * what they cannot pay now, and says why, as the prices do. `onPlace`: see `OwnCards`.
   */
  Shop?: ComponentType<{ play: Play; onPlace: (piece: string) => void }>
  /** With it `Shop` has a tab of its own beside the pieces, for one that is as long as they are. */
  shopTitle?: string
  cards?: CardParts
  ownCards?: OwnCards
  /** A die of its own, beside the two, if this event rolled it. */
  dieOf?(event: Happening<Type>): OwnDie | null
  /** Whether the robber takes nothing from this player now. */
  isSpared?(view: PublicView, seat: Seat): boolean
  /**
   * What a player has beyond cards and pieces, such as coins: one or two signs in the row of their
   * numbers. Everybody sees them, so only what is public. Use `Stat` of features/game/status.
   */
  SeatNote?: ComponentType<{ view: PublicView; seat: Seat }>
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
    /** What happened, the newest last: for what the view does not repeat, such as a bid. */
    moves: readonly Pick<LoggedMove, 'events'>[]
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
   * base game now stands there, which then comes down like one.
   */
  placeOf?(event: Of<ExpansionEvent, Type>): (Place & { isNew?: boolean }) | null
  /** Cards that came from the supply, or went there. They are seen to fly. */
  cardsOf?(event: Of<ExpansionEvent, Type>): { seat: Seat; card: CardKind; isLost?: boolean }[]
  /** The picture of the card that this event drew in place of the dice, which stand on it. */
  drawnOf?(event: Of<ExpansionEvent, Type>): PictureName | null
  /** Easy to miss, so the line over the hand of this reader says it too for some seconds. */
  isNews?(event: Happening<Type>, me: Seat): boolean
  /** Little news: said aloud only when there is time for it. */
  isMinor?(event: Of<ExpansionEvent, Type>): boolean
  sound?: {
    /** Its file, which only its games load. */
    pack: SoundPack
    /** What an event sounds like, or null. It says the kind of thing, never a secret. */
    of(event: Happening<Type>): Cue['sound'] | null
  }
  /** The same for the 3D board. If a part of it does not come, the game goes on with the flat one. */
  Layer3D?: {
    /** The files it needs: `murallas` is public/assets3d/murallas.glb. No other game loads them. */
    files: readonly string[]
    load: () => Promise<Scene3D>
  }
  pieces?: ExpansionPieces<Type>
}
