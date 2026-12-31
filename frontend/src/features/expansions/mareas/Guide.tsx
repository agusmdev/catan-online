import { Crest } from '@/components/Crest'
import { t } from '@/i18n/es'
import { flagsOf } from './goal'
import { BOARD, type MareasView, type PublicView, type Seat } from '@/lib/engine/contract'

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

/** The scenario of this game, how far everybody is, and the rules that Mareas adds. */
export function Guide({ view, names }: { view: PublicView; names: string[] }) {
  const { expansion } = view
  if (expansion?.type !== 'mareas') return null
  const scenario = t.mareas.scenarios[expansion.scene.type]
  const state = stateOf(expansion)
  return (
    <div className="space-y-4">
      <section>
        <h3 className="text-lg">{scenario.name}</h3>
        <p className="mt-1">{scenario.about}</p>
        <p className="mt-2 font-bold">{t.mareas.toWin(expansion.points_to_win)}</p>
        <p className="mt-1">{scenario.goal}</p>
        {state && <p className="mt-1 font-bold">{state}</p>}
      </section>
      <section>
        <h3 className="text-lg">{text.progress}</h3>
        <ul className="mt-1 divide-y divide-line">
          {view.players.map(({ seat, colour }) => {
            const built = expansion.ships.filter(owner => owner === seat).length
            return (
              <li key={seat} className="flex items-center gap-2 py-2">
                <Crest colour={colour} className="h-6 shrink-0" />
                <span className="min-w-0 flex-1 font-bold wrap-anywhere">{names[seat]}</span>
                <span className="text-right text-sm text-muted-foreground">
                  {[
                    text.flags(flagsOf(expansion, seat)),
                    doneFor(expansion, seat),
                    text.shipsLeft(BOARD.mareas.ships - built),
                  ]
                    .filter(part => part !== null)
                    .join(' · ')}
                </span>
              </li>
            )
          })}
        </ul>
      </section>
      <section>
        <h3 className="text-lg">{text.rules}</h3>
        <ul className="mt-1 list-disc space-y-1.5 pl-5">
          {text.list.map(rule => (
            <li key={rule}>{rule}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}
