import { CardPicture } from '@/features/game/hand/art'
import { SpriteFace } from '@/components/DiceRoll'
import { t } from '@/i18n/es'
import { sprite, type SpriteName } from '@/lib/art'
import { ActionPicture, Medal } from './signs'

const { help } = t.murallas

/** A piece of the board, as large as its box. */
function Piece({ name }: { name: SpriteName }) {
  const { size, style } = sprite(name, '2x')
  return (
    <span
      className="art m-auto block max-w-full"
      style={{ ...style, height: 56, aspectRatio: `${size[0]} / ${size[1]}` }}
    />
  )
}

const PICTURES: Record<keyof typeof help.ideas, React.ReactNode> = {
  goods: <CardPicture card="tile" />,
  branches: <Medal name="works" className="size-14" />,
  die: (
    <span className="block h-14">
      <SpriteFace name="murallas/die-march" />
    </span>
  ),
  actions: <ActionPicture card="scouts" />,
  banners: <Piece name="murallas/banner-2-ready-blue" />,
  raid: <Piece name="murallas/raid" />,
  walls: <Piece name="murallas/ruin-blue" />,
}
const IDEAS = Object.keys(help.ideas) as (keyof typeof help.ideas)[]

/** The seven ideas of the expansion on one short page, for the room and for the game. */
export function Guide() {
  return (
    <div className="space-y-4">
      <p className="font-bold text-gold-ink">{help.goal}</p>
      <ol className="space-y-3">
        {IDEAS.map(idea => (
          <li key={idea} className="flex gap-3">
            <span aria-hidden className="grid w-14 shrink-0 place-items-center self-start">
              {PICTURES[idea]}
            </span>
            <div className="min-w-0 flex-1">
              <h3 className="font-bold">{help.ideas[idea].title}</h3>
              <p className="text-sm">{help.ideas[idea].text}</p>
            </div>
          </li>
        ))}
      </ol>
      <section>
        <h3 className="font-bold">{help.pointsTitle}</h3>
        <ul className="mt-1 list-disc pl-5 text-sm">
          {help.points.map(line => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}
