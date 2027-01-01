/** What Murallas puts on the board, for the common mechanism of features/game/placing. */
import type { Hex, PublicView } from '@/lib/engine/contract'
import { PaintedIcon } from '@/components/PaintedPicture'
import type { ExpansionPieces, PieceOffer, PiecePlace, PieceText, SeatViewOf } from '../parts'
import { bannersOf, costOf, findMoves, marchCost, startRank, type OwnMove } from './facts'
import { Banner } from './Banner'
import { FROM } from './places'
import { RULES } from './rules'
import { Sign } from './signs'
import { words } from './texts'

const { piece: text } = words

/** A second step has the place of the first one in its name. */
const originOf = (piece: string) => Number(piece.slice(FROM.length))

/** The edicts whose target is a hex. */
const PLACED = ['good_seam', 'levy'] as const
export type PlacedEdict = (typeof PLACED)[number]
export const isPlaced = (card: string): card is PlacedEdict => PLACED.some(one => one === card)

/** Painted where the pieces of the base game are, and a flat sign beside its flat ones. */
const iconOf = (name: 'banner' | 'march') =>
  function PieceIcon({ className, painted }: React.ComponentProps<PieceOffer['icon']>) {
    return painted ? (
      <PaintedIcon name={`murallas/${name}`} className={className} />
    ) : (
      <Sign name={name} className={className} />
    )
  }
const RecruitIcon = iconOf('banner')
const MarchIcon = iconOf('march')

function offers({ seat, public: all }: SeatViewOf<'murallas'>): PieceOffer[] {
  const banners = bannersOf(all, seat)
  const recruit = {
    piece: 'recruit',
    name: text.recruit.name,
    icon: RecruitIcon,
    cost: costOf('recruit'),
    left: RULES.banners - banners.length,
    needs: text.recruit.full,
  }
  const march = {
    piece: 'march',
    name: text.march.name,
    icon: MarchIcon,
    cost: marchCost(all),
    needs: text.march.needs,
  }
  // Without a banner there is nothing to move, and the list stays short.
  return banners.length > 0 ? [recruit, march] : [recruit]
}

function places(piece: string, moves: readonly OwnMove[], view: SeatViewOf<'murallas'>) {
  const hex = (id: Hex, move: OwnMove): PiecePlace => ({ at: 'hex', id, move })
  if (piece.startsWith(FROM)) {
    return findMoves(moves, 'march')
      .filter(({ own }) => own.origin === originOf(piece))
      .map(({ own, move }) => hex(own.to, move))
  }
  if (piece === 'recruit') {
    return findMoves(moves, 'recruit').map(({ own, move }) => hex(own.hex, move))
  }
  if (piece === 'march') {
    const origins = new Set(findMoves(moves, 'march').map(({ own }) => own.origin))
    return bannersOf(view.public, view.seat).flatMap((banner): PiecePlace[] =>
      origins.has(banner.hex)
        ? [{ at: 'hex', id: banner.hex, next: FROM + banner.hex, name: text.own(banner.rank) }]
        : []
    )
  }
  return findMoves(moves, 'proclaim').flatMap(({ own: { edict }, move }) =>
    isPlaced(edict.type) && edict.type === piece && 'hex' in edict ? hex(edict.hex, move) : []
  )
}

function wordsOf(piece: string): PieceText {
  if (piece.startsWith(FROM)) return { ...text.march, ask: text.march.askTo }
  if (piece === 'recruit' || piece === 'march' || isPlaced(piece)) return text[piece]
  throw new Error(`Murallas has no piece ${piece}`)
}

/** The rank of the banner that this piece puts on a hex, or null when it puts none there. */
export function offeredRank(view: PublicView, piece: string, seat: number, hex: Hex) {
  // These only choose the land, or the banner that stands there already.
  if (piece === 'good_seam' || piece === 'march') return null
  if (!piece.startsWith(FROM)) return startRank(view, seat, hex) ?? 1
  const origin = originOf(piece)
  return bannersOf(view, seat).find(banner => banner.hex === origin)?.rank ?? 1
}

const Ghost: ExpansionPieces<'murallas'>['Ghost'] = ({ spot: { piece, id }, view, colour }) => {
  const seat = view.players.findIndex(player => player.colour === colour)
  const rank = offeredRank(view, piece, seat, id)
  return rank && <Banner view={view} hex={id} seat={seat} rank={rank} isChosen />
}

export const pieces: ExpansionPieces<'murallas'> = {
  offers,
  // It has no phase of its own (O-MTIME-1).
  asked: () => null,
  places,
  text: wordsOf,
  Ghost,
}
