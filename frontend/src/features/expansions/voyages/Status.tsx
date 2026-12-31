import { Crest } from '@/components/Crest'
import { SheetIcon } from '@/features/game/hand/art'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import {
  VOYAGES_PEOPLE_VALUES,
  type PublicView,
  type Seat,
  type VoyagesCargo,
  type VoyagesGame,
  type VoyagesMission,
} from '@/lib/engine/contract'
import type { Expansion } from '../parts'
import { MILESTONES, NUMBERS, SCENARIOS } from './rules'

const text = t.voyages.guide

type StatusProps = React.ComponentProps<NonNullable<Expansion<'voyages'>['Status']>>

const CARGO: Record<Exclude<VoyagesCargo['type'], 'crate'>, IconName> = {
  settlers: 'voyages/settlers',
  crew: 'voyages/crew',
  bloom: 'voyages/bloom',
}

const nextOf = (mission: VoyagesMission, steps: number) =>
  MILESTONES[mission].find(milestone => milestone > steps) ?? null

/** The missions with everybody's steps, and the ships of the reader. */
export function Status({ view, names, me, brief }: StatusProps) {
  if (view.expansion?.type !== 'voyages') return null
  const { game } = view.expansion
  if (brief) return <Brief game={game} me={me} />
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
      {me !== null && <Fleet view={view} game={game} me={me} />}
    </div>
  )
}

/** One line for a small screen: my steps in each mission. */
function Brief({ game, me }: { game: VoyagesGame; me: Seat | null }) {
  return (
    <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-0.5 text-sm">
      {SCENARIOS[game.scenario].missions.map(mission => {
        // Who only watches reads how far the first one is.
        const steps =
          me === null
            ? Math.max(...game.players.map(player => player.steps[mission]))
            : game.players[me].steps[mission]
        const next = nextOf(mission, steps)
        return (
          <span key={mission} className="inline-flex items-center gap-1">
            <SheetIcon name={`voyages/mission-${mission}`} className="size-4.5" />
            <span aria-hidden>{next === null ? steps : `${steps}/${next}`}</span>
            <span className="sr-only">
              {t.voyages.missions[mission].name}: {text.steps(steps, next)}.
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
  mission: VoyagesMission
  view: PublicView
  game: VoyagesGame
  names: string[]
}) {
  const holder = game.banners[mission]
  return (
    <li className="py-2">
      <p className="flex items-center gap-2 font-bold">
        <SheetIcon name={`voyages/mission-${mission}`} className="size-5 shrink-0" />
        {t.voyages.missions[mission].name}
      </p>
      <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
        {view.players.map(({ seat, colour }) => {
          const steps = game.players[seat].steps[mission]
          const next = nextOf(mission, steps)
          return (
            <li key={seat} className="inline-flex items-center gap-1 text-sm">
              <Crest colour={colour} className="h-5 shrink-0" />
              <span aria-hidden>{next === null ? steps : `${steps}/${next}`}</span>
              {holder === seat && <SheetIcon name="voyages/banner" className="size-4 shrink-0" />}
              <span className="sr-only">
                {names[seat]}: {text.steps(steps, next)}.{holder === seat && ` ${text.hasBanner}.`}
              </span>
            </li>
          )
        })}
      </ul>
    </li>
  )
}

/** What each ship of the reader carries, how far it can still go, and who taught them something. */
function Fleet({ view, game, me }: { view: PublicView; game: VoyagesGame; me: Seat }) {
  const { ships, crates } = game.players[me]
  const friends = VOYAGES_PEOPLE_VALUES.filter(people => crates[people] > 0)
  const { phase } = view
  const voyage =
    phase.type === 'expansion' &&
    phase.turn.active === me &&
    phase.phase.type === 'voyages' &&
    phase.phase.phase.type === 'voyage'
      ? phase.phase.phase
      : null
  const holds = NUMBERS.holds + (crates.oskani > 0 ? 1 : 0)
  return (
    <section>
      <h3 className="font-bold">{text.fleet}</h3>
      {ships.length === 0 && <p className="text-sm text-muted-foreground">{text.noShips}</p>}
      <ul className="divide-y divide-line">
        {ships.map(({ cargo }, number) => (
          <li key={number} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5 text-sm">
            <span className="flex items-center gap-1.5 font-bold">
              <SheetIcon name="voyages/ship" className="size-5 shrink-0" />
              {text.ship(number + 1)}
            </span>
            <span className="inline-flex items-center gap-1">
              {holdsOf(cargo, holds).map((what, hold) => (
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
              <span className="sr-only">{text.hold(cargo)}.</span>
            </span>
            {voyage && (
              <span className="text-muted-foreground">
                {text.movement(voyage.ships[number].movement)}
              </span>
            )}
          </li>
        ))}
      </ul>
      {friends.length > 0 && (
        <ul className="mt-2 space-y-1 text-sm">
          {friends.map(people => (
            <li key={people} className="flex items-start gap-2">
              <SheetIcon name={`voyages/${people}`} className="mt-0.5 size-5 shrink-0" />
              {text.lessons[people]}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Each hold with what is in it. Settlers fill two. */
function holdsOf(cargo: VoyagesCargo[], holds: number): (VoyagesCargo | null)[] {
  const filled = cargo.flatMap(one =>
    Array<VoyagesCargo>(
      one.type === 'settlers' ? NUMBERS.holds_settlers : NUMBERS.holds_other
    ).fill(one)
  )
  return [...filled, ...Array<null>(Math.max(0, holds - filled.length)).fill(null)]
}
