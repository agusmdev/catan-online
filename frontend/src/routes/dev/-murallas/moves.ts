/**
 * Moves of Murallas for the examples of /dev/murallas, written out from a view, because the engine
 * does not list them yet. They only show the screens: no game uses them, and nothing here is a rule.
 * Take this file away when `engine_legal` has the moves of Murallas.
 */
import { layoutOf } from '@/features/board/geometry'
import { countOf, kindsIn, missingFrom, totalOf } from '@/features/game/hand/resources'
import {
  actionsOf,
  bannersOf,
  BRANCHES,
  branchOf,
  canAct,
  costNow,
  GOOD_OF,
  hasWall,
  levelCost,
  LEVELS,
  MOST,
  murallasOf,
  ruinsOf,
  standingOf,
  takesLandmark,
} from '@/features/expansions/murallas/facts'
import {
  CARD_KIND_VALUES,
  GOOD_VALUES,
  MURALLAS_ACTION_CARD_VALUES,
  type Corner,
  type Edge,
  type MoveExpansion,
  type MurallasAction,
  type MurallasActionCard,
  type MurallasMove,
  type ResourceCounts,
  type SeatView,
} from '@/lib/engine/contract'

export function exampleMoves(view: SeatView): MoveExpansion[] {
  return movesFor(view).map(move => ({
    type: 'expansion',
    move: { type: 'murallas', move },
  }))
}

