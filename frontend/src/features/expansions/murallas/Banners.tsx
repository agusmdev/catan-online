import { useState } from 'react'
import type { MurallasBanner, PublicView } from '@/lib/engine/contract'
import { Banner } from './Banner'

interface Known extends MurallasBanner {
  /** Its own for as long as it stands, also after a march: a view only says where banners are now. */
  id: number
  rose: boolean
}
interface Seen {
  /** By id: an element that changes its place in the page does not glide. */
  standing: Known[]
  gone: Known[]
  last: number
}

/** Who is who after a move: one stays where it was, or it is the one of its player that marched. */
function follow({ standing, last }: Seen, banners: readonly MurallasBanner[]): Seen {
  const left = [...standing]
  const take = (isIt: (one: Known) => boolean): Known | undefined => {
    const index = left.findIndex(isIt)
    return index < 0 ? undefined : left.splice(index, 1)[0]
  }
  const stayed = banners.map(({ hex, seat }) => take(one => one.seat === seat && one.hex === hex))
  let next = last
  const now = banners.map((banner, index) => {
    const before =
      stayed[index] ?? take(one => one.seat === banner.seat && one.rank === banner.rank)
    const rose = !!before && banner.rank > before.rank
    return { ...banner, id: before?.id ?? ++next, rose }
  })
  return { standing: now.sort((a, b) => a.id - b.id), gone: left, last: next }
}

/** All banners: one that marches glides, one that rises grows for a moment, one that is lost goes home. */
export function Banners({
  view,
  banners,
  chosen,
}: {
  view: PublicView
  banners: readonly MurallasBanner[]
  /** The hex of the own one that is about to march, and its seat. */
  chosen: { hex: number; seat: number } | null
}) {
  const [shown, setShown] = useState(banners)
  const [seen, setSeen] = useState(() => follow({ standing: [], gone: [], last: 0 }, banners))
  if (shown !== banners) {
    setShown(banners)
    setSeen(follow(seen, banners))
  }
  return (
    <>
      {seen.standing.map(({ id, hex, seat, rank, rose }) => (
        <Banner
          key={id}
          {...{ view, hex, seat, rank }}
          isChosen={chosen?.hex === hex && chosen.seat === seat}
          className="animate-fade-in transition-transform duration-[450ms] ease-in-out motion-reduce:transition-none"
          signClassName={rose ? 'animate-rise' : undefined}
        />
      ))}
      {seen.gone.map(({ id, hex, seat, rank }) => (
        <Banner
          key={id}
          {...{ view, hex, seat, rank }}
          signClassName="animate-go-home"
          onGone={() =>
            setSeen(now => ({ ...now, gone: now.gone.filter(other => other.id !== id) }))
          }
        />
      ))}
    </>
  )
}
