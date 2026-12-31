import { Crest } from '@/components/Crest'
import { placeName } from '@/features/board/names'
import { SheetIcon } from '@/features/game/hand/art'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import {
  RESOURCE_VALUES,
  VOYAGES_PEOPLE_VALUES,
  type Board,
  type PublicView,
  type Seat,
  type VoyagesCargo,
  type VoyagesGame,
  type VoyagesRaider,
} from '@/lib/engine/contract'
import type { Expansion } from '../parts'
import { holdsFor, rangeOf } from './fleet'
import { MILESTONES, NUMBERS, SCENARIOS, type Mission } from './rules'

const text = t.voyages.guide

type StatusProps = React.ComponentProps<NonNullable<Expansion<'voyages'>['Status']>>

const CARGO: Record<Exclude<VoyagesCargo['type'], 'crate'>, IconName> = {
  settlers: 'voyages/settlers',
  crew: 'voyages/crew',
  bloom: 'voyages/bloom',
}

/** How far a player is in a mission: steps to the next point, or what they have of all there is. */
function progressOf(mission: Mission, { board }: PublicView, game: VoyagesGame, seat: Seat) {
  const player = game.players[seat]
  if (mission === 'charts' || mission === 'cures') {
    const has = player[mission]
    return { has, of: MILESTONES[mission].find(milestone => milestone > has) ?? null }
  }
  if (mission === 'trust') {
    const has = VOYAGES_PEOPLE_VALUES.filter(people => player.crates[people] > 0).length
    return { has, of: VOYAGES_PEOPLE_VALUES.length }
  }
  const dens = board.hexes.flatMap(hex => (hex.type === 'den' ? hex : []))
  return { has: dens.filter(({ holder }) => holder === seat).length, of: dens.length }
}

const shown = ({ has, of }: ReturnType<typeof progressOf>) => (of === null ? has : `${has}/${of}`)

/** The missions with everybody's steps, and the ships of the reader. */
export function Status({ view, names, me, brief }: StatusProps) {
  if (view.expansion?.type !== 'voyages') return null
  const { game } = view.expansion
  if (brief) return <Brief view={view} game={game} me={me} />
  return (
    <div className="space-y-3">
      <section>
        <h3 className="font-bold">{text.missions}</h3>
        <ul className="divide-y divide-line">
          {SCENARIOS[game.scenario].missions.map(mission => (
            <Mission key={mission} {...{ mission, view, game, names }} />
          ))}
        </ul>
      </section>
      {game.raiders.length > 0 && <Raiders board={view.board} raiders={game.raiders} />}
      {me !== null && <Fleet view={view} game={game} me={me} />}
    </div>
  )
}

/** One line for a small screen: my steps in each mission. */
function Brief({ view, game, me }: { view: PublicView; game: VoyagesGame; me: Seat | null }) {
  return (
    <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-0.5 text-sm">
      {SCENARIOS[game.scenario].missions.map(mission => {
        // Who only watches reads how far the one with the most is.
        const all = game.players.map((_, seat) => progressOf(mission, view, game, seat))
        const mine =
          me === null ? all.reduce((most, one) => (one.has > most.has ? one : most)) : all[me]
        return (
          <span key={mission} className="inline-flex items-center gap-1">
            <SheetIcon name={`voyages/mission-${mission}`} className="size-4.5" />
            <span aria-hidden>{shown(mine)}</span>
            <span className="sr-only">
              {t.voyages.missions[mission].name}: {text.progress[mission](mine.has, mine.of)}.
            </span>
          </span>
        )
      })}
    </span>
  )
}

function Mission({
  mission,
  view,
  game,
  names,
}: {
  mission: Mission
  view: PublicView
  game: VoyagesGame
  names: string[]
}) {
  return (
    <li className="py-2">
      <p className="flex items-center gap-2 font-bold">
        <SheetIcon name={`voyages/mission-${mission}`} className="size-5 shrink-0" />
        {t.voyages.missions[mission].name}
      </p>
      <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
        {view.players.map(({ seat, colour }) => {
          const one = progressOf(mission, view, game, seat)
          return (
            <li key={seat} className="inline-flex items-center gap-1 text-sm">
              <Crest colour={colour} className="h-5 shrink-0" />
              <span aria-hidden>{shown(one)}</span>
              <span className="sr-only">
                {names[seat]}: {text.progress[mission](one.has, one.of)}.
              </span>
            </li>
          )
        })}
      </ul>
    </li>
  )
}

