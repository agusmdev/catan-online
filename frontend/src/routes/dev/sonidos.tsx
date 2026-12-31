import { useEffect, useState, useSyncExternalStore } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { PlayIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { soundNames, SOUNDS } from '@/features/game/sound/files'
import { sounds, type Heard } from '@/features/game/sound/player'
import { SoundSettings } from '@/features/game/sound/SoundSettings'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'

const text = t.sound.dev

// For developers and for the owner: every sound of the table, by hand, with its measures. Nothing
// links here. The sounds with their movements are on /dev/movimiento3d.
export const Route = createFileRoute('/dev/sonidos')({
  ssr: false,
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: SoundsPage,
})

const NOTHING: readonly Heard[] = []
const NAMES = { ...text.names, ...text.caravanas.names, ...text.mareas.names }

function SoundsPage() {
  const heard = useSyncExternalStore(sounds.subscribe, sounds.getHeard, () => NOTHING)
  useEffect(() => {
    const close = sounds.open()
    sounds.ready()
    return close
  }, [])
  const { columns } = text
  return (
    <div className="mx-auto grid max-w-6xl gap-4 p-4 pt-24 lg:grid-cols-[1fr_20rem]">
      <header className="lg:col-span-2">
        <h1 className="font-display text-3xl">{text.title}</h1>
        <p>{text.intro}</p>
      </header>
      <Card className="min-w-0 overflow-x-auto p-3">
        <table className="w-full text-left text-sm">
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
            {soundNames.map(name => {
              const { seconds, lufs, peak_db, middle_hz } = SOUNDS[name]
              return (
                <tr key={name} className="[&>td]:px-2 [&>td]:py-1">
                  <th scope="row" className="font-normal">
                    <Button
                      variant="secondary"
                      size="sm"
                      className="w-full justify-start"
                      aria-label={text.play(text.names[name])}
                      onClick={() => sounds.sample(name)}
                    >
                      <PlayIcon aria-hidden />
                      {text.names[name]}
                    </Button>
                  </th>
                  <td>{number(seconds)}</td>
                  <td>{number(lufs)}</td>
                  <td>{number(peak_db)}</td>
                  <td>{number(middle_hz)}</td>
                  <td>{text.when[name]}</td>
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
                {NAMES[sound]}: {text.outcomes[outcome]}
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
