import { CardPicture } from '@/features/game/hand/art'
import type { PublicView } from '@/lib/engine/contract'
import { murallasOf } from './facts'
import { BannerSign, EdictPicture, QuarterSign, Sign } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const { help } = words

const PICTURES: Record<keyof typeof help.ideas, React.ReactNode> = {
  workshops: <CardPicture card="tile" className="w-11" />,
  quarters: <QuarterSign quarter="works" className="size-11" />,
  edicts: <EdictPicture card="scouts" className="w-11" />,
  siege: <Sign name="raid" className="size-11 text-link" />,
  defence: <Sign name="wall" className="size-11" />,
  banners: <BannerSign colour="blue" rank={2} className="w-9" />,
  ruins: <Sign name="ruin" className="size-11" />,
}
const IDEAS = Object.keys(help.ideas) as (keyof typeof help.ideas)[]

/** The ideas of the expansion on one short page. */
function Help({ pointsToWin }: { pointsToWin: number }) {
  return (
    <div className="space-y-3">
      <h3 className="text-xl">{help.title}</h3>
      <p className="font-bold text-gold-ink">{help.goal(pointsToWin)}</p>
      <ol className="space-y-3">
        {IDEAS.map(idea => (
          <li key={idea} className="flex gap-3">
            <span aria-hidden className="grid w-12 shrink-0 place-items-center self-start">
              {PICTURES[idea]}
            </span>
            <div className="min-w-0 flex-1">
              <h4 className="font-bold">{help.ideas[idea].title}</h4>
              <p className="text-sm">{help.ideas[idea].text}</p>
            </div>
          </li>
        ))}
      </ol>
      <section>
        <h4 className="font-bold">{help.pointsTitle}</h4>
        <ul className="mt-1 list-disc pl-5 text-sm">
          {help.points.map(line => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}

/** In a room nobody has points yet, so it says the number of the rules. */
export const RoomGuide = () => <Help pointsToWin={RULES.pointsToWin} />
export const Guide = ({ view }: { view: PublicView }) => (
  <Help pointsToWin={murallasOf(view)?.points_to_win ?? RULES.pointsToWin} />
)
