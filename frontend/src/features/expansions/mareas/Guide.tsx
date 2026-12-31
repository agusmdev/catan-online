import { Crest } from '@/components/Crest'
import { t } from '@/i18n/es'
import {
  BOARD,
  type MareasChoice,
  type MareasScenario,
  type MareasView,
  type PublicView,
  type Seat,
} from '@/lib/engine/contract'
import { flagsOf, mareasOf, shipsOf } from './goal'
import { Sign } from './signs'

const text = t.mareas.guide

/** What this seat did for the goal of the scenario, in a few words, or null. */
function doneFor({ scene }: MareasView, seat: Seat): string | null {
  switch (scene.type) {
    case 'dos_orillas':
    case 'collar':
      return scene.prize === seat ? text.prize : null
    case 'bruma':
      return text.lifted(scene.lifted[seat])
    case 'faros':
      return text.lights(scene.lights.filter(light => light.seat === seat).length)
    case 'guarida':
      return text.hits(scene.hits[seat])
    case 'ferias':
    case 'archipielago':
      return null
  }
}

/** Where the goal stands for everybody, or null. */
function stateOf({ scene }: MareasView): string | null {
  if (scene.type === 'guarida') return text.lair(scene.left)
  if (scene.type !== 'faros') return null
  const dark = scene.lights.filter(({ seat }) => seat === null).length
  return dark > 0 ? text.dark(dark) : null
}

/** What the scenario is about, and what wins it. */
const About = ({ scenario, points }: { scenario: MareasScenario; points: number }) => {
  const { name, about, goal } = t.mareas.scenarios[scenario]
  return (
    <>
      <h3 className="text-lg font-bold">{name}</h3>
      <p className="mt-1">{about}</p>
      <p className="mt-2 font-bold text-gold-ink">{t.mareas.toWin(points)}</p>
      <p className="mt-1">{goal}</p>
    </>
  )
}

/** The rules that Mareas adds in every scenario. */
const Rules = () => (
  <section>
    <h3 className="text-lg font-bold">{text.rules}</h3>
    <ul className="mt-1 space-y-2">
      {text.list.map(({ sign, rule }) => (
        <li key={sign} className="flex gap-3">
          <Sign name={sign} className="mt-0.5 size-6" />
          <span className="min-w-0 flex-1">{rule}</span>
        </li>
      ))}
    </ul>
  </section>
)

/** The help for who has no game yet. */
export const RoomGuide = ({ choice: { scenario } }: { choice: MareasChoice }) => (
  <div className="space-y-4">
    <section>
      <About scenario={scenario} points={BOARD.mareas.points_to_win[scenario]} />
    </section>
    <Rules />
  </div>
)

/** The scenario of this game, how far everybody is, and the rules that Mareas adds. */
export function Guide({ view, names }: { view: PublicView; names: string[] }) {
  const mareas = mareasOf(view)
  if (!mareas) return null
  const state = stateOf(mareas)
  return (
    <div className="space-y-4">
      <section>
        <About scenario={mareas.scene.type} points={mareas.points_to_win} />
        {state && <p className="mt-1 font-bold">{state}</p>}
      </section>
      <section>
        <h3 className="text-lg font-bold">{text.progress}</h3>
        <ul className="mt-1 divide-y divide-line">
          {view.players.map(({ seat, colour }) => (
            <li key={seat} className="flex items-center gap-2 py-2">
              <Crest colour={colour} className="h-6 shrink-0" />
              <span className="min-w-0 flex-1 font-bold wrap-anywhere">{names[seat]}</span>
              <span className="text-right text-sm text-muted-foreground">
                {[
                  text.flags(flagsOf(mareas, seat)),
                  doneFor(mareas, seat),
                  text.shipsLeft(BOARD.mareas.ships - shipsOf(mareas, seat).length),
                ]
                  .filter(part => part !== null)
                  .join(' · ')}
              </span>
            </li>
          ))}
        </ul>
      </section>
      <Rules />
    </div>
  )
}
