import { PaintedIcon } from '@/components/PaintedPicture'
import type { PaintedIcon as PaintedName } from '@/lib/art3d'
import type { PublicView } from '@/lib/engine/contract'
import { murallasOf } from './facts'
import { RULES } from './rules'
import { words } from './texts'

const { help } = words

const PICTURES: Record<keyof typeof help.ideas, PaintedName> = {
  siege: 'murallas/raid',
  defence: 'murallas/wall',
  laurel: 'murallas/laurel',
  ruins: 'murallas/ruin',
  banners: 'murallas/banner',
  workshops: 'murallas/tile',
  quarters: 'murallas/works',
  edicts: 'murallas/edict',
}
const IDEAS = Object.keys(help.ideas) as (keyof typeof help.ideas)[]

/** The game for who never saw it, the siege first. On a phone it is a screen and a half at most. */
function Help({ pointsToWin }: { pointsToWin: number }) {
  return (
    <div data-help className="space-y-2">
      <h3 className="text-xl">{help.title}</h3>
      <p className="text-sm leading-snug font-bold text-gold-ink">{help.goal(pointsToWin)}</p>
      <ol className="space-y-2">
        {IDEAS.map(idea => (
          <li key={idea} className="flex gap-2">
            <PaintedIcon name={PICTURES[idea]} className="size-8" />
            <div className="min-w-0 flex-1">
              <h4 className="leading-snug font-bold">{help.ideas[idea].title}</h4>
              <p className="text-sm leading-[1.3]">{help.ideas[idea].text}</p>
            </div>
          </li>
        ))}
      </ol>
      <section>
        <h4 className="font-bold">{help.pointsTitle}</h4>
        <dl className="mt-1 grid grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))] gap-x-4 text-sm leading-snug">
          {help.points.map(([what, value]) => (
            <div key={what} className="flex justify-between gap-2">
              <dt className="min-w-0">{what}</dt>
              <dd className="font-bold">{value}</dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  )
}

/** In a room nobody has points yet, so it says the number of the rules. */
export const RoomGuide = () => <Help pointsToWin={RULES.pointsToWin} />
export const Guide = ({ view }: { view: PublicView }) => (
  <Help pointsToWin={murallasOf(view)?.points_to_win ?? RULES.pointsToWin} />
)