/** Where the raiders are and what lies in their hoards, for who drives them off (R-VOY-127). */
const Raiders = ({ board, raiders }: { board: Board; raiders: VoyagesRaider[] }) => (
  <section>
    <h3 className="font-bold">{text.raiders}</h3>
    <ul className="divide-y divide-line">
      {raiders.map(({ hex, hoard }, number) => (
        <li key={number} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5 text-sm">
          <SheetIcon name="voyages/raider" className="size-5 shrink-0" />
          {raiders.length > 1 && <b>{t.voyages.piece.raiderNamed(number + 1)}</b>}
          <span>{hex === null ? text.hidden : placeName(board, { at: 'hex', id: hex })}</span>
          <span className="inline-flex items-center gap-1.5">
            {RESOURCE_VALUES.map(
              resource =>
                hoard[resource] > 0 && (
                  <span key={resource} aria-hidden className="inline-flex items-center gap-0.5">
                    <ResourceSign resource={resource} className="size-5 [&_img]:size-3.5" />
                    {hoard[resource]}
                  </span>
                )
            )}
            <span className="sr-only">{text.hoard(hoard)}.</span>
          </span>
        </li>
      ))}
    </ul>
  </section>
)

/** What each ship of the reader carries, how far it can still go, and who owes them a favour. */
function Fleet({ view, game, me }: { view: PublicView; game: VoyagesGame; me: Seat }) {
  const { ships, favours } = game.players[me]
  const owed = VOYAGES_PEOPLE_VALUES.filter(people => favours[people] > 0)
  const isMyMain = view.phase.type === 'main' && view.phase.turn.active === me
  return (
    <section>
      <h3 className="font-bold">{text.fleet}</h3>
      {ships.length === 0 && <p className="text-sm text-muted-foreground">{text.noShips}</p>}
      <ul className="divide-y divide-line">
        {ships.map((ship, number) => (
          <li key={number} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5 text-sm">
            <span className="flex items-center gap-1.5 font-bold">
              <SheetIcon name="voyages/ship" className="size-5 shrink-0" />
              {text.ship(number + 1)}
            </span>
            <span className="inline-flex items-center gap-1">
              {holdsOf(ship.cargo).map((what, hold) => (
                <span
                  key={hold}
                  aria-hidden
                  className="grid size-6 place-items-center rounded-sm border border-line"
                >
                  {what?.type === 'crate' ? (
                    // What is in it: that is what a village asks for.
                    <ResourceSign resource={what.resource} className="size-5 [&_img]:size-3.5" />
                  ) : (
                    what && <SheetIcon name={CARGO[what.type]} className="size-4.5" />
                  )}
                </span>
              ))}
              <span className="sr-only">{text.hold(ship.cargo)}.</span>
            </span>
            {isMyMain && (
              <span className="inline-flex items-center gap-1 text-muted-foreground">
                <SheetIcon name="voyages/range" className="size-4.5" />
                {text.range(rangeOf(ship))}
              </span>
            )}
          </li>
        ))}
      </ul>
      {owed.length > 0 && (
        <ul className="mt-2 space-y-1 text-sm">
          {owed.map(people => (
            <li key={people} className="flex items-start gap-2">
              <SheetIcon name={`voyages/${people}`} className="mt-0.5 size-5 shrink-0" />
              {text.favours[people]}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Each hold with what is in it. Settlers fill two. */
function holdsOf(cargo: VoyagesCargo[]): (VoyagesCargo | null)[] {
  const filled = cargo.flatMap(one => Array<VoyagesCargo>(holdsFor(one.type)).fill(one))
  return [...filled, ...Array<null>(Math.max(0, NUMBERS.holds - filled.length)).fill(null)]
}