function movesFor(view: SeatView): MurallasMove[] {
  const { public: all, seat, own } = view
  const murallas = murallasOf(all)
  const { phase } = all
  if (!murallas || !all.must_act.includes(seat)) return []
  const island = layoutOf(all.board).map
  const { roads, buildings } = all
  const isFree = (corner: Corner) =>
    !buildings[corner] && !murallas.banners.some(banner => banner.corner === corner)
  const ownRoads = (corner: Corner) =>
    island.corners[corner].edges.filter(edge => roads[edge] === seat)

  /** Corners that a banner reaches along the own roads: past own pieces, never past others. */
  const reach = (origin: Corner): Corner[] => {
    const seen = new Set([origin])
    const next = [origin]
    for (let corner = next.pop(); corner !== undefined; corner = next.pop()) {
      for (const edge of ownRoads(corner)) {
        for (const end of island.edges[edge].corners) {
          if (seen.has(end)) continue
          seen.add(end)
          const holder =
            buildings[end]?.seat ?? murallas.banners.find(({ corner: at }) => at === end)?.seat
          if (holder === undefined || holder === seat) next.push(end)
        }
      }
    }
    seen.delete(origin)
    return [...seen]
  }

  if (phase.type === 'expansion' && phase.phase.type === 'murallas') {
    const { phase: inner } = phase.phase
    return inner.type === 'sack'
      ? standingOf(all, seat).map(corner => ({ type: 'yield_city', corner }))
      : reach(inner.origin)
          .filter(isFree)
          .map(corner => ({ type: 'retreat', corner }))
  }
  if (phase.type !== 'main') return []

  const pays = (cost: ResourceCounts) => totalOf(missingFrom(own.resources, cost)) === 0
  const can = (item: Parameters<typeof costNow>[2]) => pays(costNow(all, seat, item))
  const banners = bannersOf(all, seat)
  const standing = standingOf(all, seat)
  const unwalled = standing.filter(corner => !hasWall(all, corner))
  const recruits =
    banners.length < MOST.banners
      ? island.corners.map(({ corner }) => corner).filter(at => isFree(at) && ownRoads(at).length)
      : []
  const promotes = banners.filter(({ rank }) => rank < MOST.rank).map(({ corner }) => corner)
  const active = banners.filter(banner => canAct(all, banner))
  const robbed = island.hexes[all.robber].corners

  const improve = BRANCHES.flatMap((branch): MurallasMove[] => {
    const level = murallas.levels[seat][branch]
    if (level === LEVELS.top || standing.length === 0 || !pays(levelCost(branch, level))) return []
    if (!takesLandmark(all, seat, branch)) return [{ type: 'improve', branch, site: null }]
    const taken = BRANCHES.map(other => murallas.landmarks[other]?.corner)
    return standing
      .filter(corner => !taken.includes(corner))
      .map(site => ({ type: 'improve', branch, site }))
  })
  const at = <Type extends MurallasMove['type']>(type: Type, corners: Corner[], possible = true) =>
    possible ? corners.map(corner => ({ type, corner }) as MurallasMove) : []

  const targets: Partial<Record<MurallasActionCard, () => MurallasAction[]>> = {
    masons: () => [...ruinsOf(all, seat), ...unwalled].map(corner => ({ type: 'masons', corner })),
    good_seam: () =>
      island.hexes
        .filter(
          ({ hex, corners }) =>
            hex !== all.robber &&
            'number' in all.board.hexes[hex] &&
            corners.some(corner => buildings[corner]?.seat === seat)
        )
        .map(({ hex }) => ({ type: 'good_seam', hex })),
    new_route: () => {
      const isLoose = (edge: Edge) =>
        island.edges[edge].corners.some(
          corner =>
            ownRoads(corner).length === 1 &&
            !buildings[corner] &&
            !banners.some(banner => banner.corner === corner)
        )
      const own = island.edges.map(({ edge }) => edge).filter(edge => roads[edge] === seat)
      return own
        .filter(isLoose)
        .flatMap(origin =>
          island.edges
            .filter(
              ({ edge, corners }) =>
                roads[edge] === null &&
                corners.some(corner => ownRoads(corner).some(other => other !== origin))
            )
            .map(({ edge }) => ({ type: 'new_route', origin, to: edge }))
        )
    },
    forced_barter: () =>
      all.players
        .filter(player => player.seat !== seat && !murallas.safe.includes(player.seat))
        .filter(player => player.resource_cards > 0)
        .flatMap(player =>
          CARD_KIND_VALUES.flatMap(get =>
            kindsIn(own.resources)
              .filter(give => give !== get && countOf(own.resources, give) >= 2)
              .map(give => ({ type: 'forced_barter' as const, seat: player.seat, get, give }))
          )
        ),
    town_feast: () =>
      GOOD_VALUES.flatMap((one, index) =>
        GOOD_VALUES.slice(index).map(other => ({ type: 'town_feast', cards: [one, other] }))
      ),
    levy: () => [...recruits, ...promotes].map(corner => ({ type: 'levy', corner })),
    ambush: () =>
      murallas.banners
        .filter(banner => banner.seat !== seat && (banner.ready || banner.rank > 1))
        .map(({ corner }) => ({ type: 'ambush', corner })),
    scouts: () => [
      ...(murallas.raid.day > 0 ? [{ type: 'scouts', direction: 'back' } as const] : []),
      ...(murallas.raid.day < 5 ? [{ type: 'scouts', direction: 'forward' } as const] : []),
    ],
  }
  const held = MURALLAS_ACTION_CARD_VALUES.filter(card => actionsOf(view)?.[card])
  const plays =
    murallas.turn.actions_played < MOST.actions
      ? held.flatMap(card => targets[card]?.() ?? [{ type: card } as MurallasAction])
      : []

  return [
    ...improve,
    ...at('build_wall', unwalled, can('wall')),
    ...at('repair', ruinsOf(all, seat), can('repair')),
    ...at('recruit', recruits, can('recruit')),
    ...at('promote', promotes, can('promote')),
    ...at(
      'rally',
      banners.filter(({ ready }) => !ready).map(({ corner }) => corner),
      can('rally')
    ),
    ...active.flatMap(({ corner: origin, rank }) =>
      reach(origin)
        .filter(to => {
          const other = murallas.banners.find(({ corner }) => corner === to)
          return !buildings[to] && (!other || (other.seat !== seat && other.rank < rank))
        })
        .map((to): MurallasMove => ({ type: 'march', origin, to }))
    ),
    ...at(
      'chase_robber',
      active.map(({ corner }) => corner).filter(corner => robbed.includes(corner))
    ),
    ...plays.map((action): MurallasMove => ({ type: 'play_action', action })),
    ...held
      .filter(card => all.supply[GOOD_OF[branchOf(card)]])
      .map((card): MurallasMove => ({ type: 'sell_action', card })),
  ]
}
