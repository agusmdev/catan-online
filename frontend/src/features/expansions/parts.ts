import type { ComponentType } from 'react'
import type { Place, Point } from '@/features/board/geometry'
import type { SoundPack } from '@/features/game/sound/files'
import type { Cue } from '@/features/game/sound/player'
import type {
  ExpansionChoice,
  ExpansionEvent,
  ExpansionViewPhase,
  Corner,
  Edge,
  PublicView,
  Resource,
  Seat,
} from '@/lib/engine/contract'
import type { Who } from '@/i18n/es/status'
import type { RoomSettings } from '@/lib/socket/messages'
import type { ArtExpansion, Density, PictureName, SpriteName } from '@/lib/art'
import type { LoggedMove } from '@/lib/socket/machine'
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
  standing?(view: PublicView): Standing[]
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
  /** What the expansion is about in this game: its goal, how far everybody is, what it changes. */
  Guide?: ComponentType<{ view: PublicView; names: string[] }>
  /** Painted over the roads of the flat board, and under its buildings. */
  Layer?: ComponentType<{ view: PublicView; density: Density }>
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
  cardsOf?(event: Of<ExpansionEvent, Type>): { seat: Seat; card: Resource; isLost?: boolean }[]
  /** The picture of the card that this event drew in place of the dice, which stand on it. */
  drawnOf?(event: Of<ExpansionEvent, Type>): PictureName | null
  /** Little news: said aloud only when there is time for it. */
  isMinor?(event: Of<ExpansionEvent, Type>): boolean
  sound?: {
    /** Its file, which only its games load. */
    pack: SoundPack
    /** What an event sounds like, or null. It says the kind of thing, never a secret. */
    of(event: Of<ExpansionEvent, Type>): Cue['sound'] | null
  }
}
