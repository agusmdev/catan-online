/** What Murallas puts on the board, for the common mechanism of features/game/placing. */
import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import type { SpriteName } from '@/lib/art'
import type { Corner, MurallasBranch, PublicView } from '@/lib/engine/contract'
import type { ExpansionPieces, PieceOffer, PiecePlace, PieceText, SeatViewOf } from '../parts'
import {
  bannersOf,
  BRANCHES,
  canAct,
  costNow,
  findMoves,
  hasWall,
  isRuin,
  murallasOf,
  ruinsOf,
  type OwnMove,
} from './facts'
import { FROM } from './flat'
import { bannerSprite, Sign, type SignName } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const { piece: text } = words

/** The road that changes its place is chosen: `route-from:12`. */
const ROUTE = 'route-from:'
/** The city for the landmark of a branch: `site:works`. */
const SITE = 'site:'
export const siteOf = (branch: MurallasBranch) => SITE + branch
/** A second step has the place of the first one in its name. */
const originOf = (piece: string) => Number(piece.slice(piece.indexOf(':') + 1))

const iconOf = (name: SignName) =>
  function OfferIcon({ className }: { className?: string }) {
    return <Sign name={name} className={className} />
  }
const ICON = {
  recruit: iconOf('banner'),
  promote: iconOf('promote'),
  rally: iconOf('rally'),
  march: iconOf('march'),
  chase: iconOf('banner'),
  wall: iconOf('wall'),
  repair: iconOf('repair'),
}

/** What is missing on the board when a piece has no place. */
const NEEDS: Partial<Record<keyof typeof ICON, string>> = {
  recruit: text.recruit.needs,
  promote: text.promote.needs,
  rally: text.rally.needs,
  wall: text.wall.needs,
}

/** The rows of the panel. What has nothing to work on yet has no row, so the list stays short. */
function offers(view: SeatViewOf<'murallas'>): PieceOffer[] {
  const { seat, public: all } = view
  const banners = bannersOf(all, seat)
  const row = (
    piece: keyof typeof ICON,
    cost: PieceOffer['cost'],
    more: Partial<PieceOffer> = {}
  ): PieceOffer => ({
    piece,
    name: text[piece].name,
    icon: ICON[piece],
    cost,
    needs: NEEDS[piece],
    ...more,
  })
  const isIdle = !banners.some(banner => canAct(all, banner))
  return [
    row('wall', costNow(all, seat, 'wall')),
    ...(ruinsOf(all, seat).length > 0 ? [row('repair', costNow(all, seat, 'repair'))] : []),
    row('recruit', costNow(all, seat, 'recruit'), { left: RULES.banners - banners.length }),
    ...(banners.length > 0
      ? [
          row('rally', costNow(all, seat, 'rally')),
          row('promote', costNow(all, seat, 'promote')),
          row('march', {}, { needs: isIdle ? text.idle : text.noWay }),
          row('chase', {}, { needs: isIdle ? text.idle : text.chase.needs }),
        ]
      : []),
  ]
}

const unique = (ids: number[]) => [...new Set(ids)]

function places(piece: string, moves: readonly OwnMove[]): PiecePlace[] {
  const corner = (id: Corner, move: OwnMove): PiecePlace => ({ at: 'corner', id, move })
  const actions = findMoves(moves, 'play_action').map(({ move, own }) => ({
    move,
    action: own.action,
  }))
  if (piece.startsWith(FROM)) {
    return findMoves(moves, 'march')
      .filter(({ own }) => own.origin === originOf(piece))
      .map(({ own, move }) => corner(own.to, move))
  }
  if (piece.startsWith(ROUTE)) {
    return actions.flatMap(({ action, move }): PiecePlace[] =>
      action.type === 'new_route' && action.origin === originOf(piece)
        ? [{ at: 'edge', id: action.to, move }]
        : []
    )
  }
  if (piece.startsWith(SITE)) {
    return findMoves(moves, 'improve').flatMap(({ own, move }) =>
      siteOf(own.branch) === piece && own.site !== null ? corner(own.site, move) : []
    )
  }
  switch (piece) {
    case 'recruit':
    case 'promote':
    case 'rally':
    case 'repair':
      return findMoves(moves, piece).map(({ own, move }) => corner(own.corner, move))
    case 'wall':
      return findMoves(moves, 'build_wall').map(({ own, move }) => corner(own.corner, move))
    case 'chase':
      return findMoves(moves, 'chase_robber').map(({ own, move }) => corner(own.corner, move))
    case 'yield':
      return findMoves(moves, 'yield_city').map(({ own, move }) => corner(own.corner, move))
    case 'withdraw':
      return findMoves(moves, 'retreat').map(({ own, move }) => corner(own.corner, move))
    case 'march':
      return unique(findMoves(moves, 'march').map(({ own }) => own.origin)).map(id => ({
        at: 'corner',
        id,
        next: FROM + id,
      }))
    case 'new_route':
      return unique(
        actions.flatMap(({ action }) => (action.type === 'new_route' ? action.origin : []))
      ).map(id => ({ at: 'edge', id, next: ROUTE + id }))
    case 'good_seam':
      return actions.flatMap(({ action, move }): PiecePlace[] =>
        action.type === piece ? [{ at: 'hex', id: action.hex, move }] : []
      )
    case 'masons':
    case 'levy':
    case 'ambush':
      return actions.flatMap(({ action, move }) =>
        action.type === piece ? corner(action.corner, move) : []
      )
    default:
      return []
  }
}

