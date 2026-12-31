import { useEffect, useState, useSyncExternalStore } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { PlayIcon } from 'lucide-react'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { sounds, type Heard } from '@/features/game/sound/player'
import { SoundSettings } from '@/features/game/sound/SoundSettings'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import { cn } from '@/lib/utils'
import { PACKS, type Pack, type PackName } from './-sonidos/packs'

const text = t.sound.dev

// For developers and for the owner: every sound of the table, by hand, with its measures. Nothing
// links here. The sounds with their movements are on /dev/movimiento3d.
export const Route = createFileRoute('/dev/sonidos')({
  ssr: false,
  validateSearch: (search: Record<string, unknown>): { pack?: PackName } => ({
    pack: search['pack'] === 'murallas' ? 'murallas' : undefined,
  }),
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: SoundsPage,
})

const NOTHING: readonly Heard[] = []
const packClass = cn(
  buttonVariants({ variant: 'outline', size: 'sm' }),
  'data-[status=active]:border-foreground'
)

function SoundsPage() {
  const { pack: name = 'base' } = Route.useSearch()
  const [listed, setListed] = useState<Pack | null>(null)
  useEffect(() => {
    let isOld = false
    void PACKS[name]().then(pack => {
      if (!isOld) setListed(pack)
    })
    return () => {
      isOld = true
    }
  }, [name])
  return listed && <SoundList key={listed.title} listed={listed} />
}

function SoundList({ listed: { title, pack, measures, names, when } }: { listed: Pack }) {
  const heard = useSyncExternalStore(sounds.subscribe, sounds.getHeard, () => NOTHING)
  useEffect(() => {
    const close = sounds.open(pack)
    sounds.ready()
    return close
  }, [pack])
  const { columns } = text
  return (
    <div className="mx-auto grid max-w-6xl gap-4 p-4 pt-24 lg:grid-cols-[1fr_20rem]">
      <header className="lg:col-span-2">
        <h1 className="font-display text-3xl">{text.title}</h1>
        <p>{text.intro}</p>
        <nav aria-label={text.packs} className="mt-2 flex flex-wrap gap-2">
          <Link to="/dev/sonidos" search={{}} className={packClass}>
            {text.everyGame}
          </Link>
          <Link to="/dev/sonidos" search={{ pack: 'murallas' }} className={packClass}>
            {text.ofMurallas}
          </Link>
        </nav>
      </header>
      <Card className="min-w-0 overflow-x-auto p-3">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">{title}</caption>
          <thead>
            <tr className="border-b border-line-strong [&>th]:p-2">
              <th scope="col">{columns.name}</th>
              <th scope="col">{columns.seconds}</th>
              <th scope="col">{columns.loudness}</th>
              <th scope="col">{columns.peak}</th>
              <th scope="col">{columns.middle}</th>
              <th scope="col">{columns.when}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {Object.entries(measures).map(([name, { seconds, lufs, peak_db, middle_hz }]) => {
              return (
                <tr key={name} className="[&>td]:px-2 [&>td]:py-1">
                  <th scope="row" className="font-normal">
                    <Button
                      variant="secondary"
                      size="sm"
                      className="w-full justify-start"
                      aria-label={text.play(names[name])}
                      onClick={() => sounds.sample(name)}
                    >
                      <PlayIcon aria-hidden />
                      {names[name]}
                    </Button>
                  </th>
                  <td>{number(seconds)}</td>
                  <td>{number(lufs)}</td>
                  <td>{number(peak_db)}</td>
                  <td>{number(middle_hz)}</td>
                  <td>{when[name]}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </Card>
      <div className="grid content-start gap-4">
        <Card className="p-4">
          <h2 className="mb-2 text-xl">{t.sound.title}</h2>
          <SoundSettings />
        </Card>
        <Card className="p-4">
          <Level />
          <h2 className="mt-3 mb-1 text-xl">{text.heard}</h2>
          {heard.length === 0 && <p>{text.none}</p>}
          <ol reversed className="grid gap-0.5 text-sm" data-testid="heard">
            {[...heard].reverse().map(({ id, sound, outcome }) => (
              <li key={id} data-sound={sound} data-outcome={outcome}>
                {names[sound] ?? sound}: {text.outcomes[outcome]}
              </li>
            ))}
          </ol>
        </Card>
      </div>
    </div>
  )
}

/** What really goes to the speakers, measured: the proof that silence is silence. */
function Level() {
  const [level, setLevel] = useState(0)
  useEffect(() => {
    let read: (() => number) | null = null
    const timer = setInterval(() => {
      read ??= sounds.listen()
      setLevel(read?.() ?? 0)
    }, 100)
    return () => clearInterval(timer)
  }, [])
  return (
    <label className="grid gap-1 text-sm">
      {text.level}
      <meter min={0} max={1} value={level} data-testid="level" className="w-full" />
    </label>
  )
}
