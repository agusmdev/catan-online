import type { ComponentType } from 'react'
import type {
  ExpansionChoice,
  ExpansionEvent,
  ExpansionViewPhase,
  PublicView,
  Seat,
} from '@/lib/engine/contract'
import type { Who } from '@/i18n/es/status'
import type { RoomSettings } from '@/lib/socket/messages'
import type { Density } from '@/lib/art'
import type { Play } from '@/features/game/screen/table'

export type ExpansionType = ExpansionChoice['type']
/** The member of a union that belongs to an expansion. */
type Of<Union, Type> = Extract<Union, { type: Type }>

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
  /** Painted over the roads of the flat board, and under its buildings. */
  Layer?: ComponentType<{ view: PublicView; density: Density }>
}