/** The action cards whose target is a place of the board. The others ask in a dialog. */
export const PLACED = ['masons', 'good_seam', 'new_route', 'levy', 'ambush'] as const

function wordsOf(piece: string): PieceText {
  if (piece.startsWith(FROM)) return { ...text.march, ask: text.march.askTo }
  if (piece.startsWith(ROUTE)) return { ...text.newRoute, ask: text.newRoute.askTo }
  const branch = BRANCHES.find(other => siteOf(other) === piece)
  if (branch) return text.site(branch)
  switch (piece) {
    case 'first-city':
      return text.firstCity
    case 'good_seam':
      return text.seam
    case 'new_route':
      return text.newRoute
    default:
      return text[piece as keyof typeof ICON | 'yield' | 'withdraw' | 'masons' | 'levy' | 'ambush']
  }
}

/** The own banner on a corner, or the one that withdraws from it. */
function rankAt(view: PublicView, corner: Corner) {
  return murallasOf(view)?.banners.find(banner => banner.corner === corner)
}

const Ghost: ExpansionPieces<'murallas'>['Ghost'] = ({ spot, view, colour, density }) => {
  const { cornerPoints, edgeMiddles, edgeRuns } = layoutOf(view.board)
  const { piece, id } = spot
  /** One over the other, the first at the back. */
  const draw = (...names: SpriteName[]) =>
    names.map(name => (
      <Sprite
        key={name}
        name={name}
        {...(spot.at === 'edge' ? edgeMiddles : cornerPoints)[id]}
        density={density}
      />
    ))
  const city: SpriteName = `pieces/city-${colour}`
  const raised = () => {
    const banner = rankAt(view, id)
    return banner
      ? draw(bannerSprite(Math.min(RULES.topRank, banner.rank + 1), banner.ready, colour))
      : draw(bannerSprite(1, false, colour))
  }
  if (piece.startsWith(FROM)) {
    return draw(bannerSprite(rankAt(view, originOf(piece))?.rank ?? 1, false, colour))
  }
  if (piece.startsWith(ROUTE)) return draw(`pieces/road-${colour}-${edgeRuns[id]}`)
  const branch = BRANCHES.find(other => siteOf(other) === piece)
  if (branch) {
    return draw(
      `murallas/landmark-${branch}`,
      city,
      ...(hasWall(view, id) ? (['murallas/wall'] as const) : [])
    )
  }
  switch (piece) {
    case 'first-city':
    case 'repair':
      return draw(city)
    case 'masons':
      return isRuin(view, id) ? draw(city) : draw('murallas/wall')
    case 'wall':
      return draw('murallas/wall')
    case 'recruit':
    case 'promote':
    case 'levy':
      return raised()
    case 'rally':
      return draw(bannerSprite(rankAt(view, id)?.rank ?? 1, true, colour))
    case 'withdraw': {
      const { phase } = view
      const own = phase.type === 'expansion' && phase.phase.type === 'murallas' && phase.phase.phase
      return draw(bannerSprite(own && own.type === 'retreat' ? own.rank : 1, false, colour))
    }
    default:
      // These only choose what stands there already.
      return null
  }
}

export const pieces: ExpansionPieces<'murallas'> = {
  offers,
  asked: ({ phase }) => (phase.type === 'sack' ? 'yield' : 'withdraw'),
  askedInstead: ({ public: { phase } }) =>
    phase.type === 'setup_settlement' && phase.round === 1 ? 'first-city' : null,
  asSettlement: ['first-city'],
  places,
  text: piece => wordsOf(piece),
  Ghost,
}
